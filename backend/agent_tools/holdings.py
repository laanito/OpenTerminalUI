"""Read recorded open lot rows, without quotes, ledger reconstruction or mutations."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session, sessionmaker
from starlette.concurrency import run_in_threadpool

from backend.agent_tools.portfolio import AccountScope, AllowedIDs, scope_name
from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding
from backend.services.portfolio_accounts import owned_accounts

logger = logging.getLogger(__name__)


class HoldingSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    id: UUID
    portfolio_id: UUID
    symbol: str = Field(max_length=64)
    lot_id: str = Field(max_length=64)
    shares: float
    cost_basis_per_share: float | None = Field(ge=0)
    cost_basis_currency: str | None = Field(max_length=8)
    purchase_date: str = Field(max_length=16)
    created_at: datetime
    truncated_fields: list[Literal["symbol", "lot_id", "cost_basis_currency", "purchase_date", "notes"]] = Field(default_factory=list, max_length=5)
    issues: list[Literal["recorded_quantity_nonpositive"]] = Field(default_factory=list, max_length=1)


class HoldingDetail(HoldingSummary):
    notes: str = Field(max_length=20000)
    notes_characters: int = Field(ge=0)


class HoldingsBase(BaseModel):
    portfolio_id: UUID
    account_scope: AccountScope
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    evidence_scope: Literal["recorded_open_lot_rows_only"] = "recorded_open_lot_rows_only"
    quantity_semantics: Literal["recorded_asset_units_not_verified_contract_exposure"] = "recorded_asset_units_not_verified_contract_exposure"
    cost_semantics: Literal["stored_unit_cost_and_recorded_cost_currency_not_ledger_replay_or_quote"] = "stored_unit_cost_and_recorded_cost_currency_not_ledger_replay_or_quote"
    date_semantics: Literal["recorded_purchase_or_opening_observation_not_verified_acquisition_date"] = "recorded_purchase_or_opening_observation_not_verified_acquisition_date"
    timestamp_semantics: Literal["recorded_creation_wall_time_timezone_not_verified"] = "recorded_creation_wall_time_timezone_not_verified"
    snapshot_semantics: Literal["live_read_not_persisted_no_content_revision"] = "live_read_not_persisted_no_content_revision"
    generated_answer: Literal[False] = False
    issues: list[str] = Field(default_factory=list, max_length=2)


class HoldingsResult(HoldingsBase):
    status: Literal["available", "partial", "empty", "not_found", "invalid_cursor", "unavailable"]
    holdings: list[HoldingSummary] = Field(default_factory=list, max_length=20)
    has_more: bool = False
    next_after_id: UUID | None = None
    pagination_semantics: Literal["live_id_ascending_not_snapshot_keep_portfolio"] = "live_id_ascending_not_snapshot_keep_portfolio"


class HoldingResult(HoldingsBase):
    status: Literal["available", "partial", "not_found", "unavailable"]
    holding: HoldingDetail | None = None


TEXT_LIMITS = {"symbol": 64, "lot_id": 64, "cost_basis_currency": 8, "purchase_date": 16, "notes": 20000}


def project(row, *, detail=False):
    values, truncated = dict(row._mapping), []
    for name, maximum in TEXT_LIMITS.items():
        value = values.get(name)
        if isinstance(value, str) and len(value) > maximum:
            truncated.append(name)
            values[name] = value[:maximum]
    values["truncated_fields"] = truncated
    values["issues"] = ["recorded_quantity_nonpositive"] if values["shares"] <= 0 else []
    return (HoldingDetail if detail else HoldingSummary).model_validate(values)


class HoldingReads:
    def __init__(self, sessions: sessionmaker[Session]):
        self.sessions = sessions

    def _account(self, db: Session, owner: str, ids: AllowedIDs, portfolio_id: str):
        query = owned_accounts(db, owner).with_entities(Account.id).filter(Account.id == portfolio_id)
        return query if ids is None else query.filter(Account.id.in_(ids))

    def _query(self, db: Session, owner: str, ids: AllowedIDs, portfolio_id: str, *, detail=False):
        columns = [Holding.id, Holding.portfolio_id, Holding.shares, Holding.cost_basis_per_share, Holding.created_at]
        for name, maximum in TEXT_LIMITS.items():
            if name != "notes" or detail:
                columns.append(func.substr(getattr(Holding, name), 1, maximum+1).label(name))
        if detail:
            columns.append(func.length(Holding.notes).label("notes_characters"))
        query = db.query(*columns).join(Account, Account.id == Holding.portfolio_id).filter(
            Account.user_id == owner, Account.id == portfolio_id)
        return query if ids is None else query.filter(Account.id.in_(ids))

    def _read(self, owner: str, ids: AllowedIDs, portfolio_id: str, holding_id: str | None, limit: int, after_id: str | None):
        detail = holding_id is not None
        result_type = HoldingResult if detail else HoldingsResult
        base = dict(portfolio_id=portfolio_id, account_scope=scope_name(ids))
        with self.sessions() as db:
            if self._account(db, owner, ids, portfolio_id).first() is None:
                return result_type(status="not_found", **base)
            query = self._query(db, owner, ids, portfolio_id, detail=detail)
            if detail:
                row = query.filter(Holding.id == holding_id).first()
                holding = project(row, detail=True) if row is not None else None
                return HoldingResult(status="not_found" if holding is None else "partial" if holding.truncated_fields or holding.issues else "available", holding=holding, **base)
            if after_id is not None:
                if query.with_entities(Holding.id).filter(Holding.id == after_id).first() is None:
                    return HoldingsResult(status="invalid_cursor", issues=["cursor_unavailable_for_scope"], **base)
                query = query.filter(Holding.id > after_id)
            rows = query.order_by(Holding.id).limit(limit+1).all()
            holdings = [project(row) for row in rows[:limit]]
            return HoldingsResult(status="partial" if any(h.truncated_fields or h.issues for h in holdings) else "available" if holdings else "empty",
                holdings=holdings, has_more=len(rows)>limit, next_after_id=holdings[-1].id if len(rows)>limit else None, **base)

    async def list(self, owner: str, ids: AllowedIDs, portfolio_id: UUID | str, limit: int = 10, after_id: UUID | str | None = None) -> HoldingsResult:
        if type(limit) is not int or not 1 <= limit <= 20:
            raise ValueError("Use a limit from 1 to 20")
        portfolio_id = str(UUID(str(portfolio_id)))
        after_id = str(UUID(str(after_id))) if after_id is not None else None
        try:
            return await run_in_threadpool(self._read, owner, ids, portfolio_id, None, limit, after_id)
        except Exception as error:
            logger.warning("Portfolio holdings unavailable (%s)", type(error).__name__)
            return HoldingsResult(status="unavailable", portfolio_id=portfolio_id, account_scope=scope_name(ids), issues=["holding_read_unavailable"])

    async def get(self, owner: str, ids: AllowedIDs, portfolio_id: UUID | str, holding_id: UUID | str) -> HoldingResult:
        portfolio_id, holding_id = str(UUID(str(portfolio_id))), str(UUID(str(holding_id)))
        try:
            return await run_in_threadpool(self._read, owner, ids, portfolio_id, holding_id, 1, None)
        except Exception as error:
            logger.warning("Portfolio holding detail unavailable (%s)", type(error).__name__)
            return HoldingResult(status="unavailable", portfolio_id=portfolio_id, account_scope=scope_name(ids), issues=["holding_read_unavailable"])
