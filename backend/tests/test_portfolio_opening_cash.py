"""One origin interpretation across accounting and consolidated valuation."""
import asyncio
from datetime import date, datetime, timezone
from types import SimpleNamespace as NS

import pytest

from backend.services.portfolio_opening_cash import resolve_opening_origin, value_opening_cash, calculate_accounting_for_account, LEGACY_REASON
from backend.services.portfolio_reporting import consolidate_portfolios


def portfolio(**changes):
    return NS(**(dict(id="synthetic",name="Synthetic",currency="EUR",starting_cash=100,
        created_at=datetime(2026,2,1),opening_cash_recorded_amount=100,opening_cash_recorded_currency="USD",
        opening_cash_recorded_at=datetime(2026,1,1))|changes))


def fx(source,target,day,rate=.8):
    return dict(base_currency=source,quote_currency=target,requested_date=day,rate=rate,
        rate_at=datetime(2026,1,1,tzinfo=timezone.utc),source="synthetic",source_symbol=source+target,
        freshness="historical",cache_status="fresh",degraded=False,degraded_reason=None)


def test_recorded_origin_uses_original_unit_and_boundary_across_both_accounting_paths():
    calls=[]
    async def rate(source,target,day):
        calls.append((source,target,day));return fx(source,target,day)
    p=portfolio()
    direct=asyncio.run(calculate_accounting_for_account(portfolio=p,base_currency="EUR",holdings=[],transactions=[],quotes={},resolve_rate=rate))
    report=asyncio.run(consolidate_portfolios(portfolios=[p],holdings=[],transactions=[],quotes={},reporting_currency="EUR",resolve_rate=rate))
    assert calls==[("USD","EUR",date(2026,1,1))]*2
    assert direct["totals"]["cash_balance"]==80 and report["metrics"]["cash_balance"]["value"]==80
    assert direct["totals"]["net_liquidation_value"]==80 and report["metrics"]["net_liquidation_value"]["value"]==80
    assert direct["opening_cash"]==report["portfolios"][0]["opening_cash"]
    assert direct["opening_cash"]["origin_status"]=="recorded" and direct["opening_cash"]["native"]=={"amount":100,"currency":"USD"}
    assert p.starting_cash==100 and p.currency=="EUR"  # Pure reads, no relabel.


@pytest.mark.parametrize("changes,code",[
    ({"opening_cash_recorded_at":None},"opening_cash_origin_incomplete"),
    ({"opening_cash_recorded_amount":None},"opening_cash_origin_incomplete"),
    ({"opening_cash_recorded_currency":None},"opening_cash_origin_incomplete"),
    ({"opening_cash_recorded_amount":200},"opening_cash_origin_amount_mismatch"),
    ({"opening_cash_recorded_amount":float("nan")},"opening_cash_origin_invalid"),
    ({"opening_cash_recorded_currency":"GBp"},"opening_cash_origin_invalid"),
    ({"opening_cash_recorded_at":datetime(2099,1,1)},"opening_cash_origin_invalid"),
    ({"starting_cash":float("inf")},"opening_cash_amount_invalid"),
])
def test_inconsistent_capture_withholds_cash_and_nlv_without_current_base_fallback(changes,code):
    async def forbidden(*_args):raise AssertionError("Invalid origin must not fetch FX")
    result=asyncio.run(calculate_accounting_for_account(portfolio=portfolio(**changes),base_currency="EUR",holdings=[],transactions=[],quotes={},resolve_rate=forbidden))
    assert result["status"]=="partial" and result["totals"]["cash_balance"] is None and result["totals"]["net_liquidation_value"] is None
    assert result["totals"]["total_value"]==0 and result["known_totals"]["cash_balance"]==0
    assert result["issues"][0]["code"]==code and result["opening_cash"]["origin_status"]=="unavailable"


def test_legacy_funded_assumption_is_explicit_and_zero_does_not_invent_provenance():
    async def forbidden(*_args):raise AssertionError("No external FX needed")
    p=portfolio(currency="USD",opening_cash_recorded_amount=None,opening_cash_recorded_currency=None,opening_cash_recorded_at=None)
    result=asyncio.run(calculate_accounting_for_account(portfolio=p,base_currency="USD",holdings=[],transactions=[],quotes={},resolve_rate=forbidden))
    assert result["totals"]["cash_balance"]==100 and result["status"]=="degraded" and result["degraded_reasons"]==[LEGACY_REASON]
    assert result["opening_cash"]["origin_status"]=="legacy_assumed" and result["opening_cash"]["boundary_date"]==date(2026,2,1)
    p.starting_cash=0
    zero=resolve_opening_origin(p)
    assert zero.status=="zero" and zero.currency is None and zero.boundary is None
    assert p.opening_cash_recorded_currency is None


@pytest.mark.parametrize("mode",["failed","bad_rate","wrong_pair","wrong_date","overflow"])
def test_bad_fx_never_becomes_parity_or_a_zero_cash_total(mode):
    async def rate(source,target,day):
        if mode=="failed":raise RuntimeError("PRIVATE_PROVIDER_ERROR")
        value=fx(source,target,day,rate=0 if mode=="bad_rate" else 1e308 if mode=="overflow" else .8)
        if mode=="wrong_pair":value["base_currency"]="GBP"
        if mode=="wrong_date":value["requested_date"]=date(2025,1,1)
        return value
    result,issues,_=asyncio.run(value_opening_cash(portfolio(),"EUR",rate))
    assert result["reporting_value"] is None and issues[0]["code"]=="opening_cash_rate_unavailable"
    assert "PRIVATE_PROVIDER_ERROR" not in str(issues)


def test_recorded_zero_needs_no_fx_and_retains_its_original_unit():
    async def forbidden(*_args):raise AssertionError("Zero does not require FX")
    value,issues,reasons=asyncio.run(value_opening_cash(portfolio(starting_cash=0,opening_cash_recorded_amount=0),"EUR",forbidden))
    assert value["reporting_value"]==0 and value["native"]["currency"]=="USD" and not issues and not reasons


def test_origin_and_holding_cost_reuse_one_dated_fx_observation():
    calls=[]
    async def rate(source,target,day):
        calls.append((source,target,day));return fx(source,target,day,rate=1.2)
    p=portfolio(currency="USD",opening_cash_recorded_currency="EUR")
    holding=NS(id="synthetic-lot",symbol="SYNTH",shares=1,cost_basis_per_share=100,cost_basis_currency="EUR",purchase_date="2026-01-01",lot_id="lot")
    result=asyncio.run(calculate_accounting_for_account(portfolio=p,base_currency="USD",holdings=[holding],transactions=[],quotes={"SYNTH":{"current_price":10,"currency":"USD"}},resolve_rate=rate))
    assert calls==[("EUR","USD",date(2026,1,1))]
    assert result["totals"]["cash_balance"]==120 and result["totals"]["net_liquidation_value"]==130
    assert len(result["fx_rates"])==1
