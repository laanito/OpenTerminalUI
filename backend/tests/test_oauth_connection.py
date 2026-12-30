"""Consent isolation, atomicity and real OAuth transport integration."""
from contextlib import contextmanager
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse
import importlib.util
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, func
from starlette.routing import Route
import pytest

from backend.tests.test_oauth_store import data, SETTINGS, RESOURCE, REDIRECT, VERIFIER
from backend.api.routes.oauth import router
from backend.auth.jwt import create_access_token, browser_credential_version
from backend.models.oauth import OAuthCode, OAuthConsentRequest, OAuthGrant
from backend.services.oauth.boundary import OAuthBoundary
from backend.services.oauth.consent import ConsentStore
from backend.services.oauth.runtime import build_runtime, configured_settings, oauth_lifespan
from backend.services.oauth.store import OAuthError, challenge_for


@pytest.fixture
def consent(data):
    return ConsentStore(data.sessions, SETTINGS, clock=lambda: data.clock[0])


def pending(data, consent, **changes):
    return consent.begin_authorization(**dict(client_id=data.client, redirect_uri=REDIRECT,
        resource=RESOURCE, scope="research:read", state="opaque-state", challenge=challenge_for(VERIFIER), browser="browser-one") | changes)


def test_positive_creation_consent_is_separate_and_requires_account_read(data,consent):
    scopes=["connection:read","portfolio:read","portfolio:accounts:funded:create"]
    data.store.set_client_scopes(client_id=data.client,scopes=scopes)
    request_id=pending(data,consent,scope="connection:read")
    view=consent.review(request_id=request_id,owner_id=data.owner,browser="browser-one")
    args=dict(request_id=request_id,owner_id=data.owner,browser="browser-one",csrf_token=view.csrf_token,
        approve=True,name="Synthetic positive creation",credential_version=browser_credential_version(data.owner,""))
    with pytest.raises(OAuthError):pending(data,consent,scope="connection:read portfolio:accounts:funded:create")
    with pytest.raises(OAuthError):consent.decide(**args,scopes=["connection:read","portfolio:accounts:funded:create"])
    consent.decide(**args,scopes=scopes,all_portfolios=True)
    with data.sessions() as db:assert "portfolio:accounts:funded:create" not in db.get(OAuthGrant,data.grant).scopes


def test_funded_consent_needs_account_read_without_expanding_prior_grant(data,consent):
    scopes=["connection:read","portfolio:read","portfolio:base:funded:write"]
    data.store.set_client_scopes(client_id=data.client,scopes=scopes)
    request_id=pending(data,consent,scope="connection:read")
    view=consent.review(request_id=request_id,owner_id=data.owner,browser="browser-one")
    args=dict(request_id=request_id,owner_id=data.owner,browser="browser-one",csrf_token=view.csrf_token,
        approve=True,name="Synthetic funded setting",credential_version=browser_credential_version(data.owner,""))
    with pytest.raises(OAuthError):pending(data,consent,scope="connection:read portfolio:base:funded:write")
    with pytest.raises(OAuthError):consent.decide(**args,scopes=["connection:read","portfolio:base:funded:write"])
    consent.decide(**args,scopes=scopes,portfolio_ids=[data.portfolio])
    with data.sessions() as db:assert "portfolio:base:funded:write" not in db.get(OAuthGrant,data.grant).scopes


def test_cash_recovery_consent_needs_both_read_parents_and_preserves_old_grant(data,consent):
    scopes=["connection:read","portfolio:read","portfolio:cash:evidence","portfolio:cash:evidence:write"]
    data.store.set_client_scopes(client_id=data.client,scopes=scopes)
    request_id=pending(data,consent,scope="connection:read")
    view=consent.review(request_id=request_id,owner_id=data.owner,browser="browser-one")
    args=dict(request_id=request_id,owner_id=data.owner,browser="browser-one",csrf_token=view.csrf_token,
        approve=True,name="Synthetic cash recovery",credential_version=browser_credential_version(data.owner,""))
    for missing in ("portfolio:read","portfolio:cash:evidence"):
        chosen=[scope for scope in scopes if scope!=missing]
        with pytest.raises(OAuthError):consent.decide(**args,scopes=chosen,portfolio_ids=[data.portfolio] if "portfolio:read" in chosen else [])
        with pytest.raises(OAuthError):pending(data,consent,scope=" ".join(chosen))
    consent.decide(**args,scopes=scopes,portfolio_ids=[data.portfolio])
    with data.sessions() as db:
        assert "portfolio:cash:evidence:write" not in db.get(OAuthGrant,data.grant).scopes


def test_consent_browser_owner_csrf_binding_and_atomic_replay(data, consent):
    request_id = pending(data, consent)
    with pytest.raises(OAuthError):
        consent.review(request_id=request_id, owner_id=data.owner, browser="browser-two")
    view = consent.review(request_id=request_id, owner_id=data.owner, browser="browser-one")
    assert view.csrf_token == consent.review(request_id=request_id, owner_id=data.owner, browser="browser-one").csrf_token
    with pytest.raises(OAuthError):
        consent.review(request_id=request_id, owner_id=data.other, browser="browser-one")
    kwargs = dict(request_id=request_id, owner_id=data.owner, browser="browser-one", csrf_token=view.csrf_token, approve=True, name="Named agent", credential_version=browser_credential_version(data.owner, ""))
    with pytest.raises(OAuthError):
        consent.decide(**{**kwargs, "csrf_token": "wrong"})
    redirect = consent.decide(**kwargs)
    values = parse_qs(urlparse(redirect).query)
    assert values["state"] == ["opaque-state"] and values["iss"] == [SETTINGS.issuer]
    pair = consent.redeem_code(code=values["code"][0], client_id=data.client, resource=RESOURCE, redirect_uri=REDIRECT, verifier=VERIFIER)
    assert consent.verify_access(pair.access_token, resource=RESOURCE).portfolio_ids == ()
    with pytest.raises(OAuthError):
        consent.decide(**kwargs)
    assert len(consent.list_grants(owner_id=data.owner)) == 2  # fixture + exactly one approval


def test_denial_expiry_and_approval_failure_do_not_leave_grants(data, consent, monkeypatch):
    request_id = pending(data, consent)
    view = consent.review(request_id=request_id, owner_id=data.owner, browser="browser-one")
    args = dict(request_id=request_id, owner_id=data.owner, browser="browser-one", csrf_token=view.csrf_token, approve=True, name="Research", credential_version=browser_credential_version(data.owner, ""))
    with monkeypatch.context() as patch:
        patch.setattr(consent, "_issue_code", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("injected")))
        with pytest.raises(RuntimeError): consent.decide(**args)
    assert len(consent.list_grants(owner_id=data.owner)) == 1
    denied = consent.decide(**{**args, "approve": False})
    assert parse_qs(urlparse(denied).query)["error"] == ["access_denied"]
    assert len(consent.list_grants(owner_id=data.owner)) == 1
    expired = pending(data, consent)
    data.clock[0] += SETTINGS.code_ttl
    with pytest.raises(OAuthError): consent.review(request_id=expired, owner_id=data.owner, browser="browser-one")


def make_app(data, settings=SETTINGS):
    app = FastAPI(lifespan=oauth_lifespan)
    app.state.db_session_factory = data.sessions
    app.state.oauth_runtime = build_runtime(data.sessions, settings) if settings else None
    app.add_middleware(OAuthBoundary, settings=settings)
    app.include_router(router)
    if settings:
        for path in ("/mcp", "/.well-known/oauth-protected-resource/mcp"):
            app.router.routes.append(Route(path, app.state.oauth_runtime.http_app, methods=["GET", "POST", "DELETE", "OPTIONS"]))
    return app


def jwt(data, owner=None):
    with data.sessions() as db:
        from backend.models.user import User
        user = db.get(User, owner or data.owner)
        return create_access_token(user.id, "owner@example.test", "viewer", credential_version=browser_credential_version(user.id, user.hashed_password))


def query(data, **changes):
    return dict(response_type="code", client_id=data.client, redirect_uri=REDIRECT, resource=RESOURCE,
                scope="connection:read", state="client-state", code_challenge=challenge_for(VERIFIER), code_challenge_method="S256") | changes


@contextmanager
def browser(data, enabled=True):
    with TestClient(make_app(data, SETTINGS if enabled else None), base_url=SETTINGS.issuer) as client:
        yield client


def test_http_consent_token_rotation_revocation_and_security_headers(data):
    with browser(data) as client:
        response = client.get("/oauth/authorize", params=query(data), follow_redirects=False)
        assert response.status_code == 303
        assert "HttpOnly" in response.headers["set-cookie"] and "Secure" in response.headers["set-cookie"]
        assert response.headers["referrer-policy"] == "no-referrer"
        assert response.headers["x-frame-options"] == "DENY"
        request_id = parse_qs(urlparse(response.headers["location"]).query)["request"][0]
        headers = {"Authorization": "Bearer " + jwt(data), "Origin": SETTINGS.issuer}
        reviewed = client.get(f"/api/oauth/consent/{request_id}", headers=headers)
        assert reviewed.status_code == 200
        decision = {"name": "Daily agent", "decision": "approve", "csrf_token": reviewed.json()["csrf_token"]}
        assert client.post(f"/api/oauth/consent/{request_id}", headers={**headers, "Origin": "https://evil.example"}, json=decision).status_code == 403
        response = client.post(f"/api/oauth/consent/{request_id}", headers=headers, json=decision)
        assert response.status_code == 200, response.text
        code = parse_qs(urlparse(response.json()["redirect_url"]).query)["code"][0]
        payload = dict(grant_type="authorization_code", client_id=data.client, resource=RESOURCE, redirect_uri=REDIRECT, code=code, code_verifier=VERIFIER)
        response = client.post("/oauth/token", data=payload)
        assert response.status_code == 200, response.text
        tokens = response.json()
        assert "no-store" in response.headers["cache-control"]
        rotated = client.post("/oauth/token", data={"grant_type": "refresh_token", "client_id": data.client, "resource": RESOURCE, "refresh_token": tokens["refresh_token"]})
        assert rotated.status_code == 200
        assert rotated.json()["refresh_token"] != tokens["refresh_token"]
        rows = client.get("/api/oauth/connections?limit=1&offset=0", headers=headers).json()
        assert len(rows) == 1
        all_rows = client.get("/api/oauth/connections", headers=headers).json()
        grant = next(row for row in all_rows if row["name"] == "Daily agent")
        assert client.delete(f'/api/oauth/connections/{grant["id"]}', headers={**headers, "Authorization": "Bearer " + jwt(data, data.other)}).status_code == 204
        assert client.app.state.oauth_runtime.store.verify_access(rotated.json()["access_token"], resource=RESOURCE) is not None
        assert client.delete(f'/api/oauth/connections/{grant["id"]}', headers=headers).status_code == 204
        assert client.get("/mcp", headers={"Authorization": "Bearer " + rotated.json()["access_token"]}).status_code == 401


@pytest.mark.parametrize("scopes", [
    ["connection:read", "portfolio:read"],
    ["connection:read", "portfolio:read", "portfolio:holdings"],
    ["connection:read", "portfolio:read", "portfolio:ledger"],
    ["connection:read", "portfolio:read", "portfolio:evidence"],
    ["connection:read", "portfolio:read", "portfolio:evidence", "portfolio:evidence:write"],
    ["connection:read", "portfolio:read", "portfolio:currency:write"],
    ["connection:read", "portfolio:read", "portfolio:base:write"],
    ["connection:read", "portfolio:read", "portfolio:report"],
    ["connection:read", "portfolio:read", "portfolio:accounts:write"],
    ["connection:read", "portfolio:read", "portfolio:accounts:delete"],
    ["connection:read", "portfolio:read", "portfolio:operations:write"],
    ["connection:read", "market:read", "market:history", "market:technical", "research:notes",
     "journal:read", "journal:write", "journal:delete", "notes:write", "portfolio:read", "portfolio:holdings", "portfolio:ledger", "portfolio:evidence", "portfolio:evidence:write", "portfolio:currency:write", "portfolio:base:write", "portfolio:base:funded:write", "portfolio:cash:evidence", "portfolio:cash:evidence:write", "portfolio:report", "portfolio:accounts:write", "portfolio:accounts:funded:create", "portfolio:accounts:delete", "portfolio:operations:write"],
])
def test_authorize_accepts_explicit_portfolio_scopes_before_browser_consent(data, scopes):
    data.store.set_client_scopes(client_id=data.client, scopes=scopes)
    with browser(data) as client:
        response = client.get("/oauth/authorize", params=query(data, scope=" ".join(scopes)), follow_redirects=False)
        assert response.status_code == 303, response.text
        request_id = parse_qs(urlparse(response.headers["location"]).query)["request"][0]
        headers = {"Authorization": "Bearer " + jwt(data), "Origin": SETTINGS.issuer}
        review = client.get(f"/api/oauth/consent/{request_id}", headers=headers)
        assert review.status_code == 200 and set(review.json()["scopes"]) == set(scopes)
        result = client.post(f"/api/oauth/consent/{request_id}", headers=headers, json={
            "decision": "approve", "name": "Explicit requested scopes", "csrf_token": review.json()["csrf_token"],
            "scopes": scopes, "portfolio_ids": [data.portfolio]})
        assert result.status_code == 200, result.text
        code = parse_qs(urlparse(result.json()["redirect_url"]).query)["code"][0]
        issued = client.post("/oauth/token", data=dict(grant_type="authorization_code", client_id=data.client,
            resource=RESOURCE, redirect_uri=REDIRECT, code=code, code_verifier=VERIFIER))
        assert issued.status_code == 200, issued.text
        principal = client.app.state.oauth_runtime.store.verify_access(issued.json()["access_token"], resource=RESOURCE)
        assert principal.scopes == frozenset(scopes) and principal.portfolio_ids == (data.portfolio,)


