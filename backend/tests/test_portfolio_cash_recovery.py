"""Guarded domain/reconstruction contracts; no installed financial data."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from threading import Barrier
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import select, update

from backend.models import PortfolioORM as Account, PortfolioCashRecovery as Recovery, BrainChunkORM, PortfolioHoldingORM, PortfolioTransactionORM
from backend.services import portfolio_cash_recovery as service
from backend.services.portfolio_accounts import delete_account
from backend.services.portfolio_opening_cash import resolve_opening_origin, calculate_accounting_for_account
from backend.services.portfolio_reporting import consolidate_portfolios
from backend.tests.test_portfolio_accounts import account_data, data, seed_research  # noqa: F401


@pytest.fixture
def recovered_data(account_data):
    d = account_data
    if d.engine.dialect.name == "sqlite":
        Recovery.__table__.create(d.engine, checkfirst=True)
    with d.sessions.begin() as db:
        row = db.get(Account, d.portfolio)
        row.starting_cash = 100
        row.currency = "USD"
        row.created_at = datetime(2026, 1, 1)
    return d


def request(db, d, **changes):
    view = service.review_recovery(db, d.owner, d.portfolio)
    return service.RecoveryRequest(**(dict(expected_revision=view["evidence_revision"],
        source_fingerprint=view["source_fingerprint"], currency="EUR", boundary_date=date(2026, 1, 2),
        provenance="PRIVATE synthetic statement", reason="PRIVATE documented recovery") | changes))


def recover(db, d, operation="recover", payload=None, **changes):
    return service.recover_opening_cash(db, d.owner, d.portfolio, operation_id=operation,
        actor="synthetic-test", request=payload or request(db, d, **changes))


def test_recovery_keeps_capture_money_settings_and_children_separate(recovered_data):
    d = recovered_data
    seed_research(d)
    with d.sessions.begin() as db:
        row = db.get(Account, d.portfolio)
        before = {c.name: getattr(row, c.name) for c in Account.__table__.columns}
        def children():
            return [db.execute(select(model.__table__).where(model.portfolio_id==d.portfolio)).all()
                    for model in (PortfolioHoldingORM,PortfolioTransactionORM)]
        recorded_children=children()
        payload = request(db, d)
        first = recover(db, d, payload=payload)
        db.refresh(row)
        assert row.opening_cash_recovery_id == first["target_id"]
        assert {k: getattr(row,k) for k in before if k != "opening_cash_recovery_id"} == {k:v for k,v in before.items() if k != "opening_cash_recovery_id"}
        assert children()==recorded_children
        assert first["resource_revision"] == 1 and not first["replayed"]
        assert "persistence" not in first  # Caller has not committed yet.
        assert db.query(BrainChunkORM).filter_by(user_id=d.owner,source="portfolio",ref_id=d.portfolio).count()==0
        assert db.query(BrainChunkORM).filter_by(user_id=d.other,source="portfolio").count()==1
        assert db.query(BrainChunkORM).filter_by(user_id=d.owner,source="note").count()==1
        assert resolve_opening_origin(row).status == "recovered"
    with d.sessions.begin() as db:
        replay = recover(db, d, payload=payload)
        assert replay == first | {"replayed":True}
        with pytest.raises(service.RecoveryError, match="identity conflict"):
            recover(db,d,payload=payload.model_copy(update={"reason":"Changed intent"}))
        assert db.query(Recovery).filter_by(user_id=d.owner).count()==1


def test_noop_later_correction_original_recovery_and_deletion(recovered_data):
    from backend.agent_tools.portfolio_deletion import snapshot
    d = recovered_data
    with d.sessions.begin() as db:
        original = request(db,d)
        first = recover(db,d,payload=original)
        current = db.get(Account,d.portfolio).opening_cash_recovery_id
    with d.sessions.begin() as db:
        before_noop=snapshot(db,d.owner,d.portfolio)[3]
        noop = recover(db,d,"noop")
        assert noop["result_code"]=="unchanged" and noop["resource_revision"]==1
        assert db.get(Account,d.portfolio).opening_cash_recovery_id==current
        assert snapshot(db,d.owner,d.portfolio)[3]==before_noop
        second = recover(db,d,"correction",currency="GBP",reason="Documented correction")
        assert second["resource_revision"]==2 and second["prior_id"]==first["target_id"]
        assert service.recovery_operation_get(db,d.owner,"recover")==first|{"replayed":True}
        assert recover(db,d,payload=original)==first|{"replayed":True}
        assert db.get(Account,d.portfolio).opening_cash_recovery_id==second["target_id"]
        assert db.get(Recovery,second["prior_id"]).currency=="EUR"
        delete_account(db,d.owner,d.portfolio)
    with d.sessions.begin() as db:
        assert db.get(Account,d.portfolio) is None
        assert service.recovery_operation_get(db,d.owner,"recover")==first|{"replayed":True}
        assert recover(db,d,payload=original)==first|{"replayed":True}
        assert db.query(Recovery).filter_by(user_id=d.owner).count()==3
        assert service.recovery_operation_get(db,d.other,"recover") is None


@pytest.mark.parametrize("change",["amount","base","capture","created_at","recovery","revision"])
def test_review_changes_reject_without_receipt(recovered_data,change):
    d=recovered_data
    with d.sessions.begin() as db:payload=request(db,d)
    with d.sessions.begin() as db:
        row=db.get(Account,d.portfolio)
        if change=="amount":row.starting_cash=101
        elif change=="base":row.currency="GBP"
        elif change=="capture":row.opening_cash_recorded_currency="USD"
        elif change=="created_at":row.created_at=datetime(2026,1,2)
        elif change=="revision":row.description="Changed metadata"
        else:recover(db,d,"competing")
    with d.sessions.begin() as db:
        with pytest.raises(service.RecoveryError):recover(db,d,payload=payload)
        assert service.recovery_operation_get(db,d.owner,"recover") is None


def test_failed_transaction_restores_pointer_audit_and_research(recovered_data,monkeypatch):
    d=recovered_data;seed_research(d)
    invalidate=service.invalidate_account_research
    def fail(*args):
        invalidate(*args)
        raise RuntimeError("Synthetic failure after invalidation")
    monkeypatch.setattr(service,"invalidate_account_research",fail)
    with pytest.raises(RuntimeError):
        with d.sessions.begin() as db:recover(db,d)
    with d.sessions() as db:
        assert db.get(Account,d.portfolio).opening_cash_recovery_id is None
        assert db.query(Recovery).filter_by(user_id=d.owner).count()==0
        assert db.query(BrainChunkORM).filter_by(user_id=d.owner,source="portfolio").count()==3


@pytest.mark.parametrize("changes",[
    {"currency":"usd"},{"currency":"GBp"},{"currency":None},{"provenance":" "},{"reason":"x"*2001},
    {"expected_revision":True},{"expected_revision":1.0},{"boundary_date":datetime(2026,1,1)},
    {"amount":100},{"source_fingerprint":"x"},
])
def test_strict_documented_inputs(recovered_data,changes):
    with recovered_data.sessions.begin() as db:
        with pytest.raises(ValidationError):request(db,recovered_data,**changes)


def test_zero_future_invalid_capture_owner_and_overflow(recovered_data):
    d=recovered_data
    with d.sessions.begin() as db:
        for owner,pid in ((d.other,d.portfolio),(d.owner,d.foreign),(d.owner,str(uuid4()))):
            with pytest.raises(service.RecoveryError) as error:service.review_recovery(db,owner,pid)
            assert error.value.status==404
        with pytest.raises(service.RecoveryError,match="future"):
            recover(db,d,boundary_date=date(2099,1,1))
        assert service.recovery_operation_get(db,d.owner,"recover") is None
        row=db.get(Account,d.portfolio);row.starting_cash=0;db.flush()
        zero=recover(db,d,"zero")
        assert zero["amount"]==0 and resolve_opening_origin(row).currency=="EUR"
        db.execute(update(Recovery).where(Recovery.id==zero["target_id"]).values(revision=service.MAX_REVISION))
        with pytest.raises(service.RecoveryError,match="exhausted"):recover(db,d,"overflow",reason="New evidence")
        row.opening_cash_recorded_amount=0;db.flush()
        with pytest.raises(service.RecoveryError,match="Creation capture"):service.review_recovery(db,d.owner,d.portfolio)


@pytest.mark.parametrize("operation_id",[None,""," ","x"*65])
def test_operation_recovery_requires_exact_bounded_identity(recovered_data,operation_id):
    d=recovered_data
    with d.sessions.begin() as db:
        recover(db,d)
        with pytest.raises(ValueError):service.recovery_operation_get(db,d.owner,operation_id)


def test_read_consumers_share_later_evidence_and_no_private_text(recovered_data):
    d=recovered_data
    with d.sessions.begin() as db:recover(db,d)
    calls=[]
    async def rate(source,target,day):
        calls.append((source,target,day))
        return {"rate":1.2,"requested_date":day,"base_currency":source,"quote_currency":target}
    with d.sessions() as db:
        row=db.get(Account,d.portfolio)
        direct=asyncio.run(calculate_accounting_for_account(portfolio=row,base_currency="USD",holdings=[],transactions=[],quotes={},resolve_rate=rate))
        consolidated=asyncio.run(consolidate_portfolios(portfolios=[row],holdings=[],transactions=[],quotes={},reporting_currency="USD",resolve_rate=rate))
        assert direct["totals"]["cash_balance"]==consolidated["metrics"]["cash_balance"]["value"]==120
        assert direct["opening_cash"]==consolidated["portfolios"][0]["opening_cash"]
        assert direct["opening_cash"]["method"]=="recovered_opening_boundary"
        assert direct["opening_cash"]["evidence_revision"]==1 and direct["opening_cash"]["evidence_recorded_at"]
        assert "PRIVATE" not in str(direct) and direct["status"]=="complete"
        row.starting_cash=200
        assert resolve_opening_origin(row).status=="unavailable"
        row.opening_cash_recorded_amount=200;row.opening_cash_recorded_currency="USD";row.opening_cash_recorded_at=datetime(2026,1,1)
        assert resolve_opening_origin(row).status=="recorded"  # Complete capture wins; never overwritten.
    assert calls==[("EUR","USD",date(2026,1,2))]*2


@pytest.mark.parametrize("same_operation",[True,False])
def test_concurrent_retries_and_competing_revisions(recovered_data,same_operation):
    d=recovered_data
    with d.sessions.begin() as db:payload=request(db,d)
    barrier=Barrier(2)
    def run(index):
        barrier.wait()
        try:
            with d.sessions.begin() as db:return recover(db,d,"same" if same_operation else f"op-{index}",payload=payload)
        except service.RecoveryError as error:return error.status
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(run,range(2)))
    if same_operation:assert sorted(r["replayed"] for r in results)==[False,True]
    else:assert sum(isinstance(r,dict) for r in results)==1 and 409 in results
    with d.sessions() as db:assert db.query(Recovery).filter_by(user_id=d.owner).count()==1


def test_delete_review_fingerprint_binds_recovered_source(recovered_data):
    from backend.agent_tools.portfolio_deletion import snapshot
    d=recovered_data
    with d.sessions.begin() as db:
        before=snapshot(db,d.owner,d.portfolio)[3]
        first=recover(db,d)
        after=snapshot(db,d.owner,d.portfolio)[3]
        assert after!=before
        db.execute(update(Recovery).where(Recovery.id==first["target_id"]).values(provenance="Changed outside supported writer"))
        assert snapshot(db,d.owner,d.portfolio)[3]!=after


@pytest.mark.parametrize("change",["missing","foreign","wrong_amount","minor_unit","future_date","future_recording","noop_pointer"])
def test_invalid_recovery_never_reverts_to_legacy_assumption(recovered_data,change):
    d=recovered_data
    with d.sessions.begin() as db:
        first=recover(db,d)
        row=db.get(Account,d.portfolio)
        fields={"foreign":{"user_id":d.other},"wrong_amount":{"amount":200},"minor_unit":{"currency":"GBp"},
            "future_date":{"boundary_date":date(2099,1,1)},"future_recording":{"recorded_at":datetime(2099,1,1)},
            "noop_pointer":{"result_code":"unchanged"}}
        if change=="missing":
            db.execute(update(Account).where(Account.id==d.portfolio).values(opening_cash_recovery_id=str(uuid4())))
        else:db.execute(update(Recovery).where(Recovery.id==first["target_id"]).values(**fields[change]))
        db.refresh(row)
        result=resolve_opening_origin(row)
        assert result.status=="unavailable" and result.issue=="opening_cash_recovery_invalid"


def test_later_evidence_can_reconstruct_history_without_claiming_point_in_time(recovered_data):
    d=recovered_data
    with d.sessions.begin() as db:
        recover(db,d)
        origin=resolve_opening_origin(db.get(Account,d.portfolio),as_of=date(2026,2,1))
        assert origin.status=="recovered" and origin.evidence_recorded_at.date()>date(2026,2,1)
        assert resolve_opening_origin(db.get(Account,d.portfolio),as_of=date(2026,1,1)).status=="unavailable"


def test_recovery_serializes_with_account_deletion(recovered_data):
    d=recovered_data
    with d.sessions.begin() as db:payload=request(db,d)
    barrier=Barrier(2)
    def run(kind):
        barrier.wait()
        try:
            with d.sessions.begin() as db:
                if kind=="recover":return recover(db,d,payload=payload)
                delete_account(db,d.owner,d.portfolio)
                return "deleted"
        except service.RecoveryError as error:return error.status
    with ThreadPoolExecutor(max_workers=2) as pool:outcomes=list(pool.map(run,["recover","delete"]))
    assert outcomes[1]=="deleted" and (isinstance(outcomes[0],dict) or outcomes[0]==404)
    with d.sessions() as db:
        assert db.get(Account,d.portfolio) is None
        result=service.recovery_operation_get(db,d.owner,"recover")
        assert (result is not None)==isinstance(outcomes[0],dict)
