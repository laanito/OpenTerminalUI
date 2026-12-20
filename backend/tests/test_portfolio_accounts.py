"""Shared account-settings lifecycle on SQLite and the migrated PostgreSQL lane."""
from datetime import datetime
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm.exc import StaleDataError

from backend.models import User, PortfolioORM, PortfolioHoldingORM, PortfolioTransactionORM, BrainChunkORM
from backend.services import portfolio_accounts as accounts
from backend.services.portfolio_accounts import PortfolioCreateRequest as Create, PortfolioUpdateRequest as Patch
from backend.tests.test_oauth_store import data  # noqa: F401 — shared guarded fixture


@pytest.fixture
def account_data(data):
    # create_all only on the private SQLite fixture; PostgreSQL is migrated by CI.
    if data.engine.dialect.name == "sqlite":
        for model in (PortfolioHoldingORM, PortfolioTransactionORM, BrainChunkORM):
            model.__table__.create(data.engine, checkfirst=True)
    return data


def chunk(owner, source, ref, *, legacy=False):
    return BrainChunkORM(user_id=owner, source=source, ref_id=ref if legacy else str(uuid4()),
                         meta_json={} if legacy else {"source_ref_id": ref}, chunk_text="Synthetic research")


def research(db, data):
    return db.query(BrainChunkORM).filter(BrainChunkORM.user_id.in_([data.owner, data.other]))


def seed_research(data):
    holding, transaction = str(uuid4()), str(uuid4())
    with data.sessions.begin() as db:
        db.add(PortfolioHoldingORM(id=holding, portfolio_id=data.portfolio, symbol="SYNTH", shares=1))
        db.add(PortfolioTransactionORM(id=transaction, portfolio_id=data.portfolio, symbol="SYNTH", type="buy", date="2026-01-01"))
        db.add_all([chunk(data.owner, "portfolio", data.portfolio), chunk(data.owner, "portfolio", data.portfolio, legacy=True),
                    chunk(data.owner, "holding", holding), chunk(data.owner, "transaction", transaction, legacy=True),
                    chunk(data.other, "portfolio", data.portfolio), chunk(data.owner, "note", data.portfolio),
                    chunk(data.owner, "portfolio", data.foreign)])
    return holding, transaction


def test_pure_owner_primary_reads_and_stable_tiebreak(account_data):
    d = account_data
    with d.sessions.begin() as db:
        assert accounts.primary_account(db, str(uuid4())) is None
        before = db.query(PortfolioORM).count()
        for target in (d.foreign, str(uuid4())):
            with pytest.raises(accounts.PortfolioAccountError) as error:
                accounts.owned_account(db, target, d.owner)
            assert error.value.status == 404
        assert db.query(PortfolioORM).count() == before
        first = accounts.owned_account(db, d.portfolio, d.owner)
        first.created_at = datetime(2026, 1, 1)
        other = accounts.create_account(db, d.owner, Create(name="Second"))
        other.created_at = first.created_at
        db.flush()
        assert accounts.primary_account(db, d.owner).id == min(first.id, other.id)


def test_create_normalization_and_caller_owned_transaction(account_data):
    d = account_data
    with d.sessions() as db:
        row = accounts.create_account(db, d.owner, Create(name="  ", description=" thesis ", benchmark_symbol=" spy ", currency=" eur ", starting_cash=12.5))
        identity = row.id
        assert (row.name, row.description, row.benchmark_symbol, row.currency, row.starting_cash, row.revision) == ("Portfolio", "thesis", "SPY", "EUR", 12.5, 1)
        assert row.opening_cash_recorded_amount==12.5 and row.opening_cash_recorded_currency=="EUR"
        assert row.opening_cash_recorded_at==row.created_at
        db.rollback()
    with d.sessions() as db:
        assert db.get(PortfolioORM, identity) is None


