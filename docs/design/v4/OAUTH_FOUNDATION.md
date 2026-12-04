# v4 OAuth foundation

Maintainer decision, 2026-12-03, after merged #368: **OAuth from the outset**.
The private static-agent-credential alternative is not the first v4 connection
profile. This selects authentication direction; the architecture and delivery
contracts below are the proposed implementation baseline, not shipped behavior.

The [compatibility experiment](COMPATIBILITY.md) records the first executable
SDK/Authlib integration evidence and candidate pins. It keeps runtime dependencies
unchanged and lists the remaining production consent/storage/client gate.
The [persistent storage slice](STORAGE.md) implements lifecycle services and an
additive migration; HTTP/consent/client acceptance is still pending.

Current connection work is documented in [CONNECTION.md](CONNECTION.md): opt-in
consent, revocation and the narrow `connection:read` tool. Earlier slice boundaries
below describe their implementation stage, not the current complete status.

## Connection experience

An external client connects to the installation's remote Streamable HTTP MCP
endpoint. Discovery directs the owner to OTUI sign-in and a consent page showing
the client, requested capabilities, and portfolio restrictions. Approval creates
a named, revocable agent grant. The client exchanges an authorization code using
PKCE and obtains credentials for this MCP resource. Subsequent permitted work
runs unattended, with refresh where authorized. New authority requires consent;
refresh never expands a grant. Refusal leaves no usable new authorization.

The owner can inspect connections and revoke one without changing the browser
password or breaking unrelated agents. A client registration identifies software;
a grant identifies one owner's authorization. Neither is an administrator role.
The existing Notes API keys and browser login keep their current contracts.

## Fit with the current application

- `backend/equity/routes/auth.py` authenticates local users and issues browser
  token pairs. `backend/auth/jwt.py` has no MCP audience/grant contract, and the
  browser refresh table is not an agent grant/token store. Reuse trusted user
  identity and password verification, not those tokens as MCP credentials.
- `backend/auth/middleware.py` guards `/api`, not `/mcp`. MCP needs a separate
  verifier and authorization context. Its tokens must also be rejected by browser
  REST authentication; separation works in both directions. Dev-auth toggles
  must not enable an anonymous remote MCP path.
- `backend/main.py` serves API and frontend from one application. Same-installation
  authorization/consent is a practical baseline for local-account hosts; evaluate
  a maintained authorization-server implementation and its ASGI/storage fit before
  choosing a package. Do not assume a library's FastAPI OAuth *client* integration
  implements its authorization server. A new external identity provider is not
  assumed or required by the maintainer's OAuth choice.
- `docker-compose.yml` currently has no canonical OAuth issuer/resource settings.
  Add explicit externally visible URLs and reverse-proxy guidance in runtime work.
  Validate issuer/resource configuration and trusted hosts/proxies. Never construct
  security metadata or redirect targets from arbitrary forwarded headers.

## Protocol and storage contracts to implement

| Area | Proposed contract |
| --- | --- |
| Discovery | Protected-resource metadata and an authentication challenge pointing to it; authorization-server metadata describing only implemented endpoints/capabilities. Bind tokens to the configured MCP resource. |
| Authorization | Authorization-code flow with S256 PKCE, validated registered redirect URI, bounded request lifetime, client/resource/scope binding and single-use code redemption. Preserve client state; include issuer identification. No implicit or password grant. |
| Consent | Browser-authenticated, explicit approval/denial of the server-validated request and grant targets. Bind the consent submission to the initiating browser/owner and pending request; protect against CSRF, replay and consent substitution. An OAuth query string alone cannot authorize a grant. |
| Client enrollment | Pre-registration is a valid initial client path; test the actual Hermes client's ability to configure it. Assess Client ID Metadata Documents for wider client onboarding, with bounded fetches and SSRF controls before advertising support. Do not enable unrestricted dynamic registration just to make discovery appear automatic. Report tested client/protocol coverage explicitly. |
| Access tokens | Dedicated MCP token format/verifier. Prefer high-entropy opaque tokens stored as digests, with short expiry and authoritative grant/owner/client/resource checks on every request. Browser access/refresh tokens and existing API keys are invalid here. Exact lifetimes are configuration/design work, not inherited browser defaults. |
| Refresh | Separate hashed refresh-token families, rotation and reuse detection, bound to client, grant and resource. Atomically consume/replace a token; concurrent attempts cannot mint independent active descendants. Lost refresh acknowledgements need a documented client recovery path. |
| Grant lifecycle | Owner-scoped list/detail/revoke and consent; permissions intersect current owner authority and selected account restrictions. Check revocation/current scope on access and refresh. Revocation invalidates the grant's token families and future calls, including cached receipt lookup. |
| Persistence | Additive SQLite/PostgreSQL-safe tables for clients, pending authorization/consent, grants, codes and token families, plus necessary lifecycle audit. Store token/code digests, expiry and consumed/revoked state; enforce single-use transitions with database constraints/atomic updates, not process memory. |
| Deployment | HTTPS for remote installations; any loopback development allowance must be explicit and narrow. Origin/Host handling, CORS, proxy routing and issuer/resource paths need real HTTP acceptance. Secrets, tokens and authorization codes must stay out of URLs used for browser login, analytics and broad logs; redact OAuth callback/code logging too. |

Token expiration/revocation stops new calls. Define how long-running responses
recheck authority and terminate delivery after revocation; do not promise it can
undo an already committed mutation. The shared mutation receipt contract remains
necessary independently of OAuth.

## First implementation gate and delivery order

1. Verify and pin a maintained MCP SDK and authorization-server integration against
   Python 3.11, current FastAPI/Pydantic, and an actual client. Exercise discovery,
   PKCE, resource binding and refresh in a disposable spike. Record supported
   protocol revisions and enrollment; do not infer compatibility from latest docs
   or from a successful unauthenticated SDK demo.
2. Implement persistent OAuth/grant foundations, explicit URL configuration,
   migration/rollback notes and focused negative/concurrency tests. Unfinished
   connection surfaces stay disabled; metadata must not advertise missing flows.
3. Deliver browser consent plus connection review/revocation and a minimal protected
   MCP read tool end to end. This is the first usable foundation slice, with no
   financial mutation exposure. Consent must show requested permissions clearly;
   a generic Connect button cannot silently approve all future tools.
4. Extend the agreed workflow inventory in dependency order: protected research,
   shared mutation receipts/revisions/audit and Notes ingestion, then complete
   Journal and Portfolio management. OAuth does not replace domain permissions,
   correction semantics or write validation.

These are implementation dependencies, not fixed PR or release counts. Missing
client capabilities should be documented and addressed within the selected OAuth
path, rather than silently falling back to a static key.

## Acceptance evidence

Use disposable SQLite and PostgreSQL data with two owners and an actual HTTP
client. Cover approved/denied/expired consent; PKCE, redirect, resource and client
mismatches; code reuse; refresh races/reuse; scope escalation; expired/revoked
tokens; changed owner authority; account restrictions; cross-owner reads and grant
management; browser/MCP token confusion; spoofed Host/proxy metadata; and absence
of secrets in logs. Restart between authorization, redemption and calls to prove
that state survives. Test proxy/public-URL behavior without deploying to production.

Exercise a complete connection, read, refresh and revoke with Hermes where
available, plus an independent OAuth-capable MCP client before claiming general
interoperability. A hand-written HTTP happy path is not that acceptance.

## Sources and status

Official references checked 2026-12-03:
[MCP HTTP authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization),
[client enrollment](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration),
[transport overview](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports),
[OAuth security BCP](https://www.rfc-editor.org/rfc/rfc9700.html), and
[official Python SDK](https://github.com/modelcontextprotocol/python-sdk).
These inform this design; no dependency/protocol pin or conformance claim follows
from citing them. No runtime, permission or schema change is made by this document.
