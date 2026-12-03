"""Protocol compatibility tests. Nothing here mounts into the OTUI runtime."""
from __future__ import annotations

import time
from urllib.parse import parse_qs, urlparse

import httpx
import httpx2
import pytest
from authlib.oauth2.rfc7636 import create_s256_code_challenge
from mcp import Client
from mcp.client.auth import OAuthClientProvider
from mcp.client.streamable_http import streamable_http_client
from mcp.server.auth.provider import AccessToken
from mcp.shared.auth import AuthorizationCodeResult, OAuthClientInformationFull, OAuthClientMetadata

from conftest import CLIENT_ID, REDIRECT, SCOPE

VERIFIER = "a" * 64


def authorization(probe, **changes):
    return {
        "response_type": "code", "client_id": CLIENT_ID, "redirect_uri": REDIRECT,
        "scope": SCOPE, "state": "disposable-state", "resource": probe.server.resource,
        "code_challenge": create_s256_code_challenge(VERIFIER), "code_challenge_method": "S256",
        **changes,
    }


async def code_for(probe):
    response = await probe.http.get(probe.base + "/authorize", params=authorization(probe))
    assert response.status_code == 302, response.text
    values = parse_qs(urlparse(response.headers["location"]).query)
    assert values["state"] == ["disposable-state"]
    assert values["iss"] == [probe.base]
    return values["code"][0]


def exchange(probe, code, **changes):
    return {
        "grant_type": "authorization_code", "client_id": CLIENT_ID, "code": code,
        "redirect_uri": REDIRECT, "code_verifier": VERIFIER, "resource": probe.server.resource,
        **changes,
    }


@pytest.mark.asyncio
async def test_discovery_and_existing_httpx_coexist(probe):
    response = await probe.http.get(probe.server.resource)
    assert response.status_code == 401
    assert "resource_metadata=" in response.headers["www-authenticate"]
    metadata = await probe.http.get(probe.base + "/.well-known/oauth-protected-resource/mcp")
    assert metadata.status_code == 200
    assert metadata.json()["resource"] == probe.server.resource
    assert metadata.json()["authorization_servers"] == [probe.base]
    # The app's HTTP library remains importable and usable alongside SDK httpx2.
    async with httpx.AsyncClient(trust_env=False) as existing_http:
        response = await existing_http.get(probe.base + "/.well-known/oauth-authorization-server")
    assert response.json()["code_challenge_methods_supported"] == ["S256"]
    assert "registration_endpoint" not in response.json()


@pytest.mark.asyncio
@pytest.mark.parametrize("changes", [
    {"resource": "https://different.example/mcp"},
    {"resource": ""},
    {"client_id": "unknown-client"},
    {"redirect_uri": "https://unregistered.example/callback"},
    {"scope": "portfolio:write"},
    {"code_challenge_method": "plain"},
    {"code_challenge": "", "code_challenge_method": ""},
])
async def test_invalid_authorization_cannot_mint_code(probe, changes):
    response = await probe.http.get(probe.base + "/authorize", params=authorization(probe, **changes))
    assert response.status_code in {400, 401, 302}
    assert not probe.server.codes
    assert not probe.server.accesses
    assert "code=" not in response.headers.get("location", "")
    if changes.get("redirect_uri"):
        assert "location" not in response.headers


@pytest.mark.asyncio
@pytest.mark.parametrize("changes", [
    {"code_verifier": "b" * 64},
    {"resource": "https://different.example/mcp"},
    {"resource": ""},
    {"client_id": "unknown-client"},
    {"redirect_uri": "https://unregistered.example/callback"},
])
async def test_bound_code_exchange(probe, changes):
    code = await code_for(probe)
    response = await probe.http.post(probe.base + "/token", data=exchange(probe, code, **changes))
    assert response.status_code in {400, 401}
    assert "access_token" not in response.json()
    assert not probe.server.accesses


@pytest.mark.asyncio
async def test_code_and_refresh_reuse_and_scope_binding(probe):
    code = await code_for(probe)
    first = await probe.http.post(probe.base + "/token", data=exchange(probe, code))
    assert first.status_code == 200
    tokens = first.json()
    assert "no-store" in first.headers["cache-control"]
    replay = await probe.http.post(probe.base + "/token", data=exchange(probe, code))
    assert replay.status_code == 400
    refresh = {"grant_type": "refresh_token", "client_id": CLIENT_ID,
               "resource": probe.server.resource, "refresh_token": tokens["refresh_token"]}
    for changes in ({"scope": "portfolio:write"}, {"resource": "https://wrong.example/mcp"}):
        rejected = await probe.http.post(probe.base + "/token", data={**refresh, **changes})
        assert rejected.status_code == 400
    renewed = await probe.http.post(probe.base + "/token", data=refresh)
    assert renewed.status_code == 200
    assert renewed.json()["scope"] == SCOPE
    assert renewed.json()["refresh_token"] != tokens["refresh_token"]
    replay = await probe.http.post(probe.base + "/token", data=refresh)
    assert replay.status_code == 400