@pytest.mark.parametrize("amount",[0,12.5])
def test_new_account_captures_opening_evidence_once_and_keeps_it_through_settings(account_data,amount):
    d=account_data
    with d.sessions.begin() as db:
        row=accounts.create_account(db,d.owner,Create(name="Synthetic opening origin",currency=" eur ",starting_cash=amount))
        identity=row.id
    with d.sessions.begin() as db:
        row=db.get(PortfolioORM,identity)
        before=(row.opening_cash_recorded_amount,row.opening_cash_recorded_currency,row.opening_cash_recorded_at)
        assert before==(amount,"EUR",row.created_at)
        revision=row.revision
        accounts.update_account(db,d.owner,identity,Patch(description="Reviewed metadata",expected_revision=revision))
        if amount==0:
            accounts.update_account(db,d.owner,identity,Patch(currency="GBP",expected_revision=row.revision))
            assert row.currency=="GBP"
        else:
            with pytest.raises(accounts.PortfolioAccountError,match="recorded opening cash"):
                accounts.update_account(db,d.owner,identity,Patch(currency="GBP",expected_revision=row.revision))
        assert (row.opening_cash_recorded_amount,row.opening_cash_recorded_currency,row.opening_cash_recorded_at)==before
    with d.sessions() as db:
        row=db.get(PortfolioORM,identity)
        assert (row.opening_cash_recorded_amount,row.opening_cash_recorded_currency,row.opening_cash_recorded_at)==before
        assert row.starting_cash==amount


def test_legacy_accounts_are_not_backfilled_by_metadata_or_base_edits(account_data):
    d=account_data
    with d.sessions.begin() as db:
        row=accounts.update_account(db,d.owner,d.portfolio,Patch(description="Legacy mandate",currency="EUR"))
        assert row.opening_cash_recorded_amount is None and row.opening_cash_recorded_currency is None and row.opening_cash_recorded_at is None
        assert row.starting_cash==0 and row.currency=="EUR"


def test_rest_cannot_inject_or_overwrite_creation_evidence(account_data):
    from backend.api.routes import portfolios
    d=account_data
    app=FastAPI();app.include_router(portfolios.router,prefix="/api")
    def database():
        with d.sessions() as db:yield db
    app.dependency_overrides[portfolios.get_db]=database
    with d.sessions() as db:user=db.get(User,d.owner)
    app.dependency_overrides[portfolios.get_current_user]=lambda:user
    injected={"opening_cash_recorded_amount":999,"opening_cash_recorded_currency":"GBP","opening_cash_recorded_at":"1900-01-01T00:00:00"}
    with TestClient(app) as client:
        created=client.post("/api/portfolios",json={"name":"Synthetic origin","currency":"EUR","starting_cash":12.5,**injected})
        assert created.status_code==200
        identity=created.json()["id"]
        with d.sessions() as db:
            row=db.get(PortfolioORM,identity)
            before=(row.opening_cash_recorded_amount,row.opening_cash_recorded_currency,row.opening_cash_recorded_at)
            assert before==(12.5,"EUR",row.created_at) and row.created_at.year!=1900
        assert client.patch(f"/api/portfolios/{identity}",json={"name":"Updated",**injected}).status_code==200
        with d.sessions() as db:
            row=db.get(PortfolioORM,identity)
            assert (row.opening_cash_recorded_amount,row.opening_cash_recorded_currency,row.opening_cash_recorded_at)==before
            assert row.currency=="EUR" and row.starting_cash==12.5


@pytest.mark.parametrize("values", [{"starting_cash": float("inf")}, {"starting_cash": float("nan")},
    {"starting_cash": -1}, {"name": "x"*129}, {"description": "x"*20001}, {"benchmark_symbol": "x"*33}, {"currency": "EURO"}])
def test_invalid_new_account_values(values):
    with pytest.raises(ValidationError):
        Create(**({"name": "Core"} | values))


