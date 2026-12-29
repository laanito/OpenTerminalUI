"""Shared repair transactions, freshness and ownership on disposable databases."""
from copy import deepcopy
from uuid import uuid4

import pytest

from backend.models import PortfolioORM, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction, BrainChunkORM, PortfolioOperationEffect
from backend.services import portfolio_repairs as repairs
from backend.services.portfolio_accounts import PortfolioAccountError
from backend.services.portfolio_operations import PortfolioTransactionCreateRequest, record_operation
from backend.tests.test_oauth_store import data  # noqa: F401 — guarded SQLite/PostgreSQL fixture
from backend.tests.test_portfolio_accounts import chunk


@pytest.fixture
def repair_data(data):
    d=data
    if d.engine.dialect.name=="sqlite":
        for model in (Holding,Transaction,BrainChunkORM,PortfolioOperationEffect):
            model.__table__.create(d.engine,checkfirst=True)
    d.second=str(uuid4())
    with d.sessions.begin() as db:
        opening=record_operation(db,d.owner,d.portfolio,PortfolioTransactionCreateRequest(
            operation_id=uuid4(),type="opening",symbol="SYNTH-OPEN",shares=3,price=None,
            currency=None,date="2026-02-01",opening={"basis_status":"unknown","provenance":"Synthetic transfer"}))
        d.opening=opening.id
        legacy=record_operation(db,d.owner,d.portfolio,PortfolioTransactionCreateRequest(
            type="buy",symbol="SYNTH",shares=2,price=10,date="2026-01-02",fees=1))
        d.transaction=legacy.id
        d.holding=db.query(Holding).filter_by(portfolio_id=d.portfolio,symbol="SYNTH").one().id
        d.opening_holding=db.query(Holding).filter_by(portfolio_id=d.portfolio,symbol="SYNTH-OPEN").one().id
        db.add(PortfolioORM(id=d.second,user_id=d.owner,name="Second synthetic account"))
    d.payload=repairs.PortfolioOpeningRepairRequest(repair_id=uuid4(),expected_revision=0,price=7,currency="EUR",
        opening={"basis_status":"known","acquisition_date":"2026-01-02","provenance":"Synthetic recovered statement"},reason="Synthetic evidence repair")
    return d


def apply(d,db,kind,*,owner=None,portfolio=None,target=None):
    args=(db,owner or d.owner,portfolio or d.portfolio)
    if kind=="opening":
        return repairs.repair_opening(*args,target or d.opening,d.payload)
    if kind=="holding":
        return repairs.repair_holding_currency(*args,target or d.holding,
            repairs.PortfolioHoldingCurrencyUpdateRequest(currency="EUR"))
    return repairs.repair_transaction_currency(*args,target or d.transaction,
        repairs.PortfolioTransactionCurrencyUpdateRequest(fees_currency="GBP"))


def state(d):
    with d.sessions() as db:
        account=db.get(PortfolioORM,d.portfolio)
        return deepcopy((account.starting_cash,account.currency,account.revision,
            sorted((h.id,h.shares,h.cost_basis_per_share,h.cost_basis_currency) for h in db.query(Holding).filter_by(portfolio_id=d.portfolio)),
            sorted((t.id,t.price,t.currency,t.fees,t.fees_currency,t.operation_data) for t in db.query(Transaction).filter_by(portfolio_id=d.portfolio))))


def seed_chunks(d):
    with d.sessions.begin() as db:
        affected=[chunk(d.owner,"portfolio",d.portfolio),chunk(d.owner,"portfolio",d.portfolio,legacy=True),
            chunk(d.owner,"holding",d.holding),chunk(d.owner,"holding",d.opening_holding,legacy=True),
            chunk(d.owner,"transaction",d.transaction,legacy=True),chunk(d.owner,"transaction",d.opening)]
        retained=[chunk(d.other,"portfolio",d.portfolio),chunk(d.owner,"portfolio",d.second),
            chunk(d.owner,"note",d.portfolio),chunk(d.owner,"journal",d.opening),chunk(d.owner,"brain_memo",d.portfolio)]
        db.add_all(affected+retained);db.flush()
        return {r.id for r in affected},{r.id for r in retained}


