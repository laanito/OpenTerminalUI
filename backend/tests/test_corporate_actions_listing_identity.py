"""An empty company calendar must never select a different exchange/listing."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from backend.equity.services import corporate_actions as ca


@pytest.fixture
def sources(monkeypatch):
    calls = []

    async def nse_symbols():
        return {"RELIANCE"}

    async def no_profile(_symbol):
        return {}

    async def no_fo(_symbol):
        return False

    monkeypatch.setattr(ca.market_classifier, "_cache", {})
    monkeypatch.setattr(ca.market_classifier, "_load_nse_symbols", nse_symbols)
    monkeypatch.setattr(ca.market_classifier, "_fetch_fmp_profile", no_profile)
    monkeypatch.setattr(ca.market_classifier, "_has_indian_fo", no_fo)

    async def summary(symbol, modules):
        calls.append(("summary", symbol))
        return {}

    async def chart(symbol, **kwargs):
        calls.append(("chart", symbol))
        return {"chart": {"result": [{"events": {}}]}}

    async def nse(endpoint, params):
        calls.append(("nse", params["symbol"]))
        return []

    async def fmp(endpoint, params):
        calls.append(("fmp", endpoint))
        return []

    fetcher = SimpleNamespace(
        yahoo=SimpleNamespace(get_quote_summary=summary, get_chart=chart),
        nse=SimpleNamespace(_request=nse),
        fmp=SimpleNamespace(_symbol=lambda symbol: symbol, _get=fmp),
    )

    async def get_fetcher():
        return fetcher

    monkeypatch.setattr(ca, "get_unified_fetcher", get_fetcher)
    return fetcher, calls


@pytest.mark.parametrize("symbol", ["NVDA", "AAPL", "JEIP.DE", "BRK-B"])
def test_empty_calendar_keeps_native_listing_and_skips_nse(sources, symbol):
    _, calls = sources

    async def run():
        service = ca.CorporateActionsService()
        assert await service._fetch_yahoo_events(symbol) == []
        assert await service._fetch_yahoo_chart_dividends(symbol) == []
        assert await service._fetch_nse_events(symbol) == []

    asyncio.run(run())
    assert calls == [("summary", symbol), ("chart", symbol)]


@pytest.mark.parametrize("symbol,native,nse", [
    ("RELIANCE", "RELIANCE.NS", "RELIANCE"),
    ("RELIANCE.NS", "RELIANCE.NS", "RELIANCE"),
    ("RELIANCE.BO", "RELIANCE.BO", None),
])
def test_known_india_listing_preserves_its_exchange(sources, symbol, native, nse):
    _, calls = sources

    async def run():
        service = ca.CorporateActionsService()
        await service._fetch_yahoo_events(symbol)
        await service._fetch_yahoo_chart_dividends(symbol)
        await service._fetch_nse_events(symbol)

    asyncio.run(run())
    assert calls == [("summary", native), ("chart", native)] + ([("nse", nse)] if nse else [])


@pytest.mark.parametrize("symbol", ["GC=F", "SI=F", "^GSPC", "EURUSD=X", "BTC-USD", "BTC-EUR"])
def test_non_company_assets_do_not_query_company_event_providers(sources, symbol):
    _, calls = sources

    async def run():
        service = ca.CorporateActionsService()
        for method in (service._fetch_yahoo_events, service._fetch_yahoo_chart_dividends,
                       service._fetch_nse_events, service._fetch_fmp_dividends_splits, service._fetch_fmp_ipo):
            assert await method(symbol) == []

    asyncio.run(run())
    assert calls == []


def test_provider_failure_never_changes_listing(sources):
    fetcher, calls = sources

    async def failed_summary(symbol, modules):
        calls.append(("summary", symbol))
        raise RuntimeError("Provider unavailable")

    async def failed_chart(symbol, **kwargs):
        calls.append(("chart", symbol))
        raise RuntimeError("Provider unavailable")

    fetcher.yahoo.get_quote_summary = failed_summary
    fetcher.yahoo.get_chart = failed_chart

    async def run():
        service = ca.CorporateActionsService()
        assert await service._fetch_yahoo_events("NVDA") == []
        assert await service._fetch_yahoo_chart_dividends("NVDA") == []

    asyncio.run(run())
    assert calls == [("summary", "NVDA"), ("chart", "NVDA")]


def test_resolved_indian_dividend_keeps_original_holding_symbol(sources):
    fetcher, _ = sources

    async def chart(symbol, **kwargs):
        assert symbol == "RELIANCE.NS"
        return {"chart": {"result": [{"events": {"dividends": {
            "one": {"date": 1767225600, "amount": 2.5},
        }}}]}}

    fetcher.yahoo.get_chart = chart
    events = asyncio.run(ca.CorporateActionsService()._fetch_yahoo_chart_dividends("RELIANCE"))
    assert len(events) == 1
    assert events[0].symbol == "RELIANCE"
    assert events[0].value == "2.5 per share"
