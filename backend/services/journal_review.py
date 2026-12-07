"""Shared deterministic Journal review facts; no I/O, inference or mutation."""
from datetime import datetime, timedelta, timezone


def closed_outcome(row) -> int:
    pnl = float(row.pnl or 0.0)
    return 1 if pnl > 0 else -1 if pnl < 0 else 0


def compute_streaks(closed_rows) -> tuple[int, int, int]:
    current = best = worst = 0
    for row in closed_rows:
        outcome = closed_outcome(row)
        if outcome == 0:
            current = 0
        elif current == 0 or (current > 0) != (outcome > 0):
            current = outcome
        else:
            current += outcome
        best, worst = max(best, current), min(worst, current)
    return current, best, worst


def journal_gap_fields(row, *, now: datetime, stale_after_days: int) -> list[str]:
    """Only facts absent from the record; legacy wall times assume UTC for age."""
    gaps = []
    if not (row.notes or "").strip():
        gaps.append("rationale")
    if row.exit_price is None or row.exit_date is None:
        gaps.append("outcome")
    if not (row.emotion or "").strip():
        gaps.append("emotion")
    if not (row.setup or "").strip():
        gaps.append("setup")
    if row.exit_price is None:
        touched = row.updated_at or row.created_at or row.entry_date
        if touched.tzinfo is None:
            touched = touched.replace(tzinfo=timezone.utc)
        if now - touched >= timedelta(days=stale_after_days):
            gaps.append("thesis_update")
    return gaps
