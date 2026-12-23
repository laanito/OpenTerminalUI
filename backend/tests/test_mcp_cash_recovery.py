"""Remote cash evidence uses shared mutation admission/receipts, never live data."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier
from types import SimpleNamespace

import pytest
from sqlalchemy import update

from backend.agent_tools.cash_recovery import CashRecoveries, SCOPES, TOOL, CashSourceChanged, CashSourceInvalid, CashContextUnavailable
from backend.models import PortfolioORM as Account, PortfolioCashRecovery as Recovery, AgentMutationReceipt, AgentMutationEvent, BrainChunkORM
from backend.models.oauth import OAuthGrant
from backend.services.portfolio_cash_recovery import RecoveryRequest, review_recovery
from backend.services.portfolio_accounts import delete_account
from backend.services.agent_mutations import MutationDenied, MutationConflict, RevisionConflict, MutationOutcomeUnknown
from backend.tests.test_portfolio_cash_recovery import recovered_data, account_data, data  # noqa: F401
from backend.tests.test_portfolio_accounts import seed_research
from backend.tests.test_oauth_store import issue, redeem


@pytest.fixture
def writer(recovered_data):
    d=recovered_data
    if d.engine.dialect.name=="sqlite":
        for model in (AgentMutationReceipt,AgentMutationEvent):model.__table__.create(d.engine,checkfirst=True)
    d.store.set_client_scopes(client_id=d.client,scopes=list(SCOPES|{"portfolio:base:write","portfolio:currency:write","portfolio:accounts:write"}))
    def mint(scopes=None,ids=None):
        grant=d.store.create_grant(owner_id=d.owner,client_id=d.client,name="Synthetic cash recovery",scopes=scopes or list(SCOPES),portfolio_ids=ids)
        return grant,redeem(d,code=issue(d,grant_id=grant)).access_token
    grant,token=mint(ids=[d.portfolio])
    return SimpleNamespace(data=d,grant=grant,token=token,mint=mint,service=CashRecoveries(d.store))


def request(m,**changes):
    d=m.data
    with d.sessions.begin() as db:view=review_recovery(db,d.owner,d.portfolio)
    return RecoveryRequest(**(dict(expected_revision=view["evidence_revision"],source_fingerprint=view["source_fingerprint"],
        currency="EUR",boundary_date=date(2026,1,2),provenance="PRIVATE statement",reason="PRIVATE documented recovery")|changes))


def send(m,op="recover",payload=None,token=None,pid=None):
    return m.service.execute(token or m.token,op,pid or m.data.portfolio,payload or request(m))


def test_original_receipt_replay_noop_correction_and_recovery(writer):
    m=writer;d=m.data;payload=request(m);seed_research(d)
    with d.sessions() as db:settings_revision=db.get(Account,d.portfolio).revision
    first=send(m,payload=payload)
    assert first.receipt.result_code=="updated" and first.receipt.resource_revision==1 and not first.receipt.replayed
    assert first.change.before is None and first.change.after.currency=="EUR" and first.change.after.amount==100
    assert first.receipt.target_id!=d.portfolio and str(first.change.portfolio_id)==d.portfolio
    assert send(m,payload=payload).receipt.replayed
    with pytest.raises(MutationConflict):send(m,payload=payload.model_copy(update={"reason":"Changed intent"}))
    with pytest.raises(RevisionConflict):send(m,op="stale",payload=payload)
    assert m.service.lookup(m.token,"stale").status=="not_found"
    noop=send(m,op="noop")
    assert noop.receipt.result_code=="unchanged" and noop.receipt.resource_revision==1
    assert noop.change.before==noop.change.after==first.change.after
    later=send(m,op="later",payload=request(m,currency="GBP",reason="Documented correction"))
    assert later.receipt.resource_revision==2 and later.change.before==first.change.after
    found=m.service.lookup(m.token,"recover")
    assert found.change==first.change and found.receipt.resource_revision==1 and found.receipt.replayed
    assert send(m,payload=payload).receipt.committed_at==first.receipt.committed_at
    with d.sessions() as db:
        row=db.get(Account,d.portfolio)
        assert row.starting_cash==100 and row.currency=="USD" and row.revision==settings_revision
        assert row.opening_cash_recorded_currency is None
        assert db.query(Recovery).filter_by(user_id=d.owner).count()==3
    assert not first.indexing_requested and first.indexing_status=="not_checked"


def test_receipts_survive_deletion_and_rotated_grant(writer):
    m=writer;d=m.data;payload=request(m);first=send(m,payload=payload)
    with d.sessions.begin() as db:delete_account(db,d.owner,d.portfolio)
    _,fresh=m.mint()
    assert m.service.lookup(fresh,"recover").change==first.change
    assert send(m,payload=payload,token=fresh).receipt.replayed
    with pytest.raises(CashContextUnavailable):send(m,op="new",payload=payload,token=fresh)
    assert d.store.verify_cash_recovery_delivery(fresh,tool=TOOL,result=first.model_dump(mode="json"))


@pytest.mark.parametrize("missing",["portfolio:cash:evidence:write","portfolio:cash:evidence","portfolio:read"])
def test_scope_dependencies_do_not_expand_old_grants(writer,missing):
    m=writer;payload=request(m);send(m,payload=payload)
    _,access=m.mint(scopes=list(SCOPES-{missing}))
    with pytest.raises(MutationDenied):send(m,payload=payload,token=access)
    with pytest.raises(MutationDenied):m.service.lookup(access,"recover")


@pytest.mark.parametrize("scope",["portfolio:base:write","portfolio:currency:write","portfolio:accounts:write"])
def test_other_financial_grants_do_not_authorize_recovery(writer,scope):
    m=writer;_,access=m.mint(scopes=["connection:read","portfolio:read",scope])
    with pytest.raises(MutationDenied):send(m,payload=request(m),token=access)


def test_unselected_foreign_and_unadvanced_source_guard(writer):
    m=writer;d=m.data;payload=request(m)
    _,access=m.mint(ids=[])
    with pytest.raises(MutationDenied):send(m,payload=payload,token=access)
    _,all_owned=m.mint()
    with pytest.raises(CashContextUnavailable):send(m,payload=payload,pid=d.foreign,token=all_owned)
    with d.sessions.begin() as db:db.execute(update(Account).where(Account.id==d.portfolio).values(starting_cash=101))
    with pytest.raises(CashSourceChanged):send(m,payload=payload)
    assert m.service.lookup(m.token,"recover").status=="not_found"


def test_receipt_audit_failure_rolls_back_domain_and_owned_index(writer,monkeypatch):
    m=writer;d=m.data;seed_research(d);payload=request(m)
    def fail(*_args,**_kwargs):raise RuntimeError("Synthetic receipt failure")
    monkeypatch.setattr(m.service.store,"_audit",fail)
    with pytest.raises(MutationOutcomeUnknown):send(m,payload=payload)
    with d.sessions() as db:
        assert db.get(Account,d.portfolio).opening_cash_recovery_id is None
        assert db.query(Recovery).filter_by(user_id=d.owner).count()==0
        assert db.query(AgentMutationReceipt).filter_by(user_id=d.owner).count()==0
        assert db.query(BrainChunkORM).filter_by(user_id=d.owner,source="portfolio").count()==3


def test_internal_outcome_is_not_adopted_as_a_fresh_mcp_receipt(writer):
    from backend.services.portfolio_cash_recovery import recover_opening_cash
    m=writer;d=m.data;payload=request(m)
    with d.sessions.begin() as db:
        recover_opening_cash(db,d.owner,d.portfolio,operation_id="recover",actor=d.client,request=payload)
    with pytest.raises(MutationConflict):send(m,payload=payload)
    assert m.service.lookup(m.token,"recover").status=="not_found"
    with d.sessions() as db:
        assert db.query(Recovery).filter_by(user_id=d.owner).count()==1
        assert db.query(AgentMutationReceipt).filter_by(user_id=d.owner).count()==0


def test_post_commit_revocation_withholds_ack_but_original_receipt_recovers(writer,monkeypatch):
    m=writer;d=m.data;payload=request(m);original=m.service.result
    def revoked(token,receipt):
        d.store.revoke_grant(owner_id=d.owner,grant_id=m.grant)
        return original(token,receipt)
    monkeypatch.setattr(m.service,"result",revoked)
    with pytest.raises(MutationDenied):send(m,payload=payload)
    monkeypatch.setattr(m.service,"result",original)
    _,fresh=m.mint()
    found=m.service.lookup(fresh,"recover")
    assert found.receipt.result_code=="updated" and found.receipt.resource_revision==1
    assert send(m,payload=payload,token=fresh).receipt.replayed
    with d.sessions() as db:assert db.query(Recovery).filter_by(user_id=d.owner).count()==1


@pytest.mark.parametrize("change",["revoke","selection","owner","tampered_receipt","tampered_evidence"])
def test_delivery_rechecks_original_context_and_receipt(writer,change):
    m=writer;d=m.data;first=send(m);result=first.model_dump(mode="json")
    assert d.store.verify_cash_recovery_delivery(m.token,tool=TOOL,result=result)
    with d.sessions.begin() as db:
        if change=="revoke":db.get(OAuthGrant,m.grant).revoked_at=d.clock[0]
        elif change=="selection":db.get(OAuthGrant,m.grant).portfolio_ids=[]
        elif change=="owner":db.get(Account,d.portfolio).user_id=d.other
        elif change=="tampered_receipt":result["receipt"]["committed_at"]+=1
        else:result["change"]["after"]["reason"]="Invented output"
    assert not d.store.verify_cash_recovery_delivery(m.token,tool=TOOL,result=result)


@pytest.mark.parametrize("same_id",[True,False])
def test_concurrent_retries_and_competing_revisions(writer,same_id):
    m=writer;payload=request(m);barrier=Barrier(2)
    def run(i):
        barrier.wait()
        try:return send(m,op="same" if same_id else f"op-{i}",payload=payload)
        except RevisionConflict:return None
    with ThreadPoolExecutor(max_workers=2) as pool:out=list(pool.map(run,range(2)))
    if same_id:assert sorted(r.receipt.replayed for r in out)==[False,True]
    else:assert sum(r is not None for r in out)==1
    with m.data.sessions() as db:assert db.query(Recovery).filter_by(user_id=m.data.owner).count()==1
