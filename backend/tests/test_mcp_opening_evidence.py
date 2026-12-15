"""Bounded opening evidence, explicit authority and read-only delivery checks."""
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import event

from backend.agent_tools.opening_evidence import OpeningEvidenceReads
from backend.models import PortfolioORM, PortfolioTransactionORM as Transaction
from backend.models.oauth import OAuthGrant
from backend.services import portfolio_repairs as repairs
from backend.services.oauth.store import OAuthError, challenge_for
from backend.tests.test_oauth_store import data, issue, redeem, REDIRECT  # noqa: F401
from backend.tests.test_portfolio_repairs import repair_data  # noqa: F401
from backend.tests.test_mcp_portfolio_reads import consent_review


@pytest.fixture
def evidence(repair_data):
    d=repair_data
    return SimpleNamespace(data=d,reads=OpeningEvidenceReads(d.sessions))


@pytest.mark.asyncio
async def test_unknown_zero_and_prior_evidence_are_recorded_not_inferred(evidence):
    d=evidence.data
    result=await evidence.reads.get(d.owner,None,d.portfolio,d.opening)
    assert result.status=="available" and result.evidence.price is None and result.evidence.currency is None
    assert result.evidence.opening.acquisition_date is None and result.evidence.evidence_revision==0
    assert result.history==[] and result.history_count==0 and not result.history_truncated
    with d.sessions.begin() as db:
        repairs.repair_opening(db,d.owner,d.portfolio,d.opening,d.payload.model_copy(update={"price":0}))
    current=await evidence.reads.get(d.owner,(d.portfolio,),d.portfolio,d.opening)
    assert current.status=="available" and current.evidence.price==0 and current.evidence.currency=="EUR"
    assert current.evidence.opening.acquisition_date=="2026-01-02" and current.evidence.evidence_revision==1
    assert current.history_count==1 and current.history[0].price is None and current.history[0].currency is None
    assert current.history[0].opening.basis_status=="unknown" and current.history[0].reason==d.payload.reason
    serialized=current.model_dump_json()
    assert "request_hash" not in serialized and "applied_repairs" not in serialized and "repair_id" not in serialized
    assert not current.raw_operation_data_included and not current.generated_answer


@pytest.mark.asyncio
async def test_recent_history_is_bounded_and_incompleteness_explicit(evidence):
    d=evidence.data
    for revision in range(7):
        with d.sessions.begin() as db:
            repairs.repair_opening(db,d.owner,d.portfolio,d.opening,d.payload.model_copy(
                update={"repair_id":uuid4(),"expected_revision":revision,"price":10+revision}))
    result=await evidence.reads.get(d.owner,None,d.portfolio,d.opening)
    assert result.status=="partial" and result.history_truncated and result.history_count==7
    assert [entry.revision for entry in result.history]==[6,5,4,3,2]
    assert result.evidence.evidence_revision==7 and result.evidence.price==16
    assert result.issues==["opening_history_truncated"]


@pytest.mark.asyncio
async def test_scope_and_exact_source_binding_exclude_other_rows(evidence):
    d=evidence.data
    for account,source,ids in [(d.foreign,d.opening,None),(d.portfolio,d.transaction,None),
            (d.second,d.opening,None),(d.portfolio,d.opening,()),(d.portfolio,str(uuid4()),None)]:
        result=await evidence.reads.get(d.owner,ids,account,source)
        assert result.status=="not_found" and result.evidence is None and not result.history and result.history_count is None
    assert (await evidence.reads.get(d.other,None,d.portfolio,d.opening)).status=="not_found"
    with pytest.raises(ValueError):await evidence.reads.get(d.owner,None,d.portfolio,"bad-id")