def test_revision_noop_patch_and_legacy_null_empty_semantics(account_data):
    d = account_data
    with d.sessions.begin() as db:
        seed = accounts.owned_account(db, d.portfolio, d.owner)
        seed.description, seed.benchmark_symbol = "thesis", "SPY"
    with d.sessions.begin() as db:
        row = accounts.owned_account(db, d.portfolio, d.owner)
        revision = row.revision
        for values in ({}, {"name": " ", "description": None, "currency": None, "benchmark_symbol": None}):
            row = accounts.update_account(db, d.owner, d.portfolio, Patch(**values, expected_revision=revision))
            assert (row.name, row.description, row.benchmark_symbol, row.revision) == ("Owned", "thesis", "SPY", revision)
        row = accounts.update_account(db, d.owner, d.portfolio, Patch(description="", benchmark_symbol="", expected_revision=revision))
        assert (row.description, row.benchmark_symbol, row.revision) == ("", None, revision+1)
        # Legacy callers may omit the revision; the new version is still advanced.
        row = accounts.update_account(db, d.owner, d.portfolio, Patch(name=" Renamed "))
        assert row.name == "Renamed" and row.revision == revision+2


def test_account_revision_does_not_claim_to_version_child_content(account_data):
    d = account_data
    with d.sessions.begin() as db:
        row = accounts.owned_account(db, d.portfolio, d.owner)
        revision = row.revision
        row.starting_cash = 12.5
    seed_research(d)
    with d.sessions() as db:
        row = accounts.owned_account(db, d.portfolio, d.owner)
        assert row.revision == revision+1  # cash is an account field; added children did not increment it


def test_stale_writes_are_atomic_and_hidden_from_foreign_owners(account_data):
    d = account_data
    seed_research(d)
    with d.sessions.begin() as db:
        accounts.update_account(db, d.owner, d.portfolio, Patch(benchmark_symbol="SPY", expected_revision=1))
    for action in (lambda db, owner, rev: accounts.update_account(db, owner, d.portfolio, Patch(name="Wrong", expected_revision=rev)),
                   lambda db, owner, rev: accounts.delete_account(db, owner, d.portfolio, expected_revision=rev)):
        for owner, revision, status in ((d.owner, 1, 409), (d.other, 2, 404)):
            with pytest.raises(accounts.PortfolioAccountError) as error, d.sessions.begin() as db:
                action(db, owner, revision)
            assert error.value.status == status
    with d.sessions() as db:
        assert db.get(PortfolioORM, d.portfolio).name == "Owned"
        assert db.query(BrainChunkORM).filter_by(user_id=d.owner, source="portfolio").count() == 3


def test_orm_rejects_stale_uncoordinated_writer(account_data):
    d = account_data
    with d.sessions() as stale:
        old = stale.get(PortfolioORM, d.portfolio)
        # End the read transaction while retaining the loaded object.
        stale.commit()
        with d.sessions.begin() as winner:
            accounts.update_account(winner, d.owner, d.portfolio, Patch(name="Winner", expected_revision=1))
        old.name = "Stale"
        with pytest.raises(StaleDataError):
            stale.flush()
        stale.rollback()
    with d.sessions() as db:
        assert db.get(PortfolioORM, d.portfolio).name == "Winner"


def test_thesis_invalidation_is_owned_source_specific_and_atomic(account_data, monkeypatch):
    d = account_data
    seed_research(d)
    with d.sessions.begin() as db:
        accounts.update_account(db, d.owner, d.portfolio, Patch(benchmark_symbol="SPY"))
        assert research(db, d).count() == 7
        accounts.update_account(db, d.owner, d.portfolio, Patch(description="New mandate", expected_revision=2))
        remaining = research(db, d).all()
        assert len(remaining) == 5
        assert not any(c.user_id == d.owner and c.source == "portfolio" and (c.ref_id == d.portfolio or c.meta_json.get("source_ref_id") == d.portfolio) for c in remaining)
    def fail(*args, **kwargs):
        raise RuntimeError("synthetic invalidation failure")
    monkeypatch.setattr(accounts, "invalidate_account_research", fail)
    with pytest.raises(RuntimeError), d.sessions.begin() as db:
        accounts.update_account(db, d.owner, d.portfolio, Patch(name="Should roll back", expected_revision=3))
    with d.sessions() as db:
        assert (db.get(PortfolioORM, d.portfolio).name, db.get(PortfolioORM, d.portfolio).revision) == ("Owned", 3)
        assert research(db, d).count() == 5


