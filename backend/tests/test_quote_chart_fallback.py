"""Portfolio snapshots may use matching Yahoo metadata when quote feeds fail."""
import asyncio
from types import SimpleNamespace

import pytest

from backend.core import unified_fetcher as uf
from backend.shared.market_classifier import StockClassification


@pytest.fixture
def context(monkeypatch):
    state = SimpleNamespace(symbol="GC=F", price=120.0, currency="USD", quotes=[], fmp={}, charts=[], meta=None)

    async def classify(symbol):
        return StockClassification(symbol=symbol, display_name=symbol, exchange="NASDAQ",
            country_code="US", country_name="United States", currency="USD", flag_emoji="US",
            has_futures=False, has_options=False, market_status="open")

    async def native(symbol):
        return symbol

    async def no_adapter(symbol):
        return "", symbol

    monkeypatch.setattr(uf.market_classifier, "classify", classify)
    monkeypatch.setattr(uf.market_classifier, "yfinance_symbol", native)
    monkeypatch.setattr(uf, "_adapter_exchange_and_symbol", no_adapter)
    monkeypatch.setattr(uf, "nse_public_enabled", lambda: False)

    async def quotes(symbols):
        return state.quotes

    async def summary(*args):
        return {}

    async def chart(symbol, range_str, interval):
        state.charts.append((symbol, range_str, interval))
        meta = state.meta if state.meta is not None else {"symbol": state.symbol, "regularMarketPrice": state.price,
            "currency": state.currency, "regularMarketTime": 1760000000, "chartPreviousClose": 100,
            "longName": "Reported native instrument"}
        return {"chart": {"result": [{"meta": meta,
            "indicators": {"quote": [{"close": [99]}]}}]}}

    async def fmp(symbol):
        return state.fmp

    async def profile(symbol):
        return {}

    fetcher = uf.UnifiedFetcher(nse=SimpleNamespace(),
        yahoo=SimpleNamespace(get_quotes=quotes, get_quote_summary=summary, get_chart=chart),
        fmp=SimpleNamespace(get_quote=fmp), finnhub=SimpleNamespace(get_company_profile=profile),
        kite=SimpleNamespace(resolve_access_token=lambda: None))
    return state, fetcher


@pytest.mark.parametrize("symbol", ["GC=F", "SI=F", "^GSPC", "EURUSD=X", "NVDA"])
def test_snapshot_recovers_native_metadata_without_corporate_fundamentals(context, symbol):
    state, fetcher = context
    state.symbol = symbol
    snapshot = asyncio.run(fetcher.fetch_stock_snapshot(symbol))
    assert snapshot["current_price"] == 120
    assert snapshot["currency"] == "USD"
    # The window's reference close is not the previous session's close.
    assert snapshot["change_pct"] is None
    assert snapshot["company_name"] == "Reported native instrument"
    assert snapshot["details"]["price_source"] == "yahoo_chart"
    assert state.charts == [(symbol, "5d", "1d")]


@pytest.mark.parametrize("unit", ["EUR", "GBp", None])
def test_reported_quote_unit_is_preserved_instead_of_classifier_default(context, unit):
    state, fetcher = context
    state.currency = unit
    snapshot = asyncio.run(fetcher.fetch_stock_snapshot("GC=F"))
    assert snapshot["currency"] == unit


@pytest.mark.parametrize("meta", [
    {}, {"symbol": "SI=F", "regularMarketPrice": 120},
    {"symbol": "GC=F"}, {"symbol": "GC=F", "regularMarketPrice": None},
    {"symbol": "GC=F", "regularMarketPrice": float("nan")},
    {"symbol": "GC=F", "regularMarketPrice": float("inf")},
    {"symbol": "GC=F", "regularMarketPrice": True},
    {"symbol": "GC=F", "regularMarketPrice": -1},
])
def test_missing_or_unrelated_metadata_never_uses_historical_candle_as_current_quote(context, meta):
    state, fetcher = context
    state.meta = meta
    assert asyncio.run(fetcher.fetch_quote("GC=F")) == {}
    assert len(state.charts) == 1


@pytest.mark.parametrize("source", ["yahoo", "fmp"])
def test_working_quote_source_does_not_fetch_chart(context, source):
    state, fetcher = context
    if source == "yahoo":
        state.quotes = [{"symbol": "GC=F", "regularMarketPrice": 125, "currency": "USD"}]
    else:
        state.fmp = {"symbol": "GC=F", "price": 125, "currency": "USD"}
    result = asyncio.run(fetcher.fetch_quote("GC=F"))
    assert result.get("regularMarketPrice", result.get("price")) == 125
    assert state.charts == []


def test_nonprice_quote_row_cannot_block_available_chart_metadata(context):
    state, fetcher = context
    state.quotes = [{"symbol": "GC=F", "shortName": "No price here"}]
    result = asyncio.run(fetcher.fetch_quote("GC=F"))
    assert result["regularMarketPrice"] == 120
    assert len(state.charts) == 1


def test_futures_snapshot_recovers_consolidated_value_without_fabricated_quote(context):
    from backend.tests.test_portfolio_reporting import holding, report
    state, fetcher = context

    async def run():
        snapshot = await fetcher.fetch_stock_snapshot("GC=F")
        result = await report(holdings=[holding(symbol="GC=F", shares=2)], quotes={"GC=F": snapshot})
        assert result["status"] == "complete"
        assert result["metrics"]["market_value"]["value"] == 240
        assert result["portfolios"][0]["accounting"]["issues"] == []
        state.meta = {"symbol": "SI=F", "regularMarketPrice": 999, "currency": "USD"}
        missing_snapshot = await fetcher.fetch_stock_snapshot("GC=F")
        missing = await report(holdings=[holding(symbol="GC=F", shares=2)], quotes={"GC=F": missing_snapshot})
        assert missing["status"] == "partial"
        assert missing["metrics"]["market_value"]["value"] is None

    asyncio.run(run())
