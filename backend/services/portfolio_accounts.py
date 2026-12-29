"""Shared owned account metadata lifecycle; callers own transactions and authority.

No commits, providers, FX conversions or implicit account creation on reads.
Account deletion retains the existing child-row cascades.
Revision covers account settings only, not holdings/ledger content.
"""

import math
from datetime import datetime, timezone
from uuid import UUID

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Query, Session
from sqlalchemy.orm.exc import StaleDataError

from backend.models import (
    User,
    BrainChunkORM,
    PortfolioHoldingORM,
    PortfolioORM,
    PortfolioTransactionORM,
)

_CONFLICT = "Portfolio settings changed. Reload and review before retrying; your draft was not applied."
_OPENING_CASH_UNIT_CONFLICT = (
    "Portfolio base currency cannot change while recorded opening cash is nonzero or invalid. "
    "Use reporting currency for converted views; no FX conversion was performed."
)


def normalize_currency_code(value: str | None, *, default: str | None = None) -> str | None:
    normalized = str(value or "").strip().upper()
    if not normalized:
        return default
    if len(normalized) != 3 or not normalized.isascii() or not normalized.isalpha():
        raise ValueError("currency must be a 3-letter ISO-style code")
    return normalized


class PortfolioCreateRequest(BaseModel):
    name: str = Field(max_length=128)
    description: str = Field(default="", max_length=20000)
    benchmark_symbol: str | None = Field(default=None, max_length=32)
    currency: str = "USD"
    starting_cash: float = Field(default=0.0, ge=0, allow_inf_nan=False)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str:
        return normalize_currency_code(value, default="USD") or "USD"


class PortfolioUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=128)
    description: str | None = Field(default=None, max_length=20000)
    benchmark_symbol: str | None = Field(default=None, max_length=32)
    currency: str | None = Field(default=None, description="Accounting base setting, not FX conversion. A different currency requires finite zero recorded opening cash; nonzero or invalid opening cash rejects before any setting changes.")
    expected_revision: int | None = Field(
        default=None, ge=1, le=9223372036854775807, strict=True
    )

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        return normalize_currency_code(value)


class PortfolioAccountError(ValueError):
    def __init__(self, status: int, detail: str) -> None:
        self.status, self.detail = status, detail
        super().__init__(detail)


def lock_account_owner(db: Session, owner_id: str) -> None:
    """Owner before account: retained audit FKs must share mutation lock ordering."""
    connection = db.connection()
    if connection.dialect.name == "sqlite" and not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
    if db.scalar(select(User.id).where(User.id == owner_id).with_for_update()) is None:
        raise PortfolioAccountError(404, "Portfolio not found")


def owned_account(
    db: Session, portfolio_id: str, owner_id: str, *, lock: bool = False
) -> PortfolioORM:
    if lock:
        connection = db.connection()
        if (
            connection.dialect.name == "sqlite"
            and not connection.connection.driver_connection.in_transaction
        ):
            connection.exec_driver_sql("BEGIN IMMEDIATE")
    query = owned_accounts(db, owner_id).filter(PortfolioORM.id == portfolio_id)
    if lock:
        query = query.with_for_update().populate_existing()
    row = query.first()
    if row is None:
        raise PortfolioAccountError(404, "Portfolio not found")
    return row


def owned_accounts(db: Session, owner_id: str) -> Query[PortfolioORM]:
    """Owner-bound query for bounded read projections as well as ORM lookups."""
    return db.query(PortfolioORM).filter(PortfolioORM.user_id == str(owner_id))


def primary_account(db: Session, owner_id: str) -> PortfolioORM | None:
    return (
        owned_accounts(db, owner_id)
        .order_by(PortfolioORM.created_at.asc(), PortfolioORM.id.asc())
        .first()
    )


def _flush(db: Session) -> None:
    try:
        db.flush()
    except StaleDataError:
        raise PortfolioAccountError(409, _CONFLICT) from None


def _check_revision(row: PortfolioORM, expected_revision: int | None) -> None:
    if expected_revision is not None and row.revision != expected_revision:
        raise PortfolioAccountError(409, _CONFLICT)


