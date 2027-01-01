"""Private, read-only plans on disposable SQLite and guarded migrated PostgreSQL."""
from dataclasses import asdict
from datetime import datetime
import json

import pytest
from pydantic import ValidationError
from sqlalchemy import event

from backend.models import PortfolioORM as Account, PortfolioOperationEffect as Effect, PortfolioTransactionORM as Tx
from backend.services import portfolio_counterfactual as planner, portfolio_corrections as corrections
from backend.services.portfolio_accounts import PortfolioAccountError
from backend.tests.test_portfolio_dependency_plan import (
    correction_data, effect_data, account_data, data, record, replacement, opening_args, state, apply, inspect,
)  # noqa: F401


def plan(db, d, tid, replace=None, reason="PRIVATE reason"):
    return planner.plan_counterfactual(db, d.owner, d.portfolio, tid, dict(
        intent="amend_recorded_mistake" if replace else "void_recorded_mistake",
        replacement=replace, reason=reason))


def unavailable(result, code):
    assert result.status == "unavailable" and result.issues == (code,)
    assert result.steps == result.lot_changes == ()
    assert result.plan_fingerprint is None and not result.application_supported


def buy(**changes):
    return replacement(**(dict(currency="USD", lot_id="a", date="2026-01-02", shares=3.) | changes))


