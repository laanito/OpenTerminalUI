"""One-account shared reporting: bounded providers, honest totals and authority."""
from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import event

from backend.agent_tools import reporting
from backend.agent_tools.reporting import PortfolioReports
from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction
from backend.models.oauth import OAuthGrant
from backend.tests.test_oauth_store import data, issue, redeem, REDIRECT
from backend.tests.test_mcp_portfolio_reads import consent_review
from backend.services.oauth.store import OAuthError, challenge_for
from backend.services.portfolio_reporting import consolidate_portfolios


@pytest.fixture
def reports(data):
    if data.engine.dialect.name == "sqlite":
        Holding.__table__.create(data.engine,checkfirst=True)
        Transaction.__table__.create(data.engine,checkfirst=True)
    calls=[]
    async def quote(symbol):
        calls.append(("quote",symbol))
        return {"current_price":120,"currency":"EUR","exchange":"XETRA","company_name":"Synthetic"}
    async def rate(source,target,day):
        calls.append((source,target,day))
        return dict(base_currency=source,quote_currency=target,rate=1.2,rate_at=datetime(2026,1,1),requested_date=day,
            source="synthetic",source_symbol=source+target,freshness="historical" if day else "current",cache_status="miss",degraded=False,degraded_reason=None)
    def add(*,model=Holding,**changes):
        values=dict(portfolio_id=data.portfolio,symbol="SYNTH",shares=1,lot_id="lot")
        if model is Holding: values.update(cost_basis_per_share=100,cost_basis_currency="EUR",purchase_date="2026-01-02",notes="PRIVATE_LOT_NOTES")
        else: values.update(type="buy",price=100,currency="EUR",fees=2,fees_currency="GBP",date="2026-01-02",notes="PRIVATE_RATIONALE",operation_data={"PRIVATE_OPERATION_DATA":"x"*50000})
        with data.sessions.begin() as db:
            row=model(**(values|changes));db.add(row);db.flush();return row.id
    with data.sessions.begin() as db:
        a=db.get(Account,data.portfolio);a.currency="USD";a.starting_cash=1000;a.created_at=datetime(2026,1,1)
        a.opening_cash_recorded_amount=1000;a.opening_cash_recorded_currency="USD";a.opening_cash_recorded_at=a.created_at
    return SimpleNamespace(data=data,add=add,calls=calls,quote=quote,rate=rate,reads=PortfolioReports(data.sessions,snapshot=quote,resolve_rate=rate))


@pytest.mark.asyncio
async def test_recovered_origin_transports_only_bounded_valuation_scalars(reports):
    from backend.models import PortfolioCashRecovery, BrainChunkORM
    from backend.services.portfolio_cash_recovery import review_recovery, recover_opening_cash, RecoveryRequest
    from datetime import date
    d=reports.data
    if d.engine.dialect.name=="sqlite":
        for model in (PortfolioCashRecovery,BrainChunkORM):model.__table__.create(d.engine,checkfirst=True)
    with d.sessions.begin() as db:
        row=db.get(Account,d.portfolio)
        row.opening_cash_recorded_amount=row.opening_cash_recorded_currency=row.opening_cash_recorded_at=None
        db.flush()
        view=review_recovery(db,d.owner,d.portfolio)
        recover_opening_cash(db,d.owner,d.portfolio,operation_id="synthetic-recovery",actor="PRIVATE-ACTOR",
            request=RecoveryRequest(expected_revision=0,source_fingerprint=view["source_fingerprint"],
                currency="EUR",boundary_date=date(2026,1,2),provenance="PRIVATE-PROVENANCE",reason="PRIVATE-REASON"))
    statements=[]
    def sql(_c,_cu,statement,_p,_co,_m):statements.append(statement)
    event.listen(d.engine,"before_cursor_execute",sql)
    try:result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    finally:event.remove(d.engine,"before_cursor_execute",sql)
    assert result.status=="available" and result.opening_cash.origin_status=="recovered"
    assert result.opening_cash.evidence_revision==1 and result.opening_cash.evidence_recorded_at
    assert result.opening_cash.method=="recovered_opening_boundary" and result.metrics.cash_balance.value==1200
    assert "PRIVATE" not in result.model_dump_json()
    selected=" ".join(statements).lower()
    assert "portfolio_cash_recoveries" in selected
    assert all("portfolio_cash_recoveries."+field not in selected for field in ("provenance","reason","actor","request_hash","operation_id"))
    # Transport through both closed response models, including explicit nulls.
    from backend.api.routes.portfolios import PortfolioReportOpeningCash
    assert PortfolioReportOpeningCash.model_validate_json(result.opening_cash.model_dump_json()).origin_status=="recovered"
    assert reporting.ReportResult.model_validate_json(result.model_dump_json()).opening_cash.evidence_revision==1


