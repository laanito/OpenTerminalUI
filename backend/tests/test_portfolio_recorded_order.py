"""Private synthetic rows only. No account enrollment or reconciliation API."""
import asyncio
from datetime import datetime
import hashlib
from uuid import UUID, uuid4

import pytest

from backend.agent_tools.reporting import PortfolioReports
from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction
from backend.services import portfolio_ordering as ordering, portfolio_operation_effects as effects
from backend.services import portfolio_corrections as corrections, portfolio_dependency_plan as planner
from backend.services.portfolio_accounting import calculate_portfolio_accounting
from backend.services.portfolio_operations import PortfolioOperationError
from backend.tests.test_portfolio_corrections import (correction_data, effect_data, account_data, data,
    record)  # noqa: F401


def test_v1_frozen_bytes():
    source = b'{"holdings":{},"owner":"owner","portfolio_id":"p","transactions":{},"version":1}'
    assert effects.fingerprint_source("owner", "p", {}, {}) == hashlib.sha256(source).hexdigest()
    assert effects.fingerprint_source("owner", "p", {}, {}, version=2) != hashlib.sha256(source).hexdigest()


def test_v1_capture_retained_but_cannot_validate_changed_profile(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d)
        original = effects.load_effect(db, d.owner, d.portfolio, tx.id)
        db.get(Account, d.portfolio).order_profile = 2
        db.flush()
        assert effects.load_effect(db, d.owner, d.portfolio, tx.id) == original
        with pytest.raises(effects.CaptureUnavailable):
            effects.load_effect(db, d.owner, d.portfolio, tx.id, version=2)
        with pytest.raises(effects.CaptureUnavailable):
            effects.snapshot_source(db, d.owner, d.portfolio)
        assert corrections.review_correction(db, d.owner, d.portfolio, tx.id)["status"] == "unavailable"
        assert planner.inspect_captured_suffix(db, d.owner, d.portfolio, tx.id).status == "unavailable"


