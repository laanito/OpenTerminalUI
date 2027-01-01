"""Validate opening-cash origin and value it once at its recorded boundary.

No source writes. Legacy current-base valuation remains an explicit assumption;
partial or inconsistent captured evidence must never fall back to that assumption.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import date, datetime, time, timezone
import math
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.services.forex_service import SUPPORTED_CURRENCIES
from backend.services.portfolio_accounting import RateResolver, calculate_portfolio_accounting

OriginStatus = Literal["recorded", "recovered", "legacy_assumed", "zero", "unavailable"]
ORIGIN_FIELDS = ("opening_cash_recorded_amount", "opening_cash_recorded_currency", "opening_cash_recorded_at")
LEGACY_REASON = "Opening cash denomination is assumed from legacy account settings."


def cached_rate_resolver(resolve_rate: RateResolver):
    """One request-local result/failure per pair/date, including opening money."""
    pending={}
    async def resolve(source,target,day):
        key=(source,target,day)
        if key not in pending:pending[key]=asyncio.create_task(resolve_rate(source,target,day))
        return await pending[key]
    return resolve


@dataclass(frozen=True)
class OpeningOrigin:
    status: OriginStatus
    amount: float | None
    currency: str | None
    boundary: date | None
    issue: str | None = None
    evidence_revision: int | None = None
    evidence_recorded_at: datetime | None = None


class OpeningCashOriginSummary(BaseModel):
    """Validated original units only; no reporting assumption, rate or narrative."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    origin_status: OriginStatus = Field(description="Internal origin-consistency status; not independent verification of funding or historical availability.")
    currency: str | None = Field(max_length=8, description="Validated original opening unit, independent of current accounting base. Null for assumed/unknown/invalid origin or neutral uncaptured zero.")
    boundary_date: date | None = Field(description="Captured or documented original calendar boundary, not a verified funding date. Null for unverified origins.")
    evidence_revision: int | None = Field(default=None,ge=1,le=9223372036854775807)
    evidence_recorded_at: datetime | None = Field(default=None,description="Later evidence recording wall time, separate from the original boundary; persisted timezone is not independently verified.")
    origin_issue: str | None = Field(default=None,max_length=64)

    @model_validator(mode="after")
    def consistent_original_units(self):
        validated=self.origin_status in {"recorded","recovered"}
        if validated:
            if self.currency not in SUPPORTED_CURRENCIES or self.boundary_date is None:
                raise ValueError("Validated opening origin needs original units and boundary")
            if self.origin_status=="recovered" and (self.evidence_revision is None or self.evidence_recorded_at is None):
                raise ValueError("Recovered origin needs its separate evidence clock")
        elif any(value is not None for value in (self.currency,self.boundary_date,self.evidence_revision,self.evidence_recorded_at)):
            raise ValueError("Unverified origin cannot expose validated original evidence")
        return self


def opening_cash_origin_summary(portfolio) -> OpeningCashOriginSummary:
    origin = resolve_opening_origin(portfolio)
    validated = origin.status in {"recorded", "recovered"}
    return OpeningCashOriginSummary(origin_status=origin.status,
        currency=origin.currency if validated else None,
        boundary_date=origin.boundary if validated else None,
        evidence_revision=origin.evidence_revision if validated else None,
        evidence_recorded_at=origin.evidence_recorded_at if validated else None,
        origin_issue=origin.issue)


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError
    return float(value)


def _day(value):
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).date() if value.tzinfo else value.date()
    if isinstance(value, date):return value
    if isinstance(value, str):return _day(datetime.fromisoformat(value))
    raise ValueError


def resolve_opening_origin(portfolio, *, as_of: date | None = None) -> OpeningOrigin:
    try:amount=_number(portfolio.starting_cash)
    except (ValueError,TypeError,AttributeError):return OpeningOrigin("unavailable",None,None,None,"opening_cash_amount_invalid")
    recorded=[getattr(portfolio,key,None) for key in ORIGIN_FIELDS]
    if all(value is None for value in recorded):
        identity = getattr(portfolio, "opening_cash_recovery_id", None)
        if identity is not None:
            try:
                if not isinstance(identity,str) or not identity or len(identity)>36:raise ValueError
                # Detached bounded MCP projections attach these scalars explicitly.
                recovery = getattr(portfolio, "opening_cash_recovery", None)
                if recovery is None:
                    from sqlalchemy.orm import object_session
                    from backend.services.portfolio_cash_recovery import load_recovered_origin
                    db = object_session(portfolio)
                    if db is not None:
                        recovery = load_recovered_origin(db, portfolio.user_id, portfolio.id, identity)
                if (recovery is None or recovery.id != identity or recovery.portfolio_id != portfolio.id
                        or recovery.result_code != "updated" or _number(recovery.amount) != amount
                        or amount < 0 or recovery.currency not in SUPPORTED_CURRENCIES
                        or type(recovery.revision) is not int or not 1 <= recovery.revision <= 9223372036854775807):
                    raise ValueError
                boundary = _day(recovery.boundary_date)
                recorded_day = _day(recovery.recorded_at)
                today = datetime.now(timezone.utc).date()
                if boundary > recorded_day or recorded_day > today or boundary > (as_of or today):
                    raise ValueError
                return OpeningOrigin("recovered", amount, recovery.currency, boundary,
                    evidence_revision=recovery.revision, evidence_recorded_at=recovery.recorded_at)
            except Exception:
                return OpeningOrigin("unavailable", amount, None, None, "opening_cash_recovery_invalid")
        # Zero is neutral even when no historical unit was captured. Never turn
        # this into a persisted original unit or a funded-base permission.
        if amount==0:return OpeningOrigin("zero",0,None,None)
        currency=getattr(portfolio,"currency",None)
        try:boundary=_day(portfolio.created_at)
        except (ValueError,TypeError,AttributeError):return OpeningOrigin("unavailable",amount,None,None,"opening_cash_boundary_invalid")
        if currency not in SUPPORTED_CURRENCIES:return OpeningOrigin("unavailable",amount,None,boundary,"opening_cash_unit_invalid")
        if boundary>(as_of or datetime.now(timezone.utc).date()):return OpeningOrigin("unavailable",amount,None,boundary,"opening_cash_boundary_invalid")
        return OpeningOrigin("legacy_assumed",amount,currency,boundary)
    if any(value is None for value in recorded):return OpeningOrigin("unavailable",amount,None,None,"opening_cash_origin_incomplete")
    try:
        captured=_number(recorded[0])
        boundary=_day(recorded[2])
    except (ValueError,TypeError):return OpeningOrigin("unavailable",amount,None,None,"opening_cash_origin_invalid")
    if captured<0 or recorded[1] not in SUPPORTED_CURRENCIES or boundary>(as_of or datetime.now(timezone.utc).date()):
        return OpeningOrigin("unavailable",amount,None,None,"opening_cash_origin_invalid")
    if captured!=amount:return OpeningOrigin("unavailable",amount,None,boundary,"opening_cash_origin_amount_mismatch")
    return OpeningOrigin("recorded",amount,recorded[1],boundary)


