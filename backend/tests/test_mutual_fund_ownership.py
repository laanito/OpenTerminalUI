from __future__ import annotations
import asyncio
import json
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from backend.api.deps import get_db
from backend.auth.jwt import create_access_token, create_refresh_token
from backend.equity.routes import mutual_funds as routes
from backend.models.core import PortfolioMutualFundHolding as Holding
from backend.models.user import User, UserRole
from backend.shared.db import Base


def setup_app(monkeypatch):
    monkeypatch.delenv("E2E_DEV_AUTH", raising=False)
    monkeypatch.setenv("AUTH_MIDDLEWARE_ENABLED", "0")
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False)
    app = FastAPI(); app.include_router(routes.router)
    def db():
        with sessions() as session:
            yield session
    app.dependency_overrides[get_db] = db
    with sessions() as session:
        session.add_all([User(id=value, email=f"{value}@example.test", hashed_password="", role=UserRole.ADMIN if value == "admin" else UserRole.VIEWER) for value in ["alice", "bob", "admin"]]); session.commit()
    async def nav(code):
        return type("Performance", (), {"current_nav": 120.0})()
    monkeypatch.setattr(routes.mutual_fund_service, "get_fund_performance", nav)
    return TestClient(app, raise_server_exceptions=False), sessions


def token(user="alice"):
    return {"Authorization": f"Bearer {create_access_token(user, f'{user}@example.test', 'viewer')}"}


def payload(**extra):
    return {"scheme_code": 101, "scheme_name": "Example fund", "units": 1.125, "avg_nav": 100.25, "sip_transactions": [{"amount": 1.25}], **extra}


def row(id, owner=None):
    return Holding(id=id, user_id=owner, scheme_code=101, scheme_name="Legacy fund", fund_house="House", category="Category", units=1.125, avg_nav=100.25, xirr=.5, sip_transactions='[{"original":true}]', added_at="2026-11-29")


@pytest.mark.parametrize("method,path,body", [("GET", "/portfolio", None), ("POST", "/portfolio/add", payload()), ("DELETE", "/portfolio/unknown", None)])
def test_all_private_operations_require_identity_even_without_middleware(monkeypatch, method, path, body):
    client, _ = setup_app(monkeypatch)
    assert client.request(method, "/api/mutual-funds" + path, json=body).status_code == 401
    refresh = create_refresh_token("alice", "alice@example.test", "viewer", "jti")
    assert client.request(method, "/api/mutual-funds" + path, json=body, headers={"Authorization": f"Bearer {refresh}"}).status_code == 401


def test_owner_isolation_includes_admin_and_legacy_rows(monkeypatch):
    client, sessions = setup_app(monkeypatch)
    with sessions() as db:
        db.add_all([row("legacy"), row("bobs", "bob")]); db.commit()
    created = client.post("/api/mutual-funds/portfolio/add", headers=token(), json=payload())
    assert created.status_code == 200
    owned = created.json()["holding"]
    assert owned["units"] == 1.125 and owned["avg_nav"] == 100.25 and owned["current_nav"] == 120
    assert "user_id" not in owned
    alice = client.get("/api/mutual-funds/portfolio", headers=token()).json()
    assert [r["id"] for r in alice["items"]] == [owned["id"]]
    assert alice["summary"]["total_invested"] == 1.125 * 100.25
    assert client.get("/api/mutual-funds/portfolio?user_id=bob", headers=token()).json() == alice
    assert [r["id"] for r in client.get("/api/mutual-funds/portfolio", headers=token("bob")).json()["items"]] == ["bobs"]
    assert client.get("/api/mutual-funds/portfolio", headers=token("admin")).json()["items"] == []
    for user in ["alice", "admin"]:
        for id in ["bobs", "legacy", "missing"]:
            response = client.delete(f"/api/mutual-funds/portfolio/{id}", headers=token(user))
            assert response.status_code == 404 and response.json() == {"detail": "Holding not found"}
    assert client.delete(f"/api/mutual-funds/portfolio/{owned['id']}", headers=token()).status_code == 200
    with sessions() as db:
        assert {r.id for r in db.scalars(select(Holding))} == {"legacy", "bobs"}
        assert db.get(Holding, "legacy").user_id is None


@pytest.mark.parametrize("extra", [{"user_id": "bob"}, {"owner_id": "bob"}, {"units": float("inf")}, {"avg_nav": float("nan")}, {"scheme_code": -1}, {"scheme_name": "x" * 257}, {"sip_transactions": [{"nested": {"amount": float("nan")}}]}, {"sip_transactions": [{"note": "\ud800"}]}])
def test_invalid_or_forged_write_cannot_persist(monkeypatch, extra):
    client, sessions = setup_app(monkeypatch)
    response = client.post("/api/mutual-funds/portfolio/add", headers={**token(), "Content-Type": "application/json"}, content=json.dumps(payload(**extra)))
    assert response.status_code == 422
    with sessions() as db:
        assert db.query(Holding).count() == 0


