# OAuth/MCP compatibility experiment

2026-12-03, after merged #369. The runnable probe lives in
[`scripts/spikes/mcp_oauth`](../../../scripts/spikes/mcp_oauth). It is isolated from
OTUI's application entry point, dependencies, environment and database. It is not
a deployable OAuth server, and does not make MCP available in the running app.

## Result and candidate selection

Use the official **MCP SDK 2.3.0** resource-server/client interfaces and evaluate
**Authlib 1.9.11** server core as the authorization-server implementation baseline.
The probe pins these candidates alongside FastAPI 0.137.1, Pydantic 2.13.4 and
Starlette 1.3.1. Application requirements remain unchanged until production
integration is ready. This is a tested integration direction, not completion of
the full [OAuth acceptance gate](OAUTH_FOUNDATION.md#acceptance-evidence).

Locally verified on CPython 3.11.16/macOS arm64:

- **20 tests passed in about four seconds.** Each fixture opens an ephemeral
  loopback HTTP server; none uses an in-process MCP transport that skips HTTP auth.
- The actual SDK OAuth client discovers resource/issuer metadata, performs S256
  authorization-code exchange, lists/calls a protected tool, automatically refreshes
  after forced expiry, and observes rejected access/refresh after fixture revocation.
- Both default discovery (`2026-07-28`) and legacy initialization (`2025-11-25`)
  complete the same flow. This does not claim coverage of every older protocol.
- Negative cases cover missing/invalid resource, unknown client, unregistered
  redirect, invalid/missing PKCE, excessive scope, code reuse, refresh reuse and
  scope escalation, plus resource-server rejection of expired/wrong-resource/
  insufficient-scope tokens. These validate the fixture integration, not missing
  production storage or consent semantics.
- Existing `httpx` 0.28.1 and SDK `httpx2` 2.17.1 coexist and both make real HTTP
  requests. Keep their client/Auth/Request/Response objects on their own side of
  the integration boundary; they are not interchangeable types.
- `pip check` passed. A dry-run resolution combining full backend requirements
  with the probe requirements also succeeded in that environment. This is not a
  full application import/build or a Linux/PostgreSQL compatibility claim.

A small path-filtered workflow runs the isolated probe on Ubuntu 24.04/Python 3.11.
Its result is pending CI; it does not install these packages into the existing
backend integrity job or add browser-suite duration.

## What the experiment established

The SDK's token-verifier interface fits a separate OTUI authorization service.
Its ASGI app publishes protected-resource metadata. A parent FastAPI application
must explicitly enter the SDK session-manager lifespan. OTUI's SPA catch-all and
metadata routes need deliberate routing order in production integration.

Authlib's framework-independent authorization-server core can process requests
through a small FastAPI/Starlette adapter. Its documented FastAPI integration is
an OAuth **client**, not a ready-made authorization server. The adapter, persistence,
consent and ownership logic remain OTUI work and require focused review.

Several defaults need explicit production policy:

- Restrict PKCE to S256 and require its challenge during authorization. Merely
  registering the generic CodeChallenge extension does not express that policy.
- Enable refreshed-token rotation; the generic refresh grant defaults to no new
  refresh token. Persist family revocation/reuse detection atomically; the probe's
  sequential in-memory rejection is not concurrency-safe family invalidation.
- Enforce resource binding during authorization, exchange and refresh. Authlib's
  generic OAuth grant alone does not establish OTUI's resource contract. Enable
  the MCP SDK's resource validation too.
- Use pre-registered public client metadata for the first supported client path.
  The probe does not implement dynamic registration or fetch client metadata URLs.
  Metadata advertises only the supported fixture endpoints and grants.

These are integration findings from the installed candidate sources and executable
probe. Reference documentation:
[SDK authorization](https://py.sdk.modelcontextprotocol.io/run/authorization/),
[ASGI mounting](https://py.sdk.modelcontextprotocol.io/run/asgi/),
[Authlib server/core overview](https://docs.authlib.org/en/latest/oauth2/index.html).
Version-specific behavior is checked by tests rather than assumed from latest docs.

## Reproduce without touching the application environment

From the repository root, choose a new temporary directory:

```sh
python3.11 -m venv /tmp/otui-oauth-probe
/tmp/otui-oauth-probe/bin/python -m pip install -r scripts/spikes/mcp_oauth/requirements.txt
/tmp/otui-oauth-probe/bin/python -m pip check
/tmp/otui-oauth-probe/bin/python -m pytest -c scripts/spikes/mcp_oauth/pytest.ini scripts/spikes/mcp_oauth -q --tb=short
```

No `.env`, Docker services, installed Hermes configuration, browser credentials,
provider/model call or application database is needed. The test fixture temporarily
allows insecure Authlib transport only for its disposable loopback HTTP server.
Do not enable that exception on a deployed authorization server.

## Remaining gate and next slice

Consent is simulated and all fixture state is in memory. There is one synthetic
owner/client; a fixture-wide revocation switch is not an implemented owner grant.
No claim is made for durable receipts, database atomicity, refresh races/family
reuse, grant isolation, browser/MCP token confusion, actual consent UI, TLS/proxy
behavior, restart persistence or real-host deployment. Add these against production
services, not by promoting the test adapter or its raw token dictionaries.

Local Hermes source inspection shows configurable pre-registration support. Its
installed client/login flow has **not** been run or modified; full Hermes acceptance
remains due with real consent. This SDK-client probe is not a substitute for it.
Independent-host interoperability also remains a release acceptance task.

Next implement additive persistent clients/grants/codes/token-family services,
canonical URL configuration and atomic lifecycle tests on disposable SQLite and
PostgreSQL. Follow with real browser consent, connection review/revocation and the
protected read tool. Do not mount incomplete OAuth endpoints or repurpose browser
JWTs/API keys. Continue the agreed Journal/Portfolio work after those foundations;
this experiment does not reduce the v4 minimum.