async def value_opening_cash(portfolio, target: str, resolve_rate: RateResolver, *, as_of: date | None = None):
    origin=resolve_opening_origin(portfolio,as_of=as_of)
    evidence={"native":{"amount":origin.amount,"currency":origin.currency},"reporting_value":None,"fx":None,
        "boundary_date":origin.boundary,"method":"recovered_opening_boundary" if origin.status=="recovered" else "portfolio_creation_boundary",
        "origin_status":origin.status,"origin_issue":origin.issue,
        "evidence_revision":origin.evidence_revision,"evidence_recorded_at":origin.evidence_recorded_at}
    issues=[]
    reasons=[LEGACY_REASON] if origin.status=="legacy_assumed" else []
    def unavailable(code):
        evidence["origin_issue"]=code
        issues.append({"code":code,"scope":"opening_cash","id":str(portfolio.id),"source_currency":origin.currency,
            "target_currency":target,"requested_date":origin.boundary,"message":"Opening cash origin or dated FX is unavailable; cash-dependent totals are withheld."})
    if origin.status=="unavailable":unavailable(origin.issue)
    elif origin.amount==0:evidence["reporting_value"]=0.0
    elif origin.currency==target:
        evidence["reporting_value"]=origin.amount
        evidence["fx"]={"base_currency":target,"quote_currency":target,"rate":1.0,
            "rate_at":datetime.combine(origin.boundary,time.min,tzinfo=timezone.utc),"requested_date":origin.boundary,
            "source":"identity","source_symbol":target*2,"freshness":"historical","cache_status":"identity","degraded":False,"degraded_reason":None}
    else:
        try:
            fx=await resolve_rate(origin.currency,target,origin.boundary)
            rate=_number(fx.get("rate"))
            if rate<=0 or not math.isfinite(origin.amount*rate):raise ValueError
            if fx.get("base_currency",origin.currency)!=origin.currency or fx.get("quote_currency",target)!=target:raise ValueError
            if "requested_date" in fx and (fx["requested_date"] is None or _day(fx["requested_date"])!=origin.boundary):raise ValueError
            evidence["reporting_value"]=origin.amount*rate
            evidence["fx"]=dict(fx)
            if fx.get("degraded"):reasons.append(str(fx.get("degraded_reason") or "Opening cash FX is degraded"))
        except Exception:unavailable("opening_cash_rate_unavailable")
    return evidence,issues,reasons


async def calculate_accounting_for_account(*, portfolio, base_currency: str, holdings, transactions, quotes,
    resolve_rate: RateResolver, as_of: datetime | None = None) -> dict[str, Any]:
    resolve_rate=cached_rate_resolver(resolve_rate)
    # Keep native opening money out of the low-level already-in-base input.
    accounting=await calculate_portfolio_accounting(base_currency=base_currency,starting_cash=0,
        order_profile=getattr(portfolio, "order_profile", None),
        holdings=holdings,transactions=transactions,quotes=quotes,resolve_rate=resolve_rate,as_of=as_of)
    day=_day(as_of) if as_of else None
    evidence,issues,reasons=await value_opening_cash(portfolio,base_currency,resolve_rate,as_of=day)
    value=evidence["reporting_value"]
    accounting["opening_cash"]=evidence
    accounting["issues"].extend(issues)
    accounting["degraded_reasons"]=list(dict.fromkeys([*accounting["degraded_reasons"],*reasons]))
    if evidence["fx"] is not None and evidence["fx"].get("source")!="identity" and evidence["fx"] not in accounting["fx_rates"]:accounting["fx_rates"].append(evidence["fx"])
    accounting["known_totals"]["cash_balance"]+=value if value is not None else 0
    totals=accounting["totals"]
    totals["cash_balance"]=totals["cash_balance"]+value if totals["cash_balance"] is not None and value is not None else None
    totals["net_liquidation_value"]=totals["total_value"]+totals["cash_balance"] if totals["total_value"] is not None and totals["cash_balance"] is not None else None
    accounting["status"]="partial" if accounting["issues"] else "degraded" if accounting["degraded_reasons"] else "complete"
    return accounting
