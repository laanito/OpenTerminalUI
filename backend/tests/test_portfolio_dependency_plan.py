"""Private original-transition inspection; no live source or replay writes."""
from dataclasses import asdict
from datetime import datetime
import json
from uuid import UUID, uuid4

import pytest
from sqlalchemy import event, select, update

from backend.models import (PortfolioORM as Account, PortfolioHoldingORM as Holding,
    PortfolioTransactionORM as Transaction, PortfolioOperationEffect as Effect,
    PortfolioCorrection as Correction, PortfolioCashRecovery as Recovery, BrainChunkORM as Chunk)
from backend.services import portfolio_dependency_plan as planner, portfolio_operation_effects as effects
from backend.services import portfolio_corrections as corrections
from backend.services.portfolio_accounts import PortfolioAccountError
from backend.tests.test_portfolio_corrections import (correction_data, effect_data, account_data, data,
    record, apply, replacement, opening_args)  # noqa: F401


def inspect(db, d, tid):
    return planner.inspect_captured_suffix(db, d.owner, d.portfolio, tid)


def state(db):
    return [db.execute(select(model.__table__).order_by(list(model.__table__.primary_key)[0])).all()
        for model in (Account, Holding, Transaction, Effect, Correction, Recovery, Chunk)]


def unavailable(value, issue):
    assert value.status == "unavailable" and value.issues == (issue,)
    assert value.transaction_ids == value.event_types == ()
    assert value.later_captured_operations is value.unchanged_prefix_transactions is value.affected_holdings is None
    assert value.ordering is value.inspection_fingerprint is None
    assert not value.application_supported


