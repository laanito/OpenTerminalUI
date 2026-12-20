# First OAuth/MCP connection

After merged #371, this slice adds an opt-in connection foundation: browser
approval/denial, owner connection review/revocation, resource discovery, Authlib
authorization-code/refresh dispatch and one protected SDK tool. It is not the
complete v4 research or management interface.

## What an agent can do now

Current addition: [zero-opening-cash base settings](BASE_CURRENCY_SETTINGS.md)
under separate `portfolio:base:write` plus account reading. Apply additive0038,
retain desired enrollment scopes, renew owner OAuth consent and refresh actual
worker discovery. No new environment variable; installed acceptance is pending.

Current addition: [reviewed currency repairs](CURRENCY_REPAIRS.md) under separate
`portfolio:currency:write` plus account reading. Apply additive migration0037,
retain desired enrollment scopes, renew owner OAuth consent and refresh actual
worker discovery. No new environment variable; installed acceptance is pending.
The full current workflow map is [TOOL_INVENTORY.md](TOOL_INVENTORY.md); earlier
foundation paragraphs below describe their original slice boundaries.

`connection_status` checks its own live authorization. The maintainer confirmed
Hermes authentication and this tool at `http://localhost:8019` on 2026-12-04.
Connection-only grants still permit no private research or financial authority.

The [Note ingestion workflow](NOTE_INGESTION.md) adds separately enrolled and
approved `notes:write`: external Note create/replace, revision inspection and
receipt recovery, with targeted post-commit indexing. Existing grants are not
expanded. The [Journal lifecycle](JOURNAL_LIFECYCLE.md) adds separately approved
editing and deletion permissions, both requiring Journal read access. Portfolio
funding/trades remain unavailable. The separately consented
[account metadata tools](PORTFOLIO_ACCOUNT_WRITES.md) support zero-cash creation,
name/mandate/benchmark edits and original receipt recovery only.

[Portfolio account reads](PORTFOLIO_READS.md) add separately enrolled and freshly
approved `portfolio:read`, with an explicit selected-account or all-current-and-
future choice. The three tools expose settings and recorded opening cash, not
current balances, holdings, ledger, reports or writes. Existing grants gain
nothing from deployment or discovery refresh; reconnect for this permission.

[Recorded holdings](HOLDINGS_READS.md) add `portfolio_holdings` and
`portfolio_holding_get` under additional `portfolio:holdings` consent, requiring
account reading and using the same account selection. Stored lot records/notes
are not ledger-replayed cost or current valuation. Existing grants gain nothing;
enroll the extra scope, reconnect and refresh discovery to use them.

Initial authorization URLs requesting holdings explicitly must include
`connection:read portfolio:read portfolio:holdings`. Discovery and Authlib use the
same public scope registry. Authorization failures log their fixed OAuth error
code only; access-log queries stay intentionally redacted, so a bare-looking
`GET /oauth/authorize` log does not establish that the agent omitted parameters.

[Recorded ledger reads](LEDGER_READS.md) add two transaction tools under
`portfolio:ledger` plus account reading, independently of holdings authority.
They expose native recorded rows/rationale, not balances, returns or durable
operation receipts. For explicit initial requests include
`connection:read portfolio:read portfolio:ledger`; existing grants need fresh
owner consent for the extra capability and refreshed worker discovery.

[Current Portfolio reports](PORTFOLIO_REPORTS.md) add `portfolio_report` under
new `portfolio:report` plus account reading, independently of raw holdings/ledger
permissions. This explicitly permits bounded market snapshot and dated-FX work,
shared current accounting totals and coverage evidence, with required reporting
currency. Old grants gain nothing; keep desired enrollment scopes, add the new
one, reconnect/approve accounts and reporting, then refresh discovery. No env or
migration change. Public registry and explicit initial consent share the current
scope list. This report does not verify complete history, regenerate AI answers or
change accounts/financial records.

[Account metadata writes](PORTFOLIO_ACCOUNT_WRITES.md) require additional
`portfolio:accounts:write` plus account reading and fresh owner/account consent.
New creation requires all-current-and-future-owned approval and always starts
with zero cash. Selected-account grants can edit metadata only. Read and financial
permissions do not silently imply this authority; the public registry and consent
support the current public scopes. Reconnect and refresh actual worker discovery after
retaining desired existing enrollment scopes and adding the new one. No env or
migration change. `portfolio_account_writes` identifies metadata capability while
`financial_writes` stays false for account editing alone. Currency edits, funding, trading and deletion are
not exposed; uncertain acknowledgements use the same operation ID with
`portfolio_account_operation_get` before any retry.

