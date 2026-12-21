"""Deletion requires independently consented, unexpired exact-source review."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import select, func, text

from backend.tests.test_oauth_store import data, SETTINGS, REDIRECT, VERIFIER
from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction, BrainChunkORM, AgentMutationReceipt, AgentMutationEvent, PortfolioDeleteReview, NoteORM
from backend.models.oauth import OAuthGrant
from backend.shared.db import Base
from backend.services.oauth.store import challenge_for
from backend.services.agent_mutations import MutationDenied, MutationOutcomeUnknown
from backend.agent_tools.portfolio_deletion import AccountDeletionReviews, ReviewConflict, ReviewRequired
from backend.agent_tools.portfolio_mutations import PortfolioAccountMutations, AccountCreate
from backend.services.portfolio_accounts import update_account, PortfolioUpdateRequest

READ=["connection:read","portfolio:read"]
DELETE=READ+["portfolio:accounts:delete"]
WRITE=READ+["portfolio:accounts:write"]


@pytest.fixture
def deletion(data):
    if data.engine.dialect.name=="sqlite":
        Base.metadata.create_all(data.engine,tables=[m.__table__ for m in (Holding,Transaction,BrainChunkORM,AgentMutationReceipt,AgentMutationEvent,PortfolioDeleteReview,NoteORM)])
    data.store.set_client_scopes(client_id=data.client,scopes=DELETE+["portfolio:accounts:write"])
    def mint(owner=None,ids=None,scopes=None):
        owner=owner or data.owner
        grant=data.store.create_grant(owner_id=owner,client_id=data.client,name="Synthetic delete contract",scopes=scopes or DELETE,portfolio_ids=ids)
        code=data.store.issue_code(owner_id=owner,grant_id=grant,client_id=data.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,challenge=challenge_for(VERIFIER))
        return grant,data.store.redeem_code(code=code,client_id=data.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,verifier=VERIFIER).access_token
    grant,token=mint(ids=[data.portfolio])
    reviews=AccountDeletionReviews(data.store);mutations=PortfolioAccountMutations(data.store)
    with data.sessions.begin() as db:
        h=Holding(portfolio_id=data.portfolio,symbol="SYNTH",shares=1,cost_basis_per_share=100,cost_basis_currency="EUR",notes="Private lot narrative")
        t=Transaction(portfolio_id=data.portfolio,symbol="SYNTH",type="buy",shares=1,price=100,currency="EUR",date="2026-01-02",notes="Private transaction",operation_data={"opening":{"acquisition_date":"2025-12-01"},"request_hash":"PRIVATE"})
        db.add_all([h,t]);db.flush();holding,transaction=h.id,t.id
    def review(access=None,target=None):return reviews.review(access or token,target or data.portfolio)
    def delete(review,op="delete",access=None,target=None):
        return mutations.execute(access or token,"portfolio_delete",op,target or data.portfolio,{"review_id":str(review.review_id)})
    return SimpleNamespace(data=data,mint=mint,grant=grant,token=token,reviews=reviews,mutations=mutations,review=review,delete=delete,holding=holding,transaction=transaction)


def test_exact_review_delete_cascades_and_original_receipts_survive_expiry(deletion):
    m=deletion;d=m.data
    review=m.review()
    assert review.status=="ready" and review.holdings_count==review.transactions_count==1
    assert review.expires_at-review.created_at==600 and not review.source_bodies_included
    assert "PRIVATE" not in review.model_dump_json() and "lot narrative" not in review.model_dump_json()
    with d.sessions() as db:
        manifest=db.get(PortfolioDeleteReview,str(review.review_id))
        assert len(manifest.source_fingerprint)==64 and manifest.used_at is None
    result=m.delete(review)
    assert result.receipt.result_code=="deleted" and result.receipt.resource_revision==review.settings_revision and result.receipt.record_id is None
    with d.sessions() as db:
        assert db.get(Account,d.portfolio) is None and db.get(Holding,m.holding) is None and db.get(Transaction,m.transaction) is None
        assert db.get(PortfolioDeleteReview,str(review.review_id)).used_at is not None
    d.clock[0]+=601
    # Access tokens last 900s. Exact retries skip expiry/source checks and never delete twice.
    replay=m.delete(review)
    assert replay.receipt.replayed and replay.receipt.committed_at==result.receipt.committed_at
    _,fresh=m.mint(ids=None)
    found=PortfolioAccountMutations(d.store).lookup(fresh,"delete")
    assert found.status=="found" and found.receipt.result_code=="deleted"


def test_recovery_invalidates_old_review_and_keeps_audit_after_fresh_delete(deletion):
    from datetime import date
    from backend.models import PortfolioCashRecovery
    from backend.services.portfolio_cash_recovery import review_recovery, recover_opening_cash, RecoveryRequest
    m=deletion;d=m.data
    if d.engine.dialect.name=="sqlite":PortfolioCashRecovery.__table__.create(d.engine,checkfirst=True)
    old=m.review()
    with d.sessions.begin() as db:
        view=review_recovery(db,d.owner,d.portfolio)
        outcome=recover_opening_cash(db,d.owner,d.portfolio,operation_id="synthetic",actor="synthetic",
            request=RecoveryRequest(expected_revision=0,source_fingerprint=view["source_fingerprint"],
                currency="EUR",boundary_date=date(2026,1,1),provenance="PRIVATE-SYNTHETIC",reason="Documented legacy recovery"))
    with pytest.raises(ReviewConflict):m.delete(old)
    fresh=m.review()
    assert fresh.settings_revision==old.settings_revision and "PRIVATE" not in fresh.model_dump_json()
    with d.sessions.begin() as db:db.get(PortfolioDeleteReview,str(fresh.review_id)).fingerprint_version=1
    with pytest.raises(ReviewRequired):m.delete(fresh)
    result=m.delete(m.review())
    assert result.receipt.result_code=="deleted"
    with d.sessions() as db:
        assert db.get(Account,d.portfolio) is None
        assert db.get(PortfolioCashRecovery,outcome["target_id"]).provenance=="PRIVATE-SYNTHETIC"


@pytest.mark.parametrize("change",["account_cash","account_name","opening_origin_amount","opening_origin_currency","opening_origin_time","holding_amount","holding_notes","transaction_fee","transaction_notes","embedded_evidence","added_holding","removed_transaction"])
def test_source_changes_including_narratives_and_json_invalidate_review(deletion,change):
    m=deletion;d=m.data;review=m.review()
    with d.sessions.begin() as db:
        if change=="account_cash":db.get(Account,d.portfolio).starting_cash=1
        elif change=="opening_origin_amount":db.get(Account,d.portfolio).opening_cash_recorded_amount=1
        elif change=="opening_origin_currency":db.get(Account,d.portfolio).opening_cash_recorded_currency="EUR"
        elif change=="opening_origin_time":db.get(Account,d.portfolio).opening_cash_recorded_at=datetime(2026,1,1)
        elif change=="account_name":update_account(db,d.owner,d.portfolio,PortfolioUpdateRequest(name="Changed settings"))
        elif change=="holding_amount":db.get(Holding,m.holding).shares=2
        elif change=="holding_notes":db.get(Holding,m.holding).notes="Changed narrative"
        elif change=="transaction_fee":db.get(Transaction,m.transaction).fees=1
        elif change=="transaction_notes":db.get(Transaction,m.transaction).notes="Changed rationale"
        elif change=="embedded_evidence":db.get(Transaction,m.transaction).operation_data={"opening":{"acquisition_date":"2025-11-01"}}
        elif change=="added_holding":db.add(Holding(portfolio_id=d.portfolio,symbol="OTHER",shares=1))
        else:db.delete(db.get(Transaction,m.transaction))
    with pytest.raises(ReviewConflict):m.delete(review)
    with d.sessions() as db:
        assert db.get(Account,d.portfolio) is not None and db.get(AgentMutationReceipt,(d.owner,"delete")) is None
        assert db.get(PortfolioDeleteReview,str(review.review_id)).used_at is None


def test_wrong_expired_consumed_and_other_owner_reviews_never_authorize_new_deletion(deletion):
    m=deletion;d=m.data;review=m.review()
    missing=review.model_copy(update={"review_id":uuid4()})
    with pytest.raises(ReviewRequired):m.delete(missing)
    with d.sessions.begin() as db:db.get(PortfolioDeleteReview,str(review.review_id)).used_at=d.clock[0]
    with pytest.raises(ReviewRequired):m.delete(review)
    with d.sessions.begin() as db:db.get(PortfolioDeleteReview,str(review.review_id)).used_at=None
    d.clock[0]+=600
    with pytest.raises(ReviewRequired):m.delete(review)
    assert m.mutations.lookup(m.token,"delete").status=="not_found"
    _,other=m.mint(owner=d.other)
    assert m.review(other,d.foreign).status=="ready"  # Foreign account to original owner, owned by this token.
    assert m.review(target=d.foreign).status=="not_found"
    _,all_owned=m.mint()
    with pytest.raises(ReviewRequired):m.delete(missing,access=all_owned)


def test_permissions_are_independent_and_recovery_keeps_original_action_authority(deletion):
    m=deletion;d=m.data
    _,writer=m.mint(scopes=WRITE)
    with pytest.raises(MutationDenied):m.review(writer)
    created=m.mutations.create(writer,"create",AccountCreate(name="Synthetic metadata",currency="USD"))
    with pytest.raises(MutationDenied):m.mutations.lookup(m.token,"create")
    review=m.review();m.delete(review)
    with pytest.raises(MutationDenied):m.mutations.lookup(writer,"delete")
    assert m.mutations.lookup(writer,"create").receipt.target_id==created.receipt.target_id
    for scopes in [READ,["connection:read","portfolio:accounts:delete"]]:
        _,denied=m.mint(scopes=scopes)
        with pytest.raises(MutationDenied):m.mutations.lookup(denied,"delete")


def test_cleanup_preserves_independent_notes_and_other_source_families(deletion):
    m=deletion;d=m.data
    ids=[]
    with d.sessions.begin() as db:
        for source,ref in [("portfolio",d.portfolio),("holding",m.holding),("transaction",m.transaction),("note",d.portfolio)]:
            row=BrainChunkORM(user_id=d.owner,source=source,ref_id=str(uuid4()),symbol="",title="Synthetic",chunk_text="Synthetic",meta_json={"source_ref_id":ref},content_hash="synthetic",dim=2,vector_json=[1.,.5]);db.add(row);db.flush();ids.append(row.id)
        note=NoteORM(user_id=d.owner,context="portfolio",ref_id=d.portfolio,title="Independent note",body="Retain private research")
        db.add(note);db.flush();note_id=note.id
    review=m.review();m.delete(review)
    with d.sessions() as db:
        assert all(db.get(BrainChunkORM,i) is None for i in ids[:3])
        assert db.get(BrainChunkORM,ids[3]) is not None and db.get(NoteORM,note_id) is not None


def test_failure_rolls_back_delete_review_consumption_and_receipt(deletion,monkeypatch):
    m=deletion;d=m.data;review=m.review()
    def fail(*args,**kwargs):raise RuntimeError("PRIVATE_SQL_ERROR")
    monkeypatch.setattr("backend.services.portfolio_accounts.invalidate_account_research",fail)
    with pytest.raises(MutationOutcomeUnknown):m.delete(review)
    with d.sessions() as db:
        assert db.get(Account,d.portfolio) is not None and db.get(Holding,m.holding) is not None
        assert db.get(PortfolioDeleteReview,str(review.review_id)).used_at is None
        assert db.get(AgentMutationReceipt,(d.owner,"delete")) is None


def test_review_bounds_and_admission_never_sample_or_grow_without_limit(deletion,monkeypatch):
    from backend.agent_tools import portfolio_deletion as module
    m=deletion;d=m.data
    monkeypatch.setattr(module,"MAX_HOLDINGS",0)
    assert m.review().status=="scope_too_large"
    monkeypatch.setattr(module,"MAX_HOLDINGS",100)
    monkeypatch.setattr(module,"MAX_SOURCE_CHARS",100)
    assert m.review().status=="scope_too_large"
    monkeypatch.setattr(module,"MAX_SOURCE_CHARS",250000)
    monkeypatch.setattr(module,"MAX_REVIEWS",1)
    assert m.review().status=="ready" and m.review().status=="admission_limited"
    d.clock[0]+=600
    assert m.review().status=="ready"  # Expired manifests pruned transactionally.
    with d.sessions() as db:assert db.scalar(select(func.count()).select_from(PortfolioDeleteReview).where(PortfolioDeleteReview.user_id==d.owner))==1


def test_racing_deletion_retries_return_one_original_receipt(deletion):
    m=deletion;review=m.review();barrier=Barrier(2)
    def run():barrier.wait();return m.delete(review).receipt
    with ThreadPoolExecutor(max_workers=2) as pool:receipts=list(pool.map(lambda _:run(),range(2)))
    assert sum(r.replayed for r in receipts)==1 and len({r.committed_at for r in receipts})==1


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["restriction","revoked","scope_removed"])
async def test_committed_delete_ack_withheld_on_authority_change_but_receipt_survives(deletion,monkeypatch,change):
    from backend.services.oauth.runtime import build_runtime
    from backend.agent_tools import permissions
    from mcp.server.mcpserver.exceptions import ToolError
    m=deletion;d=m.data;review=m.review()
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=m.token))
    monkeypatch.setattr("mcp.server.auth.middleware.auth_context.get_access_token",lambda:SimpleNamespace(token=m.token))
    original=PortfolioAccountMutations.execute
    def execute(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        with d.sessions.begin() as db:
            grant=db.get(OAuthGrant,m.grant)
            if change=="restriction":grant.portfolio_ids=[]
            elif change=="revoked":grant.revoked_at=d.clock[0]
            else:grant.scopes=READ
        return result
    monkeypatch.setattr(PortfolioAccountMutations,"execute",execute)
    runtime=build_runtime(d.sessions,d.store.settings);runtime.store.clock=lambda:d.clock[0]
    with pytest.raises(ToolError,match="SAME operation_id"):
        await runtime.mcp.call_tool("portfolio_delete",{"operation_id":"delivery","portfolio_id":d.portfolio,"review_id":str(review.review_id)})
    with d.sessions() as db:
        assert db.get(Account,d.portfolio) is None and db.get(AgentMutationReceipt,(d.owner,"delivery")) is not None


def test_deletion_consent_requires_parent_and_does_not_expand_existing_grants(data):
    from backend.tests.test_mcp_portfolio_reads import consent_review
    from backend.services.oauth.store import OAuthError
    consent,view,args=consent_review(data)
    data.store.set_client_scopes(client_id=data.client,scopes=DELETE)
    view=consent.review(request_id=args["request_id"],owner_id=data.owner,browser=args["browser"])
    assert "portfolio:accounts:delete" in view.available_scopes and "portfolio:accounts:delete" not in view.scopes
    with pytest.raises(OAuthError):consent.begin_authorization(client_id=data.client,redirect_uri=REDIRECT,resource=SETTINGS.resource,
        scope="connection:read portfolio:accounts:delete",state="synthetic",challenge=challenge_for(VERIFIER),browser="b"*43)
    with pytest.raises(OAuthError):consent.decide(**args,scopes=["connection:read","portfolio:accounts:delete"],portfolio_ids=[data.portfolio])
    consent.decide(**args,scopes=DELETE,portfolio_ids=[data.portfolio])
    with data.sessions() as db:assert "portfolio:accounts:delete" not in db.get(OAuthGrant,data.grant).scopes


def test_review_expiry_during_source_lock_wait_is_rechecked_before_delete(deletion,monkeypatch):
    from backend.agent_tools import portfolio_deletion as module
    m=deletion;review=m.review();original=module.snapshot
    def delayed_snapshot(*args):
        value=original(*args);m.data.clock[0]+=601;return value
    monkeypatch.setattr(module,"snapshot",delayed_snapshot)
    with pytest.raises(ReviewRequired):m.delete(review)
    with m.data.sessions() as db:
        assert db.get(Account,m.data.portfolio) is not None
        assert db.get(PortfolioDeleteReview,str(review.review_id)).used_at is None


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["expired","used","restriction","removed"])
async def test_ready_review_withheld_if_no_longer_usable_at_delivery(deletion,monkeypatch,change):
    from backend.services.oauth.runtime import build_runtime
    from backend.agent_tools import permissions
    from mcp.server.mcpserver.exceptions import ToolError
    m=deletion;d=m.data
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=m.token))
    monkeypatch.setattr("mcp.server.auth.middleware.auth_context.get_access_token",lambda:SimpleNamespace(token=m.token))
    original=AccountDeletionReviews.review
    def review(self,*args,**kwargs):
        value=original(self,*args,**kwargs)
        with d.sessions.begin() as db:
            row=db.get(PortfolioDeleteReview,str(value.review_id))
            if change=="expired":row.expires_at=d.clock[0]
            elif change=="used":row.used_at=d.clock[0]
            elif change=="restriction":db.get(OAuthGrant,m.grant).portfolio_ids=[]
            else:db.delete(row)
        return value
    monkeypatch.setattr(AccountDeletionReviews,"review",review)
    runtime=build_runtime(d.sessions,d.store.settings);runtime.store.clock=lambda:d.clock[0]
    with pytest.raises(ToolError):await runtime.mcp.call_tool("portfolio_delete_review",{"portfolio_id":d.portfolio})
    with d.sessions() as db:assert db.get(Account,d.portfolio) is not None
