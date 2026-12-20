"""Zero-opening settings, independent authority and original-result recovery."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from backend.agent_tools.base_currency import BaseCurrencies, SCOPES, BaseOpeningNotZero
from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction, PortfolioBaseCurrencyManifest as Manifest, AgentMutationReceipt, AgentMutationEvent, BrainChunkORM
from backend.models.oauth import OAuthGrant
from backend.services.agent_mutations import MutationDenied, MutationConflict, MutationOutcomeUnknown, MutationError, RevisionConflict
from backend.services.portfolio_accounts import delete_account
from backend.services.oauth.store import challenge_for
from backend.tests.test_oauth_store import data, SETTINGS, REDIRECT, VERIFIER  # noqa: F401
from backend.tests.test_portfolio_repairs import repair_data, seed_chunks  # noqa: F401


@pytest.fixture
def writer(repair_data):
    d=repair_data
    if d.engine.dialect.name=="sqlite":
        for model in (Manifest,AgentMutationReceipt,AgentMutationEvent):model.__table__.create(d.engine,checkfirst=True)
    d.store.set_client_scopes(client_id=d.client,scopes=list(SCOPES|{"portfolio:accounts:write","portfolio:currency:write"}))
    def mint(owner=None,ids=None,scopes=None):
        grant=d.store.create_grant(owner_id=owner or d.owner,client_id=d.client,name="Synthetic base settings",scopes=scopes or list(SCOPES),portfolio_ids=ids)
        code=d.store.issue_code(owner_id=owner or d.owner,grant_id=grant,client_id=d.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,challenge=challenge_for(VERIFIER))
        pair=d.store.redeem_code(code=code,client_id=d.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,verifier=VERIFIER)
        return grant,pair.access_token
    grant,token=mint(ids=[d.portfolio])
    return SimpleNamespace(data=d,mint=mint,grant=grant,token=token,service=BaseCurrencies(d.store))


def change(m,*,op="base",revision=1,currency="EUR",token=None,pid=None,reason="Synthetic reviewed base setting"):
    return m.service.execute(token or m.token,op,pid or m.data.portfolio,revision,currency,reason)


def test_review_change_exact_replay_later_state_and_independent_native_units(writer):
    m=writer;d=m.data
    with d.sessions() as db:
        original=[(t.id,t.price,t.currency,t.fees,t.fees_currency) for t in db.query(Transaction).filter_by(portfolio_id=d.portfolio).order_by(Transaction.id)]
        lots=[(h.id,h.shares,h.cost_basis_per_share,h.cost_basis_currency) for h in db.query(Holding).filter_by(portfolio_id=d.portfolio).order_by(Holding.id)]
    review=m.service.review(m.token,d.portfolio)
    assert review.status=="ready" and review.settings_revision==1 and review.recorded_currency=="USD" and review.recorded_opening_cash_zero
    assert not review.narratives_included and not review.generated_answer
    affected,retained=seed_chunks(d)
    first=change(m)
    assert first.receipt.resource_revision==2 and first.receipt.result_code=="updated" and not first.receipt.replayed
    assert first.change.prior_settings_revision==1 and first.change.resulting_settings_revision==2
    assert first.change.before_currency=="USD" and first.change.after_currency=="EUR"
    assert str(first.change.portfolio_id)==d.portfolio and first.receipt.target_id!=d.portfolio
    assert change(m).receipt.replayed
    with pytest.raises(RevisionConflict):change(m,op="stale")
    assert m.service.lookup(m.token,"stale").status=="not_found"
    with pytest.raises(MutationConflict):change(m,currency="GBP")
    noop=change(m,op="noop",revision=2)
    assert noop.receipt.result_code=="unchanged" and noop.receipt.resource_revision==2
    later=change(m,op="later",revision=2,currency="GBP")
    assert later.receipt.resource_revision==3
    recovered=m.service.lookup(m.token,"base")
    assert recovered.change.after_currency=="EUR" and recovered.receipt.resource_revision==2
    assert change(m).receipt.committed_at==first.receipt.committed_at
    with d.sessions() as db:
        assert db.get(Account,d.portfolio).starting_cash==0 and db.get(Account,d.portfolio).currency=="GBP"
        assert original==[(t.id,t.price,t.currency,t.fees,t.fees_currency) for t in db.query(Transaction).filter_by(portfolio_id=d.portfolio).order_by(Transaction.id)]
        assert lots==[(h.id,h.shares,h.cost_basis_per_share,h.cost_basis_currency) for h in db.query(Holding).filter_by(portfolio_id=d.portfolio).order_by(Holding.id)]
        assert {c.id for c in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==affected|retained
        assert db.get(Manifest,first.receipt.target_id).reason=="Synthetic reviewed base setting"


@pytest.mark.parametrize("opening",[1,-1,float("inf"),float("-inf")])
def test_funded_or_invalid_opening_never_exposes_ready_or_commits(writer,opening):
    m=writer;d=m.data
    with d.sessions.begin() as db:db.get(Account,d.portfolio).starting_cash=opening
    review=m.service.review(m.token,d.portfolio)
    assert review.status=="unavailable" and review.issues
    with d.sessions() as db:revision=db.get(Account,d.portfolio).revision
    with pytest.raises(MutationError):change(m,revision=revision)
    # Even a same-base new request is not admitted on funded accounts.
    with pytest.raises(MutationError):change(m,op="same",revision=revision,currency="USD")
    assert m.service.lookup(m.token,"base").status=="not_found"
    with d.sessions() as db:assert db.get(Account,d.portfolio).currency=="USD" and db.query(Manifest).filter_by(user_id=d.owner).count()==0


def test_recovery_after_nonzero_opening_account_deletion_and_rotated_grant(writer):
    m=writer;d=m.data;first=change(m)
    with d.sessions.begin() as db:db.get(Account,d.portfolio).starting_cash=12
    assert change(m).receipt.replayed  # Original result, not a new edit of funded cash.
    with d.sessions.begin() as db:delete_account(db,d.owner,d.portfolio)
    _,token=m.mint()
    assert m.service.lookup(token,"base").receipt.target_id==first.receipt.target_id
    assert change(m,token=token).receipt.replayed
    with pytest.raises(MutationError):change(m,op="new",token=token)
    with d.sessions() as db:assert db.get(Account,d.portfolio) is None


def test_missing_foreign_unselected_oversize_and_unsupported_source(writer):
    m=writer;d=m.data
    for pid in (str(uuid4()),d.foreign):assert m.service.review(m.token,pid).status=="not_found"
    _,restricted=m.mint(ids=[])
    assert m.service.review(restricted,d.portfolio).status=="not_found"
    with d.sessions.begin() as db:db.get(Account,d.portfolio).description="PRIVATE"*4000
    review=m.service.review(m.token,d.portfolio)
    assert review.status=="unavailable" and "PRIVATE" not in review.model_dump_json()
    with d.sessions.begin() as db:
        row=db.get(Account,d.portfolio);row.description="";row.currency="GBp"
    assert m.service.review(m.token,d.portfolio).status=="unavailable"


@pytest.mark.parametrize("scopes",[["connection:read","portfolio:base:write"],["connection:read","portfolio:read"],["connection:read","portfolio:read","portfolio:accounts:write"],["connection:read","portfolio:read","portfolio:currency:write"]])
def test_existing_grants_do_not_gain_base_review_write_or_recovery(writer,scopes):
    m=writer;change(m);_,token=m.mint(scopes=scopes)
    with pytest.raises(MutationDenied):m.service.review(token,m.data.portfolio)
    with pytest.raises(MutationDenied):change(m,token=token)
    with pytest.raises(MutationDenied):m.service.lookup(token,"base")


def test_opening_is_rechecked_even_if_a_bulk_writer_did_not_advance_the_revision(writer):
    from sqlalchemy import update
    m=writer;d=m.data
    assert m.service.review(m.token,d.portfolio).settings_revision==1
    with d.sessions.begin() as db:db.execute(update(Account).where(Account.id==d.portfolio).values(starting_cash=12))
    with pytest.raises(BaseOpeningNotZero):change(m)
    with d.sessions() as db:
        row=db.get(Account,d.portfolio)
        assert row.currency=="USD" and row.revision==1 and row.starting_cash==12
    assert m.service.lookup(m.token,"base").status=="not_found"


def test_receipt_failure_rolls_back_base_revision_and_manifest(writer,monkeypatch):
    m=writer;d=m.data
    def fail(*_args,**_kwargs):raise RuntimeError("Synthetic audit failure")
    monkeypatch.setattr(m.service.store,"_audit",fail)
    with pytest.raises(MutationOutcomeUnknown):change(m)
    with d.sessions() as db:
        row=db.get(Account,d.portfolio)
        assert (row.currency,row.revision)==("USD",1) and db.query(Manifest).filter_by(user_id=d.owner).count()==0
    assert m.service.lookup(m.token,"base").status=="not_found"


@pytest.mark.parametrize("same_id",[True,False])
def test_concurrent_exact_retry_or_competing_revision(writer,same_id):
    m=writer;barrier=Barrier(2)
    def send(i):
        barrier.wait()
        try:return change(m,op="same" if same_id else f"base-{i}")
        except RevisionConflict:return None
    with ThreadPoolExecutor(max_workers=2) as pool:out=list(pool.map(send,range(2)))
    if same_id:assert sorted(r.receipt.replayed for r in out)==[False,True]
    else:assert sum(r is not None for r in out)==1


@pytest.mark.parametrize("kwargs",[{"currency":"GBp"},{"currency":None},{"currency":"eur"},{"reason":" "},{"revision":True},{"revision":0}])
def test_invalid_or_unreviewed_arguments_never_commit(writer,kwargs):
    with pytest.raises((ValueError,ValidationError)):change(writer,**kwargs)
    assert writer.service.lookup(writer.token,"base").status=="not_found"


@pytest.mark.asyncio
@pytest.mark.parametrize("action",["revoked","transfer","restriction"])
async def test_committed_ack_is_withheld_after_authority_change(writer,monkeypatch,action):
    from backend.agent_tools import permissions
    from backend.services.oauth.runtime import build_runtime
    from mcp.server.mcpserver.exceptions import ToolError
    m=writer;d=m.data
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=m.token))
    monkeypatch.setattr("mcp.server.auth.middleware.auth_context.get_access_token",lambda:SimpleNamespace(token=m.token))
    original=BaseCurrencies.execute
    def execute(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        with d.sessions.begin() as db:
            if action=="transfer":db.get(Account,d.portfolio).user_id=d.other
            elif action=="restriction":db.get(OAuthGrant,m.grant).portfolio_ids=[]
            else:db.get(OAuthGrant,m.grant).revoked_at=d.clock[0]
        return result
    monkeypatch.setattr(BaseCurrencies,"execute",execute)
    runtime=build_runtime(d.sessions,d.store.settings);runtime.store.clock=lambda:d.clock[0]
    with pytest.raises(ToolError,match="SAME operation_id"):
        await runtime.mcp.call_tool("portfolio_base_currency_set",dict(operation_id="delivery",portfolio_id=d.portfolio,expected_revision=1,currency="EUR",reason="Synthetic reviewed setting"))
    with d.sessions() as db:assert db.get(AgentMutationReceipt,(d.owner,"delivery")) is not None
