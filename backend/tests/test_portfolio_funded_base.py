"""Shared domain on isolated SQLite and guarded migrated PostgreSQL; no live writes."""
from concurrent.futures import ThreadPoolExecutor
import asyncio
from datetime import date, datetime
from threading import Barrier
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import event, select, update

from backend.models import (PortfolioORM as Account, PortfolioCashRecovery as Recovery,
    PortfolioFundedBaseChange as Change, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction,
    BrainChunkORM)
from backend.services import portfolio_funded_base as service
from backend.services import portfolio_cash_recovery as recovery
from backend.services.portfolio_accounts import delete_account, update_account, PortfolioUpdateRequest, PortfolioAccountError
from backend.services.portfolio_opening_cash import resolve_opening_origin
from backend.tests.test_portfolio_accounts import account_data, data, seed_research  # noqa: F401


@pytest.fixture
def funded_data(account_data):
    d = account_data
    if d.engine.dialect.name == "sqlite":
        for model in (Recovery, Change):
            model.__table__.create(d.engine, checkfirst=True)
    with d.sessions.begin() as db:
        db.execute(update(Account).where(Account.id == d.portfolio).values(
            starting_cash=100, currency="USD", created_at=datetime(2026, 1, 1),
            opening_cash_recorded_amount=100, opening_cash_recorded_currency="USD",
            opening_cash_recorded_at=datetime(2026, 1, 1)))
    return d


def request(db, d, **changes):
    view = service.review_funded_base(db, d.owner, d.portfolio)
    return service.FundedBaseRequest(**(dict(expected_revision=view["settings_revision"],
        source_fingerprint=view["source_fingerprint"], currency="EUR", reason="Synthetic reviewed setting",
        intent="reporting_base_setting_only") | changes))


def apply(db, d, operation="set", payload=None, **changes):
    return service.set_funded_base(db, d.owner, d.portfolio, operation_id=operation,
        actor="synthetic-test", request=payload or request(db, d, **changes))


def recover(db, d, operation, currency="USD"):
    view = recovery.review_recovery(db, d.owner, d.portfolio)
    return recovery.recover_opening_cash(db, d.owner, d.portfolio, operation_id=operation,
        actor="synthetic-test", request=recovery.RecoveryRequest(expected_revision=view["evidence_revision"],
            source_fingerprint=view["source_fingerprint"], currency=currency, boundary_date=date(2026, 1, 1),
            provenance="PRIVATE synthetic evidence", reason="PRIVATE synthetic recovery"))


def state(db, d):
    return dict(db.execute(select(Account.__table__).where(Account.id == d.portfolio)).mappings().one())


def test_recorded_change_preserves_money_sources_research_and_ordinary_guard(funded_data):
    d = funded_data; seed_research(d)
    with d.sessions.begin() as db:
        before = state(db, d)
        children = [db.execute(select(m.__table__).where(m.portfolio_id == d.portfolio)).all() for m in (Holding, Transaction)]
        chunks = db.execute(select(BrainChunkORM.__table__)).all()
        view = service.review_funded_base(db, d.owner, d.portfolio)
        assert set(view) == {"portfolio_id", "currency", "settings_revision", "opening_amount", "origin_status",
            "origin_currency", "origin_boundary", "evidence_revision", "evidence_recorded_at", "source_fingerprint"}
        assert view["origin_status"] == "recorded" and view["evidence_revision"] is None
        first = apply(db, d)
        assert first["resource_revision"] == before["revision"] + 1
        assert first["target_id"] != d.portfolio and first["result_code"] == "updated"
        assert "persistence" not in first  # Caller has not committed; no common MCP receipt yet.
        assert state(db, d) == before | {"currency": "EUR", "revision": before["revision"] + 1}
        assert [db.execute(select(m.__table__).where(m.portfolio_id == d.portfolio)).all() for m in (Holding, Transaction)] == children
        assert db.execute(select(BrainChunkORM.__table__)).all() == chunks
        assert resolve_opening_origin(db.get(Account, d.portfolio)).currency == "USD"
        with pytest.raises(PortfolioAccountError, match="recorded opening cash"):
            update_account(db, d.owner, d.portfolio, PortfolioUpdateRequest(currency="GBP"))