def test_backdated_reverse_uuid_suffix_is_causal_read_only_and_narrative_free(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        a = record(db, d, operation_id=UUID(int=900), date="2026-01-10", notes="PRIVATE original thesis")
        b = record(db, d, operation_id=UUID(int=1), type="deposit", symbol="CASH", shares=0, price=7, date="2026-01-01")
        before = state(db)
        result = inspect(db, d, a.id)
        assert result.status == "inspected" and result.issues == ()
        assert result.transaction_ids == (a.id, b.id) and result.event_types == ("buy", "deposit")
        assert result.later_captured_operations == 1 and result.unchanged_prefix_transactions == 0
        assert result.affected_holdings == 1 and not result.application_supported
        assert result == inspect(db, d, a.id)
        assert "PRIVATE" not in json.dumps(asdict(result))
        assert state(db) == before
        # Structural inspection never broadens the accepted frontier writer.
        assert corrections.review_correction(db, d.owner, d.portfolio, a.id)["status"] == "unavailable"


def test_frontier_inspection_guard_is_not_a_correction_approval(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        a = record(db, d); result = inspect(db, d, a.id)
        view = corrections.review_correction(db, d.owner, d.portfolio, a.id)
        assert result.status == "inspected" and result.transaction_ids == (a.id,)
        assert result.inspection_fingerprint != view["source_fingerprint"]
        before = state(db)
        req = corrections.CorrectionRequest(effect_version=1, source_fingerprint=result.inspection_fingerprint,
            reason="Synthetic misuse probe", intent="void_recorded_mistake", replacement=None)
        with pytest.raises(corrections.CorrectionError, match="correction_source_changed"):
            apply(db, d, a.id, req=req)
        assert state(db) == before


def test_merges_and_partial_exhausting_sales_reverse_exact_original_transitions(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        prefix = record(db, d, shares=1, lot_id="prefix", price=.1)
        a = record(db, d, shares=2, lot_id="merge", price=.2)
        b = record(db, d, shares=1, lot_id="merge", price=.3)
        sale = record(db, d, type="sell", shares=2, date="2026-01-03", fees_currency="JPY")
        before = state(db)
        value = inspect(db, d, a.id)
        assert value.status == "inspected" and value.transaction_ids == (a.id, b.id, sale.id)
        assert value.unchanged_prefix_transactions == 1 and value.affected_holdings == 2
        assert state(db) == before and db.get(Transaction, prefix.id) is not None


@pytest.mark.parametrize("kind", ["buy", "sell", "deposit", "withdrawal", "dividend", "opening"])
def test_all_six_captured_events_and_opening_evidence_are_inspectable(correction_data, kind):
    d = correction_data
    with d.sessions.begin() as db:
        record(db, d, shares=3)
        changes = dict(type=kind)
        if kind == "opening": changes.update(opening_args())
        elif kind in {"deposit", "withdrawal", "dividend"}: changes["shares"] = 0
        tx = record(db, d, **changes)
        before = state(db)
        result = inspect(db, d, tx.id)
        assert result.status == "inspected" and result.event_types == (kind,)
        assert state(db) == before


@pytest.mark.parametrize("amend", [False, True])
def test_corrected_inactive_branches_are_excluded_from_the_active_chain(correction_data, amend):
    d = correction_data
    with d.sessions.begin() as db:
        a = record(db, d)
        b = record(db, d, type="deposit", symbol="CASH", shares=0, price=7)
        outcome = apply(db, d, b.id, replace=replacement() if amend else None)
        expected = (a.id, outcome["replacement_transaction_id"]) if amend else (a.id,)
        assert inspect(db, d, a.id).transaction_ids == expected
        with pytest.raises(PortfolioAccountError) as error: inspect(db, d, b.id)
        assert error.value.status == 404
        assert db.get(Effect, b.id) is not None


def test_inactive_and_foreign_capture_bodies_are_never_candidates(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d); source = effects.snapshot_source(db, d.owner, d.portfolio)
        for owner, pid in [(d.owner, d.portfolio), (d.other, d.foreign)]:
            db.add(Effect(transaction_id=str(uuid4()), user_id=owner, portfolio_id=pid, version=1,
                status="captured", before_fingerprint="0" * 64, after_fingerprint=source.fingerprint,
                payload_json="PRIVATE invalid body" * 100000, recorded_at=datetime(2026, 1, 1)))
        db.flush()
        assert inspect(db, d, tx.id).status == "inspected"


def test_missing_or_foreign_targets_do_not_read_financial_sources(correction_data, monkeypatch):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d)
        def forbidden(*args): raise AssertionError("Must not read financial bodies for foreign/missing identity")
        monkeypatch.setattr(effects, "snapshot_source", forbidden)
        for owner, pid, tid in [(d.other, d.portfolio, tx.id), (d.owner, d.foreign, tx.id),
                (d.owner, d.portfolio, str(uuid4()))]:
            with pytest.raises(PortfolioAccountError) as error:
                planner.inspect_captured_suffix(db, owner, pid, tid)
            assert error.value.status == 404


@pytest.mark.parametrize("count", [1, 20, 21])
def test_suffix_step_bound_is_complete_or_unavailable_never_truncated(correction_data, count):
    d = correction_data
    with d.sessions.begin() as db:
        rows = [record(db, d, type="deposit", shares=0, price=1) for _ in range(count)]
        result = inspect(db, d, rows[0].id)
        if count <= 20:
            assert result.transaction_ids == tuple(row.id for row in rows)
        else: unavailable(result, "suffix_exceeds_bounds")


@pytest.mark.parametrize("bound", ["characters", "bytes", "holdings"])
def test_aggregate_capture_bounds_do_not_return_a_partial_plan(correction_data, monkeypatch, bound):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d)
        constant = {"characters": "MAX_SUFFIX_CHARACTERS", "bytes": "MAX_SUFFIX_BYTES", "holdings": "MAX_SUFFIX_HOLDINGS"}[bound]
        monkeypatch.setattr(planner, constant, 0)
        if bound == "characters":
            def forbidden(*args): raise AssertionError("Capture body loaded before header budget check")
            monkeypatch.setattr(effects, "load_effect", forbidden)
        before = state(db)
        unavailable(inspect(db, d, tx.id), "suffix_exceeds_bounds")
        assert state(db) == before


@pytest.mark.parametrize("change", ["holding", "transaction", "later_uncaptured", "unit", "opening_metadata"])
def test_uncaptured_edit_or_source_breaks_proof_instead_of_guessing_history(correction_data, change):
    d = correction_data
    with d.sessions.begin() as db:
        a = record(db, d)
        if change == "holding": db.query(Holding).filter_by(portfolio_id=d.portfolio).one().notes = "PRIVATE changed outside writer"
        elif change == "transaction": a.notes = "PRIVATE changed rationale"
        elif change == "unit": a.currency = "EUR"
        elif change == "opening_metadata": a.operation_data = {**a.operation_data, "repair": {"revision": 1}}
        else: db.add(Transaction(portfolio_id=d.portfolio, symbol="CASH", type="deposit", shares=0, price=1, date="2026-01-01"))
        db.flush()
        record(db, d, type="deposit", shares=0, price=2)
        before = state(db)
        unavailable(inspect(db, d, a.id), "capture_chain_gap")
        assert state(db) == before


def test_missing_and_explicitly_unavailable_target_capture_are_not_empty_preimages(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d)
        row = db.get(Effect, tx.id); db.delete(row); db.flush()
        unavailable(inspect(db, d, tx.id), "effect_missing")
        db.add(Effect(transaction_id=tx.id, user_id=d.owner, portfolio_id=d.portfolio, version=1,
            status="source_exceeds_bounds", recorded_at=datetime(2026, 1, 1)))
        db.flush()
        unavailable(inspect(db, d, tx.id), "source_exceeds_bounds")


def test_ambiguous_active_header_is_rejected_without_selecting_by_timestamp(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        a = record(db, d); b = record(db, d)
        db.get(Effect, a.id).after_fingerprint = effects.snapshot_source(db, d.owner, d.portfolio).fingerprint
        db.flush()
        unavailable(inspect(db, d, a.id), "capture_chain_ambiguous")


def test_corrupt_preimage_cannot_pass_a_matching_post_header(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        record(db, d, lot_id="merge")
        tx = record(db, d, lot_id="merge")
        row = db.get(Effect, tx.id); body = json.loads(row.payload_json)
        body["holdings"][0]["before"]["shares"] += 999
        row.payload_json = json.dumps(body); db.flush()
        unavailable(inspect(db, d, tx.id), "effect_invalid")


def test_accounting_ties_and_holding_uuid_ties_are_reported_without_resolving_them(correction_data):
    d = correction_data; wall = datetime(2026, 1, 1)
    with d.sessions.begin() as db:
        db.add_all([Holding(portfolio_id=d.portfolio, symbol="SYNTH", shares=1, lot_id=str(i), created_at=wall) for i in range(2)])
        db.add_all([Transaction(portfolio_id=d.portfolio, symbol="CASH", type="deposit", shares=0,
            price=1, date="2026-01-01", created_at=wall) for _ in range(2)])
        db.flush(); target = record(db, d, type="deposit", shares=0, price=2)
        result = inspect(db, d, target.id)
        assert result.status == "inspected" and not result.application_supported
        assert result.ordering.accounting_tie_groups == result.ordering.holding_creation_tie_groups == 1
        assert result.ordering.invalid_transaction_labels == result.ordering.invalid_holding_labels == 0
        assert result.unchanged_prefix_transactions == 2


def test_unknown_recorded_date_is_reported_not_normalized_to_a_fake_minimum(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        db.add(Transaction(portfolio_id=d.portfolio, symbol="CASH", type="deposit", shares=0, price=1, date="unknown"))
        db.flush(); tx = record(db, d, type="deposit", shares=0, price=2)
        result = inspect(db, d, tx.id)
        assert result.status == "inspected" and result.ordering.invalid_transaction_labels == 1
        assert not result.application_supported


def test_current_metadata_changes_rotate_inspection_guard_without_native_rewrite(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d); original = inspect(db, d, tx.id)
        source = effects.snapshot_source(db, d.owner, d.portfolio)
        db.execute(update(Account).where(Account.id == d.portfolio).values(description="Changed mandate"))
        revised = inspect(db, d, tx.id)
        assert revised.inspection_fingerprint != original.inspection_fingerprint
        assert effects.snapshot_source(db, d.owner, d.portfolio) == source


def test_inspection_rejects_pending_orm_changes_before_any_autoflush(correction_data):
    d = correction_data
    with d.sessions.begin() as db: tx = record(db, d)
    statements = []
    def observe(c, cu, sql, p, co, m): statements.append(sql)
    with d.sessions() as db:
        row = db.get(Transaction, tx.id); row.notes = "PRIVATE must not be flushed"
        event.listen(d.engine, "before_cursor_execute", observe)
        try:
            with pytest.raises(ValueError, match="clean flushed Session"): inspect(db, d, tx.id)
        finally: event.remove(d.engine, "before_cursor_execute", observe)
        assert not statements
        db.rollback()
    with d.sessions() as db: assert db.get(Transaction, tx.id).notes != "PRIVATE must not be flushed"


def test_unchanged_legacy_prefix_does_not_need_invented_old_capture(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        legacy = Transaction(portfolio_id=d.portfolio, symbol="CASH", type="deposit", shares=0,
            price=9, currency=None, date="2026-01-01")
        db.add(legacy); db.flush()
        a = record(db, d); b = record(db, d, type="deposit", shares=0, price=1)
        result = inspect(db, d, a.id)
        assert result.status == "inspected" and result.transaction_ids == (a.id, b.id)
        assert result.unchanged_prefix_transactions == 1 and db.get(Effect, legacy.id) is None
        unavailable(inspect(db, d, legacy.id), "effect_missing")


def test_foreign_reuse_of_a_deleted_holding_id_is_not_overwritten_or_exposed(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d)
        hid = effects.load_effect(db, d.owner, d.portfolio, tx.id)["payload"]["holdings"][0]["holding_id"]
        sale = record(db, d, type="sell", shares=1)
        db.add(Holding(id=hid, portfolio_id=d.foreign, symbol="PRIVATE-FOREIGN", shares=99)); db.flush()
        result = inspect(db, d, tx.id)
        unavailable(result, "holding_identity_conflict")
        assert "PRIVATE-FOREIGN" not in json.dumps(asdict(result))
        assert db.get(Holding, hid).shares == 99 and db.get(Transaction, sale.id) is not None


def test_inspection_serializes_with_recording_without_partial_history(correction_data):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    d = correction_data
    with d.sessions.begin() as db: first = record(db, d).id
    barrier = Barrier(2)
    def read():
        barrier.wait()
        with d.sessions.begin() as db: return inspect(db, d, first)
    def append():
        barrier.wait()
        with d.sessions.begin() as db: return record(db, d, type="deposit", shares=0, price=1).id
    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = pool.submit(read), pool.submit(append)
        observed, later = a.result(), b.result()
    assert observed.status == "inspected" and observed.transaction_ids in {(first,), (first, later)}
    with d.sessions.begin() as db:
        assert inspect(db, d, first).transaction_ids == (first, later)
        assert db.query(Transaction).filter_by(portfolio_id=d.portfolio).count() == 2


def test_inspection_serializes_with_account_deletion_without_recreation(correction_data):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from backend.services.portfolio_accounts import delete_account
    d = correction_data
    with d.sessions.begin() as db: first = record(db, d).id
    barrier = Barrier(2)
    def read():
        barrier.wait()
        with d.sessions.begin() as db:
            try: return inspect(db, d, first)
            except PortfolioAccountError as error:
                assert error.status == 404
                return None
    def remove():
        barrier.wait()
        with d.sessions.begin() as db: delete_account(db, d.owner, d.portfolio)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = pool.submit(read), pool.submit(remove)
        observed = a.result(); b.result()
    assert observed is None or observed.transaction_ids == (first,)
    with d.sessions() as db:
        assert db.get(Account, d.portfolio) is None and db.get(Transaction, first) is None
        assert db.get(Effect, first) is not None


@pytest.mark.parametrize("known", [False, True])
def test_opening_unknown_and_known_zero_remain_distinct_without_source_projection(correction_data, known):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d, **opening_args(known))
        later = record(db, d, type="deposit", shares=0, price=1)
        before = state(db)
        result = inspect(db, d, tx.id)
        assert result.status == "inspected" and result.transaction_ids == (tx.id, later.id)
        assert state(db) == before
        captured = effects.load_effect(db, d.owner, d.portfolio, tx.id)
        assert captured["payload"]["transaction"]["price"] == (0 if known else None)


def test_source_bound_is_checked_before_capture_body_reads(correction_data, monkeypatch):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d); before = state(db)
        monkeypatch.setattr(effects, "MAX_TRANSACTIONS", 0)
        def forbidden(*args): raise AssertionError("Capture body read before complete source bounds")
        monkeypatch.setattr(effects, "load_effect", forbidden)
        unavailable(inspect(db, d, tx.id), "source_exceeds_bounds")
        assert state(db) == before


def test_clean_inspection_emits_no_dml_ddl_commit_or_research_mutation(correction_data):
    d = correction_data
    with d.sessions.begin() as db: tx = record(db, d)
    statements = []
    def observe(c, cu, sql, p, co, m): statements.append(sql.strip().split()[0].upper())
    def forbidden_commit(*args): raise AssertionError("Inspector must not commit caller transaction")
    with d.sessions.begin() as db:
        connection = db.connection()
        event.listen(d.engine, "before_cursor_execute", observe)
        event.listen(db, "before_commit", forbidden_commit)
        event.listen(connection, "commit", forbidden_commit)
        try: assert inspect(db, d, tx.id).status == "inspected"
        finally:
            event.remove(d.engine, "before_cursor_execute", observe)
            event.remove(db, "before_commit", forbidden_commit)
            event.remove(connection, "commit", forbidden_commit)
        assert not set(statements) & {"INSERT", "UPDATE", "DELETE", "CREATE", "ALTER", "DROP", "COMMIT"}
        assert not (db.new or db.dirty or db.deleted)
