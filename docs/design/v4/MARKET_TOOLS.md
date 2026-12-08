# Public instrument research through MCP

After merged #372, the maintainer confirmed Hermes authentication and the
connection check at `http://localhost:8019`. After merged #374, the maintainer's
2026-12-05 Hermes report also confirms listing resolution and exact-ID Apple/BTC
quotes, including explicit partial adapter metadata. The index/coverage findings
below remain open; this report does not establish a database repair.

## Available tools and authority

| Tool | Input | Result |
| --- | --- | --- |
| `connection_status` | None | Live grant/client identity and the tools allowed by this grant. |
| `instrument_resolve` | `query` (1–80 characters), optional `market` context, `limit` (1–20, default 10) | Public catalogue candidates, exact canonical IDs, listing metadata and bounded continuation indicator. |
| `instrument_quote` | One exact `canonical_id` returned by resolution (up to 192 characters) | A reported quote observation, or typed missing/unsupported/unavailable status. |

Market tools require **both `connection:read` and `market:read`**. There is no
private Notes, Brain, Journal, Portfolio, trading or model authority in this scope.
Existing grants stay unchanged. Tool discovery is filtered to the live grant, and
invocation independently checks permission before and after the operation. A
revocation or ceiling change while provider IO is running suppresses its result.
In-process/stdio access does not bypass the HTTP authorization context.

Annotations identify these as reads; annotations are not the enforcement mechanism.
The server uses the pinned SDK's public `list_tools`/`call_tool` methods, with
negative and actual-HTTP acceptance tests. No arbitrary HTTP, SQL, provider URL,
endpoint name or free-form action is accepted as a tool argument.

## Upgrade an already registered Hermes client

Deploy the merged image normally. **No new `.env` variable or schema migration is
needed.** On the trusted backend host, explicitly enable the client scope ceiling:

```sh
docker compose exec backend python -m scripts.register_oauth_client \
  --client-id hermes --update-scopes \
  --scope connection:read --scope market:read
```

This changes only the client's permission ceiling, not callbacks, names or existing
grants. For new registrations, the existing registration command also accepts
repeated `--scope` flags; omission retains the connection-only default. The ceiling
update flag requires explicit scopes and rejects name/callback changes.

Then start a fresh owner-approved connection:

```sh
hermes mcp login otui
```

On the consent page, check **Allow public market research** before approving. The
checkbox appears only if the host enabled that scope. It defaults off for a
connection-only request. Client configuration may list
`scope: connection:read market:read`, but the SDK's initial discovery can select the
minimum connection scope instead; configuration alone does not grant market access.
The owner can explicitly choose this optional permission at approval, and the token
response reports the actual granted scopes. Refresh never widens the grant.

The existing connection-only setup still works. Old grant records remain until
revoked/expired; use Settings → Agents to review or revoke them. Reload/restart the
Hermes session's MCP tool list after login as needed. Its installed CLI login path
was source-checked for fresh authentication; this slice did not modify or run the
maintainer's client configuration or deployment.

## Try the workflow

Ask the agent to resolve `Apple`, inspect the candidate listings, and quote one by
its exact returned `canonical_id`. For crypto, resolve `BTC-USD` with the `CRYPTO`
context; for EU equities, resolve `SAP.DE` with `EU`. Market context **ranks rather
than filters** results. Similar names and multiple venues remain candidates; the
server never silently chooses a listing for an ambiguous symbol.

Resolution uses the application's shared catalogue ranking, with its bounded
200-row candidate working set. `has_more` refers to additional ranked catalogue
matches beyond the requested result limit, not exhaustive worldwide coverage. It
makes no live search request, writes no discovery rows and fetches no quote. Empty
catalogue and catalogue failure are distinct from a populated catalogue with no
matches. The host's existing instrument seed/refresh workflow supplies the data.

Resolution preserves the listing metadata/vendor identities returned by that
search. It does not reload each candidate by primary key: a later catalogue
change must not turn the entire search snapshot into `catalogue_unavailable`.
Quotes still independently require the exact ID to exist at quote time.

