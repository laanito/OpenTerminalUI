"""Atomic opening-evidence repairs and original outcome recovery."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from backend.agent_tools.opening_repairs import OpeningRepairs, OpeningRepairChanges, EvidenceRepairConflict, EvidenceRepairNotFound, EvidenceSourceTooLarge
from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction, PortfolioEvidenceRepairContext as Context, AgentMutationReceipt, AgentMutationEvent, BrainChunkORM
from backend.models.oauth import OAuthGrant
from backend.services.agent_mutations import MutationDenied, MutationConflict, MutationOutcomeUnknown, RevisionConflict
from backend.services.portfolio_accounts import delete_account
from backend.services.portfolio_operations import PortfolioTransactionCreateRequest, record_operation
from backend.services.oauth.store import challenge_for
from backend.tests.test_oauth_store import data, SETTINGS, REDIRECT, VERIFIER  # noqa: F401
from backend.tests.test_portfolio_repairs import repair_data, seed_chunks  # noqa: F401

SCOPES=["connection:read","portfolio:read","portfolio:evidence","portfolio:evidence:write"]


@pytest.fixture
def writer(repair_data):
    d=repair_data
    if d.engine.dialect.name=="sqlite":
        for model in (Context,AgentMutationReceipt,AgentMutationEvent):model.__table__.create(d.engine,checkfirst=True)
    d.store.set_client_scopes(client_id=d.client,scopes=SCOPES)
    def mint(owner=None,ids=None,scopes=None):
        owner=owner or d.owner
        grant=d.store.create_grant(owner_id=owner,client_id=d.client,name="Synthetic repair",scopes=scopes or SCOPES,portfolio_ids=ids)
        code=d.store.issue_code(owner_id=owner,grant_id=grant,client_id=d.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,challenge=challenge_for(VERIFIER))
        pair=d.store.redeem_code(code=code,client_id=d.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,verifier=VERIFIER)
        return grant,pair.access_token
    grant,token=mint(ids=[d.portfolio]);service=OpeningRepairs(d.store)
    changes=OpeningRepairChanges(unit_price=7,currency="EUR",opening={"basis_status":"known","acquisition_date":"2026-01-02","provenance":"Synthetic recovered statement"},reason="Synthetic repair")
    def repair(op="repair",revision=0,patch=None,access=None,pid=None,target=None):
        return service.execute(access or token,op,pid or d.portfolio,target or d.opening,revision,patch or changes)
    return SimpleNamespace(data=d,service=service,repair=repair,mint=mint,token=token,grant=grant,changes=changes)


def test_repair_updates_only_existing_basis_evidence_and_scoped_research(writer):
    m=writer;d=m.data;_,retained=seed_chunks(d)
    with d.sessions() as db:
        before=db.get(Account,d.portfolio);baseline=(before.starting_cash,before.currency,before.revision)
        count=db.query(Transaction).filter_by(portfolio_id=d.portfolio).count()
    result=m.repair(patch=m.changes.model_copy(update={"unit_price":0}))
    assert result.receipt.result_code=="updated" and result.receipt.resource_revision==1 and not result.receipt.replayed
    assert result.receipt.target_id==d.opening and str(result.repair.portfolio_id)==d.portfolio
    assert not result.indexing_requested and result.indexing_status=="not_checked"
    with d.sessions() as db:
        account=db.get(Account,d.portfolio);assert (account.starting_cash,account.currency,account.revision)==baseline
        assert db.query(Transaction).filter_by(portfolio_id=d.portfolio).count()==count
        tx=db.get(Transaction,d.opening);lot=db.get(Holding,d.opening_holding)
        assert tx.price==lot.cost_basis_per_share==0 and tx.currency==lot.cost_basis_currency=="EUR" and lot.shares==3
        assert tx.operation_data["evidence_revision"]==1 and tx.operation_data["evidence_history"][0]["price"] is None
        assert {c.id for c in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==retained
        assert db.get(Context,d.opening).portfolio_id==d.portfolio
    assert "Synthetic recovered" not in result.model_dump_json()


def test_exact_replay_after_later_repair_keeps_original_revision_and_newer_research(writer):
    m=writer;d=m.data;first=m.repair()
    unknown=OpeningRepairChanges(unit_price=None,currency=None,opening={"basis_status":"unknown","provenance":"Synthetic uncertainty"},reason="Reviewed uncertainty")
    m.repair("later",revision=1,patch=unknown)
    affected,retained=seed_chunks(d)
    replay=m.repair();assert replay.receipt.replayed and replay.receipt.committed_at==first.receipt.committed_at and replay.receipt.resource_revision==1
    assert m.service.lookup(m.token,"repair").receipt.resource_revision==1
    with pytest.raises(MutationConflict):m.repair(patch=m.changes.model_copy(update={"reason":"Different intent"}))
    with pytest.raises(RevisionConflict):m.repair("stale",revision=0)
    with d.sessions() as db:
        tx=db.get(Transaction,d.opening);assert tx.price is None and tx.currency is None and tx.operation_data["evidence_revision"]==2
        assert len(tx.operation_data["evidence_history"])==2 and db.get(AgentMutationReceipt,(d.owner,"stale")) is None
        assert {c.id for c in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==affected|retained


def test_original_receipt_survives_source_deletion_and_rotated_grant_without_recreation(writer):
    m=writer;d=m.data;first=m.repair()
    with d.sessions.begin() as db:delete_account(db,d.owner,d.portfolio)
    _,fresh=m.mint()
    assert m.service.lookup(fresh,"repair").receipt.resource_revision==first.receipt.resource_revision
    assert m.repair(access=fresh).receipt.replayed
    with pytest.raises(EvidenceRepairNotFound):m.repair("new",access=fresh)
    with d.sessions() as db:
        assert db.get(Account,d.portfolio) is None and db.get(Transaction,d.opening) is None
        assert db.get(Context,d.opening) is not None and db.get(AgentMutationReceipt,(d.owner,"new")) is None


def test_fully_sold_opening_repair_never_recreates_a_holding(writer):
    m=writer;d=m.data
    with d.sessions.begin() as db:
        record_operation(db,d.owner,d.portfolio,PortfolioTransactionCreateRequest(type="sell",symbol="SYNTH-OPEN",shares=3,price=20,currency="USD",date="2026-02-02"))
    m.repair()
    with d.sessions() as db:
        assert db.query(Holding).filter_by(portfolio_id=d.portfolio,symbol="SYNTH-OPEN").count()==0
        assert db.get(Transaction,d.opening).price==7


def test_mixed_basis_rejected_but_contribution_metadata_repair_does_not_overwrite_lot(writer):
    m=writer;d=m.data;m.repair()
    with d.sessions.begin() as db:
        lot=db.get(Holding,d.opening_holding)
        record_operation(db,d.owner,d.portfolio,PortfolioTransactionCreateRequest(type="buy",symbol="SYNTH-OPEN",shares=1,price=9,currency="EUR",date="2026-02-02",lot_id=lot.lot_id))
    with pytest.raises(EvidenceRepairConflict):m.repair("mixed",revision=1,patch=m.changes.model_copy(update={"unit_price":8}))
    metadata=m.changes.model_copy(update={"opening":m.changes.opening.model_copy(update={"contribution_value":100,"contribution_currency":"USD"})})
    assert m.repair("metadata",revision=1,patch=metadata).receipt.resource_revision==2
    with d.sessions() as db:
        lot=db.get(Holding,d.opening_holding);assert lot.shares==4 and lot.cost_basis_per_share==pytest.approx(30/4)
        assert db.get(AgentMutationReceipt,(d.owner,"mixed")) is None


def test_receipt_failure_rolls_back_source_context_audit_and_cleanup(writer,monkeypatch):
    m=writer;d=m.data;affected,retained=seed_chunks(d)
    def fail(*_args,**_kwargs):raise RuntimeError("Synthetic receipt failure")
    monkeypatch.setattr(m.service.store,"_audit",fail)
    with pytest.raises(MutationOutcomeUnknown):m.repair()
    with d.sessions() as db:
        tx=db.get(Transaction,d.opening);assert tx.price is None and tx.operation_data.get("evidence_revision",0)==0
        assert db.get(Holding,d.opening_holding).cost_basis_per_share is None
        assert db.get(Context,d.opening) is None and db.get(AgentMutationReceipt,(d.owner,"repair")) is None
        assert {c.id for c in db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([d.owner,d.other]))}==affected|retained


@pytest.mark.parametrize("same_identity",[True,False])
def test_concurrent_retry_or_competing_revision_is_serialized(writer,same_identity):
    m=writer;d=m.data;barrier=Barrier(2)
    def send(index):
        barrier.wait()
        try:return m.repair("same" if same_identity else f"repair-{index}")
        except RevisionConflict:return None
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(send,range(2)))
    if same_identity:assert sorted(r.receipt.replayed for r in results)==[False,True]
    else:assert sum(r is not None for r in results)==1
    with d.sessions() as db:assert len(db.get(Transaction,d.opening).operation_data["evidence_history"])==1


def test_post_repair_audit_growth_is_rejected_atomically(writer):
    import json
    from backend.agent_tools.opening_evidence import MAX_SOURCE_CHARACTERS
    m=writer;d=m.data
    with d.sessions.begin() as db:
        row=db.get(Transaction,d.opening);body=dict(row.operation_data)
        body["padding"]="x"*(MAX_SOURCE_CHARACTERS-1000-len(json.dumps(body)));row.operation_data=body
    with pytest.raises(EvidenceSourceTooLarge):m.repair(patch=m.changes.model_copy(update={"reason":"r"*1800}))
    with d.sessions() as db:
        assert db.get(Transaction,d.opening).price is None and db.get(Context,d.opening) is None
        assert db.get(AgentMutationReceipt,(d.owner,"repair")) is None


@pytest.mark.parametrize("change",[{"unit_price":True},{"currency":"GBp"},{"unit_price":float("inf")},{"reason":" "},{"shares":99},
    {"opening":{"basis_status":"known","provenance":"No documented acquisition"}}])
def test_strict_closed_repair_inputs_reject_ambiguous_economics(change):
    fields=dict(unit_price=7,currency="EUR",opening={"basis_status":"known","acquisition_date":"2026-01-02","provenance":"Synthetic"},reason="Synthetic")
    with pytest.raises(ValidationError):OpeningRepairChanges(**(fields|change))


def test_unknown_basis_requires_explicit_null_price_and_currency_in_schema():
    fields=dict(unit_price=None,currency=None,opening={"basis_status":"unknown","provenance":"Synthetic"},reason="Synthetic")
    assert OpeningRepairChanges(**fields).currency is None
    for key in ("unit_price","currency"):
        with pytest.raises(ValidationError):OpeningRepairChanges(**{k:v for k,v in fields.items() if k!=key})
    schema=OpeningRepairChanges.model_json_schema()
    assert None in schema["properties"]["currency"]["enum"] and {"unit_price","currency"}<=set(schema["required"])


def test_read_only_grants_cannot_repair_or_recover_and_foreign_sources_are_denied(writer):
    from backend.services.agent_mutations import MutationError
    m=writer;d=m.data;m.repair()
    _,read=m.mint(scopes=SCOPES[:-1])
    with pytest.raises(MutationDenied):m.repair(access=read)
    with pytest.raises(MutationDenied):m.service.lookup(read,"repair")
    _,other=m.mint(owner=d.other)
    assert m.service.lookup(other,"repair").status=="not_found"
    with pytest.raises(MutationError):m.repair("foreign",access=other)
    with pytest.raises(EvidenceRepairNotFound):m.repair("wrong-account",pid=d.second)
    with pytest.raises(EvidenceRepairNotFound):m.repair("not-opening",target=d.transaction)


def test_repair_consent_requires_both_read_parents_and_preserves_old_grants(data):
    from backend.tests.test_mcp_portfolio_reads import consent_review
    from backend.services.oauth.store import OAuthError
    consent,view,args=consent_review(data)
    data.store.set_client_scopes(client_id=data.client,scopes=SCOPES)
    for missing in ("portfolio:read","portfolio:evidence"):
        invalid=[scope for scope in SCOPES if scope!=missing]
        with pytest.raises(OAuthError):consent.begin_authorization(client_id=data.client,redirect_uri=REDIRECT,
            resource=SETTINGS.resource,scope=" ".join(invalid),state="synthetic",challenge=challenge_for(VERIFIER),browser="b"*43)
        with pytest.raises(OAuthError):consent.decide(**args,scopes=invalid,portfolio_ids=[data.portfolio])
    consent.decide(**args,scopes=SCOPES,portfolio_ids=[data.portfolio])
    with data.sessions() as db:assert "portfolio:evidence:write" not in db.get(OAuthGrant,data.grant).scopes


def test_repair_audit_preserves_original_minor_contribution_unit(writer):
    m=writer;d=m.data
    with d.sessions.begin() as db:
        row=db.get(Transaction,d.opening)
        row.operation_data={**row.operation_data,"opening":{**row.operation_data["opening"],"contribution_value":100,"contribution_currency":"GBp"}}
    m.repair()
    with d.sessions() as db:
        assert db.get(Transaction,d.opening).operation_data["evidence_history"][0]["opening"]["contribution_currency"]=="GBp"


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["revoked","source_transfer","account_transfer","restriction"])
async def test_committed_acknowledgement_is_withheld_after_authority_change(writer,monkeypatch,change):
    from backend.agent_tools import permissions
    from backend.services.oauth.runtime import build_runtime
    from mcp.server.mcpserver.exceptions import ToolError
    m=writer;d=m.data
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=m.token))
    monkeypatch.setattr("mcp.server.auth.middleware.auth_context.get_access_token",lambda:SimpleNamespace(token=m.token))
    original=OpeningRepairs.execute
    def execute(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        with d.sessions.begin() as db:
            if change=="source_transfer":db.get(Transaction,d.opening).portfolio_id=d.foreign
            elif change=="account_transfer":db.get(Account,d.portfolio).user_id=d.other
            elif change=="restriction":db.get(OAuthGrant,m.grant).portfolio_ids=[]
            else:db.get(OAuthGrant,m.grant).revoked_at=d.clock[0]
        return result
    monkeypatch.setattr(OpeningRepairs,"execute",execute)
    runtime=build_runtime(d.sessions,d.store.settings);runtime.store.clock=lambda:d.clock[0]
    with pytest.raises(ToolError,match="SAME operation_id"):
        await runtime.mcp.call_tool("portfolio_opening_evidence_repair",{"operation_id":"delivery","portfolio_id":d.portfolio,"transaction_id":d.opening,"expected_revision":0,"changes":m.changes.model_dump(mode="json")})
    with d.sessions() as db:assert db.get(AgentMutationReceipt,(d.owner,"delivery")) is not None