def test_public_scope_discovery_protocol_and_decision_schema_agree(data):
    from backend.api.routes.oauth import Decision
    from backend.services.oauth.scopes import PUBLIC_SCOPES
    from backend.services.oauth.store import SUPPORTED_SCOPES
    with browser(data) as client:
        published = client.get("/.well-known/oauth-authorization-server").json()["scopes_supported"]
        assert published == list(PUBLIC_SCOPES)
        assert client.app.state.oauth_runtime.protocol.scopes_supported == published
    choices = Decision.model_json_schema()["properties"]["scopes"]["anyOf"][0]["items"]["enum"]
    assert set(choices) == set(published)
    assert SUPPORTED_SCOPES == frozenset({"research:read", *published})
    assert "research:read" not in published


@pytest.mark.parametrize("scope,client_scopes", [
    ("connection:read portfolio:holdings", ["connection:read", "portfolio:read", "portfolio:holdings"]),
    ("connection:read portfolio:read", ["connection:read"]),
    ("connection:read portfolio:write", ["connection:read", "portfolio:read", "portfolio:holdings"]),
])
def test_authorize_scope_failures_keep_authority_checks_and_log_only_code(data, scope, client_scopes, caplog):
    data.store.set_client_scopes(client_id=data.client, scopes=client_scopes)
    with browser(data) as client, caplog.at_level("WARNING", logger="backend.api.routes.oauth"):
        response = client.get("/oauth/authorize", params=query(data, scope=scope, state="PRIVATE_STATE_MUST_NOT_LOG"), follow_redirects=False)
        assert response.status_code == 400
        assert set(response.json()) == {"error"}
    messages = [r.getMessage() for r in caplog.records if r.name == "backend.api.routes.oauth"]
    assert len(messages) == 1 and messages[0] == f"OAuth authorization rejected ({response.json()['error']})"
    assert "PRIVATE_" not in messages[0] and "portfolio:" not in messages[0]
    with data.sessions() as db:
        assert db.scalar(select(func.count()).select_from(OAuthConsentRequest).where(OAuthConsentRequest.client_id == data.client)) == 0
        assert len(data.store.list_grants(owner_id=data.owner)) == 1


@pytest.mark.parametrize("changes", [{"redirect_uri": "https://evil.example/callback"}, {"resource": "https://wrong.example/mcp"}, {"client_id": "unknown"}, {"code_challenge_method": "plain"}])
def test_bad_authorization_never_redirects_or_creates_request(data, changes):
    with browser(data) as client:
        response = client.get("/oauth/authorize", params=query(data, **changes), follow_redirects=False)
        assert response.status_code == 400
        assert "location" not in response.headers
    with data.sessions() as db:
        assert db.scalar(select(func.count()).select_from(OAuthConsentRequest)) == 0


def test_http_rejects_spoofing_oversize_duplicates_and_dev_auth(data, monkeypatch):
    monkeypatch.setenv("E2E_DEV_AUTH", "1")
    monkeypatch.setenv("AUTH_MIDDLEWARE_ENABLED", "0")
    with browser(data) as client:
        assert client.get("/api/oauth/status").status_code == 401
        assert client.get("/.well-known/oauth-authorization-server", headers={"Host": "evil.example"}).status_code == 403
        assert client.post("/oauth/token", content="x" * 17000).status_code == 413
        response = client.get("/oauth/authorize", params=list(query(data).items()) + [("resource", RESOURCE)], follow_redirects=False)
        assert response.status_code == 400
        assert client.get("/mcp", headers={"Authorization": "Bearer " + jwt(data)}).status_code == 401
    with browser(data, enabled=False) as client:
        assert client.get("/api/oauth/status", headers={"Authorization": "Bearer " + jwt(data)}).json() == {"enabled": False}
        assert client.get("/.well-known/oauth-authorization-server").status_code == 503


def test_runtime_is_default_off_and_requires_explicit_same_origin_urls(monkeypatch):
    monkeypatch.delenv("OPENTERMINALUI_MCP_ENABLED", raising=False)
    assert configured_settings() is None
    monkeypatch.setenv("OPENTERMINALUI_MCP_ENABLED", "1")
    monkeypatch.setenv("OPENTERMINALUI_MCP_ISSUER", SETTINGS.issuer)
    monkeypatch.setenv("OPENTERMINALUI_MCP_RESOURCE", "https://elsewhere.example/mcp")
    with pytest.raises(ValueError): configured_settings()


