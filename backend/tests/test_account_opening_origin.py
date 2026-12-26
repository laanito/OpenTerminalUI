"""Account metadata must not denominate native opening money using current base."""
from datetime import datetime

import pytest
from sqlalchemy import event, update

from backend.agent_tools.portfolio import PortfolioReads, AccountGetResult
from backend.models import PortfolioORM as Account, PortfolioCashRecovery as Recovery
from backend.services.portfolio_opening_cash import opening_cash_origin_summary, OpeningCashOriginSummary
from backend.tests.test_portfolio_cash_recovery import recovered_data, account_data, data, recover  # noqa: F401


@pytest.mark.asyncio
@pytest.mark.parametrize("kind",["recorded","recorded_zero","recovered","legacy_assumed","zero","partial","mismatch"])
async def test_exact_and_primary_account_reads_separate_native_unit_from_base(recovered_data,kind,monkeypatch):
    from backend.services.forex_service import service as forex_service
    async def forbidden(*_args,**_kwargs):raise AssertionError("Metadata must not fetch FX")
    monkeypatch.setattr(forex_service,"get_valuation_rate",forbidden)
    d=recovered_data
    with d.sessions.begin() as db:
        row=db.get(Account,d.portfolio);row.currency="EUR"
        if kind in {"recorded","recorded_zero","partial","mismatch"}:
            row.opening_cash_recorded_amount=200 if kind=="mismatch" else 0 if kind=="recorded_zero" else 100
            row.opening_cash_recorded_currency="USD"
            row.opening_cash_recorded_at=None if kind=="partial" else datetime(2026,1,1)
        if kind in {"zero","recorded_zero"}:row.starting_cash=0
        db.flush()
        if kind=="recovered":recover(db,d,currency="USD")
        before={c.name:getattr(row,c.name) for c in Account.__table__.columns}
    reads=PortfolioReads(d.sessions)
    detail=await reads.get(d.owner,(d.portfolio,),d.portfolio)
    primary=await reads.get(d.owner,(d.portfolio,))
    assert detail.status==primary.status=="available"
    assert detail.account.opening_cash_origin==primary.account.opening_cash_origin
    assert detail.account.currency=="EUR" and detail.account.starting_cash==before["starting_cash"]
    origin=detail.account.opening_cash_origin
    if kind in {"recorded","recorded_zero","recovered"}:
        assert origin.currency=="USD" and origin.boundary_date is not None
        assert origin.origin_status==("recorded" if kind=="recorded_zero" else kind)
        if kind=="recovered":assert origin.evidence_revision==1 and origin.evidence_recorded_at is not None
    else:
        assert origin.currency is None and origin.boundary_date is None and origin.evidence_revision is None
        assert origin.origin_status==("unavailable" if kind in {"partial","mismatch"} else kind)
    assert AccountGetResult.model_validate_json(detail.model_dump_json()).account.opening_cash_origin==origin
    assert not any(key in detail.model_dump_json() for key in ('"source_fingerprint"','"provenance"','"reason"','"actor"','"opening_cash_recorded_currency"'))
    with d.sessions() as db:
        row=db.get(Account,d.portfolio)
        assert {c.name:getattr(row,c.name) for c in Account.__table__.columns}==before


@pytest.mark.asyncio
async def test_recovery_projection_is_bounded_and_owner_bound(recovered_data):
    d=recovered_data
    with d.sessions.begin() as db:written=recover(db,d,currency="GBP")
    statements=[]
    def sql(_c,_cu,statement,_p,_co,_m):statements.append(statement.lower())
    event.listen(d.engine,"before_cursor_execute",sql)
    try:result=await PortfolioReads(d.sessions).get(d.owner,None,d.portfolio)
    finally:event.remove(d.engine,"before_cursor_execute",sql)
    assert result.account.opening_cash_origin.currency=="GBP"
    selected=" ".join(statements)
    assert "portfolio_cash_recoveries" in selected
    assert not any("portfolio_cash_recoveries."+key in selected for key in ("provenance","reason","actor","request_hash","operation_id"))
    assert not any(s.lstrip().startswith(("insert ","update ","delete ")) for s in statements)
    with d.sessions.begin() as db:
        db.execute(update(Recovery).where(Recovery.id==written["target_id"]).values(user_id=d.other))
    bad=await PortfolioReads(d.sessions).get(d.owner,None,d.portfolio)
    assert bad.account.opening_cash_origin.origin_status=="unavailable" and bad.account.opening_cash_origin.currency is None
    assert (await PortfolioReads(d.sessions).get(d.other,None,d.portfolio)).status=="not_found"
    assert (await PortfolioReads(d.sessions).get(d.owner,(),d.portfolio)).status=="not_found"


def test_original_summary_is_not_the_legacy_reporting_currency_assumption(recovered_data):
    d=recovered_data
    with d.sessions() as db:
        row=db.get(Account,d.portfolio)
        summary=opening_cash_origin_summary(row)
        assert summary.origin_status=="legacy_assumed" and summary.currency is None and summary.boundary_date is None
    with pytest.raises(ValueError):
        OpeningCashOriginSummary(origin_status="legacy_assumed",currency="USD",boundary_date=None)
