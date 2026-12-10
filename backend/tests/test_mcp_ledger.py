"""Bounded recorded ledger inspection, native units and live source authority."""
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import event

from backend.agent_tools.ledger import LedgerReads
from backend.models import PortfolioORM, PortfolioTransactionORM as Transaction
from backend.models.oauth import OAuthGrant
from backend.services.oauth.store import OAuthError, challenge_for
from backend.tests.test_oauth_store import data, issue, redeem, REDIRECT
from backend.tests.test_mcp_portfolio_reads import consent_review


@pytest.fixture
def ledger(data):
    if data.engine.dialect.name == "sqlite": Transaction.__table__.create(data.engine, checkfirst=True)
    def add(**changes):
        values = dict(portfolio_id=data.portfolio, symbol="SYNTH", type="buy", shares=.25,
            price=100, currency="EUR", fees=1, fees_currency="GBP", date="2026-01-02", lot_id="recorded-label",
            notes="Synthetic execution rationale", operation_data={"PRIVATE_EMBEDDED_DATA": "x"*50000})
        values.update(changes)
        with data.sessions.begin() as db:
            row=Transaction(**values);db.add(row);db.flush();return row.id
    return SimpleNamespace(data=data, add=add, reads=LedgerReads(data.sessions))


@pytest.mark.asyncio
async def test_event_price_meanings_and_native_units_are_explicit_not_aggregated(ledger):
    d=ledger.data
    for kind in ("buy","sell","opening","dividend","deposit","withdrawal"):
        ledger.add(type=kind, shares=0 if kind in {"deposit","withdrawal","dividend"} else .25, fees=0 if kind=="opening" else 1)
    result=await ledger.reads.list(d.owner,(d.portfolio,),d.portfolio)
    assert result.status=="available" and len(result.transactions)==6
    rows={t.type:t for t in result.transactions}
    assert rows["buy"].price_semantics==rows["sell"].price_semantics=="recorded_unit_price"
    assert rows["opening"].price_semantics=="recorded_unit_cost_non_cash_opening"
    for kind in ("deposit","withdrawal","dividend"):
        assert rows[kind].price_semantics=="recorded_cash_amount" and rows[kind].shares==0
    assert rows["buy"].currency=="EUR" and rows["buy"].fees_currency=="GBP"
    assert "not_chronological" in result.pagination_semantics
    assert "not_durable_operation_receipt" in result.identity_semantics
    assert not result.operation_data_included and not result.generated_answer
    assert not {"total","balance","pnl","cash_delta"} & result.model_dump().keys()
    assert "notes" not in result.transactions[0].model_dump()


@pytest.mark.asyncio
async def test_unknown_price_and_units_remain_null_and_zero_remains_zero(ledger):
    d=ledger.data
    unknown=ledger.add(type="opening",price=None,currency=None,fees=0,fees_currency=None,date="")
    zero=ledger.add(price=0,currency="GBp",fees=0,fees_currency=None)
    detail=await ledger.reads.get(d.owner,None,d.portfolio,unknown)
    assert detail.status=="available" and detail.transaction.price is None and detail.transaction.currency is None
    assert detail.transaction.fees==0 and detail.transaction.fees_currency is None and detail.transaction.date==""
    known=await ledger.reads.get(d.owner,None,d.portfolio,zero)
    assert known.transaction.price==0 and known.transaction.currency=="GBp"


@pytest.mark.asyncio
async def test_owner_account_and_cursor_boundaries(ledger):
    d=ledger.data
    assert (await ledger.reads.list(d.owner,None,d.portfolio)).status=="empty"
    ids=sorted(ledger.add() for _ in range(5));foreign=ledger.add(portfolio_id=d.foreign)
    first=await ledger.reads.list(d.owner,None,d.portfolio,2)
    second=await ledger.reads.list(d.owner,None,d.portfolio,2,first.next_after_id)
    last=await ledger.reads.list(d.owner,None,d.portfolio,2,second.next_after_id)
    assert [str(t.id) for r in [first,second,last] for t in r.transactions]==ids
    assert first.has_more and second.has_more and not last.has_more and last.next_after_id is None
    for account in (d.foreign,str(uuid4())):
        assert (await ledger.reads.list(d.owner,None,account)).status=="not_found"
        assert (await ledger.reads.get(d.owner,None,account,foreign)).status=="not_found"
    assert (await ledger.reads.list(d.owner,(),d.portfolio)).status=="not_found"
    assert (await ledger.reads.get(d.owner,None,d.portfolio,foreign)).status=="not_found"
    for cursor in (foreign,str(uuid4())):
        bad=await ledger.reads.list(d.owner,None,d.portfolio,2,cursor)
        assert bad.status=="invalid_cursor" and not bad.transactions and not bad.has_more
    with d.sessions.begin() as db:db.delete(db.get(Transaction,str(first.next_after_id)))
    assert (await ledger.reads.list(d.owner,None,d.portfolio,2,first.next_after_id)).status=="invalid_cursor"
    with pytest.raises(ValueError):await ledger.reads.list(d.owner,None,d.portfolio,True)
    with pytest.raises(ValueError):await ledger.reads.get(d.owner,None,d.portfolio,"bad-id")


