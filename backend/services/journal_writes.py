"""Shared Journal lifecycle. Trusted callers bind owners and own transactions.

No commits, provider calls, Portfolio ledger writes or automatic indexing here.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from uuid import UUID, NAMESPACE_URL, uuid5
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator
from sqlalchemy.orm import Session, load_only
from sqlalchemy.orm.exc import StaleDataError
from backend.models.journal import JournalEntry

_ALLOWED_DIRECTIONS = {"LONG", "SHORT"}

def _normalize_direction(value: str) -> str:
    direction = str(value or "").strip().upper()
    if direction not in _ALLOWED_DIRECTIONS:
        raise ValueError("direction must be LONG or SHORT")
    return direction


def _normalize_tags(tags: list[str] | None) -> list[str]:
    if not tags:
        return []
    normalized: list[str] = []
    for raw in tags:
        value = str(raw or "").strip()
        if value and value not in normalized:
            normalized.append(value)
    return normalized


def _compute_pnl(direction: str, entry_price: float, exit_price: float | None, quantity: float, fees: float) -> tuple[float | None, float | None]:
    if exit_price is None:
        return None, None
    gross = (exit_price - entry_price) * quantity if direction == "LONG" else (entry_price - exit_price) * quantity
    pnl = float(gross - fees)
    basis = entry_price * quantity
    pnl_pct = (pnl / basis * 100.0) if basis else None
    return pnl, pnl_pct


class JournalEntryBase(BaseModel):
    monetary_currency: str | None = Field(default=None, max_length=16)
    symbol: str = Field(min_length=1, max_length=20)
    direction: str
    entry_date: datetime
    entry_price: float = Field(gt=0, allow_inf_nan=False)
    exit_date: datetime | None = None
    exit_price: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    quantity: float = Field(gt=0, allow_inf_nan=False)
    fees: float = Field(default=0, ge=0, allow_inf_nan=False)
    strategy: str | None = Field(default=None, max_length=100)
    setup: str | None = Field(default=None, max_length=100)
    emotion: str | None = Field(default=None, max_length=50)
    notes: str | None = None
    tags: list[str] = Field(default_factory=list)
    rating: int | None = Field(default=None, ge=1, le=5)

    @field_validator("monetary_currency")
    @classmethod
    def recorded_unit(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,15}", value):
            raise ValueError("Use a recorded currency/quote unit such as USD, EUR or GBp")
        return value  # Case matters: GBp is not GBP. No FX conversion/inference.

    @field_validator("entry_date", "exit_date")
    @classmethod
    def normalize_supplied_timezone(cls, value):
        if value is not None and value.tzinfo is not None and value.utcoffset() is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value  # Legacy wall time remains unverified.

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not normalized:
            raise ValueError("symbol must not be blank")
        return normalized

    @field_validator("direction")
    @classmethod
    def validate_direction(cls, value: str) -> str:
        return _normalize_direction(value)

    @field_validator("strategy", "setup", "emotion", "notes")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        return _normalize_tags(value)

    @model_validator(mode="after")
    def validate_dates(self) -> "JournalEntryBase":
        if self.exit_price is not None and self.exit_date is None:
            raise ValueError("exit_date is required when exit_price is provided")
        if self.exit_date is not None and self.exit_price is None:
            raise ValueError("exit_price is required when exit_date is provided")
        if self.exit_date is not None and self.exit_date < self.entry_date:
            raise ValueError("exit_date must be after entry_date")
        return self


class JournalEntryCreate(JournalEntryBase):
    pass


class JournalEntryUpdate(BaseModel):
    monetary_currency: str | None = Field(default=None, max_length=16)
    expected_revision: int | None = Field(default=None, ge=1, le=9223372036854775807, strict=True)
    expected_resource_id: UUID | None = None
    symbol: str | None = Field(default=None, min_length=1, max_length=20)
    direction: str | None = None
    entry_date: datetime | None = None
    entry_price: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    exit_date: datetime | None = None
    exit_price: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    quantity: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    fees: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    strategy: str | None = Field(default=None, max_length=100)
    setup: str | None = Field(default=None, max_length=100)
    emotion: str | None = Field(default=None, max_length=50)
    notes: str | None = None
    tags: list[str] | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    clear_exit: bool = False

    @field_validator("monetary_currency")
    @classmethod
    def recorded_unit(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,15}", value):
            raise ValueError("Use a recorded currency/quote unit such as USD, EUR or GBp")
        return value  # Case matters: GBp is not GBP. No FX conversion/inference.

    @field_validator("entry_date", "exit_date")
    @classmethod
    def normalize_supplied_timezone(cls, value):
        if value is not None and value.tzinfo is not None and value.utcoffset() is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value  # Legacy wall time remains unverified.

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().upper()
        if not normalized:
            raise ValueError("symbol must not be blank")
        return normalized

    @field_validator("direction")
    @classmethod
    def validate_direction(cls, value: str | None) -> str | None:
        return _normalize_direction(value) if value is not None else None

    @field_validator("strategy", "setup", "emotion", "notes")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str] | None) -> list[str] | None:
        return _normalize_tags(value) if value is not None else None



class JournalError(ValueError):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def _owned(db, owner_id, entry_id, *, lean=False):
    query = db.query(JournalEntry)
    if lean:
        query = query.options(load_only(JournalEntry.id, JournalEntry.user_id, JournalEntry.resource_id, JournalEntry.revision))
    row = query.filter(JournalEntry.id == entry_id,
        JournalEntry.user_id == str(owner_id)).with_for_update().populate_existing().first()
    if row is None:
        raise JournalError(404, "Journal entry not found")
    return row


def _flush(db):
    try:
        db.flush()
    except StaleDataError:
        raise JournalError(409, "Journal entry changed. Reload before retrying; your draft was not applied.") from None


def create_entry(db: Session, owner_id: str, payload: JournalEntryCreate, *, resource_id: str | None = None) -> JournalEntry:
    values = payload.model_dump()
    pnl, pct = _compute_pnl(payload.direction, payload.entry_price, payload.exit_price, payload.quantity, payload.fees)
    row = JournalEntry(user_id=str(owner_id), **values, pnl=pnl, pnl_pct=pct)
    if resource_id is not None:  # Trusted server identity, never taken from REST payload.
        row.resource_id = str(UUID(resource_id))
    db.add(row)
    _flush(db)
    return row


def update_entry(db: Session, owner_id: str, entry_id: int, payload: JournalEntryUpdate) -> JournalEntry:
    row = _owned(db, owner_id, entry_id)
    if payload.expected_revision is not None and row.revision != payload.expected_revision:
        raise JournalError(409, "Journal entry changed. Reload before retrying; your draft was not applied.")
    if payload.expected_resource_id is not None and row.resource_id != str(payload.expected_resource_id):
        raise JournalError(409, "Journal entry identity changed. Reload before retrying.")
    patch = payload.model_dump(exclude_unset=True, exclude={"expected_revision", "expected_resource_id", "clear_exit"})
    if payload.clear_exit:
        if patch.get("exit_date") is not None or patch.get("exit_price") is not None:
            raise JournalError(400, "clear_exit cannot be combined with a new exit")
        patch.update(exit_date=None, exit_price=None)
    if patch.get("tags", []) is None:
        patch["tags"] = []
    values = {key: getattr(row, key) for key in JournalEntryCreate.model_fields}
    values.update(patch)
    try:
        candidate = JournalEntryCreate.model_validate(values)
    except ValidationError as exc:
        # Never put private notes, input values or raw exceptions in errors.
        fields = ", ".join(sorted({str(e["loc"][0]) if e["loc"] else "exit dates/prices" for e in exc.errors()}))
        raise JournalError(400, f"Invalid journal update: {fields}") from None
    if row.resource_id is None:
        row.resource_id = str(uuid5(NAMESPACE_URL, f"openterminalui:journal:{row.user_id}:{row.id}"))
    for key, value in candidate.model_dump().items():
        setattr(row, key, value)
    row.pnl, row.pnl_pct = _compute_pnl(row.direction, row.entry_price, row.exit_price, row.quantity, row.fees)
    _flush(db)
    return row


def delete_entry(db: Session, owner_id: str, entry_id: int, *, expected_revision=None, expected_resource_id=None):
    row = _owned(db, owner_id, entry_id, lean=True)
    if expected_revision is not None and row.revision != expected_revision:
        raise JournalError(409, "Journal entry changed. Reload before deleting.")
    if expected_resource_id is not None and row.resource_id != str(expected_resource_id):
        raise JournalError(409, "Journal entry identity changed. Reload before deleting.")
    db.delete(row)
    _flush(db)
