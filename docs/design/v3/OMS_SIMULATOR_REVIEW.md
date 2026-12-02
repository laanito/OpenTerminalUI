# OMS simulator review

The hidden simulator now labels its draft, supports decimal asset quantities and
separates returned simulation feedback from Orders and Audit Log retrievals.
Full identities, reasons, timestamps and payloads replace pipe-separated tiny text.

Coverage reaches **79 render entries: 63 non-hidden + 16 hidden reviewed**.
All 17 hidden classifications stay unchanged. Cockpit is the only hidden entry
still awaiting dedicated review. Optional Mosaic and broader maintainer acceptance
remain; no release prep.

## Behavior and boundaries

- The simulated-only boundary stays explicit: the existing order endpoint records
  internal simulations, never broker orders or Paper portfolio updates. Global
  restrictions/stops remain administrator-managed; no new controls expose them.
- Labelled Symbol, Side and Quantity fields preserve BUY/SELL/LONG/SHORT choices
  and the existing `simulate_fill: true` payload. Quantity means asset units, not
  cash. A finite positive decimal is accepted; empty/nonpositive values and blank
  symbols are rejected before submission, preserving drafts. Symbols are trimmed
  and uppercased for the request without guessing a market or currency.
- A synchronous duplicate guard freezes the submitted draft while waiting. A
  confirmed response shows the returned order identity/status and optional fill
  details, including precise quantities/prices and actual zero cost. Rejected
  records show their full reported reason without inventing fill details or
  conflating a rejection with a failed HTTP request.
- Failed/unconfirmed submissions clear the previous response, keep inputs and
  explain that a simulated record may already exist. Orders and Audit Log refresh
  after either outcome; the page never automatically resubmits the simulation.
  Confirmation survives a failed follow-up retrieval, so list failure does not
  masquerade as submission failure. Response identities/payload echoes are checked.
- Orders and Audit Log load and refresh independently. Failed/unreadable reads
  clear their old rows without suppressing the other list or changing an already
  confirmed outcome. Older reads cannot overwrite post-submission refreshes.
- The view is keyed by signed-in account and role. Switching users or audit scope
  discards old drafts, pending feedback and read state; late completions from the
  previous account cannot restore them. A signed-out view makes no private reads.
- Orders are user-scoped by the existing backend. Audit is broader than OMS;
  administrators can receive installation-wide events while other accounts receive
  their own. The UI describes that scope without changing backend authority.
- Readable, keyboard-scrollable tables retain full IDs, native symbols, fractional
  quantity, order type, limit price, status, rejection reason and returned timestamp.
  Audit includes event/actor/entity identities and complete nested payloads. Missing
  values stay missing; zero prices/costs are not converted to missing. Timestamps
  remain reported strings without inventing timezone metadata.
- The service defaults to up to 100 rows per read; the UI labels the returned-page
  coverage and does not imply a full-history export. It preserves all rows actually
  returned instead of silently slicing audit rows again on the client.

## Functionality work remains separate

No backend, schema, dependency, API helper, permission or execution-model changes
are included. The route remains hidden, and no new navigation promotes it.
Fixtures never invoke a real simulation, quote provider or production database.

v5 must verify native symbol/market routing, quote provenance/currency and stale
quote handling. Current pre-trade checks use a rough market-cap/price ADV proxy
and compare order notional against it; verify units and participation semantics.
The maximum-position check is order notional rather than aggregate held exposure.
Simulated fills use a resolved price and zero cost; side/inventory, execution,
slippage and fee assumptions need functional acceptance. No UI success state
certifies those models or live execution readiness.

Orders, fills, status changes and audit events currently commit in separate steps.
Atomicity, partial persistence, idempotency and recovery after failed requests need
host verification. Fill ownership/access through its parent order also needs
functional audit. Existing list helpers normalize malformed envelopes to empty
arrays before page-level row validation; review normalization centrally. Host
role enforcement and data isolation require actual backend acceptance; synthetic
fixtures establish only frontend behavior.

## Validation and captures

- All **1,323 frontend tests across 193 files** pass. Ten new simulator cases
  cover exact payload/decimal quantities, precision and missing/zero values,
  independent reads, invalid drafts, duplicates, rejected outcomes, uncertain or
  foreign responses, failed follow-up retrievals, older-read rejection and account/
  role changes. All returned audit rows remain inspectable beyond the default page.
- Production TypeScript/Vite build passes as part of browser setup.
- **Six installed-Chrome journeys** pass across 1440/1024/390px and native 200%
  zoom. Coverage includes keyboard order/focus, native horizontal table scrolling,
  precise response/payload fields, invalid/empty/malformed data, rejection feedback,
  duplicate/uncertain simulations, old-read races, failed follow-up reads and the
  administrator audit-scope description.
- API reference (87 families / 497 operations), surface, production-mock and source
  inventory guards pass. All **402 smoke tests / 82 files** are discoverable;
  broad browser execution remains CI's unchanged three shards.
- Local documentation-link, changed JSON and whitespace guards pass. Unrelated
  backend suites and actual quote/model/authorization enforcement were not exercised.

Every API/WebSocket is intercepted; only the exact synthetic order POST is allowed
in the new fixture. Restricted-list, global-stop, Paper and broker writes are not
allowed. Sources/tests stayed frozen during each browser run, with only one browser
job at a time. No browser/dependency installation or timeout increase was needed.

## Captured states

Synthetic captures show actual viewport/internal scroll positions. Long tables
scroll in their labelled regions; screenshots do not expose every column at once.
Order IDs, native symbols and rejection reasons receive wider columns to reduce
excessive wrapping. Disconnected shell transport is fixture state, not a live
provider check.

| State | Capture |
| --- | --- |
| Labelled draft and simulation boundary | [1440px](evidence/oms-simulator-draft-1440.png), [1024px](evidence/oms-simulator-draft-1024.png), [390px](evidence/oms-simulator-draft-390.png) |
| Returned order/fill precision | [1440px](evidence/oms-simulator-response-1440.png), [1024px](evidence/oms-simulator-response-1024.png), [390px](evidence/oms-simulator-response-390.png) |
| Readable order records | [1440px](evidence/oms-simulator-orders-1440.png), [1024px](evidence/oms-simulator-orders-1024.png), [390px](evidence/oms-simulator-orders-390.png) |
| Full audit fields and payloads | [1440px](evidence/oms-simulator-audit-1440.png), [1024px](evidence/oms-simulator-audit-1024.png), [390px](evidence/oms-simulator-audit-390.png) |
| Rejected simulation | [Capture](evidence/oms-simulator-rejected.png) |
| Confirmed response with failed list reads | [Capture](evidence/oms-simulator-confirmed-read-failed.png) |
| Unconfirmed response with inspectable persisted record | [Capture](evidence/oms-simulator-unconfirmed.png) |
| Native 200% Chrome zoom | [Draft](evidence/oms-simulator-zoom.png), [Administrator audit](evidence/oms-simulator-audit-zoom.png) |
