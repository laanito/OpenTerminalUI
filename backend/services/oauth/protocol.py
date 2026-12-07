"""Authlib protocol dispatch delegates token mutations to the atomic store.

No in-memory token store, token generators or automatic consent shortcuts.
"""
from dataclasses import asdict

from authlib.oauth2.rfc6749 import AuthorizationServer, OAuth2Request, UnauthorizedClientError
from authlib.oauth2.rfc6749.grants import AuthorizationCodeGrant, RefreshTokenGrant
from authlib.oauth2.rfc6749.requests import BasicOAuth2Payload
from authlib.oauth2.rfc7636 import CodeChallenge
from authlib.oauth2.rfc6749 import InvalidRequestError
from starlette.responses import JSONResponse

from backend.models.oauth import OAuthClient


class PublicClient:
    def __init__(self, row):
        self.client_id, self.redirect_uris, self.scopes = row.id, row.redirect_uris, row.scopes

    def get_client_id(self): return self.client_id
    def get_default_redirect_uri(self): return self.redirect_uris[0]
    def get_allowed_scope(self, scope): return " ".join(self.scopes) if scope is None else scope
    def check_redirect_uri(self, uri): return uri in self.redirect_uris
    def check_endpoint_auth_method(self, method, endpoint): return method == "none" and endpoint == "token"
    def check_response_type(self, value): return value == "code"
    def check_grant_type(self, value): return value in {"authorization_code", "refresh_token"}


class FormRequest(OAuth2Request):
    @property
    def form(self): return self.payload.data


class S256Only(CodeChallenge):
    SUPPORTED_CODE_CHALLENGE_METHOD = ["S256"]

    def validate_code_challenge(self, grant, redirect_uri):
        if grant.request.payload.data.get("code_challenge_method") != "S256":
            raise InvalidRequestError()
        super().validate_code_challenge(grant, redirect_uri)


class CodeGrant(AuthorizationCodeGrant):
    TOKEN_ENDPOINT_AUTH_METHODS = ["none"]

    def validate_token_request(self):
        client = self.authenticate_token_endpoint_client()
        if not client.check_grant_type(self.GRANT_TYPE):
            raise UnauthorizedClientError()
        self.request.client = client
        # All code, PKCE, redirect, expiry and resource checks run together with
        # consumption/issuance in store.redeem_code, including reuse revocation.

    def create_token_response(self):
        values = self.request.form
        pair = self.server.store.redeem_code(code=values.get("code", ""), client_id=self.request.client.client_id,
            resource=values.get("resource", ""), redirect_uri=values.get("redirect_uri", ""), verifier=values.get("code_verifier", ""))
        return 200, asdict(pair), self.TOKEN_RESPONSE_HEADER


class RefreshGrant(RefreshTokenGrant):
    TOKEN_ENDPOINT_AUTH_METHODS = ["none"]

    def validate_token_request(self):
        client = self.authenticate_token_endpoint_client()
        if not client.check_grant_type(self.GRANT_TYPE):
            raise UnauthorizedClientError()
        self.request.client = client

    def create_token_response(self):
        values = self.request.form
        pair = self.server.store.refresh(refresh_token=values.get("refresh_token", ""), client_id=self.request.client.client_id,
            resource=values.get("resource", ""), scopes=values["scope"].split() if "scope" in values else None)
        return 200, asdict(pair), self.TOKEN_RESPONSE_HEADER


class OAuthProtocol(AuthorizationServer):
    def __init__(self, store):
        super().__init__(scopes_supported=["connection:read", "market:read", "market:history", "market:technical", "research:notes", "journal:read", "notes:write", "journal:write", "journal:delete"])
        self.store = store
        self.register_grant(CodeGrant, [S256Only(required=True)])
        self.register_grant(RefreshGrant)

    def query_client(self, client_id):
        with self.store.sessions() as db:
            row = db.get(OAuthClient, client_id)
            return PublicClient(row) if row and row.disabled_at is None else None

    def create_oauth2_request(self, request): return request
    def send_signal(self, *args, **kwargs): pass

    def handle_response(self, status, body, headers):
        # Do not echo arbitrary request content via library error descriptions.
        if status >= 400:
            body = {"error": body.get("error", "invalid_request")}
        return JSONResponse(body, status_code=status, headers=dict(headers))

    def request(self, method, path, values, headers=None):
        request = FormRequest(method, self.store.settings.issuer + path, headers=headers)
        request.payload = BasicOAuth2Payload(values)
        return request