[Reviewed deletion](PORTFOLIO_DELETION.md) adds independent
`portfolio:accounts:delete` plus account reading, an expiring bounded source-content
review and original deletion receipts. Apply additive migration0034 before use;
no environment/dependency change. Keep desired enrollment scopes, add the new
one, reconnect/approve the intended accounts and destructive permission, then
refresh actual worker discovery. Public auth/decision/registry support all fifteen
scopes at that stage. `portfolio_account_deletes` and `financial_writes` become true for this
permission because it can remove accounts and holdings/ledger records. This does
not grant funding, trading or broker execution. Recovery requires the original
action's permission; editing alone cannot retrieve deletion receipts or vice versa.

[Recorded operations](PORTFOLIO_OPERATIONS.md) add `portfolio_operation_record`
and `portfolio_operation_get` under new `portfolio:operations:write` plus account
reading. This changes recorded cash/holdings with supplied trades/cash/opening
events, not broker execution or verified buying power. Apply manifest-only
migration0035; no env/dependency change. Keep desired enrollment scopes, add the
new one, refresh owner target consent and actual worker discovery. Public auth/
registry/decision support all sixteen scopes. `portfolio_operation_writes` identifies
this authority; `financial_writes` is true for operations OR destructive deletion.
Neither metadata editing nor read-only ledger scope authorizes operation recording.
Exact retries and uncertainty recovery use the SAME original ASCII operation ID;
manifest version1 is not an account/ledger clock. Corrections/repairs remain separate.

The [public market tools](MARKET_TOOLS.md) add catalogue resolution and quotes,
requiring an explicitly enabled `market:read` client ceiling plus fresh owner
consent. Existing grants are never expanded automatically. That document contains
upgrade steps and the exact supported-data boundary. The earlier internal
`research:read` storage contract does not authorize either public market tools or
private research. [Daily history](HISTORY_TOOLS.md) adds a separate opt-in
`market:history` scope; [technical observations](TECHNICAL_TOOLS.md) use separate
`market:technical` consent, explicitly including source history. Older grants gain
no new authority. Legacy Notes keys and
browser REST authentication remain separate. The first
[private Note search](NOTE_RESEARCH.md) requires distinct `research:notes` consent;
its `private_research` connection flag reports approved private reads, not blanket
authority. [Journal reads](JOURNAL_READS.md) require independent `journal:read`
consent. Consult the live capability list; neither scope grants Portfolio access,
synthesis or financial writes, and Journal consent does not expand Note search.

## Host setup (explicit opt-in)

Deploy the usual migration/build first, including `0026_oauth_consent`. Configure
these settings in the host's `.env`, then recreate the backend normally:

```dotenv
OPENTERMINALUI_MCP_ENABLED=1
OPENTERMINALUI_MCP_ISSUER=https://terminal.example
OPENTERMINALUI_MCP_RESOURCE=https://terminal.example/mcp
OPENTERMINALUI_MCP_LOOPBACK_HTTP=0
```

This first integration uses the application's **same public origin**, an issuer
without a path/trailing slash and the fixed `/mcp` resource. The proxy must preserve
the configured Host and Authorization headers, support the protocol's HTTP methods,
route `/oauth/*`, `/.well-known/*`, `/mcp` and `/api/oauth/*` to the backend, and
provide public HTTPS. Metadata never trusts arbitrary forwarded URLs. Origin checks
currently permit this same origin and native/server clients with no Origin header;
arbitrary cross-origin browser MCP hosts are not a supported profile yet.

Enroll the public client from the trusted backend host. For Compose:

```sh
docker compose exec backend python -m scripts.register_oauth_client \
  --client-id hermes --name Hermes \
  --redirect-uri http://localhost:49199/callback
```

This writes client metadata only, issues no secret and creates no user grant.
Use a unique client ID and the exact callback that the client will use. Dynamic
registration, client-secret authentication and client-metadata URL fetching are
not advertised. Client enrollment is not exposed as a tool or public API.

For explicit local development only, use matching `http://127.0.0.1:PORT` issuer/
resource values and `OPENTERMINALUI_MCP_LOOPBACK_HTTP=1`. Do not enable the generic
`AUTHLIB_INSECURE_TRANSPORT` bypass. Missing/invalid enabled configuration fails
startup. Disabled protocol endpoints report unavailable rather than serving the
SPA shell as a false success.

## Client and owner workflow

Configure a Streamable HTTP OAuth client with the resource URL, the registered
public client ID, its fixed callback and `connection:read`. A candidate Hermes
configuration, based on the installed client's documented pre-registration path:

```yaml
mcp_servers:
  otui:
    url: https://terminal.example/mcp
    auth: oauth
    oauth:
      client_id: hermes
      scope: connection:read
      redirect_host: localhost
      redirect_port: 49199
```

Run `hermes mcp login otui` where the callback is reachable from the approving
browser. No client secret or copied browser token is needed. The maintainer has confirmed this initial Hermes connection path. New tool scopes
and wider client/TLS/proxy combinations still need their own acceptance.

The owner signs in to OTUI, sees the registered client/callback and scope, names
the connection and explicitly approves or denies it. Sign-in preserves the pending
request URL. **Settings → Agents** lists only that owner's grants and can revoke
one. Expired/invalid requests must restart from the agent. Unknown approval outcomes
must not be retried blindly: a successful approval is single-use.

Browser APIs use real signed login tokens, including a password-version binding;
test/dev auth flags and legacy API keys cannot approve connections. Existing
browser sessions can refresh/sign in to receive the new binding. Verified password
changes and host recovery revoke existing grants, consume owned pending approvals,
and prevent an old browser token from approving a new grant after reset. Existing
non-OAuth browser access tokens retain their normal expiry behavior.

## Protocol and security boundaries

| Path | Contract |
| --- | --- |
| `/.well-known/oauth-authorization-server` | Configured issuer metadata; disabled host returns unavailable. |
| `/.well-known/oauth-protected-resource/mcp` | SDK protected-resource discovery. |
| `/oauth/authorize` | Validates registered client, exact callback, resource, state and S256; persists an expiring browser-bound request. No automatic approval. |
| `/oauth/token` | Form-encoded public-client code exchange/refresh delegated to the atomic store. |
| `/oauth/consent?request=…` | Signed-in browser UI; no code or access token is stored by this page. |
| `/api/oauth/*` | Strict browser status, review/decision, bounded owner grant list and revocation. Listed in generated REST reference. |
| `/mcp` | SDK Streamable HTTP, separately authenticated, with live revalidation in the tool. |

Request IDs, browser-cookie digests, owner binding and CSRF digests are persisted;
review alone grants no authority. Decision consumes the request, creates the grant,
issues the code and writes audit in one transaction. Replays, concurrent approvals,
wrong browsers/users and stale password versions cannot create another grant.
Pending storage is capped per pre-registered client, with expired requests removed
on admission. Code/token lifecycle guarantees remain in [STORAGE.md](STORAGE.md).

Protocol bodies/queries are bounded, ambiguous parameters rejected, bodies have a
read deadline, and Host/Origin checks use explicit configuration. Consent/metadata
responses use no-store/no-referrer and frame protection. Protocol query strings
are redacted before application access logging; reverse proxies and client callback
servers must also redact OAuth queries and never log Authorization/cookie/body
credentials. The service worker bypasses OAuth, discovery, MCP and callback URLs,
with a cache-version bump clearing previous shell caches.

## Validation and release boundary

Development checks include an actual SDK client over disposable loopback HTTP,
persisted browser approval, structured tool calls, refresh and revocation; negative
owner/browser/CSRF/origin/bounds/token cases; password-change and concurrent consent
checks; Chrome journeys at 1440/390px; and worker-cache regression checks. Synthetic
browser UI fixtures and SDK HTTP tests are distinct from an installed Hermes login.
The lifecycle/connection suite is included in guarded disposable PostgreSQL CI;
no local production database or host deployment is used.

This remains an opt-in foundation, not a v4 release claim. Initial local Hermes
authentication is maintainer-confirmed; new-tool and wider client/TLS/proxy
acceptance, client disable administration, lifecycle/audit retention
and scheduled cleanup, admission/rate policy and broader scope consent UX still
need closure before wider exposed-service release. Then add protected research
and the agreed Journal/Portfolio management workflows with their own mutation
receipts, revisions, audit and safe correction contracts.
