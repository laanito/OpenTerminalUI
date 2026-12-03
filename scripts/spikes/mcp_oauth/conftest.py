"""Disposable protocol fixture: no OTUI imports, credentials, data or app mount.

This deliberately has an in-memory store and simulated consent. It is an SDK
compatibility experiment, NOT an authorization server suitable for deployment.
Only pytest constructs it, on an ephemeral loopback socket. Production must add
real consent, durable/atomic grants and code/token transitions, digests and audit.
"""
from __future__ import annotations

import asyncio
import secrets
import socket
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from urllib.parse import parse_qsl

import httpx2
import pytest_asyncio
import uvicorn
from authlib.oauth2.rfc6749 import AuthorizationServer, InvalidRequestError, OAuth2Error, OAuth2Request
from authlib.oauth2.rfc6749.grants import AuthorizationCodeGrant, RefreshTokenGrant
from authlib.oauth2.rfc6749.requests import BasicOAuth2Payload
from authlib.oauth2.rfc7636 import CodeChallenge
from fastapi import FastAPI, Request
from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from starlette.responses import JSONResponse, Response

SCOPE = "research:read"
CLIENT_ID = "otui-spike-client"
REDIRECT = "http://127.0.0.1:49199/callback"


class PublicClient:
    client_id = CLIENT_ID

    def get_client_id(self):
        return self.client_id

    def get_default_redirect_uri(self):
        return REDIRECT

    def get_allowed_scope(self, scope):
        return SCOPE if scope is None else scope

    def check_redirect_uri(self, uri):
        return uri == REDIRECT

    def check_endpoint_auth_method(self, method, endpoint):
        return method == "none" and endpoint == "token"

    def check_response_type(self, response_type):
        return response_type == "code"

    def check_grant_type(self, grant_type):
        return grant_type in {"authorization_code", "refresh_token"}


@dataclass
class Code:
    code: str
    redirect_uri: str
    scope: str
    code_challenge: str
    code_challenge_method: str
    resource: str

    def get_redirect_uri(self):
        return self.redirect_uri

    def get_scope(self):
        return self.scope


@dataclass
class Credential:
    token: dict
    resource: str
    revoked: bool = False

    def check_client(self, client):
        return client.client_id == CLIENT_ID

    def get_scope(self):
        return self.token["scope"]


class FormRequest(OAuth2Request):
    """The small framework boundary that Authlib's server core requires."""

    @property
    def form(self):
        return self.payload.data


class S256Only(CodeChallenge):
    SUPPORTED_CODE_CHALLENGE_METHOD = ["S256"]

    def validate_code_challenge(self, grant, redirect_uri):
        if grant.request.payload.data.get("code_challenge_method") != "S256":
            raise InvalidRequestError("S256 PKCE required")
        super().validate_code_challenge(grant, redirect_uri)


class CodeGrant(AuthorizationCodeGrant):
    TOKEN_ENDPOINT_AUTH_METHODS = ["none"]

    def save_authorization_code(self, code, request):
        values = request.payload.data
        self.server.codes[code] = Code(
            code, values["redirect_uri"], request.scope,
            values["code_challenge"], values["code_challenge_method"], values["resource"],
        )

    def query_authorization_code(self, code, client):
        saved = self.server.codes.get(code)
        if saved and saved.resource == self.request.form.get("resource"):
            return saved
        return None

    def delete_authorization_code(self, code):
        self.server.codes.pop(code.code)

    def authenticate_user(self, code):
        return "fixture-owner"


class RefreshGrant(RefreshTokenGrant):
    TOKEN_ENDPOINT_AUTH_METHODS = ["none"]
    INCLUDE_NEW_REFRESH_TOKEN = True

    def authenticate_refresh_token(self, value):
        saved = self.server.refreshes.get(value)
        if saved and not saved.revoked and saved.resource == self.request.form.get("resource"):
            return saved
        return None

    def authenticate_user(self, credential):
        return "fixture-owner"

    def revoke_old_credential(self, credential):
        credential.revoked = True


