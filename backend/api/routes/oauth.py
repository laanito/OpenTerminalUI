"""OAuth discovery/authorization/token transport and strict browser control plane."""
from dataclasses import asdict
import logging
import re
import secrets
from typing import Literal
from urllib.parse import parse_qsl, urlsplit
from uuid import UUID

from authlib.oauth2.rfc6749 import OAuth2Error
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse, RedirectResponse, Response

from backend.auth.jwt import decode_token, browser_credential_version
from backend.models.user import User
from backend.services.oauth.store import OAuthError, GrantView
from backend.services.oauth.consent import ConsentReview
from backend.services.oauth.scopes import PUBLIC_SCOPES

router = APIRouter(tags=["oauth"])
COOKIE = "otui_oauth_browser"
bearer = HTTPBearer(auto_error=False)
logger = logging.getLogger(__name__)


def runtime(request: Request):
    value = getattr(request.app.state, "oauth_runtime", None)
    if value is None:
        raise HTTPException(503, "Agent connections are disabled on this host")
    return value


def browser_owner(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    # Deliberately independent of E2E_DEV_AUTH and cached request.state users.
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Sign in to review agent connections")
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access" or not payload.get("sub"):
            raise ValueError()
    except ValueError:
        raise HTTPException(401, "Sign in to review agent connections") from None
    factory = getattr(request.app.state, "db_session_factory", None)
    if factory is None:
        from backend.shared.db import SessionLocal
        factory = SessionLocal
    with factory() as db:
        user = db.get(User, str(payload["sub"]))
        version = payload.get("credential_version")
        if not user or not isinstance(version, str) or len(version) != 64 or not version.isascii() or not secrets.compare_digest(version, browser_credential_version(user.id, user.hashed_password)):
            raise HTTPException(401, "Sign in to review agent connections")
        request.state.oauth_credential_version = version
    return str(payload["sub"])


def browser_origin(request: Request, value):
    if request.headers.get("origin") != value.store.settings.issuer:
        raise HTTPException(403, "Same-origin approval is required")


def protocol_error(code, status=400):
    return JSONResponse({"error": code}, status_code=status, headers={"Cache-Control": "no-store"})


async def parameters(request: Request, allowed: set[str]):
    raw = request.scope.get("otui.oauth_query", request.scope.get("query_string", b"")) if request.method == "GET" else await request.body()
    try:
        pairs = parse_qsl(raw.decode("utf-8", errors="strict"), keep_blank_values=True, max_num_fields=20, encoding="utf-8", errors="strict")
    except (ValueError, UnicodeError):
        raise OAuthError("invalid_request") from None
    values = dict(pairs)
    if len(values) != len(pairs) or not set(values) <= allowed or any(len(v) > 1024 for v in values.values()):
        raise OAuthError("invalid_request")
    return values


@router.get("/.well-known/oauth-authorization-server", include_in_schema=False)
def authorization_metadata(request: Request):
    value = runtime(request)
    issuer = value.store.settings.issuer
    return {"issuer": issuer, "authorization_endpoint": issuer + "/oauth/authorize", "token_endpoint": issuer + "/oauth/token",
        "response_types_supported": ["code"], "grant_types_supported": ["authorization_code", "refresh_token"],
        "token_endpoint_auth_methods_supported": ["none"], "scopes_supported": list(PUBLIC_SCOPES),
        "code_challenge_methods_supported": ["S256"], "authorization_response_iss_parameter_supported": True}


@router.get("/oauth/authorize", include_in_schema=False)
async def authorize(request: Request):
    value = runtime(request)
    try:
        values = await parameters(request, {"response_type", "client_id", "redirect_uri", "scope", "state", "resource", "code_challenge", "code_challenge_method"})
        if "connection:read" not in values.get("scope", "connection:read").split():
            raise OAuthError("invalid_scope")
        oauth = value.protocol.request("GET", "/oauth/authorize", values)
        await run_in_threadpool(value.protocol.get_consent_grant, oauth)
        browser = request.cookies.get(COOKIE, "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}", browser):
            browser = secrets.token_urlsafe(32)
        request_id = await run_in_threadpool(value.store.begin_authorization,
            client_id=values.get("client_id", ""), redirect_uri=values.get("redirect_uri", ""), resource=values.get("resource", ""),
            scope=values.get("scope", "connection:read"), state=values.get("state", ""), challenge=values.get("code_challenge", ""), browser=browser)
        response = RedirectResponse(value.store.settings.issuer + "/oauth/consent?request=" + request_id, status_code=303)
        response.set_cookie(COOKIE, browser, max_age=600, httponly=True, secure=value.store.settings.issuer.startswith("https:"), samesite="lax", path="/")
        return response
    except (OAuthError, OAuth2Error) as error:
        code = error.code if isinstance(error, OAuthError) else error.error
        logger.warning("OAuth authorization rejected (%s)", code)
        return protocol_error(code)


@router.post("/oauth/token", include_in_schema=False)
async def token(request: Request):
    value = runtime(request)
    if request.headers.get("content-type", "").split(";")[0] != "application/x-www-form-urlencoded":
        return protocol_error("invalid_request")
    try:
        values = await parameters(request, {"grant_type", "client_id", "resource", "code", "redirect_uri", "code_verifier", "refresh_token", "scope"})
        oauth = value.protocol.request("POST", "/oauth/token", values, request.headers)
        return await run_in_threadpool(value.protocol.create_token_response, oauth)
    except (OAuthError, OAuth2Error) as error:
        return protocol_error(error.code if isinstance(error, OAuthError) else error.error)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["approve", "deny"]
    csrf_token: str = Field(min_length=1, max_length=256)
    name: str = Field(min_length=1, max_length=128)
    scopes: list[Literal["connection:read", "market:read", "market:history", "market:technical", "research:notes", "journal:read", "notes:write", "journal:write", "journal:delete", "portfolio:read", "portfolio:holdings", "portfolio:ledger", "portfolio:evidence", "portfolio:evidence:write", "portfolio:currency:write", "portfolio:base:write", "portfolio:base:funded:write", "portfolio:cash:evidence", "portfolio:cash:evidence:write", "portfolio:report", "portfolio:accounts:write", "portfolio:accounts:funded:create", "portfolio:accounts:delete", "portfolio:operations:write", "portfolio:operations:correct"]] | None = Field(default=None, max_length=25)
    portfolio_ids: list[UUID] = Field(default_factory=list, max_length=100)
    all_portfolios: bool = Field(default=False, strict=True)


class HostStatus(BaseModel):
    enabled: bool


class DecisionResult(BaseModel):
    redirect_url: str


@router.get("/api/oauth/status", response_model=HostStatus)
def status(request: Request, owner: str = Depends(browser_owner)):
    return {"enabled": getattr(request.app.state, "oauth_runtime", None) is not None}


@router.get("/api/oauth/consent/{request_id}", response_model=ConsentReview)
def review(request_id: UUID, request: Request, owner: str = Depends(browser_owner)):
    value = runtime(request)
    try:
        return asdict(value.store.review(request_id=str(request_id), owner_id=owner, browser=request.cookies.get(COOKIE, "")))
    except OAuthError:
        raise HTTPException(404, "This connection request is unavailable or expired. Start again from your agent.") from None


@router.post("/api/oauth/consent/{request_id}", response_model=DecisionResult)
def decide(request_id: UUID, payload: Decision, request: Request, owner: str = Depends(browser_owner)):
    value = runtime(request)
    browser_origin(request, value)
    try:
        redirect = value.store.decide(request_id=str(request_id), owner_id=owner, browser=request.cookies.get(COOKIE, ""),
            csrf_token=payload.csrf_token, approve=payload.decision == "approve", name=payload.name,
            credential_version=request.state.oauth_credential_version, scopes=payload.scopes,
            portfolio_ids=[str(value) for value in payload.portfolio_ids], all_portfolios=payload.all_portfolios)
        return {"redirect_url": redirect}
    except OAuthError:
        raise HTTPException(409, "Approval was not confirmed. Review a new connection request from your agent.") from None


@router.get("/api/oauth/connections", response_model=list[GrantView])
def connections(request: Request, limit: int = 50, offset: int = 0, owner: str = Depends(browser_owner)):
    try:
        return [asdict(g) for g in runtime(request).store.list_grants(owner_id=owner, limit=limit, offset=offset)]
    except OAuthError:
        raise HTTPException(422, "Invalid pagination") from None


@router.delete("/api/oauth/connections/{grant_id}", status_code=204)
def revoke(grant_id: UUID, request: Request, owner: str = Depends(browser_owner)):
    value = runtime(request)
    browser_origin(request, value)
    value.store.revoke_grant(owner_id=owner, grant_id=str(grant_id))
    return Response(status_code=204)
