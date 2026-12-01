# Portfolio Lab authoring review

Following merged #353, this v3 slice reviews two hidden authoring routes:
`/equity/portfolio/lab` (definitions and leaderboard) and
`/equity/portfolio/lab/blends` (blend registry/builder). Dedicated review reaches
72 render entries: 63 non-hidden plus nine hidden. All 17 remain classified
hidden; eight still need dedicated review: Portfolio Lab detail/report, four
Model Lab entries, OMS simulator and Cockpit. Optional Mosaic and broader
acceptance remain; this is not release preparation.

The authoring registries form one workflow. Run execution and report analytics
need a separate inspection pass; following an existing link or passing a baseline
report-render test does not accept those pages. The installation-wide ownership
notice is retained unchanged, with readable type scoped to these two callers.
Definitions/blends/runs are not account-isolated, so no general-menu/Home
promotion or integration authority is added.

## Saved configurations first, disclosed builders

Saved definitions and blends use full-width adaptive cards with wrapped names,
methods, descriptions and full metadata. A single record uses available width;
multiple records form columns where space permits. Definition details disclose
ID, benchmark, dates, tags and creation metadata. Blend details disclose model
keys, saved weights and reported parameters. Zero remains distinct from missing
weight/metric values. No fallback row or synthetic saved configuration substitutes
for empty/failed retrieval.

Creation forms are disclosed below each registry. Definitions label every name,
text, symbol/date, policy and fraction input; compact controls and longer universe/
description fields are grouped separately. Maximum asset weight and cash buffer
are explicitly fractions (0.25 means 25%). Defaults, rebalance/weighting choices,
API fields and normalization of symbols/tags are retained. Ordered calendar dates,
non-empty name/universe, finite fraction values and existing bounds are checked
before POST. Blank numeric drafts are not coerced to zero.

The displayed definition market matches the existing request mapping: NSE/BSE/
NYSE/NASDAQ pass through; other contexts map to the default NASDAQ. EU/CRYPTO
fallback is explicit when applicable. Default benchmarks follow market changes;
a custom benchmark is retained. The independent leaderboard still requests US or
India. These inherited mappings do not establish wider provider support.

Blend Builder retains its six model keys, both blend methods, add/remove rows and
per-strategy JSON objects. Every input has a visible label. Relative input weights
remain normalized to sum to one before saving; the preview exposes that conversion.
Empty/non-finite/negative weights, a zero total, no strategies or invalid JSON
objects fail visibly with drafts intact. Zero individual weights remain valid when
the total is positive. JSON arrays, null/scalars and non-finite numeric literals do
not silently become object parameters or serialized null numbers. Model-specific
parameter semantics are not validated here. Stable row keys retain remaining
strategy values when another row is removed. Keyboard Add focuses the new model;
Remove returns focus to Add Strategy.

## Explicit creates and independent registries

A small authoring helper provides a synchronous duplicate-submit guard, captured
payload, disabled fields during a create and focused completion/error feedback.
Drafts are kept after success or failure. Returned IDs produce explicit saved
record references; there is no automatic run, holding, transaction or order action.
Unconfirmed/failed creates use generic feedback rather than printing backend/
provider details. The UI does not automatically resubmit; users are told to inspect
the registry before manually retrying an uncertain request. Existing API-client
auth refresh behavior remains unchanged; backend idempotency is not certified.

A successful create cancels an older registry query before invalidating/refetching
it. This handles creation while the initial registry read is still pending; a
pre-save response cannot become the final list after a successful save. The
transport itself is not claimed to be aborted. Request completion and subsequent
registry failure are separate states: a failed list read does not resend a POST
or relabel a confirmed create as a failed write.

Definitions, blends and leaderboard each have explicit loading, refresh, failed/
unreadable, empty and populated states. Cached failures hide prior records/scores
without losing authoring drafts. Registry read errors do not hide healthy scores
or vice versa. Query keys keep late leaderboard results scoped to the requested
market. Native tables remain horizontally scrollable and focusable; full fields
stay available at mobile widths and actual native 200% zoom.

## Leaderboard fields and limits

