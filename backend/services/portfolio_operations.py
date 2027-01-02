"""Shared recorded operation rules; caller owns commit, authority and receipts.

No providers, FX, broker actions or independent buying-power verification.
"""
from datetime import date, datetime, timezone
import math
import hashlib
import json
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import PortfolioHoldingORM, PortfolioTransactionORM
from backend.services.portfolio_accounts import lock_account_owner, owned_account, invalidate_account_research, normalize_currency_code as _normalize_currency_code


class PortfolioOperationError(RuntimeError):
    def __init__(self, *, status_code, detail):
        self.status, self.detail = status_code, detail
        super().__init__(detail)


class PortfolioOpeningData(BaseModel):
    basis_status: Literal["known", "unknown"] = "known"
    acquisition_date: date | None = Field(default=None, description="Documented acquisition date; may be unknown for an unknown-basis opening")
    provenance: str = Field(min_length=1, max_length=2000)
    contribution_value: float | None = Field(default=None, ge=0, allow_inf_nan=False, description="Total external contribution value at entry, independent of cost basis")
    contribution_currency: str | None = None

    @field_validator("contribution_currency", mode="before")
    @classmethod
    def normalize_currency(cls, value):
        return _normalize_currency_code(value)


def _validate_opening_basis(price: float | None, currency: str | None, opening: PortfolioOpeningData) -> None:
    if opening.basis_status == "unknown":
        if price is not None or currency is not None:
            raise ValueError("Unknown basis requires null price and currency; do not substitute zero")
    elif price is None or currency is None or opening.acquisition_date is None:
        raise ValueError("Known basis requires documented cost, currency and acquisition date")


class PortfolioTransactionCreateRequest(BaseModel):
    # Trades (buy/sell) carry a symbol + shares; cash-only rows (dividend/deposit/
    # withdrawal) carry the amount in `price` with shares = 0. See portfolio_cash.
    symbol: str = ""
    type: str = Field(pattern="^(buy|sell|dividend|deposit|withdrawal|opening)$")
    shares: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    price: float | None = Field(default=0.0, ge=0, allow_inf_nan=False)
    currency: str | None = Field(
        default=None,
        description="Currency of price or cash amount; omission is preserved as unknown",
    )
    date: str
    fees: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    fees_currency: str | None = Field(
        default=None,
        description="Currency of fees; omission is preserved as unknown",
    )
    lot_id: str = ""
    notes: str = ""

    operation_id: UUID | None = Field(default=None, description="Stable identity for a deliberate submission; retries return the same result")
    opening: PortfolioOpeningData | None = None

    @model_validator(mode="after")
    def validate_operation(self):
        if self.type in {"buy", "sell", "opening"} and (not self.symbol.strip() or self.shares <= 0):
            raise ValueError("Security operations require a symbol and positive quantity")
        if self.type == "opening":
            if self.opening is None or self.operation_id is None:
                raise ValueError("Opening positions require an operation ID and provenance")
            _validate_opening_basis(self.price, self.currency, self.opening)
            if "price" not in self.model_fields_set:
                raise ValueError("Opening price must be explicit: a documented cost or null for unknown basis")
            observed = date.fromisoformat(self.date)
            if not self.opening.provenance.strip():
                raise ValueError("Opening provenance is required")
            if (self.opening.acquisition_date is not None and self.opening.acquisition_date > observed) or observed > datetime.now(timezone.utc).date():
                raise ValueError("Acquisition must precede the opening observation; future openings are not supported")
            if self.fees != 0:
                raise ValueError("An opening position moves no cash or fees")
            if self.opening.contribution_value is not None and not self.opening.contribution_currency:
                raise ValueError("Contribution currency is required with a contribution value")
        elif self.opening is not None:
            raise ValueError("Opening metadata is only valid for an opening position")
        elif self.price is None:
            raise ValueError("Only an unknown-basis opening can have a null price")
        if self.operation_id is not None:
            if date.fromisoformat(self.date) > datetime.now(timezone.utc).date():
                raise ValueError("Future operations are not supported")
            if self.type != "opening" and self.price <= 0:
                raise ValueError("Operation price or amount must be positive")
        return self

    @field_validator("currency", "fees_currency", mode="before")
    @classmethod
    def normalize_currencies(cls, value: str | None) -> str | None:
        return _normalize_currency_code(value)


def record_operation(db: Session, owner_id: str, portfolio_id: str, payload: PortfolioTransactionCreateRequest, *, max_lots: int | None = None):
    return _record_operation(db, owner_id, portfolio_id, payload, max_lots=max_lots)


