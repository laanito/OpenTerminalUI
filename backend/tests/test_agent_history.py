"""MCP history uses exact catalogue IDs and the existing strict evidence contract."""
import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from backend.tests.test_agent_market import context  # Shared temporary catalogue fixture.
from backend.tests.test_technical_inputs import chart


@pytest.fixture
def history_context(context):
    now = datetime.now(timezone.utc)
    days = [(now - timedelta(days=i)).date() for i in range(31, 0, -1)]
    context.state.raw = chart(days=days)
    context.state.source, context.state.feed = "yahoo", "yahoo_chart"
    async def fetch(symbol, *, range_str, interval):
        context.state.calls.append((symbol, range_str, interval))
        if context.state.error: raise context.state.error
        return context.state.raw, context.state.source, context.state.feed
    async def factory(): return SimpleNamespace(fetch_history_with_provenance=fetch)
    context.service.fetcher_factory = factory
    return context


@pytest.mark.asyncio
async def test_history_returns_bounded_current_source_closes_without_model_or_indicators(history_context):
    c = history_context
    result = await c.service.history("US:AAPL", 30)
    assert result.status == "available" and result.interval == "1d"
    assert c.state.calls == [("AAPL", "3mo", "1d")]
    assert result.history.observations == 29
    assert result.history.points[-1].provider_close != result.history.points[-1].adjusted_close
    assert result.history.quote_unit == "USD" and result.history.input_id.startswith("ti_")
    assert result.history.requested_end_date == result.retrieved_at.date()
    assert result.history.bar_completion == "not_verified"
    assert result.history_semantics == "current_source_history_not_point_in_time"
    assert "indicators" not in result.model_dump() and "never-copy" not in result.model_dump_json()
    result = await c.service.history("US:AAPL", 181)
    assert c.state.calls[-1] == ("AAPL", "6mo", "1d")
    assert len(result.history.points) <= 181


@pytest.mark.asyncio
@pytest.mark.parametrize("canonical,symbol,unit,crypto", [("EU:SAP", "SAP.DE", "EUR", False), ("CRYPTO:BTC", "BTC-USD", "USD", True)])
async def test_history_exact_listing_and_short_window_do_not_require_indicator_warmup(history_context, canonical, symbol, unit, crypto):
    c = history_context
    days = [(datetime.now(timezone.utc) - timedelta(days=i)).date() for i in range(10, 0, -1)]
    c.state.raw = chart(symbol, days=days, crypto=crypto)
    c.state.raw["chart"]["result"][0]["meta"]["currency"] = unit
    result = await c.service.history(canonical, 5)
    assert result.status == "available" and result.history.observations == 4
    assert result.history.quote_unit == unit and result.history.source_symbol == symbol
    assert c.state.calls == [(symbol, "3mo", "1d")]


@pytest.mark.asyncio
async def test_history_preserves_native_pence_and_staleness(history_context):
    c = history_context
    meta = c.state.raw["chart"]["result"][0]["meta"]
    meta.update(symbol="SHEL.L", currency="GBp")
    result = await c.service.history("UK:SHEL")
    assert result.status == "partial" and result.history.quote_unit == "GBp"
    assert result.issues == ["price_unit_differs_from_catalogue"]
    days = [(datetime.now(timezone.utc) - timedelta(days=i)).date() for i in range(50, 20, -1)]
    c.state.raw = chart(days=days)
    stale = await c.service.history("US:AAPL")
    assert stale.status == "partial" and stale.issues == ["history_stale"]


@pytest.mark.asyncio
@pytest.mark.parametrize("defect,reason", [("symbol", "source_symbol_mismatch"), ("currency", "quote_unit_unavailable"), ("dataGranularity", "daily_interval_unconfirmed"), ("close", "invalid_or_missing_close"), ("feed", "unsupported_or_unknown_feed")])
async def test_history_never_repairs_invalid_source_or_invents_identity(history_context, defect, reason):
    c = history_context
    row = c.state.raw["chart"]["result"][0]
    if defect == "feed": c.state.feed = "unidentified"
    elif defect == "close": row["indicators"]["quote"][0]["close"][-1] = None
    else: row["meta"][defect] = {"symbol": "SPY", "currency": None, "dataGranularity": "1h"}[defect]
    result = await c.service.history("US:AAPL")
    assert result.status == "unavailable" and result.history.points == []
    assert result.issues == [reason]


@pytest.mark.asyncio
async def test_history_unknown_and_unsupported_records_do_not_fetch(history_context):
    c = history_context
    assert (await c.service.history("AAPL")).status == "not_found"
    assert (await c.service.history("FUND")).status == "unsupported"
    assert (await c.service.history("UNKNOWN")).issues == ["provider_identity_unavailable"]
    assert not c.state.calls


@pytest.mark.asyncio
async def test_history_failure_timeout_and_cancellation(history_context, monkeypatch):
    c = history_context
    c.state.error = RuntimeError("PRIVATE_PROVIDER_DETAIL")
    failed = await c.service.history("US:AAPL")
    assert failed.issues == ["provider_error"] and "PRIVATE" not in failed.model_dump_json()
    async def slow_factory(): await asyncio.sleep(10)
    c.service.fetcher_factory = slow_factory
    monkeypatch.setattr("backend.agent_tools.market.PROVIDER_TIMEOUT_SECONDS", .01)
    assert (await c.service.history("US:AAPL")).issues == ["provider_timeout"]
    async def cancelled(): raise asyncio.CancelledError()
    c.service.fetcher_factory = cancelled
    with pytest.raises(asyncio.CancelledError): await c.service.history("US:AAPL")


@pytest.mark.asyncio
@pytest.mark.parametrize("lookback", [1, 182, True, 30.0, "30"])
async def test_history_bounds_apply_before_provider_io(history_context, lookback):
    with pytest.raises(ValueError): await history_context.service.history("US:AAPL", lookback)
    assert not history_context.state.calls
