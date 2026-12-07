"""Bounded Journal reads; no mutation, model, provider or index dependency."""
from __future__ import annotations

import logging
from datetime import date, datetime, time, timezone
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import and_, func, or_
from starlette.concurrency import run_in_threadpool

from backend.models.journal import JournalEntry
from backend.services.journal_reads import matches_tags, owned_entries

EntryID = Annotated[int, Field(gt=0, le=2147483647, strict=True)]
Tag = Annotated[str, Field(min_length=1, max_length=64)]
ReadTag = Annotated[str, Field(max_length=64)]
MAX_TAG_SCAN = 2000
MAX_NOTES = 20000
logger = logging.getLogger(__name__)
SUMMARY_COLUMNS = tuple(c for c in JournalEntry.__table__.columns if c.name not in {"user_id", "notes"})


def now(): return datetime.now(timezone.utc)


class JournalFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    symbol: str | None = Field(default=None, max_length=20)
    strategy: str | None = Field(default=None, max_length=100)
    emotion: str | None = Field(default=None, max_length=50)
    start_date: date | None = None
    end_date: date | None = None
    tags: list[Tag] = Field(default_factory=list, max_length=20)

    @field_validator("symbol", "strategy", "emotion")
    @classmethod
    def clean_text(cls, value):
        if value is None: return None
        value = value.strip()
        value.encode("utf-8")
        return value or None

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value):
        for tag in value: tag.encode("utf-8")
        return list(dict.fromkeys(t.strip() for t in value if t.strip()))

    @model_validator(mode="after")
    def valid_window(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date must be on or before end_date")
        return self


class JournalSummary(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    id: EntryID
    resource_id: str | None = Field(default=None, max_length=36)
    revision: int = Field(default=1, ge=1)
    symbol: str = Field(max_length=20)
    direction: str = Field(max_length=10)
    entry_date: datetime
    entry_price: float
    exit_date: datetime | None
    exit_price: float | None
    quantity: float
    pnl: float | None
    pnl_pct: float | None
    fees: float
    strategy: str | None = Field(max_length=100)
    setup: str | None = Field(max_length=100)
    emotion: str | None = Field(max_length=50)
    tags: list[ReadTag] = Field(max_length=100)
    rating: int | None
    created_at: datetime
    updated_at: datetime
    monetary_currency: str | None = Field(default=None, max_length=16)
    quantity_unit: Literal["asset_units"] = "asset_units"
    truncated_fields: list[Literal["notes", "tags"]] = Field(default_factory=list, max_length=2)


class JournalDetail(JournalSummary):
    notes: str | None = Field(default=None, max_length=MAX_NOTES)
    notes_characters: int = 0


class JournalReadBase(BaseModel):
    checked_at: datetime = Field(default_factory=now)
    timestamp_semantics: Literal["recorded_wall_time_timezone_not_verified"] = "recorded_wall_time_timezone_not_verified"
    monetary_denomination: Literal["not_recorded_in_journal", "per_entry_recorded_unit_not_verified"] = "not_recorded_in_journal"
    issues: list[str] = Field(default_factory=list, max_length=5)

    @model_validator(mode="after")
    def recorded_denomination(self):
        rows = list(getattr(self, "entries", []))
        if getattr(self, "entry", None) is not None:
            rows.append(self.entry)
        self.monetary_denomination = "per_entry_recorded_unit_not_verified" if any(r.monetary_currency for r in rows) else "not_recorded_in_journal"
        return self


class JournalListResult(JournalReadBase):
    status: Literal["available", "empty", "partial", "invalid_cursor", "unavailable"]
    entries: list[JournalSummary] = Field(default_factory=list, max_length=50)
    has_more: bool = False
    next_before_id: int | None = None
    pagination_semantics: Literal["live_keyset_not_snapshot"] = "live_keyset_not_snapshot"


class JournalGetResult(JournalReadBase):
    status: Literal["available", "partial", "not_found", "unavailable"]
    entry: JournalDetail | None = None


def validate_id(entry_id):
    if type(entry_id) is not int or not 1 <= entry_id <= 2147483647:
        raise ValueError("Use a positive Journal entry ID")


def project(row, *, detail=False):
    values = dict(row._mapping)
    tags = values["tags"] or []
    if not isinstance(tags, list) or any(not isinstance(t, str) for t in tags):
        raise ValueError("Invalid recorded tags")
    values["tags"] = [t[:64] for t in tags[:100]]
    truncated = ["tags"] if len(tags) > 100 or any(len(t) > 64 for t in tags) else []
    if detail:
        if (values.get("notes_characters") or 0) > MAX_NOTES:
            truncated.append("notes")
        values["notes"] = values["notes"][:MAX_NOTES] if values["notes"] is not None else None
        values["notes_characters"] = values.get("notes_characters") or 0
    values["truncated_fields"] = truncated
    return (JournalDetail if detail else JournalSummary).model_validate(values)


class JournalReads:
    def __init__(self, sessions): self.sessions = sessions

    def _list(self, owner_id, filters, limit, before_id):
        with self.sessions() as db:
            query = owned_entries(db, owner_id, symbol=filters.symbol, strategy=filters.strategy, emotion=filters.emotion,
                start=datetime.combine(filters.start_date, time.min) if filters.start_date else None,
                end=datetime.combine(filters.end_date, time.max) if filters.end_date else None)
            if before_id is not None:
                anchor = query.with_entities(JournalEntry.id, JournalEntry.entry_date).filter(JournalEntry.id == before_id).first()
                if anchor is None:
                    return JournalListResult(status="invalid_cursor", issues=["cursor_unavailable_for_scope"])
                query = query.filter(or_(JournalEntry.entry_date < anchor.entry_date,
                    and_(JournalEntry.entry_date == anchor.entry_date, JournalEntry.id < anchor.id)))
            cap = MAX_TAG_SCAN if filters.tags else limit + 1
            rows = query.with_entities(*SUMMARY_COLUMNS).order_by(JournalEntry.entry_date.desc(), JournalEntry.id.desc()).limit(cap + 1 if filters.tags else cap).all()
            accepted = []
            for row in rows[:cap]:
                if matches_tags(row, filters.tags):
                    accepted.append(row)
                    if len(accepted) > limit:
                        entries = [project(r) for r in accepted[:limit]]
                        return JournalListResult(status="partial" if any(e.truncated_fields for e in entries) else "available",
                            entries=entries, has_more=True, next_before_id=entries[-1].id,
                            issues=["fields_truncated"] if any(e.truncated_fields for e in entries) else [])
            entries = [project(r) for r in accepted]
            more = len(rows) > cap
            issues = (["scan_limit_reached"] if more else []) + (["fields_truncated"] if any(e.truncated_fields for e in entries) else [])
            return JournalListResult(status="partial" if issues else "available" if entries else "empty",
                entries=entries, has_more=more, next_before_id=rows[cap-1].id if more else None, issues=issues)

    async def list(self, owner_id, filters=None, limit=20, before_id=None):
        if type(limit) is not int or not 1 <= limit <= 50: raise ValueError("Use a page limit from 1 to 50")
        if before_id is not None: validate_id(before_id)
        filters = JournalFilters() if filters is None else filters
        if not isinstance(filters, JournalFilters): raise ValueError("Use typed Journal filters")
        try:
            return await run_in_threadpool(self._list, owner_id, filters, limit, before_id)
        except Exception as exc:
            logger.warning("MCP Journal list unavailable (%s)", type(exc).__name__)
            return JournalListResult(status="unavailable", issues=["journal_read_unavailable"])

    def _get(self, owner_id, entry_id, resource_id=None):
        with self.sessions() as db:
            query = owned_entries(db, owner_id).with_entities(*SUMMARY_COLUMNS,
                func.substr(JournalEntry.notes, 1, MAX_NOTES + 1).label("notes"),
                func.length(JournalEntry.notes).label("notes_characters"))
            if entry_id is not None: query = query.filter(JournalEntry.id == entry_id)
            if resource_id is not None: query = query.filter(JournalEntry.resource_id == resource_id)
            row = query.first()
            if row is None: return JournalGetResult(status="not_found")
            entry = project(row, detail=True)
            return JournalGetResult(status="partial" if entry.truncated_fields else "available", entry=entry,
                issues=["fields_truncated"] if entry.truncated_fields else [])

    async def get(self, owner_id, entry_id=None, resource_id=None):
        if entry_id is not None: validate_id(entry_id)
        if resource_id is not None:
            if not isinstance(resource_id, str) or str(UUID(resource_id)) != resource_id: raise ValueError("Use the exact resource UUID")
        if entry_id is None and resource_id is None: raise ValueError("Supply an entry ID or resource UUID")
        try:
            return await run_in_threadpool(self._get, owner_id, entry_id, resource_id)
        except Exception as exc:
            logger.warning("MCP Journal detail unavailable (%s)", type(exc).__name__)
            return JournalGetResult(status="unavailable", issues=["journal_read_unavailable"])
