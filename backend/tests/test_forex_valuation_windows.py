"""Historical FX must include prior closes at calendar-range boundaries."""
import asyncio
import calendar
from datetime import date, datetime, timedelta, timezone

import pytest

from backend.services.forex_service import ForexService
from backend.tests.test_forex import _FakeCache, _FakeFinnhub, _yahoo_chart_payload


def months_before(day, count):
    year, month = divmod(day.year * 12 + day.month - 1 - count, 12)
    return date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


@pytest.mark.parametrize("now,requested,prior", [
    (date(2026, 12, 3), date(2026, 6, 1), date(2026, 5, 29)),
    (date(2026, 4, 1), date(2026, 3, 1), date(2026, 2, 27)),
    (date(2026, 5, 31), date(2026, 2, 28), date(2026, 2, 27)),
    (date(2027, 1, 1), date(2026, 1, 1), date(2025, 12, 31)),
])
@pytest.mark.parametrize("batch", [False, True])
def test_calendar_window_includes_prior_close_without_using_future_rate(now, requested, prior, batch):
    calls = []

    class CalendarYahoo:
        async def get_chart(self, symbol, range_str, interval):
            calls.append((symbol, range_str, interval))
            if range_str.endswith("mo"):
                start = months_before(now, int(range_str[:-2]))
            elif range_str.endswith("y"):
                start = months_before(now, int(range_str[:-1]) * 12)
            elif range_str.endswith("d"):
                start = now - timedelta(days=int(range_str[:-1]))
            else:
                start = date(1900, 1, 1)
            points = [(prior, 1.1), (requested + timedelta(days=1), 1.2)]
            points = [(day, value) for day, value in points if day >= start]
            return _yahoo_chart_payload(start_price=1.1, closes=[value for _, value in points],
                timestamps=[int(datetime.combine(day, datetime.min.time(), timezone.utc).timestamp()) for day, _ in points])

    service = ForexService(yahoo=CalendarYahoo(), finnhub=_FakeFinnhub(), cache_backend=_FakeCache(),
        now_factory=lambda: datetime.combine(now, datetime.min.time(), timezone.utc))

    async def run():
        if batch:
            rates = await service.get_historical_valuation_rates("EUR", "USD", [requested, requested])
            return rates[requested.isoformat()]
        return await service.get_valuation_rate("EUR", "USD", requested)

    result = asyncio.run(run())
    assert result["rate"] == 1.1
    assert result["requested_date"] == requested
    assert result["rate_at"].date() == prior
    assert result["source_symbol"] == "EURUSD=X"
    assert result["freshness"] == "historical"
    assert len(calls) == 1  # bounded single/batch lookup, no retry fan-out