def test_replay_noop_original_origin_and_deletion_retention(funded_data):
    from backend.agent_tools.portfolio_deletion import snapshot
    d = funded_data
    with d.sessions.begin() as db:
        original = request(db, d)
        before_delete = snapshot(db, d.owner, d.portfolio)[3]
        first = apply(db, d, payload=original)
        assert snapshot(db, d.owner, d.portfolio)[3] != before_delete
    with d.sessions.begin() as db:
        before = state(db, d); deletion_guard = snapshot(db, d.owner, d.portfolio)[3]
        noop = apply(db, d, "noop")
        assert noop["result_code"] == "unchanged" and noop["resource_revision"] == first["resource_revision"]
        assert state(db, d) == before and snapshot(db, d.owner, d.portfolio)[3] == deletion_guard
        apply(db, d, "later", currency="GBP")
        later = state(db, d)
        assert apply(db, d, payload=original) == first | {"replayed": True}
        assert state(db, d) == later
        assert service.funded_base_operation_get(db, d.owner, "set") == first | {"replayed": True}
        with pytest.raises(service.FundedBaseError, match="identity conflict"):
            apply(db, d, payload=original.model_copy(update={"reason": "Different reason"}))
        delete_account(db, d.owner, d.portfolio)
    with d.sessions.begin() as db:
        assert db.get(Account, d.portfolio) is None
        assert apply(db, d, payload=original) == first | {"replayed": True}
        assert service.funded_base_operation_get(db, d.owner, "set")["origin_currency"] == "USD"
        assert service.funded_base_operation_get(db, d.other, "set") is None
        assert db.query(Change).filter_by(user_id=d.owner).count() == 3


def test_recovered_origin_evidence_change_does_not_rewrite_original_outcome(funded_data):
    d = funded_data
    with d.sessions.begin() as db:
        db.execute(update(Account).where(Account.id == d.portfolio).values(
            opening_cash_recorded_amount=None, opening_cash_recorded_currency=None, opening_cash_recorded_at=None))
        recover(db, d, "origin")
        before = state(db, d)
        first = apply(db, d)
        assert first["origin_status"] == "recovered" and first["evidence_revision"] == 1
        assert first["origin_currency"] == "USD"
        assert state(db, d)["opening_cash_recovery_id"] == before["opening_cash_recovery_id"]
        assert state(db, d)["starting_cash"] == 100
        pending = request(db, d, currency="GBP")
        recover(db, d, "correct-origin", "GBP")
        # Evidence rotates without changing settings revision.
        with pytest.raises(service.FundedBaseError, match="source changed"):
            apply(db, d, "stale-evidence", payload=pending)
        assert service.funded_base_operation_get(db, d.owner, "stale-evidence") is None
        assert service.funded_base_operation_get(db, d.owner, "set") == first | {"replayed": True}
        fresh = apply(db, d, "new-origin", currency="GBP")
        assert fresh["evidence_revision"] == 2 and fresh["origin_currency"] == "GBP"


def test_review_never_materializes_recovery_narratives_or_native_rows(funded_data):
    d = funded_data
    with d.sessions.begin() as db:
        db.execute(update(Account).where(Account.id == d.portfolio).values(
            opening_cash_recorded_amount=None, opening_cash_recorded_currency=None, opening_cash_recorded_at=None))
        recover(db, d, "origin")
    statements = []
    def observe(connection, cursor, statement, parameters, context, many):statements.append(statement.lower())
    event.listen(d.engine, "before_cursor_execute", observe)
    try:
        with d.sessions.begin() as db:
            view = service.review_funded_base(db, d.owner, d.portfolio)
            assert "PRIVATE" not in str(view) and view["origin_status"] == "recovered"
    finally:
        event.remove(d.engine, "before_cursor_execute", observe)
    sql = "\n".join(statements)
    assert not any(field in sql for field in ("provenance", "description", "reason", "actor", "request_hash",
        "portfolio_holdings", "portfolio_transactions", "brain_chunks"))


@pytest.mark.parametrize("field,value", [
    ("starting_cash", 0), ("starting_cash", -1), ("starting_cash", float("inf")),
    ("starting_cash", 101), ("opening_cash_recorded_amount", None),
    ("opening_cash_recorded_currency", "NOPE"), ("opening_cash_recorded_currency", "X" * 9),
    ("opening_cash_recorded_at", datetime(2099, 1, 1)), ("currency", "NOPE"),
    ("opening_cash_recovery_id", "X" * 37),
])
def test_invalid_sources_never_authorize_even_same_base(funded_data, field, value):
    d = funded_data
    if d.engine.dialect.name == "postgresql" and isinstance(value, str) and len(value) > (36 if field == "opening_cash_recovery_id" else 8):
        pytest.skip("PostgreSQL rejects oversized corruption at storage; exercise bounded reads on SQLite")
    with d.sessions.begin() as db:
        pending = request(db, d, currency="USD")
        db.execute(update(Account).where(Account.id == d.portfolio).values(**{field: value}))
        with pytest.raises(service.FundedBaseError):
            service.review_funded_base(db, d.owner, d.portfolio)
        with pytest.raises(service.FundedBaseError):
            apply(db, d, payload=pending)
        assert db.query(Change).filter_by(user_id=d.owner).count() == 0


