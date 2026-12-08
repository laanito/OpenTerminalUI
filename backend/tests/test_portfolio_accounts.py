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
        db.rollback()
    with d.sessions() as db:
        assert db.get(PortfolioORM, identity) is None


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
