"""Receipt-backed positive opening creation; fully remote synthetic lifecycle."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import select

from backend.tests.test_mcp_portfolio_accounts import accounts, data  # noqa: F401
from backend.agent_tools.portfolio_mutations import FundedAccountCreate, AccountNotFound, AccountCreate
from backend.agent_tools.funded_base import FundedBases
from backend.models import PortfolioORM as Account, PortfolioHoldingORM, PortfolioTransactionORM, PortfolioFundedBaseChange, AgentMutationReceipt
from backend.models.oauth import OAuthGrant
from backend.services.agent_mutations import MutationDenied, MutationConflict, MutationOutcomeUnknown, RevisionConflict
from backend.services.portfolio_accounts import delete_account
from backend.services.portfolio_funded_base import FundedBaseRequest

SCOPES=["connection:read","portfolio:read","portfolio:accounts:funded:create"]


@pytest.fixture
def funded_accounts(accounts):
    m=accounts;d=m.data
    d.store.set_client_scopes(client_id=d.client,scopes=SCOPES+["portfolio:accounts:write","portfolio:accounts:delete","portfolio:base:funded:write"])
    grant,token=m.mint(scopes=SCOPES)
    def create(op="funded-create",access=None,**changes):
        payload=FundedAccountCreate(**(dict(name="SYNTH-MCP funded base test",currency="USD",starting_cash=100,
            description="Synthetic funded-base settings test only")|changes))
        return m.service.create_funded(access or token,op,payload)
    return SimpleNamespace(parent=m,data=d,service=m.service,token=token,grant=grant,create=create,mint=m.mint)


def test_creation_captures_native_origin_without_ledger_or_existing_account_edits(funded_accounts):
    m=funded_accounts;d=m.data
    with d.sessions() as db:existing=db.execute(select(Account.__table__).where(Account.id==d.portfolio)).one()
    first=m.create();r=first.receipt
    assert r.tool=="portfolio_create_funded" and r.result_code=="created" and r.resource_revision==1
    assert r.record_id is None and not r.replayed and r.target_id not in {d.portfolio,d.foreign}
    assert first.financial_effect=="recorded_positive_opening_balance_creation_not_cash_transfer_or_verified_funding"
    assert not first.indexing_requested and first.indexing_status=="not_checked"
    with d.sessions() as db:
        row=db.get(Account,r.target_id)
        assert (row.starting_cash,row.currency,row.revision)==(100,"USD",1)
        assert (row.opening_cash_recorded_amount,row.opening_cash_recorded_currency)==(100,"USD")
        assert row.opening_cash_recorded_at==row.created_at and row.opening_cash_recovery_id is None
        assert db.query(PortfolioHoldingORM).filter_by(portfolio_id=row.id).count()==0
        assert db.query(PortfolioTransactionORM).filter_by(portfolio_id=row.id).count()==0
        assert db.execute(select(Account.__table__).where(Account.id==d.portfolio)).one()==existing
    replay=m.create().receipt
    assert replay.replayed and replay.target_id==r.target_id and replay.committed_at==r.committed_at
    assert m.service.lookup(m.token,"funded-create").receipt.resource_revision==1
    with pytest.raises(MutationDenied):m.service.lookup(m.parent.token,"funded-create")
    with pytest.raises(MutationConflict):m.create(starting_cash=101)


def test_remote_creation_then_funded_base_journey_needs_no_fixture_patching(funded_accounts):
    m=funded_accounts;d=m.data
    if d.engine.dialect.name=="sqlite":PortfolioFundedBaseChange.__table__.create(d.engine,checkfirst=True)
    _,token=m.mint(scopes=SCOPES+["portfolio:base:funded:write"])
    created=m.create(access=token);pid=created.receipt.target_id
    bases=FundedBases(d.store)
    view=bases.review(token,pid)
    assert view.status=="ready" and view.origin.origin_status=="recorded" and view.origin.opening_amount==100
    def setting(view,currency):return FundedBaseRequest(expected_revision=view.settings_revision,
        source_fingerprint=view.source_fingerprint,currency=currency,reason="Synthetic settings test",intent="reporting_base_setting_only")
    original=setting(view,"EUR")
    eur=bases.execute(token,"eur",pid,original)
    assert eur.receipt.resource_revision==2
    assert bases.execute(token,"eur",pid,original).receipt.replayed
    with pytest.raises(RevisionConflict):bases.execute(token,"stale",pid,original)
    assert bases.lookup(token,"stale").status=="not_found"
    noop=bases.execute(token,"noop",pid,setting(bases.review(token,pid),"EUR"))
    assert noop.receipt.result_code=="unchanged" and noop.receipt.resource_revision==2
    restored=bases.execute(token,"restore",pid,setting(bases.review(token,pid),"USD"))
    assert restored.receipt.resource_revision==3
    assert bases.lookup(token,"eur").change==eur.change
    assert m.create(access=token).receipt.resource_revision==1
    with d.sessions() as db:
        row=db.get(Account,pid)
        assert row.currency=="USD" and row.starting_cash==100 and row.revision==3
        assert row.opening_cash_recorded_amount==100 and row.opening_cash_recorded_currency=="USD"
        assert row.opening_cash_recorded_at==row.created_at
        assert db.query(PortfolioTransactionORM).filter_by(portfolio_id=pid).count()==0


@pytest.mark.parametrize("amount",[0,-1,float("inf"),float("nan"),True,"100",None])
def test_positive_finite_explicit_money_is_required(funded_accounts,amount):
    with pytest.raises(ValidationError):funded_accounts.create(starting_cash=amount)


def test_independent_permission_does_not_expand_zero_create_or_edits(funded_accounts):
    m=funded_accounts
    with pytest.raises(MutationDenied):m.create(access=m.parent.token)
    _,base_only=m.mint(scopes=["connection:read","portfolio:read","portfolio:base:funded:write"])
    with pytest.raises(MutationDenied):m.create(access=base_only)
    with pytest.raises(MutationDenied):m.service.create(m.token,"zero",AccountCreate(name="No expansion",currency="USD"))
    with pytest.raises(MutationDenied):m.parent.edit(m.data.portfolio,access=m.token,name="No expansion")
    for missing in SCOPES:
        _,denied=m.mint(scopes=[s for s in SCOPES if s!=missing])
        with pytest.raises(MutationDenied):m.create(access=denied)
        with pytest.raises(MutationDenied):m.service.lookup(denied,"funded-create")


def test_selected_accounts_cannot_create_but_exact_authorized_replay_is_safe(funded_accounts):
    m=funded_accounts
    _,selected=m.mint(scopes=SCOPES,ids=[m.data.portfolio])
    with pytest.raises(MutationDenied):m.create(access=selected)
    first=m.create()
    _,selected=m.mint(scopes=SCOPES,ids=[first.receipt.target_id])
    assert m.create(access=selected).receipt.replayed
    assert m.service.lookup(selected,"funded-create").status=="found"
    with pytest.raises(MutationDenied):m.create("another",access=selected)


def test_original_receipt_after_deletion_never_recreates_account(funded_accounts):
    m=funded_accounts;r=m.create().receipt
    with m.data.sessions.begin() as db:delete_account(db,m.data.owner,r.target_id)
    _,fresh=m.mint(scopes=SCOPES)
    assert m.create(access=fresh).receipt.replayed
    assert m.service.lookup(fresh,"funded-create").receipt.target_id==r.target_id
    assert m.data.store.verify_funded_creation_delivery(fresh,receipt=r.model_dump(mode="json"),operation_id="funded-create")
    with m.data.sessions.begin() as db:
        assert db.get(Account,r.target_id) is None
        db.add(Account(id=r.target_id,user_id=m.data.other,name="Foreign replacement"))
    with pytest.raises(AccountNotFound):m.service.lookup(fresh,"funded-create")
    assert not m.data.store.verify_funded_creation_delivery(fresh,receipt=r.model_dump(mode="json"),operation_id="funded-create")


def test_receipt_audit_failure_rolls_back_creation_and_capture(funded_accounts,monkeypatch):
    m=funded_accounts;d=m.data
    with d.sessions() as db:before=db.query(Account).filter_by(user_id=d.owner).count()
    def fail(*args,**kwargs):raise RuntimeError("Synthetic receipt failure")
    monkeypatch.setattr(m.service.stores["portfolio_create_funded"],"_audit",fail)
    with pytest.raises(MutationOutcomeUnknown):m.create()
    with d.sessions() as db:
        assert db.query(Account).filter_by(user_id=d.owner).count()==before
        assert db.query(AgentMutationReceipt).filter_by(user_id=d.owner).count()==0


@pytest.mark.parametrize("change",["revoke","selection","owner","operation","receipt"])
def test_delivery_requires_original_scope_selection_owner_and_stored_receipt(funded_accounts,change):
    m=funded_accounts;d=m.data;r=m.create().receipt;result=r.model_dump(mode="json");operation="funded-create"
    assert d.store.verify_funded_creation_delivery(m.token,receipt=result,operation_id=operation)
    with d.sessions.begin() as db:
        if change=="revoke":db.get(OAuthGrant,m.grant).revoked_at=d.clock[0]
        elif change=="selection":db.get(OAuthGrant,m.grant).portfolio_ids=[]
        elif change=="owner":db.get(Account,r.target_id).user_id=d.other
        elif change=="operation":operation="other"
        else:result["committed_at"]+=1
    assert not d.store.verify_funded_creation_delivery(m.token,receipt=result,operation_id=operation)


def test_exact_concurrent_retries_create_one_account(funded_accounts):
    m=funded_accounts;barrier=Barrier(2)
    def run(_):barrier.wait();return m.create().receipt
    with ThreadPoolExecutor(max_workers=2) as pool:out=list(pool.map(run,range(2)))
    assert sorted(r.replayed for r in out)==[False,True] and out[0].target_id==out[1].target_id


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["operation","receipt","semantics","revoked_scope"])
async def test_converted_creation_ack_requires_original_action_and_requested_receipt(funded_accounts,monkeypatch,change):
    from backend.agent_tools import permissions
    from mcp.server import MCPServer
    from mcp.types import CallToolResult
    from mcp.server.mcpserver.exceptions import ToolError
    m=funded_accounts;result=m.create().model_dump(mode="json")
    args=dict(operation_id="funded-create",name="SYNTH-MCP funded base test",currency="USD",starting_cash=100,
        description="Synthetic funded-base settings test only")
    if change=="operation":args["operation_id"]="other"
    elif change=="receipt":result["receipt"]["committed_at"]+=1
    elif change=="semantics":result["financial_effect"]="verified_real_cash_transfer"
    async def principal(store,required):return store.verify_access(m.token,resource=store.settings.resource,required_scopes=required)
    async def completed(*args,**kwargs):
        if change=="revoked_scope":
            with m.data.sessions.begin() as db:db.get(OAuthGrant,m.grant).scopes=["connection:read","portfolio:read","portfolio:accounts:write"]
        return CallToolResult(content=[],structured_content=result)
    monkeypatch.setattr(permissions,"principal_for",principal)
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=m.token))
    monkeypatch.setattr(MCPServer,"call_tool",completed)
    server=permissions.ScopedMCPServer("Synthetic funded account creation",grant_store=m.data.store)
    with pytest.raises(ToolError):await server.call_tool("portfolio_create_funded",args)
    with m.data.sessions() as db:assert db.query(Account).filter_by(name="SYNTH-MCP funded base test",user_id=m.data.owner).count()==1
