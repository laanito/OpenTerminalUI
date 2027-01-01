"""Private read-only captured-suffix inspection, never reconciliation authority.

Caller supplies a clean Session and owns read authority/transaction. No new source
identities, replay, alternative financial calculation, receipt, audit or indexing.
An inspected suffix proves original transitions only, not a safe changed outcome.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
import hashlib
import re
from typing import Literal

from sqlalchemy import func, select

from backend.models import (PortfolioORM as Account, PortfolioTransactionORM as Transaction,
    PortfolioHoldingORM as Holding, PortfolioOperationEffect as Effect)
from backend.services import portfolio_operation_effects as effects
from backend.services.portfolio_ordering import wall_label
from backend.services.portfolio_accounts import PortfolioAccountError, lock_account_owner
from backend.services.portfolio_corrections import _settings, CorrectionError

MAX_SUFFIX_OPERATIONS = 20
MAX_SUFFIX_CHARACTERS = 250000
MAX_SUFFIX_BYTES = 1048576
MAX_SUFFIX_HOLDINGS = 100


@dataclass(frozen=True)
class OrderingEvidence:
    invalid_transaction_labels: int
    accounting_tie_groups: int
    holding_creation_tie_groups: int
    invalid_holding_labels: int
    conflicting_holding_labels: int
    semantics: str = field(default="recorded_wall_labels_not_verified_execution_order", init=False)


@dataclass(frozen=True)
class DependencyInspection:
    status: Literal["inspected", "unavailable"]
    portfolio_id: str
    transaction_id: str
    transaction_ids: tuple[str, ...] = ()  # Target first, then original causal suffix.
    event_types: tuple[str, ...] = ()
    later_captured_operations: int | None = None
    unchanged_prefix_transactions: int | None = None
    affected_holdings: int | None = None
    ordering: OrderingEvidence | None = None
    inspection_fingerprint: str | None = None
    issues: tuple[str, ...] = ()
    application_supported: Literal[False] = field(default=False, init=False)
    semantics: str = field(default="original_captured_suffix_not_counterfactual_replay_or_write_approval", init=False)
    snapshot_semantics: str = field(default="single_locked_read_not_persisted", init=False)


class InspectionUnavailable(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def _header(row):
    if (type(row["version"]) is not int or row["version"] != effects.VERSION
            or row["status"] not in {"captured", *effects.UNAVAILABLE}):
        raise InspectionUnavailable("effect_invalid")
    if row["status"] != "captured":
        raise InspectionUnavailable(row["status"])
    if (type(row["characters"]) is not int or row["characters"] <= 0
            or any(not isinstance(row[key], str) or re.fullmatch(r"[0-9a-f]{64}", row[key]) is None
                for key in ("before_fingerprint", "after_fingerprint"))):
        raise InspectionUnavailable("effect_invalid")


def _reverse(owner, pid, current, capture):
    """Verify one original transition backwards in memory; no DB writes."""
    if capture["status"] != "captured" or capture["after_fingerprint"] != current.fingerprint:
        raise InspectionUnavailable("capture_chain_gap")
    body = capture["payload"]
    tid = capture["transaction_id"]
    if body["transaction"] != current.transactions.get(tid):
        raise InspectionUnavailable("effect_invalid")
    if (body["after_source"]["holdings_count"] != len(current.holdings)
            or body["after_source"]["transactions_count"] != len(current.transactions)):
        raise InspectionUnavailable("effect_invalid")
    holdings, transactions = dict(current.holdings), dict(current.transactions)
    transactions.pop(tid)
    for change in body["holdings"]:
        hid = change["holding_id"]
        if change["after"] != holdings.get(hid):
            raise InspectionUnavailable("effect_invalid")
        if change["before"] is None:
            holdings.pop(hid)
        else:
            holdings[hid] = change["before"]
    if (len(holdings) != body["before_source"]["holdings_count"]
            or len(transactions) != body["before_source"]["transactions_count"]):
        raise InspectionUnavailable("effect_invalid")
    fingerprint = effects.fingerprint_source(owner, pid, holdings, transactions)
    if fingerprint != capture["before_fingerprint"]:
        raise InspectionUnavailable("effect_invalid")
    return effects.FinancialSource(holdings, transactions, fingerprint)


def _ordering(transactions, holding_labels):
    tx_keys, holding_keys = {}, {}
    invalid_tx = invalid_holding = conflicting = 0
    for row in transactions.values():
        try:
            calendar = date.fromisoformat(row["date"])
            if calendar.isoformat() != row["date"]:
                raise ValueError("Noncanonical date")
            key = calendar, wall_label(row["created_at"])
            tx_keys[key] = tx_keys.get(key, 0) + 1
        except (ValueError, TypeError, OverflowError):
            invalid_tx += 1
    for labels in holding_labels.values():
        if len(labels) != 1:
            conflicting += 1
            continue
        symbol, created = next(iter(labels))
        try:
            key = symbol, wall_label(created)
            holding_keys[key] = holding_keys.get(key, 0) + 1
        except (ValueError, TypeError, OverflowError):
            invalid_holding += 1
    return OrderingEvidence(invalid_tx, sum(count > 1 for count in tx_keys.values()),
        sum(count > 1 for count in holding_keys.values()), invalid_holding, conflicting)


def inspect_captured_suffix(db, owner_id, portfolio_id, transaction_id):
    """Inspect an owned active suffix without exposing narratives or applying it.

    Captures are found from active membership + exact native transitions, never
    from date/UUID order. An unavailable result contains no partial plan/guard.
    No approval or existing frontier-writer fingerprint is returned.
    """
    return _trace_suffix(db, owner_id, portfolio_id, transaction_id).inspection


@dataclass(frozen=True)
class _Trace:
    inspection: DependencyInspection
    prefix: effects.FinancialSource | None = field(default=None, repr=False)
    source: effects.FinancialSource | None = field(default=None, repr=False)
    captures: tuple[dict, ...] = field(default=(), repr=False)


def _trace_suffix(db, owner_id, portfolio_id, transaction_id):
    """Keep private images inside the locked domain, out of inspection results."""
    if db.new or db.dirty or db.deleted:
        raise ValueError("Captured-suffix inspection requires a clean flushed Session")
    lock_account_owner(db, owner_id)
    owned = db.scalar(select(Account.id).where(Account.id == portfolio_id, Account.user_id == owner_id).with_for_update())
    if owned is None or db.scalar(select(Transaction.id).where(Transaction.id == transaction_id,
            Transaction.portfolio_id == portfolio_id).with_for_update()) is None:
        raise PortfolioAccountError(404, "Portfolio operation not found")
    base = dict(portfolio_id=portfolio_id, transaction_id=transaction_id)
    try:
        settings = _settings(db, owner_id, portfolio_id)
        source = effects.snapshot_source(db, owner_id, portfolio_id)
        # Bounded header scan restricted to CURRENT active IDs. Inactive original
        # captures (including previously corrected branches) are not candidates.
        rows = db.execute(select(Effect.transaction_id, Effect.version,
            func.substr(Effect.status, 1, 33).label("status"),
            func.substr(Effect.before_fingerprint, 1, 65).label("before_fingerprint"),
            func.substr(Effect.after_fingerprint, 1, 65).label("after_fingerprint"),
            func.length(Effect.payload_json).label("characters")).where(Effect.user_id == owner_id,
            Effect.portfolio_id == portfolio_id, Effect.transaction_id.in_(source.transactions))
            .order_by(Effect.transaction_id).limit(effects.MAX_TRANSACTIONS + 1).with_for_update()).mappings().all()
        headers = {row["transaction_id"]: dict(row) for row in rows}
        if len(rows) > effects.MAX_TRANSACTIONS or len(headers) != len(rows):
            raise InspectionUnavailable("effect_invalid")
        if transaction_id not in headers:
            raise InspectionUnavailable("effect_missing")
        _header(headers[transaction_id])
        current = source
        captures = []
        reverse_steps, hashes, touched, resurrected = [], [], set(), set()
        labels = {}
        def observe(image):
            labels.setdefault(image["id"], set()).add((image["symbol"], image["created_at"]))
        for image in source.holdings.values(): observe(image)
        characters = size = 0
        while True:
            if len(reverse_steps) == MAX_SUFFIX_OPERATIONS:
                raise InspectionUnavailable("suffix_exceeds_bounds")
            matches = [row for tid, row in headers.items() if tid in current.transactions
                and row["after_fingerprint"] == current.fingerprint]
            if not matches:
                raise InspectionUnavailable("capture_chain_gap")
            if len(matches) != 1:
                raise InspectionUnavailable("capture_chain_ambiguous")
            selected = matches[0]; _header(selected)
            characters += selected["characters"]
            if characters > MAX_SUFFIX_CHARACTERS:
                raise InspectionUnavailable("suffix_exceeds_bounds")
            # Header budget is checked BEFORE loading this private capture body.
            capture = effects.load_effect(db, owner_id, portfolio_id, selected["transaction_id"])
            if (capture is None or capture["status"] != "captured"
                    or capture["after_fingerprint"] != selected["after_fingerprint"]
                    or capture["before_fingerprint"] != selected["before_fingerprint"]):
                raise InspectionUnavailable("effect_invalid")
            encoded = effects._encoded(capture["payload"], effects.MAX_EFFECT_BYTES).encode("utf-8")
            size += len(encoded)
            if size > MAX_SUFFIX_BYTES:
                raise InspectionUnavailable("suffix_exceeds_bounds")
            for change in capture["payload"]["holdings"]:
                hid = change["holding_id"]; touched.add(hid)
                if len(touched) > MAX_SUFFIX_HOLDINGS:
                    raise InspectionUnavailable("suffix_exceeds_bounds")
                if change["before"] is not None and hid not in source.holdings:
                    resurrected.add(hid)
                for image in (change["before"], change["after"]):
                    if image is not None: observe(image)
            prior = _reverse(owner_id, portfolio_id, current, capture)
            captures.append(capture)
            reverse_steps.append((selected["transaction_id"], capture["payload"]["transaction"]["type"]))
            hashes.append(hashlib.sha256(encoded).hexdigest())
            current = prior
            if selected["transaction_id"] == transaction_id:
                break
        if resurrected and db.scalar(select(Holding.id).where(Holding.id.in_(resurrected)).limit(1)) is not None:
            raise InspectionUnavailable("holding_identity_conflict")
        ordering = _ordering(source.transactions, labels)
        steps = tuple(reversed(reverse_steps))
        guard = effects._encoded(dict(version=1, owner=owner_id, portfolio_id=portfolio_id,
            transaction_id=transaction_id, current_source=source.fingerprint, prefix_source=current.fingerprint,
            settings=settings, capture_hashes=list(reversed(hashes))), 262144)
        inspection = DependencyInspection(status="inspected", **base,
            transaction_ids=tuple(row[0] for row in steps), event_types=tuple(row[1] for row in steps),
            later_captured_operations=len(steps) - 1, unchanged_prefix_transactions=len(current.transactions),
            affected_holdings=len(touched), ordering=ordering,
            inspection_fingerprint=hashlib.sha256(guard.encode("utf-8")).hexdigest())
        return _Trace(inspection, current, source, tuple(reversed(captures)))
    except InspectionUnavailable as error:
        issue = error.code
    except effects.CaptureUnavailable as error:
        issue = error.status
    except CorrectionError:
        issue = "account_source_unavailable"
    return _Trace(DependencyInspection(status="unavailable", **base, issues=(issue,)))
