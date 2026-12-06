"""MCP projects existing technical evidence without new analysis or model work."""
from datetime import datetime, timedelta, timezone

import pytest

from backend.tests.test_agent_market import context
from backend.tests.test_agent_history import history_context
from backend.tests.test_technical_inputs import chart
from backend.services.technical_snapshots import TechnicalSnapshotRequest, build_technical_snapshot


@pytest.mark.asyncio
async def test_technical_is_one_collection_with_unchanged_shared_formulas_and_ids(history_context):
    c = history_context
    result = await c.service.technical("US:AAPL")
    expected = build_technical_snapshot(TechnicalSnapshotRequest(symbol="AAPL"), c.state.raw,
        source="yahoo", feed="yahoo_chart", retrieved_at=result.retrieved_at)
    assert result.status == "available" and not result.issues
    assert result.snapshot == expected
    assert c.state.calls == [("AAPL", "3mo", "1d")]
    assert result.snapshot.inputs.input_id == result.snapshot.indicators.input_id
    assert len(result.snapshot.indicators.metrics) == 3
    assert all(m.observation_id.startswith("to_") for m in result.snapshot.indicators.metrics)
    assert result.snapshot.indicators.annualized is False
    assert "never-copy" not in result.model_dump_json()


@pytest.mark.asyncio
@pytest.mark.parametrize("lookback,status,available", [(20, "unavailable", 0), (21, "partial", 1), (22, "available", 3)])
async def test_metric_warmup_does_not_change_history_availability(history_context, lookback, status, available):
    c = history_context
    result = await c.service.technical("US:AAPL", lookback)
    assert result.status == status and result.snapshot.inputs.status == "available"
    metrics = result.snapshot.indicators.metrics
    assert sum(m.status == "available" for m in metrics) == available
    assert all(m.value is None and m.reason == "insufficient_history" for m in metrics if m.status == "unavailable")
    assert bool(result.issues) == (status != "available")
    assert (await c.service.history("US:AAPL", lookback)).status == "available"


@pytest.mark.asyncio
async def test_bad_source_withholds_values_and_keeps_reason(history_context):
    c = history_context
    c.state.raw["chart"]["result"][0]["meta"]["symbol"] = "SPY"
    result = await c.service.technical("US:AAPL")
    assert result.status == "unavailable" and result.issues == ["source_symbol_mismatch"]
    assert result.snapshot.inputs.points == []
    assert all(m.value is None and m.observation_id is None for m in result.snapshot.indicators.metrics)


@pytest.mark.asyncio
async def test_native_units_and_staleness_remain_visible_with_valid_metrics(history_context):
    c = history_context
    days = [(datetime.now(timezone.utc) - timedelta(days=i)).date() for i in range(50, 20, -1)]
    c.state.raw = chart("SHEL.L", days=days)
    c.state.raw["chart"]["result"][0]["meta"]["currency"] = "GBp"
    result = await c.service.technical("UK:SHEL")
    assert result.status == "partial" and result.snapshot.status == "available"
    assert result.snapshot.inputs.quote_unit == "GBp"
    assert result.snapshot.indicators.freshness == "stale"
    assert result.issues == ["history_stale", "price_unit_differs_from_catalogue"]


@pytest.mark.asyncio
async def test_unresolved_and_unsupported_technical_requests_do_not_fetch(history_context):
    c = history_context
    assert (await c.service.technical("AAPL")).status == "not_found"
    unsupported = await c.service.technical("FUND")
    assert unsupported.status == "unsupported" and unsupported.snapshot is None
    assert not c.state.calls
    with pytest.raises(ValueError): await c.service.technical("US:AAPL", 182)
