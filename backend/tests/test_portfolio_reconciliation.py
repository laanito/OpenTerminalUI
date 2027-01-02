"""Private evidence only, on disposable SQLite or guarded migrated PostgreSQL."""
from dataclasses import replace
from datetime import datetime
import json
from uuid import uuid4

import pytest
from sqlalchemy import delete, event, select, update
from sqlalchemy.exc import IntegrityError

from backend.models import (PortfolioReconciliation as Manifest, PortfolioOperationEffect as Effect,
    PortfolioHoldingORM as Holding, PortfolioTransactionORM as Tx, PortfolioORM as Account)
from backend.services import portfolio_reconciliation as evidence, portfolio_operation_effects as effects
from backend.tests.test_portfolio_operation_effects import effect_data, account_data, data, record  # noqa: F401


@pytest.fixture
def isolated(effect_data):
    if effect_data.engine.dialect.name == "sqlite":
        Manifest.__table__.create(effect_data.engine)
    return effect_data


def synthetic(db, d, *, amend=True):
    """Build two real capture chains in test storage, without a reconciliation writer."""
    pid = d.portfolio

    def snapshot(version):
        return effects.snapshot_source(db, d.owner, pid, version=version)

    record(db, d, shares=2, lot_id="prefix")
    prefix = snapshot(1)
    first = next(iter(prefix.holdings))
    if amend:
        target = record(db, d, lot_id="a", shares=3)
        hid = next(iter(set(snapshot(1).holdings) - {first}))
        later = record(db, d, type="sell", lot_id="a", shares=2)
    else:
        target = record(db, d, type="sell", lot_id="prefix", shares=2)
        later = record(db, d, type="deposit", shares=0)
    initial = snapshot(1)
    ids = [target.id, later.id]
    for tx in (target, later):
        db.delete(tx)
    if amend:
        db.delete(db.get(Holding, hid))
    else:
        row = dict(prefix.holdings[first])
        row["created_at"] = datetime.fromisoformat(row["created_at"])
        db.add(Holding(**row))
    db.get(Account, pid).order_profile = 2
    db.flush()
    recorded = snapshot(2)
    new_ids = []
    replacement = None
    for tid in ids if amend else ids[1:]:
        before = snapshot(2)
        old = initial.transactions[tid]
        new_id = str(uuid4())
        new_ids.append(new_id)
        values = {k: old[k] for k in ("symbol", "shares", "price", "currency", "type", "date",
                                       "fees", "fees_currency", "lot_id", "notes")}
        allocations = []
        if tid == ids[0]:
            values["shares"] = 2.
            replacement = dict(values, opening=None)
            origin = initial.holdings[hid]
            fresh_id = str(uuid4())
            db.add(Holding(id=fresh_id, original_id=hid, original_created_at=origin["created_at"],
                           portfolio_id=pid, symbol=values["symbol"], shares=2, lot_id="a",
                           cost_basis_per_share=values["price"], cost_basis_currency=values["currency"],
                           purchase_date=values["date"]))
        elif amend:
            db.delete(db.get(Holding, fresh_id))
            allocations.append(dict(holding_id=fresh_id, quantity=2.))
        db.add(Tx(id=new_id, portfolio_id=pid, original_id=tid, original_created_at=old["created_at"], **values))
        db.flush()
        effects.finish_capture(db, d.owner, pid, new_id, before, allocations)
    return dict(request=dict(operation_id="synthetic", portfolio_id=pid, transaction_id=ids[0],
                  review_version=1, review_fingerprint="e"*64, confirmed=True,
                  change=dict(replacement=replacement, reason="PRIVATE original review",
                              intent="amend_recorded_mistake" if amend else "void_recorded_mistake")),
                legacy_prefix=prefix, recorded_prefix=recorded, original_ids=ids, successor_ids=new_ids,
                initial_fingerprint=initial.fingerprint, final_fingerprint=snapshot(2).fingerprint,
                before_revision=1, after_revision=2, actor_client_id="synthetic-client",
                actor_grant_id=str(uuid4()), recorded_at=1800000000)


def recover(db, d):
    return evidence.recover_manifest(db, d.owner, d.portfolio, "synthetic")


