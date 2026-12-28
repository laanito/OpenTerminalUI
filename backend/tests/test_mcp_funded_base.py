"""Remote funded settings on disposable sources; common receipts and live authority."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import update

from backend.agent_tools.funded_base import FundedBases, FundedBaseResult, SCOPES, TOOL, FundedContextUnavailable, FundedSourceChanged, FundedSourceInvalid
from backend.models import PortfolioORM as Account, PortfolioFundedBaseChange as Change, AgentMutationReceipt, AgentMutationEvent, BrainChunkORM
from backend.models.oauth import OAuthGrant
from backend.services import portfolio_funded_base as domain
from backend.services.portfolio_accounts import delete_account
from backend.services.agent_mutations import MutationDenied, MutationConflict, RevisionConflict, MutationOutcomeUnknown
from backend.tests.test_portfolio_funded_base import funded_data, account_data, data, recover  # noqa: F401
from backend.tests.test_portfolio_accounts import seed_research
from backend.tests.test_oauth_store import issue, redeem


@pytest.fixture
def writer(funded_data):
    d=funded_data
    if d.engine.dialect.name=="sqlite":
        for model in (AgentMutationReceipt,AgentMutationEvent):model.__table__.create(d.engine,checkfirst=True)
    d.store.set_client_scopes(client_id=d.client,scopes=list(SCOPES|{"portfolio:base:write","portfolio:currency:write","portfolio:accounts:write","portfolio:cash:evidence","portfolio:cash:evidence:write"}))
    def mint(scopes=None,ids=None):
        grant=d.store.create_grant(owner_id=d.owner,client_id=d.client,name="Synthetic funded setting",scopes=list(SCOPES) if scopes is None else scopes,portfolio_ids=ids)
        return grant,redeem(d,code=issue(d,grant_id=grant)).access_token
    grant,token=mint(ids=[d.portfolio])
    return SimpleNamespace(data=d,grant=grant,token=token,mint=mint,service=FundedBases(d.store))


def request(m,**changes):
    view=m.service.review(m.token,m.data.portfolio)
    assert view.status=="ready"
    return domain.FundedBaseRequest(**(dict(expected_revision=view.settings_revision,source_fingerprint=view.source_fingerprint,
        currency="EUR",reason="Synthetic reviewed setting",intent="reporting_base_setting_only")|changes))


def send(m,op="set",payload=None,token=None,pid=None):
    return m.service.execute(token or m.token,op,pid or m.data.portfolio,payload or request(m))


def test_original_receipt_replay_noop_stale_restore_and_original_lookup(writer):
    m=writer;d=m.data;payload=request(m);seed_research(d)
    first=send(m,payload=payload)
    assert first.receipt.resource_revision==2 and first.receipt.result_code=="updated" and not first.receipt.replayed
    assert first.receipt.target_id!=d.portfolio and str(first.change.portfolio_id)==d.portfolio
    assert first.change.origin.origin_currency=="USD" and first.change.origin.opening_amount==100
    assert send(m,payload=payload).receipt.replayed
    with pytest.raises(MutationConflict):send(m,payload=payload.model_copy(update={"reason":"Different intent"}))
    with pytest.raises(RevisionConflict):send(m,op="stale",payload=payload)
    assert m.service.lookup(m.token,"stale").status=="not_found"
    noop=send(m,op="noop")
    assert noop.receipt.result_code=="unchanged" and noop.receipt.resource_revision==2
    restored=send(m,op="restore",payload=request(m,currency="USD"))
    assert restored.receipt.resource_revision==3
    assert m.service.lookup(m.token,"set").change==first.change
    assert send(m,payload=payload).receipt.committed_at==first.receipt.committed_at
    with d.sessions() as db:
        row=db.get(Account,d.portfolio)
        assert (row.currency,row.starting_cash,row.opening_cash_recorded_currency,row.revision)==("USD",100,"USD",3)
        assert db.query(Change).filter_by(user_id=d.owner).count()==3
        assert db.query(BrainChunkORM).filter_by(user_id=d.owner,source="portfolio").count()==3
    assert not first.indexing_requested and first.indexing_status=="not_checked"


def test_read_review_scope_privacy_missing_and_ineligible(writer):
    m=writer;d=m.data
    ready=m.service.review(m.token,d.portfolio)
    assert ready.status=="ready" and ready.origin.evidence_revision is None
    assert d.store.verify_funded_base_delivery(m.token,tool="portfolio_funded_base_review",result=ready.model_dump(mode="json"))
    for pid in (d.foreign,str(uuid4())):
        view=m.service.review(m.token,pid)
        assert view.status=="not_found" and view.origin is None and view.currency is None
    with d.sessions.begin() as db:
        db.execute(update(Account).where(Account.id==d.portfolio).values(opening_cash_recorded_currency=None))
    assert not d.store.verify_funded_base_delivery(m.token,tool="portfolio_funded_base_review",result=ready.model_dump(mode="json"))
    assert m.service.review(m.token,d.portfolio).status=="unavailable"


@pytest.mark.parametrize("missing",["portfolio:base:funded:write","portfolio:read","connection:read"])
def test_parent_permissions_do_not_expand_old_grants(writer,missing):
    m=writer;payload=request(m);_,access=m.mint(scopes=list(SCOPES-{missing}))
    with pytest.raises(MutationDenied):m.service.review(access,m.data.portfolio)
    with pytest.raises(MutationDenied):send(m,payload=payload,token=access)
    with pytest.raises(MutationDenied):m.service.lookup(access,"set")


@pytest.mark.parametrize("scope",["portfolio:base:write","portfolio:currency:write","portfolio:accounts:write","portfolio:cash:evidence:write"])
def test_other_financial_permissions_do_not_authorize_funded_settings(writer,scope):
    m=writer;_,access=m.mint(scopes=["connection:read","portfolio:read",scope])
    with pytest.raises(MutationDenied):send(m,payload=request(m),token=access)


def test_source_fingerprint_guards_recovered_evidence_without_settings_increment(writer):
    m=writer;d=m.data
    with d.sessions.begin() as db:
        db.execute(update(Account).where(Account.id==d.portfolio).values(opening_cash_recorded_amount=None,
            opening_cash_recorded_currency=None,opening_cash_recorded_at=None))
        recover(db,d,"origin")
    payload=request(m)
    with d.sessions.begin() as db:recover(db,d,"correct","GBP")
    with pytest.raises(FundedSourceChanged):send(m,payload=payload)
    assert m.service.lookup(m.token,"set").status=="not_found"
    first=send(m,op="fresh")
    assert first.change.origin.evidence_revision==2 and first.change.origin.origin_currency=="GBP"
    with d.sessions.begin() as db:recover(db,d,"later","EUR")
    assert m.service.lookup(m.token,"fresh").change==first.change


def test_receipt_recovery_after_source_deletion_and_rotated_grant(writer):
    m=writer;d=m.data;payload=request(m);first=send(m,payload=payload)
    with d.sessions.begin() as db:delete_account(db,d.owner,d.portfolio)
    _,fresh=m.mint()
    assert m.service.lookup(fresh,"set").change==first.change
    assert send(m,payload=payload,token=fresh).receipt.replayed
    with pytest.raises(FundedContextUnavailable):send(m,op="new",payload=payload,token=fresh)
    assert d.store.verify_funded_base_delivery(fresh,tool=TOOL,result=first.model_dump(mode="json"))
    with d.sessions.begin() as db:db.add(Account(id=d.portfolio,user_id=d.other,name="Foreign replacement"))
    assert not d.store.verify_funded_base_delivery(fresh,tool=TOOL,result=first.model_dump(mode="json"))
    with pytest.raises(FundedContextUnavailable):m.service.lookup(fresh,"set")


def test_unselected_foreign_and_global_operation_identity(writer):
    m=writer;d=m.data;payload=request(m)
    _,none=m.mint(ids=[])
    with pytest.raises(MutationDenied):send(m,payload=payload,token=none)
    _,all_owned=m.mint()
    with pytest.raises(FundedContextUnavailable):send(m,payload=payload,pid=d.foreign,token=all_owned)
    send(m,payload=payload)
    with pytest.raises(FundedContextUnavailable):send(m,payload=payload,pid=str(uuid4()))


def test_audit_failure_rolls_back_base_revision_and_manifest(writer,monkeypatch):
    m=writer;d=m.data;payload=request(m)
    def fail(*args,**kwargs):raise RuntimeError("Synthetic receipt failure")
    monkeypatch.setattr(m.service.store,"_audit",fail)
    with pytest.raises(MutationOutcomeUnknown):send(m,payload=payload)
    with d.sessions() as db:
        row=db.get(Account,d.portfolio)
        assert row.currency=="USD" and row.revision==1
        assert db.query(Change).filter_by(user_id=d.owner).count()==0
        assert db.query(AgentMutationReceipt).filter_by(user_id=d.owner).count()==0


def test_internal_only_outcome_cannot_mint_new_common_receipt(writer):
    m=writer;d=m.data;payload=request(m)
    with d.sessions.begin() as db:
        domain.set_funded_base(db,d.owner,d.portfolio,operation_id="set",actor=d.client,request=payload)
    with pytest.raises(MutationConflict):send(m,payload=payload)
    assert m.service.lookup(m.token,"set").status=="not_found"


def test_post_commit_revocation_withholds_acknowledgement(writer,monkeypatch):
    m=writer;d=m.data;payload=request(m);original=m.service.result
    def revoked(token,receipt):
        d.store.revoke_grant(owner_id=d.owner,grant_id=m.grant)
        return original(token,receipt)
    monkeypatch.setattr(m.service,"result",revoked)
    with pytest.raises(MutationDenied):send(m,payload=payload)
    monkeypatch.setattr(m.service,"result",original)
    _,fresh=m.mint()
    assert m.service.lookup(fresh,"set").receipt.resource_revision==2
    assert send(m,payload=payload,token=fresh).receipt.replayed


@pytest.mark.parametrize("change",["revoke","selection","owner","receipt","origin","reason","revision"])
def test_delivery_rechecks_live_original_context_stored_receipt_and_output(writer,change):
    m=writer;d=m.data;first=send(m);result=first.model_dump(mode="json")
    assert d.store.verify_funded_base_delivery(m.token,tool=TOOL,result=result)
    with d.sessions.begin() as db:
        if change=="revoke":db.get(OAuthGrant,m.grant).revoked_at=d.clock[0]
        elif change=="selection":db.get(OAuthGrant,m.grant).portfolio_ids=[]
        elif change=="owner":db.get(Account,d.portfolio).user_id=d.other
        elif change=="receipt":result["receipt"]["committed_at"]+=1
        elif change=="origin":result["change"]["origin"]["origin_currency"]="GBP"
        elif change=="reason":result["change"]["reason"]="Invented output"
        else:result["receipt"]["resource_revision"]+=1
    assert not d.store.verify_funded_base_delivery(m.token,tool=TOOL,result=result)


@pytest.mark.parametrize("same_id",[True,False])
def test_common_store_serializes_retry_and_competing_review(writer,same_id):
    m=writer;payload=request(m);barrier=Barrier(2)
    def run(i):
        barrier.wait()
        try:return send(m,op="same" if same_id else f"op-{i}",payload=payload)
        except RevisionConflict:return None
    with ThreadPoolExecutor(max_workers=2) as pool:out=list(pool.map(run,range(2)))
    if same_id:assert sorted(r.receipt.replayed for r in out)==[False,True]
    else:assert sum(r is not None for r in out)==1


def test_zero_is_not_eligible_and_closed_results_reject_forgery(writer):
    from pydantic import ValidationError
    m=writer;payload=request(m)
    with m.data.sessions.begin() as db:
        db.execute(update(Account).where(Account.id==m.data.portfolio).values(starting_cash=0))
    with pytest.raises(FundedSourceInvalid):send(m,payload=payload)
    with pytest.raises(ValidationError):FundedBaseResult(status="found")


@pytest.mark.asyncio
@pytest.mark.parametrize("mismatch",["operation","account","converted_origin","revoke","selection"])
async def test_server_rechecks_converted_output_and_exact_request_binding(writer,monkeypatch,mismatch):
    from backend.agent_tools import permissions
    from mcp.server import MCPServer
    from mcp.types import CallToolResult
    from mcp.server.mcpserver.exceptions import ToolError
    m=writer;d=m.data;payload=request(m);first=send(m,payload=payload)
    converted=first.model_dump(mode="json")
    args=dict(operation_id="set",portfolio_id=d.portfolio,**payload.model_dump(mode="json"))
    if mismatch=="operation":args["operation_id"]="other"
    elif mismatch=="account":args["portfolio_id"]=str(uuid4())
    elif mismatch=="converted_origin":converted["change"]["origin"]["origin_currency"]="GBP"
    async def principal(store,required):
        return store.verify_access(m.token,resource=store.settings.resource,required_scopes=required)
    async def completed(*args,**kwargs):
        if mismatch in {"revoke","selection"}:
            with d.sessions.begin() as db:
                grant=db.get(OAuthGrant,m.grant)
                if mismatch=="revoke":grant.revoked_at=d.clock[0]
                else:grant.portfolio_ids=[]
        return CallToolResult(content=[],structured_content=converted)
    monkeypatch.setattr(permissions,"principal_for",principal)
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=m.token))
    monkeypatch.setattr(MCPServer,"call_tool",completed)
    server=permissions.ScopedMCPServer("Synthetic funded settings",grant_store=d.store)
    with pytest.raises(ToolError):await server.call_tool(TOOL,args)
    # The original write was committed before conversion, even if acknowledgement is denied.
    with d.sessions() as db:assert db.query(Change).filter_by(user_id=d.owner).count()==1


@pytest.mark.asyncio
async def test_server_review_target_cannot_be_substituted_after_conversion(writer,monkeypatch):
    from backend.agent_tools import permissions
    from mcp.server import MCPServer
    from mcp.types import CallToolResult
    from mcp.server.mcpserver.exceptions import ToolError
    m=writer;review=m.service.review(m.token,m.data.portfolio)
    async def principal(store,required):return store.verify_access(m.token,resource=store.settings.resource,required_scopes=required)
    async def completed(*args,**kwargs):return CallToolResult(content=[],structured_content=review.model_dump(mode="json"))
    monkeypatch.setattr(permissions,"principal_for",principal)
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=m.token))
    monkeypatch.setattr(MCPServer,"call_tool",completed)
    server=permissions.ScopedMCPServer("Synthetic funded review",grant_store=m.data.store)
    with pytest.raises(ToolError):await server.call_tool("portfolio_funded_base_review",{"portfolio_id":str(uuid4())})
