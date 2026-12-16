"""Persisted source guards for future remote currency repairs."""
from uuid import uuid4

import pytest

from backend.models import PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction, BrainChunkORM
from backend.services import portfolio_repairs as repairs
from backend.services.portfolio_accounts import PortfolioAccountError
from backend.tests.test_oauth_store import data  # noqa: F401
from backend.tests.test_portfolio_repairs import repair_data, seed_chunks  # noqa: F401


def source(d, kind):
    return (Holding, d.holding) if kind=="holding" else (Transaction, d.transaction)


def guarded(d, db, kind, expected, *, owner=None, target=None):
    if kind=="holding":
        return repairs.repair_holding_currency(db,owner or d.owner,d.portfolio,target or d.holding,
            repairs.PortfolioHoldingCurrencyUpdateRequest(currency="EUR"),expected_source_fingerprint=expected)
    return repairs.repair_transaction_currency(db,owner or d.owner,d.portfolio,target or d.transaction,
        repairs.PortfolioTransactionCurrencyUpdateRequest(fees_currency="GBP"),expected_source_fingerprint=expected)


@pytest.mark.parametrize("kind",["holding","transaction"])
def test_reviewed_source_repairs_are_atomic_and_unchanged_sources_are_noops(repair_data,kind):
    d=repair_data;model,identity=source(d,kind)
    with d.sessions() as db:expected=repairs.currency_source_fingerprint(db.get(model,identity))
    with d.sessions() as db:
        guarded(d,db,kind,expected);db.rollback()
    with d.sessions() as db:assert repairs.currency_source_fingerprint(db.get(model,identity))==expected
    with d.sessions.begin() as db:guarded(d,db,kind,expected)
    with d.sessions() as db:fresh=repairs.currency_source_fingerprint(db.get(model,identity))
    assert fresh!=expected
    affected,retained=seed_chunks(d)
    with d.sessions.begin() as db:guarded(d,db,kind,fresh)
    with d.sessions() as db:
        assert {c.id for c in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==affected|retained


@pytest.mark.parametrize("kind,field",[("holding","shares"),("holding","cost_basis_per_share"),("holding","notes"),
    ("transaction","price"),("transaction","fees"),("transaction","notes"),("transaction","operation_data")])
def test_any_persisted_source_change_rejects_stale_currency_review(repair_data,kind,field):
    d=repair_data;model,identity=source(d,kind)
    with d.sessions() as db:expected=repairs.currency_source_fingerprint(db.get(model,identity))
    with d.sessions.begin() as db:
        row=db.get(model,identity)
        setattr(row,field,{"review":"changed"} if field=="operation_data" else "Changed private rationale" if field=="notes" else getattr(row,field)+1)
    affected,retained=seed_chunks(d)
    with d.sessions() as db:
        with pytest.raises(repairs.PortfolioRepairError,match="source changed") as error:guarded(d,db,kind,expected)
        assert error.value.status==409
    with d.sessions() as db:
        row=db.get(model,identity)
        assert row.cost_basis_currency is None if kind=="holding" else row.fees_currency is None
        assert {c.id for c in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==affected|retained


@pytest.mark.parametrize("kind",["holding","transaction"])
def test_preloaded_child_is_refreshed_before_fingerprint_check(repair_data,kind):
    d=repair_data;model,identity=source(d,kind)
    with d.sessions() as stale:
        cached=stale.get(model,identity);expected=repairs.currency_source_fingerprint(cached)
        with d.sessions.begin() as writer:writer.get(model,identity).notes="New source"
        with pytest.raises(repairs.PortfolioRepairError,match="source changed"):guarded(d,stale,kind,expected)
        assert cached.notes=="New source"


def test_json_key_order_is_canonical_but_native_units_and_source_identity_are_not_inferred(repair_data):
    d=repair_data
    with d.sessions.begin() as db:
        row=db.get(Transaction,d.transaction);row.operation_data={"a":1,"b":{"x":2,"y":3}}
    with d.sessions() as db:first=repairs.currency_source_fingerprint(db.get(Transaction,d.transaction))
    with d.sessions.begin() as db:db.get(Transaction,d.transaction).operation_data={"b":{"y":3,"x":2},"a":1}
    with d.sessions() as db:assert repairs.currency_source_fingerprint(db.get(Transaction,d.transaction))==first
    with d.sessions.begin() as db:db.get(Transaction,d.transaction).currency="GBp"
    with d.sessions() as db:minor=repairs.currency_source_fingerprint(db.get(Transaction,d.transaction))
    with d.sessions.begin() as db:db.get(Transaction,d.transaction).currency="GBP"
    with d.sessions() as db:assert repairs.currency_source_fingerprint(db.get(Transaction,d.transaction))!=minor


@pytest.mark.parametrize("kind",["holding","transaction"])
def test_ownership_opening_route_and_invalid_guard_cannot_be_bypassed(repair_data,kind):
    d=repair_data
    with d.sessions() as db:
        with pytest.raises(PortfolioAccountError):guarded(d,db,kind,"0"*64,owner=d.other)
        with pytest.raises(repairs.PortfolioRepairError) as error:guarded(d,db,kind,"bad")
        assert error.value.status==422
        with pytest.raises(repairs.PortfolioRepairError) as error:guarded(d,db,kind,"0"*64,target=str(uuid4()))
        assert error.value.status==404
        with pytest.raises(repairs.PortfolioRepairError,match="opening evidence repair"):
            guarded(d,db,kind,"0"*64,target=d.opening_holding if kind=="holding" else d.opening)


def test_fingerprint_failures_never_include_private_source(repair_data):
    d=repair_data
    with d.sessions() as db:
        row=db.get(Transaction,d.transaction);row.operation_data={"PRIVATE_SOURCE":float("inf")}
        with pytest.raises(repairs.PortfolioRepairError) as error:repairs.currency_source_fingerprint(row)
        assert error.value.status==422 and "PRIVATE_SOURCE" not in str(error.value)
        row.operation_data=None;row.notes="PRIVATE_SOURCE"*30000
        with pytest.raises(repairs.PortfolioRepairError) as error:repairs.currency_source_fingerprint(row)
        assert error.value.status==413 and "PRIVATE_SOURCE" not in str(error.value)