def test_provider_failure_cannot_turn_committed_save_into_error(monkeypatch):
    client, sessions = setup_app(monkeypatch)
    order = []
    async def failed_nav(code):
        order.append("provider"); raise RuntimeError("PRIVATE_PROVIDER_CONTEXT")
    monkeypatch.setattr(routes.mutual_fund_service, "get_fund_performance", failed_nav)
    original = Session.commit
    def commit(self):
        order.append("commit"); return original(self)
    monkeypatch.setattr(Session, "commit", commit)
    response = client.post("/api/mutual-funds/portfolio/add", headers=token(), json=payload())
    assert response.status_code == 200 and order == ["provider", "commit"]
    assert response.json()["holding"]["current_nav"] == 100.25
    with sessions() as db:
        assert db.query(Holding).one().user_id == "alice"
    assert "PRIVATE_PROVIDER_CONTEXT" not in response.text


@pytest.mark.parametrize("nav", [float("inf"), float("nan"), 0, -1])
def test_invalid_provider_nav_keeps_bounded_cost_fallback(monkeypatch, nav):
    client, _ = setup_app(monkeypatch)
    async def invalid(code):
        return type("Performance", (), {"current_nav": nav})()
    monkeypatch.setattr(routes.mutual_fund_service, "get_fund_performance", invalid)
    result = client.post("/api/mutual-funds/portfolio/add", headers=token(), json=payload())
    assert result.status_code == 200 and result.json()["holding"]["current_nav"] == 100.25


def test_output_validation_and_commit_failure_leave_no_partial_holding(monkeypatch):
    client, sessions = setup_app(monkeypatch)
    response = client.post("/api/mutual-funds/portfolio/add", headers=token(), json=payload(units=1e308, avg_nav=1e308))
    assert response.status_code == 500
    with sessions() as db:
        assert db.query(Holding).count() == 0
    def fail(self):
        raise RuntimeError("Synthetic commit failure")
    monkeypatch.setattr(Session, "commit", fail)
    assert client.post("/api/mutual-funds/portfolio/add", headers=token(), json=payload()).status_code == 500
    with sessions() as db:
        assert db.query(Holding).count() == 0


def test_operator_assignment_is_explicit_atomic_and_preserves_financial_data(monkeypatch):
    from scripts.assign_legacy_mutual_funds import assign_legacy
    client, sessions = setup_app(monkeypatch)
    with sessions() as db:
        db.add_all([row("legacy"), row("legacy2"), row("owned", "bob")]); db.commit()
        before = {c.name: getattr(db.get(Holding, "legacy"), c.name) for c in Holding.__table__.columns if c.name != "user_id"}
        with pytest.raises(ValueError): assign_legacy(db, "alice", ["legacy", "owned"])
        assert db.get(Holding, "legacy").user_id is None
        assert assign_legacy(db, "alice", ["legacy"]) == 1
        db.expire_all()
        assert {c.name: getattr(db.get(Holding, "legacy"), c.name) for c in Holding.__table__.columns if c.name != "user_id"} == before
        with pytest.raises(ValueError): assign_legacy(db, "bob", ["legacy"])
        with pytest.raises(ValueError): assign_legacy(db, "missing-user", ["legacy2"])
        with pytest.raises(ValueError): assign_legacy(db, "alice", ["legacy2", "legacy2"])
        assert db.get(Holding, "legacy2").user_id is None
    assert [r["id"] for r in client.get("/api/mutual-funds/portfolio", headers=token()).json()["items"]] == ["legacy"]


def test_assignment_cli_refuses_noninteractive_input_before_database(monkeypatch, capsys):
    from scripts import assign_legacy_mutual_funds as command
    from types import SimpleNamespace
    monkeypatch.setattr(command.sys, "stdin", SimpleNamespace(isatty=lambda: False))
    monkeypatch.setattr(command, "SessionLocal", lambda: pytest.fail("No database access"))
    assert command.main() == 1
    assert "interactive" in capsys.readouterr().err


def test_assignment_cli_requires_exact_confirmation(monkeypatch):
    from scripts import assign_legacy_mutual_funds as command
    from types import SimpleNamespace
    _, sessions = setup_app(monkeypatch)
    with sessions() as db:
        db.add(row("legacy")); db.commit()
    answers = iter(["alice@example.test", "legacy", "wrong confirmation"])
    monkeypatch.setattr(command.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    monkeypatch.setattr(command, "SessionLocal", sessions)
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert command.main() == 1
    with sessions() as db:
        assert db.get(Holding, "legacy").user_id is None


def test_assignment_cli_success_changes_only_reviewed_rows(monkeypatch):
    from scripts import assign_legacy_mutual_funds as command
    from types import SimpleNamespace
    _, sessions = setup_app(monkeypatch)
    with sessions() as db:
        db.add_all([row("legacy"), row("untouched")]); db.commit()
    answers = iter(["alice@example.test", "legacy", "ASSIGN 1 TO alice@example.test"])
    monkeypatch.setattr(command.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    monkeypatch.setattr(command, "SessionLocal", sessions)
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert command.main() == 0
    with sessions() as db:
        assert db.get(Holding, "legacy").user_id == "alice"
        assert db.get(Holding, "untouched").user_id is None


def test_assignment_cli_hides_database_diagnostics(monkeypatch, capsys):
    from scripts import assign_legacy_mutual_funds as command
    from sqlalchemy.exc import SQLAlchemyError
    from types import SimpleNamespace
    monkeypatch.setattr(command.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    def unavailable(): raise SQLAlchemyError("PRIVATE_DATABASE_CONTEXT")
    monkeypatch.setattr(command, "SessionLocal", unavailable)
    assert command.main() == 1
    assert "PRIVATE_DATABASE_CONTEXT" not in capsys.readouterr().err