def test_legacy_and_foreign_missing_recovery_cannot_authorize(funded_data):
    d = funded_data
    with d.sessions.begin() as db:
        db.execute(update(Account).where(Account.id == d.portfolio).values(
            opening_cash_recorded_amount=None, opening_cash_recorded_currency=None, opening_cash_recorded_at=None))
        for identity in (None, str(uuid4())):
            db.execute(update(Account).where(Account.id == d.portfolio).values(opening_cash_recovery_id=identity))
            with pytest.raises(service.FundedBaseError):service.review_funded_base(db, d.owner, d.portfolio)
        db.execute(update(Account).where(Account.id == d.portfolio).values(opening_cash_recovery_id=None))
        outcome = recover(db, d, "origin")
        db.execute(update(Recovery).where(Recovery.id == outcome["target_id"]).values(user_id=d.other))
        with pytest.raises(service.FundedBaseError):service.review_funded_base(db, d.owner, d.portfolio)


@pytest.mark.parametrize("field,value", [
    ("opening_cash_recorded_at", datetime(2026, 1, 2)), ("created_at", datetime(2026, 1, 2)),
    ("opening_cash_recorded_currency", "GBP"), ("opening_cash_recovery_id", "dormant-pointer"),
    ("currency", "GBP"), ("revision", 2),
])
def test_valid_source_changes_reject_old_fingerprint_or_revision(funded_data, field, value):
    d = funded_data
    with d.sessions.begin() as db:pending = request(db, d)
    with d.sessions.begin() as db:
        db.execute(update(Account).where(Account.id == d.portfolio).values(**{field: value}))
    with d.sessions.begin() as db:
        with pytest.raises(service.FundedBaseError, match="changed"):
            apply(db, d, payload=pending)
        assert service.funded_base_operation_get(db, d.owner, "set") is None


def test_native_trade_does_not_invalidate_review(funded_data):
    d = funded_data
    with d.sessions.begin() as db:pending = request(db, d)
    with d.sessions.begin() as db:
        db.add(Transaction(portfolio_id=d.portfolio, type="buy", symbol="SYNTH", shares=1, price=10, currency="USD", date="2026-01-02"))
    with d.sessions.begin() as db:
        assert apply(db, d, payload=pending)["result_code"] == "updated"


@pytest.mark.parametrize("recovered", [False, True])
def test_valuation_after_setting_uses_original_money_at_original_boundary(funded_data, recovered):
    from backend.services.portfolio_opening_cash import calculate_accounting_for_account
    d = funded_data
    with d.sessions.begin() as db:
        if recovered:
            db.execute(update(Account).where(Account.id == d.portfolio).values(
                opening_cash_recorded_amount=None, opening_cash_recorded_currency=None, opening_cash_recorded_at=None))
            recover(db, d, "origin")
        apply(db, d)
    calls = []
    async def rate(source, target, day):
        calls.append((source, target, day))
        return {"rate": 0.9, "requested_date": day, "base_currency": source, "quote_currency": target}
    with d.sessions() as db:
        row = db.get(Account, d.portfolio)
        result = asyncio.run(calculate_accounting_for_account(portfolio=row, base_currency=row.currency,
            holdings=[], transactions=[], quotes={}, resolve_rate=rate))
        assert result["status"] == "complete" and result["totals"]["cash_balance"] == 90
        assert result["opening_cash"]["native"] == {"amount": 100, "currency": "USD"}
        assert row.starting_cash == 100
    assert calls == [("USD", "EUR", date(2026, 1, 1))]


@pytest.mark.parametrize("same_operation", [True, False])
def test_concurrent_retries_and_competing_settings(funded_data, same_operation):
    d = funded_data
    with d.sessions.begin() as db:pending = request(db, d)
    barrier = Barrier(2)
    def run(index):
        barrier.wait()
        try:
            with d.sessions.begin() as db:
                return apply(db, d, "same" if same_operation else f"op-{index}", payload=pending)
        except service.FundedBaseError as error:return error.status
    with ThreadPoolExecutor(max_workers=2) as pool:results = list(pool.map(run, range(2)))
    if same_operation:
        assert sorted(row["replayed"] for row in results) == [False, True]
        assert results[0]["target_id"] == results[1]["target_id"]
    else:
        assert sum(isinstance(row, dict) for row in results) == 1 and 409 in results
    with d.sessions() as db:
        assert db.query(Change).filter_by(user_id=d.owner).count() == 1
        assert db.get(Account, d.portfolio).revision == 2