def test_amend_fifo_exhaustion_and_unrelated_cash_read_only(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        target = record(db, d, shares=1, lot_id="a")
        second = record(db, d, shares=3, lot_id="b")
        sale = record(db, d, type="sell", shares=2, fees_currency="JPY", date="2026-01-04")
        cash = record(db, d, type="deposit", shares=0, date="2026-01-01")
        before = state(db)
        statements = []
        connection = db.connection()

        def observe(c, cu, sql, p, co, m):
            statements.append(sql.strip().split()[0].upper())

        def forbidden(*args):
            raise AssertionError("Unexpected commit")

        event.listen(connection, "before_cursor_execute", observe)
        event.listen(connection, "commit", forbidden)
        try:
            result = plan(db, d, target.id, buy())
        finally:
            event.remove(connection, "before_cursor_execute", observe)
            event.remove(connection, "commit", forbidden)
        assert not set(statements) & {"INSERT", "UPDATE", "DELETE", "CREATE", "ALTER", "DROP", "COMMIT"}
        assert not (db.new or db.dirty or db.deleted)
        assert result.status == "simulated" and not result.application_supported
        assert [s.transaction_id for s in result.steps] == [target.id, second.id, sale.id, cash.id]
        assert [s.disposition for s in result.steps] == ["amend", "replay", "replay", "replay"]
        old, new = result.steps[2].original_allocations, result.steps[2].projected_allocations
        assert [a.quantity for a in old] == [1, 1]
        assert new == (planner.Allocation(old[0].holding_id, 2),)
        assert {c.holding_id: c.projected_shares for c in result.lot_changes} == {
            old[0].holding_id: 1, old[1].holding_id: 3}
        assert "PRIVATE" not in json.dumps(asdict(result))
        assert plan(db, d, target.id, buy()) == result and state(db) == before
        assert corrections.review_correction(db, d.owner, d.portfolio, target.id)["status"] == "unavailable"


@pytest.mark.parametrize("explicit", [True, False])
def test_void_does_not_redirect_explicit_sale(correction_data, explicit):
    d = correction_data
    with d.sessions.begin() as db:
        target = record(db, d, lot_id="a")
        record(db, d, shares=3, lot_id="b")
        record(db, d, type="sell", lot_id="a" if explicit else "")
        result = plan(db, d, target.id)
        if explicit:
            unavailable(result, "insufficient_selected_quantity")
        else:
            assert result.steps[0].disposition == "void"
            sale = result.steps[-1]
            assert sale.original_allocations != sale.projected_allocations


def test_merge_partial_sale_and_unchanged_prefix(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        record(db, d, shares=2, price=6, lot_id="a")
        target = record(db, d, shares=2, price=9, lot_id="a")
        record(db, d, type="sell", shares=2, lot_id="a")
        result = plan(db, d, target.id, buy(shares=4.))
        assert len(result.steps) == 2 and len(result.lot_changes) == 1
        lot = result.lot_changes[0]
        assert (lot.original_shares, lot.projected_shares) == (2, 4)
        assert (lot.original_unit_basis, lot.projected_unit_basis) == (7.5, 10)
        unavailable(plan(db, d, target.id, buy(currency="EUR")), "incompatible_lot_basis")


@pytest.mark.parametrize("known", [True, False])
def test_opening_basis_is_never_inferred(correction_data, known):
    d = correction_data
    with d.sessions.begin() as db:
        target = record(db, d, shares=3, **opening_args(known))
        record(db, d, type="sell", shares=1)
        result = plan(db, d, target.id, replacement("opening", lot_id="original-opening", shares=2,
                                                    date="2026-01-02"))
        lot = result.lot_changes[0]
        assert lot.original_unit_basis == (0 if known else None)
        assert lot.projected_unit_basis is None and lot.projected_currency is None
        assert lot.projected_shares == 1


@pytest.mark.parametrize("kind", ["deposit", "withdrawal", "dividend"])
def test_cash_guard_binds_intent_reason_settings_and_retained_branch(correction_data, kind):
    d = correction_data
    with d.sessions.begin() as db:
        target = record(db, d, type=kind, shares=0)
        removed = record(db, d)
        apply(db, d, removed.id)
        amended = replacement(kind)
        result = plan(db, d, target.id, amended)
        assert result.status == "simulated" and len(result.steps) == 1 and not result.lot_changes
        guards = {result.plan_fingerprint, plan(db, d, target.id).plan_fingerprint,
                  plan(db, d, target.id, amended, "different").plan_fingerprint,
                  plan(db, d, target.id, amended | {"fees_currency": "JPY"}).plan_fingerprint,
                  inspect(db, d, target.id).inspection_fingerprint}
        db.get(Account, d.portfolio).name = "Updated"
        db.flush()
        guards.add(plan(db, d, target.id, amended).plan_fingerprint)
        assert None not in guards and len(guards) == 6
        with pytest.raises(PortfolioAccountError):
            plan(db, d, removed.id)


def test_invalid_placement_date_and_missing_units(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        target = record(db, d, lot_id="a")
        record(db, d, type="sell")
        unavailable(plan(db, d, target.id, buy(date="2026-01-03")), "sale_before_purchase")
        unavailable(plan(db, d, target.id, buy(lot_id="b")), "unsupported_target_placement")
        unavailable(plan(db, d, target.id, buy(currency=None)), "unsupported_recorded_input")
        unavailable(plan(db, d, target.id, replacement("deposit")), "unsupported_target_placement")


def test_corrupt_allocations_are_not_proof(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        target = record(db, d, lot_id="a")
        sale = record(db, d, type="sell")
        row = db.get(Effect, sale.id)
        body = json.loads(row.payload_json)
        body["sale_allocations"][0]["quantity"] = 20
        row.payload_json = json.dumps(body)
        db.flush()
        assert inspect(db, d, target.id).status == "inspected"
        unavailable(plan(db, d, target.id, buy()), "original_replay_mismatch")


def test_frontier_cannot_apply_simulation_fingerprint(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        target = record(db, d)
        result = plan(db, d, target.id)
        request = corrections.CorrectionRequest(effect_version=1, source_fingerprint=result.plan_fingerprint,
            intent="void_recorded_mistake", replacement=None, reason="PRIVATE reason")
        before = state(db)
        with pytest.raises(corrections.CorrectionError, match="correction_source_changed"):
            apply(db, d, target.id, req=request)
        assert state(db) == before


@pytest.mark.parametrize("day", ["invalid", "2026-01-01"])
def test_unresolved_prefix_order_is_unavailable(correction_data, day):
    d = correction_data
    with d.sessions.begin() as db:
        db.add_all([Tx(portfolio_id=d.portfolio, symbol="CASH", type="deposit", shares=0,
                       price=1, date=day, created_at=datetime(2026, 1, 1)) for _ in range(2)])
        db.flush()
        target = record(db, d)
        unavailable(plan(db, d, target.id), "ordering_unavailable")


def test_later_merge_cannot_invent_new_holding_placement(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        target = record(db, d, lot_id="a")
        record(db, d, lot_id="a")
        unavailable(plan(db, d, target.id), "holding_placement_unavailable")


def test_sale_amend_changes_later_explicit_availability(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        record(db, d, lot_id="a", shares=4)
        sale = record(db, d, lot_id="a", type="sell", shares=1)
        record(db, d, lot_id="a", type="sell", shares=2, date="2026-01-04")
        values = replacement("sell", lot_id="a", shares=2)
        result = plan(db, d, sale.id, values)
        assert result.lot_changes[0].projected_shares is None
        unavailable(plan(db, d, sale.id, values | {"shares": 3}), "insufficient_selected_quantity")


def test_no_partial_plan_on_limit_missing_evidence_and_dirty_session(correction_data, monkeypatch):
    d = correction_data
    with d.sessions.begin() as db:
        target = record(db, d, lot_id="a")
        with monkeypatch.context() as m:
            m.setattr(planner, "MAX_SUFFIX_HOLDINGS", 0)
            unavailable(plan(db, d, target.id, buy()), "suffix_exceeds_bounds")
        with pytest.raises(PortfolioAccountError):
            planner.plan_counterfactual(db, d.other, d.portfolio, target.id,
                dict(intent="void_recorded_mistake", reason="test", replacement=None))
        target.notes = "Pending edit"
        with pytest.raises(ValueError, match="clean flushed"):
            plan(db, d, target.id)
        db.flush()
        unavailable(plan(db, d, target.id), "capture_chain_gap")
        db.delete(db.get(Effect, target.id))
        db.flush()
        unavailable(plan(db, d, target.id), "effect_missing")


@pytest.mark.parametrize("changes", [{"intent": "amend_recorded_mistake"}, {"reason": " "},
                                     {"replacement": buy()}, {"operation_id": "unexpected"}])
def test_explicit_intent_without_writer_fields(changes):
    with pytest.raises(ValidationError):
        planner.ProposedChange.model_validate(dict(intent="void_recorded_mistake", replacement=None,
                                                   reason="mistake") | changes)


def test_small_shortfall_cannot_be_funded_by_rounding_tolerance(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        target = record(db, d, lot_id="a")
        record(db, d, type="sell", lot_id="a")
        unavailable(plan(db, d, target.id, buy(shares=1 - 5e-10)), "insufficient_selected_quantity")


def test_reallocation_counts_newly_touched_prefix_lots(correction_data, monkeypatch):
    d = correction_data
    with d.sessions.begin() as db:
        record(db, d, lot_id="a")
        record(db, d, lot_id="b")
        target = record(db, d, type="sell", shares=1)
        amended = replacement("sell", shares=2, lot_id="")
        result = plan(db, d, target.id, amended)
        assert len(result.steps[0].holding_ids) == 2
        monkeypatch.setattr(planner, "MAX_SUFFIX_HOLDINGS", 1)
        unavailable(plan(db, d, target.id, amended), "suffix_exceeds_bounds")
