"""Bounded review, guarded unit changes and durable original outcomes."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from backend.agent_tools.currency_repairs import CurrencyRepairs, CurrencyChanges, CurrencySourceChanged, CurrencyOpeningRequired, SCOPES
from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction, PortfolioCurrencyRepairManifest as Manifest, AgentMutationReceipt, AgentMutationEvent, BrainChunkORM
from backend.models.oauth import OAuthGrant
from backend.services.agent_mutations import MutationDenied, MutationConflict, MutationOutcomeUnknown, MutationError
from backend.services.portfolio_accounts import delete_account
from backend.services.oauth.store import challenge_for
from backend.tests.test_oauth_store import data, SETTINGS, REDIRECT, VERIFIER  # noqa: F401
from backend.tests.test_portfolio_repairs import repair_data, seed_chunks  # noqa: F401


@pytest.fixture
def writer(repair_data):
    d=repair_data
    if d.engine.dialect.name=="sqlite":
        for model in (Manifest,AgentMutationReceipt,AgentMutationEvent):model.__table__.create(d.engine,checkfirst=True)
    d.store.set_client_scopes(client_id=d.client,scopes=list(SCOPES))
    def mint(owner=None,ids=None,scopes=None):
        owner=owner or d.owner
        grant=d.store.create_grant(owner_id=owner,client_id=d.client,name="Synthetic currency repair",scopes=scopes or list(SCOPES),portfolio_ids=ids)
        code=d.store.issue_code(owner_id=owner,grant_id=grant,client_id=d.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,challenge=challenge_for(VERIFIER))
        pair=d.store.redeem_code(code=code,client_id=d.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,verifier=VERIFIER)
        return grant,pair.access_token
    grant,token=mint(ids=[d.portfolio]);service=CurrencyRepairs(d.store)
    return SimpleNamespace(data=d,mint=mint,grant=grant,token=token,service=service)


def reviewed(m,kind):
    identity=m.data.holding if kind=="holding" else m.data.transaction
    result=m.service.review(m.token,m.data.portfolio,kind,identity)
    assert result.status=="ready"
    return identity,result


def repair(m,kind,identity,fingerprint,*,op="repair",changes=None,access=None):
    return m.service.execute(access or m.token,op,m.data.portfolio,kind,identity,fingerprint,
        changes or CurrencyChanges(**({"currency":"EUR"} if kind=="holding" else {"fees_currency":"GBP"})),"Synthetic documented unit repair")


@pytest.mark.parametrize("kind",["holding","transaction"])
def test_review_repair_replay_and_original_unit_receipt(writer,kind):
    m=writer;d=m.data;identity,review=reviewed(m,kind)
    assert review.recorded_currency is None and not review.narratives_included and not review.raw_operation_data_included
    assert review.recorded_price==10 and review.quantity==2
    if kind=="transaction":assert review.recorded_fees==1 and review.recorded_fees_currency is None
    _,retained=seed_chunks(d)
    first=repair(m,kind,identity,review.source_fingerprint)
    assert first.receipt.resource_revision==1 and first.receipt.result_code=="updated" and not first.receipt.replayed
    assert str(first.repair.source_id)==identity and first.repair.before_currency is None
    assert first.repair.after_currency==("EUR" if kind=="holding" else None)
    assert first.repair.after_fees_currency==("GBP" if kind=="transaction" else None)
    with d.sessions() as db:
        assert db.query(Transaction).filter_by(portfolio_id=d.portfolio).count()==2
        assert db.get(Holding,d.holding).shares==2 and db.get(Transaction,d.transaction).price==10
        assert {c.id for c in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==retained
        assert db.get(Manifest,first.receipt.target_id).reason=="Synthetic documented unit repair"
    affected,retained=seed_chunks(d)
    with d.sessions() as db:expected_chunks={c.id for c in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}
    replay=repair(m,kind,identity,review.source_fingerprint)
    assert replay.receipt.replayed and replay.receipt.committed_at==first.receipt.committed_at
    with pytest.raises(CurrencySourceChanged):repair(m,kind,identity,review.source_fingerprint,op="stale")
    with pytest.raises(MutationConflict):repair(m,kind,identity,review.source_fingerprint,changes=CurrencyChanges(currency="USD"))
    assert m.service.lookup(m.token,"stale").status=="not_found"
    with d.sessions() as db:
        assert {c.id for c in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==expected_chunks


@pytest.mark.parametrize("kind",["holding","transaction"])
def test_original_receipt_survives_account_deletion_and_rotated_grant(writer,kind):
    m=writer;d=m.data;identity,review=reviewed(m,kind);first=repair(m,kind,identity,review.source_fingerprint)
    with d.sessions.begin() as db:delete_account(db,d.owner,d.portfolio)
    _,token=m.mint()
    assert m.service.lookup(token,"repair").receipt.target_id==first.receipt.target_id
    assert repair(m,kind,identity,review.source_fingerprint,access=token).receipt.replayed
    with pytest.raises(MutationError):repair(m,kind,identity,review.source_fingerprint,access=token,op="new")
    with d.sessions() as db:assert db.get(Account,d.portfolio) is None


@pytest.mark.parametrize("kind",["holding","transaction"])
def test_guard_changes_for_unrelated_source_edits_and_rejects_before_mutation(writer,kind):
    m=writer;d=m.data;identity,review=reviewed(m,kind)
    with d.sessions.begin() as db:db.get(Holding if kind=="holding" else Transaction,identity).notes="New source narrative"
    with pytest.raises(CurrencySourceChanged):repair(m,kind,identity,review.source_fingerprint)
    with d.sessions() as db:assert db.get(AgentMutationReceipt,(d.owner,"repair")) is None


@pytest.mark.parametrize("kind",["holding","transaction"])
def test_current_guard_noop_retains_newer_research_and_original_outcome(writer,kind):
    m=writer;d=m.data;identity,review=reviewed(m,kind)
    repair(m,kind,identity,review.source_fingerprint)
    _,current=reviewed(m,kind)
    affected,retained=seed_chunks(d)
    outcome=repair(m,kind,identity,current.source_fingerprint,op="reviewed-noop")
    assert outcome.receipt.result_code=="unchanged" and not outcome.receipt.replayed
    assert outcome.repair.before_currency==outcome.repair.after_currency
    assert outcome.repair.before_fees_currency==outcome.repair.after_fees_currency
    assert repair(m,kind,identity,current.source_fingerprint,op="reviewed-noop").receipt.replayed
    with d.sessions() as db:
        assert {c.id for c in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==affected|retained


def test_opening_foreign_unselected_and_oversized_sources_never_produce_ready_review(writer):
    m=writer;d=m.data
    for kind,identity in (("holding",d.opening_holding),("transaction",d.opening)):
        result=m.service.review(m.token,d.portfolio,kind,identity)
        assert result.status=="unavailable" and result.source_fingerprint is None and result.issues==["use_opening_evidence_repair"]
    assert m.service.review(m.token,d.foreign,"holding",d.holding).status=="not_found"
    assert m.service.review(m.token,d.portfolio,"holding",str(uuid4())).status=="not_found"
    _,limited=m.mint(ids=[])
    assert m.service.review(limited,d.portfolio,"holding",d.holding).status=="not_found"
    with d.sessions.begin() as db:db.get(Transaction,d.transaction).operation_data={"PRIVATE_SOURCE":"x"*70000}
    result=m.service.review(m.token,d.portfolio,"transaction",d.transaction)
    assert result.status=="unavailable" and result.source_fingerprint is None and "PRIVATE_SOURCE" not in result.model_dump_json()


def test_read_only_grants_cannot_review_write_or_recover_currency_repairs(writer):
    m=writer;d=m.data;identity,review=reviewed(m,"holding");repair(m,"holding",identity,review.source_fingerprint)
    _,read=m.mint(scopes=["connection:read","portfolio:read"])
    with pytest.raises(MutationDenied):m.service.review(read,d.portfolio,"holding",identity)
    with pytest.raises(MutationDenied):repair(m,"holding",identity,review.source_fingerprint,access=read)
    with pytest.raises(MutationDenied):m.service.lookup(read,"repair")


def test_failure_rolls_back_units_manifest_receipt_and_index_cleanup(writer,monkeypatch):
    m=writer;d=m.data;identity,review=reviewed(m,"holding");affected,retained=seed_chunks(d)
    def fail(*_args,**_kwargs):raise RuntimeError("Synthetic receipt failure")
    monkeypatch.setattr(m.service.store,"_audit",fail)
    with pytest.raises(MutationOutcomeUnknown):repair(m,"holding",identity,review.source_fingerprint)
    with d.sessions() as db:
        assert db.get(Holding,identity).cost_basis_currency is None and db.get(AgentMutationReceipt,(d.owner,"repair")) is None
        assert db.query(Manifest).filter_by(user_id=d.owner).count()==0
        assert {c.id for c in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==affected|retained


@pytest.mark.parametrize("same_identity",[True,False])
def test_concurrent_retry_or_competing_source_guard_is_serialized(writer,same_identity):
    m=writer;d=m.data;identity,review=reviewed(m,"holding");barrier=Barrier(2)
    def send(index):
        barrier.wait()
        try:return repair(m,"holding",identity,review.source_fingerprint,op="same" if same_identity else f"repair-{index}")
        except CurrencySourceChanged:return None
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(send,range(2)))
    if same_identity:assert sorted(r.receipt.replayed for r in results)==[False,True]
    else:assert sum(r is not None for r in results)==1
    with d.sessions() as db:assert db.query(Manifest).filter_by(user_id=d.owner).count()==1


@pytest.mark.parametrize("values",[{}, {"currency":None},{"currency":"GBp"},{"fees_currency":"usd"},{"currency":"USD","quantity":2}])
def test_currency_inputs_are_closed_supported_explicit_units(values):
    with pytest.raises(ValidationError):CurrencyChanges(**values)


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["revoked","source_transfer","account_transfer","restriction"])
async def test_committed_acknowledgement_is_withheld_after_authority_change(writer,monkeypatch,change):
    from backend.agent_tools import permissions
    from backend.services.oauth.runtime import build_runtime
    from mcp.server.mcpserver.exceptions import ToolError
    m=writer;d=m.data;identity,review=reviewed(m,"holding")
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=m.token))
    monkeypatch.setattr("mcp.server.auth.middleware.auth_context.get_access_token",lambda:SimpleNamespace(token=m.token))
    original=CurrencyRepairs.execute
    def execute(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        with d.sessions.begin() as db:
            if change=="source_transfer":db.get(Holding,identity).portfolio_id=d.foreign
            elif change=="account_transfer":db.get(Account,d.portfolio).user_id=d.other
            elif change=="restriction":db.get(OAuthGrant,m.grant).portfolio_ids=[]
            else:db.get(OAuthGrant,m.grant).revoked_at=d.clock[0]
        return result
    monkeypatch.setattr(CurrencyRepairs,"execute",execute)
    runtime=build_runtime(d.sessions,d.store.settings);runtime.store.clock=lambda:d.clock[0]
    with pytest.raises(ToolError,match="SAME operation_id"):
        await runtime.mcp.call_tool("portfolio_currency_repair",dict(operation_id="delivery",portfolio_id=d.portfolio,source_kind="holding",source_id=identity,source_fingerprint=review.source_fingerprint,changes={"currency":"EUR"},reason="Synthetic repair"))
    with d.sessions() as db:assert db.get(AgentMutationReceipt,(d.owner,"delivery")) is not None
