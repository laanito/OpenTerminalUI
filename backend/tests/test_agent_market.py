"""Public listing/quote semantics, without network, private sources or fake routes."""
import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.agent_tools.market import MarketResearch
from backend.instruments.models import InstrumentMaster
from backend.shared.db import Base


@pytest.fixture
def context(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'catalogue.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine, tables=[InstrumentMaster.__table__])
    sessions = sessionmaker(bind=engine)
    with sessions.begin() as db:
        db.add_all([
            InstrumentMaster(canonical_id="US:AAPL", display_symbol="AAPL", name="Apple US", type="equity", exchange="NASDAQ", currency="USD", vendor_mappings_json={"yahoo": "AAPL"}),
            InstrumentMaster(canonical_id="EU:AAPL", display_symbol="APC.DE", name="Apple Europe", type="equity", exchange="XETRA", currency="EUR", vendor_mappings_json={"yahoo": "APC.DE"}),
            InstrumentMaster(canonical_id="CRYPTO:BTC", display_symbol="BTC-USD", name="Bitcoin", type="crypto", exchange="CRYPTO", currency="USD", vendor_mappings_json={"yahoo": "BTC-USD"}),
            InstrumentMaster(canonical_id="EU:SAP", display_symbol="SAP.DE", name="SAP", type="equity", exchange="XETRA", currency="EUR", vendor_mappings_json={"yahoo": "SAP.DE"}),
            InstrumentMaster(canonical_id="UK:SHEL", display_symbol="SHEL.L", name="Shell", type="equity", exchange="LSE", currency="GBP", vendor_mappings_json={"yahoo": "SHEL.L"}),
            InstrumentMaster(canonical_id="UNKNOWN", display_symbol="UNKNOWN", name="Missing mapping", type="equity", exchange="NYSE", currency="USD"),
            InstrumentMaster(canonical_id="FUND", display_symbol="FUND", name="NAV fund", type="fund", exchange="OTHER", currency="EUR", vendor_mappings_json={"yahoo": "FUND"}),
        ])
    state = SimpleNamespace(payload={"symbol": "AAPL", "regularMarketPrice": 150.25, "currency": "USD", "regularMarketTime": 1760000000}, calls=[], error=None)
    async def quote(symbol):
        state.calls.append(symbol)
        if state.error: raise state.error
        return state.payload
    async def factory(): return SimpleNamespace(fetch_quote=quote)
    yield SimpleNamespace(state=state, sessions=sessions, service=MarketResearch(sessions, factory))
    engine.dispose()


@pytest.mark.asyncio
async def test_resolve_keeps_candidates_and_market_ranks_without_filtering(context):
    result = await context.service.resolve("Apple", "EU", 1)
    assert result.status == "matches" and result.has_more
    assert result.candidates[0].canonical_id == "EU:AAPL"
    both = await context.service.resolve("Apple", "EU", 20)
    assert {row.canonical_id for row in both.candidates} == {"US:AAPL", "EU:AAPL"}
    assert not context.state.calls
    empty = await context.service.resolve("nonexistent")
    assert empty.status == "no_matches"


@pytest.mark.asyncio
async def test_resolution_keeps_search_snapshot_when_catalogue_changes(context, monkeypatch):
    from backend.agent_tools import market
    original_search = market.search_instruments

    def search_then_remove(db, *args, **kwargs):
        matches = original_search(db, *args, **kwargs)
        # Model a source refresh removing a matched listing before any ID reload.
        db.query(InstrumentMaster).filter(InstrumentMaster.canonical_id == "EU:AAPL").delete()
        db.commit()
        return matches

    monkeypatch.setattr(market, "search_instruments", search_then_remove)
    result = await context.service.resolve("Apple", "EU", 1)
    assert result.status == "matches" and result.has_more
    assert result.candidates[0].canonical_id == "EU:AAPL"
    assert result.candidates[0].provider_symbol == "APC.DE"
    assert result.candidates[0].catalogue_currency == "EUR"
    assert not context.state.calls
    # A later quote still validates the current catalogue; no guessed fallback.
    assert (await context.service.quote("EU:AAPL")).status == "not_found"


@pytest.mark.asyncio
async def test_catalogue_failure_logs_only_exception_class(context, monkeypatch, caplog):
    def broken(*args, **kwargs):
        raise RuntimeError("PRIVATE_DATABASE_DETAIL")

    monkeypatch.setattr("backend.agent_tools.market.search_instruments", broken)
    result = await context.service.resolve("Apple")
    assert result.status == "unavailable" and result.issues == ["catalogue_unavailable"]
    assert "MCP catalogue resolution failed (RuntimeError)" in caplog.text
    assert "PRIVATE_DATABASE_DETAIL" not in caplog.text + result.model_dump_json()


@pytest.mark.asyncio
@pytest.mark.parametrize("canonical,symbol,unit", [("US:AAPL", "AAPL", "USD"), ("CRYPTO:BTC", "BTC-USD", "USD"), ("EU:SAP", "SAP.DE", "EUR")])
async def test_quote_preserves_exact_identity_native_unit_and_reported_time(context, canonical, symbol, unit):
    context.state.payload = {"symbol": symbol, "regularMarketPrice": 150.25, "currency": unit, "regularMarketTime": 1760000000}
    result = await context.service.quote(canonical)
    assert result.status == "available" and result.price == 150.25 and result.price_unit == unit
    assert result.quote_time == datetime.fromtimestamp(1760000000, timezone.utc)
    assert result.freshness == "not_established"
    assert context.state.calls == [symbol]


@pytest.mark.asyncio
async def test_pence_are_not_converted_and_missing_fields_are_not_inferred(context):
    context.state.payload = {"symbol": "SHEL.L", "regularMarketPrice": 2500.25, "currency": "GBp"}
    result = await context.service.quote("UK:SHEL")
    assert result.price == 2500.25 and result.price_unit == "GBp" and result.status == "partial"
    assert "price_unit_differs_from_catalogue" in result.issues
    assert result.quote_time is None
    context.state.payload = {"symbol": "AAPL", "regularMarketPrice": 0.000001}
    result = await context.service.quote("US:AAPL")
    assert result.price == 0.000001 and result.price_unit is None
    assert result.status == "partial" and "price_unit_unavailable" in result.issues


@pytest.mark.asyncio
async def test_adapter_timestamp_is_not_mislabeled_as_market_time(context):
    context.state.payload = {"symbol": "BTC-USD", "last_price": 65000.25, "currency": "USD", "ts": datetime.now(timezone.utc).isoformat()}
    result = await context.service.quote("CRYPTO:BTC")
    assert result.source == "adapter" and result.quote_time is None
    assert result.status == "partial" and "adapter_provider_not_identified" in result.issues


@pytest.mark.asyncio
@pytest.mark.parametrize("price", [0, -1, True, float("nan"), float("inf"), "not-a-price"])
async def test_bad_values_are_unavailable_not_zero(context, price):
    context.state.payload["regularMarketPrice"] = price
    result = await context.service.quote("US:AAPL")
    assert result.status == "unavailable" and result.price is None
    assert result.model_dump_json()


@pytest.mark.asyncio
async def test_not_found_unsupported_and_missing_mapping_do_not_fetch(context):
    assert (await context.service.quote("AAPL")).status == "not_found"
    assert (await context.service.quote("FUND")).status == "unsupported"
    assert (await context.service.quote("UNKNOWN")).issues == ["provider_identity_unavailable"]
    assert not context.state.calls
    context.state.payload["symbol"] = "AAPL.NS"
    result = await context.service.quote("US:AAPL")
    assert result.status == "unavailable" and result.price is None
    assert result.issues == ["provider_symbol_mismatch"]


@pytest.mark.asyncio
async def test_provider_failure_timeout_and_catalogue_empty_are_distinct(context, monkeypatch):
    context.state.error = RuntimeError("PRIVATE_PROVIDER_TRACE")
    result = await context.service.quote("US:AAPL")
    assert result.issues == ["provider_unavailable"] and "PRIVATE" not in result.model_dump_json()
    async def slow(symbol): await asyncio.sleep(10)
    async def factory(): return SimpleNamespace(fetch_quote=slow)
    monkeypatch.setattr("backend.agent_tools.market.PROVIDER_TIMEOUT_SECONDS", .01)
    context.service.fetcher_factory = factory
    assert (await context.service.quote("US:AAPL")).issues == ["provider_timeout"]
    with context.sessions.begin() as db: db.query(InstrumentMaster).delete()
    assert (await context.service.resolve("Apple")).issues == ["catalogue_not_populated"]


@pytest.mark.asyncio
@pytest.mark.parametrize("query,limit", [(" ", 1), ("x" * 81, 1), ("a", 21), ("a", True)])
async def test_bounds_apply_to_direct_callers(context, query, limit):
    with pytest.raises(ValueError): await context.service.resolve(query, limit=limit)


@pytest.mark.asyncio
async def test_malformed_provider_metadata_and_invalid_unicode_are_bounded(context):
    context.state.payload["regularMarketTime"] = 10 ** 1000
    result = await context.service.quote("US:AAPL")
    assert result.quote_time is None and result.status == "partial"
    with pytest.raises(ValueError): await context.service.resolve("\ud800")
    with pytest.raises(ValueError): await context.service.quote("\ud800")