@pytest.mark.asyncio
@pytest.mark.parametrize("permissions", [
    ("market:read", "market:history", "market:technical", "research:notes", "journal:read", "notes:write", "journal:write", "journal:delete", "portfolio:read", "portfolio:holdings", "portfolio:ledger", "portfolio:evidence", "portfolio:evidence:write", "portfolio:currency:write", "portfolio:base:write", "portfolio:base:funded:write", "portfolio:cash:evidence", "portfolio:cash:evidence:write", "portfolio:report", "portfolio:accounts:write", "portfolio:accounts:funded:create", "portfolio:accounts:delete", "portfolio:operations:write"),
    ("portfolio:read",), ("portfolio:read", "portfolio:holdings"), ("portfolio:read", "portfolio:ledger"), ("portfolio:read", "portfolio:report"), ("portfolio:read", "portfolio:accounts:write"), ("portfolio:read", "portfolio:accounts:delete"), ("portfolio:read", "portfolio:operations:write"),
    ("journal:read", "journal:write"), ("journal:read", "journal:delete"), ("journal:read", "journal:write", "journal:delete"),
    ("notes:write",), (), ("market:read",), ("market:history",), ("market:read", "market:history"),
    ("market:technical",), ("market:read", "market:history", "market:technical"),
    ("research:notes",), ("market:read", "market:history", "market:technical", "research:notes"),
    ("journal:read",), ("market:read", "market:history", "market:technical", "research:notes", "journal:read"),
    ("portfolio:read", "portfolio:evidence"),
    ("portfolio:read", "portfolio:evidence", "portfolio:evidence:write"),
    ("portfolio:read", "portfolio:currency:write"),
    ("portfolio:read", "portfolio:base:write"),
    ("portfolio:read", "portfolio:base:funded:write"),
    ("portfolio:read", "portfolio:accounts:funded:create"),
    ("portfolio:read", "portfolio:accounts:funded:create", "portfolio:base:funded:write", "portfolio:holdings", "portfolio:ledger"),
    ("portfolio:read", "portfolio:cash:evidence"),
    ("portfolio:read", "portfolio:cash:evidence", "portfolio:cash:evidence:write"),
    ("portfolio:read", "portfolio:ledger", "portfolio:operations:correct"),
    ("portfolio:read", "portfolio:ledger", "portfolio:operations:correct", "portfolio:operations:write"),
])
async def test_real_sdk_oauth_client_uses_persisted_consent_and_protected_tool(data, monkeypatch, permissions):
    if permissions == ("portfolio:read",):
        # Hypothetical funded-base state is disposable fixture data only; ordinary
        # funded edits remain blocked. The read must preserve native opening units.
        from sqlalchemy import update
        from backend.models import PortfolioORM
        with data.sessions.begin() as db:
            db.execute(update(PortfolioORM).where(PortfolioORM.id==data.portfolio).values(
                currency="EUR",starting_cash=100,opening_cash_recorded_amount=100,
                opening_cash_recorded_currency="USD",opening_cash_recorded_at=datetime(2026,1,1)))
    if permissions == ("portfolio:read", "portfolio:base:funded:write"):
        from sqlalchemy import update
        from backend.models import PortfolioORM
        with data.sessions.begin() as db:
            db.execute(update(PortfolioORM).where(PortfolioORM.id==data.portfolio).values(
                starting_cash=100,opening_cash_recorded_amount=100,opening_cash_recorded_currency="USD",
                opening_cash_recorded_at=datetime(2026,1,1),created_at=datetime(2026,1,1)))
    market_access, history_access, technical_access, note_access, journal_access = [
        scope in permissions for scope in ("market:read", "market:history", "market:technical", "research:notes", "journal:read")]
    journal_write = "journal:write" in permissions
    journal_delete = "journal:delete" in permissions
    write_access = "notes:write" in permissions
    portfolio_access = "portfolio:read" in permissions
    holding_access = "portfolio:holdings" in permissions
    ledger_access = "portfolio:ledger" in permissions
    evidence_access = "portfolio:evidence" in permissions
    repair_access = "portfolio:evidence:write" in permissions
    currency_access = "portfolio:currency:write" in permissions
    cash_write = "portfolio:cash:evidence:write" in permissions
    cash_access = "portfolio:cash:evidence" in permissions
    funded_access = "portfolio:base:funded:write" in permissions
    base_access = "portfolio:base:write" in permissions
    report_access = "portfolio:report" in permissions
    funded_create = "portfolio:accounts:funded:create" in permissions
    remote_funded_journey = permissions == ("portfolio:read", "portfolio:accounts:funded:create", "portfolio:base:funded:write", "portfolio:holdings", "portfolio:ledger")
    all_owned_profile = portfolio_access and (len(permissions)<=2 or remote_funded_journey)
    account_write = "portfolio:accounts:write" in permissions
    account_delete = "portfolio:accounts:delete" in permissions
    operation_access = "portfolio:operations:write" in permissions
    correction_access = "portfolio:operations:correct" in permissions
    from backend.models import PortfolioORM, PortfolioTransactionORM
    if ledger_access or report_access or account_delete:
        if data.engine.dialect.name == "sqlite": PortfolioTransactionORM.__table__.create(data.engine,checkfirst=True)
        with data.sessions.begin() as db:
            tx = PortfolioTransactionORM(portfolio_id=data.portfolio,symbol="CASH",type="deposit",shares=0,price=100,currency="EUR",fees=0,date="2026-01-02",notes="Synthetic SDK rationale",operation_data={"must_not_appear":"private"})
            db.add(tx);db.flush();transaction_id=tx.id
    else: transaction_id=str(uuid4())
    from backend.models import PortfolioHoldingORM
    if holding_access or report_access or account_delete:
        if data.engine.dialect.name == "sqlite": PortfolioHoldingORM.__table__.create(data.engine,checkfirst=True)
        with data.sessions.begin() as db:
            lot = PortfolioHoldingORM(portfolio_id=data.portfolio,symbol="SYNTH",shares=.125,cost_basis_per_share=None,notes="Synthetic SDK lot")
            db.add(lot);db.flush();holding_id=lot.id
    else: holding_id=str(uuid4())
    if (write_access or journal_access or account_write or account_delete or operation_access or repair_access or currency_access or base_access or cash_write or funded_access or funded_create or correction_access) and data.engine.dialect.name == "sqlite":
        from backend.models import NoteORM, NoteRevisionORM, BrainChunkORM, AgentMutationReceipt, AgentMutationEvent, JournalEntry, JournalImportBatch, JournalImportRow, PortfolioDeleteReview, PortfolioOperationManifest, PortfolioEvidenceRepairContext, PortfolioCurrencyRepairManifest, PortfolioBaseCurrencyManifest, PortfolioFundedBaseChange, PortfolioOperationEffect, PortfolioCorrection, PortfolioCashRecovery
        from backend.shared.db import Base
        Base.metadata.create_all(data.engine, tables=[m.__table__ for m in (NoteORM, NoteRevisionORM, BrainChunkORM, AgentMutationReceipt, AgentMutationEvent, JournalEntry, JournalImportBatch, JournalImportRow, PortfolioDeleteReview, PortfolioOperationManifest, PortfolioEvidenceRepairContext, PortfolioCurrencyRepairManifest, PortfolioBaseCurrencyManifest, PortfolioFundedBaseChange, PortfolioOperationEffect, PortfolioCorrection, PortfolioCashRecovery, PortfolioHoldingORM, PortfolioTransactionORM)])
    import asyncio
    import socket
    import time
    from dataclasses import replace
    import httpx2
    import uvicorn
    from mcp import Client
    from mcp.client.auth import OAuthClientProvider
    from mcp.client.streamable_http import streamable_http_client
    from mcp.shared.auth import OAuthClientMetadata, OAuthClientInformationFull, AuthorizationCodeResult

    from backend.agent_tools.market import MarketResearch, ResolutionResult, QuoteResult, HistoryResult, TechnicalResult
    from backend.services.brain.note_search import NoteSearch, NoteSearchResult
    from backend.agent_tools.journal import JournalReads, JournalListResult, JournalGetResult
    from backend.agent_tools.journal_review import JournalReview, StatsResult
    calls, started, release = [], asyncio.Event(), asyncio.Event()
    async def resolve(self, query, market="", limit=10):
        calls.append(query)
        if query == "in-flight":
            started.set()
            await release.wait()
        return ResolutionResult(status="no_matches", query=query, checked_at=datetime.now(timezone.utc), issues=["synthetic-fixture-result"])
    async def quote(self, canonical_id):
        calls.append(canonical_id)
        if canonical_id == "fixture:BTC":
            return QuoteResult(status="available", canonical_id=canonical_id, price=123.45,
                price_unit="USD", source="coingecko", quote_time=datetime(2026,1,1,tzinfo=timezone.utc),
                quote_time_semantics="provider_update_time", retrieved_at=datetime.now(timezone.utc))
        return QuoteResult(status="not_found", canonical_id=canonical_id, retrieved_at=datetime.now(timezone.utc))
    async def history(self, canonical_id, lookback_calendar_days=90):
        calls.append((canonical_id, lookback_calendar_days))
        if canonical_id == "in-flight":
            started.set()
            await release.wait()
        return HistoryResult(status="not_found", canonical_id=canonical_id,
            lookback_calendar_days=lookback_calendar_days, retrieved_at=datetime.now(timezone.utc),
            issues=["synthetic-fixture-result"])
    async def technical(self, canonical_id, lookback_calendar_days=90):
        calls.append(("technical", canonical_id, lookback_calendar_days))
        if canonical_id == "in-flight":
            started.set()
            await release.wait()
        return TechnicalResult(status="not_found", canonical_id=canonical_id,
            lookback_calendar_days=lookback_calendar_days, retrieved_at=datetime.now(timezone.utc),
            issues=["synthetic-fixture-result"])
    async def note_search(self, owner_id, query, limit=6, min_score=0.6):
        assert owner_id == data.owner  # Grant owner, never a tool argument.
        assert min_score in (0.6, 0.8)
        calls.append(("notes", owner_id, query, limit))
        if query == "in-flight":
            started.set()
            await release.wait()
        return NoteSearchResult(status="no_matches", query=query, min_score=min_score, index_status="ready",
            checked_at=datetime.now(timezone.utc), issues=["synthetic-fixture-result"])
    async def journal_list(self, owner_id, filters=None, limit=20, before_id=None):
        assert owner_id == data.owner
        calls.append(("journal-list", owner_id, limit))
        if before_id == 2147483647:
            started.set(); await release.wait()
        return JournalListResult(status="empty", issues=["synthetic-fixture-result"])
    async def journal_get(self, owner_id, entry_id=None, resource_id=None):
        assert owner_id == data.owner
        calls.append(("journal-get", owner_id, entry_id))
        return JournalGetResult(status="not_found")
    from backend.agent_tools.reporting import PortfolioReports
    async def sdk_snapshot(symbol): return {"current_price":123,"currency":"USD","exchange":"SYNTH"}
    async def sdk_rate(*args): raise ValueError("Synthetic unavailable FX")
    report_init = PortfolioReports.__init__
    def initialize_report(self, sessions): report_init(self, sessions, snapshot=sdk_snapshot, resolve_rate=sdk_rate)
    monkeypatch.setattr(PortfolioReports, "__init__", initialize_report)
    monkeypatch.setattr(MarketResearch, "resolve", resolve)
    monkeypatch.setattr(MarketResearch, "quote", quote)
    monkeypatch.setattr(MarketResearch, "history", history)
    monkeypatch.setattr(MarketResearch, "technical", technical)
    monkeypatch.setattr(NoteSearch, "search", note_search)
    monkeypatch.setattr(JournalReads, "list", journal_list)
    monkeypatch.setattr(JournalReads, "get", journal_get)
    original_review = JournalReview.review
    async def review(self, kind, owner, filters, **controls):
        assert owner == data.owner
        if filters.symbol == "IN-FLIGHT":
            started.set(); await release.wait()
            return StatsResult(status="empty", filters=filters, issues=["synthetic-fixture-result"])
        return await original_review(self, kind, owner, filters, **controls)
    monkeypatch.setattr(JournalReview, "review", review)
    requested_scope = " ".join(["connection:read", *permissions])
    if permissions:
        # Host eligibility alone must not expand the owner's selected grant.
        data.store.set_client_scopes(client_id=data.client, scopes=["connection:read", "market:read", "market:history", "market:technical", "research:notes", "journal:read", "notes:write", "journal:write", "journal:delete", "portfolio:read", "portfolio:holdings", "portfolio:ledger", "portfolio:evidence", "portfolio:evidence:write", "portfolio:currency:write", "portfolio:base:write", "portfolio:base:funded:write", "portfolio:cash:evidence", "portfolio:cash:evidence:write", "portfolio:report", "portfolio:accounts:write", "portfolio:accounts:funded:create", "portfolio:accounts:delete", "portfolio:operations:write", "portfolio:operations:correct"])
    sock = socket.socket(); sock.bind(("127.0.0.1", 0))
    base = f"http://127.0.0.1:{sock.getsockname()[1]}"
    settings = replace(SETTINGS, issuer=base, resource=base + "/mcp", allow_loopback_http=True)
    app = make_app(data, settings)
    server = uvicorn.Server(uvicorn.Config(app, log_level="critical", access_log=False))
    task = asyncio.create_task(server.serve(sockets=[sock]))
    class Storage:
        tokens = None
        client = OAuthClientInformationFull(client_id=data.client, redirect_uris=[REDIRECT], scope=requested_scope, token_endpoint_auth_method="none")
        async def get_tokens(self): return self.tokens
        async def set_tokens(self, value): self.tokens = value
        async def get_client_info(self): return self.client
        async def set_client_info(self, value): self.client = value
    storage, callback = Storage(), None
    try:
        async with asyncio.timeout(10):
            while not server.started:
                if task.done(): await task
                await asyncio.sleep(.01)
        async with httpx2.AsyncClient(trust_env=False, timeout=10) as person:
            async def redirect_handler(url):
                nonlocal callback
                # Real browser-control-plane calls; never issue a grant directly.
                response = await person.get(url)
                assert response.status_code == 303
                request_id = parse_qs(urlparse(response.headers["location"]).query)["request"][0]
                headers = {"Authorization": "Bearer " + jwt(data), "Origin": base}
                view = await person.get(f"{base}/api/oauth/consent/{request_id}", headers=headers)
                assert view.status_code == 200
                result = await person.post(f"{base}/api/oauth/consent/{request_id}", headers=headers,
                    json={"decision": "approve", "name": "SDK client", "csrf_token": view.json()["csrf_token"], "scopes": requested_scope.split(), "portfolio_ids": [data.portfolio] if portfolio_access and not all_owned_profile else [], "all_portfolios": all_owned_profile})
                assert result.status_code == 200, result.text
                values = parse_qs(urlparse(result.json()["redirect_url"]).query)
                callback = AuthorizationCodeResult(code=values["code"][0], state=values["state"][0], iss=values["iss"][0])
            async def callback_handler(): return callback
            provider = OAuthClientProvider(server_url=settings.resource, storage=storage,
                client_metadata=OAuthClientMetadata(redirect_uris=[REDIRECT], scope=requested_scope, token_endpoint_auth_method="none"),
                redirect_handler=redirect_handler, callback_handler=callback_handler)
            async with httpx2.AsyncClient(auth=provider, trust_env=False, timeout=10) as http:
                async with Client(streamable_http_client(settings.resource, http_client=http), cache=None, read_timeout_seconds=10) as client:
                    discovered = (await client.list_tools()).tools
                    names = [t.name for t in discovered]
                    for tool in discovered:
                        if tool.name.startswith("portfolio_"):
                            assert tool.input_schema["additionalProperties"] is False
                    expected = ["connection_status", "instrument_resolve", "instrument_quote"] if market_access else ["connection_status"]
                    if correction_access:
                        expected += ["portfolio_operation_correction_review", "portfolio_operation_void"] + (["portfolio_operation_amend"] if operation_access else []) + ["portfolio_correction_operation_get"]
                    assert names == expected + (["instrument_history"] if history_access else []) + (["instrument_technical"] if technical_access else []) + (["research_search"] if note_access else []) + (["portfolio_list", "portfolio_get", "portfolio_primary_get"] if portfolio_access else []) + (["portfolio_holdings", "portfolio_holding_get"] if holding_access else []) + (["portfolio_transactions", "portfolio_transaction_get"] if ledger_access else []) + (["portfolio_funded_base_review", "portfolio_funded_base_set", "portfolio_funded_base_operation_get"] if funded_access else []) + (["portfolio_opening_cash_review"] if cash_access else []) + (["portfolio_opening_cash_recover", "portfolio_opening_cash_operation_get"] if cash_write else []) + (["portfolio_opening_evidence_get"] if evidence_access else []) + (["portfolio_opening_evidence_repair", "portfolio_opening_evidence_operation_get"] if repair_access else []) + (["portfolio_currency_repair_review", "portfolio_currency_repair", "portfolio_currency_operation_get"] if currency_access else []) + (["portfolio_base_currency_review", "portfolio_base_currency_set", "portfolio_base_currency_operation_get"] if base_access else []) + (["portfolio_report"] if report_access else []) + (["portfolio_create", "portfolio_update"] if account_write else []) + (["portfolio_create_funded"] if funded_create else []) + (["portfolio_account_operation_get"] if account_write or account_delete or funded_create else []) + (["portfolio_delete_review", "portfolio_delete"] if account_delete else []) + (["portfolio_operation_record", "portfolio_operation_get"] if operation_access else []) + (["journal_list", "journal_get", "journal_stats", "journal_calendar", "journal_pnl_curve", "journal_gaps"] if journal_access else []) + (["notes_external_status", "notes_upsert_external", "notes_operation_get"] if write_access else []) + (["journal_create", "journal_update", "journal_close", "journal_reopen"] if journal_write else []) + (["journal_delete"] if journal_delete else []) + (["journal_operation_get"] if journal_write or journal_delete else []) + (["journal_import_preview", "journal_import", "journal_import_get"] if journal_write else [])
                    portfolios = await client.call_tool("portfolio_list", {"limit": 1})
                    account = await client.call_tool("portfolio_get", {"portfolio_id": data.portfolio})
                    primary = await client.call_tool("portfolio_primary_get", {})
                    if portfolio_access:
                        assert not portfolios.is_error and portfolios.structured_content["accounts"][0]["id"] == data.portfolio
                        assert portfolios.structured_content["account_scope"] == ("all_owned_current_and_future" if all_owned_profile else "selected_owned")
                        assert not account.is_error and account.structured_content["account"]["revision"] == 1
                        assert not primary.is_error and primary.structured_content["account"]["id"] == data.portfolio
                        assert "opening_cash_origin" in account.structured_content["account"]
                        assert "opening_cash_origin" not in portfolios.structured_content["accounts"][0]
                        assert account.structured_content["account"]["opening_cash_origin"]==primary.structured_content["account"]["opening_cash_origin"]
                        if permissions == ("portfolio:read",):
                            assert account.structured_content["account"]["currency"]=="EUR"
                            assert account.structured_content["account"]["starting_cash"]==100
                            assert account.structured_content["account"]["opening_cash_origin"]["currency"]=="USD"
                            assert not (await client.call_tool("portfolio_get",{"portfolio_id":data.portfolio})).is_error

                        assert (await client.call_tool("portfolio_get", {"portfolio_id": data.foreign})).structured_content["status"] == "not_found"
                        assert (await client.call_tool("portfolio_list", {"limit": 21})).is_error
                        assert (await client.call_tool("portfolio_list", {"owner_id": data.other})).is_error
                        assert (await client.call_tool("portfolio_primary_get", {"portfolio_id": data.foreign})).is_error
                    else:
                        assert portfolios.is_error and account.is_error and primary.is_error
                    lot_page = await client.call_tool("portfolio_holdings", {"portfolio_id":data.portfolio,"limit":1})
                    lot_detail = await client.call_tool("portfolio_holding_get", {"portfolio_id":data.portfolio,"holding_id":holding_id})
                    if holding_access:
                        assert not lot_page.is_error and lot_page.structured_content["holdings"][0]["id"]==holding_id
                        assert not lot_detail.is_error and lot_detail.structured_content["holding"]["cost_basis_per_share"] is None
                        assert lot_detail.structured_content["holding"]["notes"]=="Synthetic SDK lot"
                        assert (await client.call_tool("portfolio_holdings", {"portfolio_id":data.foreign})).structured_content["status"]=="not_found"
                        assert (await client.call_tool("portfolio_holdings", {"portfolio_id":data.portfolio,"limit":21})).is_error
                        assert (await client.call_tool("portfolio_holdings", {"portfolio_id":data.portfolio,"owner_id":data.other})).is_error
                    else:
                        assert lot_page.is_error and lot_detail.is_error
                    tx_page = await client.call_tool("portfolio_transactions", {"portfolio_id":data.portfolio,"limit":1})
                    tx_detail = await client.call_tool("portfolio_transaction_get", {"portfolio_id":data.portfolio,"transaction_id":transaction_id})
                    if ledger_access:
                        assert not tx_page.is_error and tx_page.structured_content["transactions"][0]["id"]==transaction_id
                        assert not tx_detail.is_error and tx_detail.structured_content["transaction"]["price_semantics"]=="recorded_cash_amount"
                        assert tx_detail.structured_content["transaction"]["notes"]=="Synthetic SDK rationale" and not tx_detail.structured_content["operation_data_included"]
                        assert "must_not_appear" not in str(tx_detail)
                        assert (await client.call_tool("portfolio_transactions", {"portfolio_id":data.foreign})).structured_content["status"]=="not_found"
                        assert (await client.call_tool("portfolio_transactions", {"portfolio_id":data.portfolio,"limit":21})).is_error
                        assert (await client.call_tool("portfolio_transactions", {"portfolio_id":data.portfolio,"owner_id":data.other})).is_error
                    else:
                        assert tx_page.is_error and tx_detail.is_error
                    cash_review = await client.call_tool("portfolio_opening_cash_review", {"portfolio_id":data.portfolio})
                    if cash_access:
                        assert not cash_review.is_error, cash_review
                        assert cash_review.structured_content["status"]=="ready"
                        assert cash_review.structured_content["evidence_revision"]==0
                        assert cash_review.structured_content["evidence"] is None
                        assert not (await client.call_tool("portfolio_opening_cash_review", {"portfolio_id":data.portfolio.upper()})).is_error
                        if permissions == ("portfolio:read", "portfolio:cash:evidence"):
                            from datetime import date
                            from backend.models import PortfolioCashRecovery, BrainChunkORM
                            from backend.services.portfolio_cash_recovery import review_recovery, recover_opening_cash, RecoveryRequest
                            if data.engine.dialect.name=="sqlite":
                                for model in (PortfolioCashRecovery,BrainChunkORM):model.__table__.create(data.engine,checkfirst=True)
                            with data.sessions.begin() as db:
                                view=review_recovery(db,data.owner,data.portfolio)
                                recover_opening_cash(db,data.owner,data.portfolio,operation_id="sdk-cash-review",actor="synthetic-sdk",
                                    request=RecoveryRequest(expected_revision=0,source_fingerprint=view["source_fingerprint"],
                                        currency="EUR",boundary_date=date(2026,1,1),provenance="Synthetic reviewed statement",reason="Synthetic evidence"))
                            later=await client.call_tool("portfolio_opening_cash_review",{"portfolio_id":data.portfolio})
                            assert not later.is_error, later
                            assert later.structured_content["evidence_revision"]==1
                            assert later.structured_content["evidence"]["provenance"]=="Synthetic reviewed statement"
                            origin_read=await client.call_tool("portfolio_get",{"portfolio_id":data.portfolio})
                            assert not origin_read.is_error, origin_read
                            assert origin_read.structured_content["account"]["opening_cash_origin"]["origin_status"]=="recovered"
                            assert origin_read.structured_content["account"]["opening_cash_origin"]["evidence_revision"]==1
                            assert "Synthetic reviewed statement" not in str(origin_read)

                        assert (await client.call_tool("portfolio_opening_cash_review", {"portfolio_id":data.foreign})).structured_content["status"]=="not_found"
                        assert (await client.call_tool("portfolio_opening_cash_review", {"portfolio_id":data.portfolio,"owner_id":data.other})).is_error
                    else:assert cash_review.is_error
                    report = await client.call_tool("portfolio_report", {"portfolio_id":data.portfolio,"reporting_currency":"USD"})
                    if report_access:
                        assert not report.is_error, report
                        assert report.structured_content["status"] == "partial"
                        assert report.structured_content["reporting_currency"] == "USD"
                        assert report.structured_content["opening_cash"]["origin_status"] == "zero"
                        assert report.structured_content["opening_cash"]["native"] == {"amount":0,"currency":None}
                        assert report.structured_content["metrics"]["cost_basis"]["value"] is None
                        assert not report.structured_content["narratives_included"]
                        if permissions == ("portfolio:read", "portfolio:report"):
                            # Internal disposable fixture exercises new provenance
                            # through the actual closed SDK output schema. No remote
                            # recovery tool/scope is enabled by this implementation.
                            from datetime import date
                            from backend.models import PortfolioCashRecovery, BrainChunkORM
                            from backend.services.portfolio_cash_recovery import review_recovery, recover_opening_cash, RecoveryRequest
                            if data.engine.dialect.name=="sqlite":
                                for model in (PortfolioCashRecovery,BrainChunkORM):model.__table__.create(data.engine,checkfirst=True)
                            with data.sessions.begin() as db:
                                view=review_recovery(db,data.owner,data.portfolio)
                                recover_opening_cash(db,data.owner,data.portfolio,operation_id="sdk-origin",actor="synthetic-sdk",
                                    request=RecoveryRequest(expected_revision=0,source_fingerprint=view["source_fingerprint"],
                                        currency="EUR",boundary_date=date(2026,1,1),provenance="PRIVATE-SDK",reason="PRIVATE-REASON"))
                            repaired_report=await client.call_tool("portfolio_report",{"portfolio_id":data.portfolio,"reporting_currency":"USD"})
                            assert not repaired_report.is_error, repaired_report
                            opening=repaired_report.structured_content["opening_cash"]
                            assert opening["origin_status"]=="recovered" and opening["evidence_revision"]==1
                            assert opening["native"]=={"amount":0,"currency":"EUR"}
                            assert "PRIVATE-SDK" not in str(repaired_report) and "PRIVATE-REASON" not in str(repaired_report)
                        assert (await client.call_tool("portfolio_report", {"portfolio_id":data.foreign,"reporting_currency":"USD"})).structured_content["status"] == "not_found"
                        assert (await client.call_tool("portfolio_report", {"portfolio_id":data.portfolio})).is_error
                        assert (await client.call_tool("portfolio_report", {"portfolio_id":data.portfolio,"reporting_currency":"GBp"})).is_error
                        assert (await client.call_tool("portfolio_report", {"portfolio_id":data.portfolio,"reporting_currency":"USD","owner_id":data.other})).is_error
                    else: assert report.is_error
                    funded_args={"operation_id":"sdk-funded-create","name":"Synthetic SDK funded account","currency":"USD",
                        "starting_cash":100,"description":"Synthetic remote fixture only"}
                    funded_created=await client.call_tool("portfolio_create_funded",funded_args)
                    if funded_create:
                        if all_owned_profile:
                            assert not funded_created.is_error, funded_created
                            receipt=funded_created.structured_content["receipt"]
                            pinned=receipt["target_id"]
                            assert receipt["resource_revision"]==1 and receipt["tool"]=="portfolio_create_funded"
                            assert (await client.call_tool("portfolio_create_funded",funded_args)).structured_content["receipt"]["replayed"]
                            recovered_create=await client.call_tool("portfolio_account_operation_get",{"operation_id":"sdk-funded-create"})
                            assert not recovered_create.is_error and recovered_create.structured_content["receipt"]["target_id"]==pinned
                            actual=await client.call_tool("portfolio_get",{"portfolio_id":pinned})
                            assert actual.structured_content["account"]["starting_cash"]==100
                            assert actual.structured_content["account"]["opening_cash_origin"]["origin_status"]=="recorded"
                            assert actual.structured_content["account"]["opening_cash_origin"]["currency"]=="USD"
                            assert (await client.call_tool("portfolio_create_funded",{**funded_args,"starting_cash":0})).is_error
                            assert (await client.call_tool("portfolio_create_funded",{**funded_args,"owner_id":data.other})).is_error
                            if remote_funded_journey:
                                lots=await client.call_tool("portfolio_holdings",{"portfolio_id":pinned})
                                ledger=await client.call_tool("portfolio_transactions",{"portfolio_id":pinned})
                                assert lots.structured_content["holdings"]==[] and not lots.structured_content["has_more"]
                                assert ledger.structured_content["transactions"]==[] and not ledger.structured_content["has_more"]
                                view=(await client.call_tool("portfolio_funded_base_review",{"portfolio_id":pinned})).structured_content
                                args={"operation_id":"sdk-journey-eur","portfolio_id":pinned,"expected_revision":view["settings_revision"],
                                    "source_fingerprint":view["source_fingerprint"],"currency":"EUR","reason":"Synthetic remote base test","intent":"reporting_base_setting_only"}
                                eur=await client.call_tool("portfolio_funded_base_set",args)
                                assert not eur.is_error, eur
                                assert eur.structured_content["receipt"]["resource_revision"]==2
                                assert (await client.call_tool("portfolio_funded_base_set",args)).structured_content["receipt"]["replayed"]
                                stale=await client.call_tool("portfolio_funded_base_set",{**args,"operation_id":"sdk-journey-stale"})
                                assert stale.is_error and "resource_revision_conflict" in str(stale)
                                for operation,currency,result_code,revision in [("noop","EUR","unchanged",2),("restore","USD","updated",3)]:
                                    current=(await client.call_tool("portfolio_funded_base_review",{"portfolio_id":pinned})).structured_content
                                    change=await client.call_tool("portfolio_funded_base_set",{**args,"operation_id":"sdk-journey-"+operation,
                                        "expected_revision":current["settings_revision"],"source_fingerprint":current["source_fingerprint"],"currency":currency})
                                    assert not change.is_error, change
                                    assert change.structured_content["receipt"]["result_code"]==result_code
                                    assert change.structured_content["receipt"]["resource_revision"]==revision
                                original=await client.call_tool("portfolio_funded_base_operation_get",{"operation_id":"sdk-journey-eur"})
                                assert original.structured_content["change"]==eur.structured_content["change"]
                                final=(await client.call_tool("portfolio_get",{"portfolio_id":pinned})).structured_content["account"]
                                assert final["currency"]=="USD" and final["starting_cash"]==100 and final["revision"]==3
                                assert final["opening_cash_origin"]==actual.structured_content["account"]["opening_cash_origin"]
                        else:assert funded_created.is_error  # NEW creation cannot expand selected consent.
                    else:assert funded_created.is_error
                    create_args = {"operation_id":"sdk-account-create","account":{"name":"Synthetic SDK account","currency":"USD"}}
                    created = await client.call_tool("portfolio_create", create_args)
                    change_args = {"operation_id":"sdk-account-edit","portfolio_id":data.portfolio,"expected_revision":1,"changes":{"description":"Synthetic reviewed account mandate"}}
                    changed = await client.call_tool("portfolio_update", change_args)
                    recovered = await client.call_tool("portfolio_account_operation_get", {"operation_id":"sdk-account-edit"})
                    if account_write:
                        assert not changed.is_error, changed
                        assert changed.structured_content["receipt"]["resource_revision"] == 2
                        assert not recovered.is_error and recovered.structured_content["receipt"]["replayed"]
                        replay = await client.call_tool("portfolio_update", change_args)
                        assert replay.structured_content["receipt"]["replayed"]
                        assert not replay.structured_content["indexing_requested"]
                        stale = await client.call_tool("portfolio_update", {**change_args,"operation_id":"sdk-account-stale"})
                        assert stale.is_error and "resource_revision_conflict" in str(stale)
                        if len(permissions)<=2:
                            assert not created.is_error and created.structured_content["receipt"]["resource_revision"]==1
                            target=created.structured_content["receipt"]["target_id"]
                            settings_read=await client.call_tool("portfolio_get", {"portfolio_id":target})
                            assert settings_read.structured_content["account"]["starting_cash"]==0
                            assert (await client.call_tool("portfolio_create", create_args)).structured_content["receipt"]["replayed"]
                            with data.sessions() as db:
                                source=db.get(PortfolioORM,target)
                                assert source.opening_cash_recorded_amount==0 and source.opening_cash_recorded_currency=="USD"
                                assert source.opening_cash_recorded_at==source.created_at
                            assert not any(key.startswith("opening_cash_recorded_") for key in settings_read.structured_content["account"])
                        else: assert created.is_error  # Selected account cannot create/expand itself.
                        assert (await client.call_tool("portfolio_update", {**change_args,"operation_id":"sdk-currency","changes":{"currency":"EUR"}})).is_error
                        assert (await client.call_tool("portfolio_create", {**create_args,"owner_id":data.other})).is_error
                        assert (await client.call_tool("portfolio_create", {**create_args,"account":{**create_args["account"],"starting_cash":1}})).is_error
                    else:
                        assert created.is_error and changed.is_error
                        assert recovered.is_error if not (account_delete or funded_create) else recovered.structured_content["status"]=="not_found"
                    for source_kind in ("holding","transaction"):
                        if currency_access:
                            with data.sessions.begin() as db:
                                if source_kind=="holding": row=PortfolioHoldingORM(portfolio_id=data.portfolio,symbol="SYNTH-UNIT",shares=1,cost_basis_per_share=0)
                                else: row=PortfolioTransactionORM(portfolio_id=data.portfolio,symbol="CASH",type="deposit",shares=0,price=100,currency=None,fees=2,date="2026-01-02")
                                db.add(row);db.flush();currency_source=row.id
                        else:currency_source=str(uuid4())
                        currency_review=await client.call_tool("portfolio_currency_repair_review",{"portfolio_id":data.portfolio,"source_kind":source_kind,"source_id":currency_source})
                        if currency_access:
                            assert not currency_review.is_error and currency_review.structured_content["status"]=="ready", currency_review
                            assert currency_review.structured_content["recorded_currency"] is None
                            args={"operation_id":"sdk-currency-"+source_kind,"portfolio_id":data.portfolio,"source_kind":source_kind,"source_id":currency_source,
                                "source_fingerprint":currency_review.structured_content["source_fingerprint"],"changes":{"currency":"EUR"} if source_kind=="holding" else {"fees_currency":"GBP"},"reason":"Synthetic reviewed unit correction"}
                            applied=await client.call_tool("portfolio_currency_repair",args)
                            assert not applied.is_error and applied.structured_content["receipt"]["resource_revision"]==1, applied
                            assert applied.structured_content["repair"]["before_currency"] is None
                            assert (await client.call_tool("portfolio_currency_repair",args)).structured_content["receipt"]["replayed"]
                            stale=await client.call_tool("portfolio_currency_repair",{**args,"operation_id":"sdk-stale-currency-"+source_kind})
                            assert stale.is_error and "currency_repair_source_changed" in str(stale)
                            with data.sessions.begin() as db:db.delete(db.get(PortfolioHoldingORM if source_kind=="holding" else PortfolioTransactionORM,currency_source))
                            recovered=await client.call_tool("portfolio_currency_operation_get",{"operation_id":args["operation_id"]})
                            assert recovered.structured_content["status"]=="found"
                            assert (await client.call_tool("portfolio_currency_repair",args)).structured_content["receipt"]["replayed"]
                        else:
                            assert currency_review.is_error
                            assert (await client.call_tool("portfolio_currency_operation_get",{"operation_id":"unknown-currency"})).is_error
                    funded_review=await client.call_tool("portfolio_funded_base_review",{"portfolio_id":data.portfolio})
                    if funded_access:
                        assert not funded_review.is_error, funded_review
                        if permissions == ("portfolio:read", "portfolio:base:funded:write"):
                            view=funded_review.structured_content
                            assert view["status"]=="ready" and view["origin"]["origin_currency"]=="USD"
                            args={"operation_id":"sdk-funded-base","portfolio_id":data.portfolio,
                                "expected_revision":view["settings_revision"],"source_fingerprint":view["source_fingerprint"],
                                "currency":"EUR","reason":"Synthetic funded-base setting","intent":"reporting_base_setting_only"}
                            changed=await client.call_tool("portfolio_funded_base_set",args)
                            assert not changed.is_error, changed
                            assert changed.structured_content["receipt"]["resource_revision"]==view["settings_revision"]+1
                            assert changed.structured_content["change"]["origin"]==view["origin"]
                            assert (await client.call_tool("portfolio_funded_base_set",args)).structured_content["receipt"]["replayed"]
                            stale=await client.call_tool("portfolio_funded_base_set",{**args,"operation_id":"sdk-funded-stale"})
                            assert stale.is_error and "resource_revision_conflict" in str(stale)
                            assert (await client.call_tool("portfolio_funded_base_operation_get",{"operation_id":"sdk-funded-base"})).structured_content["change"]==changed.structured_content["change"]
                            assert (await client.call_tool("portfolio_funded_base_review",{"portfolio_id":data.foreign})).structured_content["status"]=="not_found"
                            assert (await client.call_tool("portfolio_funded_base_set",{**args,"operation_id":"bad-intent","intent":"convert_money"})).is_error
                            assert (await client.call_tool("portfolio_funded_base_set",{**args,"owner_id":data.owner})).is_error
                        else:
                            assert funded_review.structured_content["status"]=="unavailable"  # zero opening in the full profile
                    else:
                        assert funded_review.is_error
                        assert (await client.call_tool("portfolio_funded_base_set",{"operation_id":"denied"})).is_error
                        assert (await client.call_tool("portfolio_funded_base_operation_get",{"operation_id":"unknown"})).is_error
                    base_review=await client.call_tool("portfolio_base_currency_review",{"portfolio_id":data.portfolio})
                    if base_access:
                        assert not base_review.is_error and base_review.structured_content["status"]=="ready", base_review
                        revision=base_review.structured_content["settings_revision"]
                        args={"operation_id":"sdk-base-set","portfolio_id":data.portfolio,"expected_revision":revision,"currency":"EUR","reason":"Synthetic reviewed base setting"}
                        changed_base=await client.call_tool("portfolio_base_currency_set",args)
                        assert not changed_base.is_error, changed_base
                        original_base_receipt=changed_base.structured_content["receipt"]
                        assert original_base_receipt["resource_revision"]==revision+1
                        assert changed_base.structured_content["change"]["before_currency"]=="USD"
                        assert (await client.call_tool("portfolio_base_currency_set",args)).structured_content["receipt"]["replayed"]
                        assert (await client.call_tool("portfolio_base_currency_operation_get",{"operation_id":"sdk-base-set"})).structured_content["change"]["after_currency"]=="EUR"
                        stale_base=await client.call_tool("portfolio_base_currency_set",{**args,"operation_id":"sdk-base-stale"})
                        assert stale_base.is_error and "resource_revision_conflict" in str(stale_base)
                        assert (await client.call_tool("portfolio_base_currency_set",{**args,"operation_id":"sdk-bad-base","expected_revision":revision+1,"currency":"GBp"})).is_error
                        assert (await client.call_tool("portfolio_base_currency_review",{"portfolio_id":data.foreign})).structured_content["status"]=="not_found"
                    else:
                        assert base_review.is_error
                        assert (await client.call_tool("portfolio_base_currency_operation_get",{"operation_id":"sdk-base-set"})).is_error
                    if evidence_access:
                        if data.engine.dialect.name == "sqlite": PortfolioTransactionORM.__table__.create(data.engine,checkfirst=True)
                        with data.sessions.begin() as db:
                            evidence_row=PortfolioTransactionORM(portfolio_id=data.portfolio,symbol="SYNTH-OPEN",type="opening",shares=.5,
                                price=None,currency=None,date="2026-01-02",operation_data={"opening":{"basis_status":"unknown","provenance":"Synthetic SDK evidence"}})
                            db.add(evidence_row);db.flush();evidence_id=evidence_row.id
                    else: evidence_id=str(uuid4())
                    evidence_result=await client.call_tool("portfolio_opening_evidence_get",{"portfolio_id":data.portfolio,"transaction_id":evidence_id})
                    if evidence_access:
                        assert not evidence_result.is_error, evidence_result
                        assert evidence_result.structured_content["status"]=="available"
                        source=evidence_result.structured_content["evidence"]
                        assert source["price"] is None and source["currency"] is None and source["evidence_revision"]==0
                        assert source["opening"]["provenance"]=="Synthetic SDK evidence"
                        assert (await client.call_tool("portfolio_opening_evidence_get",{"portfolio_id":data.portfolio,"transaction_id":evidence_id,"owner_id":data.other})).is_error
                        repair_args={"operation_id":"sdk-evidence-repair","portfolio_id":data.portfolio,"transaction_id":evidence_id,"expected_revision":0,
                            "changes":{"unit_price":0,"currency":"EUR","opening":{"basis_status":"known","acquisition_date":"2026-01-01","provenance":"Synthetic SDK recovered evidence"},"reason":"Synthetic reviewed repair"}}
                        repaired=await client.call_tool("portfolio_opening_evidence_repair",repair_args)
                        if repair_access:
                            assert not repaired.is_error, repaired
                            receipt=repaired.structured_content["receipt"]
                            assert receipt["resource_revision"]==1 and receipt["target_id"]==evidence_id and not receipt["replayed"]
                            replayed=await client.call_tool("portfolio_opening_evidence_repair",repair_args)
                            assert replayed.structured_content["receipt"]=={**receipt,"replayed":True}
                            stale=await client.call_tool("portfolio_opening_evidence_repair",{**repair_args,"operation_id":"sdk-evidence-stale"})
                            assert stale.is_error and "resource_revision_conflict" in str(stale)
                            now=await client.call_tool("portfolio_opening_evidence_get",{"portfolio_id":data.portfolio,"transaction_id":evidence_id})
                            assert now.structured_content["evidence"]["price"]==0 and now.structured_content["evidence"]["currency"]=="EUR"
                            assert now.structured_content["history_count"]==1
                        else: assert repaired.is_error
                        with data.sessions.begin() as db: db.delete(db.get(PortfolioTransactionORM,evidence_id))
                        recovered_repair=await client.call_tool("portfolio_opening_evidence_operation_get",{"operation_id":"sdk-evidence-repair"})
                        if repair_access:
                            assert recovered_repair.structured_content["receipt"]["resource_revision"]==1
                            assert (await client.call_tool("portfolio_opening_evidence_repair",repair_args)).structured_content["receipt"]["replayed"]
                            with data.sessions() as db: assert db.get(PortfolioTransactionORM,evidence_id) is None
                        else: assert recovered_repair.is_error
                    else: assert evidence_result.is_error
                    operation_args={"operation_id":"sdk-financial-record","portfolio_id":data.portfolio,"operation":{"type":"deposit","amount":10,"currency":"USD","date":"2026-01-02"}}
                    recorded=await client.call_tool("portfolio_operation_record",operation_args)
                    recovered_operation=await client.call_tool("portfolio_operation_get",{"operation_id":"sdk-financial-record"})
                    if operation_access:
                        assert not recorded.is_error, recorded
                        assert recorded.structured_content["receipt"]["resource_revision"]==1
                        assert recorded.structured_content["operation"]["portfolio_id"]==data.portfolio
                        assert recorded.structured_content["operation"]["type"]=="deposit"
                        assert not recovered_operation.is_error and recovered_operation.structured_content["receipt"]["replayed"]
                        assert (await client.call_tool("portfolio_operation_record",operation_args)).structured_content["receipt"]["replayed"]
                        assert (await client.call_tool("portfolio_operation_record",{**operation_args,"owner_id":data.other})).is_error
                        assert (await client.call_tool("portfolio_operation_record",{**operation_args,"operation":{**operation_args["operation"],"amount":11}})).is_error
                        assert (await client.call_tool("portfolio_operation_get",{"operation_id":"absent-financial"})).structured_content["status"]=="not_found"
                        operation_tool=next(tool for tool in discovered if tool.name=="portfolio_operation_record")
                        definitions=operation_tool.input_schema["$defs"]
                        for field in (definitions["OperationInput"]["properties"]["currency"],
                                      definitions["OperationInput"]["properties"]["fees_currency"],
                                      definitions["OpeningEvidence"]["properties"]["contribution_currency"]):
                            assert None in field["enum"] and "anyOf" not in field
                        opening_args={"operation_id":"sdk-unknown-opening","portfolio_id":data.portfolio,
                            "operation":{"type":"opening","symbol":"SYNTH-UNKNOWN","quantity":1,
                                "unit_price":None,"currency":None,"fees_currency":None,"date":"2026-01-02",
                                "opening":{"basis_status":"unknown","provenance":"Synthetic SDK opening","contribution_currency":None}}}
                        opened=await client.call_tool("portfolio_operation_record",opening_args)
                        assert not opened.is_error, opened
                        original=opened.structured_content["receipt"]
                        assert original["result_code"]=="created" and not original["replayed"]
                        replayed=await client.call_tool("portfolio_operation_record",opening_args)
                        assert replayed.structured_content["receipt"]=={**original,"replayed":True}
                        with data.sessions() as db:
                            tx=db.get(PortfolioTransactionORM,original["target_id"])
                            assert tx.type=="opening" and tx.price is None and tx.currency is None
                            lot=db.query(PortfolioHoldingORM).filter_by(portfolio_id=data.portfolio,symbol="SYNTH-UNKNOWN").one()
                            assert lot.shares==1 and lot.cost_basis_per_share is None and lot.cost_basis_currency is None
                    else:assert recorded.is_error and recovered_operation.is_error
                    if correction_access:
                        if not operation_access:
                            from backend.services.portfolio_operations import PortfolioTransactionCreateRequest, record_operation
                            with data.sessions.begin() as db:
                                sdk_correction_tid = record_operation(db, data.owner, data.portfolio,
                                    PortfolioTransactionCreateRequest(operation_id=uuid4(), type="buy", symbol="SYNTH-CORRECT",
                                        shares=2, price=100, currency="USD", fees=1, fees_currency="USD", date="2026-01-02")).id
                        if operation_access:
                            recorded_target = await client.call_tool("portfolio_operation_record", {"operation_id":"sdk-correction-source",
                                "portfolio_id":data.portfolio,"operation":{"type":"buy","symbol":"SYNTH-CORRECT-LATEST",
                                    "quantity":2,"unit_price":100,"currency":"USD","date":"2026-01-02"}})
                            assert not recorded_target.is_error, recorded_target
                            sdk_correction_tid = recorded_target.structured_content["operation"]["transaction_id"]
                        target = {"portfolio_id":data.portfolio,"transaction_id":sdk_correction_tid}
                        correction_review = await client.call_tool("portfolio_operation_correction_review",target)
                        assert not correction_review.is_error and correction_review.structured_content["status"]=="ready", correction_review
                        v=correction_review.structured_content
                        args={**target,"operation_id":"sdk-correct","effect_version":v["effect_version"],
                            "source_fingerprint":v["source_fingerprint"],"reason":"Synthetic reviewed correction",
                            "intent":"amend_recorded_mistake" if operation_access else "void_recorded_mistake"}
                        tool="portfolio_operation_amend" if operation_access else "portfolio_operation_void"
                        if operation_access:
                            from backend.tests.test_mcp_corrections import external_replacement
                            args["replacement"]=external_replacement("opening")
                            definition=next(t for t in discovered if t.name==tool).input_schema
                            assert None in definition["$defs"]["CorrectionReplacement"]["properties"]["currency"]["enum"]
                        changed=await client.call_tool(tool,args)
                        assert not changed.is_error and changed.structured_content["receipt"]["persistence"]=="committed", changed
                        assert changed.structured_content["correction"]["original_transaction_id"]==sdk_correction_tid
                        assert changed.structured_content["receipt"]["target_id"] not in {data.portfolio,sdk_correction_tid}
                        assert (await client.call_tool(tool,args)).structured_content["receipt"]["replayed"]
                        lookup=await client.call_tool("portfolio_correction_operation_get",{"operation_id":"sdk-correct"})
                        assert not lookup.is_error and lookup.structured_content["correction"]==changed.structured_content["correction"]
                        assert (await client.call_tool("portfolio_operation_correction_review",target)).structured_content["status"]=="not_found"
                        assert (await client.call_tool(tool,{**args,"owner_id":data.other})).is_error
                        if operation_access:
                            rid=changed.structured_content["correction"]["replacement_transaction_id"]
                            replacement_target={"portfolio_id":data.portfolio,"transaction_id":rid}
                            bad={**replacement_target,"operation_id":"sdk-stale-correct","effect_version":1,
                                "source_fingerprint":"0"*64,"reason":"Synthetic stale probe","intent":"void_recorded_mistake"}
                            assert (await client.call_tool("portfolio_operation_void",bad)).is_error
                            assert (await client.call_tool("portfolio_correction_operation_get",{"operation_id":"sdk-stale-correct"})).structured_content["status"]=="not_found"
                            fresh=(await client.call_tool("portfolio_operation_correction_review",replacement_target)).structured_content
                            cleaned=await client.call_tool("portfolio_operation_void",{**bad,"operation_id":"sdk-void-replacement",
                                "effect_version":fresh["effect_version"],"source_fingerprint":fresh["source_fingerprint"]})
                            assert not cleaned.is_error, cleaned
                            original=await client.call_tool("portfolio_operation_get",{"operation_id":"sdk-correction-source"})
                            assert original.structured_content["operation"]["transaction_id"]==sdk_correction_tid
                        else:
                            assert (await client.call_tool("portfolio_operation_amend",args)).is_error
                    else:
                        assert (await client.call_tool("portfolio_operation_correction_review",{"portfolio_id":data.portfolio,"transaction_id":transaction_id})).is_error
                        assert (await client.call_tool("portfolio_correction_operation_get",{"operation_id":"unknown"})).is_error
                    review = await client.call_tool("portfolio_delete_review", {"portfolio_id":data.portfolio})
                    if account_delete:
                        assert not review.is_error and review.structured_content["status"]=="ready", review
                        assert review.structured_content["holdings_count"]==(2 if operation_access else 1) and review.structured_content["transactions_count"]==(3 if operation_access else 1)
                        assert not review.structured_content["source_bodies_included"]
                        assert (await client.call_tool("portfolio_delete_review", {"portfolio_id":data.foreign})).structured_content["status"]=="not_found"
                        delete_args={"operation_id":"sdk-account-delete","portfolio_id":data.portfolio,"review_id":review.structured_content["review_id"]}
                        deleted=await client.call_tool("portfolio_delete",delete_args)
                        assert not deleted.is_error and deleted.structured_content["receipt"]["result_code"]=="deleted", deleted
                        assert (await client.call_tool("portfolio_delete",delete_args)).structured_content["receipt"]["replayed"]
                        assert (await client.call_tool("portfolio_account_operation_get",{"operation_id":"sdk-account-delete"})).structured_content["status"]=="found"
                        assert (await client.call_tool("portfolio_get",{"portfolio_id":data.portfolio})).structured_content["status"]=="not_found"
                        if operation_access:
                            assert (await client.call_tool("portfolio_operation_get",{"operation_id":"sdk-financial-record"})).structured_content["status"]=="found"
                            assert (await client.call_tool("portfolio_operation_record",operation_args)).structured_content["receipt"]["replayed"]
                    else:
                        assert review.is_error
                        assert (await client.call_tool("portfolio_delete",{"operation_id":"denied-delete","portfolio_id":data.portfolio,"review_id":str(uuid4())})).is_error
                    identity = {"source": "youtube", "external_id": "synthetic-sdk-item"}
                    state = await client.call_tool("notes_external_status", {"identity": identity})
                    if write_access:
                        assert state.structured_content["revision"] == 0
                        arguments = {"operation_id": "sdk-synthetic-create", "note": {**identity, "body": "Synthetic SDK evidence", "expected_revision": 0}, "index": False}
                        saved = await client.call_tool("notes_upsert_external", arguments)
                        assert not saved.is_error, saved
                        assert saved.structured_content["receipt"]["resource_revision"] == 1
                        replay = await client.call_tool("notes_upsert_external", arguments)
                        assert replay.structured_content["receipt"]["replayed"] is True
                        recovered = await client.call_tool("notes_operation_get", {"operation_id": "sdk-synthetic-create"})
                        assert recovered.structured_content["status"] == "found"
                        forbidden = await client.call_tool("notes_upsert_external", {**arguments, "note": {**arguments["note"], "context": "holding"}})
                        assert forbidden.is_error
                    else:
                        assert state.is_error
                        assert (await client.call_tool("notes_upsert_external", {})).is_error
                        assert (await client.call_tool("notes_operation_get", {"operation_id": "unknown"})).is_error
                    if journal_write:
                        journal_arguments = {"operation_id":"sdk-journal-create", "entry":{"symbol":"SYNTH","direction":"LONG","entry_date":"2026-01-01T10:00:00Z","entry_price":100,"quantity":.125,"fees":.01,"monetary_currency":"USD","notes":"Synthetic SDK journal"}}
                        saved_journal = await client.call_tool("journal_create", journal_arguments)
                        assert not saved_journal.is_error, saved_journal
                        journal_receipt = saved_journal.structured_content["receipt"]
                        assert journal_receipt["tool"] == "journal_create" and journal_receipt["record_id"] > 0
                        retry_journal = await client.call_tool("journal_create", journal_arguments)
                        assert retry_journal.structured_content["receipt"]["replayed"] is True
                        resource = journal_receipt["target_id"]
                        resource_read = await client.call_tool("journal_get", {"resource_id":resource})
                        assert not resource_read.is_error, resource_read
                        change = await client.call_tool("journal_update", {"operation_id":"sdk-journal-edit","resource_id":resource,"expected_revision":1,"changes":{"notes":"Synthetic reviewed SDK journal"}})
                        assert not change.is_error, change
                        closed_journal = await client.call_tool("journal_close", {"operation_id":"sdk-journal-close","resource_id":resource,"expected_revision":2,"exit":{"exit_price":110,"exit_date":"2026-01-02T10:00:00Z"}})
                        assert not closed_journal.is_error, closed_journal
                        reopened_journal = await client.call_tool("journal_reopen", {"operation_id":"sdk-journal-reopen","resource_id":resource,"expected_revision":3})
                        assert not reopened_journal.is_error, reopened_journal
                        assert reopened_journal.structured_content["receipt"]["resource_revision"] == 4
                    elif journal_delete:
                        from backend.services.journal_writes import JournalEntryCreate, create_entry
                        with data.sessions.begin() as db:
                            row = create_entry(db,data.owner,JournalEntryCreate(symbol="SYNTH",direction="LONG",entry_date=datetime(2026,1,1),entry_price=100,quantity=1))
                            resource = row.resource_id
                    else:
                        for name in ("journal_create","journal_update","journal_close","journal_reopen","journal_delete","journal_operation_get"):
                            assert (await client.call_tool(name, {})).is_error
                    if journal_write or journal_delete:
                        delete_arguments = {"operation_id":"sdk-journal-delete","resource_id":resource,"expected_revision":4 if journal_write else 1}
                        deleted_journal = await client.call_tool("journal_delete",delete_arguments)
                        if journal_delete:
                            assert not deleted_journal.is_error, deleted_journal
                            assert deleted_journal.structured_content["receipt"]["result_code"] == "deleted"
                            delete_retry = await client.call_tool("journal_delete",delete_arguments)
                            assert delete_retry.structured_content["receipt"]["replayed"] is True
                            found_journal = await client.call_tool("journal_operation_get",{"operation_id":"sdk-journal-delete"})
                            assert found_journal.structured_content["status"] == "found"
                        else:
                            assert deleted_journal.is_error
                            found_journal = await client.call_tool("journal_operation_get",{"operation_id":"sdk-journal-create"})
                            assert found_journal.structured_content["receipt"]["resource_revision"] == 1
                        if not journal_write:
                            assert (await client.call_tool("journal_create", {})).is_error
                    import_csv = "row_key,symbol,direction,entry_date,entry_price,quantity,monetary_currency\na,SYNTH,LONG,2024-01-01T10:00:00Z,100,0.125,USD\nb,SYNTH,LONG,2024-01-02T10:00:00Z,110,0.25,EUR\n"
                    previewed = await client.call_tool("journal_import_preview",{"csv_text":import_csv})
                    import_args = {"operation_id":"sdk-journal-import","csv_text":import_csv}
                    imported = await client.call_tool("journal_import",import_args)
                    import_lookup = await client.call_tool("journal_import_get",{"operation_id":"sdk-journal-import"})
                    if journal_write:
                        assert not previewed.is_error and previewed.structured_content["status"] == "valid"
                        assert not imported.is_error, imported
                        batch = imported.structured_content
                        assert batch["row_count"] == 2 and batch["receipt"]["tool"] == "journal_import"
                        assert batch["receipt"]["record_id"] is None and batch["receipt"]["resource_revision"] == 1
                        assert batch["indexing"]["status"] == "not_observed"
                        repeated = await client.call_tool("journal_import",import_args)
                        assert repeated.structured_content["receipt"]["replayed"] is True
                        assert repeated.structured_content["rows"] == batch["rows"]
                        assert not import_lookup.is_error and import_lookup.structured_content["result"]["rows"] == batch["rows"]
                        invalid_csv = import_csv.replace("0.125","PRIVATE_SYNTHETIC_IMPORT_BAD")
                        invalid_import = await client.call_tool("journal_import",{"operation_id":"sdk-import-invalid","csv_text":invalid_csv})
                        assert invalid_import.is_error and "PRIVATE_SYNTHETIC_IMPORT_BAD" not in str(invalid_import)
                        missing_import = await client.call_tool("journal_import_get",{"operation_id":"sdk-import-invalid"})
                        assert missing_import.structured_content["status"] == "not_found"
                    else:
                        assert previewed.is_error and imported.is_error and import_lookup.is_error
                    before_journal = len(calls)
                    journal_page = await client.call_tool("journal_list", {"limit": 10})
                    journal_entry = await client.call_tool("journal_get", {"entry_id": 1})
                    if journal_access:
                        assert journal_page.structured_content["status"] == "empty"
                        assert journal_entry.structured_content["status"] == "not_found"
                        assert calls[-1] == ("journal-get", data.owner, 1)
                        invalid_journal = await client.call_tool("journal_list", {"limit": 51})
                        spoofed_owner = await client.call_tool("journal_list", {"filters": {"user_id": data.other}})
                        assert invalid_journal.is_error and spoofed_owner.is_error and len(calls) == before_journal + 2
                    else:
                        assert journal_page.is_error and journal_entry.is_error and len(calls) == before_journal
                    review_filters = {"start_date":"2025-01-01", "end_date":"2025-01-31"}
                    if journal_access:
                        from backend.models.journal import JournalEntry
                        with data.sessions.begin() as db:
                            for unit,pnl in [("USD",2),("EUR",3),(None,99)]:
                                db.add(JournalEntry(user_id=data.owner,symbol="SYNTH",direction="LONG",
                                    entry_date=datetime(2025,1,1),entry_price=100,quantity=.125,fees=.01,
                                    exit_date=datetime(2025,1,2),exit_price=110,pnl=pnl,pnl_pct=None,
                                    monetary_currency=unit,notes="Synthetic SDK review",tags=[]))
                    for tool in ["journal_stats","journal_calendar","journal_pnl_curve","journal_gaps"]:
                        reviewed = await client.call_tool(tool,{"filters":review_filters})
                        if journal_access:
                            assert not reviewed.is_error, reviewed
                            result = reviewed.structured_content
                            assert result["status"] == "partial" and result["matched_entries"] == 3
                            assert result["generated_answer"] is False
                            if tool == "journal_stats":
                                assert {u["monetary_currency"]:u["total_pnl"] for u in result["units"]} == {"EUR":3,"USD":2,None:None}
                            if tool == "journal_pnl_curve":
                                assert next(u for u in result["units"] if u["monetary_currency"] is None)["points"] == []
                            if tool == "journal_gaps":
                                assert result["entries_needing_review"] == 3
                        else:
                            assert reviewed.is_error
                    if journal_access:
                        assert (await client.call_tool("journal_stats",{"filters":{**review_filters,"owner_id":data.other}})).is_error
                        assert (await client.call_tool("journal_stats",{"filters":{**review_filters,"end_date":"2027-01-01"}})).is_error
                        assert (await client.call_tool("journal_gaps",{"filters":review_filters,"stale_after_days":True})).is_error
                    before_notes = len(calls)
                    notes_result = await client.call_tool("research_search", {"query": "synthetic question", "limit": 4})
                    if note_access:
                        assert notes_result.structured_content["generated_answer"] is False
                        assert notes_result.structured_content["min_score"] == 0.6
                        adjusted = await client.call_tool("research_search", {"query": "synthetic question", "limit": 4, "min_score": 0.8})
                        assert adjusted.structured_content["min_score"] == 0.8
                        assert calls[-1] == ("notes", data.owner, "synthetic question", 4)
                        invalid_notes = await client.call_tool("research_search", {"query": "x"*1001})
                        assert invalid_notes.is_error and len(calls) == before_notes + 2
                        invalid_score = await client.call_tool("research_search", {"query": "synthetic question", "min_score": True})
                        assert invalid_score.is_error and len(calls) == before_notes + 2
                    else:
                        assert notes_result.is_error and len(calls) == before_notes
                    before_technical = len(calls)
                    technical_result = await client.call_tool("instrument_technical", {"canonical_id": "fixture:Apple", "lookback_calendar_days": 90})
                    if technical_access:
                        assert technical_result.structured_content["status"] == "not_found"
                        assert calls[-1] == ("technical", "fixture:Apple", 90)
                        invalid_technical = await client.call_tool("instrument_technical", {"canonical_id": "fixture:Apple", "lookback_calendar_days": True})
                        assert invalid_technical.is_error and len(calls) == before_technical + 1
                    else:
                        assert technical_result.is_error and len(calls) == before_technical
                    before_history = len(calls)
                    historical = await client.call_tool("instrument_history", {"canonical_id": "fixture:Apple", "lookback_calendar_days": 30})
                    if history_access:
                        assert historical.structured_content["status"] == "not_found"
                        assert calls[-1] == ("fixture:Apple", 30)
                        invalid_history = await client.call_tool("instrument_history", {"canonical_id": "fixture:Apple", "lookback_calendar_days": 182})
                        assert invalid_history.is_error and len(calls) == before_history + 1
                    else:
                        assert historical.is_error and len(calls) == before_history
                    before_market = len(calls)
                    search = await client.call_tool("instrument_resolve", {"query": "Apple"})
                    quoted = await client.call_tool("instrument_quote", {"canonical_id": "fixture:Apple"})
                    if market_access:
                        assert search.structured_content["status"] == "no_matches"
                        assert quoted.structured_content["status"] == "not_found"
                        crypto_quote = await client.call_tool("instrument_quote", {"canonical_id":"fixture:BTC"})
                        assert not crypto_quote.is_error, crypto_quote
                        assert crypto_quote.structured_content["source"] == "coingecko"
                        assert crypto_quote.structured_content["quote_time"] == "2026-01-01T00:00:00Z"
                        assert crypto_quote.structured_content["quote_time_semantics"] == "provider_update_time"
                        assert crypto_quote.structured_content["freshness"] == "not_established"
                        before = len(calls)
                        invalid = await client.call_tool("instrument_resolve", {"query": "x" * 81})
                        assert invalid.is_error and len(calls) == before
                    else:
                        assert search.is_error and quoted.is_error and len(calls) == before_market
                    cash_outcome = await client.call_tool("portfolio_opening_cash_operation_get", {"operation_id":"sdk-cash-recover"})
                    if cash_write:
                        assert not cash_outcome.is_error and cash_outcome.structured_content["status"]=="not_found"
                        if permissions == ("portfolio:read", "portfolio:cash:evidence", "portfolio:cash:evidence:write"):
                            view=await client.call_tool("portfolio_opening_cash_review",{"portfolio_id":data.portfolio})
                            assert not view.is_error and view.structured_content["status"]=="ready"
                            args={"operation_id":"sdk-cash-recover","portfolio_id":data.portfolio,"expected_revision":view.structured_content["evidence_revision"],
                                "source_fingerprint":view.structured_content["source_fingerprint"],"currency":"EUR","boundary_date":"2026-01-01",
                                "provenance":"Synthetic SDK cash evidence","reason":"Synthetic documented recovery"}
                            written=await client.call_tool("portfolio_opening_cash_recover",args)
                            assert not written.is_error, written
                            assert written.structured_content["receipt"]["resource_revision"]==1
                            assert written.structured_content["change"]["before"] is None
                            replay=await client.call_tool("portfolio_opening_cash_recover",args)
                            assert not replay.is_error and replay.structured_content["receipt"]["replayed"]
                            found=await client.call_tool("portfolio_opening_cash_operation_get",{"operation_id":"sdk-cash-recover"})
                            assert not found.is_error and found.structured_content["change"]==written.structured_content["change"]
                    else:
                        assert cash_outcome.is_error
                        assert (await client.call_tool("portfolio_opening_cash_recover",{"operation_id":"denied"})).is_error
                    result = await client.call_tool("connection_status", {})
                    assert result.structured_content["connected"] is True
                    assert result.structured_content["financial_writes"] is (account_delete or operation_access or repair_access or currency_access or base_access or cash_write or funded_access or funded_create or correction_access)
                    assert result.structured_content["note_writes"] is write_access
                    assert result.structured_content["journal_writes"] is journal_write
                    assert result.structured_content["journal_deletes"] is journal_delete
                    assert result.structured_content["private_research"] is (note_access or journal_access or portfolio_access)
                    assert result.structured_content["portfolio_reads"] is portfolio_access
                    assert result.structured_content["portfolio_holdings_reads"] is holding_access
                    assert result.structured_content["portfolio_ledger_reads"] is ledger_access
                    assert result.structured_content["portfolio_opening_evidence_reads"] is evidence_access
                    assert result.structured_content["portfolio_opening_evidence_writes"] is repair_access
                    assert result.structured_content["portfolio_currency_writes"] is currency_access
                    assert result.structured_content["portfolio_cash_evidence_writes"] is cash_write
                    assert result.structured_content["portfolio_cash_evidence_reads"] is cash_access
                    assert result.structured_content["portfolio_funded_base_writes"] is funded_access
                    assert result.structured_content["portfolio_base_writes"] is base_access
                    assert result.structured_content["portfolio_reports"] is report_access
                    assert result.structured_content["portfolio_funded_account_creates"] is funded_create
                    assert result.structured_content["portfolio_account_writes"] is account_write
                    assert result.structured_content["portfolio_account_deletes"] is account_delete
                    assert result.structured_content["portfolio_correction_writes"] is correction_access
                    assert result.structured_content["portfolio_operation_amends"] is (correction_access and operation_access)
                    assert result.structured_content["portfolio_operation_writes"] is operation_access
                    first = storage.tokens.refresh_token
                    provider.context.token_expiry_time = time.time() - 1
                    result = await client.call_tool("connection_status", {})
                    assert not result.is_error and storage.tokens.refresh_token != first
                    grant_id = result.structured_content["grant_id"]
                    assert result.structured_content["capabilities"] == names
                    if market_access or technical_access or note_access or journal_access:
                        if journal_access:
                            pending_call = client.call_tool("journal_stats", {"filters":{"start_date":"2025-01-01","end_date":"2025-01-31","symbol":"IN-FLIGHT"}})
                        elif note_access:
                            pending_call = client.call_tool("research_search", {"query": "in-flight"})
                        elif technical_access:
                            pending_call = client.call_tool("instrument_technical", {"canonical_id": "in-flight"})
                        elif history_access:
                            pending_call = client.call_tool("instrument_history", {"canonical_id": "in-flight"})
                        else:
                            pending_call = client.call_tool("instrument_resolve", {"query": "in-flight"})
                        waiting = asyncio.create_task(pending_call)
                        await asyncio.wait_for(started.wait(), 10)
                        response = await person.delete(f"{base}/api/oauth/connections/{grant_id}", headers={"Authorization": "Bearer " + jwt(data), "Origin": base})
                        assert response.status_code == 204
                        release.set()
                        denied = await asyncio.wait_for(waiting, 10)
                        assert denied.is_error and "synthetic-fixture-result" not in str(denied)
                response = await person.delete(f"{base}/api/oauth/connections/{grant_id}", headers={"Authorization": "Bearer " + jwt(data), "Origin": base})
                assert response.status_code == 204
                assert app.state.oauth_runtime.store.verify_access(storage.tokens.access_token, resource=settings.resource) is None
    finally:
        if journal_access:
            from backend.models.journal import JournalEntry
            with data.sessions.begin() as db:
                db.query(JournalEntry).filter(JournalEntry.user_id == data.owner).delete(synchronize_session=False)
        server.should_exit = True
        try: await asyncio.wait_for(task, 10)
        finally: sock.close()


def test_consent_migration_is_additive_and_supports_create_all():
    import sqlalchemy as sa
    from alembic.operations import Operations
    from alembic.migration import MigrationContext
    path = Path(__file__).resolve().parents[1] / "alembic/versions/0026_oauth_consent.py"
    spec = importlib.util.spec_from_file_location("oauth_consent_migration", path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    engine = sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("CREATE TABLE oauth_clients (id VARCHAR(128) PRIMARY KEY)")
        db.exec_driver_sql("INSERT INTO oauth_clients VALUES ('existing-client')")
        module.op = Operations(MigrationContext.configure(db))
        module.upgrade(); module.upgrade(); module.downgrade()
        assert db.exec_driver_sql("SELECT id FROM oauth_clients").scalar_one() == "existing-client"
        assert sa.inspect(db).has_table("oauth_consent_requests")
    engine.dispose()
    assert len(module.revision) <= 32


def test_password_change_revokes_owned_agent_grants_and_pending_consent(data, consent):
    from backend.equity.routes.auth import replace_password
    from backend.models.user import User
    request_id = pending(data, consent)
    consent.review(request_id=request_id, owner_id=data.owner, browser="browser-one")
    with data.sessions() as db:
        replace_password(db, db.get(User, data.owner), "new-password-123")
    assert next(g for g in consent.list_grants(owner_id=data.owner) if g.id==data.grant).revoked_at is not None
    with pytest.raises(OAuthError): consent.review(request_id=request_id, owner_id=data.owner, browser="browser-one")


def test_old_browser_cannot_regrant_after_password_change(data, consent):
    from backend.equity.routes.auth import replace_password
    from backend.models.user import User
    old_token = jwt(data)
    old_version = browser_credential_version(data.owner, "")
    with data.sessions() as db:
        replace_password(db, db.get(User, data.owner), "different-password-123")
    with browser(data) as client:
        assert client.get("/api/oauth/status", headers={"Authorization": "Bearer " + old_token}).status_code == 401
        assert client.get("/api/oauth/status", headers={"Authorization": "Bearer " + jwt(data)}).status_code == 200
    # A reset racing after dependency authentication is also checked within the
    # transaction that would create a grant, under the same owner-row lock.
    request_id = pending(data, consent)
    view = consent.review(request_id=request_id, owner_id=data.owner, browser="browser-one")
    with pytest.raises(OAuthError):
        consent.decide(request_id=request_id, owner_id=data.owner, browser="browser-one", csrf_token=view.csrf_token,
            approve=True, name="Must not exist", credential_version=old_version)
    assert all(g.name != "Must not exist" for g in consent.list_grants(owner_id=data.owner))


def test_concurrent_consent_only_creates_one_grant(data, consent):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    request_id = pending(data, consent)
    view = consent.review(request_id=request_id, owner_id=data.owner, browser="browser-one")
    barrier = Barrier(2)
    def approve():
        barrier.wait(timeout=10)
        try:
            return consent.decide(request_id=request_id, owner_id=data.owner, browser="browser-one", csrf_token=view.csrf_token,
                approve=True, name="Concurrent", credential_version=browser_credential_version(data.owner, ""))
        except OAuthError:
            return None
    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(lambda _: approve(), range(2)))
    assert len([r for r in results if r]) == 1
    assert len([g for g in consent.list_grants(owner_id=data.owner) if g.name == "Concurrent"]) == 1