def _record_operation(db, owner_id, portfolio_id, payload, *, max_lots=None, amendment=None):
    """Only the locked v2 frontier domain supplies a verified original capture."""
    lock_account_owner(db, owner_id)
    account = owned_account(db, portfolio_id, owner_id, lock=True)
    tx_reference, lot_reference = {}, {}
    if amendment is not None:
        from backend.services import portfolio_operation_effects as effects, portfolio_ordering as ordering

        if (account.order_profile != ordering.RECORDED or amendment["version"] != effects.RECORDED_VERSION
                or amendment["portfolio_id"] != portfolio_id or amendment["status"] != "captured"):
            raise PortfolioOperationError(status_code=409, detail="Invalid recorded amendment")
        original = amendment["payload"]["transaction"]
        if (payload.type, payload.symbol, payload.lot_id) != (original["type"], original["symbol"], original["lot_id"]):
            raise PortfolioOperationError(status_code=409, detail="Recorded amendment requires the same placement")
        tx_reference = effects.captured_reference(db, owner_id, portfolio_id, original["id"],
                                                 version=effects.RECORDED_VERSION)
        created = [c["holding_id"] for c in amendment["payload"]["holdings"] if c["before"] is None]
        if created:
            if len(created) != 1:
                raise PortfolioOperationError(status_code=409, detail="Ambiguous holding placement")
            lot_reference = effects.captured_reference(db, owner_id, portfolio_id, original["id"],
                version=effects.RECORDED_VERSION, created_holding_id=created[0])
    fingerprint = hashlib.sha256(json.dumps(payload.model_dump(mode="json"), sort_keys=True).encode()).hexdigest()
    compatible_fingerprints = {fingerprint}
    if payload.opening and payload.opening.basis_status == "known":
        legacy_body = payload.model_dump(mode="json")
        legacy_body["opening"].pop("basis_status", None)
        compatible_fingerprints.add(hashlib.sha256(json.dumps(legacy_body, sort_keys=True).encode()).hexdigest())
    if payload.operation_id:
        existing = db.get(PortfolioTransactionORM, str(payload.operation_id))
        if existing:
            if existing.portfolio_id != portfolio_id or (existing.operation_data or {}).get("request_hash") not in compatible_fingerprints:
                raise PortfolioOperationError(status_code=409, detail="Operation identity already used for different data; check the original result")
            return existing
        # Retained effect evidence is not permission to recreate a removed source
        # under its old identity (for example after a future reviewed correction).
        from backend.models import PortfolioOperationEffect
        if db.scalar(select(PortfolioOperationEffect.transaction_id).where(PortfolioOperationEffect.transaction_id == str(payload.operation_id))) is not None:
            raise PortfolioOperationError(status_code=409, detail="Operation identity has retained effect evidence; inspect the original outcome")
    from backend.services import portfolio_operation_effects as effects, portfolio_ordering as ordering
    profile = account.order_profile
    if profile is None:
        version = effects.VERSION
    elif profile == ordering.RECORDED:
        version = effects.RECORDED_VERSION
    else:
        raise PortfolioOperationError(status_code=409, detail="Unsupported order profile")
    try:
        before_effect = effects.begin_capture(db, owner_id, portfolio_id, version=version)
    except effects.CaptureUnavailable:
        raise PortfolioOperationError(status_code=409, detail="Recorded order unavailable") from None
    if isinstance(before_effect, str):
        # Even when legacy capture exceeded its budget, do not silently use
        # storage FIFO if any provenance exists without an account profile.
        for model in (PortfolioHoldingORM, PortfolioTransactionORM):
            if db.query(model.id).filter(model.portfolio_id == portfolio_id,
                    model.original_id.isnot(None) | model.original_created_at.isnot(None)).first():
                raise PortfolioOperationError(status_code=409, detail="Unexpected ordering evidence")
    allocations = []
    invalidate_account_research(db, owner_id, portfolio_id, children=True)
    symbol = payload.symbol.strip().upper()
    if payload.type in {"deposit", "withdrawal"}:
        symbol = symbol or "CASH"
        if payload.price <= 0:
            raise PortfolioOperationError(status_code=422, detail=f"{payload.type} requires a positive amount")
    elif not symbol:
        raise PortfolioOperationError(status_code=422, detail=f"{payload.type} requires a symbol")
    if payload.type in {"buy","sell","opening"} and payload.price is not None and not math.isfinite(payload.shares*payload.price):
        raise PortfolioOperationError(status_code=422,detail="Operation notional is not finite")
    lots = []
    if payload.type == "sell":
        query = db.query(PortfolioHoldingORM).filter_by(portfolio_id=portfolio_id, symbol=symbol)
        if payload.lot_id.strip():
            query = query.filter(PortfolioHoldingORM.lot_id == payload.lot_id.strip())
        query = query.order_by(PortfolioHoldingORM.created_at, PortfolioHoldingORM.id)
        lots = query.limit(max_lots+1).all() if max_lots is not None else query.all()
        if max_lots is not None and len(lots)>max_lots:
            raise PortfolioOperationError(status_code=413,detail="Operation source exceeds bounded lot scan")
        if profile == ordering.RECORDED:
            # The full source already passed the v2 size and identity checks.
            try:
                expected = ordering.recorded_sale_allocations(lots, payload.shares)
            except ValueError:
                raise PortfolioOperationError(status_code=409, detail="Recorded sale allocation unavailable") from None
            by_id = {lot.id: lot for lot in lots}
            lots = [by_id[item["holding_id"]] for item in expected]
        if sum(float(lot.shares) for lot in lots) + 1e-9 < payload.shares:
            raise PortfolioOperationError(status_code=409, detail="Sale exceeds available quantity in the selected portfolio/lot")
        remaining_to_check = float(payload.shares)
        for lot in lots:
            if remaining_to_check <= 1e-9:
                break
            try:
                if date.fromisoformat(payload.date) < date.fromisoformat(lot.purchase_date):
                    raise PortfolioOperationError(status_code=409, detail="Sale predates the recorded position observation or purchase date")
            except ValueError:
                pass  # Legacy unknown dates stay unknown; no date is invented.
            remaining_to_check -= min(float(lot.shares), remaining_to_check)
    lot_id = payload.lot_id.strip()
    if payload.type in {"buy", "opening"}:
        lot_id = lot_id or str(uuid4())
        row = db.query(PortfolioHoldingORM).filter_by(portfolio_id=portfolio_id, symbol=symbol, lot_id=lot_id).first()
        if amendment is not None and (row is None) != bool(lot_reference):
            raise PortfolioOperationError(status_code=409, detail="Recorded holding placement changed")
        if row is not None and payload.type == "opening":
            raise PortfolioOperationError(status_code=409, detail="Opening positions require a new lot")
        if row is not None and (row.cost_basis_per_share is None or row.cost_basis_currency != payload.currency):
            raise PortfolioOperationError(status_code=409, detail="Cannot combine buys with different or unknown currencies in one lot; use a new lot_id")
        if row is None:
            db.add(PortfolioHoldingORM(
                portfolio_id=portfolio_id, symbol=symbol, shares=float(payload.shares),
                cost_basis_per_share=payload.price, cost_basis_currency=payload.currency,
                purchase_date=payload.date,
                notes="", lot_id=lot_id, **lot_reference,
            ))
        else:
            new_shares = float(row.shares) + float(payload.shares)
            cost = (float(row.shares) * float(row.cost_basis_per_share) + float(payload.shares) * float(payload.price)) / new_shares
            if not math.isfinite(new_shares) or not math.isfinite(cost):
                raise PortfolioOperationError(status_code=422,detail="Combined position is not finite")
            row.cost_basis_per_share = cost
            row.shares = new_shares
    elif payload.type == "sell":
        remaining = float(payload.shares)
        for lot in lots:
            take = min(float(lot.shares), remaining)
            if take > 0:
                allocations.append({"holding_id": lot.id, "quantity": take})
            lot.shares -= take
            remaining -= take
            if lot.shares <= 1e-9:
                db.delete(lot)
            if remaining <= 1e-9:
                break
    data = {"request_hash": fingerprint, "opening": payload.opening.model_dump(mode="json") if payload.opening else None} if payload.operation_id else None
    tx = PortfolioTransactionORM(
        id=str(payload.operation_id or uuid4()), portfolio_id=portfolio_id, symbol=symbol,
        type=payload.type, shares=float(payload.shares), price=payload.price, currency=payload.currency,
        date=payload.date, fees=float(payload.fees), fees_currency=payload.fees_currency,
        lot_id=lot_id, notes=payload.notes, operation_data=data, **tx_reference,
    )
    db.add(tx)
    db.flush()
    try:
        effects.finish_capture(db, owner_id, portfolio_id, tx.id, before_effect, allocations)
    except effects.CaptureUnavailable:
        raise PortfolioOperationError(status_code=409, detail="Recorded order unavailable") from None
    return tx