def test_delete_removes_only_owned_source_and_child_index_rows(account_data):
    d = account_data
    holding, transaction = seed_research(d)
    with d.sessions() as db:
        accounts.delete_account(db, d.owner, d.portfolio, expected_revision=1)
        db.rollback()
    with d.sessions() as db:
        assert db.get(PortfolioORM, d.portfolio) is not None
        assert research(db, d).count() == 7
    with d.sessions.begin() as db:
        accounts.delete_account(db, d.owner, d.portfolio, expected_revision=1)
    with d.sessions() as db:
        assert db.get(PortfolioORM, d.portfolio) is None
        assert db.get(PortfolioHoldingORM, holding) is None and db.get(PortfolioTransactionORM, transaction) is None
        remaining = research(db, d).all()
        assert len(remaining) == 3
        assert {c.source for c in remaining} == {"portfolio", "note"}
        assert db.get(PortfolioORM, d.foreign) is not None


def test_rest_roundtrip_revisions_conflicts_and_legacy_callers(account_data):
    from backend.api.routes import portfolios
    d = account_data
    app = FastAPI()
    app.include_router(portfolios.router, prefix="/api")
    def database():
        with d.sessions() as db:
            yield db
    app.dependency_overrides[portfolios.get_db] = database
    with d.sessions() as db:
        user = db.get(User, d.owner)
    app.dependency_overrides[portfolios.get_current_user] = lambda: user
    client = TestClient(app)
    created = client.post("/api/portfolios", json={"name": "New"})
    assert created.status_code == 200, created.text
    pid = created.json()["id"]
    path = f"/api/portfolios/{pid}"
    assert created.json()["revision"] == 1
    assert client.get(path).json()["revision"] == 1
    assert next(item for item in client.get("/api/portfolios").json()["items"] if item["id"] == pid)["revision"] == 1
    assert client.patch(path, json={"name": "Revised", "expected_revision": 1}).json()["revision"] == 2
    assert client.patch(path, json={"name": "Revised", "expected_revision": 2}).json()["revision"] == 2
    assert client.patch(path, json={"name": "Stale", "expected_revision": 1}).status_code == 409
    assert client.delete(path, params={"expected_revision": 1}).status_code == 409
    assert client.patch(path, json={"description": "Legacy"}).json()["revision"] == 3
    assert client.get(path).json()["name"] == "Revised"
    assert client.delete(path, params={"expected_revision": 3}).status_code == 200
    assert client.get(path).status_code == 404


@pytest.mark.parametrize("opening", [12.5, -12.5, float("inf"), float("-inf")])
@pytest.mark.parametrize("guarded", [False, True])
def test_base_edit_rejects_nonzero_or_invalid_opening_before_any_setting_or_cleanup(account_data, opening, guarded):
    d=account_data
    seed_research(d)
    with d.sessions.begin() as db:
        row=db.get(PortfolioORM,d.portfolio);row.starting_cash=opening
    with d.sessions.begin() as db:
        row=db.get(PortfolioORM,d.portfolio);revision=row.revision
        patch=Patch(name="Must not apply",description="Must not index",benchmark_symbol="SPY",currency="EUR",
            expected_revision=revision if guarded else None)
        with pytest.raises(accounts.PortfolioAccountError,match="recorded opening cash") as error:
            accounts.update_account(db,d.owner,d.portfolio,patch)
        assert error.value.status==409
        # Also safe if a caller catches the error and commits rather than rolls back.
        assert (row.name,row.description,row.benchmark_symbol,row.currency,row.revision)==("Owned","",None,"USD",revision)
        assert research(db,d).count()==7
    with d.sessions() as db:
        assert db.get(PortfolioORM,d.portfolio).starting_cash==opening
        assert db.query(PortfolioHoldingORM).filter_by(portfolio_id=d.portfolio).count()==1
        assert db.query(PortfolioTransactionORM).filter_by(portfolio_id=d.portfolio).count()==1