def test_fifo_prefix_tie_and_v2_capture(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        db.get(Account, d.portfolio).order_profile = 2
        stamp = datetime(2026, 1, 1)
        prefix, fresh = str(UUID(int=20)), str(UUID(int=30))
        common = dict(portfolio_id=d.portfolio, symbol="SYNTH", shares=2, purchase_date="2026-01-01",
                      cost_basis_per_share=10, cost_basis_currency="USD")
        db.add_all([Holding(**common, id=prefix, lot_id="prefix", created_at=stamp),
                    Holding(**common, id=fresh, lot_id="replacement", created_at=datetime(2026, 2, 1),
                            original_id=str(UUID(int=10)), original_created_at=stamp.isoformat())])
        db.flush()
        prior = effects.snapshot_source(db, d.owner, d.portfolio, version=2)
        tx = record(db, d, type="sell", shares=3)
        with pytest.raises(effects.CaptureUnavailable):
            effects.load_effect(db, d.owner, d.portfolio, tx.id)
        capture = effects.load_effect(db, d.owner, d.portfolio, tx.id, version=2)
        assert capture["before_fingerprint"] == prior.fingerprint
        assert capture["after_fingerprint"] == effects.snapshot_source(db, d.owner, d.portfolio, version=2).fingerprint
        assert capture["payload"]["sale_allocations"] == [
            {"holding_id": fresh, "quantity": 2}, {"holding_id": prefix, "quantity": 1}]
        assert db.get(Holding, fresh) is None and db.get(Holding, prefix).shares == 1
        assert corrections.review_correction(db, d.owner, d.portfolio, tx.id)["status"] == "unavailable"
        prior.holdings[fresh]["original_created_at"] = "2026-01-01T01:00:00"
        assert effects.fingerprint_source(d.owner, d.portfolio, prior.holdings, {}, version=2) != prior.fingerprint
        with pytest.raises(effects.CaptureUnavailable):
            effects.fingerprint_source(d.owner, d.portfolio, prior.holdings, {})


def test_reporting_preserves_reference_and_accounting_order(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        db.get(Account, d.portfolio).order_profile = 2
        common = dict(portfolio_id=d.portfolio, symbol="SYNTH", shares=1, currency="USD", date="2026-01-01")
        db.add_all([Transaction(**common, id=str(UUID(int=30)), type="buy", price=10,
                                created_at=datetime(2026, 3, 1), original_id=str(uuid4()),
                                original_created_at="2026-01-01T01:00:00"),
                    Transaction(**common, id=str(UUID(int=20)), type="sell", price=15,
                                created_at=datetime(2026, 1, 1, 2))])
    account, holdings, rows = PortfolioReports(d.sessions)._load(d.owner, None, d.portfolio)
    assert rows[0].type == "sell" and rows[1].created_at.month == 3
    for sequence in (rows, rows[::-1]):
        report = asyncio.run(calculate_portfolio_accounting(base_currency="USD", starting_cash=0,
            holdings=holdings, transactions=sequence, quotes={}, resolve_rate=None, order_profile=account.order_profile))
        assert report["totals"]["realized_pnl"] == 5


@pytest.mark.parametrize("profile", [None, 2, 99])
def test_orphan_or_partial_reference_fails_closed(correction_data, profile):
    d = correction_data
    with d.sessions.begin() as db:
        db.get(Account, d.portfolio).order_profile = profile
        db.add(Holding(portfolio_id=d.portfolio, symbol="SYNTH", original_id=str(uuid4())))
        db.flush()
        with pytest.raises(PortfolioOperationError):
            record(db, d)
        with pytest.raises(effects.CaptureUnavailable):
            effects.snapshot_source(db, d.owner, d.portfolio, version=profile or 1)


def test_insert_only_reference(correction_data):
    d = correction_data
    with pytest.raises(ValueError, match="insert-only"), d.sessions.begin() as db:
        tx = record(db, d)
        tx.original_id = str(uuid4())
        db.flush()


@pytest.mark.parametrize("change", [
    {"date": "20260101"}, {"date": "2026-02-30"}, {"created_at": "bad"},
    {"original_id": "original"}, {"original_created_at": "2025-01-01T00:00:00"},
    {"original_id": "a", "original_created_at": "2025-01-01T00:00:00"},
    {"original_id": "b", "original_created_at": "2025-01-01T00:00:00"},
    {"original_id": "c", "original_created_at": "2026-01-01T00:00:00+02:00"},
])
def test_reject_invalid_ambiguous_or_reused_order(change):
    row = dict(id="a", date="2026-01-01", created_at="2026-01-01T00:00:00")
    second = dict(row, id="b", created_at="2026-01-02T00:00:00") | change
    with pytest.raises(ValueError):
        ordering.validate_profile(2, [], [row, second])


def test_reference_must_come_from_owned_creation_not_merge(correction_data):
    d = correction_data
    with d.sessions.begin() as db:
        tx = record(db, d, lot_id="existing")
        capture = effects.load_effect(db, d.owner, d.portfolio, tx.id)
        image = capture["payload"]["holdings"][0]["after"]
        assert effects.captured_reference(db, d.owner, d.portfolio, tx.id) == {
            "original_id": tx.id, "original_created_at": capture["payload"]["transaction"]["created_at"]}
        assert effects.captured_reference(db, d.owner, d.portfolio, tx.id, created_holding_id=image["id"]) == {
            "original_id": image["id"], "original_created_at": image["created_at"]}
        merged = record(db, d, lot_id="existing")
        with pytest.raises(effects.CaptureUnavailable):
            effects.captured_reference(db, d.owner, d.portfolio, merged.id, created_holding_id=image["id"])
        with pytest.raises(effects.CaptureUnavailable):
            effects.captured_reference(db, d.other, d.portfolio, tx.id)


def test_v2_budget_failure_rolls_back_without_marker(correction_data, monkeypatch):
    d = correction_data
    with d.sessions.begin() as db:
        db.get(Account, d.portfolio).order_profile = 2
    monkeypatch.setattr(effects, "MAX_EFFECT_BYTES", 1)
    operation_id = uuid4()
    with pytest.raises(PortfolioOperationError), d.sessions.begin() as db:
        record(db, d, operation_id=operation_id)
    with d.sessions() as db:
        assert db.get(Transaction, str(operation_id)) is None
        assert effects.load_effect(db, d.owner, d.portfolio, str(operation_id), version=2) is None
        assert effects.snapshot_source(db, d.owner, d.portfolio, version=2).holdings == {}
