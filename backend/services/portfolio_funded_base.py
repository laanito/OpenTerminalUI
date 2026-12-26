"""Internal reviewed funded-base settings. Trusted callers own authority/transaction.

No public route/tool, commits, provider calls, FX execution or native money edits.
An outcome is flushed, not a committed acknowledgement or common MCP receipt.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Literal
from uuid import NAMESPACE_URL, uuid5

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select, update

from backend.models import PortfolioORM as Account, PortfolioFundedBaseChange as Change
from backend.services.forex_service import SUPPORTED_CURRENCIES
from backend.services.portfolio_accounts import PortfolioAccountError
from backend.services.portfolio_cash_recovery import MAX_REVISION, _lock_owner, _operation_id, load_recovered_origin
from backend.services.portfolio_opening_cash import resolve_opening_origin


class FundedBaseError(PortfolioAccountError):
    pass


class FundedBaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    expected_revision: int = Field(ge=1, le=MAX_REVISION)
    source_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    currency: str
    reason: str = Field(min_length=1, max_length=2000)
    intent: Literal["reporting_base_setting_only"]  # Required, never silently defaulted.

    @field_validator("currency")
    @classmethod
    def supported_unit(cls, value):
        if value not in SUPPORTED_CURRENCIES:
            raise ValueError("Explicit supported currency required")
        return value

    @field_validator("reason")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("Nonblank reviewed reason required")
        return value


def funded_base_manifest_id(owner_id: str, operation_id: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"otui:funded-base:v1:{owner_id}:{operation_id}"))


def _lock(db, owner):
    try:
        _lock_owner(db, owner)
    except PortfolioAccountError as error:
        raise FundedBaseError(error.status, "Portfolio not found") from None


def _source(db, owner, portfolio_id):
    # Bounded scalar projection: never materialize mandate/provenance/audit text.
    fields = (Account.id, Account.user_id, Account.revision, Account.starting_cash, Account.created_at,
        func.substr(Account.currency, 1, 9).label("currency"), Account.opening_cash_recorded_amount,
        func.substr(Account.opening_cash_recorded_currency, 1, 9).label("opening_cash_recorded_currency"),
        Account.opening_cash_recorded_at,
        func.substr(Account.opening_cash_recovery_id, 1, 37).label("opening_cash_recovery_id"))
    row = db.execute(select(*fields).where(Account.id == portfolio_id, Account.user_id == owner)
                     .with_for_update()).mappings().first()
    if row is None:
        raise FundedBaseError(404, "Portfolio not found")
    source = dict(row)
    if (source["currency"] not in SUPPORTED_CURRENCIES or type(source["revision"]) is not int
            or not 1 <= source["revision"] <= MAX_REVISION):
        raise FundedBaseError(409, "Funded base source is unavailable")
    amount = source["starting_cash"]
    if type(amount) not in (int, float) or not math.isfinite(amount) or amount <= 0:
        raise FundedBaseError(409, "Funded base requires positive finite recorded opening cash")
    identity = source["opening_cash_recovery_id"]
    if identity is not None and (not identity or len(identity) > 36):
        raise FundedBaseError(409, "Funded base origin is unavailable")
    recovery = load_recovered_origin(db, owner, portfolio_id, identity) if identity else None
    projection = SimpleNamespace(**source, opening_cash_recovery=recovery)
    origin = resolve_opening_origin(projection)
    if origin.status not in {"recorded", "recovered"}:
        raise FundedBaseError(409, "Funded base requires independent valid opening origin")
    # Bind even dormant capture/pointer fields, and bounded current recovery scalars.
    # Supported recovery writes serialize on the same owner/account locks.
    current = dict(recovery._mapping) if recovery is not None else None
    try:
        encoded = json.dumps([owner, portfolio_id, source, current], sort_keys=True,
            separators=(",", ":"), ensure_ascii=False, allow_nan=False, default=lambda v: v.isoformat())
    except (ValueError, TypeError, AttributeError):
        raise FundedBaseError(409, "Funded base source is unavailable") from None
    return source, origin, hashlib.sha256(encoded.encode()).hexdigest()


def review_funded_base(db, owner_id: str, portfolio_id: str):
    """Live eligibility/guards, not persisted approval, funding proof or valuation."""
    _lock(db, owner_id)
    source, origin, fingerprint = _source(db, owner_id, portfolio_id)
    return dict(portfolio_id=portfolio_id, currency=source["currency"], settings_revision=source["revision"],
        opening_amount=origin.amount, origin_status=origin.status, origin_currency=origin.currency,
        origin_boundary=origin.boundary, evidence_revision=origin.evidence_revision,
        evidence_recorded_at=origin.evidence_recorded_at, source_fingerprint=fingerprint)


def _record(db, owner_id, *, identity=None, operation_id=None):
    if identity is None and operation_id is None:
        raise ValueError("An exact funded-base identity is required")
    columns = [func.substr(c, 1, c.type.length + 1).label(c.name)
               if getattr(c.type, "length", None) else c for c in Change.__table__.columns]
    query = select(*columns).where(Change.user_id == owner_id)
    if identity is not None:
        query = query.where(Change.id == identity)
    if operation_id is not None:
        query = query.where(Change.operation_id == operation_id)
    row = db.execute(query).mappings().first()
    if row is None:
        return None
    for column in Change.__table__.columns:
        limit = getattr(column.type, "length", None)
        if limit and row[column.name] is not None and len(row[column.name]) > limit:
            raise FundedBaseError(409, "Funded base outcome exceeds bounds")
    return dict(row)


def _outcome(row, *, replayed):
    # Original scalar audit only; source fingerprint/hash/actor stay internal.
    fields = ("portfolio_id", "result_code", "before_currency", "after_currency", "prior_settings_revision",
        "resulting_settings_revision", "intent", "reason", "opening_amount", "origin_status", "origin_currency",
        "origin_boundary", "evidence_revision", "evidence_recorded_at", "recorded_at")
    return dict(target_id=row["id"], resource_revision=row["resulting_settings_revision"],
        replayed=replayed, result_semantics="original_outcome_not_current_state", **{key: row[key] for key in fields})


def funded_base_operation_get(db, owner_id: str, operation_id: str):
    """Original outcome; trusted caller must enforce current original-target authority."""
    _operation_id(operation_id)
    row = _record(db, owner_id, operation_id=operation_id)
    return _outcome(row, replayed=True) if row else None


def set_funded_base(db, owner_id: str, portfolio_id: str, *, operation_id: str,
                    actor: str, request: FundedBaseRequest):
    _operation_id(operation_id)
    if not isinstance(actor, str) or not actor.strip() or len(actor) > 128:
        raise ValueError("Invalid bounded actor")
    request = FundedBaseRequest.model_validate(request)
    payload = json.dumps([portfolio_id, actor, request.model_dump(mode="json")], sort_keys=True,
        separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    request_hash = hashlib.sha256(payload.encode()).hexdigest()
    _lock(db, owner_id)
    original = _record(db, owner_id, operation_id=operation_id)
    if original:
        if original["request_hash"] != request_hash or original["portfolio_id"] != portfolio_id:
            raise FundedBaseError(409, "Funded base operation identity conflict")
        return _outcome(original, replayed=True)
    source, origin, fingerprint = _source(db, owner_id, portfolio_id)
    revision = source["revision"]
    if request.expected_revision != revision:
        raise FundedBaseError(409, "Portfolio settings revision changed")
    if request.source_fingerprint != fingerprint:
        raise FundedBaseError(409, "Funded base source changed")
    unchanged = request.currency == source["currency"]
    if not unchanged and revision == MAX_REVISION:
        raise FundedBaseError(409, "Portfolio settings revision exhausted")
    resulting = revision if unchanged else revision + 1
    if not unchanged:
        # Explicit trusted operation, not a bypass flag in ordinary metadata patches.
        changed = db.execute(update(Account).where(Account.id == portfolio_id, Account.user_id == owner_id,
            Account.revision == revision).values(currency=request.currency, revision=resulting)
            .execution_options(synchronize_session="fetch"))
        if changed.rowcount != 1:
            raise FundedBaseError(409, "Portfolio settings revision changed")
    db.add(Change(id=funded_base_manifest_id(owner_id, operation_id), user_id=owner_id,
        portfolio_id=portfolio_id, operation_id=operation_id, request_hash=request_hash, actor=actor,
        result_code="unchanged" if unchanged else "updated", before_currency=source["currency"],
        after_currency=request.currency, prior_settings_revision=revision, resulting_settings_revision=resulting,
        source_fingerprint=fingerprint, intent=request.intent, reason=request.reason,
        opening_amount=origin.amount, origin_status=origin.status, origin_currency=origin.currency,
        origin_boundary=origin.boundary, evidence_revision=origin.evidence_revision,
        evidence_recorded_at=origin.evidence_recorded_at, recorded_at=datetime.now(timezone.utc)))
    # Indexed portfolio text contains only name/thesis; holding/transaction text
    # contains native rows. None changes here, so preserve all research chunks.
    db.flush()
    return _outcome(_record(db, owner_id, operation_id=operation_id), replayed=False)
