"""Bounded account settings reads, never portfolio valuation or implicit creation."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import UUID
from types import SimpleNamespace

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session, sessionmaker
from starlette.concurrency import run_in_threadpool

from backend.models import PortfolioORM as Account
from backend.services.portfolio_accounts import owned_accounts
from backend.services.portfolio_opening_cash import ORIGIN_FIELDS, OpeningCashOriginSummary, opening_cash_origin_summary
from backend.services.portfolio_cash_recovery import load_recovered_origin

logger = logging.getLogger(__name__)
AccountID = UUID
AccountLimit = Annotated[int, Field(ge=1, le=20, strict=True)]
AllowedIDs = tuple[str, ...] | None
AccountScope = Literal["all_owned_current_and_future", "selected_owned"]


class AccountSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    id: UUID
    revision: int = Field(ge=1)
    name: str = Field(max_length=128)
    currency: str = Field(max_length=8,description="Current accounting base. It does not establish the original denomination of recorded starting_cash.")
    benchmark_symbol: str | None = Field(max_length=32)
    created_at: datetime
    truncated_fields: list[Literal["name", "currency", "benchmark_symbol", "description"]] = Field(default_factory=list, max_length=4)


class AccountDetail(AccountSummary):
    description: str = Field(max_length=20000)
    description_characters: int = Field(ge=0)
    starting_cash: float = Field(description="Unchanged recorded native opening amount, not current balance or an amount denominated by current currency. Inspect opening_cash_origin for validated original units; never infer a missing unit from current base.")
    opening_cash_origin: OpeningCashOriginSummary


class AccountReadBase(BaseModel):
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    account_scope: AccountScope
    evidence_scope: Literal["recorded_account_settings_only"] = "recorded_account_settings_only"
    timestamp_semantics: Literal["recorded_creation_wall_time_timezone_not_verified"] = "recorded_creation_wall_time_timezone_not_verified"
    monetary_semantics: Literal["current_base_separate_from_native_opening_cash_not_current_balance_no_fx_verification"] = "current_base_separate_from_native_opening_cash_not_current_balance_no_fx_verification"
    generated_answer: Literal[False] = False
    issues: list[str] = Field(default_factory=list, max_length=3)


class AccountListResult(AccountReadBase):
    status: Literal["available", "partial", "empty", "invalid_cursor", "unavailable"]
    accounts: list[AccountSummary] = Field(default_factory=list, max_length=20)
    has_more: bool = False
    next_after_id: UUID | None = None
    pagination_semantics: Literal["live_id_ascending_not_snapshot_keep_account_scope"] = "live_id_ascending_not_snapshot_keep_account_scope"


class AccountGetResult(AccountReadBase):
    status: Literal["available", "partial", "not_found", "unavailable"]
    account: AccountDetail | None = None
    selection_semantics: Literal["exact_permitted_account", "owner_earliest_created_then_id_never_first_permitted_or_auto_created"] = "exact_permitted_account"


def scope_name(ids: AllowedIDs) -> AccountScope:
    return "all_owned_current_and_future" if ids is None else "selected_owned"


def projection(*, detail=False):
    columns = [Account.id, Account.revision, Account.created_at]
    for name, maximum in (("name", 128), ("currency", 8), ("benchmark_symbol", 32)):
        columns.append(func.substr(getattr(Account, name), 1, maximum+1).label(name))
    if detail:
        columns.extend([func.substr(Account.description, 1, 20001).label("description"),
                        func.length(Account.description).label("description_characters"), Account.starting_cash,
                        Account.opening_cash_recorded_amount,Account.opening_cash_recorded_at,
                        func.substr(Account.opening_cash_recorded_currency,1,9).label("opening_cash_recorded_currency"),
                        func.substr(Account.opening_cash_recovery_id,1,37).label("opening_cash_recovery_id")])
    return columns


def project(row, *, detail=False, db=None, owner=None):
    values, truncated = dict(row._mapping), []
    if detail:
        source=SimpleNamespace(**values)
        identity=values.get("opening_cash_recovery_id")
        if isinstance(identity,str) and 0<len(identity)<=36:
            source.opening_cash_recovery=load_recovered_origin(db,owner,str(source.id),identity)
        values["opening_cash_origin"]=opening_cash_origin_summary(source)
        for key in (*ORIGIN_FIELDS,"opening_cash_recovery_id"):values.pop(key,None)
    for name, maximum in (("name", 128), ("currency", 8), ("benchmark_symbol", 32), ("description", 20000)):
        value = values.get(name)
        if isinstance(value, str) and len(value) > maximum:
            truncated.append(name)
            values[name] = value[:maximum]
    values["truncated_fields"] = truncated
    return (AccountDetail if detail else AccountSummary).model_validate(values)


class PortfolioReads:
    def __init__(self, sessions: sessionmaker[Session]):
        self.sessions = sessions

    def _query(self, db: Session, owner: str, ids: AllowedIDs, *, detail: bool = False):
        query = owned_accounts(db, owner).with_entities(*projection(detail=detail))
        return query if ids is None else query.filter(Account.id.in_(ids))

    def _list(self, owner: str, ids: AllowedIDs, limit: int, after_id: str | None) -> AccountListResult:
        scope = scope_name(ids)
        with self.sessions() as db:
            query = self._query(db, owner, ids)
            if after_id is not None:
                if query.filter(Account.id == after_id).first() is None:
                    return AccountListResult(status="invalid_cursor", account_scope=scope, issues=["cursor_unavailable_for_scope"])
                query = query.filter(Account.id > after_id)
            rows = query.order_by(Account.id.asc()).limit(limit+1).all()
            accounts = [project(row) for row in rows[:limit]]
            return AccountListResult(status="partial" if any(a.truncated_fields for a in accounts) else "available" if accounts else "empty",
                account_scope=scope, accounts=accounts, has_more=len(rows)>limit,
                next_after_id=accounts[-1].id if len(rows)>limit else None)

    def _get(self, owner: str, ids: AllowedIDs, account_id: str | None) -> AccountGetResult:
        with self.sessions() as db:
            query = self._query(db, owner, ids, detail=True)
            if account_id is None:
                # Identify the actual primary, not the earliest permitted account.
                primary = owned_accounts(db, owner).with_entities(Account.id).order_by(Account.created_at.asc(), Account.id.asc()).limit(1).scalar_subquery()
                query = query.filter(Account.id == primary)
            else:
                query = query.filter(Account.id == account_id)
            row = query.first()
            account = project(row, detail=True, db=db, owner=owner) if row is not None else None
            return AccountGetResult(status="not_found" if account is None else "partial" if account.truncated_fields else "available",
                account_scope=scope_name(ids), account=account, selection_semantics="exact_permitted_account" if account_id is not None else "owner_earliest_created_then_id_never_first_permitted_or_auto_created")

    async def list(self, owner: str, ids: AllowedIDs, limit: int = 10, after_id: UUID | str | None = None) -> AccountListResult:
        if type(limit) is not int or not 1 <= limit <= 20:
            raise ValueError("Use a limit from 1 to 20")
        after_id = str(UUID(str(after_id))) if after_id is not None else None
        try:
            return await run_in_threadpool(self._list, owner, ids, limit, after_id)
        except Exception as error:
            logger.warning("Portfolio account listing unavailable (%s)", type(error).__name__)
            return AccountListResult(status="unavailable", account_scope=scope_name(ids), issues=["account_read_unavailable"])

    async def get(self, owner: str, ids: AllowedIDs, account_id: UUID | str | None = None) -> AccountGetResult:
        account_id = str(UUID(str(account_id))) if account_id is not None else None
        try:
            return await run_in_threadpool(self._get, owner, ids, account_id)
        except Exception as error:
            logger.warning("Portfolio account detail unavailable (%s)", type(error).__name__)
            return AccountGetResult(status="unavailable", account_scope=scope_name(ids), issues=["account_read_unavailable"],
                selection_semantics="exact_permitted_account" if account_id is not None else "owner_earliest_created_then_id_never_first_permitted_or_auto_created")
