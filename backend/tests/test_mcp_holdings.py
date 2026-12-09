"""Recorded lot reads: provenance, unknown basis, bounds and live source authority."""
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import event

from backend.agent_tools.holdings import HoldingReads
from backend.models import PortfolioHoldingORM as Holding, PortfolioORM
from backend.models.oauth import OAuthGrant
from backend.services.oauth.store import OAuthError, challenge_for
from backend.tests.test_oauth_store import data, issue, redeem, REDIRECT
from backend.tests.test_mcp_portfolio_reads import consent_review


@pytest.fixture
def lots(data):
    if data.engine.dialect.name == "sqlite":
        Holding.__table__.create(data.engine, checkfirst=True)
    def add(**changes):
        values = dict(portfolio_id=data.portfolio, symbol="SYNTH", shares=.125,
            cost_basis_per_share=100, cost_basis_currency="USD", lot_id=str(uuid4()), notes="Synthetic lot narrative")
        values.update(changes)
        with data.sessions.begin() as db:
            row = Holding(**values); db.add(row); db.flush(); return row.id
    return SimpleNamespace(data=data, add=add, reads=HoldingReads(data.sessions))


@pytest.mark.asyncio
async def test_records_are_lots_not_aggregated_positions_and_unknown_basis_stays_null(lots):
    d=lots.data
    unknown=lots.add(cost_basis_per_share=None, cost_basis_currency=None, purchase_date="")
    zero=lots.add(cost_basis_per_share=0, purchase_date="2026-01-02")
    lots.add(portfolio_id=d.foreign, notes="PRIVATE_FOREIGN_NARRATIVE")
    result=await lots.reads.list(d.owner,(d.portfolio,),d.portfolio)
    assert result.status=="available" and len(result.holdings)==2
    assert {h.symbol for h in result.holdings}=={"SYNTH"}  # separate original lots
    indexed={str(h.id):h for h in result.holdings}
    assert indexed[unknown].cost_basis_per_share is None and indexed[unknown].cost_basis_currency is None
    assert indexed[zero].cost_basis_per_share==0
    assert "notes" not in indexed[unknown].model_dump()
    detail=await lots.reads.get(d.owner,None,d.portfolio,unknown)
    assert detail.holding.notes=="Synthetic lot narrative" and detail.holding.notes_characters==23
    assert "not_ledger" in detail.cost_semantics and "not_verified_acquisition_date" in detail.date_semantics
    assert "no_content_revision" in detail.snapshot_semantics and not detail.generated_answer
    assert "PRIVATE_FOREIGN" not in result.model_dump_json()


@pytest.mark.asyncio
async def test_empty_and_unapproved_accounts_and_cross_account_lots(lots):
    d=lots.data
    foreign=lots.add(portfolio_id=d.foreign)
    for pid in (d.foreign,str(uuid4())):
        result=await lots.reads.list(d.owner,(d.portfolio,),pid)
        assert result.status=="not_found" and not result.holdings
        assert (await lots.reads.get(d.owner,(d.portfolio,),pid,foreign)).status=="not_found"
    assert (await lots.reads.list(d.owner,(),d.portfolio)).status=="not_found"
    assert (await lots.reads.list(d.owner,None,d.portfolio)).status=="empty"
    assert (await lots.reads.get(d.owner,None,d.portfolio,foreign)).status=="not_found"
    with d.sessions() as db:
        assert db.query(Holding).filter_by(portfolio_id=d.portfolio).count()==0


@pytest.mark.asyncio
async def test_pages_keep_account_identity_and_validate_anchors(lots):
    d=lots.data
    ids=sorted(lots.add() for _ in range(5))
    first=await lots.reads.list(d.owner,None,d.portfolio,2)
    second=await lots.reads.list(d.owner,None,d.portfolio,2,first.next_after_id)
    last=await lots.reads.list(d.owner,None,d.portfolio,2,second.next_after_id)
    assert [str(h.id) for r in [first,second,last] for h in r.holdings]==ids
    assert first.has_more and second.has_more and not last.has_more and last.next_after_id is None
    foreign=lots.add(portfolio_id=d.foreign)
    for anchor in (foreign,str(uuid4())):
        bad=await lots.reads.list(d.owner,None,d.portfolio,2,anchor)
        assert bad.status=="invalid_cursor" and not bad.holdings and not bad.has_more
    with d.sessions.begin() as db: db.delete(db.get(Holding,str(first.next_after_id)))
    assert (await lots.reads.list(d.owner,None,d.portfolio,2,first.next_after_id)).status=="invalid_cursor"
    with pytest.raises(ValueError): await lots.reads.list(d.owner,None,d.portfolio,True)
    with pytest.raises(ValueError): await lots.reads.get(d.owner,None,d.portfolio,"not-a-uuid")