@pytest.mark.asyncio
async def test_report_reuses_shared_dated_fx_and_preserves_known_components(reports):
    d=reports.data;reports.add();reports.add(model=Transaction)
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="available" and result.holdings_count==result.transactions_count==1
    assert result.metrics.market_value.value==144 and result.metrics.cash_balance.value==pytest.approx(877.6)
    assert result.metrics.fees.value==2.4
    assert {r.base_currency for r in result.fx_rates}=={"EUR","GBP"}
    account,holdings,txs=reports.reads._load(d.owner,None,d.portfolio)
    raw=await consolidate_portfolios(portfolios=[account],holdings=holdings,transactions=txs,quotes={"SYNTH":await reports.quote("SYNTH")},reporting_currency="USD",resolve_rate=reports.rate,as_of=result.as_of)
    assert result.metrics.model_dump()==raw["metrics"]
    assert not result.narratives_included and not result.operation_data_included and not result.generated_answer
    assert "PRIVATE" not in result.model_dump_json() and "not_simultaneous" in result.time_semantics
    euro=await reports.reads.get(d.owner,None,d.portfolio,"EUR")
    assert euro.metrics.market_value.value==120 and euro.reporting_currency=="EUR"
    assert "not_verified_deposit_date" in result.opening_cash_semantics


@pytest.mark.asyncio
async def test_missing_quote_cost_and_fx_do_not_become_complete_totals(reports):
    d=reports.data;reports.add(cost_basis_per_share=None,cost_basis_currency=None)
    async def no_quote(symbol):raise RuntimeError("PRIVATE_PROVIDER_ERROR")
    reports.reads.snapshot=no_quote
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="partial" and result.metrics.market_value.value is None
    assert result.metrics.market_value.known_value==0 and result.metrics.cost_basis.value is None
    assert result.quote_inputs[0].price is None and result.quote_inputs[0].status=="unavailable"
    assert result.accounting_issue_count and "PRIVATE" not in result.model_dump_json()
    reports.reads.snapshot=reports.quote
    async def no_rate(*args):raise RuntimeError("PRIVATE_RATE_ERROR")
    reports.reads.resolve_rate=no_rate
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="partial" and result.metrics.market_value.value is None and result.fx_rates==[]
    assert "PRIVATE_RATE_ERROR" not in result.model_dump_json()  # shared engine error text is sanitized below


@pytest.mark.asyncio
async def test_opening_acquisition_leaf_retains_shared_accounting_semantics_without_narratives(reports):
    d=reports.data;reports.add();reports.add(model=Transaction,type="opening",fees=0,
        operation_data={"opening":{"acquisition_date":"2025-12-01","PRIVATE":"x"*50000},"request_hash":"PRIVATE"})
    statements=[]
    def sql(_c,_cu,statement,_p,_co,_m):statements.append(statement)
    event.listen(d.engine,"before_cursor_execute",sql)
    try: result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    finally:event.remove(d.engine,"before_cursor_execute",sql)
    assert result.status=="available" and any(str(c[2])=="2025-12-01" for c in reports.calls if len(c)==3)
    sql_text=" ".join(statements).lower()
    assert "portfolio_holdings.notes" not in sql_text and "portfolio_transactions.notes" not in sql_text
    assert "json_extract" in sql_text or "->>" in sql_text
    assert "PRIVATE" not in result.model_dump_json()


@pytest.mark.asyncio
async def test_owner_scope_and_empty_account_never_create_or_call_providers(reports):
    d=reports.data
    for identity,ids in [(d.foreign,None),(str(uuid4()),None),(d.portfolio,())]:
        result=await reports.reads.get(d.owner,ids,identity,"USD")
        assert result.status=="not_found" and result.metrics is None
    result=await reports.reads.get(d.owner,(d.portfolio,),d.portfolio,"USD")
    assert result.status=="available" and result.metrics.cash_balance.value==1000 and result.metrics.market_value.value==0
    assert result.holdings_count==result.transactions_count==0 and reports.calls==[]
    with pytest.raises(ValueError):await reports.reads.get(d.owner,None,d.portfolio,"GBp")