@pytest.mark.parametrize("amend", [False, True])
def test_original_outcome_without_live_sources(isolated, amend):
    d = isolated
    with d.sessions.begin() as db:
        args = synthetic(db, d, amend=amend)
        before = effects.snapshot_source(db, d.owner, d.portfolio, version=2)
        identity = evidence.stage_manifest(db, d.owner, **args)
        assert before == effects.snapshot_source(db, d.owner, d.portfolio, version=2)
        result = recover(db, d)
        assert result["manifest_id"] == identity and "PRIVATE" not in json.dumps(result)
        assert [row["disposition"] for row in result["transactions"]] == ["amend" if amend else "void", "replay"]
        assert [row["successor_id"] for row in result["transactions"]] == (
            args["successor_ids"] if amend else [None] + args["successor_ids"])
        assert [row["disposition"] for row in result["holdings"]] == ["exhausted" if amend else "restored"]
        assert evidence.recover_manifest(db, d.other, d.portfolio, "synthetic") is None
        assert evidence.recover_manifest(db, d.owner, d.foreign, "synthetic") is None
        db.execute(delete(Account).where(Account.id == d.portfolio))
    with d.sessions.begin() as db:
        assert db.get(Account, d.portfolio) is None
        assert recover(db, d) == result


@pytest.mark.parametrize("field", ["notes", "shares", "original", "hash", "version", "owner"])
def test_bridge_rejects_reinterpreted_prefix(isolated, field):
    d = isolated
    with d.sessions.begin() as db:
        args = synthetic(db, d)
        legacy, new = args["legacy_prefix"], args["recorded_prefix"]
        if field in {"notes", "shares", "original"}:
            row = next(iter(new.holdings.values()))
            if field == "original":
                row.update(original_id=str(uuid4()), original_created_at=row["created_at"])
            else:
                row[field] = 4. if field == "shares" else "changed"
            new = replace(new, fingerprint=effects.fingerprint_source(
                d.owner, d.portfolio, new.holdings, new.transactions, version=2))
        elif field == "hash":
            new = replace(new, fingerprint="f"*64)
        elif field == "version":
            new = replace(new, version=1)
        with pytest.raises(evidence.EvidenceUnavailable):
            evidence.prove_bridge(d.other if field == "owner" else d.owner, d.portfolio, legacy, new)


@pytest.mark.parametrize("change", ["order", "duplicate", "missing", "foreign", "request", "allocation",
                                    "initial", "final", "revision", "unconfirmed"])
def test_stage_rejects_bad_evidence_before_insertion(isolated, change):
    d = isolated
    with d.sessions.begin() as db:
        args = synthetic(db, d)
        ids = args["successor_ids"]
        if change == "order":
            ids.reverse()
        elif change == "duplicate":
            ids[1] = ids[0]
        elif change == "missing":
            ids.pop()
        elif change == "foreign":
            db.get(Effect, ids[0]).user_id = d.other
        elif change == "request":
            args["request"]["change"]["replacement"]["shares"] = 7.
        elif change == "allocation":
            row = db.get(Effect, ids[-1])
            body = json.loads(row.payload_json)
            body["sale_allocations"][0]["quantity"] = 1.
            row.payload_json = json.dumps(body)
        elif change in ("initial", "final"):
            args[change + "_fingerprint"] = "0"*64
        elif change == "revision":
            args["after_revision"] = 1
        else:
            args["request"]["confirmed"] = False
        db.flush()
        with pytest.raises(ValueError):
            evidence.stage_manifest(db, d.owner, **args)
        assert recover(db, d) is None


@pytest.mark.parametrize("damage", ["actor", "grant", "version", "request_hash", "recorded_at", "json",
                                    "outcome", "bridge", "missing_effect", "foreign_effect",
                                    "capture_time", "changed_allocation", "effect_version"])
