"""Private, read-only simulation of a single change to a captured v1 suffix.

The caller supplies read authority and owns the transaction. All identities in
results are original references. No new IDs, write guards or financial estimates.
"""
from dataclasses import asdict, dataclass, field
from datetime import date
import hashlib
import math
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from backend.services import portfolio_operation_effects as effects, portfolio_ordering as ordering
from backend.services.portfolio_corrections import ReplacementOperation
from backend.services.portfolio_dependency_plan import (
    InspectionUnavailable, MAX_SUFFIX_HOLDINGS, MAX_SUFFIX_BYTES, _trace_suffix,
)


class ProposedChange(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    intent: Literal["void_recorded_mistake", "amend_recorded_mistake"]
    reason: str = Field(min_length=1, max_length=2000)
    replacement: ReplacementOperation | None

    @model_validator(mode="after")
    def check_intent(self):
        if not self.reason.strip() or (self.intent == "amend_recorded_mistake") != (self.replacement is not None):
            raise ValueError("Explicit reason and matching replacement required")
        return self


@dataclass(frozen=True)
class Allocation:
    holding_id: str
    quantity: float


@dataclass(frozen=True)
class Step:
    transaction_id: str
    event_type: str
    disposition: Literal["void", "amend", "replay"]
    holding_ids: tuple[str, ...]
    original_allocations: tuple[Allocation, ...]
    projected_allocations: tuple[Allocation, ...]


@dataclass(frozen=True)
class LotChange:
    holding_id: str
    original_shares: float | None
    projected_shares: float | None
    original_unit_basis: float | None
    projected_unit_basis: float | None
    original_currency: str | None
    projected_currency: str | None
    original_purchase_date: str | None
    projected_purchase_date: str | None


@dataclass(frozen=True)
class CounterfactualPlan:
    status: Literal["simulated", "unavailable"]
    portfolio_id: str
    transaction_id: str
    steps: tuple[Step, ...] = ()
    lot_changes: tuple[LotChange, ...] = ()
    plan_fingerprint: str | None = None
    issues: tuple[str, ...] = ()
    application_supported: Literal[False] = field(default=False, init=False)
    semantics: str = field(default="hypothetical_native_lots_not_execution_valuation_or_write_approval", init=False)


def _inputs(tx):
    data = tx["operation_data"]
    if data is not None and (set(data) != {"request_hash", "opening"}
            or not isinstance(data["request_hash"], str)
            or not re.fullmatch(r"[a-f0-9]{64}", data["request_hash"])):
        raise InspectionUnavailable("unsupported_operation_metadata")
    fields = {name: tx[name] for name in ReplacementOperation.model_fields if name != "opening"}
    fields["opening"] = data and data.get("opening")
    try:
        operation = ReplacementOperation.model_validate(fields)
    except ValidationError:
        raise InspectionUnavailable("unsupported_recorded_input") from None
    if operation.model_dump(mode="json") != fields:
        raise InspectionUnavailable("unsupported_recorded_input")
    return operation


def _validate(operation):
    if (operation.symbol != operation.symbol.strip().upper() or not operation.symbol
            or operation.lot_id != operation.lot_id.strip()
            or (operation.type in {"buy", "opening"} and not operation.lot_id)
            or (operation.price is not None and not operation.currency)
            or (operation.fees and not operation.fees_currency)
            or (operation.price is not None and not math.isfinite(operation.shares * operation.price))):
        raise InspectionUnavailable("unsupported_recorded_input")


def _purchase(lots, op, body):
    existing = next((row for row in lots.values()
                     if (row["symbol"], row["lot_id"]) == (op.symbol, op.lot_id)), None)
    created = [item["after"] for item in body["holdings"] if item["before"] is None]
    if existing is None:
        if len(created) != 1 or created[0]["id"] in lots:
            raise InspectionUnavailable("holding_placement_unavailable")
        origin = created[0]
        lots[origin["id"]] = dict(id=origin["id"], portfolio_id=origin["portfolio_id"],
            created_at=origin["created_at"], symbol=op.symbol, shares=op.shares,
            cost_basis_per_share=op.price, cost_basis_currency=op.currency,
            purchase_date=op.date, notes="", lot_id=op.lot_id)
        return
    if created or op.type == "opening":
        raise InspectionUnavailable("holding_placement_unavailable")
    basis = existing["cost_basis_per_share"]
    if basis is None or existing["cost_basis_currency"] != op.currency:
        raise InspectionUnavailable("incompatible_lot_basis")
    shares = existing["shares"] + op.shares
    cost = (existing["shares"] * basis + op.shares * op.price) / shares
    if not math.isfinite(shares) or not math.isfinite(cost):
        raise InspectionUnavailable("invalid_lot_arithmetic")
    lots[existing["id"]] = dict(existing, shares=shares, cost_basis_per_share=cost)


def _sale(lots, op):
    eligible = [row for row in lots.values() if row["symbol"] == op.symbol
                and (not op.lot_id or row["lot_id"] == op.lot_id)]
    if sum(row["shares"] for row in eligible) + 1e-9 < op.shares:
        raise InspectionUnavailable("insufficient_selected_quantity")
    remaining, allocations = op.shares, []
    for lot in sorted(eligible, key=ordering.reference):
        try:
            purchase = date.fromisoformat(lot["purchase_date"])
        except (ValueError, TypeError):
            raise InspectionUnavailable("purchase_date_unavailable") from None
        if purchase.isoformat() != lot["purchase_date"] or op.date < lot["purchase_date"]:
            raise InspectionUnavailable("sale_before_purchase")
        take = min(lot["shares"], remaining)
        allocations.append(Allocation(lot["id"], take))
        if lot["shares"] - take <= 1e-9:
            del lots[lot["id"]]
        else:
            lots[lot["id"]] = dict(lot, shares=lot["shares"] - take)
        remaining -= take
        if remaining <= 1e-9:
            break
    # The writer uses an absolute dust threshold. A changed input must
    # never use it to fund an uncovered sale, even a very small one.
    if not allocations or remaining > 1e-9 or not math.isclose(
            math.fsum(item.quantity for item in allocations), op.shares, rel_tol=1e-14):
        raise InspectionUnavailable("insufficient_selected_quantity")
    return tuple(allocations)


def _reduce(lots, operation, body):
    _validate(operation)
    if operation.type in {"buy", "opening"}:
        _purchase(lots, operation, body)
    elif operation.type == "sell":
        return _sale(lots, operation)
    return ()


def _check_order(lots, transactions):
    try:
        ordering.validate_profile(ordering.RECORDED, lots.values(), transactions.values())
    except (ValueError, TypeError, OverflowError):
        raise InspectionUnavailable("ordering_unavailable") from None


def _prove(trace, owner):
    """Reproduce every native post-state and allocation before changing inputs."""
    evidence = trace.inspection.ordering
    if (evidence.invalid_transaction_labels or evidence.accounting_tie_groups
            or evidence.invalid_holding_labels or evidence.conflicting_holding_labels):
        raise InspectionUnavailable("ordering_unavailable")
    lots = dict(trace.prefix.holdings)
    transactions = dict(trace.prefix.transactions)
    _check_order(lots, trace.source.transactions)
    if any(row["shares"] is None or row["shares"] <= 0 for row in lots.values()):
        raise InspectionUnavailable("invalid_prefix_quantity")
    inputs = []
    seen_holdings = set(lots)
    for capture in trace.captures:
        body = capture["payload"]
        tx = body["transaction"]
        operation = _inputs(tx)
        for item in body["holdings"]:
            if item["before"] == item["after"]:
                raise InspectionUnavailable("original_replay_mismatch")
            if item["before"] is None:
                if item["holding_id"] in seen_holdings:
                    raise InspectionUnavailable("holding_identity_conflict")
                seen_holdings.add(item["holding_id"])
        allocations = _reduce(lots, operation, body)
        transactions[tx["id"]] = tx
        _check_order(lots, transactions)
        if ([asdict(item) for item in allocations] != body["sale_allocations"]
                or effects.fingerprint_source(owner, tx["portfolio_id"], lots, transactions)
                != capture["after_fingerprint"]):
            raise InspectionUnavailable("original_replay_mismatch")
        inputs.append((operation, allocations))
    return inputs


def _changes(current, projected):
    for hid in sorted(current.keys() | projected.keys()):
        old, new = current.get(hid, {}), projected.get(hid, {})
        if old != new:
            yield LotChange(hid, old.get("shares"), new.get("shares"),
                            old.get("cost_basis_per_share"), new.get("cost_basis_per_share"),
                            old.get("cost_basis_currency"), new.get("cost_basis_currency"),
                            old.get("purchase_date"), new.get("purchase_date"))


def _simulate(trace, owner, change):
    inputs = _prove(trace, owner)
    original, _ = inputs[0]
    replacement = change.replacement
    if replacement is not None:
        if (replacement.type, replacement.symbol, replacement.lot_id) != (
                original.type, original.symbol, original.lot_id):
            raise InspectionUnavailable("unsupported_target_placement")
        if replacement == original:
            raise InspectionUnavailable("unchanged_target")
    lots, transactions = dict(trace.prefix.holdings), dict(trace.prefix.transactions)
    touched, steps = set(), []
    for index, (capture, (operation, allocations)) in enumerate(zip(trace.captures, inputs, strict=True)):
        body = capture["payload"]
        tx = body["transaction"]
        affected = {item["holding_id"] for item in body["holdings"]}
        touched.update(affected)
        if index == 0 and replacement is None:
            steps.append(Step(tx["id"], tx["type"], "void", tuple(sorted(affected)), allocations, ()))
            continue
        if index == 0:
            operation = replacement
            # These keys are original references in a hypothetical ordering view.
            # Do not project a fresh identity, request hash or creation instant.
            tx = dict(tx, **operation.model_dump(mode="json", exclude={"opening"}))
            tx["operation_data"] = {"opening": operation.model_dump(mode="json")["opening"]}
        transactions[tx["id"]] = tx
        projected = _reduce(lots, operation, body)
        affected.update(item.holding_id for item in projected)
        touched.update(affected)
        if len(touched) > MAX_SUFFIX_HOLDINGS or len(lots) > effects.MAX_HOLDINGS:
            raise InspectionUnavailable("suffix_exceeds_bounds")
        _check_order(lots, transactions)
        steps.append(Step(tx["id"], tx["type"], "amend" if index == 0 else "replay",
                          tuple(sorted(affected)), allocations, projected))
    changes = tuple(_changes(trace.source.holdings, lots))
    projected_source = effects._encoded(dict(holdings=lots, transactions=transactions), effects.MAX_SOURCE_BYTES)
    guard = effects._encoded(dict(counterfactual_version=1, profile=ordering.RECORDED,
        inspection=trace.inspection.inspection_fingerprint, change=change.model_dump(mode="json"),
        steps=[dict(transaction_id=step.transaction_id, event_type=step.event_type,
                    disposition=step.disposition, holding_ids=list(step.holding_ids),
                    original_allocations=[asdict(a) for a in step.original_allocations],
                    projected_allocations=[asdict(a) for a in step.projected_allocations]) for step in steps],
        changes=[asdict(item) for item in changes],
        projection=hashlib.sha256(projected_source.encode()).hexdigest()), MAX_SUFFIX_BYTES)
    return tuple(steps), changes, hashlib.sha256(guard.encode()).hexdigest()


def plan_counterfactual(db, owner_id, portfolio_id, transaction_id, change):
    """Simulate under the inspector's locks. Unavailable never returns a partial plan."""
    proposal = ProposedChange.model_validate(change)
    trace = _trace_suffix(db, owner_id, portfolio_id, transaction_id)
    base = dict(portfolio_id=portfolio_id, transaction_id=transaction_id)
    if trace.inspection.status != "inspected":
        return CounterfactualPlan("unavailable", **base, issues=trace.inspection.issues)
    try:
        steps, changes, fingerprint = _simulate(trace, owner_id, proposal)
    except InspectionUnavailable as error:
        return CounterfactualPlan("unavailable", **base, issues=(error.code,))
    except effects.CaptureUnavailable as error:
        return CounterfactualPlan("unavailable", **base, issues=(error.status,))
    return CounterfactualPlan("simulated", **base, steps=steps, lot_changes=changes, plan_fingerprint=fingerprint)
