"""Internal owner-scoped legacy evidence writer. Callers own authority/transaction.

No public route/tool, commits, provider calls or financial source conversion.
Outcomes are flushed, not acknowledged as committed until the caller commits.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import date, datetime, timezone
from uuid import NAMESPACE_URL, uuid5

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select, update

from backend.models import PortfolioORM as Account, PortfolioCashRecovery as Recovery, User
from backend.services.forex_service import SUPPORTED_CURRENCIES
from backend.services.portfolio_accounts import PortfolioAccountError, invalidate_account_research

MAX_REVISION = 9223372036854775807


def recovery_manifest_id(owner_id: str, operation_id: str) -> str:
    """Server-selected stable target for future shared mutation-receipt wrapping."""
    return str(uuid5(NAMESPACE_URL, f"otui:opening-cash-recovery:v1:{owner_id}:{operation_id}"))


class RecoveryError(PortfolioAccountError):
    pass


class RecoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    expected_revision: int = Field(ge=0, le=MAX_REVISION)
    source_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    currency: str
    boundary_date: date
    provenance: str = Field(min_length=1, max_length=2000)
    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("currency")
    @classmethod
    def supported_unit(cls, value):
        if value not in SUPPORTED_CURRENCIES:
            raise ValueError("Explicit supported currency required")
        return value

    @field_validator("provenance", "reason")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("Nonblank documented evidence required")
        return value  # No silent narrative normalization/truncation.


def _lock_owner(db, owner):
    connection = db.connection()
    if connection.dialect.name == "sqlite" and not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
    if db.scalar(select(User.id).where(User.id == owner).with_for_update()) is None:
        raise RecoveryError(404, "Portfolio not found")


def _bounded(row, limits):
    for key, maximum in limits.items():
        value = row[key]
        if value is not None and (not isinstance(value, str) or len(value) > maximum):
            raise RecoveryError(409, "Opening cash evidence is unavailable")
    return row


def _record(db, owner, *, identity=None, operation_id=None, portfolio_id=None):
    if identity is None and operation_id is None:
        raise ValueError("An exact recovery identity is required")
    columns = [func.substr(c, 1, c.type.length + 1).label(c.name)
               if getattr(c.type, "length", None) else c for c in Recovery.__table__.columns]
    query = select(*columns).where(Recovery.user_id == owner)
    if identity is not None:
        query = query.where(Recovery.id == identity)
    if operation_id is not None:
        query = query.where(Recovery.operation_id == operation_id)
    if portfolio_id is not None:
        query = query.where(Recovery.portfolio_id == portfolio_id)
    row = db.execute(query).mappings().first()
    return None if row is None else _bounded(dict(row), {c.name: c.type.length for c in Recovery.__table__.columns if getattr(c.type, "length", None)})


def _source(db, owner, portfolio_id):
    columns = [Account.id, Account.revision, Account.starting_cash, Account.created_at,
        func.substr(Account.currency, 1, 9).label("currency"),
        Account.opening_cash_recorded_amount,
        func.substr(Account.opening_cash_recorded_currency, 1, 9).label("opening_cash_recorded_currency"),
        Account.opening_cash_recorded_at,
        func.substr(Account.opening_cash_recovery_id, 1, 37).label("opening_cash_recovery_id")]
    row = db.execute(select(*columns).where(Account.id == portfolio_id, Account.user_id == owner)
                     .with_for_update()).mappings().first()
    if row is None:
        raise RecoveryError(404, "Portfolio not found")
    row = _bounded(dict(row), {"currency": 8, "opening_cash_recorded_currency": 8, "opening_cash_recovery_id": 36})
    amount = row["starting_cash"]
    if (type(amount) not in (int, float) or not math.isfinite(amount) or amount < 0
            or row["currency"] not in SUPPORTED_CURRENCIES
            or type(row["revision"]) is not int or not 1 <= row["revision"] <= MAX_REVISION):
        raise RecoveryError(409, "Opening cash evidence is unavailable")
    if any(row[key] is not None for key in ("opening_cash_recorded_amount", "opening_cash_recorded_currency", "opening_cash_recorded_at")):
        raise RecoveryError(409, "Creation capture cannot be replaced by legacy recovery")
    identity = row["opening_cash_recovery_id"]
    if identity is not None and not identity:
        raise RecoveryError(409, "Opening cash evidence is unavailable")
    current = _record(db, owner, identity=identity, portfolio_id=portfolio_id) if identity else None
    if identity and (current is None or current["result_code"] != "updated" or current["amount"] != amount
                     or type(current["revision"]) is not int or not 1 <= current["revision"] <= MAX_REVISION):
        raise RecoveryError(409, "Opening cash evidence is unavailable")
    return row, current


def _fingerprint(owner, portfolio_id, source, current):
    value = json.dumps([owner, portfolio_id, source, current], sort_keys=True,
        separators=(",", ":"), ensure_ascii=False, allow_nan=False, default=lambda v: v.isoformat())
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def review_recovery(db, owner_id: str, portfolio_id: str):
    """One locked, bounded source read; no persisted approval or ledger clock."""
    _lock_owner(db, owner_id)
    source, current = _source(db, owner_id, portfolio_id)
    return dict(portfolio_id=portfolio_id, amount=source["starting_cash"], currency=source["currency"],
        created_at=source["created_at"], settings_revision=source["revision"],
        evidence_revision=current["revision"] if current else 0,
        source_fingerprint=_fingerprint(owner_id, portfolio_id, source, current), evidence=current)


def _outcome(row, *, replayed):
    return dict(target_id=row["id"], portfolio_id=row["portfolio_id"], result_code=row["result_code"],
        resource_revision=row["revision"], prior_revision=row["prior_revision"],
        prior_id=row["prior_id"], amount=row["amount"], currency=row["currency"],
        boundary_date=row["boundary_date"], provenance=row["provenance"], reason=row["reason"],
        actor=row["actor"], recorded_at=row["recorded_at"], replayed=replayed,
        result_semantics="original_outcome_not_current_state")


def recovery_operation_get(db, owner_id: str, operation_id: str):
    """Original outcome only. Caller must enforce current original-target authority."""
    _operation_id(operation_id)
    row = _record(db, owner_id, operation_id=operation_id)
    return _outcome(row, replayed=True) if row else None


def _operation_id(operation_id):
    if not isinstance(operation_id, str) or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}", operation_id) is None:
        raise ValueError("Invalid bounded operation ID")


def recover_opening_cash(db, owner_id: str, portfolio_id: str, *, operation_id: str,
                         actor: str, request: RecoveryRequest):
    # Trusted internal caller identifies actor. Not a user-supplied impersonation surface.
    _operation_id(operation_id)
    if not isinstance(actor, str) or not actor.strip() or len(actor) > 128:
        raise ValueError("Invalid bounded actor")
    request = RecoveryRequest.model_validate(request)
    payload = json.dumps([portfolio_id, actor, request.model_dump(mode="json")], sort_keys=True,
                         separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    request_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    _lock_owner(db, owner_id)
    original = _record(db, owner_id, operation_id=operation_id)
    if original:
        if original["request_hash"] != request_hash or original["portfolio_id"] != portfolio_id:
            raise RecoveryError(409, "Recovery operation identity conflict")
        return _outcome(original, replayed=True)
    source, current = _source(db, owner_id, portfolio_id)
    revision = current["revision"] if current else 0
    if request.expected_revision != revision:
        raise RecoveryError(409, "Opening cash evidence revision changed")
    if request.source_fingerprint != _fingerprint(owner_id, portfolio_id, source, current):
        raise RecoveryError(409, "Opening cash recovery source changed")
    now = datetime.now(timezone.utc)
    if request.boundary_date > now.date():
        raise RecoveryError(422, "Opening cash boundary cannot be in the future")
    fields = ("currency", "boundary_date", "provenance", "reason")
    unchanged = current is not None and all(current[key] == getattr(request, key) for key in fields)
    if not unchanged and revision == MAX_REVISION:
        raise RecoveryError(409, "Opening cash evidence revision exhausted")
    identity = recovery_manifest_id(owner_id, operation_id)
    values = dict(id=identity, user_id=owner_id, portfolio_id=portfolio_id,
        operation_id=operation_id, request_hash=request_hash, actor=actor,
        result_code="unchanged" if unchanged else "updated",
        prior_id=current["id"] if current else None, prior_revision=revision,
        revision=revision if unchanged else revision + 1, amount=source["starting_cash"],
        currency=request.currency, boundary_date=request.boundary_date,
        provenance=request.provenance, reason=request.reason, recorded_at=now)
    db.add(Recovery(**values))
    db.flush()
    if not unchanged:
        # Evidence has its own clock. A pointer-only update deliberately preserves
        # the account SETTINGS revision, while source/deletion fingerprints change.
        db.execute(update(Account).where(Account.id == portfolio_id, Account.user_id == owner_id)
                   .values(opening_cash_recovery_id=identity).execution_options(synchronize_session="fetch"))
        invalidate_account_research(db, owner_id, portfolio_id)
        db.flush()
    # Read through DB for identical naive/aware timestamp delivery on replay.
    return _outcome(_record(db, owner_id, identity=identity), replayed=False)


def load_recovered_origin(db, owner_id, portfolio_id, identity):
    """Bounded scalar projection for valuation, never private provenance/actor text."""
    if not identity:
        return None
    return db.execute(select(Recovery.id, Recovery.portfolio_id, Recovery.amount,
        func.substr(Recovery.currency, 1, 9).label("currency"), Recovery.boundary_date,
        Recovery.recorded_at, Recovery.revision, Recovery.result_code).where(
        Recovery.id == identity, Recovery.portfolio_id == portfolio_id, Recovery.user_id == owner_id)).first()
