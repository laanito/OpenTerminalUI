"""Generic per-user notes CRUD — the capture layer feeding the second brain.

Authed (per-user, never /api/v1). Mounted under "/api" → /api/notes.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session, object_session

from backend.api.deps import get_db
from backend.auth.deps import get_current_user
from backend.models.notes import NOTE_CONTEXTS, NoteORM
from backend.models.note_revision import NoteRevisionORM
from backend.models.user import User
from backend.services.note_writes import lock_owner, revision_of, advance_revision
from backend.services.agent_mutations import RevisionConflict

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/notes", tags=["notes"])


async def _reindex_user_brain(user_id: str) -> None:
    """Best-effort incremental reindex so a newly written note flows into the
    second brain — and thus into the interrogation's *related-notes* grounding —
    without waiting for a manual reindex or the first "ask".

    Runs in the background AFTER the note write is committed, on its own session,
    and swallows every error: an offline embedder (or any indexing hiccup) must
    never fail a note save. Incremental — unchanged chunks are skipped."""
    from backend.services.brain.indexer import reindex_user
    from backend.shared.db import SessionLocal

    db = SessionLocal()
    try:
        await reindex_user(db, user_id)
    except Exception as exc:  # noqa: BLE001 - saving a note must not depend on the embedder
        logger.info("Brain reindex after note write skipped: %s", exc)
    finally:
        db.close()


class NoteCreate(BaseModel):
    body: str = Field(min_length=1, max_length=10000)
    symbol: str | None = Field(default=None, max_length=64)
    context: str = Field(default="general", max_length=32)
    ref_id: str | None = Field(default=None, max_length=64)
    title: str = Field(default="", max_length=256)
    tags: list[str] = Field(default_factory=list)
    effective_at: datetime | None = None

    @field_validator("effective_at")
    @classmethod
    def require_unambiguous_effective_time(cls, value: datetime | None) -> datetime | None:
        return _normalize_effective_at(value)

    @field_validator("context")
    @classmethod
    def reserve_brain_memo_context(cls, value: str) -> str:
        if value.strip().lower() == "brain_memo":
            raise ValueError("brain_memo context is reserved for reviewed promotion")
        return value


class NoteUpdate(BaseModel):
    expected_revision: int | None = Field(default=None, ge=1, le=9223372036854775807, strict=True)
    body: str | None = Field(default=None, max_length=10000)
    title: str | None = Field(default=None, max_length=256)
    tags: list[str] | None = None
    effective_at: datetime | None = None

    @field_validator("effective_at")
    @classmethod
    def require_unambiguous_effective_time(cls, value: datetime | None) -> datetime | None:
        return _normalize_effective_at(value)


class NoteOut(BaseModel):
    revision: int = 1
    id: str
    symbol: str | None
    context: str
    ref_id: str | None
    title: str
    body: str
    tags: list[str]
    effective_at: str | None
    created_at: str | None
    updated_at: str | None


def _serialize(row: NoteORM, *, revision: int | None = None) -> NoteOut:
    return NoteOut(
        id=row.id,
        revision=revision if revision is not None else revision_of(object_session(row), row.user_id, row.id, exists=True),
        symbol=row.symbol,
        context=row.context,
        ref_id=row.ref_id,
        title=row.title,
        body=row.body,
        tags=list(row.tags or []),
        effective_at=_isoformat_utc(row.effective_at),
        created_at=_isoformat_utc(row.created_at),
        updated_at=_isoformat_utc(row.updated_at),
    )


def _isoformat_utc(value: datetime | None) -> str | None:
    """Keep SQLite's timezone-stripped UTC values unambiguous at the API edge."""
    if value is None:
        return None
    if value.tzinfo is None or value.utcoffset() is None:
        value = value.replace(tzinfo=timezone.utc)
    else:
        value = value.astimezone(timezone.utc)
    return value.isoformat()


def _normalize_context(context: str) -> str:
    ctx = (context or "general").strip().lower()
    return ctx if ctx in NOTE_CONTEXTS else "general"


def _normalize_symbol(symbol: str | None) -> str | None:
    s = (symbol or "").strip().upper()
    return s or None


def _normalize_tags(tags: list[str] | None) -> list[str]:
    out: list[str] = []
    for raw in tags or []:
        v = str(raw or "").strip()
        if v and v not in out:
            out.append(v)
    return out


def _normalize_effective_at(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("effective_at must include a timezone")
    return value.astimezone(timezone.utc)


@router.get("", response_model=list[NoteOut])
def list_notes(
    symbol: str | None = Query(default=None),
    context: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[NoteOut]:
    q = db.query(NoteORM).filter(NoteORM.user_id == current_user.id)
    sym = _normalize_symbol(symbol)
    if sym:
        q = q.filter(NoteORM.symbol == sym)
    if context:
        q = q.filter(NoteORM.context == _normalize_context(context))
    # Fetch content and its clock in the SAME statement; never pair old text
    # with a newer revision read after a concurrent edit.
    rows = q.outerjoin(NoteRevisionORM, NoteRevisionORM.note_id == NoteORM.id).with_entities(
        NoteORM, NoteRevisionORM.revision).order_by(NoteORM.updated_at.desc()).all()
    return [_serialize(row, revision=revision or 1) for row, revision in rows]


@router.post("", response_model=NoteOut, status_code=201)
def create_note(
    payload: NoteCreate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NoteOut:
    lock_owner(db, current_user.id)
    row = NoteORM(
        user_id=current_user.id,
        symbol=_normalize_symbol(payload.symbol),
        context=_normalize_context(payload.context),
        ref_id=(payload.ref_id or None),
        title=payload.title.strip(),
        body=payload.body.strip(),
        tags=_normalize_tags(payload.tags),
        effective_at=payload.effective_at,
    )
    db.add(row)
    db.flush()
    advance_revision(db, current_user.id, row.id, exists=False)
    db.flush()
    result = _serialize(row)  # Capture content/clock while the owner lock is held.
    db.commit()
    background.add_task(_reindex_user_brain, current_user.id)
    return result


@router.put("/{note_id}", response_model=NoteOut)
def update_note(
    note_id: str,
    payload: NoteUpdate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NoteOut:
    lock_owner(db, current_user.id)
    row = (
        db.query(NoteORM)
        .filter(NoteORM.id == note_id, NoteORM.user_id == current_user.id)
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Note not found")
    try:
        advance_revision(db, current_user.id, row.id, exists=True, expected=payload.expected_revision)
    except RevisionConflict:
        raise HTTPException(status_code=409, detail="Note changed. Reload before saving; your draft has not been applied.") from None
    if payload.body is not None:
        row.body = payload.body.strip()
    if payload.title is not None:
        row.title = payload.title.strip()
    if payload.tags is not None:
        row.tags = _normalize_tags(payload.tags)
    # An explicit null clears the effective date; an omitted field preserves it.
    if "effective_at" in payload.model_fields_set:
        row.effective_at = payload.effective_at
    db.flush()
    result = _serialize(row)  # Capture content/clock while the owner lock is held.
    db.commit()
    background.add_task(_reindex_user_brain, current_user.id)
    return result


@router.delete("/{note_id}", status_code=204)
def delete_note(
    note_id: str,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    lock_owner(db, current_user.id)
    row = (
        db.query(NoteORM)
        .filter(NoteORM.id == note_id, NoteORM.user_id == current_user.id)
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Note not found")
    advance_revision(db, current_user.id, row.id, exists=True)
    db.delete(row)
    db.commit()
    background.add_task(_reindex_user_brain, current_user.id)
