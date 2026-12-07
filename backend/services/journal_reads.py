"""Shared Journal ownership/filter/serialization rules; no routes or writes."""
from __future__ import annotations

from datetime import datetime
from typing import Any
from sqlalchemy.orm import Session
from backend.models.journal import JournalEntry


def owned_entries(db: Session, owner_id: str, *, symbol=None, strategy=None, emotion=None, start=None, end=None):
    query = db.query(JournalEntry).filter(JournalEntry.user_id == str(owner_id))
    if symbol:
        query = query.filter(JournalEntry.symbol.ilike(f"%{symbol.strip().upper()}%"))
    if strategy:
        query = query.filter(JournalEntry.strategy.ilike(strategy.strip()))
    if emotion:
        query = query.filter(JournalEntry.emotion.ilike(emotion.strip()))
    if start:
        query = query.filter(JournalEntry.entry_date >= start)
    if end:
        query = query.filter(JournalEntry.entry_date <= end)
    return query


def matches_tags(row, tags):
    return all(tag in (row.tags or []) for tag in tags)


def serialize_entry(row: JournalEntry) -> dict[str, Any]:
    return {
        "id": row.id,
        "resource_id": row.resource_id,
        "revision": row.revision,
        "monetary_currency": row.monetary_currency,
        "user_id": row.user_id,
        "symbol": row.symbol,
        "direction": row.direction,
        "entry_date": row.entry_date.isoformat() if row.entry_date else None,
        "entry_price": row.entry_price,
        "exit_date": row.exit_date.isoformat() if row.exit_date else None,
        "exit_price": row.exit_price,
        "quantity": row.quantity,
        "pnl": row.pnl,
        "pnl_pct": row.pnl_pct,
        "fees": row.fees,
        "strategy": row.strategy,
        "setup": row.setup,
        "emotion": row.emotion,
        "notes": row.notes,
        "tags": list(row.tags or []),
        "rating": row.rating,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }
