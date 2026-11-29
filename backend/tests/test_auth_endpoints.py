from __future__ import annotations


import json

import pytest

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.api.deps import get_db
from backend.auth.deps import get_current_user, require_role
from backend.auth.jwt import create_access_token
from backend.auth.middleware import AuthMiddleware
from backend.shared.db import Base
from backend.equity.routes.auth import router as auth_router
from backend.models.user import RefreshToken, User, UserRole


def _build_test_app() -> tuple[FastAPI, sessionmaker]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    app = FastAPI()
    app.add_middleware(AuthMiddleware)
    app.include_router(auth_router)
    app.state.db_session_factory = TestingSessionLocal

    def _get_db_override():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db_override

    @app.get("/api/private")
    def private(_: User = Depends(get_current_user)) -> dict[str, str]:
        return {"ok": "true"}

    @app.get("/api/admin-only")
    def admin_only(_: User = Depends(require_role("admin"))) -> dict[str, str]:
        return {"ok": "true"}

    return app, TestingSessionLocal


def _register_and_login(client: TestClient, email: str = "user@example.com", password: str = "password123") -> dict:
    r1 = client.post("/api/auth/register", json={"email": email, "password": password, "role": "viewer"})
    assert r1.status_code == 200
    r2 = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r2.status_code == 200
    return r2.json()


def test_register_login_and_protected_route() -> None:
    app, _ = _build_test_app()
    client = TestClient(app)
    tokens = _register_and_login(client)

    private = client.get("/api/private", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert private.status_code == 200


def test_invalid_credentials() -> None:
    app, _ = _build_test_app()
    client = TestClient(app)
    client.post("/api/auth/register", json={"email": "u1@example.com", "password": "password123", "role": "viewer"})
    bad = client.post("/api/auth/login", json={"email": "u1@example.com", "password": "wrongpass"})
    assert bad.status_code == 401


def test_expired_access_token_rejected() -> None:
    app, SessionLocal = _build_test_app()
    client = TestClient(app)
    _register_and_login(client, email="u2@example.com")

    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "u2@example.com").first()
        assert user is not None
        expired = create_access_token(user.id, user.email, user.role.value, ttl_minutes=-1)
    finally:
        db.close()

    res = client.get("/api/private", headers={"Authorization": f"Bearer {expired}"})
    assert res.status_code == 401


def test_refresh_flow_invalidates_old_token() -> None:
    app, _ = _build_test_app()
    client = TestClient(app)
    tokens = _register_and_login(client, email="u3@example.com")

    first = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert first.status_code == 200
    second = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert second.status_code == 401


def test_role_authorization() -> None:
    app, SessionLocal = _build_test_app()
    client = TestClient(app)
    tokens = _register_and_login(client, email="u4@example.com")

    denied = client.get("/api/admin-only", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert denied.status_code == 403

    db: Session = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "u4@example.com").first()
        assert user is not None
        user.role = UserRole.ADMIN
        db.commit()
        db.refresh(user)
        admin_access = create_access_token(user.id, user.email, user.role.value)
    finally:
        db.close()

    allowed = client.get("/api/admin-only", headers={"Authorization": f"Bearer {admin_access}"})
    assert allowed.status_code == 200


@pytest.mark.parametrize("payload", [None, {}, {"email": "user@example.com", "new_password": "changed-password"}, {"email": "missing@example.com", "new_password": "changed-password"}])
def test_unverified_recovery_is_gone_without_database_access(payload) -> None:
    app, _ = _build_test_app()
    def forbidden_db():
        raise AssertionError("Retired recovery must not touch the database")
    app.dependency_overrides[get_db] = forbidden_db
    client = TestClient(app)
    response = client.post("/api/auth/forgot-access", json=payload)
    assert response.status_code == 410
    assert "administrator" in response.json()["detail"]


def _change(client, tokens, current="password123", new="new-password-123", **extra):
    return client.post("/api/auth/change-password", headers={"Authorization": f"Bearer {tokens['access_token']}", "Content-Type": "application/json"}, content=json.dumps({"current_password": current, "new_password": new, **extra}))


def test_password_change_requires_signed_in_identity_and_current_password(monkeypatch) -> None:
    monkeypatch.delenv("E2E_DEV_AUTH", raising=False)
    monkeypatch.setenv("AUTH_MIDDLEWARE_ENABLED", "0")
    app, _ = _build_test_app()
    client = TestClient(app)
    tokens = _register_and_login(client)
    no_auth = client.post("/api/auth/change-password", json={"current_password": "password123", "new_password": "new-password-123"})
    assert no_auth.status_code == 401
    assert _change(client, {"access_token": tokens["refresh_token"]}).status_code == 401
    wrong = _change(client, tokens, current="incorrect-password")
    assert wrong.status_code == 403
    assert "incorrect-password" not in wrong.text
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "password123"}).status_code == 200
    assert client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 200


def test_password_change_updates_only_authenticated_user_and_revokes_their_refreshes() -> None:
    app, SessionLocal = _build_test_app()
    client = TestClient(app)
    tokens = _register_and_login(client)
    second_session = client.post("/api/auth/login", json={"email": "user@example.com", "password": "password123"}).json()
    other = _register_and_login(client, "other@example.com", "other-password")
    assert _change(client, tokens, email="other@example.com").status_code == 422
    response = _change(client, tokens)
    assert response.status_code == 204 and response.content == b""
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "password123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "new-password-123"}).status_code == 200
    for session in (tokens, second_session):
        assert client.post("/api/auth/refresh", json={"refresh_token": session["refresh_token"]}).status_code == 401
    assert client.post("/api/auth/refresh", json={"refresh_token": other["refresh_token"]}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "other@example.com", "password": "other-password"}).status_code == 200
    # Stateless access JWTs retain their documented maximum 15-minute lifetime.
    assert client.get("/api/private", headers={"Authorization": f"Bearer {tokens['access_token']}"}).status_code == 200
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "user@example.com").one()
        assert db.query(RefreshToken).filter(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None)).count() == 1


@pytest.mark.parametrize("new_password", ["short", "a" * 73, "😀" * 19, "\ud800" * 8])
def test_password_policy_failure_changes_nothing(new_password) -> None:
    app, _ = _build_test_app()
    client = TestClient(app)
    tokens = _register_and_login(client)
    assert _change(client, tokens, new=new_password).status_code == 400
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "password123"}).status_code == 200
    assert client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 200


@pytest.mark.parametrize("current", ["x" * 73, "😀" * 19, ""])
def test_invalid_current_password_never_becomes_server_error(current) -> None:
    app, _ = _build_test_app()
    client = TestClient(app)
    assert _change(client, _register_and_login(client), current=current).status_code == 403


def test_stale_password_change_cannot_overwrite_newer_hash() -> None:
    from types import SimpleNamespace
    from backend.equity.routes.auth import pwd_context
    app, SessionLocal = _build_test_app()
    client = TestClient(app)
    tokens = _register_and_login(client)
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "user@example.com").one()
        stale = SimpleNamespace(id=user.id, hashed_password=user.hashed_password)
        user.hashed_password = pwd_context.hash("already-changed-password")
        db.commit()
    app.dependency_overrides[get_current_user] = lambda: stale
    assert _change(client, tokens).status_code == 409
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "already-changed-password"}).status_code == 200


def test_password_and_refresh_revocation_rollback_together(monkeypatch) -> None:
    app, SessionLocal = _build_test_app()
    client = TestClient(app, raise_server_exceptions=False)
    tokens = _register_and_login(client)
    with monkeypatch.context() as patch:
        def fail_commit(self):
            raise RuntimeError("Synthetic transaction failure")
        patch.setattr(Session, "commit", fail_commit)
        assert _change(client, tokens).status_code == 500
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "password123"}).status_code == 200
    assert client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 200


@pytest.mark.parametrize("new_password", ["a" * 72, "😀" * 8])
def test_valid_password_boundaries(new_password) -> None:
    app, _ = _build_test_app()
    client = TestClient(app)
    tokens = _register_and_login(client)
    assert _change(client, tokens, new=new_password).status_code == 204
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": new_password}).status_code == 200


def test_trusted_operator_recovery_uses_same_transaction() -> None:
    from scripts.reset_password import reset_password
    app, SessionLocal = _build_test_app()
    client = TestClient(app)
    tokens = _register_and_login(client)
    with SessionLocal() as db:
        reset_password(db, " USER@EXAMPLE.COM ", "operator-password")
    assert client.post("/api/auth/login", json={"email": "user@example.com", "password": "operator-password"}).status_code == 200
    assert client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401
    with SessionLocal() as db, pytest.raises(ValueError, match="Account not found"):
        reset_password(db, "missing@example.com", "operator-password")


def test_recovery_cli_refuses_noninteractive_input(monkeypatch, capsys) -> None:
    from scripts import reset_password as recovery
    from types import SimpleNamespace
    monkeypatch.setattr(recovery.sys, "stdin", SimpleNamespace(isatty=lambda: False))
    monkeypatch.setattr(recovery, "SessionLocal", lambda: pytest.fail("No database access"))
    assert recovery.main() == 1
    assert "interactive terminal" in capsys.readouterr().err


def test_recovery_cli_mismatch_never_touches_database_or_prints_password(monkeypatch, capsys) -> None:
    from scripts import reset_password as recovery
    from types import SimpleNamespace
    monkeypatch.setattr(recovery.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    monkeypatch.setattr("builtins.input", lambda _: "user@example.com")
    entries = iter(["private-password", "does-not-match"])
    monkeypatch.setattr(recovery.getpass, "getpass", lambda _: next(entries))
    monkeypatch.setattr(recovery, "SessionLocal", lambda: pytest.fail("No database access"))
    assert recovery.main() == 1
    output = capsys.readouterr()
    assert "private-password" not in output.out + output.err


def test_expired_token_cannot_change_password() -> None:
    app, SessionLocal = _build_test_app()
    client = TestClient(app)
    _register_and_login(client)
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "user@example.com").one()
        token = create_access_token(user.id, user.email, user.role.value, ttl_minutes=-1)
    assert _change(client, {"access_token": token}).status_code == 401


def test_operator_cli_hides_database_diagnostics(monkeypatch, capsys) -> None:
    from scripts import reset_password as recovery
    from sqlalchemy.exc import SQLAlchemyError
    from types import SimpleNamespace
    monkeypatch.setattr(recovery.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    monkeypatch.setattr("builtins.input", lambda _: "user@example.com")
    monkeypatch.setattr(recovery.getpass, "getpass", lambda _: "private-password")
    def fail_db():
        raise SQLAlchemyError("sensitive internal context")
    monkeypatch.setattr(recovery, "SessionLocal", fail_db)
    assert recovery.main() == 1
    output = capsys.readouterr()
    assert "sensitive internal context" not in output.out + output.err
    assert "private-password" not in output.out + output.err


def test_operator_cli_refuses_insecure_password_echo(monkeypatch, capsys) -> None:
    from scripts import reset_password as recovery
    from types import SimpleNamespace
    import warnings
    monkeypatch.setattr(recovery.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    monkeypatch.setattr("builtins.input", lambda _: "user@example.com")
    def insecure_input(_):
        warnings.warn("No terminal", recovery.getpass.GetPassWarning)
        pytest.fail("Must not fall back to echoed input")
    monkeypatch.setattr(recovery.getpass, "getpass", insecure_input)
    monkeypatch.setattr(recovery, "SessionLocal", lambda: pytest.fail("No database access"))
    assert recovery.main() == 1
    assert "Secure password input is unavailable" in capsys.readouterr().err
