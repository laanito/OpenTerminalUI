"""Exact shared corrections on private SQLite / guarded migrated PostgreSQL."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from threading import Barrier
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import delete, event, select, update

from backend.models import (PortfolioORM as Account, PortfolioHoldingORM as Holding,
    PortfolioTransactionORM as Transaction, PortfolioCorrection as Correction,
    PortfolioCashRecovery as Recovery, PortfolioOperationEffect as Effect, BrainChunkORM as Chunk)
from backend.services import portfolio_corrections as service, portfolio_operation_effects as effects
from backend.services.portfolio_accounts import delete_account
from backend.services.portfolio_operations import PortfolioOperationError
from backend.tests.test_portfolio_operation_effects import effect_data, account_data, data, operations, payload, record  # noqa: F401
from backend.tests.test_portfolio_accounts import chunk


@pytest.fixture
def correction_data(effect_data):
    d = effect_data
    if d.engine.dialect.name == "sqlite":
        for model in (Correction, Recovery):
            model.__table__.create(d.engine, checkfirst=True)
    return d


def replacement(kind="buy", **changes):
    values = dict(type=kind, symbol="SYNTH", shares=1., price=12., currency="EUR", date="2026-01-03",
        fees=.25, fees_currency="GBP", lot_id="replacement", notes="PRIVATE replacement", opening=None)
    if kind in {"deposit", "withdrawal", "dividend"}:
        values.update(shares=0., lot_id="")
    if kind == "opening":
        values.update(price=None, currency=None, fees=0., fees_currency=None,
            opening=dict(basis_status="unknown", acquisition_date=None, provenance="PRIVATE transfer",
                contribution_value=None, contribution_currency=None))
    return values | changes


def request(db, d, tid, replace=None, **changes):
    view = service.review_correction(db, d.owner, d.portfolio, tid)
    assert view["status"] == "ready", view
    return service.CorrectionRequest(**(dict(effect_version=view["effect_version"],
        source_fingerprint=view["source_fingerprint"], reason="PRIVATE recorded mistake",
        intent="void_recorded_mistake" if replace is None else "amend_recorded_mistake",
        replacement=replace) | changes))


def apply(db, d, tid, operation="correct", req=None, replace=None):
    return service.correct_operation(db, d.owner, d.portfolio, tid, operation_id=operation,
        actor="synthetic-test", request=req or request(db, d, tid, replace))


def settings(db, d):
    return dict(db.execute(select(Account.__table__).where(Account.id == d.portfolio)).mappings().one())


def opening_args(known=False):
    return dict(type="opening", lot_id="original-opening", price=0 if known else None,
        currency="USD" if known else None, fees=0, fees_currency=None,
        opening=dict(basis_status="known" if known else "unknown", provenance="PRIVATE original evidence",
            acquisition_date="2026-01-01" if known else None))


@pytest.mark.parametrize("kind", ["buy", "sell", "deposit", "withdrawal", "dividend", "opening"])
def test_void_restores_exact_native_before_state_without_settings_or_inverse_events(correction_data, kind):
    d = correction_data
    with d.sessions.begin() as db:
        record(db, d, shares=3, lot_id="base")
        before = effects.snapshot_source(db, d.owner, d.portfolio)
        account_before = settings(db, d)
        changes = dict(type=kind)
        if kind == "opening": changes.update(opening_args())
        elif kind in {"deposit", "withdrawal", "dividend"}: changes.update(shares=0)
        tx = record(db, d, **changes)
        original_capture = effects.load_effect(db, d.owner, d.portfolio, tx.id)
        result = apply(db, d, tx.id)
        assert result["result_code"] == "updated" and result["action"] == "void"
        assert result["target_id"] not in {d.portfolio, tx.id}
        assert result["original_transaction_id"] == tx.id and result["replacement_transaction_id"] is None
        assert result["resource_revision"] == 1 and not result["replayed"]
        assert "persistence" not in result and "source_fingerprint" not in result and "actor" not in result
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before
        assert settings(db, d) == account_before and db.get(Transaction, tx.id) is None
        assert effects.load_effect(db, d.owner, d.portfolio, tx.id) == original_capture
        assert db.query(Correction).filter_by(user_id=d.owner).count() == 1


def test_merged_buy_restores_stored_float_notes_dates_and_uuid_without_subtraction(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        first = record(db, d, shares=1, price=.1, lot_id="weighted")
        hid = effects.load_effect(db, d.owner, d.portfolio, first.id)["payload"]["holdings"][0]["holding_id"]
        lot = db.get(Holding, hid)
        lot.notes = "PRIVATE exact preimage"; lot.purchase_date = "legacy unknown"; db.flush()
        before = effects.snapshot_source(db, d.owner, d.portfolio)
        second = record(db, d, shares=2, price=.2, lot_id="weighted")
        assert db.get(Holding, hid).cost_basis_per_share != .1
        result = apply(db, d, second.id)
        assert result["restored_holding_ids"] == [hid] and result["removed_holding_ids"] == []
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before


def test_multilot_sale_resurrects_exhausted_identity_and_exact_partial_row(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        ids = []
        for index, qty in enumerate([1.25, 2.5, 4]):
            tx = record(db, d, shares=qty, price=.1 + index, lot_id=f"lot-{index}")
            hid = effects.load_effect(db, d.owner, d.portfolio, tx.id)["payload"]["holdings"][0]["holding_id"]
            ids.append(hid)
            row = db.get(Holding, hid); row.created_at = datetime(2026, 1, index + 1); row.notes = f"PRIVATE {index}"
        db.flush(); before = effects.snapshot_source(db, d.owner, d.portfolio)
        sale = record(db, d, type="sell", shares=3, date="2026-01-10", fees_currency="JPY")
        assert db.get(Holding, ids[0]) is None and db.get(Holding, ids[1]).shares == .75
        result = apply(db, d, sale.id)
        assert set(result["restored_holding_ids"]) == set(ids[:2])
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before


@pytest.mark.parametrize("kind", ["buy", "sell", "deposit", "withdrawal", "dividend", "opening"])
def test_amend_uses_fresh_server_transaction_and_shared_capture_with_explicit_units(correction_data, kind):
    d = correction_data
    with d.sessions.begin() as db:
        record(db, d, shares=3, price=10, lot_id="base")
        original = record(db, d, type="deposit", symbol="CASH", shares=0, price=10)
        old = effects.load_effect(db, d.owner, d.portfolio, original.id)
        changes = replacement(kind)
        if kind == "sell": changes["lot_id"] = "base"
        outcome = apply(db, d, original.id, replace=changes)
        rid = outcome["replacement_transaction_id"]
        assert rid not in {original.id, outcome["target_id"], d.portfolio}
        assert outcome["result_code"] == "updated" and outcome["action"] == "amend" and outcome["replacement_effect_version"] == 1
        assert db.get(Transaction, original.id) is None
        tx = db.get(Transaction, rid)
        assert tx.type == kind and tx.price == changes["price"] and tx.currency == changes["currency"]
        assert tx.fees_currency == changes["fees_currency"] and tx.notes == "PRIVATE replacement"
        captured = effects.load_effect(db, d.owner, d.portfolio, rid)
        assert captured["status"] == "captured" and captured["before_fingerprint"] == old["before_fingerprint"]
        assert effects.load_effect(db, d.owner, d.portfolio, original.id) == old
        assert db.query(Transaction).filter_by(portfolio_id=d.portfolio).count() == 2
        # Replacement itself has a normal reversible capture; this void does not
        # resurrect the mistaken original or repoint its independent references.
        apply(db, d, rid, operation="void-replacement")
        assert db.query(Transaction).filter_by(portfolio_id=d.portfolio).count() == 1
        assert db.get(Transaction, original.id) is None


@pytest.mark.parametrize("known", [False, True])
def test_opening_unknown_and_known_zero_basis_exactly_restored(correction_data, known):
    d = correction_data
    with d.sessions.begin() as db:
        before = effects.snapshot_source(db, d.owner, d.portfolio)
        tx = record(db, d, **opening_args(known))
        capture = effects.load_effect(db, d.owner, d.portfolio, tx.id)
        assert capture["payload"]["transaction"]["price"] == (0 if known else None)
        apply(db, d, tx.id)
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before


@pytest.mark.parametrize("change", ["later_buy", "later_cash", "holding_note", "ledger_note", "unit", "opening_repair", "direct_holding"])
def test_later_source_or_dependency_blocks_without_clobbering_changes(correction_data, change):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d, shares=2)
        req = request(db, d, tx.id)
        if change == "later_buy": record(db, d, date="2026-01-01")
        elif change == "later_cash": record(db, d, type="deposit", shares=0, price=10)
        elif change == "holding_note": db.query(Holding).filter_by(portfolio_id=d.portfolio).one().notes = "Later direct note"
        elif change == "ledger_note": tx.notes = "Later rationale"
        elif change == "unit": tx.currency = "EUR"
        elif change == "opening_repair": tx.operation_data = {**tx.operation_data, "repair": {"revision": 1}}
        else: db.add(Holding(portfolio_id=d.portfolio, symbol="OTHER", shares=1))
        db.flush(); before = effects.snapshot_source(db, d.owner, d.portfolio)
        view = service.review_correction(db, d.owner, d.portfolio, tx.id)
        assert view["status"] == "unavailable" and view["issues"] == ["source_changed_or_dependent_history"]
        with pytest.raises(service.CorrectionError): apply(db, d, tx.id, req=req)
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before
        assert db.query(Correction).filter_by(user_id=d.owner).count() == 0


@pytest.mark.parametrize("field,value", [("revision", 2), ("currency", "EUR"), ("description", "Later mandate"),
    ("benchmark_symbol", "SPY"), ("opening_cash_recorded_currency", "EUR"), ("starting_cash", 100.)])
def test_review_binds_settings_and_origin_but_fresh_review_does_not_restore_them(correction_data, field, value):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d); req = request(db, d, tx.id)
        db.execute(update(Account).where(Account.id == d.portfolio).values(**{field: value}))
        before = settings(db, d)
        with pytest.raises(service.CorrectionError, match="correction_source_changed"):
            apply(db, d, tx.id, req=req)
        assert settings(db, d) == before
        apply(db, d, tx.id, operation="fresh")
        assert settings(db, d) == before


def test_missing_foreign_old_and_unavailable_evidence_are_distinct_and_private(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d)
        ready = service.review_correction(db, d.owner, d.portfolio, tx.id)
        assert set(ready) == {"status", "portfolio_id", "transaction_id", "effect_version", "event_type",
            "restored_holdings_count", "removed_holdings_count", "source_fingerprint", "issues"}
        assert "PRIVATE" not in json.dumps(ready)
        for owner, pid, tid in [(d.other, d.portfolio, tx.id), (d.owner, d.foreign, tx.id), (d.owner, d.portfolio, str(uuid4()))]:
            with pytest.raises(service.CorrectionError) as error: service.review_correction(db, owner, pid, tid)
            assert error.value.status == 404
        effect = db.get(Effect, tx.id); db.delete(effect); db.flush()
        assert service.review_correction(db, d.owner, d.portfolio, tx.id)["issues"] == ["effect_missing"]
        db.add(Effect(transaction_id=tx.id, user_id=d.owner, portfolio_id=d.portfolio, version=1,
            status="source_exceeds_bounds", recorded_at=datetime(2026, 1, 1)))
        db.flush()
        assert service.review_correction(db, d.owner, d.portfolio, tx.id)["issues"] == ["source_exceeds_bounds"]


def test_corrupt_preimage_cannot_be_applied_even_with_matching_post_fingerprint(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        record(db, d, shares=2, lot_id="base")
        tx = record(db, d, shares=1, lot_id="base")
        req = request(db, d, tx.id)
        row = db.get(Effect, tx.id); body = json.loads(row.payload_json)
        body["holdings"][0]["before"]["shares"] = 999.
        row.payload_json = json.dumps(body); db.flush()
        before = effects.snapshot_source(db, d.owner, d.portfolio)
        assert service.review_correction(db, d.owner, d.portfolio, tx.id)["issues"] == ["effect_invalid"]
        with pytest.raises(service.CorrectionError): apply(db, d, tx.id, req=req)
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before


def test_resurrected_id_in_foreign_account_is_blocked_without_foreign_read(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d, shares=1)
        hid = effects.load_effect(db, d.owner, d.portfolio, tx.id)["payload"]["holdings"][0]["holding_id"]
        sale = record(db, d, type="sell", shares=1)
        db.add(Holding(id=hid, portfolio_id=d.foreign, symbol="FOREIGN", shares=9)); db.flush()
        assert service.review_correction(db, d.owner, d.portfolio, sale.id)["issues"] == ["holding_identity_conflict"]
        assert db.get(Holding, hid).shares == 9 and db.get(Transaction, sale.id) is not None


def test_invalid_replacement_rolls_back_even_when_caller_catches_error_and_commits(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d)
        before = effects.snapshot_source(db, d.owner, d.portfolio)
        with pytest.raises(PortfolioOperationError):
            apply(db, d, tx.id, replace=replacement("sell", shares=100.))
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before
        assert db.query(Correction).filter_by(user_id=d.owner).count() == 0
    with d.sessions() as db:
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before


def test_outcome_persistence_failure_rolls_back_sources_effects_and_chunks(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d)
        db.add(chunk(d.owner, "transaction", tx.id)); db.flush()
        before = effects.snapshot_source(db, d.owner, d.portfolio)
    def fail(*args): raise RuntimeError("Synthetic outcome storage failure")
    event.listen(Correction, "before_insert", fail)
    try:
        with d.sessions.begin() as db:
            with pytest.raises(RuntimeError, match="Synthetic outcome"):
                apply(db, d, tx.id, replace=replacement())
    finally: event.remove(Correction, "before_insert", fail)
    with d.sessions() as db:
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before
        assert db.query(Effect).filter_by(user_id=d.owner).count() == 1
        assert db.query(Correction).filter_by(user_id=d.owner).count() == 0
        assert db.query(Chunk).filter_by(user_id=d.owner, source="transaction").count() == 1


def test_replay_and_original_recovery_survive_changes_deletion_without_reinvalidating(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d); req = request(db, d, tx.id, replacement())
        result = apply(db, d, tx.id, req=req)
        record(db, d, type="deposit", shares=0, price=10)
        db.add(chunk(d.owner, "portfolio", d.portfolio)); db.flush()
        before = effects.snapshot_source(db, d.owner, d.portfolio)
        assert apply(db, d, tx.id, req=req) == result | {"replayed": True}
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before
        assert db.query(Chunk).filter_by(user_id=d.owner, source="portfolio").count() == 1
        assert service.correction_operation_get(db, d.other, "correct") is None
        with pytest.raises(service.CorrectionError, match="correction_identity_conflict"):
            apply(db, d, tx.id, req=req.model_copy(update={"reason": "Different reason"}))
        delete_account(db, d.owner, d.portfolio)
    with d.sessions.begin() as db:
        assert apply(db, d, tx.id, req=req) == result | {"replayed": True}
        assert service.correction_operation_get(db, d.owner, "correct") == result | {"replayed": True}
        assert db.get(Account, d.portfolio) is None and db.get(Transaction, tx.id) is None
        # Reused account UUID with a different owner never inherits delivery rights.
        db.add(Account(id=d.portfolio, user_id=d.other, name="Foreign reuse")); db.flush()
        with pytest.raises(service.CorrectionError): service.correction_operation_get(db, d.owner, "correct")


def test_original_submission_cannot_recreate_corrected_source(correction_data):
    d = correction_data; submitted = payload()
    with d.sessions.begin() as db:
        tx = record(db, d, request=submitted)
        apply(db, d, tx.id)
        with pytest.raises(PortfolioOperationError): record(db, d, request=submitted)
        assert db.query(Transaction).filter_by(portfolio_id=d.portfolio).count() == 0


def test_void_invalidates_changed_derived_sources_only_and_preserves_independent_references(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        original = record(db, d)
        hid = effects.load_effect(db, d.owner, d.portfolio, original.id)["payload"]["holdings"][0]["holding_id"]
        db.add_all([chunk(d.owner, "portfolio", d.portfolio), chunk(d.owner, "holding", hid),
            chunk(d.owner, "transaction", original.id, legacy=True), chunk(d.other, "transaction", original.id),
            chunk(d.owner, "note", original.id), chunk(d.owner, "journal", original.id),
            chunk(d.owner, "holding", str(uuid4()))]); db.flush()
        independent = db.execute(select(Chunk.__table__).where(Chunk.source.in_(["note", "journal"]))).all()
        apply(db, d, original.id)
        assert db.execute(select(Chunk.__table__).where(Chunk.source.in_(["note", "journal"]))).all() == independent
        assert db.query(Chunk).filter_by(user_id=d.other).count() == 1
        assert db.query(Chunk).filter_by(user_id=d.owner, source="holding").count() == 1
        assert db.query(Chunk).filter_by(user_id=d.owner, source="transaction").count() == 0


@pytest.mark.parametrize("same_id", [True, False])
def test_concurrent_exact_replay_or_competing_corrections_serialize(correction_data, same_id):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d); req = request(db, d, tx.id)
    barrier = Barrier(2)
    def run(index):
        barrier.wait()
        with d.sessions.begin() as db:
            try: return apply(db, d, tx.id, operation="correct" if same_id else f"correct-{index}", req=req)
            except service.CorrectionError as error: return error.code
    with ThreadPoolExecutor(max_workers=2) as pool: results = list(pool.map(run, range(2)))
    with d.sessions() as db:
        assert db.query(Correction).filter_by(user_id=d.owner).count() == 1
        assert db.get(Transaction, tx.id) is None
    if same_id:
        assert results[0]["target_id"] == results[1]["target_id"]
        assert sorted(row["replayed"] for row in results) == [False, True]
    else:
        assert sum(isinstance(row, dict) for row in results) == 1


@pytest.mark.parametrize("changes", [{"reason": "  "}, {"effect_version": 2}, {"replacement": replacement()},
    {"intent": "amend_recorded_mistake"}, {"source_fingerprint": "invalid"}, {"extra": "forbidden"}])
def test_closed_request_rejects_ambiguous_intent_and_missing_guards(changes):
    with pytest.raises(ValidationError):
        service.CorrectionRequest(**(dict(effect_version=1, source_fingerprint="0" * 64,
            reason="Synthetic reason", intent="void_recorded_mistake", replacement=None) | changes))


@pytest.mark.parametrize("changes", [{"operation_id": str(uuid4())}, {"currency": "GBp"}, {"shares": True},
    {"price": float("inf")}, {"date": "2026-01-03T10:00:00Z"}, {"extra": 1}])
def test_replacement_is_explicit_closed_finite_and_cannot_supply_identity(changes):
    with pytest.raises(ValidationError): service.ReplacementOperation(**replacement(**changes))


def test_replacement_cannot_omit_recorded_fields_or_guess_unknown_basis():
    missing = replacement(); missing.pop("fees_currency")
    with pytest.raises(ValidationError): service.ReplacementOperation(**missing)
    with pytest.raises(ValidationError): service.ReplacementOperation(**replacement("opening", price=0.))


def test_cash_origin_evidence_change_invalidates_review_even_without_settings_revision(correction_data):
    from backend.services import portfolio_cash_recovery as recovery
    from datetime import date
    d = correction_data
    with d.sessions.begin() as db:
        view = recovery.review_recovery(db, d.owner, d.portfolio)
        recovery.recover_opening_cash(db, d.owner, d.portfolio, operation_id="origin-one", actor="test",
            request=recovery.RecoveryRequest(expected_revision=0, source_fingerprint=view["source_fingerprint"],
                currency="EUR", boundary_date=date(2026, 1, 1), provenance="Synthetic old evidence", reason="Synthetic reason"))
        tx = record(db, d); req = request(db, d, tx.id)
        account_before = settings(db, d)
        view = recovery.review_recovery(db, d.owner, d.portfolio)
        recovery.recover_opening_cash(db, d.owner, d.portfolio, operation_id="origin-two", actor="test",
            request=recovery.RecoveryRequest(expected_revision=1, source_fingerprint=view["source_fingerprint"],
                currency="USD", boundary_date=date(2026, 1, 2), provenance="Synthetic new evidence", reason="Synthetic reason"))
        assert settings(db, d)["revision"] == account_before["revision"]
        origin_after = db.execute(select(Recovery.__table__).where(Recovery.user_id == d.owner)).all()
        with pytest.raises(service.CorrectionError, match="correction_source_changed"):
            apply(db, d, tx.id, req=req)
        apply(db, d, tx.id, operation="fresh")
        assert db.execute(select(Recovery.__table__).where(Recovery.user_id == d.owner)).all() == origin_after


def test_replacement_without_complete_capture_is_rolled_back_at_frozen_source_bound(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        db.add_all([Holding(portfolio_id=d.portfolio, symbol=f"SYNTH-{i}", shares=1, lot_id=str(i)) for i in range(100)])
        db.flush()
        tx = record(db, d, type="deposit", symbol="CASH", shares=0, price=10)
        before = effects.snapshot_source(db, d.owner, d.portfolio)
        with pytest.raises(service.CorrectionError, match="replacement_effect_unavailable"):
            apply(db, d, tx.id, replace=replacement())
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before
        assert db.query(Effect).filter_by(user_id=d.owner).count() == 1
        assert db.query(Correction).filter_by(user_id=d.owner).count() == 0


def test_outer_receipt_failure_also_rolls_back_successful_correction(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d); before = effects.snapshot_source(db, d.owner, d.portfolio)
    with pytest.raises(RuntimeError, match="Synthetic receipt failure"):
        with d.sessions.begin() as db:
            result = apply(db, d, tx.id, replace=replacement())
            assert result["result_code"] == "updated" and result["action"] == "amend"
            raise RuntimeError("Synthetic receipt failure")
    with d.sessions() as db:
        assert effects.snapshot_source(db, d.owner, d.portfolio) == before
        assert db.query(Correction).filter_by(user_id=d.owner).count() == 0
        assert db.query(Effect).filter_by(user_id=d.owner).count() == 1


def test_original_mcp_receipt_replay_survives_correction_without_recreating_source(operations):
    m = operations; d = m.data
    if d.engine.dialect.name == "sqlite":
        for model in (Correction, Recovery): model.__table__.create(d.engine, checkfirst=True)
    original = m.record()
    tid = str(original.operation.transaction_id)
    with d.sessions.begin() as db:
        result = apply(db, d, tid)
    replay = m.record()
    assert replay.receipt.replayed
    assert replay.receipt.target_id == original.receipt.target_id
    assert replay.receipt.committed_at == original.receipt.committed_at
    assert replay.operation == original.operation
    recovered = m.service.lookup(m.token, "buy")
    assert recovered.operation == original.operation
    with d.sessions() as db:
        assert db.get(Transaction, tid) is None
        assert db.query(Holding).filter_by(portfolio_id=d.portfolio).count() == 0
        assert service.correction_operation_get(db, d.owner, "correct")["target_id"] == result["target_id"]


def test_current_source_and_account_bounds_return_unavailable_without_mutation(correction_data, monkeypatch):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d)
        monkeypatch.setattr(effects, "MAX_HOLDINGS", 0)
        # Captured evidence itself now exceeds this test's lowered bound.
        assert service.review_correction(db, d.owner, d.portfolio, tx.id)["status"] == "unavailable"
        monkeypatch.undo()
        db.execute(update(Account).where(Account.id == d.portfolio).values(description="x" * 20001))
        assert service.review_correction(db, d.owner, d.portfolio, tx.id)["issues"] == ["account_source_unavailable"]
        assert db.get(Transaction, tx.id) is not None
        assert db.query(Correction).filter_by(user_id=d.owner).count() == 0


@pytest.mark.parametrize("kind", ["payload", "version", "action", "fingerprint"])
def test_retained_outcome_reader_rejects_malformed_audit(correction_data, kind):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d); result = apply(db, d, tx.id)
        row = db.get(Correction, result["target_id"])
        if kind == "payload": row.payload_json = "[]"
        elif kind == "version": row.version = 2
        elif kind == "action": row.action = "invalid"
        else: row.after_fingerprint = "invalid"
        db.flush()
        with pytest.raises(service.CorrectionError, match="correction_outcome_invalid"):
            service.correction_operation_get(db, d.owner, "correct")


def test_independent_note_journal_and_saved_evidence_never_retarget_to_replacement(correction_data):
    from backend.models import NoteORM, JournalEntry, BrainMemoORM
    d = correction_data
    if d.engine.dialect.name == "sqlite":
        for model in (NoteORM, JournalEntry, BrainMemoORM): model.__table__.create(d.engine, checkfirst=True)
    with d.sessions.begin() as db:
        tx = record(db, d)
        hid = effects.load_effect(db, d.owner, d.portfolio, tx.id)["payload"]["holdings"][0]["holding_id"]
        db.add_all([NoteORM(user_id=d.owner, context="financial", ref_id=hid, symbol="SYNTH", body="PRIVATE original position thesis"),
            NoteORM(user_id=d.owner, context="financial", ref_id=tx.id, symbol="SYNTH", body="PRIVATE original operation rationale"),
            JournalEntry(user_id=d.owner, symbol="SYNTH", direction="LONG", entry_date=datetime(2026, 1, 1),
                entry_price=100, quantity=1, notes="PRIVATE independent journal", monetary_currency="USD"),
            BrainMemoORM(user_id=d.owner, question="Synthetic prior research", answer="PRIVATE immutable snapshot",
                generated_at=datetime(2026, 1, 1), citations=[{"source": "holding", "ref_id": hid}, {"source": "transaction", "ref_id": tx.id}])])
        db.flush()
        models = [NoteORM, JournalEntry, BrainMemoORM]
        before = [db.execute(select(m.__table__).where(m.user_id == d.owner)).all() for m in models]
        result = apply(db, d, tx.id, replace=replacement())
        assert result["replacement_transaction_id"] != tx.id
        assert [db.execute(select(m.__table__).where(m.user_id == d.owner)).all() for m in models] == before
        assert db.get(Holding, hid) is None and db.get(Transaction, tx.id) is None
        assert result["reference_disposition"] == "original_references_preserved_not_retargeted_no_journal_sync"
    # Journal deliberately has no owner FK; dispose this test's own fixture rows.
    with d.sessions.begin() as db:
        db.execute(delete(JournalEntry).where(JournalEntry.user_id == d.owner))


def test_correction_serializes_with_new_record_without_overwriting_the_new_event(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d); req = request(db, d, tx.id)
    barrier = Barrier(2)
    def correct():
        barrier.wait()
        with d.sessions.begin() as db:
            try: return apply(db, d, tx.id, req=req)
            except service.CorrectionError: return None
    def append():
        barrier.wait()
        with d.sessions.begin() as db:
            return record(db, d, type="deposit", symbol="CASH", shares=0, price=7).id
    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = pool.submit(correct), pool.submit(append)
        outcome, added = a.result(), b.result()
    with d.sessions() as db:
        assert db.get(Transaction, added).price == 7
        assert (db.get(Transaction, tx.id) is None) == (outcome is not None)
        assert db.query(Transaction).filter_by(portfolio_id=d.portfolio).count() == (1 if outcome else 2)


def test_correction_serializes_with_account_deletion_retaining_only_committed_outcome(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d); req = request(db, d, tx.id)
    barrier = Barrier(2)
    def correct():
        barrier.wait()
        with d.sessions.begin() as db:
            try: return apply(db, d, tx.id, req=req)
            except service.CorrectionError: return None
    def remove():
        barrier.wait()
        with d.sessions.begin() as db: delete_account(db, d.owner, d.portfolio)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = pool.submit(correct), pool.submit(remove)
        outcome = a.result(); b.result()
    with d.sessions() as db:
        assert db.get(Account, d.portfolio) is None
        assert db.get(Transaction, tx.id) is None
        assert effects.load_effect(db, d.owner, d.portfolio, tx.id)["status"] == "captured"
        recovered = service.correction_operation_get(db, d.owner, "correct")
        assert recovered == (outcome | {"replayed": True} if outcome else None)
