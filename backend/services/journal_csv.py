"""Shared Journal CSV-to-domain mapping. No database or transaction ownership."""
from datetime import datetime


def csv_record_payload(record):
    raw_tags = str(record.get("tags") or "").strip()
    return dict(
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
