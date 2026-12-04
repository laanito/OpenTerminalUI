"""Same lifecycle contract on private SQLite and guarded PostgreSQL CI."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import os
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, delete, event, select, update
from sqlalchemy.orm import sessionmaker

from backend.models import User, RefreshToken, PortfolioORM
from backend.models.oauth import OAuthConsentRequest, OAuthAccessToken, OAuthAuditEvent, OAuthClient, OAuthCode, OAuthGrant, OAuthRefreshToken, OAuthTokenFamily
from backend.services.oauth.settings import OAuthSettings
from backend.services.oauth.store import OAuthError, OAuthStore, challenge_for, digest
from backend.shared.db import Base
from backend.shared.sqlite_utils import configure_sqlite_connection

RESOURCE = "https://terminal.example/mcp"
REDIRECT = "http://127.0.0.1:49199/callback"
VERIFIER = "a" * 64
SETTINGS = OAuthSettings(issuer="https://terminal.example", resource=RESOURCE)
TABLES = [User.__table__, RefreshToken.__table__, PortfolioORM.__table__] + [model.__table__ for model in (
    OAuthConsentRequest, OAuthClient, OAuthGrant, OAuthCode, OAuthTokenFamily, OAuthAccessToken, OAuthRefreshToken, OAuthAuditEvent)]


@pytest.fixture
def data(tmp_path):
    postgres = os.environ.get("OPENTERMINALUI_ALLOW_POSTGRES_TESTS") == "1"
    if postgres:
        # conftest has already enforced CI-only, loopback and disposable DB/user.
        from backend.shared.db import engine
    else:
        engine = create_engine(f"sqlite:///{tmp_path / 'oauth-test.db'}", connect_args={"check_same_thread": False, "timeout": 15})
        @event.listens_for(engine, "connect")
        def foreign_keys(connection, _):
            configure_sqlite_connection(connection)
        Base.metadata.create_all(engine, tables=TABLES)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    owner, other, portfolio, foreign = [str(uuid4()) for _ in range(4)]
    client = "probe-" + str(uuid4())
    clock = [1800000000]
    with sessions.begin() as db:
        db.add_all([User(id=value, email=f"{value}@example.test", hashed_password="") for value in (owner, other)])
        db.flush()
        db.add_all([PortfolioORM(id=portfolio, user_id=owner, name="Owned"), PortfolioORM(id=foreign, user_id=other, name="Other")])
    store = OAuthStore(sessions, SETTINGS, clock=lambda: clock[0])
    store.register_client(client_id=client, name="Disposable client", redirect_uris=[REDIRECT], scopes=["research:read", "connection:read"])
    grant = store.create_grant(owner_id=owner, client_id=client, name="Research", scopes=["research:read"], portfolio_ids=[portfolio])
    yield SimpleNamespace(store=store, sessions=sessions, owner=owner, other=other, client=client, grant=grant,
                          portfolio=portfolio, foreign=foreign, clock=clock, engine=engine)
    with sessions.begin() as db:
        # Ownership cascades remove only this test's rows on the disposable lane.
        db.execute(delete(User).where(User.id.in_([owner, other])))
        db.execute(delete(OAuthClient).where(OAuthClient.id == client))
    if not postgres:
        engine.dispose()


def issue(data, **changes):
    return data.store.issue_code(**dict(owner_id=data.owner, grant_id=data.grant, client_id=data.client,
        resource=RESOURCE, redirect_uri=REDIRECT, challenge=challenge_for(VERIFIER)) | changes)


def redeem(data, code=None, **changes):
    return data.store.redeem_code(**dict(code=code or issue(data), client_id=data.client, resource=RESOURCE,
                                      redirect_uri=REDIRECT, verifier=VERIFIER) | changes)


def refresh(data, pair, **changes):
    return data.store.refresh(**dict(refresh_token=pair.refresh_token, client_id=data.client, resource=RESOURCE) | changes)


def test_persistent_round_trip_secret_storage_and_safe_repr(data):
    code = issue(data)
    pair = redeem(data, code)
    restarted = OAuthStore(data.sessions, SETTINGS, clock=lambda: data.clock[0])
    principal = restarted.verify_access(pair.access_token, resource=RESOURCE, required_scopes=frozenset({"research:read"}))
    assert principal.owner_id == data.owner and principal.client_id == data.client
    assert principal.portfolio_ids == (data.portfolio,)
    assert restarted.verify_access(pair.refresh_token, resource=RESOURCE) is None
    assert pair.access_token not in repr(pair) and pair.refresh_token not in repr(pair)
    with data.sessions() as db:
        serialized = json.dumps({model.__tablename__: [dict(row) for row in db.execute(select(model.__table__)).mappings()] for model in (
            OAuthConsentRequest, OAuthClient, OAuthGrant, OAuthCode, OAuthTokenFamily, OAuthAccessToken, OAuthRefreshToken, OAuthAuditEvent)})
    assert all(secret not in serialized for secret in (code, VERIFIER, pair.access_token, pair.refresh_token))
    assert "code_redeemed" in serialized
    refreshed = refresh(data, pair)
    assert refreshed.refresh_token != pair.refresh_token
    assert refreshed.access_token != pair.access_token


@pytest.mark.parametrize("changes, error", [
    ({"client_id": "other-client"}, "invalid_grant"),
    ({"resource": "https://different.example/mcp"}, "invalid_target"),
    ({"redirect_uri": "https://different.example/callback"}, "invalid_grant"),
    ({"verifier": "b" * 64}, "invalid_grant"),
    ({"verifier": "short"}, "invalid_grant"),
])
def test_code_binding_rejects_without_consuming(data, changes, error):
    code = issue(data)
    with pytest.raises(OAuthError, match=error):
        redeem(data, code, **changes)
    assert redeem(data, code).access_token


def test_code_reuse_revokes_committed_family(data):
    code = issue(data)
    pair = redeem(data, code)
    with pytest.raises(OAuthError, match="invalid_grant"):
        redeem(data, code)
    assert data.store.verify_access(pair.access_token, resource=RESOURCE) is None
    with pytest.raises(OAuthError):
        refresh(data, pair)
    with data.sessions() as db:
        assert db.scalar(select(OAuthAuditEvent.event).where(OAuthAuditEvent.event == "code_reuse")) == "code_reuse"


def test_refresh_reuse_revokes_descendants_but_not_other_families(data):
    original, independent = redeem(data), redeem(data)
    child = refresh(data, original)
    with pytest.raises(OAuthError, match="invalid_grant"):
        refresh(data, original)
    assert data.store.verify_access(child.access_token, resource=RESOURCE) is None
    with pytest.raises(OAuthError):
        refresh(data, child)
    assert data.store.verify_access(independent.access_token, resource=RESOURCE) is not None


@pytest.mark.parametrize("changes", [{"client_id": "other"}, {"resource": "https://wrong.example/mcp"}, {"scopes": ["portfolio:write"]}, {"scopes": []}])
def test_refresh_cannot_change_client_resource_or_authority(data, changes):
    pair = redeem(data)
    with pytest.raises(OAuthError):
        refresh(data, pair, **changes)
    assert refresh(data, pair).access_token


def test_owner_scope_revoke_expiry_and_current_account_checks(data):
    pair = redeem(data)
    assert not data.store.list_grants(owner_id=data.other)
    assert not data.store.revoke_grant(owner_id=data.other, grant_id=data.grant)
    assert data.store.verify_access(pair.access_token, resource=RESOURCE, portfolio_id=data.foreign) is None
    assert data.store.verify_access(pair.access_token, resource=RESOURCE, portfolio_id=data.portfolio)
    assert data.store.verify_access(pair.access_token, resource=RESOURCE, required_scopes=frozenset({"portfolio:write"})) is None
    assert data.store.revoke_grant(owner_id=data.owner, grant_id=data.grant)
    assert not data.store.revoke_grant(owner_id=data.owner, grant_id=data.grant)
    assert data.store.list_grants(owner_id=data.owner)[0].revoked_at == data.clock[0]
    assert data.store.verify_access(pair.access_token, resource=RESOURCE) is None
    with pytest.raises(OAuthError):
        refresh(data, pair)
    with pytest.raises(OAuthError):
        issue(data)


def test_selected_accounts_are_not_ownership_and_empty_is_not_all(data):
    with pytest.raises(OAuthError, match="access_denied"):
        data.store.create_grant(owner_id=data.owner, client_id=data.client, name="Invalid", scopes=["research:read"], portfolio_ids=[data.foreign])
    with pytest.raises(OAuthError):
        issue(data, owner_id=data.other)
    for targets, allowed in (([], False), (None, True)):
        grant = data.store.create_grant(owner_id=data.owner, client_id=data.client, name="Scope", scopes=["research:read"], portfolio_ids=targets)
        pair = redeem(data, issue(data, grant_id=grant))
        assert bool(data.store.verify_access(pair.access_token, resource=RESOURCE, portfolio_id=data.portfolio)) == allowed
        assert data.store.verify_access(pair.access_token, resource=RESOURCE, portfolio_id=data.foreign) is None
    pair = redeem(data)
    with data.sessions.begin() as db:
        db.execute(update(PortfolioORM).where(PortfolioORM.id == data.portfolio).values(user_id=data.other))
    assert data.store.verify_access(pair.access_token, resource=RESOURCE, portfolio_id=data.portfolio) is None


def test_disabled_client_or_changed_issuer_cannot_use_tokens(data):
    pair = redeem(data)
    changed = OAuthStore(data.sessions, replace(SETTINGS, issuer="https://issuer.example"), clock=lambda: data.clock[0])
    assert changed.verify_access(pair.access_token, resource=RESOURCE) is None
    with data.sessions.begin() as db:
        db.execute(update(OAuthClient).where(OAuthClient.id == data.client).values(disabled_at=data.clock[0]))
    assert data.store.verify_access(pair.access_token, resource=RESOURCE) is None
    with pytest.raises(OAuthError):
        refresh(data, pair)


@pytest.mark.parametrize("phase", ["code", "access", "refresh", "grant"])
def test_expiration_is_enforced(data, phase):
    code = issue(data)
    if phase == "code":
        data.clock[0] += SETTINGS.code_ttl
        with pytest.raises(OAuthError):
            redeem(data, code)
        return
    pair = redeem(data, code)
    data.clock[0] += {"access": SETTINGS.access_ttl, "refresh": SETTINGS.refresh_ttl, "grant": SETTINGS.grant_ttl}[phase]
    assert data.store.verify_access(pair.access_token, resource=RESOURCE) is None
    if phase == "access":
        assert refresh(data, pair).access_token
    else:
        with pytest.raises(OAuthError):
            refresh(data, pair)


@pytest.mark.parametrize("operation", ["code", "refresh"])
def test_concurrent_reuse_has_one_success_and_revokes_family(data, operation):
    code = issue(data)
    pair = redeem(data, code) if operation == "refresh" else None
    barrier = Barrier(2)
    def run():
        barrier.wait(timeout=10)
        try:
            return refresh(data, pair) if pair else redeem(data, code)
        except OAuthError:
            return None
    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(lambda _: run(), range(2)))
    winners = [value for value in results if value]
    assert len(winners) == 1
    # Conservative replay policy: the second attempt detects reuse and invalidates
    # the whole family, including a token returned to the first racer.
    assert data.store.verify_access(winners[0].access_token, resource=RESOURCE) is None


@pytest.mark.parametrize("uri", ["http://remote.example/mcp", "https://user:pass@example.com/mcp", "https://example.com/mcp?x=1", "https://example.com/mcp#fragment", "https://example.com/a/../mcp", "https://example.com/%6dcp", "https://EXAMPLE.com/mcp", "https://example.com:443/mcp", "https://example.com/a\\b", "https://bad^host/mcp"])
def test_public_urls_reject_ambiguous_or_insecure_values(uri):
    with pytest.raises(ValueError):
        replace(SETTINGS, resource=uri)


def test_explicit_loopback_and_bounded_policy():
    with pytest.raises(ValueError):
        OAuthSettings(issuer="http://127.0.0.1:8000", resource="http://127.0.0.1:8000/mcp")
    assert OAuthSettings(issuer="http://127.0.0.1:8000", resource="http://127.0.0.1:8000/mcp", allow_loopback_http=True)
    with pytest.raises(ValueError):
        replace(SETTINGS, allow_loopback_http="false")
    for name in ("code_ttl", "access_ttl", "refresh_ttl", "grant_ttl"):
        with pytest.raises(ValueError):
            replace(SETTINGS, **{name: 0})


def test_failed_issue_or_rotation_rolls_back_all_state(data, monkeypatch):
    code = issue(data)
    original_audit = data.store._audit
    def fail_audit(*args):
        raise RuntimeError("Injected transaction failure")
    with monkeypatch.context() as patch:
        patch.setattr(data.store, "_audit", fail_audit)
        with pytest.raises(RuntimeError, match="Injected"):
            redeem(data, code)
    with data.sessions() as db:
        assert db.get(OAuthCode, digest(code)).consumed_at is None
        assert not db.scalars(select(OAuthTokenFamily)).all()
    pair = redeem(data, code)
    with monkeypatch.context() as patch:
        patch.setattr(data.store, "_audit", fail_audit)
        with pytest.raises(RuntimeError, match="Injected"):
            refresh(data, pair)
    assert data.store._audit == original_audit
    assert refresh(data, pair).access_token


def test_grant_revoke_serializes_with_refresh(data):
    pair, barrier = redeem(data), Barrier(2)
    def rotate():
        barrier.wait(timeout=10)
        try:
            return refresh(data, pair)
        except OAuthError:
            return None
    def revoke():
        barrier.wait(timeout=10)
        return data.store.revoke_grant(owner_id=data.owner, grant_id=data.grant)
    with ThreadPoolExecutor(max_workers=2) as workers:
        rotated = workers.submit(rotate)
        revoked = workers.submit(revoke)
        result = rotated.result(timeout=20)
        assert revoked.result(timeout=20)
    assert data.store.verify_access(pair.access_token, resource=RESOURCE) is None
    if result:
        assert data.store.verify_access(result.access_token, resource=RESOURCE) is None


def test_family_cannot_point_to_another_grants_code(data):
    from sqlalchemy.exc import IntegrityError
    code = issue(data)
    other_grant = data.store.create_grant(owner_id=data.other, client_id=data.client, name="Other", scopes=["research:read"])
    with pytest.raises(IntegrityError), data.sessions.begin() as db:
        db.add(OAuthTokenFamily(id=str(uuid4()), grant_id=other_grant, code_digest=digest(code),
            created_at=data.clock[0], expires_at=data.clock[0] + 30, revoked_at=None))
    assert redeem(data, code).access_token


def test_deleted_owner_cascades_and_cannot_authenticate(data):
    pair = redeem(data)
    with data.sessions.begin() as db:
        db.execute(delete(User).where(User.id == data.owner))
    assert data.store.verify_access(pair.access_token, resource=RESOURCE) is None
    with pytest.raises(OAuthError):
        refresh(data, pair)
    with data.sessions() as db:
        assert not db.scalars(select(OAuthAuditEvent).where(OAuthAuditEvent.grant_id == data.grant)).all()


def test_registration_scopes_and_list_limits_are_bounded(data):
    with pytest.raises(OAuthError, match="invalid_request"):
        data.store.register_client(client_id="invalid-callback", name="Bad callback",
            redirect_uris=["https://user:password@example.test/callback"], scopes=["research:read"])
    with pytest.raises(OAuthError, match="invalid_scope"):
        data.store.create_grant(owner_id=data.owner, client_id=data.client, name="Write", scopes=["portfolio:write"])
    with pytest.raises(OAuthError):
        data.store.list_grants(owner_id=data.owner, limit=101)
    with pytest.raises(OAuthError):
        data.store.list_grants(owner_id=data.owner, offset=-1)
    for invalid in ("x" * 10000, "", "\ud800", "non-ascii-é"):
        assert data.store.verify_access(invalid, resource=RESOURCE) is None
    with pytest.raises(OAuthError):
        data.store.create_grant(owner_id=data.owner, client_id=data.client, name="\ud800", scopes=["research:read"])


def test_browser_and_legacy_credentials_stay_separate_even_with_dev_auth(data, monkeypatch):
    from backend.auth.jwt import create_access_token, create_refresh_token, decode_token
    pair = redeem(data)
    monkeypatch.setenv("E2E_DEV_AUTH", "1")
    monkeypatch.setenv("AUTH_MIDDLEWARE_ENABLED", "0")
    browser_access = create_access_token(data.owner, "owner@example.test", "admin")
    browser_refresh = create_refresh_token(data.owner, "owner@example.test", "admin")
    for value in (browser_access, browser_refresh, "otui_legacy_key", pair.refresh_token):
        assert data.store.verify_access(value, resource=RESOURCE) is None
    with pytest.raises(ValueError):
        decode_token(pair.access_token)
    assert data.store.verify_access(pair.access_token, resource=RESOURCE)