@pytest.mark.asyncio
async def test_sql_projection_bounds_before_decoding_and_never_loads_notes(evidence):
    d=evidence.data
    with d.sessions.begin() as db:
        row=db.get(Transaction,d.opening)
        row.notes="PRIVATE_UNRELATED_RATIONALE"*20000
        row.operation_data={**row.operation_data,"PRIVATE_UNRELATED_JSON":"do not disclose"}
    statements=[]
    def sql(_c,_cu,statement,_p,_co,_m):statements.append(statement)
    event.listen(d.engine,"before_cursor_execute",sql)
    try:result=await evidence.reads.get(d.owner,None,d.portfolio,d.opening)
    finally:event.remove(d.engine,"before_cursor_execute",sql)
    assert result.status=="available"
    query=" ".join(statements).lower()
    assert "substr(cast(portfolio_transactions.operation_data" in query and "portfolio_transactions.notes" not in query
    assert all(s.lstrip().lower().startswith("select") for s in statements)
    assert "PRIVATE_UNRELATED" not in result.model_dump_json()


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["oversized_json","oversized_provenance","malformed","nonfinite","invalid_history"])
async def test_oversized_or_invalid_evidence_never_returns_partial_source(evidence,change,caplog):
    d=evidence.data
    with d.sessions.begin() as db:
        row=db.get(Transaction,d.opening);body=dict(row.operation_data)
        if change=="oversized_json":body["private"]= "PRIVATE_SOURCE"*7000
        elif change=="oversized_provenance":body["opening"]={**body["opening"],"provenance":"x"*2001}
        elif change=="malformed":body["opening"]="PRIVATE_SOURCE"
        elif change=="nonfinite":row.price=float("inf")
        else:body["evidence_history"]=[{"opening":"PRIVATE_SOURCE"}]
        row.operation_data=body
    result=await evidence.reads.get(d.owner,None,d.portfolio,d.opening)
    assert result.status=="unavailable" and result.evidence is None and not result.history and result.history_count is None
    assert "PRIVATE_SOURCE" not in result.model_dump_json()+caplog.text


@pytest.mark.asyncio
async def test_legacy_recorded_units_and_incomplete_basis_are_not_normalized(evidence):
    d=evidence.data
    with d.sessions.begin() as db:
        row=db.get(Transaction,d.opening);row.price=0;row.currency="GBp"
        row.operation_data={"opening":{"provenance":"Legacy source","contribution_currency":"GBp"}}
    result=await evidence.reads.get(d.owner,None,d.portfolio,d.opening)
    assert result.status=="partial" and result.issues==["recorded_basis_incomplete"]
    assert result.evidence.currency=="GBp" and result.evidence.opening.contribution_currency=="GBp"
    assert result.evidence.opening.acquisition_date is None and result.evidence.price==0


def test_evidence_scope_requires_parent_and_never_expands_old_grants(data):
    consent,view,args=consent_review(data)
    scopes=["connection:read","portfolio:read","portfolio:evidence"]
    data.store.set_client_scopes(client_id=data.client,scopes=scopes)
    view=consent.review(request_id=args["request_id"],owner_id=data.owner,browser=args["browser"])
    assert "portfolio:evidence" in view.available_scopes and "portfolio:evidence" not in view.scopes
    with pytest.raises(OAuthError):consent.begin_authorization(client_id=data.client,redirect_uri=REDIRECT,
        resource=consent.settings.resource,scope="connection:read portfolio:evidence",state="synthetic",challenge=challenge_for("a"*64),browser="b"*43)
    with pytest.raises(OAuthError):consent.decide(**args,scopes=["connection:read","portfolio:evidence"],portfolio_ids=[data.portfolio])
    consent.decide(**args,scopes=scopes,portfolio_ids=[data.portfolio])
    with data.sessions() as db:assert "portfolio:evidence" not in db.get(OAuthGrant,data.grant).scopes


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["source_transfer","account_transfer","restriction","deleted","revoked","source_type"])
async def test_delivery_rechecks_live_grant_account_and_opening_identity(evidence,monkeypatch,change):
    from backend.agent_tools import permissions
    from backend.services.oauth.runtime import build_runtime
    from mcp.server.mcpserver.exceptions import ToolError
    d=evidence.data;scopes=["connection:read","portfolio:read","portfolio:evidence"]
    d.store.set_client_scopes(client_id=d.client,scopes=scopes)
    grant=d.store.create_grant(owner_id=d.owner,client_id=d.client,name="Read",scopes=scopes,portfolio_ids=None)
    pair=redeem(d,issue(d,grant_id=grant))
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=pair.access_token))
    original=OpeningEvidenceReads.get
    async def read_then_change(self,*args,**kwargs):
        result=await original(self,*args,**kwargs);assert result.evidence is not None
        with d.sessions.begin() as db:
            if change=="source_transfer":db.get(Transaction,d.opening).portfolio_id=d.foreign
            elif change=="account_transfer":db.get(PortfolioORM,d.portfolio).user_id=d.other
            elif change=="restriction":db.get(OAuthGrant,grant).portfolio_ids=[]
            elif change=="deleted":db.delete(db.get(Transaction,d.opening))
            elif change=="source_type":db.get(Transaction,d.opening).type="buy"
            else:db.get(OAuthGrant,grant).revoked_at=d.clock[0]
        return result
    monkeypatch.setattr(OpeningEvidenceReads,"get",read_then_change)
    server=build_runtime(d.sessions,d.store.settings).mcp
    with pytest.raises(ToolError) as error:
        await server.call_tool("portfolio_opening_evidence_get",{"portfolio_id":d.portfolio,"transaction_id":d.opening})
    assert "Synthetic transfer" not in str(error.value)
