from __future__ import annotations

import csv
import io
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from backend.api.deps import get_db
from backend.auth.deps import get_current_user
from backend.models import JournalEntry, User
from backend.services.journal_reads import owned_entries, matches_tags, serialize_entry as _serialize_entry

from backend.services.journal_writes import (JournalEntryCreate, JournalEntryUpdate, JournalError,
    create_entry, update_entry, delete_entry, _normalize_tags)

router = APIRouter(prefix="/api/journal", tags=["journal"])

_DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _closed_outcome(row: JournalEntry) -> int:
    pnl = float(row.pnl or 0.0)
    if pnl > 0:
        return 1
    if pnl < 0:
        return -1
    return 0


def _compute_streaks(closed_rows: list[JournalEntry]) -> tuple[int, int, int]:
    if not closed_rows:
        return 0, 0, 0
    current = 0
    best = 0
    worst = 0
    for row in closed_rows:
        outcome = _closed_outcome(row)
        if outcome == 0:
            current = 0
        elif current == 0:
            current = outcome
        elif current > 0 and outcome > 0:
            current += 1
        elif current < 0 and outcome < 0:
            current -= 1
        else:
            current = outcome
        best = max(best, current)
        worst = min(worst, current)
    return current, best, worst


def _journal_gap_fields(
    row: JournalEntry,
    *,
    now: datetime,
    stale_after_days: int,
) -> list[str]:
    """Return only facts absent from the record; never fill or infer them."""
    gaps: list[str] = []
    if not (row.notes or "").strip():
        gaps.append("rationale")
    if row.exit_price is None or row.exit_date is None:
        gaps.append("outcome")
    if not (row.emotion or "").strip():
        gaps.append("emotion")
    if not (row.setup or "").strip():
        gaps.append("setup")

    if row.exit_price is None:
        last_touched = row.updated_at or row.created_at or row.entry_date
        if last_touched.tzinfo is None:
            last_touched = last_touched.replace(tzinfo=timezone.utc)
        if now - last_touched >= timedelta(days=stale_after_days):
            gaps.append("thesis_update")
    return gaps


