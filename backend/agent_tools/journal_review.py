"""Bounded, unit-separated review of recorded Journal facts, never Portfolio returns."""
from __future__ import annotations

import json
import logging
import math
from collections import defaultdict
from datetime import date, datetime, time, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import String, cast, func
from starlette.concurrency import run_in_threadpool

from backend.agent_tools.journal import JournalFilters, EntryID, MAX_NOTES
from backend.models.journal import JournalEntry as J
from backend.services.journal_reads import owned_entries, matches_tags
from backend.services.journal_review import compute_streaks, journal_gap_fields

logger = logging.getLogger(__name__)
MAX_REVIEW_ROWS = 500
MAX_UNITS = 32
MAX_TAG_JSON = 8192
StaleDays = Annotated[int, Field(ge=1, le=365, strict=True)]
ReviewLimit = Annotated[int, Field(ge=1, le=50, strict=True)]
Finite = Annotated[float, Field(allow_inf_nan=False)]
Gap = Literal["rationale", "outcome", "emotion", "setup", "thesis_update", "monetary_currency"]


class ReviewScopeTooLarge(ValueError):
    pass


class ReviewSourceTooLarge(ValueError):
    pass


class ReviewFilters(JournalFilters):
    start_date: date = Field(description="Inclusive recorded ENTRY date; not exit/publication date. Maximum window 366 calendar days.")
    end_date: date = Field(description="Inclusive recorded ENTRY date. Closures outside this window remain included if their entry matches.")

    @model_validator(mode="after")
    def bounded_window(self):
        if (self.end_date - self.start_date).days >= 366:
            raise ValueError("Use at most 366 inclusive calendar days")
        return self


