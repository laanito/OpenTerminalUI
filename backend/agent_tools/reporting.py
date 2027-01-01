"""Bounded one-account projection of the shared dated-FX reporting engine."""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import math
from datetime import date, datetime, timezone
from types import SimpleNamespace
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func
from sqlalchemy.orm import Session, sessionmaker
from starlette.concurrency import run_in_threadpool

from backend.agent_tools.portfolio import AccountScope, AllowedIDs, scope_name
from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction
from backend.services.portfolio_accounts import owned_accounts
from backend.services.portfolio_reporting import METHOD, consolidate_portfolios
from backend.services.portfolio_opening_cash import OriginStatus

logger = logging.getLogger(__name__)
ReportingCurrency = Literal["USD", "EUR", "GBP", "JPY", "CHF", "AUD", "CAD", "INR"]
MAX_HOLDINGS, MAX_TRANSACTIONS, MAX_SYMBOLS, MAX_FX = 100, 500, 20, 50
REPORT_SECONDS, PROVIDER_SECONDS = 30, 8


def membership_fingerprint(holdings, transactions):
    """Source membership only; deliberately not an amount/content revision."""
    payload = [sorted(str(row.id) for row in holdings), sorted(str(row.id) for row in transactions)]
    return hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()


class StrictResult(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Metric(StrictResult):
    value: float | None
    known_value: float
    complete_items: int = Field(ge=0, le=MAX_TRANSACTIONS)
    total_items: int = Field(ge=0, le=MAX_TRANSACTIONS)
    unit: Literal["lot", "portfolio"]
    status: Literal["complete", "partial", "unavailable"]


class Metrics(StrictResult):
    market_value: Metric
    cost_basis: Metric
    unrealized_pnl: Metric
    cash_balance: Metric
    net_liquidation_value: Metric
    realized_pnl: Metric
    fees: Metric
    dividend_income_ytd: Metric


class FXEvidence(StrictResult):
    base_currency: str = Field(max_length=8)
    quote_currency: str = Field(max_length=8)
    rate: float = Field(gt=0)
    rate_at: datetime
    requested_date: date | None
    source: str = Field(max_length=128)
    source_symbol: str = Field(max_length=64)
    freshness: str = Field(max_length=32)
    cache_status: str = Field(max_length=32)
    degraded: bool
    degraded_reason: str | None = Field(max_length=512)


class OpeningCashNative(StrictResult):
    amount: float | None
    currency: str | None = Field(max_length=8)


class OpeningCashEvidence(StrictResult):
    native: OpeningCashNative
    reporting_value: float | None
    fx: FXEvidence | None
    boundary_date: date | None
    method: Literal["portfolio_creation_boundary", "recovered_opening_boundary"]
    origin_status: OriginStatus = Field(description="recorded: creation capture matches opening amount; recovered: separately documented later evidence, not creation capture; legacy_assumed: current base/boundary assumed with degraded totals; zero: neutral without provenance; unavailable: invalid evidence. None independently verifies funding.")
    origin_issue: str | None = Field(default=None,max_length=64)
    evidence_revision: int | None = Field(default=None,ge=1,le=9223372036854775807,strict=True)
    evidence_recorded_at: datetime | None = None


class AccountingIssue(StrictResult):
    code: str = Field(max_length=64)
    scope: str = Field(max_length=64)
    id: str = Field(max_length=64)
    source_currency: str | None = Field(max_length=8)
    target_currency: str = Field(max_length=8)
    requested_date: date | None
    message: str = Field(max_length=512)


class QuoteInput(StrictResult):
    symbol: str = Field(max_length=64)
    price: float | None = Field(ge=0)
    reported_unit: str | None = Field(max_length=8)
    status: Literal["observed", "unavailable"]
    time_semantics: Literal["snapshot_adapter_market_time_not_established"] = "snapshot_adapter_market_time_not_established"


class ReportResult(StrictResult):
    status: Literal["available", "partial", "degraded", "not_found", "scope_too_large", "unavailable"]
    portfolio_id: UUID
    account_scope: AccountScope
    reporting_currency: ReportingCurrency
    portfolio_currency: str | None = Field(default=None, max_length=8)
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    as_of: datetime | None = None
    method: Literal["native_dated_fx_by_portfolio_v1"] = METHOD
    metrics: Metrics | None = None
    opening_cash: OpeningCashEvidence | None = Field(default=None,description="Recorded opening amount/unit/boundary and valuation provenance; not current cash or verified deposit/execution evidence.")
    holdings_count: int | None = Field(default=None, ge=0, le=MAX_HOLDINGS)
    transactions_count: int | None = Field(default=None, ge=0, le=MAX_TRANSACTIONS)
    source_membership_fingerprint: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    accounting_issues: list[AccountingIssue] = Field(default_factory=list, max_length=20)
    accounting_issue_count: int = Field(default=0, ge=0)
    degraded_reasons: list[str] = Field(default_factory=list, max_length=20)
    degraded_reason_count: int = Field(default=0, ge=0)
    details_truncated: bool = False
    fx_rates: list[FXEvidence] = Field(default_factory=list, max_length=MAX_FX)
    quote_inputs: list[QuoteInput] = Field(default_factory=list, max_length=MAX_SYMBOLS)
    issues: list[Literal["report_unavailable", "report_scope_too_large"]] = Field(default_factory=list, max_length=1)
    evidence_scope: Literal["single_owned_account_current_shared_report_not_verified_complete_history"] = "single_owned_account_current_shared_report_not_verified_complete_history"
    monetary_semantics: Literal["explicit_reporting_currency_native_dated_fx_known_components_not_complete_totals"] = "explicit_reporting_currency_native_dated_fx_known_components_not_complete_totals"
    time_semantics: Literal["valuation_attempt_time_not_simultaneous_market_time_or_point_in_time_history"] = "valuation_attempt_time_not_simultaneous_market_time_or_point_in_time_history"
    snapshot_semantics: Literal["live_membership_checked_not_persisted_no_content_revision"] = "live_membership_checked_not_persisted_no_content_revision"
    opening_cash_semantics: Literal["recorded_or_recovered_boundary_not_verified_deposit_date"] = "recorded_or_recovered_boundary_not_verified_deposit_date"
    provider_access: Literal["current_snapshots_and_dated_fx_may_be_fetched"] = "current_snapshots_and_dated_fx_may_be_fetched"
    narratives_included: Literal[False] = False
    operation_data_included: Literal[False] = False
    generated_answer: Literal[False] = False


    @model_validator(mode="after")
    def coherent_report(self):
        completed = self.status in {"available", "partial", "degraded"}
        evidence = (self.metrics, self.as_of, self.holdings_count, self.transactions_count, self.source_membership_fingerprint, self.portfolio_currency)
        if completed and any(value is None for value in evidence): raise ValueError("Report evidence incomplete")
        if not completed and (any(value is not None for value in evidence) or self.accounting_issues or self.fx_rates or self.quote_inputs or self.degraded_reasons):
            raise ValueError("Failed report must not expose partial evidence")
        return self


class ScopeTooLarge(Exception):
    pass


def _text(value, maximum, *, nullable=False):
    if nullable and value is None: return
    if not isinstance(value, str) or len(value) > maximum: raise ValueError("Invalid recorded text")


def _number(value, *, nullable=False, minimum=None, positive=False):
    if nullable and value is None: return
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value): raise ValueError("Invalid recorded number")
    if (minimum is not None and value < minimum) or (positive and value <= 0): raise ValueError("Invalid recorded sign")