The previous UI treated recency and governance as numbers, producing NaN/zero-like
output for the service's reported date and governance_state string. The revised
view shows those actual fields, with chronological local recency sorting and
labelled service-state sorting. Missing values sort last. CAGR/drawdown retain
fraction-to-percent display; other finite scores retain native precision up to
12 decimals. Missing fields are not replaced with zero or the request's market.
Existing run-report links are preserved and encoded.

Sorts operate on returned rows only. The existing endpoint defaults to at most 50
preselected runs and its candidate-window/market filtering can limit coverage.
The service's governance_state is derived from run success/error status; it is not
independent approval. Neither the UI labels nor successful form saves certify
model construction quality, executable constraints or investment results.

The v5 functionality audit must verify parameter/constraint feasibility, blend
execution semantics, scoring/window/market selection, server zero-versus-missing
normalization and status-derived governance, plus data/provider/currency/benchmark
provenance and legacy market fallback. List helpers can normalize malformed
envelopes to empty arrays before callers receive them; frontend row validation
cannot reconstruct lost context. Ownership isolation remains a separate requirement
before wider exposure. Local authoring links do not change general menus. No
backend/API/schema/model/dependency or permission change is included, and no live provider, production database or real run engine
was accessed.

## Verification

- All 1,247 frontend tests across 187 files pass. Fourteen new authoring tests plus
  four retained lab page cases cover labelled scope/payloads, fraction/date/JSON
  validation, zero/missing values, actual recency/state fields, independent cached
  failures, saved-request/list-failure separation, duplicate guards, late reads,
  preserved drafts and dynamic-row/feedback focus. The existing baseline test now
  stubs leaderboard reads instead of reaching a local server.
- Production TypeScript/Vite build passes as part of browser setup.
- Seven installed-Chrome journeys pass: six new authoring journeys spanning
  1440/1024/390px, uncertain creates/read failures, an older initial-read race,
  post-save list failure, and native 200% zoom across both forms; plus the retained
  compatibility flow through the report bookmark and blend creation. Its fixtures
  now intercept all API/WebSocket traffic and open the disclosed builders. This
  baseline report visit is not dedicated report analytics acceptance.
- API reference, surface inventory (87 families / 497 operations), production
  mock and retained source inventory guards pass. All 361 smoke tests across
  76 files are discoverable; broad browser execution remains CI's three shards.
- Local documentation-link, changed JSON and whitespace guards pass. Unrelated
  backend suites, broad browser execution and actual model/ownership acceptance
  were not performed.

New fixtures accept only the two exact synthetic definition/blend POST paths;
other writes are rejected and no run endpoint is invoked. They model a create
that persists before a failed response, slow writes/reads and failed follow-up
retrievals. Native zoom writes nothing. The retained flow uses controlled fake
responses; it does not contact a backend or execute strategies. Synthetic auth
checks rendering only. Chrome's optional installation prompt is suppressed in the
new fixture. No browser/dependency installation or CI timeout increase was needed.
Only one browser job runs at a time with application/test sources frozen during it.

## Captured states

These are synthetic captures at actual viewport/internal scroll positions. Long
numeric tables remain deliberately scrollable, not clipped by the page. A capture
does not show every record/field simultaneously. Shell placeholders/disconnected
transport reflect interception rather than a live market check.

| State | Capture |
| --- | --- |
| Definitions and returned leaderboard | [1440px](evidence/lab-definitions-1440.png), [1024px](evidence/lab-definitions-1024.png), [390px](evidence/lab-definitions-390.png) |
| Labelled definition builder | [1440px](evidence/lab-definition-builder-1440.png), [1024px](evidence/lab-definition-builder-1024.png), [390px](evidence/lab-definition-builder-390.png) |
| Saved blend parameter inspection | [1440px](evidence/lab-saved-blend-1440.png) |
| Relative weights and JSON builder | [1440px](evidence/lab-blend-builder-1440.png), [1024px](evidence/lab-blend-builder-1024.png), [390px](evidence/lab-blend-builder-390.png) |
| Independent definition/score failures | [Capture](evidence/lab-definitions-failed.png) |
| Blend read/validation failures with kept draft | [Capture](evidence/lab-blends-failed.png) |
| Native 200% Chrome zoom | [Definition form](evidence/lab-definition-zoom.png), [Blend form](evidence/lab-blend-zoom.png) |
