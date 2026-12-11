"""Zero-cash account metadata writes, original receipts and live target authority."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select

from backend.tests.test_oauth_store import data, SETTINGS, REDIRECT, VERIFIER
from backend.models import PortfolioORM as Account, PortfolioHoldingORM, PortfolioTransactionORM, BrainChunkORM, AgentMutationReceipt, AgentMutationEvent
from backend.models.oauth import OAuthGrant
from backend.shared.db import Base
from backend.services.oauth.store import challenge_for, OAuthError
from backend.services.agent_mutations import MutationDenied, MutationConflict, RevisionConflict, MutationOutcomeUnknown
from backend.agent_tools.portfolio_mutations import PortfolioAccountMutations, AccountCreate, AccountChanges, AccountNotFound, AccountSourceTooLarge
from backend.services.portfolio_accounts import update_account, delete_account, PortfolioUpdateRequest
from backend.tests.test_mcp_portfolio_reads import consent_review

SCOPES=["connection:read","portfolio:read","portfolio:accounts:write"]


@pytest.fixture
def accounts(data):
    if data.engine.dialect.name=="sqlite":
        Base.metadata.create_all(data.engine,tables=[m.__table__ for m in (PortfolioHoldingORM,PortfolioTransactionORM,BrainChunkORM,AgentMutationReceipt,AgentMutationEvent)])
    data.store.set_client_scopes(client_id=data.client,scopes=SCOPES)
    def mint(owner=None,ids=None,scopes=None):
        owner=owner or data.owner
        grant=data.store.create_grant(owner_id=owner,client_id=data.client,name="Synthetic account writer",scopes=scopes or SCOPES,portfolio_ids=ids)
        code=data.store.issue_code(owner_id=owner,grant_id=grant,client_id=data.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,challenge=challenge_for(VERIFIER))
        pair=data.store.redeem_code(code=code,client_id=data.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,verifier=VERIFIER)
        return grant,pair.access_token
    grant,token=mint(); service=PortfolioAccountMutations(data.store)
    def create(op="create",access=None,**changes):
        return service.create(access or token,op,AccountCreate(**(dict(name="Synthetic account",currency="USD",description="Synthetic mandate")|changes)))
    def edit(target,op="edit",revision=1,access=None,**changes):
        payload=AccountChanges(**changes)
        return service.execute(access or token,"portfolio_update",op,str(target),{"expected_revision":revision,"changes":payload.model_dump(mode="json",exclude_unset=True)})
    return SimpleNamespace(data=data,service=service,grant=grant,token=token,mint=mint,create=create,edit=edit)


def test_create_metadata_edit_noop_and_original_receipt_recovery(accounts):
    m=accounts; created=m.create()
    r=created.receipt
    assert r.result_code=="created" and r.resource_revision==1 and r.record_id is None and not r.replayed
    assert not created.indexing_requested and created.indexing_status=="not_checked"
    replay=m.create().receipt
    assert replay.replayed and replay.target_id==r.target_id and replay.committed_at==r.committed_at
    updated=m.edit(r.target_id,name="Reviewed account",benchmark_symbol=" spy ",description="Reviewed mandate")
    assert updated.receipt.resource_revision==2
    unchanged=m.edit(r.target_id,"unchanged",revision=2,name="   ",description=None,benchmark_symbol=None)
    assert unchanged.receipt.result_code=="unchanged" and unchanged.receipt.resource_revision==2
    original=PortfolioAccountMutations(m.data.store).lookup(m.token,"create")
    assert original.status=="found" and original.receipt.resource_revision==1 and original.receipt.replayed
    with m.data.sessions() as db:
        row=db.get(Account,r.target_id)
        assert (row.name,row.description,row.benchmark_symbol,row.currency,row.starting_cash)==("Reviewed account","Reviewed mandate","SPY","USD",0)
        assert db.scalar(select(func.count()).select_from(PortfolioHoldingORM).where(PortfolioHoldingORM.portfolio_id==r.target_id))==0
        assert db.scalar(select(func.count()).select_from(PortfolioTransactionORM).where(PortfolioTransactionORM.portfolio_id==r.target_id))==0
    assert m.create().receipt.resource_revision==1
    assert m.service.lookup(m.token,"absent").status=="not_found"


def test_conflicts_keep_original_arguments_and_do_not_commit_stale_requests(accounts):
    m=accounts;r=m.create().receipt
    with pytest.raises(MutationConflict):m.create(description="Different payload")
    edited=m.edit(r.target_id,description="New mandate")
    with pytest.raises(RevisionConflict):m.edit(r.target_id,"stale",description="Old mandate")
    assert m.service.lookup(m.token,"stale").status=="not_found"
    assert m.edit(r.target_id,description="New mandate").receipt.replayed
    with pytest.raises(MutationConflict):m.edit(r.target_id,"create",revision=2,description="Cross action")
    assert m.edit(r.target_id,"clear",revision=edited.receipt.resource_revision,description="",benchmark_symbol=" ").receipt.resource_revision==3
    with m.data.sessions() as db:
        row=db.get(Account,r.target_id); assert row.description=="" and row.benchmark_symbol is None


def test_selected_accounts_can_edit_but_cannot_expand_access(accounts):
    m=accounts;_,selected=m.mint(ids=[m.data.portfolio])
    assert m.edit(m.data.portfolio,access=selected,name="Selected metadata").receipt.result_code=="updated"
    with pytest.raises(MutationDenied):m.create("denied-create",access=selected)
    assert m.service.lookup(selected,"denied-create").status=="not_found"
    created=m.create("all-owned-create")
    with pytest.raises(MutationDenied):m.service.lookup(selected,"all-owned-create")
    _,reviewed=m.mint(ids=[created.receipt.target_id])
    assert m.service.lookup(reviewed,"all-owned-create").receipt.replayed
    assert m.create("all-owned-create",access=reviewed).receipt.replayed
    _,denied=m.mint(ids=[])
    with pytest.raises(MutationDenied):m.edit(m.data.portfolio,"denied-edit",access=denied,name="No")


def test_receipts_survive_deletion_and_grant_rotation_without_recreating_source(accounts):
    m=accounts;r=m.create().receipt
    changed=m.edit(r.target_id,name="Reviewed")
    with m.data.sessions.begin() as db:delete_account(db,m.data.owner,r.target_id,expected_revision=2)
    _,replacement=m.mint()
    assert m.create(access=replacement).receipt.replayed
    assert m.edit(r.target_id,access=replacement,name="Reviewed").receipt.replayed
    assert m.service.lookup(replacement,"edit").receipt.resource_revision==changed.receipt.resource_revision
    with m.data.sessions() as db:assert db.get(Account,r.target_id) is None
    with pytest.raises(AccountNotFound):m.edit(r.target_id,"missing-source",revision=2,access=replacement,name="No recreation")
    with m.data.sessions.begin() as db:db.add(Account(id=r.target_id,user_id=m.data.other,name="Different owner"))
    with pytest.raises(AccountNotFound):m.service.lookup(replacement,"create")


def test_owner_scope_restriction_revocation_and_current_ceiling(accounts):
    m=accounts;r=m.create().receipt
    _,other=m.mint(owner=m.data.other)
    assert m.service.lookup(other,"create").status=="not_found"
    with pytest.raises(AccountNotFound):m.edit(r.target_id,access=other,name="Not mine")
    for scopes in [["connection:read"],["connection:read","portfolio:read"],["connection:read","portfolio:accounts:write"]]:
        _,denied=m.mint(scopes=scopes)
        with pytest.raises(MutationDenied):m.create("denied",access=denied)
        with pytest.raises(MutationDenied):m.service.lookup(denied,"create")
    with m.data.sessions.begin() as db:db.get(OAuthGrant,m.grant).portfolio_ids=[]
    with pytest.raises(MutationDenied):m.create()
    with m.data.sessions.begin() as db:
        grant=db.get(OAuthGrant,m.grant);grant.portfolio_ids=None;grant.revoked_at=m.data.clock[0]
    with pytest.raises(MutationDenied):m.service.lookup(m.token,"create")
    _,fresh=m.mint()
    assert m.service.lookup(fresh,"create").status=="found"
    m.data.store.set_client_scopes(client_id=m.data.client,scopes=["connection:read","portfolio:read"])
    with pytest.raises(MutationDenied):m.service.lookup(fresh,"create")


def test_shared_rest_writer_conflicts_and_financial_settings_are_untouched(accounts):
    m=accounts
    with m.data.sessions.begin() as db:
        row=db.get(Account,m.data.portfolio);row.starting_cash=1234;row.currency="EUR"
    with m.data.sessions() as db:before=db.get(Account,m.data.portfolio).revision
    with m.data.sessions.begin() as db:update_account(db,m.data.owner,m.data.portfolio,PortfolioUpdateRequest(name="REST metadata",expected_revision=before))
    with pytest.raises(RevisionConflict):m.edit(m.data.portfolio,"stale-rest",revision=before,name="Old review")
    updated=m.edit(m.data.portfolio,revision=before+1,description="New mandate")
    with m.data.sessions() as db:
        row=db.get(Account,m.data.portfolio)
        assert row.currency=="EUR" and row.starting_cash==1234 and row.revision==updated.receipt.resource_revision
    for changes in [{"currency":"USD"},{"starting_cash":0},{"delete":True},{"user_id":m.data.other}]:
        with pytest.raises(ValidationError):AccountChanges(**changes)
    with pytest.raises(ValidationError):AccountChanges()
    with pytest.raises(ValidationError):AccountCreate(name="No unit")
    with pytest.raises(ValidationError):AccountCreate(name="   ",currency="USD")
    with pytest.raises(ValidationError):AccountCreate(name="Funded",currency="USD",starting_cash=1)


def test_name_mandate_cleanup_is_atomic_scoped_and_not_repeated(accounts,monkeypatch):
    m=accounts;r=m.create().receipt
    def seed(owner,source,ref):
        with m.data.sessions.begin() as db:
            row=BrainChunkORM(user_id=owner,source=source,ref_id=str(uuid4()),symbol="",title="Synthetic",chunk_text="Synthetic",meta_json={"source_ref_id":ref},content_hash="synthetic",dim=2,vector_json=[1.,.5])
            db.add(row);db.flush();return row.id
    old=seed(m.data.owner,"portfolio",r.target_id);other=seed(m.data.other,"portfolio",r.target_id);different=seed(m.data.owner,"note",r.target_id)
    m.edit(r.target_id,description="Reviewed mandate")
    with m.data.sessions() as db:
        assert db.get(BrainChunkORM,old) is None
        assert db.get(BrainChunkORM,other) is not None and db.get(BrainChunkORM,different) is not None
    fresh=seed(m.data.owner,"portfolio",r.target_id)
    m.edit(r.target_id,description="Reviewed mandate")  # Exact replay must not invalidate newly indexed evidence.
    m.edit(r.target_id,"benchmark",revision=2,benchmark_symbol="SPY")
    with m.data.sessions() as db:assert db.get(BrainChunkORM,fresh) is not None
    def fail(*args,**kwargs):raise RuntimeError("PRIVATE_SQL_ERROR")
    monkeypatch.setattr("backend.services.portfolio_accounts.invalidate_account_research",fail)
    with pytest.raises(MutationOutcomeUnknown):m.edit(r.target_id,"rollback",revision=3,description="Not committed")
    assert m.service.lookup(m.token,"rollback").status=="not_found"
    with m.data.sessions() as db:assert db.get(Account,r.target_id).description=="Reviewed mandate"


def test_oversized_legacy_mandate_is_not_materialized_or_modified(accounts):
    m=accounts
    with m.data.sessions.begin() as db:db.get(Account,m.data.portfolio).description="á"*50000
    with m.data.sessions() as db:revision=db.get(Account,m.data.portfolio).revision
    with pytest.raises(AccountSourceTooLarge):m.edit(m.data.portfolio,revision=revision,name="No truncation")
    assert m.service.lookup(m.token,"edit").status=="not_found"


def test_concurrent_create_retries_and_competing_settings_edits(accounts):
    m=accounts;barrier=Barrier(2)
    def create():barrier.wait();return m.create().receipt
    with ThreadPoolExecutor(max_workers=2) as pool:receipts=list(pool.map(lambda _:create(),range(2)))
    assert len({r.target_id for r in receipts})==1 and sum(r.replayed for r in receipts)==1
    target=receipts[0].target_id;barrier=Barrier(2)
    def edit(index):
        barrier.wait()
        try:return m.edit(target,f"edit-{index}",name=f"Reviewed {index}").receipt.result_code
        except RevisionConflict:return "conflict"
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(edit,range(2)))
    assert sorted(results)==["conflict","updated"]


def test_account_edit_consent_requires_parent_and_does_not_expand_old_grants(data):
    consent,view,args=consent_review(data)
    data.store.set_client_scopes(client_id=data.client,scopes=SCOPES)
    view=consent.review(request_id=args["request_id"],owner_id=data.owner,browser=args["browser"])
    assert "portfolio:accounts:write" in view.available_scopes and "portfolio:accounts:write" not in view.scopes
    with pytest.raises(OAuthError):consent.begin_authorization(client_id=data.client,redirect_uri=REDIRECT,resource=SETTINGS.resource,
        scope="connection:read portfolio:accounts:write",state="synthetic",challenge=challenge_for(VERIFIER),browser="b"*43)
    with pytest.raises(OAuthError):consent.decide(**args,scopes=["connection:read","portfolio:accounts:write"],portfolio_ids=[data.portfolio])
    consent.decide(**args,scopes=SCOPES,portfolio_ids=[data.portfolio])
    with data.sessions() as db:assert "portfolio:accounts:write" not in db.get(OAuthGrant,data.grant).scopes


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["account_transfer","restriction","revoked","source_deleted"])
async def test_delivery_checks_receipt_target_after_commit_and_explains_recovery(accounts,monkeypatch,change):
    from backend.services.oauth.runtime import build_runtime
    from backend.agent_tools import permissions
    from mcp.server.mcpserver.exceptions import ToolError
    m=accounts;d=m.data
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=m.token))
    monkeypatch.setattr("mcp.server.auth.middleware.auth_context.get_access_token",lambda:SimpleNamespace(token=m.token))
    original=PortfolioAccountMutations.execute
    def mutate_then_change(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        with d.sessions.begin() as db:
            if change=="account_transfer":db.get(Account,d.portfolio).user_id=d.other
            elif change=="restriction":db.get(OAuthGrant,m.grant).portfolio_ids=[]
            elif change=="revoked":db.get(OAuthGrant,m.grant).revoked_at=d.clock[0]
            else:delete_account(db,d.owner,d.portfolio)
        return result
    monkeypatch.setattr(PortfolioAccountMutations,"execute",mutate_then_change)
    runtime=build_runtime(d.sessions,d.store.settings);runtime.store.clock=lambda:d.clock[0]
    args={"operation_id":"delivery","portfolio_id":d.portfolio,"expected_revision":1,"changes":{"description":"Reviewed mandate"}}
    if change=="source_deleted":
        result=await runtime.mcp.call_tool("portfolio_update",args)
        assert result.structured_content["receipt"]["result_code"]=="updated"
    else:
        with pytest.raises(ToolError,match="SAME operation_id"):await runtime.mcp.call_tool("portfolio_update",args)
    with d.sessions() as db:assert db.get(AgentMutationReceipt,(d.owner,"delivery")) is not None  # Committed even when acknowledgement withheld.