@pytest.mark.asyncio
async def test_projection_excludes_embedded_json_and_bounds_narrative_in_sql(ledger):
    d=ledger.data;identity=ledger.add(notes="á"*50000)
    statements=[]
    def sql(_c,_cu,statement,_p,_co,_m):statements.append(statement)
    event.listen(d.engine,"before_cursor_execute",sql)
    try:
        result=await ledger.reads.list(d.owner,None,d.portfolio)
        assert result.status=="available"
        assert "portfolio_transactions.notes" not in " ".join(statements) and "operation_data" not in " ".join(statements)
        statements.clear()
        detail=await ledger.reads.get(d.owner,None,d.portfolio,identity)
        assert detail.status=="partial" and detail.transaction.truncated_fields==["notes"]
        assert len(detail.transaction.notes)==20000 and detail.transaction.notes_characters==50000
        assert "substr(portfolio_transactions.notes" in " ".join(statements).lower()
        assert "operation_data" not in " ".join(statements) and "PRIVATE_EMBEDDED_DATA" not in detail.model_dump_json()
    finally:event.remove(d.engine,"before_cursor_execute",sql)


@pytest.mark.asyncio
async def test_suspect_records_partial_and_invalid_or_failed_reads_unavailable(ledger,monkeypatch):
    d=ledger.data
    identity=ledger.add(type="legacy",price=-1,fees=-2)
    partial=await ledger.reads.list(d.owner,None,d.portfolio)
    assert partial.status=="partial" and partial.transactions[0].price_semantics=="not_established_for_recorded_type"
    assert set(partial.transactions[0].issues)=={"recorded_type_unknown","recorded_negative_price","recorded_negative_fees"}
    with d.sessions.begin() as db:db.get(Transaction,identity).price=float("inf")
    assert (await ledger.reads.list(d.owner,None,d.portfolio)).status=="unavailable"
    def fail(*args,**kwargs):raise RuntimeError("PRIVATE_SQL_ERROR")
    monkeypatch.setattr(ledger.reads,"_read",fail)
    result=await ledger.reads.get(d.owner,None,d.portfolio,identity)
    assert result.status=="unavailable" and result.transaction is None and "PRIVATE" not in result.model_dump_json()


def test_ledger_consent_needs_parent_but_not_holdings_and_preserves_old_grants(data):
    consent,view,args=consent_review(data)
    scopes=["connection:read","portfolio:read","portfolio:ledger"]
    data.store.set_client_scopes(client_id=data.client,scopes=scopes)
    view=consent.review(request_id=args["request_id"],owner_id=data.owner,browser=args["browser"])
    assert "portfolio:ledger" in view.available_scopes and "portfolio:ledger" not in view.scopes
    with pytest.raises(OAuthError):consent.begin_authorization(client_id=data.client,redirect_uri=REDIRECT,
        resource=consent.settings.resource,scope="connection:read portfolio:ledger",state="synthetic",challenge=challenge_for("a"*64),browser="b"*43)
    with pytest.raises(OAuthError):consent.decide(**args,scopes=["connection:read","portfolio:ledger"],portfolio_ids=[data.portfolio])
    consent.decide(**args,scopes=scopes,portfolio_ids=[data.portfolio])
    with data.sessions() as db:assert "portfolio:ledger" not in db.get(OAuthGrant,data.grant).scopes


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["source_transfer","account_transfer","restriction","deleted","revoked"])
async def test_delivery_checks_current_transaction_binding(ledger,monkeypatch,change):
    from backend.services.oauth.runtime import build_runtime
    from backend.agent_tools import permissions
    from mcp.server.mcpserver.exceptions import ToolError
    d=ledger.data;identity=ledger.add()
    scopes=["connection:read","portfolio:read","portfolio:ledger"]
    d.store.set_client_scopes(client_id=d.client,scopes=scopes)
    grant=d.store.create_grant(owner_id=d.owner,client_id=d.client,name="Read",scopes=scopes,portfolio_ids=None)
    pair=redeem(d,issue(d,grant_id=grant))
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=pair.access_token))
    original=LedgerReads.get
    async def read_then_change(self,*args,**kwargs):
        result=await original(self,*args,**kwargs);assert result.transaction is not None
        with d.sessions.begin() as db:
            if change=="source_transfer":db.get(Transaction,identity).portfolio_id=d.foreign
            elif change=="account_transfer":db.get(PortfolioORM,d.portfolio).user_id=d.other
            elif change=="restriction":db.get(OAuthGrant,grant).portfolio_ids=[]
            elif change=="deleted":db.delete(db.get(Transaction,identity))
            else:db.get(OAuthGrant,grant).revoked_at=d.clock[0]
        return result
    monkeypatch.setattr(LedgerReads,"get",read_then_change)
    server=build_runtime(d.sessions,d.store.settings).mcp
    with pytest.raises(ToolError) as error:await server.call_tool("portfolio_transaction_get",{"portfolio_id":d.portfolio,"transaction_id":identity})
    assert "Synthetic execution rationale" not in str(error.value)
