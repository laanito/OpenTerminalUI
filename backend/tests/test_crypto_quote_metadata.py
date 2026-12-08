"""Synthetic provider -> adapter -> shared fetcher -> REST/MCP provenance parity."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.tests.test_agent_market import context
from backend.adapters.base import QuoteResponse
from backend.adapters.crypto import CryptoDataAdapter
from backend.core.unified_fetcher import UnifiedFetcher, _quote_payload_from_adapter
from backend.core.quote_metadata import quote_metadata, valid_provider_time
from backend.api.routes import public_api

EPOCH = 1760000000


@pytest.fixture
def upstream(monkeypatch, context):
    from backend.adapters import crypto
    requests=[]
    state=SimpleNamespace(gecko={"bitcoin":{"usd":123.45,"usd_24h_change":1.25,"last_updated_at":EPOCH}},status=200)
    class HTTP:
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def get(self,url,params):
            assert url=="https://api.coingecko.com/api/v3/simple/price"
            requests.append(params)
            return SimpleNamespace(status_code=state.status,json=lambda:state.gecko)
    monkeypatch.setattr(crypto.httpx,"AsyncClient",lambda **kw:HTTP())
    yahoo=SimpleNamespace(get_quotes=AsyncMock(return_value=[{"symbol":"BTC-USD","regularMarketPrice":234.56,
        "currency":"USD","regularMarketTime":EPOCH,"regularMarketChange":1,"regularMarketChangePercent":.5}]))
    adapter=CryptoDataAdapter(yahoo)
    class Registry:
        async def invoke(self,exchange,method,symbol):
            assert exchange=="CRYPTO" and method=="get_quote" and symbol=="CRYPTO:BTC-USD"
            return await adapter.get_quote(symbol)
    monkeypatch.setattr("backend.core.unified_fetcher.get_adapter_registry",lambda:Registry())
    fetcher=UnifiedFetcher(nse=None,yahoo=None,fmp=None,finnhub=None,kite=None)
    async def factory():return fetcher
    context.service.fetcher_factory=factory
    monkeypatch.setattr(public_api,"get_unified_fetcher",factory)
    return SimpleNamespace(context=context,state=state,requests=requests,yahoo=yahoo,adapter=adapter)


@pytest.mark.asyncio
@pytest.mark.parametrize("provider,semantics,price",[("coingecko","provider_update_time",123.45),("yahoo","provider_market_time",234.56)])
async def test_rest_and_mcp_preserve_actual_feed_time_and_distinguish_retrieval(upstream,provider,semantics,price):
    u=upstream
    if provider=="yahoo":u.state.status=429
    mcp=await u.context.service.quote("CRYPTO:BTC")
    rest=await public_api.get_public_quote("BTC-USD")
    assert mcp.status=="available" and mcp.price==price and mcp.source==provider
    assert mcp.quote_time==datetime.fromtimestamp(EPOCH,timezone.utc)
    assert mcp.quote_time_semantics==semantics and mcp.freshness=="not_established"
    assert mcp.retrieved_at>mcp.quote_time
    meta=rest["meta"]
    assert rest["data"]["last_price"]==price
    assert meta["source"]=="openterminalui" and meta["timestamp_semantics"]=="response_generated_at"
    assert meta["quote_source"]==provider and meta["quote_time"]==mcp.model_dump(mode="json")["quote_time"]
    assert meta["quote_time_semantics"]==semantics and meta["freshness"]=="not_established"
    assert datetime.fromisoformat(meta["timestamp"])>mcp.quote_time
    assert all(r["include_last_updated_at"]=="true" for r in u.requests)
    if provider=="coingecko":u.yahoo.get_quotes.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("timestamp",[None,True,0,-1,float("inf"),float("nan"),10**1000,"not-a-time"])
async def test_missing_or_invalid_update_time_keeps_known_provider_but_stays_partial(upstream,timestamp):
    u=upstream;u.state.gecko["bitcoin"]["last_updated_at"]=timestamp
    result=await u.context.service.quote("CRYPTO:BTC")
    assert result.price==123.45 and result.source=="coingecko" and result.status=="partial"
    assert result.quote_time is None and result.quote_time_semantics=="unavailable"
    assert result.issues==["market_timestamp_unavailable"]
    rest=await public_api.get_public_quote("BTC-USD")
    assert rest["meta"]["quote_time"] is None and rest["meta"]["quote_source"]=="coingecko"
    assert rest["meta"]["timestamp"]  # A fresh response does not imply fresh market evidence.


@pytest.mark.asyncio
async def test_future_update_time_and_missing_yahoo_time_are_never_replaced_with_now(upstream):
    u=upstream;u.state.gecko["bitcoin"]["last_updated_at"]=(datetime.now(timezone.utc)+timedelta(days=1)).timestamp()
    result=await u.context.service.quote("CRYPTO:BTC")
    assert result.quote_time is None and result.status=="partial"
    u.state.status=503
    u.yahoo.get_quotes.return_value=[{"symbol":"BTC-USD","regularMarketPrice":123.45,"currency":"USD"}]
    result=await u.context.service.quote("CRYPTO:BTC")
    assert result.source=="yahoo" and result.quote_time is None and result.status=="partial"


@pytest.mark.asyncio
async def test_unrelated_yahoo_response_is_not_relabelled_as_requested_pair(upstream):
    u=upstream;u.state.status=429
    u.yahoo.get_quotes.return_value=[{"symbol":"ETH-USD","regularMarketPrice":123.45,"regularMarketTime":EPOCH}]
    assert await u.adapter.get_quote("BTC-USD") is None


def test_legacy_adapter_ts_and_unknown_providers_remain_unverified():
    for fields in [{},{"provider":"unknown-provider","quote_time":"2026-01-01T10:00:00Z","quote_time_semantics":"provider_market_time"}]:
        payload=_quote_payload_from_adapter(QuoteResponse(symbol="BTC-USD",price=123.45,ts=datetime.now(timezone.utc).isoformat(),**fields))
        assert quote_metadata(payload,"adapter")==("adapter",None,"unavailable")
    payload=_quote_payload_from_adapter(QuoteResponse(symbol="BTC-USD",price=123.45,provider="coingecko",
        quote_time="2026-01-01T10:00:00Z",quote_time_semantics="provider_market_time"))
    assert quote_metadata(payload,"adapter")==("coingecko",None,"unavailable")


@pytest.mark.parametrize("raw",["2026-01-01T10:00:00",True,0,-1,float("inf"),10**1000,[]])
def test_provider_time_never_assumes_naive_zone_or_accepts_invalid_values(raw):
    assert valid_provider_time(raw,allow_iso=True) is None


@pytest.mark.asyncio
async def test_rest_keeps_legacy_data_shape_and_does_not_invent_unknown_provider(monkeypatch):
    payload={"symbol":"BTC-USD","last_price":123.45,"ts":datetime.now(timezone.utc).isoformat()}
    async def factory():return SimpleNamespace(fetch_quote=AsyncMock(return_value=payload))
    monkeypatch.setattr(public_api,"get_unified_fetcher",factory)
    result=await public_api.get_public_quote("BTC-USD")
    assert result["data"]==payload
    assert result["meta"]["quote_source"]=="adapter" and result["meta"]["quote_time"] is None
