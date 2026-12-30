"""Transactional storage boundary for future OAuth HTTP adapters.

Callers establish browser/admin authority before client registration or consent.
Each public operation owns a fresh database transaction. Never call it inside an
existing financial transaction. No provider/LLM/network work occurs under locks.
Named Notes and Journal capabilities require explicit host enrollment and owner
consent. Journal deletion is separate. Independent portfolio:read grants bounded
account-settings access only; no scope here grants financial writes or broker authority.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import time
from dataclasses import dataclass, field
from typing import Callable
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from backend.models.core import PortfolioORM, PortfolioHoldingORM, PortfolioTransactionORM
from backend.models.oauth import OAuthAccessToken, OAuthAuditEvent, OAuthClient, OAuthCode, OAuthGrant, OAuthRefreshToken, OAuthTokenFamily
from backend.models.user import User
from backend.services.oauth.settings import OAuthSettings, canonical_url
from backend.services.oauth.scopes import PUBLIC_SCOPES

SUPPORTED_SCOPES = frozenset({"research:read", *PUBLIC_SCOPES})
_VERIFIER = re.compile(r"[A-Za-z0-9._~-]{43,128}\Z")
_CHALLENGE = re.compile(r"[A-Za-z0-9_-]{43}\Z")


class OAuthError(ValueError):
    """Fixed safe code, without credentials or request bodies in the exception."""
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def digest(value: str) -> str:
    if not isinstance(value, str) or not 1 <= len(value) <= 256 or not value.isascii():
        raise OAuthError("invalid_grant")
    return hashlib.sha256(value.encode()).hexdigest()


def challenge_for(verifier: str) -> str:
    if not isinstance(verifier, str) or not _VERIFIER.fullmatch(verifier):
        raise OAuthError("invalid_grant")
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")


@dataclass(frozen=True)
class TokenPair:
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    expires_in: int
    scope: str
    token_type: str = "Bearer"


@dataclass(frozen=True)
class Principal:
    owner_id: str
    client_id: str
    grant_id: str
    scopes: frozenset[str]
    portfolio_ids: tuple[str, ...] | None
    expires_at: int


@dataclass(frozen=True)
class GrantView:
    id: str
    client_id: str
    name: str
    scopes: tuple[str, ...]
    portfolio_ids: tuple[str, ...] | None
    created_at: int
    expires_at: int
    revoked_at: int | None


class OAuthStore:
    def __init__(self, sessions: sessionmaker, settings: OAuthSettings, *, clock: Callable[[], float] = time.time):
        self.sessions, self.settings, self.clock = sessions, settings, clock

    def _now(self) -> int:
        return int(self.clock())

    @staticmethod
    def _scopes(scopes) -> list[str]:
        if not isinstance(scopes, (list, tuple, set, frozenset)) or not scopes or any(not isinstance(s, str) for s in scopes):
            raise OAuthError("invalid_scope")
        result = sorted(set(scopes))
        if not set(result) <= SUPPORTED_SCOPES:
            raise OAuthError("invalid_scope")
        return result

    @staticmethod
    def _name(value: str) -> str:
        if not isinstance(value, str) or not value.strip() or len(value) > 128 or any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise OAuthError("invalid_request")
        return value.strip()

    @staticmethod
    def _audit(db: Session, grant_id: str, event: str, now: int):
        db.add(OAuthAuditEvent(id=str(uuid4()), grant_id=grant_id, event=event, occurred_at=now))

    def register_client(self, *, client_id: str, name: str, redirect_uris: list[str], scopes: list[str]) -> None:
        """Trusted host/admin enrollment, not public dynamic client registration."""
        if not isinstance(client_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", client_id):
            raise OAuthError("invalid_client")
        name, scopes = self._name(name), self._scopes(scopes)
        if not isinstance(redirect_uris, list) or not 1 <= len(redirect_uris) <= 10:
            raise OAuthError("invalid_request")
        for uri in redirect_uris:
            # Native public clients can have a pre-registered loopback callback.
            try:
                canonical_url(uri, loopback_http=True)
            except ValueError:
                raise OAuthError("invalid_request") from None
        with self.sessions.begin() as db:
            db.add(OAuthClient(id=client_id, name=name, redirect_uris=sorted(set(redirect_uris)),
                               scopes=scopes, created_at=self._now(), disabled_at=None))

    def set_client_scopes(self, *, client_id: str, scopes: list[str]) -> None:
        """Trusted-host ceiling change. Never adds scopes to existing grants."""
        scopes = self._scopes(scopes)
        if "connection:read" not in scopes:
            raise OAuthError("invalid_scope")
        with self.sessions.begin() as db:
            if db.execute(update(OAuthClient).where(OAuthClient.id == client_id,
                OAuthClient.disabled_at.is_(None)).values(scopes=scopes)).rowcount != 1:
                raise OAuthError("invalid_client")

    def create_grant(self, *, owner_id: str, client_id: str, name: str, scopes: list[str],
                     portfolio_ids: list[str] | None = None) -> str:
        """Trusted consent completion; HTTP browser/CSRF binding is still required."""
        with self.sessions.begin() as db:
            return self._create_grant(db, owner_id=owner_id, client_id=client_id, name=name,
                                      scopes=scopes, portfolio_ids=portfolio_ids)

    def _create_grant(self, db: Session, *, owner_id: str, client_id: str, name: str,
                      scopes: list[str], portfolio_ids: list[str] | None) -> str:
        name, scopes = self._name(name), self._scopes(scopes)
        if portfolio_ids is not None and (not isinstance(portfolio_ids, list) or len(portfolio_ids) > 100 or any(not isinstance(p, str) or len(p) > 36 for p in portfolio_ids)):
            raise OAuthError("invalid_request")
        targets = sorted(set(portfolio_ids)) if portfolio_ids is not None else None
        now, grant_id = self._now(), str(uuid4())
        client = db.get(OAuthClient, client_id)
        if not client or client.disabled_at is not None:
            raise OAuthError("invalid_client")
        if not db.get(User, owner_id):
            raise OAuthError("access_denied")
        if not set(scopes) <= set(client.scopes):
            raise OAuthError("invalid_scope")
        if targets:
            owned = set(db.scalars(select(PortfolioORM.id).where(PortfolioORM.user_id == owner_id, PortfolioORM.id.in_(targets))))
            if owned != set(targets):
                raise OAuthError("access_denied")
        db.add(OAuthGrant(id=grant_id, user_id=owner_id, client_id=client_id, name=name,
            issuer=self.settings.issuer, resource=self.settings.resource, scopes=scopes, portfolio_ids=targets,
            created_at=now, expires_at=now + self.settings.grant_ttl, revoked_at=None, revision=1))
        db.flush()
        self._audit(db, grant_id, "grant_created", now)
        return grant_id

    def _grant(self, db: Session, grant_id: str, client_id: str, resource: str, now: int, *, lock: bool = True) -> OAuthGrant:
        if resource != self.settings.resource:
            raise OAuthError("invalid_target")
        if lock:
            # UPDATE obtains a row write lock on PostgreSQL, and a writer lock on
            # SQLite. All grant/code/family mutation paths take this lock first.
            count = db.execute(update(OAuthGrant).where(OAuthGrant.id == grant_id,
                OAuthGrant.client_id == client_id, OAuthGrant.resource == resource, OAuthGrant.issuer == self.settings.issuer,
                OAuthGrant.revoked_at.is_(None), OAuthGrant.expires_at > now
            ).values(revision=OAuthGrant.revision + 1)).rowcount
            if count != 1:
                raise OAuthError("invalid_grant")
        now = self._now()
        grant = db.get(OAuthGrant, grant_id, populate_existing=True)
        if not grant or grant.client_id != client_id or grant.resource != resource or grant.issuer != self.settings.issuer or grant.revoked_at is not None or grant.expires_at <= now:
            raise OAuthError("invalid_grant")
        client = db.get(OAuthClient, client_id)
        if not client or client.disabled_at is not None or not db.get(User, grant.user_id):
            raise OAuthError("invalid_grant")
        if not set(grant.scopes) <= (set(client.scopes) & SUPPORTED_SCOPES):
            raise OAuthError("invalid_scope")
        return grant

    def issue_code(self, *, owner_id: str, grant_id: str, client_id: str, resource: str,
                   redirect_uri: str, challenge: str) -> str:
        with self.sessions.begin() as db:
            return self._issue_code(db, owner_id=owner_id, grant_id=grant_id, client_id=client_id,
                                    resource=resource, redirect_uri=redirect_uri, challenge=challenge)

    def _issue_code(self, db: Session, *, owner_id: str, grant_id: str, client_id: str,
                    resource: str, redirect_uri: str, challenge: str) -> str:
        if not isinstance(challenge, str) or not _CHALLENGE.fullmatch(challenge):
            raise OAuthError("invalid_request")
        now, code = self._now(), secrets.token_urlsafe(32)
        grant = self._grant(db, grant_id, client_id, resource, now)
        now = self._now()
        if grant.user_id != owner_id:
            raise OAuthError("access_denied")
        if redirect_uri not in db.get(OAuthClient, client_id).redirect_uris:
            raise OAuthError("invalid_request")
        db.add(OAuthCode(digest=digest(code), grant_id=grant.id, redirect_uri=redirect_uri,
            challenge=challenge, created_at=now, expires_at=min(now + self.settings.code_ttl, grant.expires_at), consumed_at=None))
        self._audit(db, grant_id, "code_issued", now)
        return code

    def _mint(self, db: Session, grant: OAuthGrant, family: OAuthTokenFamily, now: int) -> TokenPair:
        access, refresh = "otuimcp_" + secrets.token_urlsafe(32), "otuirefresh_" + secrets.token_urlsafe(32)
        access_expiry = min(now + self.settings.access_ttl, grant.expires_at, family.expires_at)
        db.add_all([
            OAuthAccessToken(digest=digest(access), family_id=family.id, expires_at=access_expiry),
            OAuthRefreshToken(digest=digest(refresh), family_id=family.id, expires_at=family.expires_at, consumed_at=None),
        ])
        return TokenPair(access, refresh, access_expiry - now, " ".join(grant.scopes))

    def redeem_code(self, *, code: str, client_id: str, resource: str, redirect_uri: str, verifier: str) -> TokenPair:
        hashed, challenge, now = digest(code), challenge_for(verifier), self._now()
        reused = False
        with self.sessions.begin() as db:
            saved = db.get(OAuthCode, hashed)
            if saved is None:
                raise OAuthError("invalid_grant")
            grant = self._grant(db, saved.grant_id, client_id, resource, now)
            # Refresh ORM state after waiting for another process's grant lock.
            db.refresh(saved)
            now = self._now()
            if saved.redirect_uri != redirect_uri or not hmac.compare_digest(saved.challenge, challenge):
                raise OAuthError("invalid_grant")
            if saved.consumed_at is not None:
                db.execute(update(OAuthTokenFamily).where(OAuthTokenFamily.code_digest == hashed).values(revoked_at=now))
                self._audit(db, grant.id, "code_reuse", now)
                reused = True
            elif saved.expires_at <= now:
                raise OAuthError("invalid_grant")
            else:
                saved.consumed_at = now
                family = OAuthTokenFamily(id=str(uuid4()), grant_id=grant.id, code_digest=hashed,
                    created_at=now, expires_at=min(now + self.settings.refresh_ttl, grant.expires_at), revoked_at=None)
                db.add(family)
                db.flush()
                pair = self._mint(db, grant, family, now)
                self._audit(db, grant.id, "code_redeemed", now)
        # Reuse revocation must COMMIT, not be rolled back by the error response.
        if reused:
            raise OAuthError("invalid_grant")
        return pair

    def refresh(self, *, refresh_token: str, client_id: str, resource: str, scopes: list[str] | None = None) -> TokenPair:
        hashed, now = digest(refresh_token), self._now()
        reused = False
        with self.sessions.begin() as db:
            saved = db.get(OAuthRefreshToken, hashed)
            if saved is None:
                raise OAuthError("invalid_grant")
            family = db.get(OAuthTokenFamily, saved.family_id)
            grant = self._grant(db, family.grant_id, client_id, resource, now)
            db.refresh(saved)
            db.refresh(family)
            now = self._now()
            # Initial profile permits the same scope only. It never silently
            # widens grants or treats [] as an omitted scope. Narrowing is future.
            if scopes is not None and self._scopes(scopes) != sorted(grant.scopes):
                raise OAuthError("invalid_scope")
            if saved.consumed_at is not None:
                family.revoked_at = now
                self._audit(db, grant.id, "refresh_reuse", now)
                reused = True
            elif family.revoked_at is not None or family.expires_at <= now or saved.expires_at <= now:
                raise OAuthError("invalid_grant")
            else:
                saved.consumed_at = now
                pair = self._mint(db, grant, family, now)
                self._audit(db, grant.id, "token_refreshed", now)
        if reused:
            raise OAuthError("invalid_grant")
        return pair

    def verify_access(self, token: str, *, resource: str, required_scopes: frozenset[str] = frozenset(), portfolio_id: str | None = None) -> Principal | None:
        with self.sessions.begin() as db:
            return self.verify_access_in_session(db, token, resource=resource, required_scopes=required_scopes, portfolio_id=portfolio_id)

    def verify_access_in_session(self, db: Session, token: str, *, resource: str, required_scopes: frozenset[str] = frozenset(), portfolio_id: str | None = None) -> Principal | None:
        """Trusted caller-managed transaction; performs no commit or grant locking."""
        try:
            hashed = digest(token)
        except OAuthError:
            return None
        now = self._now()
        saved = db.get(OAuthAccessToken, hashed)
        if saved is None or saved.expires_at <= now:
            return None
        family = db.get(OAuthTokenFamily, saved.family_id)
        if family is None or family.revoked_at is not None or family.expires_at <= now:
            return None
        stored_grant = db.get(OAuthGrant, family.grant_id)
        if stored_grant is None:
            return None
        try:
            grant = self._grant(db, family.grant_id, stored_grant.client_id, resource, now, lock=False)
        except OAuthError:
            return None
        if not required_scopes <= set(grant.scopes):
            return None
        if portfolio_id is not None:
            if grant.portfolio_ids is not None and portfolio_id not in grant.portfolio_ids:
                return None
            if not db.scalar(select(PortfolioORM.id).where(PortfolioORM.id == portfolio_id, PortfolioORM.user_id == grant.user_id)):
                return None
        if saved.expires_at <= self._now() or family.expires_at <= self._now():
            return None
        return Principal(grant.user_id, grant.client_id, grant.id, frozenset(grant.scopes),
                         tuple(grant.portfolio_ids) if grant.portfolio_ids is not None else None, saved.expires_at)

    def verify_portfolio_delivery(self, token: str, *, portfolio_ids: list[str], account_scope: str) -> bool:
        """Recheck live read authority and every delivered owner/account after work."""
        if len(portfolio_ids) > 20:
            return False
        with self.sessions.begin() as db:
            principal = self.verify_access_in_session(db, token, resource=self.settings.resource,
                required_scopes=frozenset({"connection:read", "portfolio:read"}))
            if principal is None:
                return False
            expected_scope = "all_owned_current_and_future" if principal.portfolio_ids is None else "selected_owned"
            if account_scope != expected_scope:
                return False
            targets = set(portfolio_ids)
            if principal.portfolio_ids is not None and not targets <= set(principal.portfolio_ids):
                return False
            owned = set(db.scalars(select(PortfolioORM.id).where(PortfolioORM.user_id == principal.owner_id, PortfolioORM.id.in_(targets))))
            return owned == targets

    def verify_funded_creation_delivery(self, token: str, *, receipt: dict, operation_id: str) -> bool:
        from backend.services.agent_mutations import MutationReceipt, POLICIES
        from backend.models import AgentMutationReceipt
        try:delivered=MutationReceipt.model_validate(receipt)
        except Exception:return False
        tool="portfolio_create_funded"
        if (delivered.tool!=tool or delivered.operation_id!=operation_id or delivered.result_code!="created"
                or delivered.resource_revision!=1 or delivered.record_id is not None):return False
        with self.sessions.begin() as db:
            principal=self.verify_access_in_session(db,token,resource=self.settings.resource,required_scopes=POLICIES[tool][0])
            if principal is None:return False
            stored=db.get(AgentMutationReceipt,(principal.owner_id,operation_id))
            if stored is None or any(getattr(stored,key)!=getattr(delivered,key) for key in
                    ("tool","target_id","result_code","record_id","resource_revision","committed_at")):return False
            if principal.portfolio_ids is not None and delivered.target_id not in principal.portfolio_ids:return False
            owner=db.scalar(select(PortfolioORM.user_id).where(PortfolioORM.id==delivered.target_id))
            return owner is None or owner==principal.owner_id

    def verify_account_receipt_delivery(self, token: str, *, target_id: str, tool: str) -> bool:
        """Receipt target authority survives deletion, never owner/account transfer."""
        from backend.services.agent_mutations import POLICIES
        if tool not in {"portfolio_create", "portfolio_update", "portfolio_delete"}: return False
        with self.sessions.begin() as db:
            principal = self.verify_access_in_session(db, token, resource=self.settings.resource, required_scopes=POLICIES[tool][0])
            if principal is None: return False
            try:
                if str(UUID(target_id)) != target_id: return False
            except (TypeError, ValueError, AttributeError): return False
            if principal.portfolio_ids is not None and target_id not in principal.portfolio_ids: return False
            owner = db.scalar(select(PortfolioORM.user_id).where(PortfolioORM.id == target_id))
            return owner is None or owner == principal.owner_id

    def verify_operation_delivery(self, token: str, *, transaction_id: str, portfolio_id: str) -> bool:
        from backend.agent_tools.portfolio_operations import OPERATION_SCOPES
        from backend.models.agent_mutation import PortfolioOperationManifest
        with self.sessions.begin() as db:
            principal=self.verify_access_in_session(db,token,resource=self.settings.resource,required_scopes=OPERATION_SCOPES)
            if principal is None: return False
            if principal.portfolio_ids is not None and portfolio_id not in principal.portfolio_ids:return False
            manifest=db.scalar(select(PortfolioOperationManifest.id).where(PortfolioOperationManifest.id==transaction_id,
                PortfolioOperationManifest.user_id==principal.owner_id,PortfolioOperationManifest.portfolio_id==portfolio_id))
            if manifest is None:return False
            owner=db.scalar(select(PortfolioORM.user_id).where(PortfolioORM.id==portfolio_id))
            if owner is not None and owner!=principal.owner_id:return False
            source=db.execute(select(PortfolioTransactionORM.portfolio_id).where(PortfolioTransactionORM.id==transaction_id)).first()
            return source is None or source.portfolio_id==portfolio_id

    def verify_base_delivery(self, token: str, *, tool: str, result: dict) -> bool:
        from backend.agent_tools.base_currency import SCOPES
        from backend.models import PortfolioBaseCurrencyManifest
        with self.sessions.begin() as db:
            principal=self.verify_access_in_session(db,token,resource=self.settings.resource,required_scopes=SCOPES)
            if principal is None:return False
            if tool=="portfolio_base_currency_review":
                expected="all_owned_current_and_future" if principal.portfolio_ids is None else "selected_owned"
                if result.get("account_scope")!=expected:return False
                if result.get("status")=="not_found":return True
                if result.get("status") not in {"ready","unavailable"}:return False
                pid=result.get("portfolio_id")
                if principal.portfolio_ids is not None and pid not in principal.portfolio_ids:return False
                return db.scalar(select(PortfolioORM.id).where(PortfolioORM.id==pid,PortfolioORM.user_id==principal.owner_id)) is not None
            if result.get("status")=="not_found":return tool=="portfolio_base_currency_operation_get" and result.get("receipt") is None and result.get("change") is None
            receipt,change=result.get("receipt"),result.get("change")
            if result.get("status")!="found" or not isinstance(receipt,dict) or not isinstance(change,dict) or receipt.get("tool")!="portfolio_base_currency_set":return False
            row=db.get(PortfolioBaseCurrencyManifest,receipt.get("target_id"))
            if row is None or row.user_id!=principal.owner_id or row.portfolio_id!=change.get("portfolio_id"):return False
            if any(getattr(row,key)!=change.get(key) for key in ("before_currency","after_currency","prior_settings_revision","resulting_settings_revision")):return False
            if receipt.get("resource_revision")!=row.resulting_settings_revision:return False
            if principal.portfolio_ids is not None and row.portfolio_id not in principal.portfolio_ids:return False
            owner=db.scalar(select(PortfolioORM.user_id).where(PortfolioORM.id==row.portfolio_id))
            return owner is None or owner==principal.owner_id

    def verify_currency_delivery(self, token: str, *, tool: str, result: dict) -> bool:
        from backend.agent_tools.currency_repairs import SCOPES, MODELS
        from backend.models import PortfolioCurrencyRepairManifest
        with self.sessions.begin() as db:
            principal=self.verify_access_in_session(db,token,resource=self.settings.resource,required_scopes=SCOPES)
            if principal is None:return False
            if tool=="portfolio_currency_repair_review":
                expected="all_owned_current_and_future" if principal.portfolio_ids is None else "selected_owned"
                if result.get("account_scope")!=expected:return False
                if result.get("status")=="not_found":return True
                pid,kind,identity=result.get("portfolio_id"),result.get("source_kind"),result.get("source_id")
                if principal.portfolio_ids is not None and pid not in principal.portfolio_ids:return False
                if not db.scalar(select(PortfolioORM.id).where(PortfolioORM.id==pid,PortfolioORM.user_id==principal.owner_id)):return False
                model=MODELS.get(kind)
                return model is not None and db.scalar(select(model.id).where(model.id==identity,model.portfolio_id==pid)) is not None
            if result.get("status")=="not_found":return tool=="portfolio_currency_operation_get" and result.get("receipt") is None and result.get("repair") is None
            receipt,repair=result.get("receipt"),result.get("repair")
            if not isinstance(receipt,dict) or not isinstance(repair,dict) or receipt.get("tool")!="portfolio_currency_repair":return False
            row=db.get(PortfolioCurrencyRepairManifest,receipt.get("target_id"))
            if row is None or row.user_id!=principal.owner_id:return False
            if (row.portfolio_id,row.source_id,row.source_kind)!=(repair.get("portfolio_id"),repair.get("source_id"),repair.get("source_kind")):return False
            if principal.portfolio_ids is not None and row.portfolio_id not in principal.portfolio_ids:return False
            owner=db.scalar(select(PortfolioORM.user_id).where(PortfolioORM.id==row.portfolio_id))
            if owner is not None and owner!=principal.owner_id:return False
            model=MODELS.get(row.source_kind)
            if model is None:return False
            pid=db.scalar(select(model.portfolio_id).where(model.id==row.source_id))
            return pid is None or pid==row.portfolio_id

    def verify_evidence_repair_delivery(self, token: str, *, transaction_id: str, portfolio_id: str) -> bool:
        from backend.agent_tools.opening_repairs import REPAIR_SCOPES
        from backend.models import PortfolioEvidenceRepairContext
        with self.sessions.begin() as db:
            principal=self.verify_access_in_session(db,token,resource=self.settings.resource,required_scopes=REPAIR_SCOPES)
            if principal is None: return False
            if principal.portfolio_ids is not None and portfolio_id not in principal.portfolio_ids:return False
            context=db.get(PortfolioEvidenceRepairContext,transaction_id)
            if context is None or context.user_id!=principal.owner_id or context.portfolio_id!=portfolio_id:return False
            owner=db.scalar(select(PortfolioORM.user_id).where(PortfolioORM.id==portfolio_id))
            if owner is not None and owner!=principal.owner_id:return False
            source=db.execute(select(PortfolioTransactionORM.portfolio_id).where(PortfolioTransactionORM.id==transaction_id)).first()
            return source is None or source.portfolio_id==portfolio_id

    def verify_delete_review_delivery(self, token: str, *, portfolio_id: str, review_id: str | None, status: str) -> bool:
        from backend.agent_tools.portfolio_deletion import DELETE_SCOPES
        from backend.models.agent_mutation import PortfolioDeleteReview
        with self.sessions.begin() as db:
            principal=self.verify_access_in_session(db,token,resource=self.settings.resource,required_scopes=DELETE_SCOPES)
            if principal is None: return False
            if status=="not_found" and review_id is None: return True
            if principal.portfolio_ids is not None and portfolio_id not in principal.portfolio_ids: return False
            if not db.scalar(select(PortfolioORM.id).where(PortfolioORM.id==portfolio_id,PortfolioORM.user_id==principal.owner_id)): return False
            if status!="ready": return review_id is None
            return db.scalar(select(PortfolioDeleteReview.id).where(PortfolioDeleteReview.id==review_id,
                PortfolioDeleteReview.user_id==principal.owner_id,PortfolioDeleteReview.portfolio_id==portfolio_id,
                PortfolioDeleteReview.expires_at>self._now(),PortfolioDeleteReview.used_at.is_(None))) is not None

    def verify_report_delivery(self, token: str, *, portfolio_id: str, account_scope: str, fingerprint: str | None, not_found: bool = False) -> bool:
        """Fixed report policy: recheck authority and bounded source membership."""
        from backend.agent_tools.reporting import MAX_HOLDINGS, MAX_TRANSACTIONS, membership_fingerprint
        with self.sessions.begin() as db:
            principal = self.verify_access_in_session(db, token, resource=self.settings.resource,
                required_scopes=frozenset({"connection:read", "portfolio:read", "portfolio:report"}))
            if principal is None: return False
            expected = "all_owned_current_and_future" if principal.portfolio_ids is None else "selected_owned"
            if account_scope != expected: return False
            if not_found and fingerprint is None: return True
            if principal.portfolio_ids is not None and portfolio_id not in principal.portfolio_ids: return False
            if not db.scalar(select(PortfolioORM.id).where(PortfolioORM.id == portfolio_id, PortfolioORM.user_id == principal.owner_id)): return False
            if fingerprint is None: return True  # unavailable/oversized results disclose no financial data
            def rows(model, maximum):
                return db.execute(select(model.id).join(PortfolioORM, PortfolioORM.id == model.portfolio_id).where(
                    PortfolioORM.id == portfolio_id, PortfolioORM.user_id == principal.owner_id).order_by(model.id).limit(maximum+1)).all()
            holdings, transactions = rows(PortfolioHoldingORM, MAX_HOLDINGS), rows(PortfolioTransactionORM, MAX_TRANSACTIONS)
            if len(holdings)>MAX_HOLDINGS or len(transactions)>MAX_TRANSACTIONS: return False
            return membership_fingerprint(holdings, transactions) == fingerprint

    def verify_holdings_delivery(self, token: str, *, portfolio_id: str, holdings: list[tuple[str, str]], account_scope: str, not_found: bool = False) -> bool:
        """Recheck source-to-account binding, not merely the enclosing account."""
        return self._verify_portfolio_rows_delivery(token, portfolio_id=portfolio_id, rows=holdings,
            account_scope=account_scope, not_found=not_found, model=PortfolioHoldingORM, read_scope="portfolio:holdings")

    def verify_transactions_delivery(self, token: str, *, portfolio_id: str, transactions: list[tuple[str, str]], account_scope: str, not_found: bool = False) -> bool:
        return self._verify_portfolio_rows_delivery(token, portfolio_id=portfolio_id, rows=transactions,
            account_scope=account_scope, not_found=not_found, model=PortfolioTransactionORM, read_scope="portfolio:ledger")

    def verify_correction_delivery(self, token: str, *, tool: str, result: dict, operation_id: str | None = None) -> bool:
        from backend.agent_tools.corrections import (PortfolioCorrections, CorrectionReview, CorrectionResult,
            VOID, AMEND, TOOLS)
        from backend.models import AgentMutationReceipt
        review = tool == "portfolio_operation_correction_review"
        lookup = tool == "portfolio_correction_operation_get"
        try:
            if not review and not lookup and tool not in {VOID, AMEND}: return False
            delivered = (CorrectionReview if review else CorrectionResult).model_validate(result)
            original_tool = VOID if review or delivered.status == "not_found" else delivered.receipt.tool
            service = PortfolioCorrections(self)
            store = service.stores[original_tool]
            initial = store._preflight(token)
            with self.sessions.begin() as db:
                principal = store._locked(db, token, initial)
                if review:
                    current = service.review_in_session(db, principal.owner_id, principal.portfolio_ids,
                        str(delivered.portfolio_id), str(delivered.transaction_id))
                    return current == delivered
                if delivered.status == "not_found":
                    if not lookup or operation_id is None: return False
                    existing = db.get(AgentMutationReceipt, (principal.owner_id, operation_id))
                    return existing is None or existing.tool not in {VOID, AMEND}
                receipt = delivered.receipt
                if receipt.operation_id != operation_id or (not lookup and receipt.tool != tool): return False
                stored = db.get(AgentMutationReceipt, (principal.owner_id, receipt.operation_id))
                if stored is None or any(getattr(stored, key) != getattr(receipt, key) for key in
                        ("tool", "target_id", "result_code", "record_id", "resource_revision", "committed_at")): return False
                service.authorize(db, principal, receipt.target_id)
                row, change = service.original_change(db, principal.owner_id, receipt.target_id)
                store._verify(db, token)
                return (row["operation_id"] == receipt.operation_id and TOOLS[row["action"]] == receipt.tool
                    and row["actor"] == stored.actor_client_id and change == delivered.correction)
        except Exception: return False

    def verify_funded_base_delivery(self, token: str, *, tool: str, result: dict) -> bool:
        from backend.agent_tools.funded_base import SCOPES, TOOL, FundedBases, FundedBaseReview, FundedBaseResult
        from backend.models import AgentMutationReceipt
        review=tool=="portfolio_funded_base_review"
        try:delivered=(FundedBaseReview if review else FundedBaseResult).model_validate(result)
        except Exception:return False
        with self.sessions.begin() as db:
            principal=self.verify_access_in_session(db,token,resource=self.settings.resource,required_scopes=SCOPES)
            if principal is None:return False
            if review:
                expected="all_owned_current_and_future" if principal.portfolio_ids is None else "selected_owned"
                if delivered.account_scope!=expected:return False
                if delivered.status=="not_found":return True
                current=FundedBases.review_in_session(db,principal.owner_id,principal.portfolio_ids,str(delivered.portfolio_id))
                return current==delivered
            if tool not in {TOOL,"portfolio_funded_base_operation_get"}:return False
            if delivered.status=="not_found":return tool=="portfolio_funded_base_operation_get"
            receipt=delivered.receipt
            stored=db.get(AgentMutationReceipt,(principal.owner_id,receipt.operation_id))
            if stored is None or any(getattr(stored,key)!=getattr(receipt,key) for key in
                    ("tool","target_id","result_code","record_id","resource_revision","committed_at")):return False
            try:
                FundedBases.authorize(db,principal,receipt.target_id)
                row,original=FundedBases.original_change(db,principal.owner_id,receipt.target_id)
            except Exception:return False
            return (row["resulting_settings_revision"]==receipt.resource_revision
                and row["result_code"]==receipt.result_code and original==delivered.change)

    def verify_cash_recovery_delivery(self, token: str, *, tool: str, result: dict) -> bool:
        from backend.agent_tools.cash_recovery import SCOPES, TOOL, CashRecoveries, CashRecoveryResult
        from backend.models import AgentMutationReceipt
        try:delivered=CashRecoveryResult.model_validate(result)
        except Exception:return False
        with self.sessions.begin() as db:
            principal=self.verify_access_in_session(db,token,resource=self.settings.resource,required_scopes=SCOPES)
            if principal is None:return False
            if delivered.status=="not_found":return tool=="portfolio_opening_cash_operation_get"
            if tool not in {TOOL,"portfolio_opening_cash_operation_get"}:return False
            receipt=delivered.receipt
            stored=db.get(AgentMutationReceipt,(principal.owner_id,receipt.operation_id))
            if stored is None or any(getattr(stored,key)!=getattr(receipt,key) for key in
                    ("tool","target_id","result_code","record_id","resource_revision","committed_at")):return False
            try:
                CashRecoveries.authorize(db,principal,receipt.target_id)
                row,original=CashRecoveries.original_change(db,principal.owner_id,receipt.target_id)
            except Exception:return False
            return (row["revision"]==receipt.resource_revision and row["result_code"]==receipt.result_code
                and original==delivered.change)

    def verify_cash_review_delivery(self, token: str, *, result: dict) -> bool:
        from backend.agent_tools.cash_review import SCOPES, CashReviewReads, CashReviewResult
        try: delivered=CashReviewResult.model_validate(result)
        except Exception:return False
        with self.sessions.begin() as db:
            principal=self.verify_access_in_session(db,token,resource=self.settings.resource,required_scopes=SCOPES)
            if principal is None:return False
            expected="all_owned_current_and_future" if principal.portfolio_ids is None else "selected_owned"
            if delivered.account_scope!=expected:return False
            if delivered.status=="not_found":return True  # No source fields are allowed.
            current=CashReviewReads.read_in_session(db,principal.owner_id,principal.portfolio_ids,str(delivered.portfolio_id))
            return current.model_dump(exclude={"checked_at"})==delivered.model_dump(exclude={"checked_at"})

    def verify_opening_evidence_delivery(self, token: str, *, portfolio_id: str, transaction_id: str, has_evidence: bool, account_scope: str, not_found: bool = False) -> bool:
        return self._verify_portfolio_rows_delivery(token, portfolio_id=portfolio_id,
            rows=[(transaction_id, portfolio_id)] if has_evidence else [], account_scope=account_scope,
            not_found=not_found, model=PortfolioTransactionORM, read_scope="portfolio:evidence", source_type="opening")

    def _verify_portfolio_rows_delivery(self, token, *, portfolio_id, rows, account_scope, not_found, model, read_scope, source_type=None):
        # Named callers fix the source policy; neither model nor scope is an MCP argument.
        if len(rows) > 20:
            return False
        with self.sessions.begin() as db:
            principal = self.verify_access_in_session(db, token, resource=self.settings.resource,
                required_scopes=frozenset({"connection:read", "portfolio:read", read_scope}))
            if principal is None:
                return False
            expected_scope = "all_owned_current_and_future" if principal.portfolio_ids is None else "selected_owned"
            if account_scope != expected_scope:
                return False
            # Missing/foreign/unapproved targets must remain indistinguishable.
            if not_found and not rows:
                return True
            if principal.portfolio_ids is not None and portfolio_id not in principal.portfolio_ids:
                return False
            if not db.scalar(select(PortfolioORM.id).where(PortfolioORM.id == portfolio_id, PortfolioORM.user_id == principal.owner_id)):
                return False
            if any(parent != portfolio_id for _, parent in rows):
                return False
            targets = {identifier for identifier, _ in rows}
            source_query = select(model.id).join(PortfolioORM,
                PortfolioORM.id == model.portfolio_id).where(PortfolioORM.user_id == principal.owner_id,
                PortfolioORM.id == portfolio_id, model.id.in_(targets))
            if source_type is not None: source_query=source_query.where(model.type==source_type)
            current=set(db.scalars(source_query))
            return current == targets

    def list_grants(self, *, owner_id: str, limit: int = 50, offset: int = 0) -> list[GrantView]:
        if type(limit) is not int or type(offset) is not int or not 1 <= limit <= 100 or not 0 <= offset <= 10000:
            raise OAuthError("invalid_request")
        with self.sessions.begin() as db:
            grants = db.scalars(select(OAuthGrant).where(OAuthGrant.user_id == owner_id)
                .order_by(OAuthGrant.created_at.desc(), OAuthGrant.id).limit(limit).offset(offset))
            return [GrantView(g.id, g.client_id, g.name, tuple(g.scopes), tuple(g.portfolio_ids) if g.portfolio_ids is not None else None,
                              g.created_at, g.expires_at, g.revoked_at) for g in grants]

    def revoke_grant(self, *, owner_id: str, grant_id: str) -> bool:
        now = self._now()
        with self.sessions.begin() as db:
            count = db.execute(update(OAuthGrant).where(OAuthGrant.id == grant_id,
                OAuthGrant.user_id == owner_id, OAuthGrant.revoked_at.is_(None)
            ).values(revoked_at=now, revision=OAuthGrant.revision + 1)).rowcount
            if count:
                self._audit(db, grant_id, "grant_revoked", now)
            return bool(count)
