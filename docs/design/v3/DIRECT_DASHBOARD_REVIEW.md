# Direct Dashboard and Data Quality

Continues merged #333. This v3 slice reviews `/equity/dashboard` and
`/equity/data-quality` as retained direct routes, without adding navigation or
promoting their support status. Dedicated work now covers 49 render entries,
all 32 primary tools and four shell-menu extras. Other direct/F&O/hidden routes,
optional Mosaic and broader host acceptance remain open; no release preparation.

## Dashboard

Actual returned S&P 500, NASDAQ and Dow Jones index points replace status-derived
“LIVE” cards. Missing values remain unavailable; an empty `marketState` array does
not establish S&P quotes, a connected feed or active vendor fallback. Retrieval
checks are identified separately from quote freshness. The existing polling and
query keys remain; index, deals, earnings and calendar reads fail independently.
Failed reads hide prior values and offer explicit retry without exposing raw
provider diagnostics. The page does not change scope with the toolbar market;
its introductory copy makes that retained boundary visible.

NSE bulk deals retain ten-row display, native INR/display-FX formatting and
fractional units. The client name wraps in a wide, bounded keyboard-scrollable
table; short headings, symbols and sides stay on one line. The page reports
returned/visible counts, rejects incomplete trade fields instead of inventing a
BUY side or zero price, and treats an embedded server error as unavailable.

Earnings retains the eight-event limit and seven-day request window, captured
once per mount. Full quarter labels, exact returned dates and result counts wrap
readably. The legacy calendar has no connected live source; its empty result does
not claim no events are scheduled. Returned entries remain inspectable. Movers
has an availability notice. Independent columns group related content without
waiting for a taller neighboring report to finish before the next panel.

## Data Quality

The admin health/backfill endpoints currently return fixed example responses.
The old presentation implied measured health, incidents and running background
jobs. A prominent reference notice and explicit example labels replace those
claims. Metrics, full issue descriptions, long task names and numerical progress
remain readable; a progress bar has an accessible task label and exact value.

The same two GET endpoints remain administrator-protected by the server; no
re-sync/write controls or permissions are added. Independent queries distinguish
pending, access-denied, malformed, failed and empty responses. Retrying one does
not hide the other's confirmed result. Failure clears prior displayed data.
Queries consume abort signals and discard cache on unmount; a late response from
the previous mount cannot populate the next view. The browser test waits for the
actual destination to mount before releasing its held response.

## Deferred service work

Recorded in TODO and the v5 roadmap: replace/verify fixed admin telemetry and
backfill jobs; audit NSE bulk-deal fields, currency and configured availability;
verify quote freshness and earnings/calendar coverage. The legacy calendar and
movers still have no connected source. This slice adds no providers, models,
financial calculations, schema, dependencies, execution or routing changes.
Deterministic browser fixtures establish presentation, not live service behavior.

## Validation and evidence

Nine focused unit cases cover real/missing index values, cached failures, loading,
long report content, example provenance, independent admin reads, malformed/empty
responses and failed-refresh clearing. Ten added browser journeys cover populated
1440/1024/390 layouts, keyboard scrolling/refresh, failure/empty/malformed reads,
actual unmount/late response and native 200% Chrome zoom.

Run with the already installed Chrome; do not install browser dependencies:

```sh
npm --prefix frontend test -- DirectDashboard.readable DataQualityDashboard.readable
PLAYWRIGHT_EXECUTABLE_PATH=/path/to/chrome npm --prefix frontend run test:e2e:smoke -- --workers=1 direct-dashboard-layout.spec.ts
node docs/design/v3/retained-source-audit.mjs --check
```

Host acceptance is open. No live provider/model, private corpus, production DB,
deployment or real account mutation was used. Backend source is unchanged;
unrelated backend suites were not rerun. User-owned workspace changes are untouched.

Fourteen synthetic viewport captures show real internal scroll positions, not a
claim that entire reports fit on one screen. Native zoom checks measure
outerWidth/innerWidth ≈ 2 and visualViewport.scale = 1; CDP captures avoid CSS-sized
full-page clipping.

| Workflow | Desktop / intermediate | Narrow / inspection | Native 200% |
|---|---|---|---|
| Dashboard | [1440px](evidence/direct-dashboard-1440.png), [1024px](evidence/direct-dashboard-1024.png) | [390px](evidence/direct-dashboard-390.png), [failed reads](evidence/direct-dashboard-unavailable.png) | [View](evidence/direct-dashboard-zoom.png) |
| Data Quality | [1440px](evidence/direct-quality-1440.png), [1024px](evidence/direct-quality-1024.png), [issues](evidence/direct-quality-issues-1440.png), [tasks](evidence/direct-quality-tasks-1440.png) | [390px](evidence/direct-quality-390.png), [issues](evidence/direct-quality-issues-390.png), [tasks](evidence/direct-quality-tasks-390.png), [access failure](evidence/direct-quality-access-failed.png) | [View](evidence/direct-quality-zoom.png) |

All 1,006 frontend tests / 163 files pass; nine affected unit cases pass again
after final table/cache refinements. Production build and all 252 installed-
Chrome smoke journeys pass on final source. API-reference, surface-inventory,
production-mock, retained-source, review-link/JSON and whitespace guards pass.
The source inventory remains 80 leaf routes / 78 entry files, four shells and
27 redirects; the original 39 browser probes/captures remain unchanged.