def test_corrupt_retained_context_never_returns_partial_outcome(isolated, damage):
    d = isolated
    with d.sessions.begin() as db:
        args = synthetic(db, d)
        identity = evidence.stage_manifest(db, d.owner, **args)
        if damage in {"actor", "grant", "version", "request_hash", "recorded_at", "json"}:
            changes = {"actor": dict(actor_client_id="different"), "grant": dict(actor_grant_id=str(uuid4())),
                       "version": dict(version=2), "request_hash": dict(request_hash="a"*64),
                       "recorded_at": dict(recorded_at=123), "json": dict(payload_json="{")}
            db.execute(update(Manifest).where(Manifest.id == identity).values(**changes[damage]))
        elif damage in {"outcome", "bridge"}:
            row = db.get(Manifest, identity)
            body = json.loads(row.payload_json)
            if damage == "bridge":
                body["bridge"]["v2_fingerprint"] = "0"*64
            else:
                body["outcome"]["transactions"].reverse()
            # Even a recomputed envelope checksum cannot replace chain verification.
            headers = {c.name: getattr(row, c.name) for c in Manifest.__table__.columns
                       if c.name not in ("payload_json", "content_hash")}
            db.execute(update(Manifest).where(Manifest.id == identity).values(
                payload_json=effects._encoded(body, evidence.MAX_BYTES),
                content_hash=evidence._digest(dict(headers=headers, payload=body))))
        else:
            original = db.get(Effect, args["original_ids"][0])
            successor = db.get(Effect, args["successor_ids"][-1])
            if damage == "missing_effect":
                db.delete(original)
            elif damage == "foreign_effect":
                successor.portfolio_id = d.foreign
            elif damage == "capture_time":
                original.recorded_at = datetime(2001, 1, 1)
            elif damage == "effect_version":
                successor.version = 1
            else:
                body = json.loads(successor.payload_json)
                body["sale_allocations"][0]["quantity"] = 1.
                successor.payload_json = json.dumps(body)
            db.flush()
        with pytest.raises(evidence.EvidenceUnavailable):
            recover(db, d)


def test_over_budget_headers_precede_body_reads(isolated, monkeypatch):
    d = isolated
    with d.sessions.begin() as db:
        args = synthetic(db, d)
        evidence.stage_manifest(db, d.owner, **args)
        statements = []
        event.listen(db.connection(), "before_cursor_execute",
                     lambda c, cu, sql, p, co, m: statements.append(sql.lower()))
        with monkeypatch.context() as m:
            m.setattr(evidence, "MAX_BYTES", 1)
            with pytest.raises(evidence.EvidenceUnavailable):
                recover(db, d)
            assert len(statements) == 1 and "length(portfolio_reconciliations.payload_json)" in statements[0]
            assert "substr(portfolio_reconciliations.payload_json" not in statements[0]
        monkeypatch.setattr(evidence, "MAX_SUFFIX_CHARACTERS", 1)
        monkeypatch.setattr(effects, "load_effect", lambda *a, **k: pytest.fail("unbounded body read"))
        with pytest.raises(evidence.EvidenceUnavailable):
            recover(db, d)


@pytest.mark.parametrize("action", ["delete", "edit", "duplicate"])
def test_insert_only_and_duplicate_protection(isolated, action):
    d = isolated
    with d.sessions.begin() as db:
        args = synthetic(db, d)
        identity = evidence.stage_manifest(db, d.owner, **args)
        outcome = recover(db, d)
    with pytest.raises(IntegrityError if action == "duplicate" else ValueError), d.sessions.begin() as db:
        if action == "duplicate":
            evidence.stage_manifest(db, d.owner, **args)
        elif action == "edit":
            db.get(Manifest, identity).actor_client_id = "rewrite"
        else:
            db.delete(db.get(Manifest, identity))
        db.flush()
    with d.sessions.begin() as db:
        assert recover(db, d) == outcome


def test_caller_rollback_and_clean_session(isolated):
    d = isolated
    with d.sessions.begin() as db:
        args = synthetic(db, d)
    with d.sessions() as db:
        evidence.stage_manifest(db, d.owner, **args)
        assert recover(db, d)
        db.rollback()
    with d.sessions() as db:
        assert recover(db, d) is None
        db.get(Account, d.portfolio).name = "Pending"
        with pytest.raises(evidence.EvidenceUnavailable):
            evidence.stage_manifest(db, d.owner, **args)
        with pytest.raises(evidence.EvidenceUnavailable):
            recover(db, d)
        assert db.dirty
