"""Recorded financial operations: typed native units, atomic lots and durable outcomes."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import select, func

from backend.tests.test_oauth_store import data, SETTINGS, REDIRECT, VERIFIER
from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction, BrainChunkORM, AgentMutationReceipt, AgentMutationEvent, PortfolioOperationManifest as Manifest, PortfolioOperationEffect
from backend.models.oauth import OAuthGrant
from backend.shared.db import Base
from backend.services.oauth.store import challenge_for
from backend.services.agent_mutations import MutationDenied, MutationConflict, MutationOutcomeUnknown
from backend.agent_tools.portfolio_operations import PortfolioOperations, OperationInput, OperationStateConflict, OperationNotFound, OperationSourceTooLarge
from backend.services.portfolio_accounts import delete_account
from backend.services.portfolio_cash import cash_balance

SCOPES=["connection:read","portfolio:read","portfolio:operations:write"]


@pytest.fixture
def operations(data):
    if data.engine.dialect.name=="sqlite":
        Base.metadata.create_all(data.engine,tables=[m.__table__ for m in (Holding,Transaction,BrainChunkORM,AgentMutationReceipt,AgentMutationEvent,Manifest,PortfolioOperationEffect)])
    data.store.set_client_scopes(client_id=data.client,scopes=SCOPES)
    def mint(owner=None,ids=None,scopes=None):
        owner=owner or data.owner
        grant=data.store.create_grant(owner_id=owner,client_id=data.client,name="Synthetic operation writer",scopes=scopes or SCOPES,portfolio_ids=ids)
        code=data.store.issue_code(owner_id=owner,grant_id=grant,client_id=data.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,challenge=challenge_for(VERIFIER))
        pair=data.store.redeem_code(code=code,client_id=data.client,resource=SETTINGS.resource,redirect_uri=REDIRECT,verifier=VERIFIER)
        return grant,pair.access_token
    grant,token=mint(ids=[data.portfolio]);service=PortfolioOperations(data.store)
    with data.sessions.begin() as db:db.get(Account,data.portfolio).starting_cash=0
    def record(op="buy",access=None,pid=None,**changes):
        fields=dict(type="buy",symbol="SYNTH",quantity=2,unit_price=100,currency="USD",date="2026-01-02",fees=2,fees_currency="USD")
        if changes.get("type") in {"deposit","withdrawal","dividend"}:
            fields=dict(type="deposit",amount=1000,currency="USD",date="2026-01-02")
        fields.update(changes)
        return service.record(access or token,op,pid or data.portfolio,OperationInput(**fields))
    return SimpleNamespace(data=data,mint=mint,token=token,grant=grant,service=service,record=record)


def test_unknown_opening_schema_keeps_null_inside_currency_enums():
    schema=OperationInput.model_json_schema()
    expected={"USD","EUR","GBP","JPY","CHF","AUD","CAD","INR",None}
    fields=[schema["properties"][key] for key in ("currency","fees_currency")]
    fields.append(schema["$defs"]["OpeningEvidence"]["properties"]["contribution_currency"])
    for field in fields:
        # A bridge may discard anyOf's null branch; null must survive in enum.
        assert set(field["enum"])==expected
        assert "anyOf" not in field and "oneOf" not in field
    payload=dict(type="opening",symbol="SYNTH",quantity=1,unit_price=None,currency=None,
        date="2026-01-02",fees_currency=None,opening={"basis_status":"unknown","provenance":"Synthetic","contribution_currency":None})
    assert OperationInput(**payload).domain("00000000-0000-0000-0000-000000000001").price is None
    for key in ("unit_price","currency"):
        with pytest.raises(ValidationError,match="explicit unit_price/currency"):
            OperationInput(**{k:v for k,v in payload.items() if k!=key})
    for key in ("currency","fees_currency","contribution_currency"):
        invalid={**payload,"opening":{**payload["opening"]}}
        target=invalid["opening"] if key=="contribution_currency" else invalid
        target[key]="GBp"
        with pytest.raises(ValidationError):OperationInput(**invalid)


def test_cash_trade_and_unknown_opening_use_shared_rules_and_native_units(operations):
    m=operations;d=m.data
    deposit=m.record("deposit",type="deposit")
    buy=m.record()
    m.record("sell",type="sell",quantity=.5,unit_price=120,fees=1)
    m.record("dividend",type="dividend",symbol="SYNTH",amount=10)
    m.record("withdrawal",type="withdrawal",amount=100,fees=1,fees_currency="USD")
    opening=m.record("opening",type="opening",symbol="OTHER",quantity=1,unit_price=None,currency=None,fees=0,fees_currency=None,
        opening={"basis_status":"unknown","provenance":"Synthetic statement"})
    with d.sessions() as db:
        txs=db.query(Transaction).filter(Transaction.portfolio_id==d.portfolio).all()
        lots=db.query(Holding).filter(Holding.portfolio_id==d.portfolio).all()
        assert len(txs)==6 and cash_balance(0,txs)==766
        assert {h.symbol:h.shares for h in lots}=={"SYNTH":1.5,"OTHER":1}
        unknown=next(h for h in lots if h.symbol=="OTHER")
        assert unknown.cost_basis_per_share is None and unknown.cost_basis_currency is None
        original=db.get(Transaction,str(deposit.operation.transaction_id));assert original.price==1000 and original.shares==0
    assert buy.receipt.target_id==str(buy.operation.transaction_id) and buy.receipt.resource_revision==1
    assert buy.operation.lot_id==str(buy.operation.transaction_id) and buy.operation.manifest_version==1
    assert not opening.indexing_requested and opening.indexing_status=="not_checked"


def test_exact_replay_after_source_deletion_never_repeats_cash_or_lot_effects(operations):
    m=operations;d=m.data;first=m.record();target=str(first.operation.transaction_id)
    replay=m.record()
    assert replay.receipt.replayed and replay.receipt.committed_at==first.receipt.committed_at
    with d.sessions() as db:
        assert db.query(Transaction).filter(Transaction.portfolio_id==d.portfolio).count()==1
        assert db.query(Holding).filter(Holding.portfolio_id==d.portfolio).one().shares==2
    with d.sessions.begin() as db:delete_account(db,d.owner,d.portfolio)
    _,renewed=m.mint()
    recovered=PortfolioOperations(d.store).lookup(renewed,"buy")
    assert recovered.status=="found" and recovered.operation.transaction_id==first.operation.transaction_id
    assert m.record(access=renewed).receipt.replayed
    with d.sessions() as db:
        assert db.get(Account,d.portfolio) is None and db.get(Transaction,target) is None
        assert db.get(Manifest,target) is not None
    assert m.service.lookup(renewed,"absent").status=="not_found"


def test_changed_identity_oversell_and_backdated_sale_do_not_commit(operations):
    m=operations;d=m.data;m.record()
    with pytest.raises(MutationConflict):m.record(unit_price=101)
    with pytest.raises(OperationStateConflict):m.record("oversell",type="sell",quantity=3)
    with pytest.raises(OperationStateConflict):m.record("backdated",type="sell",quantity=1,date="2026-01-01")
    with d.sessions() as db:
        assert db.get(AgentMutationReceipt,(d.owner,"oversell")) is None
        assert db.query(Holding).filter(Holding.portfolio_id==d.portfolio).one().shares==2
        assert db.query(Transaction).filter(Transaction.portfolio_id==d.portfolio).count()==1


def test_lot_selection_merge_and_independent_fee_units(operations):
    m=operations;d=m.data;first=m.record(currency="EUR",fees_currency="GBP")
    label=first.operation.lot_id
    m.record("merge",lot_id=label,quantity=2,unit_price=200,currency="EUR",fees_currency="GBP")
    with d.sessions() as db:
        lot=db.query(Holding).filter(Holding.portfolio_id==d.portfolio).one()
        assert lot.shares==4 and lot.cost_basis_per_share==150 and lot.cost_basis_currency=="EUR"
    with pytest.raises(OperationStateConflict):m.record("wrong-unit",lot_id=label,currency="USD")
    sale=m.record("sale",type="sell",lot_id=label,quantity=4,unit_price=210,currency="EUR",fees=1,fees_currency="GBP")
    with d.sessions() as db:assert db.query(Holding).filter(Holding.portfolio_id==d.portfolio).count()==0
    assert sale.operation.lot_id==label  # Label is not a holding UUID or broker fill.


@pytest.mark.parametrize("change",[
    {"quantity":0},{"unit_price":None},{"currency":None},{"fees_currency":None},
    {"quantity":float("inf")},{"unit_price":float("nan")},{"date":"bad"},
    {"type":"deposit","quantity":2,"amount":10},{"amount":10},{"owner_id":"override"},
    {"currency":"GBp"},{"date":"2999-01-01"},
    {"quantity":True},{"unit_price":True},{"fees":False},
])
def test_invalid_or_ambiguous_remote_inputs_are_rejected(change):
    with pytest.raises(ValidationError):OperationInput(**(dict(type="buy",symbol="SYNTH",quantity=1,unit_price=100,currency="USD",date="2026-01-02",fees=1,fees_currency="USD")|change))


def test_permissions_owner_parent_and_current_source_binding(operations):
    m=operations;d=m.data;first=m.record()
    _,other=m.mint(owner=d.other)
    assert m.service.lookup(other,"buy").status=="not_found"
    with pytest.raises(OperationNotFound):m.record("foreign",access=other)
    for scopes in [["connection:read","portfolio:read"],["connection:read","portfolio:operations:write"]]:
        _,denied=m.mint(scopes=scopes)
        with pytest.raises(MutationDenied):m.service.lookup(denied,"buy")
    _,restricted=m.mint(ids=[])
    with pytest.raises(MutationDenied):m.service.lookup(restricted,"buy")
    with d.sessions.begin() as db:db.get(Transaction,str(first.operation.transaction_id)).portfolio_id=d.foreign
    with pytest.raises(OperationNotFound):m.service.lookup(m.token,"buy")


def test_financial_and_index_effects_roll_back_together_and_replay_preserves_fresh_chunks(operations,monkeypatch):
    m=operations;d=m.data
    with d.sessions.begin() as db:
        chunk=BrainChunkORM(user_id=d.owner,source="portfolio",ref_id=d.portfolio,symbol="",title="Synthetic",chunk_text="Synthetic",meta_json={"source_ref_id":d.portfolio},content_hash="synthetic",dim=2,vector_json=[1.,.5]);db.add(chunk);db.flush();identity=chunk.id
    first=m.record()
    with d.sessions.begin() as db:
        assert db.get(BrainChunkORM,identity) is None
        fresh=BrainChunkORM(user_id=d.owner,source="portfolio",ref_id=d.portfolio,symbol="",title="New",chunk_text="New",meta_json={"source_ref_id":d.portfolio},content_hash="new",dim=2,vector_json=[1.,.5]);db.add(fresh);db.flush();fresh_id=fresh.id
    m.record()
    with d.sessions() as db:assert db.get(BrainChunkORM,fresh_id) is not None
    def fail(*args,**kwargs):raise RuntimeError("PRIVATE_INDEX_ERROR")
    monkeypatch.setattr("backend.services.portfolio_operations.invalidate_account_research",fail)
    with pytest.raises(MutationOutcomeUnknown):m.record("rollback")
    with d.sessions() as db:
        assert db.get(AgentMutationReceipt,(d.owner,"rollback")) is None
        assert db.query(Transaction).filter(Transaction.portfolio_id==d.portfolio).count()==1


def test_concurrent_retries_and_competing_sales_are_atomic(operations):
    m=operations;barrier=Barrier(2)
    def buy():barrier.wait();return m.record().receipt
    with ThreadPoolExecutor(max_workers=2) as pool:receipts=list(pool.map(lambda _:buy(),range(2)))
    assert sum(r.replayed for r in receipts)==1
    barrier=Barrier(2)
    def sale(i):
        barrier.wait()
        try:m.record(f"sale-{i}",type="sell",quantity=2);return "created"
        except OperationStateConflict:return "conflict"
    with ThreadPoolExecutor(max_workers=2) as pool:assert sorted(pool.map(sale,range(2)))==["conflict","created"]


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["account_transfer","transaction_transfer","restriction","revoked"])
async def test_committed_acknowledgement_rechecks_account_and_original_transaction_context(operations,monkeypatch,change):
    from backend.services.oauth.runtime import build_runtime
    from backend.agent_tools import permissions
    from mcp.server.mcpserver.exceptions import ToolError
    m=operations;d=m.data
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=m.token))
    monkeypatch.setattr("mcp.server.auth.middleware.auth_context.get_access_token",lambda:SimpleNamespace(token=m.token))
    original=PortfolioOperations.record
    def record(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        with d.sessions.begin() as db:
            if change=="account_transfer":db.get(Account,d.portfolio).user_id=d.other
            elif change=="transaction_transfer":db.get(Transaction,str(result.operation.transaction_id)).portfolio_id=d.foreign
            elif change=="restriction":db.get(OAuthGrant,m.grant).portfolio_ids=[]
            else:db.get(OAuthGrant,m.grant).revoked_at=d.clock[0]
        return result
    monkeypatch.setattr(PortfolioOperations,"record",record)
    runtime=build_runtime(d.sessions,d.store.settings);runtime.store.clock=lambda:d.clock[0]
    with pytest.raises(ToolError,match="SAME operation_id"):
        await runtime.mcp.call_tool("portfolio_operation_record",{"operation_id":"delivery","portfolio_id":d.portfolio,"operation":{"type":"deposit","amount":100,"currency":"USD","date":"2026-01-02"}})
    with d.sessions() as db:assert db.get(AgentMutationReceipt,(d.owner,"delivery")) is not None


def test_source_bounds_and_arithmetic_overflow_do_not_create_receipts(operations):
    from backend.agent_tools.portfolio_operations import OperationInvalid
    m=operations;d=m.data;first=m.record()
    with d.sessions.begin() as db:db.get(Account,d.portfolio).description="x"*20001
    with pytest.raises(OperationSourceTooLarge):m.record("too-large")
    with d.sessions.begin() as db:db.get(Account,d.portfolio).description=""
    with pytest.raises(OperationInvalid):m.record("overflow",quantity=1e308,unit_price=1e308)
    with d.sessions() as db:
        assert db.get(AgentMutationReceipt,(d.owner,"too-large")) is None and db.get(AgentMutationReceipt,(d.owner,"overflow")) is None
        assert db.query(Transaction).filter(Transaction.portfolio_id==d.portfolio).count()==1


def test_operation_consent_requires_parent_and_does_not_expand_existing_grants(data):
    from backend.tests.test_mcp_portfolio_reads import consent_review
    from backend.services.oauth.store import OAuthError
    consent,view,args=consent_review(data)
    data.store.set_client_scopes(client_id=data.client,scopes=SCOPES)
    view=consent.review(request_id=args["request_id"],owner_id=data.owner,browser=args["browser"])
    assert "portfolio:operations:write" in view.available_scopes and "portfolio:operations:write" not in view.scopes
    with pytest.raises(OAuthError):consent.begin_authorization(client_id=data.client,redirect_uri=REDIRECT,resource=SETTINGS.resource,
        scope="connection:read portfolio:operations:write",state="synthetic",challenge=challenge_for(VERIFIER),browser="b"*43)
    with pytest.raises(OAuthError):consent.decide(**args,scopes=["connection:read","portfolio:operations:write"],portfolio_ids=[data.portfolio])
    consent.decide(**args,scopes=SCOPES,portfolio_ids=[data.portfolio])
    with data.sessions() as db:assert "portfolio:operations:write" not in db.get(OAuthGrant,data.grant).scopes


def test_cash_boolean_is_not_silently_recorded_as_one_currency_unit():
    with pytest.raises(ValidationError):OperationInput(type="deposit",amount=True,currency="USD",date="2026-01-02")


@pytest.mark.parametrize("evidence",[{"contribution_value":100,"contribution_currency":"GBp"},{"acquisition_date":0}])
def test_opening_evidence_does_not_infer_major_units_or_calendar_dates(evidence):
    with pytest.raises(ValidationError):OperationInput(type="opening",symbol="SYNTH",quantity=1,unit_price=None,currency=None,date="2026-01-02",opening={"basis_status":"unknown","provenance":"Synthetic",**evidence})