@router.post("")
def create_journal_entry(
    payload: JournalEntryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    row = create_entry(db, str(current_user.id), payload)
    result = _serialize_entry(row)
    db.commit()
    return {"status": "created", "entry": result}


@router.get("")
def list_journal_entries(
    symbol: str | None = Query(default=None),
    strategy: str | None = Query(default=None),
    emotion: str | None = Query(default=None),
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    tags: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, list[dict[str, Any]]]:
    query = owned_entries(db, str(current_user.id), symbol=symbol, strategy=strategy,
        emotion=emotion, start=start, end=end)
    rows = query.order_by(JournalEntry.entry_date.desc(), JournalEntry.id.desc()).all()
    tag_filters = _normalize_tags(tags.split(",")) if tags else []
    if tag_filters:
        rows = [row for row in rows if matches_tags(row, tag_filters)]
    return {"entries": [_serialize_entry(row) for row in rows]}


@router.get("/gaps")
def review_journal_gaps(
    stale_after_days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """On-demand, deterministic review of facts absent from journal records."""
    now = datetime.now(timezone.utc)
    rows = (
        db.query(JournalEntry)
        .filter(JournalEntry.user_id == str(current_user.id))
        .order_by(JournalEntry.entry_date.desc(), JournalEntry.id.desc())
        .all()
    )
    prompts = {
        "rationale": "Add the reasoning you had when taking this trade.",
        "outcome": "If this trade has ended, record its exit and outcome.",
        "emotion": "Record the emotional state that influenced the decision.",
        "setup": "Label the setup so comparable trades can be reviewed together.",
        "thesis_update": "Revisit this open trade and record whether its thesis still holds.",
    }
    gap_counts = {key: 0 for key in prompts}
    items: list[dict[str, Any]] = []
    for row in rows:
        gaps = _journal_gap_fields(row, now=now, stale_after_days=stale_after_days)
        if not gaps:
            continue
        for gap in gaps:
            gap_counts[gap] += 1
        items.append(
            {
                "entry_id": row.id,
                "symbol": row.symbol,
                "entry_date": row.entry_date.isoformat(),
                "status": "open" if row.exit_price is None else "closed",
                "missing": gaps,
                "prompts": [prompts[gap] for gap in gaps],
                "entry": _serialize_entry(row),
            }
        )

    return {
        "reviewed_at": now.isoformat(),
        "stale_after_days": stale_after_days,
        "total_entries": len(rows),
        "entries_needing_review": len(items),
        "complete_entries": len(rows) - len(items),
        "gap_counts": gap_counts,
        "items": items,
    }


@router.get("/stats")
def get_journal_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    rows = (
        db.query(JournalEntry)
        .filter(JournalEntry.user_id == str(current_user.id))
        .order_by(JournalEntry.exit_date.asc().nullslast(), JournalEntry.entry_date.asc(), JournalEntry.id.asc())
        .all()
    )
    closed_rows = [row for row in rows if row.exit_price is not None and row.pnl is not None]
    win_rows = [row for row in closed_rows if float(row.pnl or 0.0) > 0]
    loss_rows = [row for row in closed_rows if float(row.pnl or 0.0) < 0]
    gross_profit = sum(float(row.pnl or 0.0) for row in win_rows)
    gross_loss = sum(float(row.pnl or 0.0) for row in loss_rows)
    current_streak, best_streak, worst_streak = _compute_streaks(closed_rows)

    by_strategy_raw: dict[str, list[JournalEntry]] = defaultdict(list)
    by_emotion_raw: dict[str, list[JournalEntry]] = defaultdict(list)
    by_day_raw: dict[str, list[JournalEntry]] = defaultdict(list)
    for row in rows:
        if row.strategy:
            by_strategy_raw[row.strategy].append(row)
        if row.emotion:
            by_emotion_raw[row.emotion].append(row)
        bucket_date = row.exit_date or row.entry_date
        by_day_raw[_DAY_NAMES[bucket_date.weekday()]].append(row)

    def avg_pnl(entries: list[JournalEntry]) -> float:
        closed = [entry for entry in entries if entry.pnl is not None]
        return sum(float(entry.pnl or 0.0) for entry in closed) / len(closed) if closed else 0.0

    def win_rate(entries: list[JournalEntry]) -> float:
        closed = [entry for entry in entries if entry.pnl is not None]
        wins = sum(1 for entry in closed if float(entry.pnl or 0.0) > 0)
        return wins / len(closed) * 100.0 if closed else 0.0

    return {
        "total_trades": len(rows),
        "open_trades": sum(1 for row in rows if row.exit_price is None),
        "closed_trades": len(closed_rows),
        "win_rate": win_rate(closed_rows),
        "avg_win_pct": (sum(float(row.pnl_pct or 0.0) for row in win_rows) / len(win_rows)) if win_rows else 0.0,
        "avg_loss_pct": (sum(float(row.pnl_pct or 0.0) for row in loss_rows) / len(loss_rows)) if loss_rows else 0.0,
        "profit_factor": (gross_profit / abs(gross_loss)) if gross_loss < 0 else None,
        "largest_win": max((float(row.pnl or 0.0) for row in closed_rows), default=0.0),
        "largest_loss": min((float(row.pnl or 0.0) for row in closed_rows), default=0.0),
        "expectancy": avg_pnl(closed_rows),
        "current_streak": current_streak,
        "best_streak": best_streak,
        "worst_streak": worst_streak,
        "total_pnl": sum(float(row.pnl or 0.0) for row in closed_rows),
        "avg_pnl": avg_pnl(closed_rows),
        "by_strategy": [
            {"strategy": key, "count": len(entries), "win_rate": win_rate(entries), "avg_pnl": avg_pnl(entries)}
            for key, entries in sorted(by_strategy_raw.items(), key=lambda item: (-len(item[1]), item[0].lower()))
        ],
        "by_day_of_week": [
            {"day": day, "count": len(by_day_raw[day]), "avg_pnl": avg_pnl(by_day_raw[day])}
            for day in _DAY_NAMES
            if day in by_day_raw
        ],
        "by_emotion": [
            {"emotion": key, "count": len(entries), "win_rate": win_rate(entries)}
            for key, entries in sorted(by_emotion_raw.items(), key=lambda item: (-len(item[1]), item[0].lower()))
        ],
    }


@router.get("/equity-curve")
def get_equity_curve(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, list[dict[str, Any]]]:
    rows = (
        db.query(JournalEntry)
        .filter(JournalEntry.user_id == str(current_user.id), JournalEntry.pnl.isnot(None), JournalEntry.exit_date.isnot(None))
        .order_by(JournalEntry.exit_date.asc(), JournalEntry.id.asc())
        .all()
    )
    cumulative = 0.0
    points: list[dict[str, Any]] = []
    for row in rows:
        cumulative += float(row.pnl or 0.0)
        points.append({"date": row.exit_date.date().isoformat(), "cumulative_pnl": cumulative})
    return {"points": points}


@router.get("/calendar")
def get_journal_calendar(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, list[dict[str, Any]]]:
    rows = db.query(JournalEntry).filter(JournalEntry.user_id == str(current_user.id)).all()
    days: dict[str, dict[str, Any]] = {}
    for row in rows:
        bucket_date = (row.exit_date or row.entry_date).date().isoformat()
        if bucket_date not in days:
            days[bucket_date] = {"date": bucket_date, "pnl": 0.0, "trade_count": 0}
        days[bucket_date]["pnl"] += float(row.pnl or 0.0)
        days[bucket_date]["trade_count"] += 1
    return {"days": [days[key] for key in sorted(days)]}


@router.post("/import-csv")
async def import_journal_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    raw = await file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded") from exc

    reader = csv.DictReader(io.StringIO(text))
    ids: list[int] = []
    for line_no, record in enumerate(reader, start=2):
        try:
            raw_tags = str(record.get("tags") or "").strip()
            payload = JournalEntryCreate(
                monetary_currency=str(record.get("monetary_currency") or "").strip() or None,
                symbol=str(record.get("symbol") or ""),
                direction=str(record.get("direction") or ""),
                entry_date=datetime.fromisoformat(str(record.get("entry_date") or "")),
                entry_price=float(record.get("entry_price") or 0),
                exit_date=datetime.fromisoformat(str(record.get("exit_date") or "")) if str(record.get("exit_date") or "").strip() else None,
                exit_price=float(record["exit_price"]) if str(record.get("exit_price") or "").strip() else None,
                quantity=float(record.get("quantity") or 0),
                fees=float(record.get("fees") or 0),
                strategy=str(record.get("strategy") or "").strip() or None,
                setup=str(record.get("setup") or "").strip() or None,
                emotion=str(record.get("emotion") or "").strip() or None,
                notes=str(record.get("notes") or "").strip() or None,
                tags=[part.strip() for part in raw_tags.split(",") if part.strip()],
                rating=int(record["rating"]) if str(record.get("rating") or "").strip() else None,
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid CSV row {line_no}: {exc}") from exc

        row = create_entry(db, str(current_user.id), payload)
        ids.append(int(row.id))

    db.commit()
    return {"status": "imported", "count": len(ids), "ids": ids}


@router.get("/{entry_id}")
def get_journal_entry(
    entry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    row = owned_entries(db, str(current_user.id)).filter(JournalEntry.id == entry_id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    return {"entry": _serialize_entry(row)}


@router.put("/{entry_id}")
def update_journal_entry(
    entry_id: int,
    payload: JournalEntryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        row = update_entry(db, str(current_user.id), entry_id, payload)
        db.refresh(row)
        result = _serialize_entry(row)
        db.commit()
    except JournalError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    return {"status": "updated", "entry": result}


@router.delete("/{entry_id}")
def delete_journal_entry(
    entry_id: int,
    expected_revision: int | None = Query(default=None, ge=1, le=9223372036854775807),
    expected_resource_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        delete_entry(db, str(current_user.id), entry_id, expected_revision=expected_revision, expected_resource_id=expected_resource_id)
        db.commit()
    except JournalError as exc:
        raise HTTPException(exc.status, str(exc)) from None
    return {"status": "deleted", "id": entry_id}