def _check_opening_cash_unit(row: PortfolioORM, currency: str | None) -> None:
    # Independent origin evidence is not authority for a funded base edit. Keep
    # this guard until the separately consented funded-setting workflow exists.
    # This is recorded opening cash, NOT current cash, buying power or NLV.
    if currency is None or currency == row.currency:
        return
    try:
        opening = float(row.starting_cash)
    except (TypeError, ValueError, OverflowError):
        raise PortfolioAccountError(409, _OPENING_CASH_UNIT_CONFLICT) from None
    if not math.isfinite(opening) or opening != 0:
        raise PortfolioAccountError(409, _OPENING_CASH_UNIT_CONFLICT)


def create_account(
    db: Session,
    owner_id: str,
    payload: PortfolioCreateRequest,
    *,
    portfolio_id: str | None = None,
) -> PortfolioORM:
    recorded_at = datetime.now(timezone.utc)
    values = dict(
        name=payload.name.strip() or "Portfolio",
        description=payload.description.strip(),
        benchmark_symbol=(payload.benchmark_symbol or "").strip().upper() or None,
        currency=payload.currency,
        starting_cash=float(payload.starting_cash),
        opening_cash_recorded_amount=float(payload.starting_cash),
        opening_cash_recorded_currency=payload.currency,
        opening_cash_recorded_at=recorded_at,
        created_at=recorded_at,
    )
    if portfolio_id is not None:  # Trusted server identity, never from REST payload.
        values["id"] = str(UUID(portfolio_id))
    row = PortfolioORM(user_id=str(owner_id), **values)
    db.add(row)
    _flush(db)
    return row


def invalidate_account_research(
    db: Session, owner_id: str, portfolio_id: str, *, children: bool = False
) -> None:
    ref = BrainChunkORM.meta_json["source_ref_id"].as_string()
    targets = and_(
        BrainChunkORM.source == "portfolio",
        or_(ref == portfolio_id, BrainChunkORM.ref_id == portfolio_id),
    )
    if children:
        for source, model in (
            ("holding", PortfolioHoldingORM), ("transaction", PortfolioTransactionORM)
        ):
            ids = select(model.id).where(model.portfolio_id == portfolio_id)
            targets = or_(
                targets,
                and_(
                    BrainChunkORM.source == source,
                    or_(ref.in_(ids), BrainChunkORM.ref_id.in_(ids)),
                ),
            )
    db.query(BrainChunkORM).filter(
        BrainChunkORM.user_id == str(owner_id), targets
    ).delete(synchronize_session=False)


def update_account(
    db: Session, owner_id: str, portfolio_id: str, payload: PortfolioUpdateRequest
) -> PortfolioORM:
    row = owned_account(db, portfolio_id, owner_id, lock=True)
    _check_revision(row, payload.expected_revision)
    _check_opening_cash_unit(row, payload.currency)
    before = row.name, row.description
    # Preserve the existing REST patch contract: omission/null is a no-op;
    # empty strings clear description/benchmark, blank name preserves its value.
    if payload.name is not None:
        row.name = payload.name.strip() or row.name
    if payload.description is not None:
        row.description = payload.description
    if payload.benchmark_symbol is not None:
        row.benchmark_symbol = payload.benchmark_symbol.strip().upper() or None
    if payload.currency is not None:
        # A nonzero opening amount keeps its recorded denomination; zero changes
        # remain reporting configuration, never a cash/holding conversion.
        row.currency = payload.currency
    _flush(db)
    if before != (row.name, row.description):
        invalidate_account_research(db, owner_id, portfolio_id)
    return row


def delete_account(
    db: Session,
    owner_id: str,
    portfolio_id: str,
    *,
    expected_revision: int | None = None,
) -> None:
    row = owned_account(db, portfolio_id, owner_id, lock=True)
    _check_revision(row, expected_revision)
    invalidate_account_research(db, owner_id, portfolio_id, children=True)
    db.delete(row)
    _flush(db)
