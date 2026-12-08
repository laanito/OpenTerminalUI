"""Provider quote identity/time, separate from adapter and response retrieval times."""
from datetime import datetime, timezone
import math
from typing import Literal

QuoteSource = Literal["adapter", "nse", "yahoo", "yahoo_chart", "fmp", "finnhub", "coingecko"]
QuoteTimeSemantics = Literal["provider_market_time", "provider_update_time", "unavailable"]
PROVIDER_TIME_KINDS = {
    "yahoo": "provider_market_time", "yahoo_chart": "provider_market_time",
    "fmp": "provider_market_time", "finnhub": "provider_market_time",
    "coingecko": "provider_update_time",
}


def valid_provider_time(raw, *, allow_iso=False):
    try:
        if isinstance(raw, bool):
            return None
        if allow_iso and isinstance(raw, str):
            value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if value.tzinfo is None or value.utcoffset() is None:
                return None
            epoch = value.timestamp()
        elif isinstance(raw, (int, float)):
            epoch = float(raw)
        else:
            return None
        if not math.isfinite(epoch) or epoch <= 0 or epoch > datetime.now(timezone.utc).timestamp() + 300:
            return None
        return datetime.fromtimestamp(epoch, timezone.utc)
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def quote_metadata(payload, shape_source):
    """Never promote ts/retrieved_at or a configured adapter name to provider time."""
    if not isinstance(payload, dict):
        return None, None, "unavailable"
    if shape_source == "adapter":
        provider = payload.get("_quote_provider")
        if not isinstance(provider, str) or provider not in PROVIDER_TIME_KINDS:
            return "adapter", None, "unavailable"
        semantics = PROVIDER_TIME_KINDS[provider]
        timestamp = (valid_provider_time(payload.get("_quote_time"), allow_iso=True)
            if payload.get("_quote_time_semantics") == semantics else None)
        return provider, timestamp, semantics if timestamp is not None else "unavailable"
    field = {"yahoo": "regularMarketTime", "yahoo_chart": "regularMarketTime", "fmp": "timestamp", "finnhub": "t"}.get(shape_source)
    timestamp = valid_provider_time(payload.get(field)) if field else None
    provider = shape_source if shape_source in PROVIDER_TIME_KINDS or shape_source == "nse" else None
    return provider, timestamp, "provider_market_time" if timestamp is not None else "unavailable"