@pytest.mark.parametrize("scope", ["market:read", "market:history", "market:technical", "research:notes", "journal:read", "notes:write"])
def test_scope_ceiling_and_optional_market_consent_never_upgrade_old_grants(data, consent, scope):
    from backend.models.oauth import OAuthClient
    with data.sessions() as db:
        callbacks = list(db.get(OAuthClient, data.client).redirect_uris)
    old = pending(data, consent, scope="connection:read")
    old_view = consent.review(request_id=old, owner_id=data.owner, browser="browser-one")
    args = dict(request_id=old, owner_id=data.owner, browser="browser-one", csrf_token=old_view.csrf_token,
        approve=True, name="Old connection", credential_version=browser_credential_version(data.owner, ""))
    assert scope not in old_view.available_scopes
    with pytest.raises(OAuthError): consent.decide(**args, scopes=["connection:read", scope])
    consent.decide(**args, scopes=["connection:read"])
    data.store.set_client_scopes(client_id=data.client, scopes=["connection:read", scope])
    assert all(scope not in g.scopes for g in consent.list_grants(owner_id=data.owner))
    fresh = pending(data, consent, scope="connection:read")
    view = consent.review(request_id=fresh, owner_id=data.owner, browser="browser-one")
    assert scope in view.available_scopes and view.scopes == ("connection:read",)
    with pytest.raises(OAuthError):
        consent.decide(request_id=fresh, owner_id=data.owner, browser="browser-one", csrf_token=view.csrf_token,
            approve=True, name="No base scope", credential_version=browser_credential_version(data.owner, ""), scopes=[scope])
    consent.decide(request_id=fresh, owner_id=data.owner, browser="browser-one", csrf_token=view.csrf_token,
        approve=True, name="Market", credential_version=browser_credential_version(data.owner, ""), scopes=["connection:read", scope])
    assert any(scope in g.scopes for g in consent.list_grants(owner_id=data.owner))
    with data.sessions() as db: assert db.get(OAuthClient, data.client).redirect_uris == callbacks
    with pytest.raises(OAuthError): data.store.set_client_scopes(client_id="missing", scopes=["connection:read"])
    with pytest.raises(OAuthError): data.store.set_client_scopes(client_id=data.client, scopes=["portfolio:write"])


