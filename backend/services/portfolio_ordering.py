"""Recorded wall labels only. No execution time or time zone is inferred."""
from datetime import date, datetime
import math

RECORDED = 2
REFERENCE_FIELDS = ("original_id", "original_created_at")


def _field(row, name):
    return row.get(name) if isinstance(row, dict) else getattr(row, name, None)


def wall_label(value):
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    if not isinstance(value, str) or "T" not in value:
        raise ValueError("Missing recorded wall label")
    return datetime.fromisoformat(value).replace(tzinfo=None)


def _recorded_label(value):
    # Captures store datetime.isoformat() exactly. Do not truncate arbitrary
    # fractional seconds or accept abbreviated labels as captured timestamps.
    if isinstance(value, str) and datetime.fromisoformat(value).isoformat() != value:
        raise ValueError("Noncanonical recorded label")
    return wall_label(value)


def reference(row):
    """Unchanged prefix and ordinary inserts retain their own storage keys."""
    identity = _field(row, "id")
    created = _recorded_label(_field(row, "created_at"))
    original, label = (_field(row, name) for name in REFERENCE_FIELDS)
    if not isinstance(identity, str) or not identity or len(identity) > 36:
        raise ValueError("Invalid source identity")
    if original is None and label is None:
        return created, identity
    if (not isinstance(original, str) or not original.strip() or len(original) > 36
            or original == identity or not isinstance(label, str) or len(label) > 40):
        raise ValueError("Invalid original ordering reference")
    return _recorded_label(label), original


def transaction_key(row):
    day = _field(row, "date")
    if not isinstance(day, str) or date.fromisoformat(day).isoformat() != day:
        raise ValueError("Invalid recorded date")
    return day, *reference(row)


def validate_profile(profile, holdings, transactions):
    """Check complete membership before filtering, converting or sorting."""
    if profile is not None and (type(profile) is not int or profile != RECORDED):
        raise ValueError("Unknown order profile")
    for rows, key in ((holdings, reference), (transactions, transaction_key)):
        ids, originals, dates, replacements = set(), set(), set(), set()
        for row in rows:
            if profile is None:
                if any(_field(row, name) is not None for name in REFERENCE_FIELDS):
                    raise ValueError("Original reference outside recorded profile")
                continue
            order = key(row)
            identity = _field(row, "id")
            if identity in ids or order[-1] in originals:
                raise ValueError("Duplicate ordering identity")
            if identity != order[-1]:
                replacements.add(order[-1])
            ids.add(identity)
            originals.add(order[-1])
            if key is transaction_key:
                if order[:2] in dates:
                    raise ValueError("Ambiguous accounting order")
                dates.add(order[:2])
        if replacements & ids:
            raise ValueError("Original identity still active")


def recorded_sale_allocations(eligible, shares):
    """Allocate against exact selected lots in recorded order. Never fund a shortfall with dust."""
    if not shares or shares <= 0:
        raise ValueError("Invalid sale quantity")
    remaining, allocations = shares, []
    for row in sorted(eligible, key=reference):
        quantity = _field(row, "shares")
        if not quantity or quantity <= 0:
            raise ValueError("Invalid holding quantity")
        take = min(quantity, remaining)
        allocations.append(dict(holding_id=_field(row, "id"), quantity=take))
        remaining -= take
        if remaining <= 1e-9:
            break
    if (not allocations or remaining > 1e-9
            or not math.isclose(math.fsum(item["quantity"] for item in allocations), shares, rel_tol=1e-14)):
        raise ValueError("Incomplete recorded allocation")
    return allocations
