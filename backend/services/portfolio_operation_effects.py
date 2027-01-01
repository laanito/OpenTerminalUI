"""Bounded private effect capture, not correction authority or an undo endpoint.

Caller holds owner/account locks and owns transaction/commit/rollback. Only known
source/bounds failures become unavailable markers; storage failures propagate.
No providers, financial-source edits, inferred history, or public JSON projection.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import re

from sqlalchemy import String, cast, func, select

from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction
from backend.models import PortfolioOperationEffect as Effect

from backend.services import portfolio_ordering as ordering

VERSION = 1
RECORDED_VERSION = 2
MAX_HOLDINGS, MAX_TRANSACTIONS = 100, 500
MAX_TEXT_CHARS, MAX_SOURCE_BYTES, MAX_EFFECT_BYTES = 250000, 1048576, 1048576
MAX_JSON_NODES, MAX_JSON_DEPTH = 50000, 32
HOLDING_FIELDS = ("id", "portfolio_id", "symbol", "shares", "cost_basis_per_share", "cost_basis_currency",
                  "purchase_date", "notes", "lot_id", "created_at")
TRANSACTION_FIELDS = ("id", "portfolio_id", "symbol", "type", "shares", "price", "currency", "date", "fees",
                      "fees_currency", "lot_id", "notes", "operation_data", "created_at")
UNAVAILABLE = frozenset({"source_exceeds_bounds", "source_invalid"})


class CaptureUnavailable(ValueError):
    def __init__(self, status):
        self.status = status
        super().__init__(status)


@dataclass(frozen=True)
class FinancialSource:
    holdings: dict
    transactions: dict
    fingerprint: str
    version: int = VERSION


def _encoded(value, maximum):
    # Validate complexity/finiteness without recursive traversal before encoding.
    stack, nodes = [(value, 0)], 0
    while stack:
        item, depth = stack.pop(); nodes += 1
        if nodes > MAX_JSON_NODES or depth > MAX_JSON_DEPTH:raise CaptureUnavailable("source_exceeds_bounds")
        if isinstance(item, dict):
            if any(not isinstance(key, str) for key in item):raise CaptureUnavailable("source_invalid")
            stack.extend((v, depth + 1) for v in item.values())
        elif isinstance(item, list):stack.extend((v, depth + 1) for v in item)
        elif isinstance(item, float) and not math.isfinite(item):raise CaptureUnavailable("source_invalid")
        elif item is not None and type(item) not in (str, bool, int, float):raise CaptureUnavailable("source_invalid")
    try:
        body = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        size = len(body.encode("utf-8"))
    except (ValueError, TypeError, UnicodeError, RecursionError):raise CaptureUnavailable("source_invalid") from None
    if size > maximum:raise CaptureUnavailable("source_exceeds_bounds")
    return body


def _profile(version):
    if type(version) is not int or version not in (VERSION, RECORDED_VERSION):
        raise CaptureUnavailable("source_invalid")
    return None if version == VERSION else ordering.RECORDED


def _image(row, fields, pid, version=VERSION):
    model = Holding if fields == HOLDING_FIELDS else Transaction
    if _profile(version) is not None:
        fields = fields + ordering.REFERENCE_FIELDS
    if not isinstance(row, dict) or set(row) != set(fields) or row["portfolio_id"] != pid:raise CaptureUnavailable("source_invalid")
    for key in fields:
        value = row[key]
        if key in {"shares", "price", "fees", "cost_basis_per_share"}:
            if value is not None and (type(value) not in (int, float) or not math.isfinite(value)):
                raise CaptureUnavailable("source_invalid")
        elif key == "operation_data":
            if value is not None and not isinstance(value, dict):raise CaptureUnavailable("source_invalid")
        elif key == "created_at":
            if value is not None and not isinstance(value, str):raise CaptureUnavailable("source_invalid")
        else:
            column = getattr(model, key).property.columns[0]
            if value is not None and (not isinstance(value, str) or
                    (getattr(column.type, "length", None) and len(value) > column.type.length)):
                raise CaptureUnavailable("source_invalid")
    if not isinstance(row["id"], str) or not row["id"]:raise CaptureUnavailable("source_invalid")
    if version == RECORDED_VERSION:
        try:
            (ordering.reference if model is Holding else ordering.transaction_key)(row)
        except (ValueError, TypeError, OverflowError):
            raise CaptureUnavailable("source_invalid") from None
    return row


def snapshot_source(db, owner, pid, *, version=VERSION):
    """Private bounded persisted native state. Caller must hold owner/account locks."""
    profile = _profile(version)
    account = db.execute(select(Account.order_profile).where(
        Account.id == pid, Account.user_id == owner).with_for_update()).first()
    if account is None or account.order_profile != profile:
        raise CaptureUnavailable("source_invalid")
    queries, total = [], 0
    for model, fields, maximum in ((Holding, HOLDING_FIELDS, MAX_HOLDINGS), (Transaction, TRANSACTION_FIELDS, MAX_TRANSACTIONS)):
        columns = [getattr(model, key) for key in fields + ordering.REFERENCE_FIELDS]
        # Size headers precede materialization, including JSON/Text columns.
        size = sum(func.coalesce(func.length(cast(column, String)), 0) for column in columns)
        query = select(*columns).where(model.portfolio_id == pid).order_by(model.id).limit(maximum + 1).with_for_update()
        headers = db.execute(select(model.id, size).where(model.portfolio_id == pid)
            .order_by(model.id).limit(maximum + 1).with_for_update()).all()
        if len(headers) > maximum:raise CaptureUnavailable("source_exceeds_bounds")
        total += sum(row[1] for row in headers)
        if total > MAX_TEXT_CHARS:raise CaptureUnavailable("source_exceeds_bounds")
        if model is Transaction:
            # Decode bounded text ourselves, not an unbounded ORM JSON value.
            query = query.with_only_columns(*(cast(column, String).label("operation_data")
                if column.key == "operation_data" else column for column in columns))
        queries.append((query, fields))
    groups = []
    for query, fields in queries:
        rows = {}
        for value in db.execute(query).mappings():
            row = dict(value)
            if isinstance(row["created_at"], datetime):row["created_at"] = row["created_at"].isoformat()
            if fields == TRANSACTION_FIELDS and row["operation_data"] is not None:
                try:row["operation_data"] = json.loads(row["operation_data"])
                except (ValueError, TypeError, RecursionError):raise CaptureUnavailable("source_invalid") from None
            if version == VERSION:
                for key in ordering.REFERENCE_FIELDS:
                    if row.pop(key) is not None:
                        raise CaptureUnavailable("source_invalid")
            rows[row["id"]] = row
        groups.append(rows)
    return FinancialSource(groups[0], groups[1], fingerprint_source(owner, pid, *groups, version=version), version)


def fingerprint_source(owner, pid, holdings, transactions, *, version=VERSION):
    """Keep the original v1 bytes. Never strip provenance to match old evidence."""
    profile = _profile(version)
    for group, fields in ((holdings, HOLDING_FIELDS), (transactions, TRANSACTION_FIELDS)):
        for identity, row in group.items():
            if _image(row, fields, pid, version)["id"] != identity:
                raise CaptureUnavailable("source_invalid")
    source = {"version": version, "owner": owner, "portfolio_id": pid,
              "holdings": holdings, "transactions": transactions}
    if profile is not None:
        try:
            ordering.validate_profile(profile, holdings.values(), transactions.values())
        except (ValueError, TypeError, OverflowError):
            raise CaptureUnavailable("source_invalid") from None
        source["order_profile"] = profile
    body = _encoded(source, MAX_SOURCE_BYTES)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def begin_capture(db, owner, pid, *, version=VERSION):
    if _profile(version) is not None:
        return snapshot_source(db, owner, pid, version=version)
    try:return snapshot_source(db, owner, pid)
    except CaptureUnavailable as error:return error.status


def _source_header(source):
    return dict(fingerprint=source.fingerprint, holdings_count=len(source.holdings), transactions_count=len(source.transactions))


def finish_capture(db, owner, pid, transaction_id, before, allocations):
    """Record one immutable capture/status only for a newly inserted operation."""
    version = VERSION if isinstance(before, str) else before.version
    status, payload, prior, following = "captured", None, None, None
    try:
        if isinstance(before, str):raise CaptureUnavailable(before)
        after = snapshot_source(db, owner, pid, version=version)
        if (set(after.transactions) - set(before.transactions) != {transaction_id}
                or any(after.transactions.get(key) != row for key, row in before.transactions.items())):
            raise RuntimeError("Unexpected concurrent transaction change inside operation")
        changed = [dict(holding_id=key, before=before.holdings.get(key), after=after.holdings.get(key))
            for key in sorted(set(before.holdings) | set(after.holdings)) if before.holdings.get(key) != after.holdings.get(key)]
        payload = _encoded(dict(version=version, transaction=after.transactions[transaction_id],
            holdings=changed, sale_allocations=allocations, before_source=_source_header(before), after_source=_source_header(after)), MAX_EFFECT_BYTES)
        prior, following = before.fingerprint, after.fingerprint
    except CaptureUnavailable as error:
        if version != VERSION:
            raise
        status, payload = error.status, None  # Never persist partial source evidence.
    db.add(Effect(transaction_id=transaction_id, user_id=owner, portfolio_id=pid, version=version,
        status=status, before_fingerprint=prior, after_fingerprint=following, payload_json=payload,
        recorded_at=datetime.now(timezone.utc)))
    db.flush()  # Unexpected storage failures roll back with the financial operation.


def load_effect(db, owner, pid, transaction_id, *, version=VERSION):
    """Trusted private exact lookup, not a public review or authority check.

    Missing means no capture, not an empty preimage. Survives source deletion.
    """
    row = db.execute(select(Effect.transaction_id, Effect.portfolio_id, Effect.version, func.substr(Effect.status, 1, 33).label("status"),
        func.substr(Effect.before_fingerprint, 1, 65).label("before_fingerprint"),
        func.substr(Effect.after_fingerprint, 1, 65).label("after_fingerprint"), Effect.recorded_at,
        func.length(Effect.payload_json).label("characters"), func.substr(Effect.payload_json, 1, MAX_EFFECT_BYTES + 1).label("payload"))
        .where(Effect.user_id == owner, Effect.portfolio_id == pid, Effect.transaction_id == transaction_id)).mappings().first()
    if row is None:return None
    result = dict(row); size = result.pop("characters"); body = result.pop("payload")
    _profile(version)
    if result["version"] != version:raise CaptureUnavailable("source_invalid")
    if result["status"] in UNAVAILABLE:
        if any(value is not None for value in (body, result["before_fingerprint"], result["after_fingerprint"])):
            raise CaptureUnavailable("source_invalid")
        return result | {"payload": None}
    if result["status"] != "captured" or body is None or size > MAX_EFFECT_BYTES:
        raise CaptureUnavailable("source_invalid")
    try:payload = json.loads(body)
    except (ValueError, TypeError, RecursionError):raise CaptureUnavailable("source_invalid") from None
    _encoded(payload, MAX_EFFECT_BYTES)
    if (not isinstance(payload, dict) or set(payload) != {"version", "transaction", "holdings", "sale_allocations", "before_source", "after_source"}
            or type(payload["version"]) is not int or payload["version"] != version):raise CaptureUnavailable("source_invalid")
    tx = _image(payload["transaction"], TRANSACTION_FIELDS, pid, version)
    if tx["id"] != transaction_id or not isinstance(payload["holdings"], list) or len(payload["holdings"]) > MAX_HOLDINGS:
        raise CaptureUnavailable("source_invalid")
    seen = set()
    for change in payload["holdings"]:
        if (not isinstance(change, dict) or set(change) != {"holding_id", "before", "after"}
                or not isinstance(change["holding_id"], str) or change["holding_id"] in seen):
            raise CaptureUnavailable("source_invalid")
        seen.add(change["holding_id"])
        if change["before"] is None and change["after"] is None:raise CaptureUnavailable("source_invalid")
        for image in (change["before"], change["after"]):
            if image is not None and _image(image, HOLDING_FIELDS, pid, version)["id"] != change["holding_id"]:
                raise CaptureUnavailable("source_invalid")
        if version == RECORDED_VERSION and change["before"] and change["after"]:
            for key in (*ordering.REFERENCE_FIELDS, "created_at"):
                if change["before"][key] != change["after"][key]:
                    raise CaptureUnavailable("source_invalid")
    for label, limit, fingerprint in (("before_source", 0, result["before_fingerprint"]), ("after_source", 1, result["after_fingerprint"])):
        header = payload[label]
        if (not isinstance(header, dict) or set(header) != {"fingerprint", "holdings_count", "transactions_count"} or header["fingerprint"] != fingerprint
                or not isinstance(fingerprint, str) or re.fullmatch(r"[0-9a-f]{64}", fingerprint) is None
                or type(header["holdings_count"]) is not int or not 0 <= header["holdings_count"] <= MAX_HOLDINGS
                or type(header["transactions_count"]) is not int or not limit <= header["transactions_count"] <= MAX_TRANSACTIONS):
            raise CaptureUnavailable("source_invalid")
    if payload["after_source"]["transactions_count"] != payload["before_source"]["transactions_count"] + 1:
        raise CaptureUnavailable("source_invalid")
    if not isinstance(payload["sale_allocations"], list) or len(payload["sale_allocations"]) > MAX_HOLDINGS:
        raise CaptureUnavailable("source_invalid")
    allocated = set()
    for allocation in payload["sale_allocations"]:
        if (not isinstance(allocation, dict) or set(allocation) != {"holding_id", "quantity"} or not isinstance(allocation["holding_id"], str) or allocation["holding_id"] not in seen
                or allocation["holding_id"] in allocated
                or type(allocation["quantity"]) not in (int, float) or not math.isfinite(allocation["quantity"]) or allocation["quantity"] <= 0):
            raise CaptureUnavailable("source_invalid")
        allocated.add(allocation["holding_id"])
    if tx["type"] != "sell" and payload["sale_allocations"]:raise CaptureUnavailable("source_invalid")
    return result | {"payload": payload}


def captured_reference(db, owner, pid, transaction_id, *, version=VERSION, created_holding_id=None):
    """Extract a candidate reference only from a retained creation image.

    The caller must independently prove active suffix membership and placement.
    A merge, sale or repeated replacement cannot mint a new ordering origin.
    """
    capture = load_effect(db, owner, pid, transaction_id, version=version)
    if capture is None or capture["status"] != "captured":
        raise CaptureUnavailable("source_invalid")
    body = capture["payload"]
    image = body["transaction"]
    if created_holding_id is not None:
        if image["type"] not in {"buy", "opening"}:
            raise CaptureUnavailable("source_invalid")
        image = next((change["after"] for change in body["holdings"]
                      if change["holding_id"] == created_holding_id and change["before"] is None), None)
        if image is None or image["symbol"] != body["transaction"]["symbol"]:
            raise CaptureUnavailable("source_invalid")
    try:
        if created_holding_id is None:
            ordering.transaction_key(image)
        _, identity = ordering.reference(image)
    except (ValueError, TypeError, OverflowError):
        raise CaptureUnavailable("source_invalid") from None
    return {"original_id": identity, "original_created_at": image.get("original_created_at") or image["created_at"]}
