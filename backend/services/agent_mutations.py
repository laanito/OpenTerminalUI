"""Internal transaction/receipt foundation. Not a generic MCP execution surface.

Only trusted synchronous domain callbacks may use the supplied Session. They must
not commit, perform network IO, use another connection or bypass domain revisions.
No runtime write tool or browser-consent capability is enabled by this module.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import re
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import event, update, select, func

from backend.models.agent_mutation import AgentMutationEvent, AgentMutationReceipt
from backend.models.oauth import OAuthClient
from backend.models.user import User
from backend.services.oauth.store import OAuthError

MutationTool = Literal["portfolio_operation_void", "portfolio_operation_amend", "portfolio_create_funded", "portfolio_funded_base_set", "portfolio_opening_cash_recover", "portfolio_base_currency_set", "portfolio_currency_repair", "portfolio_opening_evidence_repair", "notes_upsert_external", "journal_create", "journal_update", "journal_close", "journal_reopen", "journal_delete", "journal_import", "portfolio_create", "portfolio_update", "portfolio_delete", "portfolio_operation_record"]
TOOL = "notes_upsert_external"
REQUIRED_SCOPES = frozenset({"connection:read", "notes:write"})
_OPERATION_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}\Z")
MAX_REQUEST_BYTES = 65536
MAX_OWNER_RECEIPTS = 10000
MAX_OWNER_WRITES_PER_MINUTE = 30
# Server-selected, fixed policies. No client-supplied action/callback surface.
POLICIES = {
    "portfolio_operation_void": (frozenset({"connection:read", "portfolio:read", "portfolio:ledger", "portfolio:operations:correct"}), frozenset({"updated"})),
    "portfolio_operation_amend": (frozenset({"connection:read", "portfolio:read", "portfolio:ledger", "portfolio:operations:correct", "portfolio:operations:write"}), frozenset({"updated"})),
    "portfolio_create_funded": (frozenset({"connection:read", "portfolio:read", "portfolio:accounts:funded:create"}), frozenset({"created"})),
    "portfolio_funded_base_set": (frozenset({"connection:read", "portfolio:read", "portfolio:base:funded:write"}), frozenset({"updated", "unchanged"})),
    "portfolio_opening_cash_recover": (frozenset({"connection:read", "portfolio:read", "portfolio:cash:evidence", "portfolio:cash:evidence:write"}), frozenset({"updated", "unchanged"})),
    "portfolio_base_currency_set": (frozenset({"connection:read", "portfolio:read", "portfolio:base:write"}), frozenset({"updated", "unchanged"})),
    "portfolio_currency_repair": (frozenset({"connection:read", "portfolio:read", "portfolio:currency:write"}), frozenset({"updated", "unchanged"})),
    "portfolio_opening_evidence_repair": (frozenset({"connection:read", "portfolio:read", "portfolio:evidence", "portfolio:evidence:write"}), frozenset({"updated"})),
    "portfolio_operation_record": (frozenset({"connection:read", "portfolio:read", "portfolio:operations:write"}), frozenset({"created"})),
    "portfolio_delete": (frozenset({"connection:read", "portfolio:read", "portfolio:accounts:delete"}), frozenset({"deleted"})),
    "portfolio_create": (frozenset({"connection:read", "portfolio:read", "portfolio:accounts:write"}), frozenset({"created"})),
    "portfolio_update": (frozenset({"connection:read", "portfolio:read", "portfolio:accounts:write"}), frozenset({"updated", "unchanged"})),
    "notes_upsert_external": (REQUIRED_SCOPES, frozenset({"created", "updated", "unchanged"})),
    "journal_create": (frozenset({"connection:read", "journal:read", "journal:write"}), frozenset({"created"})),
    "journal_update": (frozenset({"connection:read", "journal:read", "journal:write"}), frozenset({"updated", "unchanged"})),
    "journal_close": (frozenset({"connection:read", "journal:read", "journal:write"}), frozenset({"updated"})),
    "journal_reopen": (frozenset({"connection:read", "journal:read", "journal:write"}), frozenset({"updated"})),
    "journal_delete": (frozenset({"connection:read", "journal:read", "journal:delete"}), frozenset({"deleted"})),
    "journal_import": (frozenset({"connection:read", "journal:read", "journal:write"}), frozenset({"imported"})),
}


class MutationError(RuntimeError):
    code = "mutation_error"
    def __init__(self): super().__init__(self.code)


class MutationDenied(MutationError): code = "not_authorized"
class MutationConflict(MutationError): code = "operation_identity_conflict"
class RevisionConflict(MutationError): code = "resource_revision_conflict"
class MutationContractError(MutationError): code = "domain_transaction_contract"
class MutationOutcomeUnknown(MutationError): code = "outcome_unknown"
class MutationAdmissionLimited(MutationError): code = "mutation_admission_limited"


class MutationOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    result_code: Literal["created", "updated", "unchanged", "deleted", "imported"]
    record_id: int | None = Field(default=None, ge=1, le=2147483647, strict=True, description="Original legacy integer locator, when applicable. It can be reused after deletion; target_id is the durable resource UUID.")
    resource_revision: int = Field(ge=1, le=9223372036854775807, strict=True, description="Original resulting account-settings, stored-entry, non-cash opening-evidence or opening-cash evidence revision, last removed settings/entry version for account/Journal deletion, or immutable original-outcome manifest version 1 for Journal import/Portfolio operation recording/correction/currency repair. Recovery returns the original value, not the current source revision.")


class MutationReceipt(MutationOutcome):
    operation_id: str
    tool: MutationTool = TOOL
    target_id: str
    committed_at: int
    replayed: bool = Field(description="True means an existing committed receipt was returned. No domain mutation was repeated or re-committed.")
    persistence: Literal["committed"] = "committed"
    result_semantics: Literal["original_committed_outcome_not_current_state"] = "original_committed_outcome_not_current_state"


def _operation_id(value):
    if not isinstance(value, str) or not _OPERATION_ID.fullmatch(value):
        raise ValueError("Invalid bounded operation ID")
    return value


def _request_hash(target_id, payload, *, tool=TOOL):
    try:
        if not isinstance(target_id, str) or str(UUID(target_id)) != target_id or not isinstance(payload, dict):
            raise ValueError
        stack, nodes, size = [(payload, 0)], 0, 0
        while stack:
            value, depth = stack.pop(); nodes += 1
            if nodes > 4096 or depth > 16: raise ValueError
            if isinstance(value, dict):
                if len(value) > 4096: raise ValueError
                if any(not isinstance(k, str) or not 1 <= len(k) <= 128 for k in value): raise ValueError
                size += sum(len(k.encode("utf-8")) + 4 for k in value)
                stack.extend((v, depth+1) for v in value.values())
            elif isinstance(value, list):
                if len(value) > 4096: raise ValueError
                stack.extend((v, depth+1) for v in value)
            elif isinstance(value, str):
                if len(value) > MAX_REQUEST_BYTES: raise ValueError
                size += len(value.encode("utf-8"))
            elif type(value) is int and value.bit_length() > 256: raise ValueError
            elif value is not None and type(value) not in (str, bool, int, float): raise ValueError
            if size > MAX_REQUEST_BYTES: raise ValueError
        encoded = json.dumps({"version": 1, "tool": tool, "target_id": target_id, "request": payload},
            sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
        if len(encoded) > MAX_REQUEST_BYTES: raise ValueError
    except (ValueError, TypeError, UnicodeError, OverflowError, RecursionError):
        raise ValueError("Invalid bounded canonical mutation request") from None
    return hashlib.sha256(encoded).hexdigest(), json.loads(encoded)["request"]


def _domain_call(db, callback, *args):
    if not callable(callback) or inspect.iscoroutinefunction(callback): raise MutationContractError()
    def no_commit(session):
        if not session.in_nested_transaction(): raise MutationContractError()
    def no_root_commit(connection):
        # A failed Connection.commit event can still deactivate SQLAlchemy's
        # root transaction. Explicitly roll back the DBAPI transaction before
        # rejecting it so dirty writes cannot survive in the pooled connection.
        connection.connection.rollback()
        raise MutationContractError()
    connection = db.connection()
    event.listen(db, "before_commit", no_commit)
    event.listen(connection, "commit", no_root_commit)
    try:
        result = callback(db, *args)
        if inspect.isawaitable(result):
            if inspect.iscoroutine(result): result.close()
            raise MutationContractError()
        if not db.in_transaction(): raise MutationContractError()
        return result
    finally:
        event.remove(db, "before_commit", no_commit)
        event.remove(connection, "commit", no_root_commit)


class AgentMutationStore:
    def __init__(self, oauth, *, tool=TOOL):
        if tool not in POLICIES:
            raise ValueError("Unknown internal mutation policy")
        self.tool = tool
        self.required_scopes, self.result_codes = POLICIES[tool]
        self.oauth, self.sessions = oauth, oauth.sessions

    def _preflight(self, token):
        try:
            principal = self.oauth.verify_access(token, resource=self.oauth.settings.resource, required_scopes=self.required_scopes)
        except Exception:
            raise MutationOutcomeUnknown() from None
        if principal is None: raise MutationDenied()
        return principal

    def _locked(self, db, token, initial):
        # Independent transaction per operation. SQLite claims its writer before
        # reads; PG serializes owners across grants, then client and grant changes.
        if db.get_bind().dialect.name == "sqlite": db.connection().exec_driver_sql("BEGIN IMMEDIATE")
        if db.execute(update(User).where(User.id == initial.owner_id).values(hashed_password=User.hashed_password)).rowcount != 1:
            raise MutationDenied()
        if db.execute(update(OAuthClient).where(OAuthClient.id == initial.client_id,
                OAuthClient.disabled_at.is_(None)).values(name=OAuthClient.name)).rowcount != 1:
            raise MutationDenied()
        try:
            self.oauth._grant(db, initial.grant_id, initial.client_id, self.oauth.settings.resource, self.oauth._now())
        except OAuthError:
            raise MutationDenied() from None
        db.expire_all()
        return self._verify(db, token)

    def _verify(self, db, token):
        principal = self.oauth.verify_access_in_session(db, token, resource=self.oauth.settings.resource, required_scopes=self.required_scopes)
        if principal is None: raise MutationDenied()
        return principal

    @staticmethod
    def _authorize(db, callback, principal, target_id):
        # Fail closed if a boolean-style guard is accidentally supplied.
        if _domain_call(db, callback, principal, target_id) is not None:
            raise MutationContractError()

    def _audit(self, db, principal, operation_id, kind):
        # Keep the first event of each kind per operation. Retries/receipt polls
        # must not grow metadata without bound or exhaust recovery capacity.
        if db.scalar(select(AgentMutationEvent.id).where(AgentMutationEvent.user_id == principal.owner_id,
                AgentMutationEvent.operation_id == operation_id, AgentMutationEvent.kind == kind).limit(1)):
            return
        db.add(AgentMutationEvent(id=str(uuid4()), user_id=principal.owner_id, operation_id=operation_id,
            tool=self.tool, kind=kind, actor_client_id=principal.client_id, actor_grant_id=principal.grant_id, created_at=self.oauth._now()))

    def _view(self, row, replayed):
        return MutationReceipt(operation_id=row.operation_id, tool=row.tool, target_id=row.target_id, record_id=row.record_id,
            result_code=row.result_code, resource_revision=row.resource_revision, committed_at=row.committed_at, replayed=replayed)

    def execute(self, token, *, operation_id, target_id, payload, authorize_target, apply):
        operation_id = _operation_id(operation_id)
        request_hash, request = _request_hash(target_id, payload, tool=self.tool)
        initial = self._preflight(token)
        conflict = False
        try:
            with self.sessions.begin() as db:
                principal = self._locked(db, token, initial)
                self._authorize(db, authorize_target, principal, target_id)
                stored = db.get(AgentMutationReceipt, (principal.owner_id, operation_id))
                if stored is not None:
                    if stored.tool != self.tool or stored.target_id != target_id or stored.request_hash != request_hash:
                        self._audit(db, principal, operation_id, "conflict")
                        conflict = True
                    else:
                        result = self._view(stored, True)
                        self._audit(db, principal, operation_id, "replayed")
                else:
                    total = db.scalar(select(func.count()).select_from(AgentMutationReceipt).where(AgentMutationReceipt.user_id == principal.owner_id))
                    recent = db.scalar(select(func.count()).select_from(AgentMutationEvent).where(AgentMutationEvent.user_id == principal.owner_id,
                        AgentMutationEvent.kind == "applied", AgentMutationEvent.created_at > self.oauth._now() - 60))
                    if total >= MAX_OWNER_RECEIPTS or recent >= MAX_OWNER_WRITES_PER_MINUTE:
                        raise MutationAdmissionLimited()
                    outcome = _domain_call(db, apply, principal, target_id, request)
                    if type(outcome) is not MutationOutcome: raise MutationContractError()
                    try:
                        outcome = MutationOutcome.model_validate(outcome.model_dump())
                    except ValueError:
                        raise MutationContractError() from None
                    if outcome.result_code not in self.result_codes:
                        raise MutationContractError()
                    needs_record_id = self.tool in {"journal_create", "journal_update", "journal_close", "journal_reopen", "journal_delete"}
                    if needs_record_id != (outcome.record_id is not None):
                        raise MutationContractError()
                    db.flush()
                    stored = AgentMutationReceipt(user_id=principal.owner_id, operation_id=operation_id,
                        tool=self.tool, target_id=target_id, request_hash=request_hash, result_code=outcome.result_code, record_id=outcome.record_id,
                        resource_revision=outcome.resource_revision, actor_client_id=principal.client_id,
                        actor_grant_id=principal.grant_id, committed_at=self.oauth._now())
                    db.add(stored)
                    self._audit(db, principal, operation_id, "applied")
                    result = self._view(stored, False)
                self._verify(db, token)
            if conflict: raise MutationConflict()
            return result
        except MutationError:
            raise
        except Exception:
            # Never translate a database/transport error into proof of rollback.
            raise MutationOutcomeUnknown() from None

    def lookup(self, token, *, operation_id, authorize_target):
        operation_id = _operation_id(operation_id)
        initial = self._preflight(token)
        try:
            with self.sessions.begin() as db:
                principal = self._locked(db, token, initial)
                stored = db.get(AgentMutationReceipt, (principal.owner_id, operation_id))
                if stored is None or stored.tool != self.tool:
                    self._verify(db, token)
                    return None
                self._authorize(db, authorize_target, principal, stored.target_id)
                result = self._view(stored, True)
                self._audit(db, principal, operation_id, "looked_up")
                self._verify(db, token)
            return result
        except MutationError:
            raise
        except Exception:
            raise MutationOutcomeUnknown() from None
