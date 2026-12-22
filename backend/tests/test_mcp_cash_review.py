"""Read-only eligibility, bounded private evidence and live consent."""
from datetime import datetime
from uuid import uuid4

import pytest
from sqlalchemy import event, update

from backend.agent_tools.cash_review import CashReviewReads, CashReviewResult, SCOPES
from backend.models import PortfolioORM as Account, PortfolioCashRecovery as Recovery
from backend.models.oauth import OAuthGrant
from backend.tests.test_portfolio_cash_recovery import recovered_data, account_data, data, recover  # noqa: F401
from backend.tests.test_oauth_store import issue, redeem


def token(d):
    d.store.set_client_scopes(client_id=d.client,scopes=list(SCOPES))
    grant=d.store.create_grant(owner_id=d.owner,client_id=d.client,name="Synthetic cash review",scopes=list(SCOPES),portfolio_ids=[d.portfolio])
    return grant,redeem(d,code=issue(d,grant_id=grant)).access_token


@pytest.mark.asyncio
async def test_review_legacy_and_later_evidence_without_writes_or_raw_manifest(recovered_data):
    d=recovered_data;reads=CashReviewReads(d.sessions);statements=[]
    def sql(_c,_cu,statement,_p,_co,_m):statements.append(statement)
    event.listen(d.engine,"before_cursor_execute",sql)
    try:first=await reads.get(d.owner,None,d.portfolio)
    finally:event.remove(d.engine,"before_cursor_execute",sql)
    assert first.status=="ready" and first.recorded_opening_amount==100 and first.current_base=="USD"
    assert first.evidence_revision==0 and first.evidence is None and len(first.source_fingerprint)==64
    assert not any(s.lstrip().upper().startswith(("UPDATE ","INSERT ","DELETE ")) for s in statements)
    with d.sessions.begin() as db:recover(db,d)
    current=await reads.get(d.owner,(d.portfolio,),d.portfolio)
    assert current.status=="ready" and current.evidence_revision==1 and current.evidence.currency=="EUR"
    assert current.evidence.provenance=="PRIVATE synthetic statement" and current.source_fingerprint!=first.source_fingerprint
    serialized=current.model_dump_json()
    assert not any(field in serialized for field in ('"actor"','"operation_id"','"request_hash"','"prior_id"','"target_id"'))
    assert not current.history_included and not current.generated_answer
    assert CashReviewResult.model_validate_json(serialized).evidence_revision==1
    with d.sessions() as db:
        assert db.query(Recovery).filter_by(user_id=d.owner).count()==1
        assert db.get(Account,d.portfolio).starting_cash==100


@pytest.mark.asyncio
async def test_missing_foreign_unapproved_and_creation_capture_fail_closed(recovered_data):
    d=recovered_data;reads=CashReviewReads(d.sessions)
    for owner,ids,pid in [(d.owner,(),d.portfolio),(d.other,None,d.portfolio),(d.owner,None,d.foreign),(d.owner,None,str(uuid4()))]:
        result=await reads.get(owner,ids,pid)
        assert result.status=="not_found" and result.evidence is None and result.source_fingerprint is None
    with d.sessions.begin() as db:db.get(Account,d.portfolio).opening_cash_recorded_currency="USD"
    result=await reads.get(d.owner,None,d.portfolio)
    assert result.status=="unavailable" and result.recorded_opening_amount is None and result.evidence_revision is None


@pytest.mark.asyncio
@pytest.mark.parametrize("field,value",[("provenance","x"*2001),("reason","x"*2001),("currency","GBp")])
async def test_invalid_private_source_never_leaks_partial_review(recovered_data,field,value):
    d=recovered_data
    if field in {"provenance","reason"} and d.engine.dialect.name!="sqlite":
        pytest.skip("PostgreSQL enforces declared character bounds")
    with d.sessions.begin() as db:
        outcome=recover(db,d)
        db.execute(update(Recovery).where(Recovery.id==outcome["target_id"]).values(**{field:value}))
    result=await CashReviewReads(d.sessions).get(d.owner,None,d.portfolio)
    assert result.status=="unavailable" and result.evidence is None and result.source_fingerprint is None
    assert "PRIVATE" not in result.model_dump_json()


@pytest.mark.asyncio
@pytest.mark.parametrize("change",["revoke","selection","owner","source"])
async def test_delivery_rechecks_authority_and_exact_source(recovered_data,change):
    d=recovered_data;grant,access=token(d)
    result=await CashReviewReads(d.sessions).get(d.owner,(d.portfolio,),d.portfolio)
    payload=result.model_dump(mode="json")
    assert d.store.verify_cash_review_delivery(access,result=payload)
    with d.sessions.begin() as db:
        if change=="revoke":db.get(OAuthGrant,grant).revoked_at=d.clock[0]
        elif change=="selection":db.get(OAuthGrant,grant).portfolio_ids=[]
        elif change=="owner":db.get(Account,d.portfolio).user_id=d.other
        else:db.get(Account,d.portfolio).created_at=datetime(2026,1,2)
    assert not d.store.verify_cash_review_delivery(access,result=payload)


@pytest.mark.asyncio
async def test_old_grant_gains_nothing_and_malformed_delivery_is_rejected(recovered_data):
    d=recovered_data;old=redeem(d).access_token;_,fresh=token(d)
    result=(await CashReviewReads(d.sessions).get(d.owner,(d.portfolio,),d.portfolio)).model_dump(mode="json")
    assert not d.store.verify_cash_review_delivery(old,result=result)
    assert d.store.verify_cash_review_delivery(fresh,result=result)
    assert not d.store.verify_cash_review_delivery(fresh,result={"status":"ready"})
    assert not d.store.verify_cash_review_delivery(fresh,result=result|{"portfolio_id":d.foreign})


@pytest.mark.asyncio
async def test_invalid_source_unavailable_can_be_delivered_without_evidence(recovered_data):
    d=recovered_data;_,access=token(d)
    with d.sessions.begin() as db:
        outcome=recover(db,d)
        db.execute(update(Recovery).where(Recovery.id==outcome["target_id"]).values(currency="GBp"))
    result=await CashReviewReads(d.sessions).get(d.owner,(d.portfolio,),d.portfolio)
    assert result.status=="unavailable" and result.evidence is None
    assert d.store.verify_cash_review_delivery(access,result=result.model_dump(mode="json"))
