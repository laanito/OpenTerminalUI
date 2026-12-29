"""Persist validated requests; an authenticated same-browser review precedes consent."""
from dataclasses import dataclass, field
import secrets
import hashlib
import hmac
from uuid import uuid4
from urllib.parse import urlencode

from sqlalchemy import delete, func, or_, select, update
from backend.models.oauth import OAuthClient, OAuthConsentRequest
from backend.models.user import User
from backend.models import PortfolioORM
from backend.services.portfolio_accounts import owned_accounts
from backend.auth.jwt import browser_credential_version
from backend.services.oauth.store import OAuthError, OAuthStore, _CHALLENGE, digest

OPTIONAL_SCOPES = frozenset({"market:read", "market:history", "market:technical", "research:notes", "journal:read", "notes:write", "journal:write", "journal:delete", "portfolio:read", "portfolio:holdings", "portfolio:ledger", "portfolio:evidence", "portfolio:evidence:write", "portfolio:currency:write", "portfolio:base:write", "portfolio:base:funded:write", "portfolio:cash:evidence", "portfolio:cash:evidence:write", "portfolio:report", "portfolio:accounts:write", "portfolio:accounts:funded:create", "portfolio:accounts:delete", "portfolio:operations:write", "portfolio:operations:correct"})


@dataclass(frozen=True)
class ConsentPortfolio:
    id: str
    name: str


@dataclass(frozen=True)
class ConsentReview:
    client_name: str
    redirect_uri: str
    scopes: tuple[str, ...]
    expires_at: int
    csrf_token: str = field(repr=False)
    available_scopes: tuple[str, ...] = ()
    portfolio_options: tuple[ConsentPortfolio, ...] = ()
    portfolio_has_more: bool = False