@pytest.mark.asyncio
@pytest.mark.parametrize("kind, expected", [("unknown", 401), ("resource", 401), ("expired", 401), ("scope", 403)])
async def test_resource_server_rejects_bad_tokens(probe, kind, expected):
    token = AccessToken(token="fixture-bad", client_id=CLIENT_ID, subject="fixture-owner",
                        scopes=[SCOPE], resource=probe.server.resource, expires_at=int(time.time()) + 300)
    if kind == "resource":
        token.resource = "https://wrong.example/mcp"
    elif kind == "expired":
        token.expires_at = int(time.time()) - 1
    elif kind == "scope":
        token.scopes = []
    if kind != "unknown":
        probe.server.accesses[token.token] = token
    result = await probe.http.get(probe.server.resource, headers={"Authorization": "Bearer " + token.token})
    assert result.status_code == expected


class MemoryClientStorage:
    """SDK token-storage protocol; disposable, never installed in Hermes."""
    def __init__(self):
        self.tokens = None
        self.client = OAuthClientInformationFull(
            client_id=CLIENT_ID, redirect_uris=[REDIRECT], scope=SCOPE,
            token_endpoint_auth_method="none", grant_types=["authorization_code", "refresh_token"],
            response_types=["code"],
        )

    async def get_tokens(self):
        return self.tokens

    async def set_tokens(self, tokens):
        self.tokens = tokens

    async def get_client_info(self):
        return self.client

    async def set_client_info(self, client):
        self.client = client


@pytest.mark.asyncio
@pytest.mark.parametrize("mode, version", [("auto", "2026-07-28"), ("legacy", "2025-11-25")])
async def test_sdk_client_discovers_authorizes_calls_refreshes_and_is_revoked(probe, mode, version):
    storage = MemoryClientStorage()
    callback = None

    async def redirect_handler(url):
        nonlocal callback
        # Simulates browser consent. No external URL, real browser or account.
        assert url.startswith(probe.base + "/authorize?")
        result = await probe.http.get(url)
        assert result.status_code == 302
        query = parse_qs(urlparse(result.headers["location"]).query)
        callback = AuthorizationCodeResult(code=query["code"][0], state=query["state"][0], iss=query["iss"][0])

    async def callback_handler():
        assert callback is not None
        return callback

    provider = OAuthClientProvider(
        server_url=probe.server.resource,
        client_metadata=OAuthClientMetadata(redirect_uris=[REDIRECT], scope=SCOPE, token_endpoint_auth_method="none"),
        storage=storage, redirect_handler=redirect_handler, callback_handler=callback_handler,
    )
    async with httpx2.AsyncClient(auth=provider, trust_env=False, timeout=10) as http:
        async with Client(streamable_http_client(probe.server.resource, http_client=http), cache=None, mode=mode, read_timeout_seconds=10) as client:
            assert client.protocol_version == version
            tools = await client.list_tools()
            assert [tool.name for tool in tools.tools] == ["connection_identity"]
            result = await client.call_tool("connection_identity", {})
            assert result.structured_content == {"owner": "fixture-owner", "client": CLIENT_ID}
            assert storage.tokens is not None
            old_access = storage.tokens.access_token
            old_refresh = storage.tokens.refresh_token
            # Force SDK expiry without sleeping, so the real provider refreshes
            # on its next HTTP call rather than replaying a handcrafted token.
            provider.context.token_expiry_time = time.time() - 1
            probe.server.accesses[old_access].expires_at = int(time.time()) - 1
            result = await client.call_tool("connection_identity", {})
            assert not result.is_error
            assert storage.tokens.access_token != old_access
            assert storage.tokens.refresh_token != old_refresh
            assert probe.server.events.count("/authorize") == 1
            assert probe.server.events.count("/token") == 2
        probe.server.revoked = True
        denied = await probe.http.get(probe.server.resource, headers={"Authorization": "Bearer " + storage.tokens.access_token})
        assert denied.status_code == 401
        refresh = await probe.http.post(probe.base + "/token", data={
            "grant_type": "refresh_token", "client_id": CLIENT_ID, "resource": probe.server.resource,
            "refresh_token": storage.tokens.refresh_token,
        })
        assert refresh.status_code == 400
