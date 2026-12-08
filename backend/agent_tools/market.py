"""Bounded public catalogue resolution and quote observations.

Uses the same catalogue ranking and quote chain as the browser. No private data,
LLM calls, catalog writes, symbol guessing or database transaction across IO.
"""
from __future__ import annotations

import asyncio
import logging
import math
import re
from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from backend.instruments.models import InstrumentMaster
from backend.instruments.search import search_instruments
from backend.core.unified_fetcher import extract_quote_price
from backend.services.technical_inputs import TechnicalInstrumentInput
from backend.services.technical_snapshots import TechnicalSnapshot, TechnicalSnapshotRequest, collect_technical_snapshot

QueryText = Annotated[str, Field(min_length=1, max_length=80)]
CatalogueID = Annotated[str, Field(min_length=1, max_length=192)]
MarketContext = Literal["", "NASDAQ", "NYSE", "EU", "CRYPTO", "NSE", "BSE"]
PROVIDER_TIMEOUT_SECONDS = 15
_SYMBOL = re.compile(r"[A-Z0-9^][A-Z0-9.^=_-]{0,63}\Z")
_FUTURES_SYMBOL = re.compile(r"[A-Z0-9][A-Z0-9._-]*=F\Z")
logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class InstrumentReference(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    canonical_id: str = Field(max_length=192)
    display_symbol: str = Field(max_length=64)
    name: str | None = Field(default=None, max_length=256)
    asset_type: str = Field(max_length=32)
    exchange: str = Field(max_length=64)
    catalogue_currency: str | None = Field(default=None, max_length=16)
    provider_symbol: str | None = Field(default=None, max_length=64)


class ResolutionResult(BaseModel):
    status: Literal["matches", "no_matches", "unavailable"]
    query: str = Field(max_length=80)
    candidates: list[InstrumentReference] = Field(default_factory=list, max_length=20)
    has_more: bool = False
    source: Literal["instrument_catalogue"] = "instrument_catalogue"
    checked_at: datetime
    issues: list[str] = Field(default_factory=list, max_length=5)


class QuoteResult(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    status: Literal["available", "partial", "not_found", "unsupported", "unavailable"]
    canonical_id: str = Field(max_length=192)
    instrument: InstrumentReference | None = None
    price: float | None = None
    price_unit: str | None = Field(default=None, max_length=16)
    source: Literal["adapter", "nse", "yahoo", "yahoo_chart", "fmp", "finnhub"] | None = None
    quote_time: datetime | None = None
    retrieved_at: datetime
    freshness: Literal["not_established"] = "not_established"
    issues: list[str] = Field(default_factory=list, max_length=5)


class WindowResult(BaseModel):
    status: Literal["available", "partial", "not_found", "unsupported", "unavailable"]
    canonical_id: str = Field(max_length=192)
    instrument: InstrumentReference | None = None
    lookback_calendar_days: int = Field(ge=2, le=181)
    interval: Literal["1d"] = "1d"
    history_semantics: Literal["current_source_history_not_point_in_time"] = "current_source_history_not_point_in_time"
    retrieved_at: datetime
    issues: list[str] = Field(default_factory=list, max_length=5)


class HistoryResult(WindowResult):
    history: TechnicalInstrumentInput | None = None


class TechnicalResult(WindowResult):
    snapshot: TechnicalSnapshot | None = None


def validate_catalogue_id(canonical_id):
    if not isinstance(canonical_id, str) or not 1 <= len(canonical_id) <= 192:
        raise ValueError("Invalid catalogue ID")
    try:
        canonical_id.encode("utf-8")
    except UnicodeError:
        raise ValueError("Invalid catalogue ID") from None


def supported_listing(item):
    return item.asset_type.lower() in {"equity", "etf", "crypto"} and item.exchange.upper() not in {"NSE", "BSE"}


def supported_quote_listing(item):
    # Quote routing already handles Yahoo-native futures. History/technicals use
    # a separate evidence contract and must not gain coverage from this fix.
    return supported_listing(item) or (
        item.asset_type.lower() == "futures" and item.exchange.upper() not in {"NSE", "BSE"}
    )


def reference(row, vendor_mappings) -> InstrumentReference:
    mappings = vendor_mappings if isinstance(vendor_mappings, dict) else {}
    symbol = mappings.get("yahoo")
    symbol = symbol.strip().upper() if isinstance(symbol, str) else None
    return InstrumentReference(canonical_id=row.canonical_id, display_symbol=row.display_symbol,
        name=row.name, asset_type=row.type, exchange=row.exchange,
        catalogue_currency=row.currency,
        provider_symbol=symbol if symbol and _SYMBOL.fullmatch(symbol) else None)


def reported_time(payload, source) -> datetime | None:
    # Adapter `ts` is not reliable market time: some adapters set retrieval time.
    raw = payload.get("regularMarketTime") if source in {"yahoo", "yahoo_chart"} else payload.get("timestamp") if source == "fmp" else None
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return None
    try:
        value = float(raw)
        if not math.isfinite(value) or value <= 0 or value > utc_now().timestamp() + 300:
            return None
        return datetime.fromtimestamp(value, timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None



class MarketResearch:
    def __init__(self, sessions, fetcher_factory=None):
        self.sessions, self.fetcher_factory = sessions, fetcher_factory

    def _resolve(self, query, market, limit):
        with self.sessions() as db:
            if db.scalar(select(InstrumentMaster.canonical_id).limit(1)) is None:
                return ResolutionResult(status="unavailable", query=query, checked_at=utc_now(), issues=["catalogue_not_populated"])
            matches = search_instruments(db, query, limit=limit + 1, market=market)
            # Search already returns listing metadata and vendor identities.
            # Preserve that snapshot instead of reloading IDs: a catalogue
            # refresh between queries must not invalidate every candidate.
            candidates = [reference(row, row.vendor_ids) for row in matches[:limit]]
            return ResolutionResult(status="matches" if candidates else "no_matches", query=query,
                checked_at=utc_now(), candidates=candidates, has_more=len(matches) > limit)

    async def resolve(self, query: str, market: MarketContext = "", limit: int = 10) -> ResolutionResult:
        # Also validate direct Python callers; SDK arguments have these bounds.
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 80 or type(limit) is not int or not 1 <= limit <= 20 or market not in {"", "NASDAQ", "NYSE", "EU", "CRYPTO", "NSE", "BSE"}:
            raise ValueError("Invalid bounded instrument query")
        query = query.strip()
        try:
            query.encode("utf-8")
        except UnicodeError:
            raise ValueError("Invalid bounded instrument query") from None
        try:
            return await run_in_threadpool(self._resolve, query, market, limit)
        except Exception as exc:
            # Keep diagnostics useful without logging queries, DB URLs or rows.
            logger.warning("MCP catalogue resolution failed (%s)", type(exc).__name__)
            return ResolutionResult(status="unavailable", query=query, checked_at=utc_now(), issues=["catalogue_unavailable"])

    def _instrument(self, canonical_id):
        with self.sessions() as db:
            row = db.get(InstrumentMaster, canonical_id)
            return reference(row, row.vendor_mappings_json) if row is not None else None

    async def quote(self, canonical_id: str) -> QuoteResult:
        validate_catalogue_id(canonical_id)
        result = QuoteResult(status="unavailable", canonical_id=canonical_id, retrieved_at=utc_now())
        try:
            result.instrument = await run_in_threadpool(self._instrument, canonical_id)
        except Exception:
            return result.model_copy(update={"issues": ["catalogue_unavailable"]})
        item = result.instrument
        if item is None:
            return result.model_copy(update={"status": "not_found", "issues": ["resolve_instrument_first"]})
        if not supported_quote_listing(item):
            return result.model_copy(update={"status": "unsupported", "issues": ["instrument_type_or_venue_not_supported"]})
        if item.provider_symbol is None:
            return result.model_copy(update={"issues": ["provider_identity_unavailable"]})
        if item.asset_type.lower() == "futures" and not _FUTURES_SYMBOL.fullmatch(item.provider_symbol):
            return result.model_copy(update={"status": "unsupported", "issues": ["futures_provider_symbol_not_supported"]})
        try:
            async with asyncio.timeout(PROVIDER_TIMEOUT_SECONDS):
                if self.fetcher_factory is None:
                    from backend.api.deps import get_unified_fetcher
                    fetcher = await get_unified_fetcher()
                else:
                    fetcher = await self.fetcher_factory()
                payload = await fetcher.fetch_quote(item.provider_symbol)
        except TimeoutError:
            return result.model_copy(update={"retrieved_at": utc_now(), "issues": ["provider_timeout"]})
        except Exception:
            return result.model_copy(update={"retrieved_at": utc_now(), "issues": ["provider_unavailable"]})
        result.retrieved_at = utc_now()
        if not isinstance(payload, dict) or not payload:
            result.issues = ["quote_unavailable"]
            return result
        # A routing guess or another listing must never masquerade as this ID.
        if str(payload.get("symbol") or "").upper() != item.provider_symbol:
            result.issues = ["provider_symbol_mismatch"]
            return result
        try:
            price, _, source = extract_quote_price(payload)
        except (ValueError, TypeError, AttributeError, OverflowError):
            price, source = None, None
        raw_price = payload.get("last_price") if source == "adapter" else (payload.get("priceInfo") or {}).get("lastPrice") if source == "nse" else payload.get("regularMarketPrice") if source in {"yahoo", "yahoo_chart"} else payload.get("price") if source == "fmp" else payload.get("c")
        if price is None or isinstance(raw_price, bool) or not math.isfinite(price) or price <= 0:
            result.issues = ["valid_price_unavailable"]
            return result
        result.price, result.source = price, source
        currency = payload.get("currency")
        result.price_unit = currency.strip() if isinstance(currency, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,15}", currency.strip()) else None
        if result.price_unit is None:
            result.issues.append("price_unit_unavailable")
        elif item.catalogue_currency and result.price_unit != item.catalogue_currency:
            # GBp vs GBP is meaningful; retain the provider's reported unit.
            result.issues.append("price_unit_differs_from_catalogue")
        result.quote_time = reported_time(payload, source)
        if result.quote_time is None:
            result.issues.append("market_timestamp_unavailable")
        if source == "adapter":
            result.issues.append("adapter_provider_not_identified")
        result.status = "partial" if result.issues else "available"
        return result

    async def _snapshot(self, canonical_id: str, lookback_calendar_days: int) -> TechnicalResult:
        validate_catalogue_id(canonical_id)
        if type(lookback_calendar_days) is not int or not 2 <= lookback_calendar_days <= 181:
            raise ValueError("Use a calendar-day lookback from 2 to 181")
        result = TechnicalResult(status="unavailable", canonical_id=canonical_id,
            lookback_calendar_days=lookback_calendar_days, retrieved_at=utc_now())
        try:
            result.instrument = await run_in_threadpool(self._instrument, canonical_id)
        except Exception as exc:
            logger.warning("MCP catalogue history lookup failed (%s)", type(exc).__name__)
            return result.model_copy(update={"issues": ["catalogue_unavailable"]})
        item = result.instrument
        if item is None:
            return result.model_copy(update={"status": "not_found", "issues": ["resolve_instrument_first"]})
        if not supported_listing(item):
            return result.model_copy(update={"status": "unsupported", "issues": ["instrument_type_or_venue_not_supported"]})
        if item.provider_symbol is None:
            return result.model_copy(update={"issues": ["provider_identity_unavailable"]})
        if len(item.provider_symbol) > 40:
            return result.model_copy(update={"status": "unsupported", "issues": ["history_symbol_not_supported"]})
        request = TechnicalSnapshotRequest(symbol=item.provider_symbol, lookback_calendar_days=lookback_calendar_days)
        try:
            async with asyncio.timeout(PROVIDER_TIMEOUT_SECONDS):
                if self.fetcher_factory is None:
                    from backend.api.deps import get_unified_fetcher
                    fetcher = await get_unified_fetcher()
                else:
                    fetcher = await self.fetcher_factory()
                snapshot = await collect_technical_snapshot(request, fetcher)
        except TimeoutError:
            return result.model_copy(update={"retrieved_at": utc_now(), "issues": ["provider_timeout"]})
        except Exception:
            return result.model_copy(update={"retrieved_at": utc_now(), "issues": ["provider_unavailable"]})
        result.retrieved_at, result.snapshot = snapshot.retrieved_at, snapshot
        if snapshot.inputs.status != "available":
            result.issues = [snapshot.inputs.reason or "history_unavailable"]
            return result
        if snapshot.inputs.freshness == "stale":
            result.issues.append("history_stale")
        if item.catalogue_currency and snapshot.inputs.quote_unit != item.catalogue_currency:
            result.issues.append("price_unit_differs_from_catalogue")
        result.status = "partial" if result.issues else "available"
        return result

    async def history(self, canonical_id: str, lookback_calendar_days: int = 90) -> HistoryResult:
        result = await self._snapshot(canonical_id, lookback_calendar_days)
        # History availability depends on validated inputs, not indicator warmup.
        return HistoryResult(**result.model_dump(exclude={"snapshot"}),
            history=result.snapshot.inputs if result.snapshot else None)

    async def technical(self, canonical_id: str, lookback_calendar_days: int = 90) -> TechnicalResult:
        result = await self._snapshot(canonical_id, lookback_calendar_days)
        if result.snapshot and result.snapshot.inputs.status == "available":
            if result.snapshot.status == "unavailable":
                result.status = "unavailable"
                result.issues.append("technical_observations_unavailable")
            elif result.snapshot.status == "partial":
                result.status = "partial"
                result.issues.append("technical_observations_incomplete")
        return result