class ConsentStore(OAuthStore):
    def begin_authorization(self, *, client_id: str, redirect_uri: str, resource: str,
                            scope: str, state: str, challenge: str, browser: str) -> str:
        scopes = self._scopes(scope.split())
        if {"journal:write", "journal:delete"} & set(scopes) and "journal:read" not in scopes:
            raise OAuthError("invalid_scope")
        if "portfolio:cash:evidence:write" in scopes and "portfolio:cash:evidence" not in scopes:
            raise OAuthError("invalid_scope")
        if "portfolio:evidence:write" in scopes and "portfolio:evidence" not in scopes:
            raise OAuthError("invalid_scope")
        if "portfolio:operations:correct" in scopes and "portfolio:ledger" not in scopes:
            raise OAuthError("invalid_scope")
        if {"portfolio:holdings", "portfolio:ledger", "portfolio:evidence", "portfolio:evidence:write", "portfolio:currency:write", "portfolio:base:write", "portfolio:base:funded:write", "portfolio:cash:evidence", "portfolio:cash:evidence:write", "portfolio:report", "portfolio:accounts:write", "portfolio:accounts:funded:create", "portfolio:accounts:delete", "portfolio:operations:write", "portfolio:operations:correct"} & set(scopes) and "portfolio:read" not in scopes:
            raise OAuthError("invalid_scope")
        if resource != self.settings.resource or not _CHALLENGE.fullmatch(challenge):
            raise OAuthError("invalid_request")
        if not state or len(state) > 512 or not state.isascii() or any(ord(c) < 32 or ord(c) == 127 for c in state):
            raise OAuthError("invalid_request")
        browser_hash, now, request_id = digest(browser), self._now(), str(uuid4())
        with self.sessions.begin() as db:
            # Serialize admission per registered client, bounding unauthenticated
            # pending storage. Clients cannot enroll themselves through this API.
            if db.execute(update(OAuthClient).where(OAuthClient.id == client_id,
                OAuthClient.disabled_at.is_(None)).values(name=OAuthClient.name)).rowcount != 1:
                raise OAuthError("invalid_client")
            client = db.get(OAuthClient, client_id)
            if redirect_uri not in client.redirect_uris or not set(scopes) <= set(client.scopes):
                raise OAuthError("invalid_request")
            db.execute(delete(OAuthConsentRequest).where(OAuthConsentRequest.client_id == client_id, OAuthConsentRequest.expires_at <= now))
            if db.scalar(select(func.count()).select_from(OAuthConsentRequest).where(OAuthConsentRequest.client_id == client_id)) >= 1000:
                raise OAuthError("temporarily_unavailable")
            db.add(OAuthConsentRequest(id=request_id, client_id=client_id, browser_digest=browser_hash,
                owner_id=None, csrf_digest=None, issuer=self.settings.issuer, resource=resource,
                redirect_uri=redirect_uri, challenge=challenge, state=state, scopes=scopes,
                expires_at=now + self.settings.code_ttl, consumed_at=None))
        return request_id

    def _pending(self, db, request_id, owner_id, browser, *, claim=False):
        now = self._now()
        conditions = [OAuthConsentRequest.id == request_id, OAuthConsentRequest.browser_digest == digest(browser),
            OAuthConsentRequest.issuer == self.settings.issuer, OAuthConsentRequest.resource == self.settings.resource,
            OAuthConsentRequest.expires_at > now, OAuthConsentRequest.consumed_at.is_(None),
            or_(OAuthConsentRequest.owner_id.is_(None), OAuthConsentRequest.owner_id == owner_id) if claim else OAuthConsentRequest.owner_id == owner_id]
        if not db.get(User, owner_id):
            raise OAuthError("access_denied")
        if db.execute(update(OAuthConsentRequest).where(*conditions).values(owner_id=owner_id)).rowcount != 1:
            raise OAuthError("invalid_request")
        saved = db.get(OAuthConsentRequest, request_id, populate_existing=True)
        if saved.expires_at <= self._now():
            raise OAuthError("invalid_request")
        client = db.get(OAuthClient, saved.client_id)
        if not client or client.disabled_at is not None or saved.redirect_uri not in client.redirect_uris or not set(saved.scopes) <= set(client.scopes):
            raise OAuthError("invalid_request")
        return saved, client

    def review(self, *, request_id: str, owner_id: str, browser: str) -> ConsentReview:
        # Stable for repeated/StrictMode reviews without storing the raw value.
        csrf = hmac.new(browser.encode(), f"{request_id}:{owner_id}".encode(), hashlib.sha256).hexdigest()
        with self.sessions.begin() as db:
            saved, client = self._pending(db, request_id, owner_id, browser, claim=True)
            saved.csrf_digest = digest(csrf)
            available = tuple(sorted(set(saved.scopes) | (set(client.scopes) & OPTIONAL_SCOPES)))
            rows = owned_accounts(db, owner_id).with_entities(PortfolioORM.id, func.substr(PortfolioORM.name, 1, 128)).order_by(PortfolioORM.id).limit(101).all() if "portfolio:read" in available else []
            return ConsentReview(client.name, saved.redirect_uri, tuple(saved.scopes), saved.expires_at, csrf,
                available, tuple(ConsentPortfolio(row[0], row[1]) for row in rows[:100]), len(rows)>100)

    def decide(self, *, request_id: str, owner_id: str, browser: str, csrf_token: str, approve: bool, name: str, credential_version: str, scopes: list[str] | None = None, portfolio_ids: list[str] | None = None, all_portfolios: bool = False) -> str:
        with self.sessions.begin() as db:
            # Same lock order as verified password replacement: owner, then
            # pending request/grant. A stale browser cannot re-grant after reset.
            if db.execute(update(User).where(User.id == owner_id).values(hashed_password=User.hashed_password)).rowcount != 1:
                raise OAuthError("access_denied")
            user = db.get(User, owner_id, populate_existing=True)
            if not isinstance(credential_version, str) or len(credential_version) != 64 or not credential_version.isascii() or not secrets.compare_digest(credential_version, browser_credential_version(user.id, user.hashed_password)):
                raise OAuthError("access_denied")
            saved, client = self._pending(db, request_id, owner_id, browser)
            if saved.csrf_digest is None or not secrets.compare_digest(saved.csrf_digest, digest(csrf_token)):
                raise OAuthError("access_denied")
            saved.consumed_at = self._now()
            params = {"state": saved.state, "iss": self.settings.issuer}
            if approve:
                granted = saved.scopes if scopes is None else self._scopes(scopes)
                if {"journal:write", "journal:delete"} & set(granted) and "journal:read" not in granted:
                    raise OAuthError("invalid_scope")
                if "portfolio:cash:evidence:write" in granted and "portfolio:cash:evidence" not in granted:
                    raise OAuthError("invalid_scope")
                if "portfolio:evidence:write" in granted and "portfolio:evidence" not in granted:
                    raise OAuthError("invalid_scope")
                if "portfolio:operations:correct" in granted and "portfolio:ledger" not in granted:
                    raise OAuthError("invalid_scope")
                if {"portfolio:holdings", "portfolio:ledger", "portfolio:evidence", "portfolio:evidence:write", "portfolio:currency:write", "portfolio:base:write", "portfolio:base:funded:write", "portfolio:cash:evidence", "portfolio:cash:evidence:write", "portfolio:report", "portfolio:accounts:write", "portfolio:accounts:funded:create", "portfolio:accounts:delete", "portfolio:operations:write", "portfolio:operations:correct"} & set(granted) and "portfolio:read" not in granted:
                    raise OAuthError("invalid_scope")
                allowed = set(saved.scopes) | (set(client.scopes) & OPTIONAL_SCOPES)
                if not set(granted) <= allowed or (scopes is not None and "connection:read" not in granted):
                    raise OAuthError("invalid_scope")
                if type(all_portfolios) is not bool or (all_portfolios and portfolio_ids):
                    raise OAuthError("invalid_request")
                if "portfolio:read" not in granted and (all_portfolios or portfolio_ids):
                    raise OAuthError("invalid_scope")
                if "portfolio:read" in granted and not all_portfolios and not portfolio_ids:
                    raise OAuthError("invalid_request")
                grant_id = self._create_grant(db, owner_id=owner_id, client_id=client.id,
                    name=name, scopes=granted, portfolio_ids=None if all_portfolios else (portfolio_ids or []))
                params["code"] = self._issue_code(db, owner_id=owner_id, grant_id=grant_id,
                    client_id=client.id, resource=saved.resource, redirect_uri=saved.redirect_uri, challenge=saved.challenge)
            else:
                params["error"] = "access_denied"
            return saved.redirect_uri + "?" + urlencode(params)