def test_racing_evidence_recovery_serializes_with_reviewed_setting(funded_data):
    d = funded_data
    with d.sessions.begin() as db:
        db.execute(update(Account).where(Account.id == d.portfolio).values(
            opening_cash_recorded_amount=None, opening_cash_recorded_currency=None, opening_cash_recorded_at=None))
        recover(db, d, "origin")
        pending = request(db, d)
    barrier = Barrier(2)
    def change():
        barrier.wait()
        try:
            with d.sessions.begin() as db:return apply(db, d, payload=pending)
        except service.FundedBaseError:return None
    def correct():
        barrier.wait()
        with d.sessions.begin() as db:return recover(db, d, "correct", "GBP")
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(change); b = pool.submit(correct)
        changed, corrected = a.result(), b.result()
    with d.sessions() as db:
        assert corrected["resource_revision"] == 2
        assert resolve_opening_origin(db.get(Account, d.portfolio)).currency == "GBP"
        if changed:
            assert changed["evidence_revision"] == 1 and changed["origin_currency"] == "USD"
        else:
            assert service.funded_base_operation_get(db, d.owner, "set") is None


def test_failure_rolls_back_base_revision_and_audit(funded_data, monkeypatch):
    d = funded_data
    with d.sessions.begin() as db:before = state(db, d)
    record = service._record
    def fail(*args, **kwargs):
        row = record(*args, **kwargs)
        if row:raise RuntimeError("Synthetic failure after flush")
        return row
    monkeypatch.setattr(service, "_record", fail)
    with pytest.raises(RuntimeError):
        with d.sessions.begin() as db:apply(db, d)
    with d.sessions() as db:
        assert state(db, d) == before
        assert db.query(Change).filter_by(user_id=d.owner).count() == 0


def test_ownership_revision_exhaustion_and_noop(funded_data):
    d = funded_data
    with d.sessions.begin() as db:
        for owner, pid in ((d.other, d.portfolio), (d.owner, d.foreign), (d.owner, str(uuid4()))):
            with pytest.raises(service.FundedBaseError) as error:service.review_funded_base(db, owner, pid)
            assert error.value.status == 404
        db.execute(update(Account).where(Account.id == d.portfolio).values(revision=service.MAX_REVISION))
        with pytest.raises(service.FundedBaseError, match="exhausted"):apply(db, d)
        assert apply(db, d, "noop", currency="USD")["resource_revision"] == service.MAX_REVISION


@pytest.mark.parametrize("changes", [
    {"currency": "eur"}, {"currency": None}, {"reason": " "}, {"reason": "x" * 2001},
    {"expected_revision": True}, {"expected_revision": 1.0}, {"expected_revision": 0},
    {"source_fingerprint": "x"}, {"intent": "convert_money"}, {"starting_cash": 200},
])
def test_strict_requests(funded_data, changes):
    with funded_data.sessions.begin() as db:
        with pytest.raises(ValidationError):request(db, funded_data, **changes)


def test_required_intent_revalidated_instances_and_exact_operation(funded_data):
    d = funded_data
    with d.sessions.begin() as db:
        pending = request(db, d)
        fields = pending.model_dump(); fields.pop("intent")
        with pytest.raises(ValidationError):service.FundedBaseRequest(**fields)
        with pytest.raises(ValidationError):apply(db, d, payload=pending.model_copy(update={"intent": "wrong"}))
        with pytest.raises(ValueError):service.funded_base_operation_get(db, d.owner, "x" * 65)
        with pytest.raises(ValueError):service._record(db, d.owner)


def test_serialized_competing_changes_and_delete(funded_data):
    d = funded_data
    with d.sessions.begin() as db:pending = request(db, d)
    barrier = Barrier(2)
    def change():
        barrier.wait()
        try:
            with d.sessions.begin() as db:return apply(db, d, payload=pending)["result_code"]
        except service.FundedBaseError:return "rejected"
    def remove():
        barrier.wait()
        with d.sessions.begin() as db:
            recovery._lock_owner(db, d.owner)
            delete_account(db, d.owner, d.portfolio)
        return "deleted"
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(change); b = pool.submit(remove)
        assert a.result() in {"updated", "rejected"} and b.result() == "deleted"
    with d.sessions() as db:
        assert db.get(Account, d.portfolio) is None
        outcome = service.funded_base_operation_get(db, d.owner, "set")
        if outcome:assert outcome["after_currency"] == "EUR"