Quote lookup requires a persisted ID and an explicit valid Yahoo mapping from that
record. Bare ticker input does not trigger classification guessing as a substitute
for resolution. The existing shared quote chain handles the provider request, and
the returned symbol must match that mapping exactly. Equity/ETF/crypto are supported.
The 2026-12-08 compatibility fix also admits catalogue type `futures` with an
explicit Yahoo-native `=F` mapping, including `CL=F`, `GC=F` and `SI=F`. Their quote
chain skips equity classification (including FMP profile lookup), adapters and
Kite/NSE. It preserves existing quote priority: Yahoo quotes, then FMP quotes,
then Yahoo chart metadata when both quote sources are unavailable. Each receives
the exact provider mapping; a working FMP quote is not bypassed by chart metadata.
Missing mappings, provider-symbol mismatches and missing unit/time metadata retain
their existing explicit failure/partial states. Other futures symbol formats,
other asset types and NSE/BSE venues remain unsupported. Futures history and
technical evidence are not enabled by the quote fix.

These are provider-reported ticker prices, not contract notionals or verified
expiry/roll/multiplier specifications. No contract sizing or position P&L is derived.
Existing `market:read` approval suffices; no new scope, reauthentication, environment
variable or migration is needed. After #386 the maintainer reports installed Hermes
acceptance for CL=F, GC=F, SI=F and a SPY regression control. No private book values
are copied into repository evidence; regression coverage uses synthetic data.

## Interpretation and failure semantics

- `status` distinguishes `available`, `partial`, `not_found`, `unsupported` and
  `unavailable`. Missing or invalid price is `null`, never a zero placeholder.
  Positive finite prices are required for these initial instrument types.
- `price_unit` is the provider's reported native unit. It is not replaced with the
  catalogue currency or converted. `GBp` remains pence, distinct from `GBP`.
  A missing/different unit is explicit in `issues`.
- `quote_time` is populated only from supported upstream timestamp fields.
  `quote_time_semantics` distinguishes `provider_market_time` (e.g. Yahoo) from
  `provider_update_time` (CoinGecko), or `unavailable`. Adapter `ts` can mean
  retrieval time, so it is never promoted to provider time.
  `retrieved_at` is the retrieval check; `freshness` is always `not_established`,
  not a live-feed or simultaneous-market claim.
- The shared parser identifies direct `yahoo`, `yahoo_chart`, `fmp`, etc. Known
  crypto adapter responses now retain actual `coingecko` or `yahoo` provenance.
  A generic adapter without explicit supported upstream metadata remains `adapter`,
  with its provider unestablished and the corresponding issue. No provenance is
  invented from the configured chain or from an adapter's fresh `ts` value.
- Quote IO has a 15-second total timeout; error/timeout/mismatch states contain
  fixed issue codes rather than raw provider exceptions or credential-bearing URLs.
  Database sessions close before provider IO. There is no LLM call or new provider.

## REST versus MCP quote metadata