@pytest.mark.parametrize("kind",["opening","holding","transaction"])
def test_repair_is_flush_only_and_caller_can_rollback(repair_data,kind):
    d=repair_data;before=state(d);affected,retained=seed_chunks(d)
    with d.sessions() as db:
        assert apply(d,db,kind)["status"]=="updated"
        assert {r.id for r in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==retained
        db.rollback()
    assert state(d)==before
    with d.sessions() as db:
        assert {r.id for r in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==affected|retained


@pytest.mark.parametrize("kind",["opening","holding","transaction"])
def test_committed_repairs_invalidate_only_owned_account_research(repair_data,kind):
    d=repair_data;before=state(d);_,retained=seed_chunks(d)
    with d.sessions.begin() as db:apply(d,db,kind)
    after=state(d)
    assert after[:3]==before[:3]  # No funding, base-unit edit or settings-clock advance.
    with d.sessions() as db:
        assert {r.id for r in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==retained
        if kind=="opening":
            evidence=repairs.opening_evidence(db,d.owner,d.portfolio,d.opening)
            assert evidence["price"]==7 and evidence["currency"]=="EUR" and evidence["evidence_revision"]==1
            assert evidence["evidence_history"][0]["price"] is None
            assert evidence["evidence_history"][0]["currency"] is None
            assert "request_hash" not in evidence["applied_repairs"][0]
            lot=db.get(Holding,d.opening_holding)
            assert lot.shares==3 and lot.cost_basis_per_share==7 and lot.cost_basis_currency=="EUR"
        elif kind=="holding":
            lot=db.get(Holding,d.holding)
            assert lot.cost_basis_currency=="EUR" and lot.cost_basis_per_share==10 and lot.shares==2
            assert db.get(Transaction,d.transaction).currency is None  # No inferred paired correction.
        else:
            tx=db.get(Transaction,d.transaction)
            assert tx.fees_currency=="GBP" and tx.currency is None and tx.price==10 and tx.fees==1
            assert db.get(Holding,d.holding).cost_basis_currency is None


@pytest.mark.parametrize("kind",["opening","holding","transaction"])
def test_cleanup_failure_rolls_back_repaired_source_and_audit(repair_data,kind,monkeypatch):
    d=repair_data;before=state(d);affected,retained=seed_chunks(d)
    original=repairs.invalidate_account_research
    def fail(*args,**kwargs):
        original(*args,**kwargs)
        raise RuntimeError("Synthetic cleanup failure after deletion")
    monkeypatch.setattr(repairs,"invalidate_account_research",fail)
    with pytest.raises(RuntimeError,match="Synthetic cleanup failure"):
        with d.sessions.begin() as db:apply(d,db,kind)
    assert state(d)==before
    with d.sessions() as db:assert {r.id for r in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==affected|retained


@pytest.mark.parametrize("kind",["opening","holding","transaction"])
def test_owner_and_exact_child_account_boundaries(repair_data,kind):
    d=repair_data;before=state(d)
    with d.sessions() as db:
        with pytest.raises(PortfolioAccountError) as error:apply(d,db,kind,owner=d.other)
        assert error.value.status==404
    for changed in ({"portfolio":d.second},{"target":str(uuid4())}):
        with d.sessions() as db:
            with pytest.raises(repairs.PortfolioRepairError) as error:apply(d,db,kind,**changed)
            assert error.value.status==404
    with d.sessions() as db:
        with pytest.raises(PortfolioAccountError):repairs.opening_evidence(db,d.other,d.portfolio,d.opening)
        with pytest.raises(repairs.PortfolioRepairError):repairs.opening_evidence(db,d.owner,d.second,d.opening)
    assert state(d)==before


@pytest.mark.parametrize("kind",["opening","holding","transaction"])
def test_exact_repair_replay_or_currency_noop_preserves_newer_research(repair_data,kind):
    d=repair_data
    with d.sessions.begin() as db:first=apply(d,db,kind)
    affected,retained=seed_chunks(d);before=state(d)
    with d.sessions.begin() as db:assert apply(d,db,kind)==first
    assert state(d)==before
    with d.sessions() as db:assert {r.id for r in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==affected|retained


@pytest.mark.parametrize("kind",["holding","transaction"])
def test_opening_cannot_bypass_evidence_repair_via_currency_patch(repair_data,kind):
    d=repair_data;before=state(d)
    with d.sessions() as db:
        with pytest.raises(repairs.PortfolioRepairError,match="opening evidence repair") as error:
            apply(d,db,kind,target=d.opening_holding if kind=="holding" else d.opening)
        assert error.value.status==409
    assert state(d)==before


@pytest.mark.parametrize("kind",["opening","holding","transaction"])
def test_parent_lock_refreshes_preloaded_child_before_repair(repair_data,kind):
    d=repair_data
    model,target=(Holding,d.holding) if kind=="holding" else (Transaction,d.opening if kind=="opening" else d.transaction)
    with d.sessions() as stale:
        cached=stale.get(model,target)  # Keep the preloaded identity-map object alive.
        with d.sessions.begin() as writer:apply(d,writer,kind)
        affected,retained=seed_chunks(d);before=state(d)
        if kind=="opening":
            d.payload=d.payload.model_copy(update={"repair_id":uuid4(),"price":9})
            with pytest.raises(repairs.PortfolioRepairError,match="Opening evidence changed"):
                apply(d,stale,kind)
        else:
            assert apply(d,stale,kind)["status"]=="updated"  # Current-state no-op.
        assert cached.id==target
        stale.commit()
    assert state(d)==before
    with d.sessions() as db:
        assert {r.id for r in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==affected|retained