class ReviewRow(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    id: EntryID
    resource_id: str | None = Field(default=None, max_length=36)
    revision: int = Field(ge=1)
    symbol: str = Field(max_length=20)
    monetary_currency: str | None = Field(default=None, pattern=r"^[A-Za-z][A-Za-z0-9]{0,15}$")
    entry_date: datetime
    exit_date: datetime | None
    exit_price: Finite | None
    pnl: Finite | None
    pnl_pct: Finite | None
    emotion: str | None = Field(max_length=50)
    setup: str | None = Field(max_length=100)
    created_at: datetime | None
    updated_at: datetime | None
    notes: str | None = Field(default=None, max_length=MAX_NOTES)
    tags: list[str] = Field(default_factory=list, max_length=100)


class UnitCoverage(BaseModel):
    monetary_currency: str | None
    entries: int
    open_entries: int
    closed_entries: int
    closed_missing_pnl: int
    closed_missing_exit_date: int
    outcome_entries: int


class UnitStats(UnitCoverage):
    money_status: Literal["available", "unit_unknown", "incomplete"]
    total_pnl: Finite | None
    avg_pnl: Finite | None
    largest_win: Finite | None
    largest_loss: Finite | None
    profit_factor: Finite | None
    wins: int
    losses: int
    breakeven: int
    win_rate_pct: Finite | None
    percentage_entries: int
    avg_win_pct: Finite | None
    avg_loss_pct: Finite | None
    current_streak: int | None
    best_streak: int | None
    worst_streak: int | None


class CalendarDay(BaseModel):
    date: date
    monetary_currency: str | None
    entries: int
    open_entries: int
    outcome_entries: int
    pnl: Finite | None
    money_status: Literal["available", "unit_unknown", "incomplete"]


class CurvePoint(BaseModel):
    entry_id: EntryID
    resource_id: str | None
    revision: int
    exit_date: datetime
    cumulative_pnl: Finite


class UnitCurve(UnitCoverage):
    status: Literal["available", "unit_unknown", "incomplete"]
    points: list[CurvePoint] = Field(default_factory=list, max_length=MAX_REVIEW_ROWS)


class GapItem(BaseModel):
    entry_id: EntryID
    resource_id: str | None
    revision: int
    symbol: str
    entry_date: datetime
    status: Literal["open", "closed"]
    missing: list[Gap] = Field(max_length=6)


class ReviewBase(BaseModel):
    status: Literal["available", "empty", "partial", "scope_too_large", "invalid_cursor", "unavailable"]
    filters: ReviewFilters
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    matched_entries: int | None = None
    row_limit: int = MAX_REVIEW_ROWS
    selection_semantics: Literal["inclusive_recorded_entry_dates"] = "inclusive_recorded_entry_dates"
    timestamp_semantics: Literal["recorded_wall_time_timezone_not_verified"] = "recorded_wall_time_timezone_not_verified"
    snapshot_semantics: Literal["single_read_live_not_persisted"] = "single_read_live_not_persisted"
    monetary_semantics: Literal["per_recorded_unit_not_verified_no_fx"] = "per_recorded_unit_not_verified_no_fx"
    outcome_semantics: Literal["stored_pnl_not_recomputed_or_verified"] = "stored_pnl_not_recomputed_or_verified"
    generated_answer: Literal[False] = False
    issues: list[str] = Field(default_factory=list, max_length=8)


class StatsResult(ReviewBase):
    units: list[UnitStats] = Field(default_factory=list, max_length=MAX_UNITS)


class CalendarResult(ReviewBase):
    date_basis: Literal["recorded_exit_date_else_entry_date"] = "recorded_exit_date_else_entry_date"
    units: list[UnitCoverage] = Field(default_factory=list, max_length=MAX_UNITS)
    days: list[CalendarDay] = Field(default_factory=list, max_length=MAX_REVIEW_ROWS)


class CurveResult(ReviewBase):
    curve_semantics: Literal["cumulative_recorded_closed_pnl_from_zero_not_portfolio_return"] = "cumulative_recorded_closed_pnl_from_zero_not_portfolio_return"
    units: list[UnitCurve] = Field(default_factory=list, max_length=MAX_UNITS)


class GapsResult(ReviewBase):
    stale_after_days: int
    age_semantics: Literal["last_recorded_update_else_creation_else_entry_assuming_utc_not_thesis_content"] = "last_recorded_update_else_creation_else_entry_assuming_utc_not_thesis_content"
    entries_needing_review: int | None = None
    complete_entries: int | None = None
    gap_counts: dict[Gap, int] = Field(default_factory=dict)
    items: list[GapItem] = Field(default_factory=list, max_length=50)
    has_more: bool = False
    next_before_id: int | None = None
    pagination_semantics: Literal["live_keyset_not_snapshot_keep_filters_and_stale_days"] = "live_keyset_not_snapshot_keep_filters_and_stale_days"


def coverage(rows):
    closed = [r for r in rows if r.exit_price is not None]
    return dict(monetary_currency=rows[0].monetary_currency, entries=len(rows),
        open_entries=len(rows)-len(closed), closed_entries=len(closed),
        closed_missing_pnl=sum(r.pnl is None for r in closed),
        closed_missing_exit_date=sum(r.exit_date is None for r in closed),
        outcome_entries=sum(r.pnl is not None for r in closed))


def money_status(info):
    return "unit_unknown" if info["monetary_currency"] is None else "incomplete" if info["closed_missing_pnl"] else "available"


def finite_sum(values):
    value = math.fsum(values)
    if not math.isfinite(value):
        raise ValueError("Nonfinite aggregate")
    return value


def mean(values):
    return finite_sum(values) / len(values) if values else None


def grouped(rows):
    units = defaultdict(list)
    for row in rows:
        units[row.monetary_currency].append(row)
    if len(units) > MAX_UNITS:
        raise ReviewScopeTooLarge("Unit count exceeds review bounds")
    return [units[key] for key in sorted(units, key=lambda x: (x is None, x or ""))]


class JournalReview:
    def __init__(self, sessions):
        self.sessions = sessions

    def _rows(self, owner, filters, *, narrative=False):
        # Single bounded SELECT: no lazy ORM loading or arbitrary narrative/tag fetch.
        fields = [getattr(J, name) for name in ReviewRow.model_fields if name not in {"notes", "tags"}]
        if narrative:
            fields.append(func.substr(J.notes, 1, MAX_NOTES + 1).label("notes"))
        if filters.tags:
            fields.append(func.substr(cast(J.tags, String), 1, MAX_TAG_JSON + 1).label("tags_json"))
        with self.sessions() as db:
            query = owned_entries(
                db, owner, symbol=filters.symbol, strategy=filters.strategy, emotion=filters.emotion,
                start=datetime.combine(filters.start_date, time.min),
                end=datetime.combine(filters.end_date, time.max),
            )
            rows = (query.with_entities(*fields).order_by(J.entry_date.desc(), J.id.desc())
                    .limit(MAX_REVIEW_ROWS + 1).all())
        if len(rows) > MAX_REVIEW_ROWS:
            return None
        accepted = []
        for raw in rows:
            values = dict(raw._mapping)
            if narrative and len(values.get("notes") or "") > MAX_NOTES:
                raise ReviewSourceTooLarge()
            if filters.tags:
                text = values.pop("tags_json") or "[]"
                if len(text) > MAX_TAG_JSON:
                    raise ReviewSourceTooLarge()
                tags = json.loads(text)
                if not isinstance(tags, list) or any(not isinstance(t, str) or len(t) > 64 for t in tags):
                    raise ValueError("Invalid recorded tags")
                values["tags"] = tags
            row = ReviewRow.model_validate(values)
            if matches_tags(row, filters.tags):
                accepted.append(row)
        return accepted

    def _stats(self, rows):
        units = []
        for group in grouped(rows):
            info = coverage(group)
            closed = [r for r in group if r.exit_price is not None and r.pnl is not None]
            wins = [r for r in closed if r.pnl > 0]
            losses = [r for r in closed if r.pnl < 0]
            status = money_status(info)
            money_complete = status == "available"
            gross_win = finite_sum(r.pnl for r in wins) if status == "available" else 0
            gross_loss = finite_sum(r.pnl for r in losses) if status == "available" else 0
            streaks = (None, None, None)
            if not (info["closed_missing_pnl"] or info["closed_missing_exit_date"]):
                streaks = compute_streaks(sorted(closed, key=lambda r: (r.exit_date, r.entry_date, r.id)))
            units.append(UnitStats(
                **info, money_status=status,
                total_pnl=finite_sum(r.pnl for r in closed) if money_complete else None,
                avg_pnl=mean([r.pnl for r in closed]) if money_complete else None,
                largest_win=max((r.pnl for r in wins), default=None) if money_complete else None,
                largest_loss=min((r.pnl for r in losses), default=None) if money_complete else None,
                profit_factor=gross_win / abs(gross_loss) if money_complete and gross_loss < 0 else None,
                wins=len(wins), losses=len(losses), breakeven=len(closed) - len(wins) - len(losses),
                win_rate_pct=100 * len(wins) / len(closed) if closed else None,
                percentage_entries=sum(r.pnl_pct is not None for r in closed),
                avg_win_pct=mean([r.pnl_pct for r in wins if r.pnl_pct is not None]),
                avg_loss_pct=mean([r.pnl_pct for r in losses if r.pnl_pct is not None]),
                current_streak=streaks[0], best_streak=streaks[1], worst_streak=streaks[2],
            ))
        return dict(units=units)

    def _calendar(self, rows):
        buckets = defaultdict(list)
        for row in rows:
            buckets[((row.exit_date or row.entry_date).date(), row.monetary_currency)].append(row)
        days = []
        order = lambda item: (item[0][0], item[0][1] is None, item[0][1] or "")
        for (day, unit), group in sorted(buckets.items(), key=order):
            info = coverage(group)
            status = money_status(info)
            outcomes = [r.pnl for r in group if r.exit_price is not None and r.pnl is not None]
            days.append(CalendarDay(
                date=day, monetary_currency=unit, entries=len(group), open_entries=info["open_entries"],
                outcome_entries=info["outcome_entries"], money_status=status,
                pnl=finite_sum(outcomes) if status == "available" else None,
            ))
        return dict(units=[UnitCoverage(**coverage(g)) for g in grouped(rows)], days=days)

    def _curve(self, rows):
        units = []
        for group in grouped(rows):
            info = coverage(group)
            status = money_status(info)
            if status == "available" and info["closed_missing_exit_date"]:
                status = "incomplete"
            points = []
            if status == "available":
                cumulative = 0.0
                closed = [r for r in group if r.exit_price is not None]
                for row in sorted(closed, key=lambda r: (r.exit_date, r.id)):
                    cumulative = finite_sum([cumulative, row.pnl])
                    points.append(CurvePoint(
                        entry_id=row.id, resource_id=row.resource_id, revision=row.revision,
                        exit_date=row.exit_date, cumulative_pnl=cumulative,
                    ))
            units.append(UnitCurve(**info, status=status, points=points))
        return dict(units=units)

    def _gaps(self, rows, checked_at, stale_after_days, limit, before_id):
        items = []
        counts = {key: 0 for key in ("rationale", "outcome", "emotion", "setup", "thesis_update", "monetary_currency")}
        for row in rows:
            gaps = journal_gap_fields(row, now=checked_at, stale_after_days=stale_after_days)
            if row.monetary_currency is None:
                gaps.append("monetary_currency")
            if gaps:
                for gap in gaps:
                    counts[gap] += 1
                items.append(GapItem(
                    entry_id=row.id, resource_id=row.resource_id, revision=row.revision, symbol=row.symbol,
                    entry_date=row.entry_date, status="open" if row.exit_price is None else "closed", missing=gaps,
                ))
        needed = len(items)
        if before_id is not None:
            anchor = next((i for i, item in enumerate(items) if item.entry_id == before_id), None)
            if anchor is None:
                return dict(status="invalid_cursor", issues=["cursor_unavailable_for_scope"])
            items = items[anchor + 1:]
        more = len(items) > limit
        return dict(
            entries_needing_review=needed, complete_entries=len(rows) - needed, gap_counts=counts,
            items=items[:limit], has_more=more, next_before_id=items[limit - 1].entry_id if more else None,
        )

    def _review(self, kind, owner, filters, stale_after_days, limit, before_id):
        classes = {"stats": StatsResult, "calendar": CalendarResult, "curve": CurveResult, "gaps": GapsResult}
        cls = classes[kind]
        base = dict(filters=filters, row_limit=MAX_REVIEW_ROWS)
        if kind == "gaps":
            base["stale_after_days"] = stale_after_days
        try:
            checked_at = datetime.now(timezone.utc)
            rows = self._rows(owner, filters, narrative=kind == "gaps")
            if rows is None:
                raise ReviewScopeTooLarge()
            issues = []
            if any(r.monetary_currency is None for r in rows):
                issues.append("recorded_unit_missing")
            if any(r.exit_price is not None and (r.pnl is None or r.exit_date is None) for r in rows):
                issues.append("closed_outcome_incomplete")
            if any(r.exit_price is None and (r.pnl is not None or r.exit_date is not None) for r in rows):
                issues.append("open_record_has_exit_or_pnl_not_used_as_closed_outcome")
            if kind == "gaps":
                data = self._gaps(rows, checked_at, stale_after_days, limit, before_id)
            else:
                data = getattr(self, "_" + kind)(rows)
            result = dict(
                base, checked_at=checked_at, matched_entries=len(rows),
                status="partial" if issues else "available" if rows else "empty", issues=issues,
            )
            result.update(data)
            return cls(**result)
        except ReviewScopeTooLarge:
            return cls(**base, status="scope_too_large", issues=["narrow_entry_date_or_text_filters_no_partial_review"])
        except ReviewSourceTooLarge:
            return cls(**base, status="unavailable", issues=["journal_source_exceeds_review_bounds_use_entry_inspection"])
        except Exception as exc:
            logger.warning("MCP Journal %s unavailable (%s)", kind, type(exc).__name__)
            return cls(**base, status="unavailable", issues=["journal_review_unavailable"])

    async def review(self, kind, owner, filters, *, stale_after_days=30, limit=20, before_id=None):
        if kind not in {"stats", "calendar", "curve", "gaps"} or not isinstance(filters, ReviewFilters):
            raise ValueError("Use typed Journal review filters")
        if (type(stale_after_days) is not int or not 1 <= stale_after_days <= 365
                or type(limit) is not int or not 1 <= limit <= 50):
            raise ValueError("Use bounded review controls")
        if before_id is not None and (type(before_id) is not int or not 1 <= before_id <= 2147483647):
            raise ValueError("Use a positive Journal cursor")
        return await run_in_threadpool(self._review, kind, owner, filters, stale_after_days, limit, before_id)