The 2026-12-08 follow-up addresses lost BTC adapter provenance. The existing crypto
adapter still tries CoinGecko before Yahoo. It now requests
`include_last_updated_at=true` and preserves that field as provider **update time**,
not an exchange trade timestamp. See the [CoinGecko simple-price contract](https://docs.coingecko.com/reference/simple-price).
Yahoo fallback retains its actual `regularMarketTime`; unrelated returned symbols
are rejected, and missing symbol identity is not used to establish a market time.
Missing, invalid, naive or implausibly future provider times remain missing. Known
provider identity can still be returned when its time is missing, with partial
coverage; no current time or catalogue value fills the gap.

The REST `/api/v1/quote/{symbol}` route already generated its `meta.timestamp` at
response time and set `meta.source=openterminalui`. Those fields are retained for
compatibility; they never established upstream freshness. The response now adds
explicit timestamp meaning and the same provider-time interpretation used by MCP:

| Field | Meaning |
| --- | --- |
| REST `meta.timestamp`, `timestamp_semantics=response_generated_at` | When OTUI generated this response, not market/update time. |
| REST `meta.source=openterminalui` | API wrapper identity, not the upstream provider. |
| REST `meta.quote_source` / MCP `source` | Actual supported provider when preserved, otherwise opaque adapter/unknown. |
| REST `meta.quote_time` / MCP `quote_time` | Supported provider timestamp, or null. |
| `quote_time_semantics` in both APIs | Provider market time, provider update time, or unavailable. |
| MCP `retrieved_at` | Retrieval check, separate from the provider timestamp. |
| `freshness=not_established` in both APIs | No assertion of live, synchronized or sufficiently current evidence. |

Legacy adapter `ts` and REST data shapes remain available. No existing grant needs
reauthentication; refresh MCP discovery for the additive result schema. There is no
new scope, environment variable, dependency, provider or migration. The two APIs
make separate retrievals, so this is semantic parity, not a simultaneous-price
snapshot guarantee. Synthetic provider/adapter/fetcher/REST/MCP and SDK tests pass;
installed crypto provider acceptance remains unresolved after merged #387. Hermes
reported a source-enum rejection for `coingecko`; the merged schema and a fresh SDK
discovery accept it, while the old cached schema reproduces that rejection. Refresh
the affected client's discovery/worker connection and check the deployed schema;
this requires no new OAuth consent. No successful installed retest is reported yet.

Responses are current observations, not durable research captures, advice or
repeatable historical evidence. No private source is indexed or changed by them.
The next [bounded daily history tool](HISTORY_TOOLS.md) has its own explicit
`market:history` permission. Technical observations and private research remain
later curated tools; the full v4 Journal/Portfolio finish line is unchanged.

## Validation and release boundary

Offline service tests cover listing candidates, ranking context, exact identity,
USD/EUR/GBp, missing metadata, invalid/zero/non-finite values, timeouts, malformed
inputs and unsupported records. The actual SDK OAuth HTTP client tests both old
and freshly consented grants, tool discovery/calls, input bounds, token refresh,
client ceiling isolation and revocation during a result. Chrome journeys exercise
explicit desktop market opt-in and mobile connection-only consent; frontend cases
also cover permission reduction and unknown-scope rejection.

No production data, provider/model, deployment or installed-agent configuration is
used for these checks. The existing guarded PostgreSQL lane includes the extended
connection suite; its actual CI result remains pending. Earlier broader release
gates (TLS/proxy/client acceptance, admission policy, retention/cleanup and client
administration) remain open rather than being implied complete by these tools.

## Diagnosing catalogue failures and coverage

The first installed-agent market test exposed a redundant candidate reload raising
`KeyError`. Removing that reload restores Apple/BTC resolution in a read-only
process against the same catalogue. Unexpected search failures now log only their
exception class; client results still contain fixed issue codes, without database
details. Regression coverage models a listing disappearing between search and
reload, and verifies that a later quote still validates current identity.

The host also has a separate PostgreSQL catalogue index inconsistency. Within one
read-only, repeatable-read transaction, the default `instrument_master_pkey` index
scan missed existing public catalogue IDs while a forced sequential scan found
them; no duplicate canonical-ID groups were found. This is not an OAuth failure
or evidence that those rows are absent. The code change avoids the redundant
lookup but does **not** repair the index; other exact-ID lookups can still fail.
The underlying cause of the index inconsistency has not been established.

For host maintenance, first take the normal database backup and review the
affected table/index. PostgreSQL documents [REINDEX as the recovery method for an
inconsistent index](https://www.postgresql.org/docs/16/sql-reindex.html). For this
confirmed public-catalogue primary key, the proposed targeted command is:

```sql
REINDEX INDEX CONCURRENTLY public.instrument_master_pkey;
```

Run as the appropriate database operator outside a transaction block. Concurrent
rebuild still consumes resources and takes locks during parts of the operation;
it is a separate host operation, not a startup action, migration or MCP tool.
Recheck the same indexed/sequential lookup results afterward. No reindex, data
rewrite, deployment or provider fetch was performed during this investigation.

`SAP.DE` was independently confirmed absent from the current host catalogue;
`SAP` returned US listings, which must not be presented as the German listing.
The `EU` context ranks available rows rather than sourcing missing coverage.
Review the host's existing EU population workflow if that listing is required;
MCP resolution deliberately has no live-search/write fallback.
