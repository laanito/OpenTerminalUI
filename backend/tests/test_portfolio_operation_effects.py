"""Private effect evidence on isolated SQLite and guarded migrated PostgreSQL."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier
from uuid import uuid4
import hashlib
import json

import pytest
from sqlalchemy import delete, event, select, update

from backend.models import PortfolioORM as Account, PortfolioHoldingORM as Holding, PortfolioTransactionORM as Transaction, PortfolioOperationEffect as Effect, BrainChunkORM
from backend.services import portfolio_operation_effects as effects
from backend.services.portfolio_operations import PortfolioTransactionCreateRequest as Request, record_operation
from backend.services.portfolio_accounts import delete_account, PortfolioAccountError
from backend.tests.test_portfolio_accounts import account_data, data, seed_research  # noqa: F401
from backend.tests.test_mcp_portfolio_operations import operations  # noqa: F401


@pytest.fixture
def effect_data(account_data):
    d=account_data
    if d.engine.dialect.name=="sqlite":Effect.__table__.create(d.engine,checkfirst=True)
    return d


def payload(**changes):
    return Request(**(dict(operation_id=uuid4(),type="buy",symbol="SYNTH",shares=1,price=.1,currency="USD",
        fees=.01,fees_currency="GBP",date="2026-01-02",notes="PRIVATE operation rationale")|changes))


def record(db,d,request=None,**changes):
    return record_operation(db,d.owner,d.portfolio,request or payload(**changes))


def load(db,d,identity):return effects.load_effect(db,d.owner,d.portfolio,identity)


@pytest.mark.parametrize("kind", ["buy", "sell", "opening", "deposit", "withdrawal", "dividend"])
def test_images_reconstruct_exact_native_before_state_in_memory(effect_data, kind):
    d = effect_data
    with d.sessions.begin() as db:
        record(db, d, shares=2, lot_id="existing")
        before = effects.snapshot_source(db, d.owner, d.portfolio)
        changes = dict(type=kind, lot_id="existing")
        if kind == "opening":
            changes.update(lot_id="opening", price=None, currency=None, fees=0, fees_currency=None,
                opening={"basis_status": "unknown", "provenance": "Synthetic unknown transfer"})
        elif kind in {"deposit", "withdrawal", "dividend"}:
            changes.update(shares=0)
        tx = record(db, d, **changes)
        body = load(db, d, tx.id)["payload"]
        after = effects.snapshot_source(db, d.owner, d.portfolio)
        holdings, transactions = dict(after.holdings), dict(after.transactions)
        for change in body["holdings"]:
            if change["before"] is None:
                holdings.pop(change["holding_id"])
            else:
                holdings[change["holding_id"]] = change["before"]
        transactions.pop(tx.id)
        assert holdings == before.holdings and transactions == before.transactions
        encoded = effects._encoded({"version": 1, "owner": d.owner, "portfolio_id": d.portfolio,
            "holdings": holdings, "transactions": transactions}, effects.MAX_SOURCE_BYTES)
        assert hashlib.sha256(encoded.encode("utf-8")).hexdigest() == body["before_source"]["fingerprint"]
        # This verifies evidence sufficiency only; no restoration writer exists.
        assert effects.snapshot_source(db, d.owner, d.portfolio) == after


def test_exact_new_and_weighted_buy_images_native_units_and_settings_preserved(effect_data):
    d=effect_data
    with d.sessions.begin() as db:
        settings=dict(db.execute(select(Account.__table__).where(Account.id==d.portfolio)).mappings().one())
        first=record(db,d,lot_id="merge")
        one=load(db,d,first.id)
        assert one["status"]=="captured" and one["version"]==1
        image=one["payload"]["holdings"][0]
        assert image["before"] is None and image["after"]["shares"]==1
        hid=image["holding_id"]
        assert hid!=first.lot_id and hid==image["after"]["id"]
        db.get(Holding,hid).notes="PRIVATE stored position note";db.flush()
        before=effects.snapshot_source(db,d.owner,d.portfolio)
        second=record(db,d,shares=2,price=.2,lot_id="merge")
        capture=load(db,d,second.id);body=capture["payload"];change=body["holdings"][0]
        assert change["before"]==before.holdings[hid]
        assert change["before"]["cost_basis_per_share"]==.1
        assert change["after"]["cost_basis_per_share"]==(.1+2*.2)/3
        assert change["before"]["notes"]==change["after"]["notes"]=="PRIVATE stored position note"
        assert body["transaction"]["fees"]==.01 and body["transaction"]["fees_currency"]=="GBP"
        assert body["transaction"]["currency"]=="USD" and body["sale_allocations"]==[]
        assert body["transaction"]["operation_data"]==second.operation_data
        assert capture["before_fingerprint"]==before.fingerprint
        assert capture["after_fingerprint"]==effects.snapshot_source(db,d.owner,d.portfolio).fingerprint
        assert dict(db.execute(select(Account.__table__).where(Account.id==d.portfolio)).mappings().one())==settings
        assert "persistence" not in capture  # Caller has not committed; not a public receipt.


def test_multilot_sale_records_actual_allocations_partial_and_deleted_rows(effect_data):
    d=effect_data
    with d.sessions.begin() as db:
        ids=[]
        for i,qty in enumerate((1.25,2.5,4)):
            tx=record(db,d,shares=qty,price=10+i,lot_id=f"lot-{i}")
            hid=load(db,d,tx.id)["payload"]["holdings"][0]["holding_id"];ids.append(hid)
            db.get(Holding,hid).created_at=datetime(2026,1,i+1)
        db.flush();before=effects.snapshot_source(db,d.owner,d.portfolio)
        tx=record(db,d,type="sell",shares=3,price=20,fees=2,fees_currency="JPY",date="2026-01-10")
        capture=load(db,d,tx.id);body=capture["payload"]
        assert body["sale_allocations"]==[{"holding_id":ids[0],"quantity":1.25},{"holding_id":ids[1],"quantity":1.75}]
        changes={row["holding_id"]:row for row in body["holdings"]}
        assert set(changes)==set(ids[:2]) and ids[2] not in changes
        assert changes[ids[0]]["before"]==before.holdings[ids[0]] and changes[ids[0]]["after"] is None
        assert changes[ids[1]]["before"]==before.holdings[ids[1]] and changes[ids[1]]["after"]["shares"]==.75
        assert body["before_source"]["holdings_count"]==3 and body["after_source"]["holdings_count"]==2
        assert body["transaction"]["fees_currency"]=="JPY" and body["transaction"]["lot_id"]==""


@pytest.mark.parametrize("kind",["deposit","withdrawal","dividend"])
def test_cash_events_capture_original_amount_and_independent_fees_without_holdings(effect_data,kind):
    d=effect_data
    with d.sessions.begin() as db:
        tx=record(db,d,type=kind,symbol="CASH" if kind!="dividend" else "SYNTH",shares=0,price=12.34,currency="EUR")
        body=load(db,d,tx.id)["payload"]
        assert body["transaction"]["price"]==12.34 and body["transaction"]["currency"]=="EUR"
        assert body["transaction"]["shares"]==0 and body["transaction"]["fees_currency"]=="GBP"
        assert body["holdings"]==body["sale_allocations"]==[]


@pytest.mark.parametrize("known",[False,True])
def test_opening_keeps_unknown_and_known_zero_basis_distinct(effect_data,known):
    d=effect_data
    with d.sessions.begin() as db:
        tx=record(db,d,type="opening",price=0 if known else None,currency="USD" if known else None,fees=0,
            fees_currency=None,opening={"basis_status":"known" if known else "unknown","provenance":"PRIVATE transfer statement",
                "acquisition_date":"2026-01-01" if known else None})
        body=load(db,d,tx.id)["payload"];after=body["holdings"][0]["after"]
        assert after["cost_basis_per_share"]==(0 if known else None)
        assert after["cost_basis_currency"]==("USD" if known else None)
        assert body["transaction"]["operation_data"]["opening"]["basis_status"]==("known" if known else "unknown")
        assert body["transaction"]["fees"]==0 and body["sale_allocations"]==[]


def test_exact_retry_retains_capture_after_later_changes_and_owner_bound_deletion(effect_data):
    d=effect_data;request=payload()
    with d.sessions.begin() as db:
        tx=record(db,d,request=request);first=load(db,d,tx.id)
        later=record(db,d,date="2026-01-01")  # Calendar date is not a causal head.
        assert load(db,d,later.id)["before_fingerprint"]==first["after_fingerprint"]
        assert record(db,d,request=request).id==tx.id
        assert load(db,d,tx.id)==first
        assert effects.load_effect(db,d.other,d.portfolio,tx.id) is None
        assert effects.load_effect(db,d.owner,d.foreign,tx.id) is None
        delete_account(db,d.owner,d.portfolio)
    with d.sessions() as db:
        assert db.get(Account,d.portfolio) is None and db.get(Transaction,tx.id) is None
        assert load(db,d,tx.id)==first


def test_legacy_retry_never_mints_beforeimages_and_no_id_rest_calls_remain_distinct(effect_data):
    d=effect_data;request=payload(type="deposit",symbol="CASH",shares=0,price=100)
    with d.sessions.begin() as db:
        identity=str(request.operation_id)
        digest=hashlib.sha256(json.dumps(request.model_dump(mode="json"),sort_keys=True).encode()).hexdigest()
        db.add(Transaction(id=identity,portfolio_id=d.portfolio,symbol="CASH",type="deposit",shares=0,price=100,currency="USD",
            date=request.date,fees=request.fees,fees_currency=request.fees_currency,notes=request.notes,
            operation_data={"request_hash":digest,"opening":None}));db.flush()
        assert record(db,d,request=request).id==identity and load(db,d,identity) is None
        one=record(db,d,operation_id=None,type="deposit",symbol="CASH",shares=0,price=5)
        two=record(db,d,operation_id=None,type="deposit",symbol="CASH",shares=0,price=5)
        assert one.id!=two.id and load(db,d,one.id)["status"]==load(db,d,two.id)["status"]=="captured"


@pytest.mark.parametrize("limit",["holdings","transactions","text","bytes","json"])
def test_ineligible_capture_does_not_add_financial_write_restrictions(effect_data,limit,monkeypatch):
    d=effect_data
    with d.sessions.begin() as db:
        db.add(Holding(portfolio_id=d.portfolio,symbol="OTHER",shares=1,notes="PRIVATE unrelated source"))
        if limit=="holdings":monkeypatch.setattr(effects,"MAX_HOLDINGS",0)
        elif limit=="transactions":monkeypatch.setattr(effects,"MAX_TRANSACTIONS",0)  # post-insert bound
        elif limit=="text":monkeypatch.setattr(effects,"MAX_TEXT_CHARS",4)
        elif limit=="bytes":monkeypatch.setattr(effects,"MAX_SOURCE_BYTES",8)
        else:monkeypatch.setattr(effects,"MAX_JSON_NODES",2)
        tx=record(db,d,type="deposit",symbol="CASH",shares=0,price=100)
        stored=db.get(Effect,tx.id)
        assert stored.status=="source_exceeds_bounds" and stored.payload_json is None
        assert stored.before_fingerprint is None and stored.after_fingerprint is None
        assert load(db,d,tx.id)["payload"] is None and db.get(Transaction,tx.id).price==100


def test_oversized_unrelated_text_is_not_materialized_and_target_still_records(effect_data):
    d=effect_data
    with d.sessions.begin() as db:
        db.add(Holding(portfolio_id=d.portfolio,symbol="OTHER",shares=1,notes="x"*(effects.MAX_TEXT_CHARS+1)))
    statements=[]
    def observe(c,cu,statement,p,co,m):statements.append(statement)
    event.listen(d.engine,"before_cursor_execute",observe)
    try:
        with d.sessions.begin() as db:
            tx=record(db,d,type="deposit",symbol="CASH",shares=0,price=10)
            assert load(db,d,tx.id)["status"]=="source_exceeds_bounds"
    finally:event.remove(d.engine,"before_cursor_execute",observe)
    assert not any("FROM portfolio_holdings" in sql and "ORDER BY portfolio_holdings.id" in sql
        and "length(" not in sql for sql in statements)


@pytest.mark.parametrize("change",["holding_note","ledger_note","membership","unit","json"])
def test_source_guard_observes_later_direct_and_repair_style_changes(effect_data,change):
    d=effect_data
    with d.sessions.begin() as db:
        tx=record(db,d);first=load(db,d,tx.id);body=first["payload"]
        hid=body["holdings"][0]["holding_id"]
        if change=="holding_note":db.get(Holding,hid).notes="New source note"
        elif change=="ledger_note":tx.notes="New rationale"
        elif change=="membership":db.add(Holding(portfolio_id=d.portfolio,symbol="OTHER",shares=1))
        elif change=="unit":tx.fees_currency="EUR"
        else:tx.operation_data={**tx.operation_data,"repair":{"revision":1}}
        db.flush()
        assert effects.snapshot_source(db,d.owner,d.portfolio).fingerprint!=first["after_fingerprint"]
        assert load(db,d,tx.id)==first


def test_failed_capture_persistence_rolls_back_financial_source_and_research(effect_data,monkeypatch):
    d=effect_data;seed_research(d)
    with d.sessions.begin() as db:before=effects.snapshot_source(db,d.owner,d.portfolio)
    finish=effects.finish_capture
    def fail(*args):finish(*args);raise RuntimeError("Synthetic failure after capture flush")
    monkeypatch.setattr(effects,"finish_capture",fail)
    with pytest.raises(RuntimeError):
        with d.sessions.begin() as db:record(db,d)
    with d.sessions() as db:
        assert effects.snapshot_source(db,d.owner,d.portfolio).fingerprint==before.fingerprint
        assert db.query(Effect).filter_by(user_id=d.owner).count()==0
        assert db.query(BrainChunkORM).filter_by(user_id=d.owner,source="portfolio").count()==3


def test_common_receipt_failure_rolls_back_private_capture_too(operations,monkeypatch):
    from backend.services.agent_mutations import MutationOutcomeUnknown
    m=operations
    def fail(*a,**kw):raise RuntimeError("Synthetic common receipt failure")
    monkeypatch.setattr(m.service.store,"_audit",fail)
    with pytest.raises(MutationOutcomeUnknown):m.record()
    with m.data.sessions() as db:
        assert db.query(Effect).filter_by(user_id=m.data.owner).count()==0
        assert db.query(Transaction).filter_by(portfolio_id=m.data.portfolio).count()==0


def test_private_capture_does_not_leak_through_existing_mcp_result(operations):
    m=operations;first=m.record();body=first.model_dump_json()
    assert not any(key in body for key in ("payload_json","before_fingerprint","sale_allocations","PRIVATE"))
    with m.data.sessions() as db:
        assert effects.load_effect(db,m.data.owner,m.data.portfolio,first.receipt.target_id)["status"]=="captured"


@pytest.mark.parametrize("same_id",[False,True])
def test_owner_account_serialization_for_concurrent_new_records_and_retries(effect_data,same_id):
    d=effect_data;one=payload();barrier=Barrier(2)
    def run(index):
        barrier.wait()
        with d.sessions.begin() as db:return record(db,d,request=one if same_id else payload()).id
    with ThreadPoolExecutor(max_workers=2) as pool:out=list(pool.map(run,range(2)))
    with d.sessions() as db:
        assert db.query(Effect).filter_by(user_id=d.owner).count()==(1 if same_id else 2)
        if same_id:assert out[0]==out[1]
        else:
            rows=[load(db,d,value) for value in out]
            assert any(a["after_fingerprint"]==b["before_fingerprint"] for a,b in (rows,rows[::-1]))


def test_serializes_record_with_account_deletion_retaining_only_committed_effect(effect_data):
    d=effect_data;barrier=Barrier(2)
    def create():
        barrier.wait()
        try:
            with d.sessions.begin() as db:return record(db,d).id
        except PortfolioAccountError:return None
    def remove():
        barrier.wait()
        with d.sessions.begin() as db:delete_account(db,d.owner,d.portfolio)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(create);b=pool.submit(remove);identity=a.result();b.result()
    with d.sessions() as db:
        assert db.get(Account,d.portfolio) is None
        if identity:assert load(db,d,identity)["status"]=="captured"
        else:assert db.query(Effect).filter_by(user_id=d.owner).count()==0


@pytest.mark.parametrize("change",["payload","identity","fingerprint","shape","partial_marker"])
def test_private_load_rejects_malformed_or_partial_evidence(effect_data,change):
    d=effect_data
    with d.sessions.begin() as db:
        tx=record(db,d);row=db.get(Effect,tx.id)
        if change=="payload":row.payload_json="x"*(effects.MAX_EFFECT_BYTES+1)
        elif change=="identity":
            value=json.loads(row.payload_json);value["transaction"]["portfolio_id"]=d.foreign;row.payload_json=json.dumps(value)
        elif change=="fingerprint":row.after_fingerprint="0"*64
        elif change=="shape":row.payload_json="[]"
        else:row.status="source_exceeds_bounds"
        db.flush()
        with pytest.raises(effects.CaptureUnavailable):load(db,d,tx.id)


def test_invalid_unrelated_source_is_explicit_without_blocking_a_cash_record(effect_data):
    d=effect_data
    with d.sessions.begin() as db:
        db.add(Holding(portfolio_id=d.portfolio,symbol="OTHER",shares=float("inf")))
        tx=record(db,d,type="deposit",symbol="CASH",shares=0,price=10)
        captured=load(db,d,tx.id)
        assert captured["status"]=="source_invalid" and captured["payload"] is None
        assert captured["before_fingerprint"] is None and captured["after_fingerprint"] is None


def test_removed_transaction_identity_cannot_recreate_captured_financial_effect(effect_data):
    from backend.services.portfolio_operations import PortfolioOperationError
    d=effect_data;request=payload()
    with d.sessions.begin() as db:
        tx=record(db,d,request=request);original=load(db,d,tx.id)
        db.execute(delete(Transaction).where(Transaction.id==tx.id))
        before=effects.snapshot_source(db,d.owner,d.portfolio)
        with pytest.raises(PortfolioOperationError):record(db,d,request=request)
        assert effects.snapshot_source(db,d.owner,d.portfolio)==before and load(db,d,tx.id)==original