class PortfolioReports:
    def __init__(self, sessions: sessionmaker[Session], *, snapshot=None, resolve_rate=None):
        self.sessions, self.snapshot, self.resolve_rate = sessions, snapshot, resolve_rate

    def _load(self, owner: str, ids: AllowedIDs, portfolio_id: str):
        with self.sessions() as db:
            query = owned_accounts(db, owner).filter(Account.id == portfolio_id)
            if ids is not None: query = query.filter(Account.id.in_(ids))
            row = query.with_entities(Account.id, func.substr(Account.currency, 1, 9).label("currency"), Account.starting_cash, Account.created_at, Account.order_profile, Account.opening_cash_recorded_amount,
                func.substr(Account.opening_cash_recorded_currency,1,9).label("opening_cash_recorded_currency"), Account.opening_cash_recorded_at,
                func.substr(Account.opening_cash_recovery_id,1,37).label("opening_cash_recovery_id")).first()
            if row is None: return None
            account = SimpleNamespace(**row._mapping, name="")
            if account.opening_cash_recovery_id:
                from backend.services.portfolio_cash_recovery import load_recovered_origin
                account.opening_cash_recovery = load_recovered_origin(db,owner,portfolio_id,account.opening_cash_recovery_id)
            def sources(model, columns, maximum):
                return db.query(*columns).join(Account, Account.id == model.portfolio_id).filter(
                    Account.user_id == owner, Account.id == portfolio_id).order_by(model.id).limit(maximum+1).all()
            def references(model):
                return [func.substr(model.original_id, 1, 37).label("original_id"),
                        func.substr(model.original_created_at, 1, 41).label("original_created_at")]
            holdings = sources(Holding, [Holding.id, Holding.created_at, *references(Holding), Holding.portfolio_id, Holding.shares, Holding.cost_basis_per_share,
                func.substr(Holding.symbol, 1, 65).label("symbol"), func.substr(Holding.cost_basis_currency, 1, 9).label("cost_basis_currency"),
                func.substr(Holding.purchase_date, 1, 17).label("purchase_date"), func.substr(Holding.lot_id, 1, 65).label("lot_id")], MAX_HOLDINGS)
            # Select only the acquisition-date leaf needed by shared accounting,
            # never embedded opening/repair histories, hashes or narratives.
            transactions = sources(Transaction, [Transaction.id, Transaction.portfolio_id, Transaction.shares, Transaction.price, Transaction.fees, Transaction.created_at, *references(Transaction),
                *[func.substr(getattr(Transaction, name), 1, limit+1).label(name) for name, limit in (("symbol",64),("type",16),("currency",8),("fees_currency",8),("date",16),("lot_id",64))],
                func.substr(Transaction.operation_data["opening"]["acquisition_date"].as_string(), 1, 17).label("acquisition_date")], MAX_TRANSACTIONS)
            if len(holdings)>MAX_HOLDINGS or len(transactions)>MAX_TRANSACTIONS: raise ScopeTooLarge()
            holdings = [SimpleNamespace(**r._mapping, notes="") for r in holdings]
            txs = []
            for r in transactions:
                values=dict(r._mapping); acquisition=values.pop("acquisition_date")
                _text(acquisition, 16, nullable=True)
                txs.append(SimpleNamespace(**values, operation_data={"opening":{"acquisition_date":acquisition}}))
            _text(account.currency, 8); _number(account.starting_cash)
            units=[account.currency,*(h.cost_basis_currency for h in holdings),*(unit for t in txs for unit in (t.currency,t.fees_currency))]
            # The shared legacy calculator uppercases units. Reject unsupported
            # recorded spellings here rather than turning GBp into GBP/parity.
            if any(unit is not None and unit not in ReportingCurrency.__args__ for unit in units):
                raise ValueError("Unsupported recorded monetary unit")
            for h in holdings:
                _text(h.symbol,64); _text(h.lot_id,64); _text(h.purchase_date,16); _text(h.cost_basis_currency,8,nullable=True)
                _number(h.shares,positive=True); _number(h.cost_basis_per_share,nullable=True,minimum=0)
            for t in txs:
                for name, limit in (("symbol",64),("type",16),("date",16),("lot_id",64)): _text(getattr(t,name),limit)
                for name in ("currency","fees_currency"): _text(getattr(t,name),8,nullable=True)
                if t.type not in {"buy","sell","opening","dividend","deposit","withdrawal"}: raise ValueError("Unknown transaction kind")
                _number(t.shares,minimum=0,positive=t.type in {"buy","sell","opening"}); _number(t.price,nullable=t.type=="opening",minimum=0); _number(t.fees,minimum=0)
            if len({h.symbol for h in holdings})>MAX_SYMBOLS: raise ScopeTooLarge()
            return account, holdings, txs

    async def get(self, owner: str, ids: AllowedIDs, portfolio_id: UUID | str, reporting_currency: ReportingCurrency) -> ReportResult:
        portfolio_id=str(UUID(str(portfolio_id)))
        if reporting_currency not in ReportingCurrency.__args__: raise ValueError("Unsupported reporting currency")
        base=dict(portfolio_id=portfolio_id, account_scope=scope_name(ids), reporting_currency=reporting_currency)
        try:
            loaded=await run_in_threadpool(self._load,owner,ids,portfolio_id)
            if loaded is None: return ReportResult(status="not_found", **base)
            account, holdings, txs=loaded
            async with asyncio.timeout(REPORT_SECONDS):
                return await self._report(account,holdings,txs,base)
        except ScopeTooLarge:
            return ReportResult(status="scope_too_large",issues=["report_scope_too_large"],**base)
        except Exception as error:
            logger.warning("Portfolio report unavailable (%s)",type(error).__name__)
            return ReportResult(status="unavailable",issues=["report_unavailable"],**base)

    async def _report(self, account, holdings, txs, base):
        snapshot, resolve=self.snapshot,self.resolve_rate
        if snapshot is None:
            from backend.api.deps import fetch_stock_snapshot_coalesced
            snapshot=fetch_stock_snapshot_coalesced
        if resolve is None:
            from backend.services.forex_service import service
            resolve=service.get_valuation_rate
        limiter=asyncio.Semaphore(4)
        async def quote(symbol):
            try:
                async with limiter, asyncio.timeout(PROVIDER_SECONDS): raw=await snapshot(symbol)
                if not isinstance(raw,dict): return symbol,{}
                # Adapter may not identify source/market time; do not manufacture either.
                _text(raw.get("currency"),8,nullable=True); _text(raw.get("exchange"),64,nullable=True)
                return symbol,{key:raw.get(key) for key in ("current_price","currency","exchange")}
            except Exception: return symbol,{}
        quotes=dict(await asyncio.gather(*(quote(s) for s in sorted({h.symbol for h in holdings}))))
        calls=0
        async def rate(source,target,day):
            nonlocal calls
            calls+=1
            if calls>MAX_FX: raise ScopeTooLarge()
            try:
                async with limiter, asyncio.timeout(PROVIDER_SECONDS): payload=await resolve(source,target,day)
                evidence=FXEvidence.model_validate(payload)
                if (evidence.base_currency,evidence.quote_currency,evidence.requested_date)!=(source,target,day):
                    raise ValueError("Mismatched FX evidence")
                return evidence.model_dump()
            except Exception:
                # The shared calculator includes resolver error text in evidence.
                # Never expose upstream URLs, credentials or arbitrary exception text.
                raise ValueError("Dated FX evidence unavailable") from None
        raw=await consolidate_portfolios(portfolios=[account],holdings=holdings,transactions=txs,quotes=quotes,
            reporting_currency=base["reporting_currency"],resolve_rate=rate)
        # Shared engine records rate failures as issues. A request over budget must
        # not deliver an aggregate assembled from just the first budgeted rates.
        if calls>MAX_FX: raise ScopeTooLarge()
        accounting=raw["portfolios"][0]["accounting"]
        if len(accounting["fx_rates"])>MAX_FX: raise ScopeTooLarge()
        quote_inputs=[]
        for symbol,q in quotes.items():
            price=q.get("current_price"); unit=q.get("currency")
            valid=isinstance(price,(int,float)) and not isinstance(price,bool) and math.isfinite(price) and price>=0
            quote_inputs.append(QuoteInput(symbol=symbol,price=price if valid else None,reported_unit=unit,
                status="observed" if valid else "unavailable"))
        reasons=raw["degraded_reasons"]
        if any(not isinstance(reason,str) or len(reason)>512 for reason in reasons): raise ValueError("Invalid degradation evidence")
        return ReportResult(status="available" if raw["status"]=="complete" else raw["status"],
            portfolio_currency=account.currency,as_of=raw["as_of"],metrics=raw["metrics"],opening_cash=accounting["opening_cash"],
            holdings_count=len(holdings),transactions_count=len(txs),source_membership_fingerprint=membership_fingerprint(holdings,txs),
            accounting_issues=accounting["issues"][:20],accounting_issue_count=len(accounting["issues"]),
            degraded_reasons=reasons[:20],degraded_reason_count=len(reasons),
            details_truncated=len(accounting["issues"])>20 or len(reasons)>20,
            fx_rates=accounting["fx_rates"],quote_inputs=quote_inputs,**base)