def test_host_cli_updates_only_the_client_ceiling(data, monkeypatch, capsys):
    from scripts import register_oauth_client as cli
    from backend.models.oauth import OAuthClient
    monkeypatch.setattr(cli, "SessionLocal", data.sessions)
    monkeypatch.setattr(cli, "configured_settings", lambda: SETTINGS)
    old = data.store.create_grant(owner_id=data.owner, client_id=data.client, name="Existing",
        scopes=["connection:read"], portfolio_ids=[])
    with data.sessions() as db:
        callbacks = list(db.get(OAuthClient, data.client).redirect_uris)
    monkeypatch.setattr("sys.argv", ["register_oauth_client", "--client-id", data.client, "--update-scopes", "--scope", "connection:read", "--scope", "market:read"])
    cli.main()
    assert "existing grants are unchanged" in capsys.readouterr().out
    with data.sessions() as db:
        client = db.get(OAuthClient, data.client)
        assert client.scopes == ["connection:read", "market:read"]
        assert client.redirect_uris == callbacks
    assert next(g for g in data.store.list_grants(owner_id=data.owner) if g.id == old).scopes == ("connection:read",)


def test_note_write_scope_requires_host_ceiling_and_separate_owner_consent(data, consent):
    with browser(data) as client:
        response = client.get("/oauth/authorize", params=query(data, scope="connection:read notes:write"), follow_redirects=False)
        assert response.status_code == 400 and "location" not in response.headers
        assert "notes:write" in client.get("/.well-known/oauth-authorization-server").json()["scopes_supported"]
    data.store.set_client_scopes(client_id=data.client, scopes=["connection:read", "notes:write"])
    with browser(data) as client:
        response = client.get("/oauth/authorize", params=query(data, scope="connection:read notes:write"), follow_redirects=False)
        assert response.status_code == 303
    assert all("notes:write" not in g.scopes for g in data.store.list_grants(owner_id=data.owner))