@pytest.mark.asyncio
@pytest.mark.parametrize("bound",["MAX_HOLDINGS","MAX_TRANSACTIONS","MAX_SYMBOLS"])
async def test_source_scan_budget_rejects_before_any_provider_or_partial_aggregate(reports,monkeypatch,bound):
    d=reports.data
    monkeypatch.setattr(reporting,bound,1)
    for i in range(2):reports.add(model=Transaction if bound=="MAX_TRANSACTIONS" else Holding,symbol=f"SYNTH{i}")
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="scope_too_large" and result.metrics is None and reports.calls==[]


@pytest.mark.asyncio
async def test_fx_budget_and_provider_deadline_do_not_return_partial_budget_totals(reports,monkeypatch):
    import asyncio
    d=reports.data;reports.add();reports.add(model=Transaction)
    monkeypatch.setattr(reporting,"MAX_FX",1)
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="scope_too_large" and result.metrics is None
    monkeypatch.setattr(reporting,"REPORT_SECONDS",.01)
    async def slow(symbol):await asyncio.sleep(10)
    reports.reads.snapshot=slow
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="unavailable" and result.metrics is None


@pytest.mark.asyncio
async def test_bad_record_values_and_bound_evidence_fail_closed(reports):
    d=reports.data;identity=reports.add(shares=float("inf"))
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="unavailable" and result.metrics is None and reports.calls==[]
    with d.sessions.begin() as db:db.get(Holding,identity).shares=1
    async def bad_quote(symbol):return {"current_price":120,"currency":"X"*10000}
    reports.reads.snapshot=bad_quote
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="partial" and result.quote_inputs[0].price is None
    assert len(result.model_dump_json())<10000


@pytest.mark.asyncio
async def test_issue_output_is_bounded_with_explicit_total_count(reports):
    d=reports.data
    for i in range(25):reports.add(cost_basis_currency=None,lot_id=f"lot{i}")
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="partial" and result.accounting_issue_count>=25
    assert len(result.accounting_issues)==20 and result.details_truncated


def test_reporting_consent_requires_parent_independently_of_holdings_and_ledger(data):
    consent,view,args=consent_review(data)
    scopes=["connection:read","portfolio:read","portfolio:report"]
    data.store.set_client_scopes(client_id=data.client,scopes=scopes)
    view=consent.review(request_id=args["request_id"],owner_id=data.owner,browser=args["browser"])
    assert "portfolio:report" in view.available_scopes and "portfolio:report" not in view.scopes
    with pytest.raises(OAuthError):consent.begin_authorization(client_id=data.client,redirect_uri=REDIRECT,
        resource=consent.settings.resource,scope="connection:read portfolio:report",state="synthetic",challenge=challenge_for("a"*64),browser="b"*43)
    with pytest.raises(OAuthError):consent.decide(**args,scopes=["connection:read","portfolio:report"],portfolio_ids=[data.portfolio])
    consent.decide(**args,scopes=scopes,portfolio_ids=[data.portfolio])
    with data.sessions() as db:assert "portfolio:report" not in db.get(OAuthGrant,data.grant).scopes


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["holding_transfer","transaction_transfer","account_transfer","added","deleted","restriction","revoked"])
async def test_report_delivery_rechecks_account_and_all_source_membership(reports,monkeypatch,change):
    from backend.services.oauth.runtime import build_runtime
    from backend.agent_tools import permissions
    from mcp.server.mcpserver.exceptions import ToolError
    d=reports.data;holding=reports.add();tx=reports.add(model=Transaction)
    scopes=["connection:read","portfolio:read","portfolio:report"]
    d.store.set_client_scopes(client_id=d.client,scopes=scopes)
    grant=d.store.create_grant(owner_id=d.owner,client_id=d.client,name="Report",scopes=scopes,portfolio_ids=None)
    pair=redeem(d,issue(d,grant_id=grant))
    monkeypatch.setattr(permissions,"get_access_token",lambda:SimpleNamespace(token=pair.access_token))
    original=PortfolioReports.get
    async def read_then_change(self,*args,**kwargs):
        self.snapshot=reports.quote;self.resolve_rate=reports.rate
        result=await original(self,*args,**kwargs);assert result.metrics is not None
        with d.sessions.begin() as db:
            if change=="holding_transfer":db.get(Holding,holding).portfolio_id=d.foreign
            elif change=="transaction_transfer":db.get(Transaction,tx).portfolio_id=d.foreign
            elif change=="account_transfer":db.get(Account,d.portfolio).user_id=d.other
            elif change=="added":db.add(Holding(portfolio_id=d.portfolio,symbol="OTHER",shares=1))
            elif change=="deleted":db.delete(db.get(Transaction,tx))
            elif change=="restriction":db.get(OAuthGrant,grant).portfolio_ids=[]
            elif change=="revoked":db.get(OAuthGrant,grant).revoked_at=d.clock[0]
        return result
    monkeypatch.setattr(PortfolioReports,"get",read_then_change)
    runtime=build_runtime(d.sessions,d.store.settings)
    # Runtime/store clock uses wall time, so align it with this fixture's tokens.
    runtime.store.clock=lambda:d.clock[0]
    with pytest.raises(ToolError):await runtime.mcp.call_tool("portfolio_report",{"portfolio_id":d.portfolio,"reporting_currency":"USD"})