class ProbeAuthorizationServer(AuthorizationServer):
    def __init__(self, base):
        super().__init__(scopes_supported=[SCOPE])
        self.base = base
        self.resource = base + "/mcp"
        self.codes = {}
        self.accesses = {}
        self.refreshes = {}
        self.events = []
        self.revoked = False
        self.register_token_generator("default", self.make_token)
        self.register_grant(CodeGrant, [S256Only(required=True)])
        self.register_grant(RefreshGrant)

    def query_client(self, client_id):
        return PublicClient() if client_id == CLIENT_ID else None

    def create_oauth2_request(self, request):
        return request

    def send_signal(self, *args, **kwargs):
        pass

    def handle_response(self, status, body, headers):
        response = JSONResponse(body, status_code=status) if isinstance(body, dict) else Response(body, status_code=status)
        for name, value in headers:
            response.headers[name] = value
        return response

    def make_token(self, *, scope, include_refresh_token, **kwargs):
        result = {"access_token": secrets.token_urlsafe(32), "token_type": "Bearer", "expires_in": 300, "scope": scope}
        if include_refresh_token:
            result["refresh_token"] = secrets.token_urlsafe(32)
        return result

    def save_token(self, token, request):
        self.accesses[token["access_token"]] = AccessToken(
            token=token["access_token"], client_id=CLIENT_ID, subject="fixture-owner",
            scopes=token["scope"].split(), expires_at=int(time.time()) + token["expires_in"],
            resource=self.resource, claims={"iss": self.base},
        )
        if "refresh_token" in token:
            self.refreshes[token["refresh_token"]] = Credential(token, self.resource)

    async def verify_token(self, token):
        return None if self.revoked else self.accesses.get(token)

    async def request_from_http(self, request):
        # Preserve duplicate parameters for Authlib's ambiguity checks. Fixture
        # accepts resource exactly once; real adapter needs bounded body parsing.
        values = list(request.query_params.multi_items()) if request.method == "GET" else parse_qsl((await request.body()).decode())
        payload = BasicOAuth2Payload(dict(values))
        payload._datalist = {key: [v for k, v in values if k == key] for key, _ in values}
        oauth = FormRequest(request.method, str(request.url), headers=request.headers)
        oauth.payload = payload
        return oauth


@dataclass
class Probe:
    base: str
    server: ProbeAuthorizationServer
    http: httpx2.AsyncClient


@pytest_asyncio.fixture
async def probe(monkeypatch):
    # Authlib otherwise requires TLS. Limit this exception to a test fixture;
    # no application settings, .env, browser or installed agent are touched.
    monkeypatch.setenv("AUTHLIB_INSECURE_TRANSPORT", "1")
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    base = f"http://127.0.0.1:{sock.getsockname()[1]}"
    issuer = ProbeAuthorizationServer(base)
    mcp = MCPServer("OTUI compatibility probe", token_verifier=issuer, auth=AuthSettings(
        issuer_url=base, resource_server_url=issuer.resource,
        required_scopes=[SCOPE], validate_token_resource=True,
    ))

    @mcp.tool()
    def connection_identity() -> dict[str, str]:
        """Return the disposable caller identity; no application data is read."""
        token = get_access_token()
        assert token is not None
        return {"owner": token.subject, "client": token.client_id}

    child = mcp.streamable_http_app()

    @asynccontextmanager
    async def lifespan(app):
        async with mcp.session_manager.run():
            yield

    app = FastAPI(lifespan=lifespan)

    @app.get("/.well-known/oauth-authorization-server")
    async def metadata():
        return {
            "issuer": base, "authorization_endpoint": base + "/authorize",
            "token_endpoint": base + "/token", "response_types_supported": ["code"],
            "grant_types_supported": ["authorization_code", "refresh_token"],
            "token_endpoint_auth_methods_supported": ["none"],
            "code_challenge_methods_supported": ["S256"], "scopes_supported": [SCOPE],
            "authorization_response_iss_parameter_supported": True,
        }

    @app.api_route("/authorize", methods=["GET"])
    @app.api_route("/token", methods=["POST"])
    async def oauth_endpoint(request: Request):
        oauth = await issuer.request_from_http(request)
        values = oauth.payload.data
        if len(oauth.payload.datalist.get("resource", [])) != 1 or values.get("resource") != issuer.resource:
            return JSONResponse({"error": "invalid_target"}, status_code=400)
        issuer.events.append(request.url.path)
        if request.url.path == "/token":
            if issuer.revoked:
                return JSONResponse({"error": "invalid_grant"}, status_code=400)
            return issuer.create_token_response(oauth)
        # Simulated consent ONLY: never a production sign-in/consent endpoint.
        try:
            grant = issuer.get_consent_grant(oauth, end_user="fixture-owner")
        except OAuth2Error as error:
            return issuer.handle_error_response(oauth, error)
        response = issuer.create_authorization_response(oauth, grant_user="fixture-owner", grant=grant)
        if "location" in response.headers:
            response.headers["location"] += "&iss=" + base
        return response

    # The SDK owns its metadata route. Mounting at '/' requires the host lifespan
    # above and must follow our own routes. OTUI's SPA catch-all needs separate
    # integration work; this fixture intentionally does not import backend.main.
    app.mount("/", child)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", log_level="critical", access_log=False, lifespan="on"))
    task = asyncio.create_task(server.serve(sockets=[sock]))
    try:
        async with asyncio.timeout(10):
            while not server.started:
                if task.done():
                    await task
                    raise RuntimeError("Probe failed to start")
                await asyncio.sleep(.01)
        async with httpx2.AsyncClient(timeout=10, trust_env=False) as http:
            yield Probe(base, issuer, http)
    finally:
        server.should_exit = True
        try:
            await asyncio.wait_for(task, 10)
        finally:
            sock.close()