@pytest.mark.parametrize("opening", [0.0, -0.0])
def test_zero_opening_base_edit_leaves_native_children_unchanged(account_data,opening):
    d=account_data;holding,transaction=seed_research(d)
    with d.sessions.begin() as db:
        row=db.get(PortfolioORM,d.portfolio);row.starting_cash=opening
        db.get(PortfolioHoldingORM,holding).cost_basis_currency="GBP"
        db.get(PortfolioTransactionORM,transaction).currency="GBP"
    with d.sessions.begin() as db:
        before=db.get(PortfolioORM,d.portfolio).revision
        row=accounts.update_account(db,d.owner,d.portfolio,Patch(currency="eur",expected_revision=before))
        assert row.currency=="EUR" and row.starting_cash==0 and row.revision==before+1
        assert db.get(PortfolioHoldingORM,holding).cost_basis_currency=="GBP"
        assert db.get(PortfolioTransactionORM,transaction).currency=="GBP"
        assert research(db,d).count()==7


def test_funded_metadata_same_unit_and_stale_preloaded_opening(account_data):
    d=account_data
    with d.sessions() as stale:
        loaded=stale.get(PortfolioORM,d.portfolio);stale.commit()
        with d.sessions.begin() as winner:winner.get(PortfolioORM,d.portfolio).starting_cash=12.5
        with pytest.raises(accounts.PortfolioAccountError,match="recorded opening cash"):
            accounts.update_account(stale,d.owner,d.portfolio,Patch(currency="EUR"))
        assert loaded.starting_cash==12.5 and loaded.currency=="USD"
        # Same-unit metadata save stays available; no need to change the cash.
        row=accounts.update_account(stale,d.owner,d.portfolio,Patch(name="Renamed",currency="USD"))
        assert row.name=="Renamed" and row.starting_cash==12.5
        stale.rollback()


@pytest.mark.parametrize("opening",[None,float("nan"),"invalid"])
def test_missing_or_unreadable_opening_cannot_be_treated_as_zero(opening):
    from types import SimpleNamespace
    with pytest.raises(accounts.PortfolioAccountError):
        accounts._check_opening_cash_unit(SimpleNamespace(currency="USD",starting_cash=opening),"EUR")


def test_rest_base_edit_conflict_keeps_all_fields_and_allows_same_unit_metadata(account_data):
    from backend.api.routes import portfolios
    d=account_data
    app=FastAPI();app.include_router(portfolios.router,prefix="/api")
    def database():
        with d.sessions() as db:yield db
    app.dependency_overrides[portfolios.get_db]=database
    with d.sessions() as db:user=db.get(User,d.owner)
    app.dependency_overrides[portfolios.get_current_user]=lambda:user
    with TestClient(app) as client:
        created=client.post("/api/portfolios",json={"name":"Funded","currency":"USD","starting_cash":12.5}).json()
        path=f"/api/portfolios/{created['id']}"
        blocked=client.patch(path,json={"name":"Wrong","currency":"EUR"})
        assert blocked.status_code==409 and "recorded opening cash" in blocked.json()["detail"]
        with d.sessions() as db:
            row=db.get(PortfolioORM,created["id"])
            assert (row.name,row.currency,row.starting_cash,row.revision)==("Funded","USD",12.5,1)
        assert client.patch(path,json={"name":"Allowed","currency":"USD","expected_revision":1}).status_code==200
        assert client.patch(path,json={"name":"Stale","expected_revision":1}).status_code==409
