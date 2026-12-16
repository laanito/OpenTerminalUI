"""Shared recorded-unit and opening-evidence repairs; callers own the transaction.

These are legacy source corrections, not FX conversion, general ledger amendment,
or durable MCP mutation receipts. Parent locks serialize all financial writers.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timezone
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy.orm import Session

from backend.models import PortfolioHoldingORM, PortfolioTransactionORM
from backend.services.portfolio_accounts import owned_account, invalidate_account_research, normalize_currency_code as _normalize_currency_code
from backend.services.portfolio_operations import PortfolioOpeningData, _validate_opening_basis


class PortfolioRepairError(RuntimeError):
    def __init__(self, status: int, detail: str):
        self.status, self.detail = status, detail
        super().__init__(detail)


MAX_CURRENCY_SOURCE_BYTES = 262144


def currency_source_fingerprint(row: PortfolioHoldingORM | PortfolioTransactionORM) -> str:
    """Hash already-authorized, freshly loaded persisted source; not a revision.

    Remote callers must bound loading before calling this helper. It is not a
    read endpoint or permission check and never includes raw source in errors.
    """
    if not isinstance(row, (PortfolioHoldingORM, PortfolioTransactionORM)):
        raise PortfolioRepairError(422, "Unsupported currency repair source")
    def scalar(value):
        if isinstance(value, (date, datetime)): return value.isoformat()
        raise TypeError("Unsupported source scalar")
    values = {column.name: getattr(row, column.key) for column in row.__table__.columns}
    try:
        encoded = json.dumps({"version": 1, "source": row.__tablename__, "values": values},
            sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            allow_nan=False, default=scalar).encode("utf-8")
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise PortfolioRepairError(422, "Currency repair source cannot be reviewed reliably") from None
    if len(encoded) > MAX_CURRENCY_SOURCE_BYTES:
        raise PortfolioRepairError(413, "Currency repair source exceeds review bounds")
    return hashlib.sha256(encoded).hexdigest()


def _check_currency_source(row, expected):
    if expected is None: return  # Existing REST behavior; remote writes must require a guard.
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise PortfolioRepairError(422, "Use the original reviewed currency-source fingerprint")
    if currency_source_fingerprint(row) != expected:
        raise PortfolioRepairError(409, "Currency repair source changed; review it before a new repair")


class PortfolioHoldingCurrencyUpdateRequest(BaseModel):
    currency: str = Field(description="Correct currency of a legacy holding's recorded cost basis")

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str:
        normalized = _normalize_currency_code(value)
        if normalized is None:
            raise ValueError("currency is required")
        return normalized


class PortfolioOpeningRepairRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    repair_id: UUID
    expected_revision: int = Field(ge=0)
    price: float | None = Field(ge=0, allow_inf_nan=False)
    currency: str | None
    opening: PortfolioOpeningData
    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value):
        return _normalize_currency_code(value)

    @model_validator(mode="after")
    def validate_repair(self):
        _validate_opening_basis(self.price, self.currency, self.opening)
        if not self.reason.strip() or not self.opening.provenance.strip():
            raise ValueError("Repair reason and opening provenance are required")
        if self.opening.contribution_value is not None and not self.opening.contribution_currency:
            raise ValueError("Contribution currency is required with a contribution value")
        return self


class PortfolioOpeningEvidenceResponse(BaseModel):
    transaction_id: str
    portfolio_id: str
    symbol: str
    shares: float
    observed_date: str
    price: float | None
    currency: str | None
    opening: PortfolioOpeningData
    evidence_revision: int
    evidence_history: list[dict[str, Any]]
    applied_repairs: list[dict[str, Any]]


class PortfolioTransactionCurrencyUpdateRequest(BaseModel):
    currency: str | None = Field(default=None, description="Correct currency of a legacy transaction price or cash amount")
    fees_currency: str | None = Field(default=None, description="Correct currency of legacy transaction fees")

    @field_validator("currency", "fees_currency", mode="before")
    @classmethod
    def normalize_currencies(cls, value: str | None) -> str | None:
        return _normalize_currency_code(value)

    @model_validator(mode="after")
    def require_currency_update(self) -> "PortfolioTransactionCurrencyUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("currency or fees_currency is required")
        if "currency" in self.model_fields_set and self.currency is None:
            raise ValueError("currency cannot be empty")
        if "fees_currency" in self.model_fields_set and self.fees_currency is None:
            raise ValueError("fees_currency cannot be empty")
        return self


def _opening_receipt(db: Session, portfolio_id: str, transaction_id: str) -> PortfolioTransactionORM:
    row = db.query(PortfolioTransactionORM).filter_by(id=transaction_id, portfolio_id=portfolio_id).populate_existing().one_or_none()
    if row is None or row.type != "opening" or not (row.operation_data or {}).get("opening"):
        raise PortfolioRepairError(404, "Opening evidence not found")
    return row


def opening_evidence(db: Session, owner_id: str, portfolio_id: str, transaction_id: str) -> dict[str, Any]:
    owned_account(db, portfolio_id, owner_id)
    row = _opening_receipt(db, portfolio_id, transaction_id)
    return opening_evidence_view(row, portfolio_id)


def opening_evidence_view(row, portfolio_id: str) -> dict[str, Any]:
    """Project an already authorized source row; callers bound/authorize loading."""
    data = row.operation_data or {}
    return {"transaction_id": row.id, "portfolio_id": portfolio_id, "symbol": row.symbol,
            "shares": row.shares, "observed_date": row.date, "price": row.price, "currency": row.currency,
            "opening": data["opening"], "evidence_revision": data.get("evidence_revision", 0),
            "evidence_history": data.get("evidence_history", []),
            "applied_repairs": [{k: entry[k] for k in ("repair_id", "revision", "recorded_at")} for entry in data.get("applied_repairs", [])]}


def repair_opening(
    db: Session, owner_id: str, portfolio_id: str, transaction_id: str,
    payload: PortfolioOpeningRepairRequest,
) -> dict[str, Any]:
    owned_account(db, portfolio_id, owner_id, lock=True)
    row = _opening_receipt(db, portfolio_id, transaction_id)
    data = dict(row.operation_data or {})
    fingerprint = hashlib.sha256(json.dumps(payload.model_dump(mode="json"), sort_keys=True).encode()).hexdigest()
    repairs = list(data.get("applied_repairs", []))
    for repair in repairs:
        if repair["repair_id"] == str(payload.repair_id):
            if repair["request_hash"] != fingerprint:
                raise PortfolioRepairError(409, "Repair identity already used for different evidence")
            # Original outcome only: never restore old evidence or invalidate
            # newer research when an earlier successful repair is retried.
            return {"id": row.id, "status": "updated", "evidence_revision": repair["revision"]}
    revision = data.get("evidence_revision", 0)
    if payload.expected_revision != revision:
        raise PortfolioRepairError(409, "Opening evidence changed; reload before reviewing a new repair")
    if payload.opening.acquisition_date and payload.opening.acquisition_date > date.fromisoformat(row.date):
        raise PortfolioRepairError(422, "Acquisition cannot follow the recorded observation date")
    previous = PortfolioOpeningData.model_validate(data["opening"]).model_dump(mode="json")
    previous["contribution_currency"] = data["opening"].get("contribution_currency")
    updated = payload.opening.model_dump(mode="json")
    basis_changed = (row.price, row.currency, previous["basis_status"], previous["acquisition_date"]) != (payload.price, payload.currency, updated["basis_status"], updated["acquisition_date"])
    if basis_changed:
        merged_buy = db.query(PortfolioTransactionORM).filter_by(portfolio_id=portfolio_id, symbol=row.symbol, lot_id=row.lot_id, type="buy").first()
        if merged_buy:
            raise PortfolioRepairError(409, "This opening lot includes later buys; its mixed basis requires reconciliation before a basis repair")
        holding = db.query(PortfolioHoldingORM).filter_by(portfolio_id=portfolio_id, symbol=row.symbol, lot_id=row.lot_id).populate_existing().one_or_none()
        if holding:
            holding.cost_basis_per_share = payload.price
            holding.cost_basis_currency = payload.currency
    recorded_at = datetime.now(timezone.utc).isoformat()
    history = list(data.get("evidence_history", []))
    history.append({"price": row.price, "currency": row.currency, "opening": previous, "revision": revision, "repaired_at": recorded_at, "reason": payload.reason.strip()})
    repairs.append({"repair_id": str(payload.repair_id), "request_hash": fingerprint, "revision": revision + 1, "recorded_at": recorded_at})
    data.update(opening=updated, evidence_revision=revision + 1, evidence_history=history, applied_repairs=repairs)
    row.operation_data = data
    row.price, row.currency = payload.price, payload.currency
    db.flush()
    invalidate_account_research(db, owner_id, portfolio_id, children=True)
    return {"id": row.id, "status": "updated", "evidence_revision": revision + 1}


def repair_holding_currency(
    db: Session, owner_id: str, portfolio_id: str, holding_id: str,
    payload: PortfolioHoldingCurrencyUpdateRequest, *, expected_source_fingerprint: str | None = None,
) -> dict[str, Any]:
    owned_account(db, portfolio_id, owner_id, lock=True)
    # A caller may have read the child before waiting for the parent lock.
    # Inspect current persisted state, not the session's earlier identity map.
    row = db.query(PortfolioHoldingORM).filter_by(id=holding_id, portfolio_id=portfolio_id).populate_existing().one_or_none()
    if row is None:
        raise PortfolioRepairError(404, "Holding not found")
    if db.query(PortfolioTransactionORM).filter_by(portfolio_id=portfolio_id, lot_id=row.lot_id, symbol=row.symbol, type="opening").first():
        raise PortfolioRepairError(409, "Use opening evidence repair for this position")
    _check_currency_source(row, expected_source_fingerprint)
    if row.cost_basis_currency != payload.currency:
        row.cost_basis_currency = payload.currency
        db.flush()
        invalidate_account_research(db, owner_id, portfolio_id, children=True)
    return {"status": "updated", "id": row.id, "currency": row.cost_basis_currency}


def repair_transaction_currency(
    db: Session, owner_id: str, portfolio_id: str, transaction_id: str,
    payload: PortfolioTransactionCurrencyUpdateRequest, *, expected_source_fingerprint: str | None = None,
) -> dict[str, Any]:
    owned_account(db, portfolio_id, owner_id, lock=True)
    row = db.query(PortfolioTransactionORM).filter_by(id=transaction_id, portfolio_id=portfolio_id).populate_existing().one_or_none()
    if row is None:
        raise PortfolioRepairError(404, "Transaction not found")
    if row.type == "opening":
        raise PortfolioRepairError(409, "Use opening evidence repair for this transaction")
    _check_currency_source(row, expected_source_fingerprint)
    before = row.currency, row.fees_currency
    if "currency" in payload.model_fields_set:
        row.currency = payload.currency
    if "fees_currency" in payload.model_fields_set:
        row.fees_currency = payload.fees_currency
    if before != (row.currency, row.fees_currency):
        db.flush()
        invalidate_account_research(db, owner_id, portfolio_id, children=True)
    return {"status": "updated", "id": row.id, "currency": row.currency, "fees_currency": row.fees_currency}