@pytest.mark.asyncio
async def test_recorded_minor_unit_is_not_silently_uppercased_to_major_currency(reports):
    d=reports.data;reports.add(cost_basis_currency="GBp")
    result=await reports.reads.get(d.owner,None,d.portfolio,"GBP")
    assert result.status=="unavailable" and result.metrics is None and reports.calls==[]


@pytest.mark.asyncio
async def test_degraded_fx_preserves_provenance_without_claiming_live_quotes(reports):
    d=reports.data;reports.add()
    async def stale(source,target,day):
        return {**await reports.rate(source,target,day),"cache_status":"stale","degraded":True,"degraded_reason":"Synthetic stale cache"}
    reports.reads.resolve_rate=stale
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="degraded" and result.metrics.market_value.value==144
    assert result.degraded_reasons==["Synthetic stale cache"] and result.fx_rates[0].cache_status=="stale"
    assert result.quote_inputs[0].time_semantics=="snapshot_adapter_market_time_not_established"


@pytest.mark.asyncio
async def test_fx_evidence_must_match_requested_pair_and_date(reports):
    d=reports.data;reports.add()
    async def wrong_pair(source,target,day):return {**await reports.rate(source,target,day),"quote_currency":"JPY"}
    reports.reads.resolve_rate=wrong_pair
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="partial" and result.metrics.market_value.value is None and not result.fx_rates
    assert all(issue.message=="Dated FX evidence unavailable" for issue in result.accounting_issues)


@pytest.mark.asyncio
async def test_report_origin_is_bounded_and_invalid_capture_only_withholds_cash_dependent_totals(reports):
    d=reports.data;reports.add()
    with d.sessions.begin() as db:db.get(Account,d.portfolio).opening_cash_recorded_amount=999
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="partial" and result.opening_cash.origin_status=="unavailable"
    assert result.opening_cash.origin_issue=="opening_cash_origin_amount_mismatch"
    assert result.metrics.cash_balance.value is None and result.metrics.net_liquidation_value.value is None
    assert result.metrics.market_value.value==144 and result.metrics.net_liquidation_value.known_value==144
    assert "PRIVATE" not in result.model_dump_json()


@pytest.mark.asyncio
async def test_report_distinguishes_legacy_assumption_from_captured_original_unit(reports):
    d=reports.data
    with d.sessions.begin() as db:
        row=db.get(Account,d.portfolio)
        row.opening_cash_recorded_amount=None;row.opening_cash_recorded_currency=None;row.opening_cash_recorded_at=None
    result=await reports.reads.get(d.owner,None,d.portfolio,"USD")
    assert result.status=="degraded" and result.opening_cash.origin_status=="legacy_assumed"
    assert result.metrics.cash_balance.value==1000 and result.metrics.net_liquidation_value.value==1000
    assert any("assumed" in reason for reason in result.degraded_reasons)


@pytest.mark.asyncio
async def test_report_projects_original_unit_and_boundary_independently_of_current_base(reports):
    d=reports.data
    with d.sessions.begin() as db:
        row=db.get(Account,d.portfolio);row.currency="EUR";row.created_at=datetime(2026,2,1)
    result=await reports.reads.get(d.owner,None,d.portfolio,"EUR")
    assert result.status=="available" and result.metrics.cash_balance.value==1200
    assert result.opening_cash.native.currency=="USD" and result.opening_cash.origin_status=="recorded"
    assert result.opening_cash.boundary_date.isoformat()=="2026-01-01"
    assert reports.calls==[("USD","EUR",result.opening_cash.boundary_date)]