@pytest.mark.parametrize("scope",["portfolio:currency:write","portfolio:base:write","portfolio:cash:evidence"])
def test_currency_consent_requires_account_read_without_expanding_old_grants(data,consent,scope,monkeypatch):
    # Both grants use the fixture's same timestamp. PostgreSQL may return the
    # original grant first; force that valid ordering on SQLite as well.
    list_grants=consent.list_grants
    monkeypatch.setattr(consent,"list_grants",lambda **kwargs: sorted(list_grants(**kwargs),key=lambda grant:grant.id!=data.grant))
    data.store.set_client_scopes(client_id=data.client,scopes=["connection:read","portfolio:read",scope])
    old=pending(data,consent,scope="connection:read")
    view=consent.review(request_id=old,owner_id=data.owner,browser="browser-one")
    args=dict(request_id=old,owner_id=data.owner,browser="browser-one",csrf_token=view.csrf_token,
        approve=True,name="Synthetic currency repair",credential_version=browser_credential_version(data.owner,""))
    with pytest.raises(OAuthError):consent.begin_authorization(client_id=data.client,redirect_uri=REDIRECT,
        resource=RESOURCE,scope="connection:read "+scope,state="state",challenge=challenge_for(VERIFIER),browser="browser-one")
    with pytest.raises(OAuthError):consent.decide(**args,scopes=["connection:read",scope])
    assert all(scope not in grant.scopes for grant in consent.list_grants(owner_id=data.owner))
    callback=consent.decide(**args,scopes=["connection:read","portfolio:read",scope],portfolio_ids=[data.portfolio])
    code=parse_qs(urlparse(callback).query)["code"][0]
    pair=consent.redeem_code(code=code,client_id=data.client,resource=RESOURCE,redirect_uri=REDIRECT,verifier=VERIFIER)
    principal=consent.verify_access(pair.access_token,resource=RESOURCE)
    assert principal is not None
    grants=consent.list_grants(owner_id=data.owner)
    assert grants[0].id==data.grant  # The first result is deliberately NOT the new grant.
    grant=next(g for g in grants if g.id==principal.grant_id)
    assert scope in grant.scopes and "portfolio:holdings" not in grant.scopes and "portfolio:ledger" not in grant.scopes
    assert grant.portfolio_ids==(data.portfolio,)
    assert next(g for g in grants if g.id==data.grant).scopes==("research:read",)


