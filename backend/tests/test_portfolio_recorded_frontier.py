"""Private profile 2 frontier only, using isolated SQLite / guarded migrated PostgreSQL."""
from concurrent.futures import ThreadPoolExecutor
import json
from threading import Barrier
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import delete, select

from backend.models import (PortfolioORM as Account, PortfolioOperationEffect as Effect,
    PortfolioHoldingORM as Holding, PortfolioTransactionORM as Tx, PortfolioCorrection as Correction)
from backend.services import portfolio_corrections as domain, portfolio_operation_effects as effects
from backend.services.portfolio_operations import PortfolioOperationError
from backend.tests.test_portfolio_corrections import (correction_data, effect_data, account_data, data,
    settings, replacement, record, opening_args)  # noqa: F401


@pytest.fixture
def recorded(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        db.get(Account, d.portfolio).order_profile = 2
    return d


def snapshot(db, d):
    return effects.snapshot_source(db, d.owner, d.portfolio, version=2)


def capture(db, d, tid):
    return effects.load_effect(db, d.owner, d.portfolio, tid, version=2)


def request(db, d, tid, amended=None):
    view = domain.review_recorded_correction(db, d.owner, d.portfolio, tid)
    assert view["status"] == "ready" and view["effect_version"] == 2
    assert "PRIVATE" not in json.dumps(view)
    return domain.RecordedCorrectionRequest(effect_version=2, source_fingerprint=view["source_fingerprint"],
        intent="amend_recorded_mistake" if amended else "void_recorded_mistake",
        reason="PRIVATE corrected", replacement=amended)


def apply(db, d, tid, req, op="synthetic"):
    return domain.correct_recorded_operation(db, d.owner, d.portfolio, tid, operation_id=op,
                                             actor="synthetic-actor", request=req)


@pytest.mark.parametrize("kind", ["buy", "sell", "opening", "deposit", "withdrawal", "dividend"])
@pytest.mark.parametrize("amend", [False, True])
def test_exact_restoration_and_reversible_amendment(recorded, kind, amend):
    d = recorded
    with d.sessions.begin() as db:
        record(db, d, shares=3, lot_id="base")
        prior, account = snapshot(db, d), settings(db, d)
        changes = dict(type=kind)
        if kind == "opening":
            changes.update(opening_args(known=True))
        elif kind in {"deposit", "withdrawal", "dividend"}:
            changes["shares"] = 0
        tx = record(db, d, **changes)
        old = capture(db, d, tx.id)
        proposal = replacement(kind, lot_id=tx.lot_id) if amend else None
        req = request(db, d, tx.id, proposal)
        result = apply(db, d, tx.id, req)
        assert not result["replayed"] and result["original_effect_version"] == 2
        assert result["resource_revision"] == 1
        assert result["original_transaction_id"] == tx.id and db.get(Tx, tx.id) is None
        assert capture(db, d, tx.id) == old
        if amend:
            rid = result["replacement_transaction_id"]
            assert rid != tx.id and result["replacement_effect_version"] == 2
            successor = capture(db, d, rid)
            assert successor["before_fingerprint"] == prior.fingerprint
            image = successor["payload"]["transaction"]
            assert image["original_id"] == tx.id
            assert image["original_created_at"] == old["payload"]["transaction"]["created_at"]
            assert image["created_at"] != image["original_created_at"]
            if kind in {"buy", "opening"}:
                lot = successor["payload"]["holdings"][0]["after"]
                origin = old["payload"]["holdings"][0]["after"]
                assert lot["id"] != origin["id"] == lot["original_id"]
                assert lot["original_created_at"] == origin["created_at"]
            apply(db, d, rid, request(db, d, rid), "undo-replacement")
        assert snapshot(db, d) == prior and settings(db, d) == account
        assert apply(db, d, tx.id, req) == result | {"replayed": True}
        assert domain.recorded_correction_operation_get(db, d.owner, "synthetic") == result | {"replayed": True}


def test_repeat_replacement_preserves_root_and_merged_lot(recorded):
    d = recorded
    with d.sessions.begin() as db:
        first = record(db, d, shares=2, lot_id="a")
        root = capture(db, d, first.id)["payload"]["holdings"][0]["after"]
        tid = first.id
        for seq in range(2):
            req = request(db, d, tid, replacement(lot_id="a", shares=3 + seq, currency="USD"))
            tid = apply(db, d, tid, req, f"amend-{seq}")["replacement_transaction_id"]
            image = capture(db, d, tid)["payload"]
            assert image["transaction"]["original_id"] == first.id
            assert image["holdings"][0]["after"]["original_id"] == root["id"]
        before = snapshot(db, d)
        merged = record(db, d, shares=1, lot_id="a")
        result = apply(db, d, merged.id, request(db, d, merged.id,
            replacement(lot_id="a", shares=2, currency="USD")))
        rid = result["replacement_transaction_id"]
        assert snapshot(db, d).holdings.keys() == before.holdings.keys()
        apply(db, d, rid, request(db, d, rid), "void-merge")
        assert snapshot(db, d) == before


def test_v1_api_cannot_use_recorded_requests_guards_or_results(recorded):
    d = recorded
    with d.sessions.begin() as db:
        tx = record(db, d)
        before = snapshot(db, d)
        req = request(db, d, tx.id)
        assert domain.review_correction(db, d.owner, d.portfolio, tx.id)["status"] == "unavailable"
        for value in (req, req.model_dump()):
            with pytest.raises(ValidationError):
                domain.correct_operation(db, d.owner, d.portfolio, tx.id, operation_id="v1", actor="old", request=value)
        with pytest.raises(domain.CorrectionError):
            domain.correct_operation(db, d.owner, d.portfolio, tx.id, operation_id="v1", actor="old",
                                     request=req.model_dump() | {"effect_version": 1})
        assert snapshot(db, d) == before
        apply(db, d, tx.id, req)
        with pytest.raises(domain.CorrectionError, match="correction_outcome_invalid"):
            domain.correction_operation_get(db, d.owner, "synthetic")


def test_recorded_path_cannot_correct_or_enroll_legacy(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d)
        assert domain.review_recorded_correction(db, d.owner, d.portfolio, tx.id)["status"] == "unavailable"
        assert db.get(Account, d.portfolio).order_profile is None
        assert domain.review_correction(db, d.owner, d.portfolio, tx.id)["status"] == "ready"


def test_reconciled_successor_void_restores_provenance_without_crossing_prefix(correction_data):
    from backend.models import PortfolioReconciliation
    from backend.services import portfolio_reconciliation as evidence
    from backend.tests.test_portfolio_reconciliation import synthetic

    d = correction_data
    if d.engine.dialect.name == "sqlite":
        PortfolioReconciliation.__table__.create(d.engine, checkfirst=True)
    with d.sessions.begin() as db:
        args = synthetic(db, d)
        evidence.stage_manifest(db, d.owner, **args)
        retained = evidence.recover_manifest(db, d.owner, d.portfolio, "synthetic")
        buy, sale = args["successor_ids"]
        assert domain.review_recorded_correction(db, d.owner, d.portfolio, buy)["status"] == "unavailable"
        apply(db, d, sale, request(db, d, sale), "void-sale")
        image = capture(db, d, buy)["payload"]["holdings"][0]["after"]
        assert snapshot(db, d).holdings[image["id"]] == image and image["original_id"]
        changed = apply(db, d, buy, request(db, d, buy,
            replacement(lot_id="a", shares=4, currency="USD")), "change-buy")
        rid = changed["replacement_transaction_id"]
        updated = capture(db, d, rid)["payload"]
        assert updated["transaction"]["original_id"] == args["original_ids"][0]
        assert updated["holdings"][0]["after"]["original_id"] == image["original_id"]
        apply(db, d, rid, request(db, d, rid), "void-new")
        assert snapshot(db, d) == args["recorded_prefix"]
        prefix_tid = next(iter(args["legacy_prefix"].transactions))
        for review in (domain.review_recorded_correction, domain.review_correction):
            assert review(db, d.owner, d.portfolio, prefix_tid)["status"] == "unavailable"
        assert evidence.recover_manifest(db, d.owner, d.portfolio, "synthetic") == retained


def test_replacement_sale_consumes_original_fifo_and_undo_restores_both(recorded):
    d = recorded
    with d.sessions.begin() as db:
        first = record(db, d, lot_id="a")
        second = record(db, d, shares=3, lot_id="b")
        # Replace the second row, then exercise a sale against both existing lots.
        amended = replacement(lot_id="b", shares=3, currency="USD", date="2026-01-02")
        rid = apply(db, d, second.id, request(db, d, second.id, amended))["replacement_transaction_id"]
        prior = snapshot(db, d)
        sale = record(db, d, type="sell", shares=3, date="2026-01-04")
        changed = request(db, d, sale.id, replacement("sell", lot_id="", shares=2))
        replacement_sale = apply(db, d, sale.id, changed, "change-sale")["replacement_transaction_id"]
        allocations = capture(db, d, replacement_sale)["payload"]["sale_allocations"]
        assert [row["holding_id"] for row in allocations] == [
            capture(db, d, tid)["payload"]["holdings"][0]["holding_id"] for tid in (first.id, rid)]
        assert [row["quantity"] for row in allocations] == [1, 1]
        apply(db, d, replacement_sale, request(db, d, replacement_sale), "restore-sale")
        assert snapshot(db, d) == prior


@pytest.mark.parametrize("failure", ["stale", "later", "placement", "budget", "insufficient"])
def test_failed_amendment_retains_every_source_and_no_audit(recorded, failure, monkeypatch):
    d = recorded
    with d.sessions.begin() as db:
        record(db, d, shares=2, lot_id="a")
        target = record(db, d, type="sell", lot_id="a")
        proposal = replacement("sell", lot_id="wrong" if failure == "placement" else "a",
                               shares=5 if failure == "insufficient" else 1)
        req = request(db, d, target.id, proposal)
        if failure == "stale":
            db.get(Account, d.portfolio).name = "Updated"
            db.flush()
        elif failure == "later":
            record(db, d, type="deposit", shares=0)
        elif failure == "budget":
            # The original capture fits but the longer replacement does not.
            size = len(db.get(Effect, target.id).payload_json.encode())
            monkeypatch.setattr(effects, "MAX_EFFECT_BYTES", size)
        before = snapshot(db, d)
        ids = db.scalars(select(Effect.transaction_id).where(Effect.portfolio_id == d.portfolio)).all()
        with pytest.raises((domain.CorrectionError, PortfolioOperationError)):
            apply(db, d, target.id, req)
        assert before == snapshot(db, d)
        assert set(ids) == set(db.scalars(select(Effect.transaction_id).where(Effect.portfolio_id == d.portfolio)))
        assert domain.recorded_correction_operation_get(db, d.owner, "synthetic") is None


@pytest.mark.parametrize("damage", ["reason", "restored", "original", "replacement", "missing"])
def test_recovery_rechecks_retained_outcome_and_effects(recorded, damage):
    d = recorded
    with d.sessions.begin() as db:
        tx = record(db, d, lot_id="a")
        result = apply(db, d, tx.id, request(db, d, tx.id, replacement(lot_id="a")))
        audit = db.get(Correction, result["target_id"])
        if damage == "reason":
            audit.reason = "changed"
        elif damage == "restored":
            body = json.loads(audit.payload_json)
            body["restored_holding_ids"] = [str(uuid4())]
            audit.payload_json = json.dumps(body)
        else:
            row = db.get(Effect, tx.id if damage == "original" else result["replacement_transaction_id"])
            if damage == "missing":
                db.delete(row)
            else:
                body = json.loads(row.payload_json)
                body["transaction"]["notes"] = "changed"
                row.payload_json = json.dumps(body)
        db.flush()
        with pytest.raises(domain.CorrectionError, match="correction_outcome_invalid"):
            domain.recorded_correction_operation_get(db, d.owner, "synthetic")


def test_original_outcome_survives_deletion_and_exact_retry(recorded):
    d = recorded
    with d.sessions.begin() as db:
        tx = record(db, d)
        tid = tx.id
        req = request(db, d, tid)
        result = apply(db, d, tid, req)
        db.execute(delete(Account).where(Account.id == d.portfolio))
    with d.sessions.begin() as db:
        assert apply(db, d, tid, req) == result | {"replayed": True}
        assert db.get(Account, d.portfolio) is None
        assert domain.recorded_correction_operation_get(db, d.other, "synthetic") is None
        with pytest.raises(domain.CorrectionError, match="correction_identity_conflict"):
            apply(db, d, tid, req.model_dump() | {"reason": "different"})


def test_corrupt_sale_allocations_block_review_and_stale_apply(recorded):
    d = recorded
    with d.sessions.begin() as db:
        record(db, d, lot_id="a")
        record(db, d, lot_id="b")
        sale = record(db, d, type="sell", shares=2)
        req = request(db, d, sale.id)
        prior = snapshot(db, d)
        row = db.get(Effect, sale.id)
        body = json.loads(row.payload_json)
        body["sale_allocations"].reverse()
        row.payload_json = json.dumps(body)
        db.flush()
        review = domain.review_recorded_correction(db, d.owner, d.portfolio, sale.id)
        assert review["issues"] == ["effect_invalid"] and review["source_fingerprint"] is None
        with pytest.raises(domain.CorrectionError, match="effect_invalid"):
            apply(db, d, sale.id, req)
        assert snapshot(db, d) == prior


@pytest.mark.parametrize("version", [True, 1, 2.0, "2", 3])
def test_recorded_request_requires_exact_integer_version(version):
    with pytest.raises(ValidationError):
        domain.RecordedCorrectionRequest(effect_version=version, source_fingerprint="e"*64,
            intent="void_recorded_mistake", reason="mistake", replacement=None)


def test_uncovered_replacement_sale_rolls_back_even_within_writer_dust_threshold(recorded):
    d = recorded
    with d.sessions.begin() as db:
        record(db, d, lot_id="a", shares=1)
        tx = record(db, d, type="sell", lot_id="a")
        prior = snapshot(db, d)
        req = request(db, d, tx.id, replacement("sell", lot_id="a", shares=1 + 5e-10))
        with pytest.raises(PortfolioOperationError, match="allocation unavailable"):
            apply(db, d, tx.id, req)
        assert snapshot(db, d) == prior
        assert domain.recorded_correction_operation_get(db, d.owner, "synthetic") is None


def test_new_recorded_sale_cannot_create_an_unreviewable_shortfall(recorded):
    d = recorded
    with d.sessions.begin() as db:
        record(db, d, lot_id="a", shares=1)
        prior = snapshot(db, d)
        with pytest.raises(PortfolioOperationError, match="allocation unavailable"):
            record(db, d, type="sell", lot_id="a", shares=1 + 5e-10)
        assert snapshot(db, d) == prior


def test_concurrent_recorded_amendment_has_one_successor(recorded):
    d = recorded
    with d.sessions.begin() as db:
        tid = record(db, d, lot_id="a").id
        req = request(db, d, tid, replacement(lot_id="a"))
    barrier = Barrier(2)

    def amend():
        barrier.wait(timeout=10)
        with d.sessions.begin() as db:
            return apply(db, d, tid, req)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(amend) for _ in range(2)]
        first, second = sorted((f.result() for f in futures), key=lambda item: item["replayed"])
    assert not first["replayed"] and second == first | {"replayed": True}
    with d.sessions() as db:
        assert set(snapshot(db, d).transactions) == {first["replacement_transaction_id"]}
        assert db.query(Correction).filter_by(user_id=d.owner).count() == 1
