# F&O expiry dashboard review

Following merged #342, this v3 slice reviews `/fno/expiry`. Dedicated coverage
reaches 60 render entries. Futures, Strategy and Flow remain, alongside 17 hidden
compatibility entries, optional Mosaic and broader maintainer acceptance. No
release preparation. The [US/EU provider rebuild](../v5/PCR_US_EU_REBUILD.md)
stays on v5; this is frontend presentation/state handling only.

## Returned basket, explicit scope

The dashboard endpoint accepts no symbol/expiry parameters. The view now says
it is a returned provider basket with source-selected expiries, rather than
market-wide or selected-expiry analytics. The selected symbol chooses a local
record; the workspace expiry is shown separately and does not filter this source.
Changing either context does not trigger a redundant global-basket request.
A missing symbol record is an explicit absence, not perpetual loading copy.
Multiple records for the selected symbol withhold the ambiguous summary while
keeping the returned rows inspectable.

Primary fields use readable persistent labels and full returned numbers. Days
remaining, IV, max-pain strike and PCR preserve supplied zero; missing data is
“Not supplied,” with no inferred neutral service label. Strikes use native units:
no per-row currency/market metadata is returned, so the previous hardwired INR
conversion is removed. Source dates/days are shown as returned, without a new
calendar model or assumed intraday freshness. Support/resistance details are
disclosed and distinguish missing arrays, empty arrays and numeric zero.

The named, keyboard-focusable comparison region keeps every readable returned
record rather than hiding the selected row and limiting others to ten. Full
symbol/service labels and fractional strikes remain available in the deliberately
wide numeric table. Inspect buttons change workspace symbol focus and expose
selection state; they do not change the source-selected expiry or place orders.
The selected summary stays full width above this secondary table.

## Read states and model boundaries

Existing query key, endpoint, successful array contract, 60-second stale time
and 60-second polling remain. Explicit refresh is disabled while pending;
automatic error retries are disabled. Failed cached reads hide both prior summary
and prior comparison rows. The frontend adapter rejects a malformed collection
instead of silently treating it as empty. Genuine empty results, malformed rows,
absent symbols and duplicate selected records have distinct states; a late
response is interpreted against the latest workspace symbol.

The old max-pain price-gravitation claim and hardcoded bullish/overbought PCR
legend are removed. Returned levels/service labels remain inspectable as service
outputs. Coverage details disclose absent observation-time/currency metadata and
upstream missing/error-to-zero limitations; this UI cannot recover missing
provenance. No backend, schema, provider, formula, dependency or permission change.
Other F&O module implementations remain separate from this acceptance.

## v5 findings / remaining frontend work

The server still starts its basket with NIFTY/BANKNIFTY plus a small snapshot-
universe subset, picks expiries itself, clamps invalid/past expiry days to zero
and omits per-row time/market/currency/degraded metadata. Audit basket selection,
US/EU routing, dates, availability and IV/PCR/max-pain/level calculations as part
of retained-functionality repair; do not infer global/live coverage from fixtures.

The next Futures frontend review needs its own scope check: its current main
history request uses the stock-history helper with an underlying symbol and no
selected-contract expiry, alongside a separate legacy NFO lookup/stream. The UI currently presents that combination as live futures.
Do not silently relabel underlying candles as contract prices or imply that an
NFO contract panel supplies US/EU futures. No Futures code is changed here.

## Verification

Twelve UI cases plus one adapter case cover native/zero/missing values, global
request scope, selected-symbol changes, ignored workspace expiry filtering,
all rows, pending/late reads, independent global expiry availability, absence,
duplicates, malformed payloads/rows and failed refresh/retry.
Five new browser journeys combine 1440/1024/390, keyboard inspection, all records,
read states and native 200% zoom; adjacent PCR/heatmap journeys run alongside.
Fixtures are synthetic; no live provider, production DB, deployment, snapshot
storage or financial mutations are exercised. Host acceptance stays open.

All 1,111 frontend tests in 174 files, production build and ten affected/adjacent
Chrome journeys pass. After the final summary layout refinement, thirteen affected
unit/adapter cases and all five Expiry journeys pass again. The explicit pending
assertion also passes in a CI-mode state journey. API-reference, surface inventory,
production-mock, retained-source, Markdown-link/JSON and whitespace guards pass.
Full browser discovery is 309 journeys; broad execution remains in the unchanged
three-shard CI gate and was not repeated locally for this isolated slice. Backend
source is unchanged; unrelated backend suites were not rerun. User-owned workspace
changes are preserved.

Seven synthetic captures retain actual viewport/internal scroll positions. Native
zoom checks outerWidth/innerWidth approximately 2 with visualViewport.scale = 1;
CDP captures avoid CSS-sized clipping. They do not claim all rows fit at once.

| Workflow | Desktop / intermediate | Narrow / state |
|---|---|---|
| Selected record | [1440](evidence/fno-expiry-selected-1440.png), [1024](evidence/fno-expiry-selected-1024.png) | [390](evidence/fno-expiry-selected-390.png), [native 200%](evidence/fno-expiry-zoom.png) |
| All returned records | [Basket and keyboard selection](evidence/fno-expiry-basket-1440.png) | [Absent symbol](evidence/fno-expiry-absent.png), [failed refresh](evidence/fno-expiry-failed.png) |

## PR #343 CI follow-up: Portfolio zoom fixture

The reported shard-3 failure was in the existing Portfolio native-zoom journey.
Its CI trace showed POST `/api/auth/refresh` returning 405 (the read-only fixture
blocks writes), followed by navigation to `/login`. The manual browser context
seeded an access JWT expiring in year 2100. That creates an out-of-range browser
refresh-timer delay and can trigger an immediate refresh/logout race.

Use a one-hour relative expiry, as other zoom fixtures do, and assert that no
refresh request occurs and the journey stays on the Portfolio route. Keep the
actual 200% Chrome zoom measurement, keyboard review and all existing bounds
assertions. No timeout increase or production authentication/layout change.
All four Portfolio acceptance tests pass in CI mode (17.4s), plus three extra
native-zoom repeats (14.9s), using installed Chrome. Broad app/backend suites are
not rerun for this test-only correction. Existing review captures remain historical.