@pytest.mark.parametrize("scope", ["journal:write","journal:delete"])
def test_journal_mutation_consent_requires_read_and_does_not_expand_old_grants(data,consent,scope):
    data.store.set_client_scopes(client_id=data.client,scopes=["connection:read","journal:read","journal:write","journal:delete"])
    old=pending(data,consent,scope="connection:read")
    view=consent.review(request_id=old,owner_id=data.owner,browser="browser-one")
    args=dict(request_id=old,owner_id=data.owner,browser="browser-one",csrf_token=view.csrf_token,
        approve=True,name="Synthetic lifecycle",credential_version=browser_credential_version(data.owner,""))
    with pytest.raises(OAuthError):consent.begin_authorization(client_id=data.client,redirect_uri=REDIRECT,
        resource=RESOURCE,scope="connection:read "+scope,state="state",challenge=challenge_for(VERIFIER),browser="browser-one")
    with pytest.raises(OAuthError):consent.decide(**args,scopes=["connection:read",scope])
    assert all(scope not in grant.scopes for grant in consent.list_grants(owner_id=data.owner))
    consent.decide(**args,scopes=["connection:read","journal:read",scope])
    grant=next(g for g in consent.list_grants(owner_id=data.owner) if g.name=="Synthetic lifecycle")
    assert scope in grant.scopes
    assert ("journal:delete" if scope=="journal:write" else "journal:write") not in grant.scopes


def test_correction_consent_requires_both_read_parents_and_never_expands_old_grants(data, consent):
    scopes = ["connection:read", "portfolio:read", "portfolio:ledger", "portfolio:operations:correct"]
    data.store.set_client_scopes(client_id=data.client, scopes=scopes + ["portfolio:operations:write"])
    request_id = pending(data, consent, scope="connection:read")
    view = consent.review(request_id=request_id, owner_id=data.owner, browser="browser-one")
    args = dict(request_id=request_id, owner_id=data.owner, browser="browser-one", csrf_token=view.csrf_token,
        approve=True, name="Synthetic correction consent", credential_version=browser_credential_version(data.owner, ""))
    for missing in ("portfolio:read", "portfolio:ledger"):
        chosen = [scope for scope in scopes if scope != missing]
        with pytest.raises(OAuthError): pending(data, consent, scope=" ".join(chosen))
        with pytest.raises(OAuthError): consent.decide(**args, scopes=chosen, portfolio_ids=[data.portfolio])
    consent.decide(**args, scopes=scopes, portfolio_ids=[data.portfolio])
    matches = [grant for grant in consent.list_grants(owner_id=data.owner) if grant.name == "Synthetic correction consent"]
    assert len(matches) == 1 and set(matches[0].scopes) == set(scopes)
    assert "portfolio:operations:write" not in matches[0].scopes
    with data.sessions() as db: assert "portfolio:operations:correct" not in db.get(OAuthGrant, data.grant).scopes


def test_full_public_scope_decision_accepts_all_25_explicit_permissions():
    from backend.api.routes.oauth import Decision
    from backend.services.oauth.scopes import PUBLIC_SCOPES
    assert len(PUBLIC_SCOPES) == 25
    selected = Decision(decision="approve", csrf_token="synthetic", name="Synthetic full consent", scopes=list(PUBLIC_SCOPES), all_portfolios=True)
    assert set(selected.scopes) == set(PUBLIC_SCOPES)