@pytest.mark.asyncio
async def test_sql_text_bounds_and_invalid_values_never_become_zero(lots):
    d=lots.data
    identity=lots.add(notes="x"*50000)
    statements=[]
    def sql(_c,_cu,statement,_p,_co,_m):statements.append(statement)
    event.listen(d.engine,"before_cursor_execute",sql)
    try:
        page=await lots.reads.list(d.owner,None,d.portfolio)
        assert page.status=="available" and "portfolio_holdings.notes" not in " ".join(statements)
        statements.clear()
        result=await lots.reads.get(d.owner,None,d.portfolio,identity)
        assert result.status=="partial" and result.holding.truncated_fields==["notes"]
        assert len(result.holding.notes)==20000 and result.holding.notes_characters==50000
        assert "substr(portfolio_holdings.notes" in " ".join(statements).lower()
    finally:event.remove(d.engine,"before_cursor_execute",sql)
    with d.sessions.begin() as db: db.get(Holding,identity).shares=0
    partial=await lots.reads.list(d.owner,None,d.portfolio)
    assert partial.status=="partial" and partial.holdings[0].issues==["recorded_quantity_nonpositive"]
    with d.sessions.begin() as db: db.get(Holding,identity).cost_basis_per_share=float("inf")
    unavailable=await lots.reads.list(d.owner,None,d.portfolio)
    assert unavailable.status=="unavailable" and not unavailable.holdings


def test_holdings_consent_needs_account_reading_and_does_not_expand_old_grants(data):
    consent,view,args=consent_review(data)
    scopes=["connection:read","portfolio:read","portfolio:holdings"]
    data.store.set_client_scopes(client_id=data.client,scopes=scopes)
    view=consent.review(request_id=args["request_id"],owner_id=data.owner,browser=args["browser"])
    assert "portfolio:holdings" in view.available_scopes and "portfolio:holdings" not in view.scopes
    with pytest.raises(OAuthError) as missing_parent:
        consent.begin_authorization(client_id=data.client, redirect_uri=REDIRECT,
            resource=consent.settings.resource, scope="connection:read portfolio:holdings",
            state="synthetic", challenge=challenge_for("a"*64), browser="b"*43)
    assert missing_parent.value.code == "invalid_scope"
    with pytest.raises(OAuthError):consent.decide(**args,scopes=["connection:read","portfolio:holdings"],portfolio_ids=[data.portfolio])
    consent.decide(**args,scopes=scopes,portfolio_ids=[data.portfolio])
    with data.sessions() as db:assert "portfolio:holdings" not in db.get(OAuthGrant,data.grant).scopes


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["lot_transfer","account_transfer","restriction","deleted","revoked"])
async def test_delivery_checks_current_lot_binding_and_owner(lots,monkeypatch,change):
    from backend.services.oauth.runtime import build_runtime
    from backend.agent_tools import permissions
    from mcp.server.mcpserver.exceptions import ToolError
    d=lots.data;identity=lots.add()
    scopes=["connection:read","portfolio:read","portfolio:holdings"]
    d.store.set_client_scopes(client_id=d.client,scopes=scopes)
    grant=d.store.create_grant(owner_id=d.owner,client_id=d.client,name="Read",scopes=scopes,portfolio_ids=None)
    pair=redeem(d,issue(d,grant_id=grant))
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=pair.access_token))
    original=HoldingReads.get
    async def read_then_change(self,*args,**kwargs):
        result=await original(self,*args,**kwargs);assert result.holding is not None
        with d.sessions.begin() as db:
            if change=="lot_transfer":db.get(Holding,identity).portfolio_id=d.foreign
            elif change=="account_transfer":db.get(PortfolioORM,d.portfolio).user_id=d.other
            elif change=="restriction":db.get(OAuthGrant,grant).portfolio_ids=[]
            elif change=="deleted":db.delete(db.get(Holding,identity))
            else:db.get(OAuthGrant,grant).revoked_at=d.clock[0]
        return result
    monkeypatch.setattr(HoldingReads,"get",read_then_change)
    server=build_runtime(d.sessions,d.store.settings).mcp
    with pytest.raises(ToolError) as error:await server.call_tool("portfolio_holding_get",{"portfolio_id":d.portfolio,"holding_id":identity})
    assert "Synthetic lot narrative" not in str(error.value)
