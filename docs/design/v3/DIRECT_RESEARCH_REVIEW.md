# Factors and direct Intelligence Timeline

Continues merged #334. This v3 slice reviews `/equity/factors` and
`/equity/intelligence-timeline` as retained direct routes, preserving visibility,
API permissions and server behavior. Dedicated review covers 51 render entries,
all 32 primary tools and four shell-menu extras. Mutual Funds needs its own
workflow slice; calculators, remaining F&O/hidden routes, optional Mosaic and
broader host acceptance remain open. No release preparation.

## Factors

A labelled page-local US/India market selector, sector filter and retry controls
lead to keyboard-selectable ideas and a separate factor evidence response. Long
company/sector names wrap in a bounded keyboard-scrollable table; numeric columns
remain deliberately dense. Changing market/sector resets selection. Scoped query
keys keep old responses from replacing the current scope. Pending, empty and
failed list/detail reads are distinct; failed reads hide their cached result and
preserve the other independent result. A mismatched detail symbol is rejected.

Source inspection found the service returns `company_name`, `scores.rank`,
`scores.composite` and `scores.low_volatility`, including negative standardized
values. The page previously ignored some of these fields, treated missing scores
as zero and applied a conditional ×100 display transform with a 0–100 radar.
The TypeScript response shapes now describe those existing native fields while
retaining the older aliases. Values are shown exactly as returned; zero remains
zero and unavailable scores are explicit. A horizontal signed-score chart with
readable labels, real height and no animation supplements the exact-value list.
The tooltip uses theme colours with checked text contrast. Breakdown dates come
only from the detail response; a missing detail date does not borrow the idea
list's date. No scoring, ranking, financial model or backend calculation changes.

The page displays supplied ranks rather than inferring them from row indices.
Qualitative chips and ranking reasons appear only when supplied by the detail
response; a missing reason has an availability notice rather than a fabricated
top-quintile explanation. The legacy quintile=5 / limit=75 request remains, but
the current GET route does not accept quintile. Verify actual filtering in v5;
the UI no longer claims a guaranteed top-quintile selection policy.

## Direct Timeline

The full-page reader has a labelled draft symbol, explicit Load action, visible
applied symbol/toolbar market, retry and separate source-scope disclosure. Empty
drafts are rejected. Full source names, headlines and exact returned timestamps
wrap naturally; dates are not reformatted into an ambiguous month/day without
a year. Account-wide alert history is disclosed alongside symbol reads. Future
scheduled entries can sort ahead of past publication dates. The page requests
up to 40 entries and does not claim a complete or point-in-time event history.

The existing adapter now exposes an optional report with per-bucket HTTP/read
failures and an AbortSignal for the direct page. The existing exported array
function wraps that report without changing its projection, sorting, source
requests or return shape. Home/Cockpit keep their existing embedded component.
The direct page distinguishes partial source failure, all-source failure and
empty success, retains only successfully returned entries and hides old data on
failure/scope changes. Cancelled queries cannot replace a newly applied scope;
cache is discarded when the page unmounts. Raw provider error text is suppressed.

The adapter's six buckets are news, alerts, events, earnings, insider activity and
corporate actions. Model signals and validated runs are not fetched; the direct
page removes that unsupported promise. Only HTTP(S) source URLs become links.
Existing Add Alert and Open Screener navigation remains; no writes or execution
controls are introduced.

## Deferred functionality work

Recorded in TODO and the v5 roadmap: audit score/rank/percentile semantics,
quintile filtering, universes, computation dates, fundamentals/price coverage,
low-volatility mapping and explanation provenance. Audit Timeline market and
ownership mappings, differing date windows, mixed publication/event timestamps,
missing IDs, deduplication/order, malformed and embedded unavailable responses.
Read-failure disclosure does not establish successful source completeness or
durable news evidence. Home/Cockpit's broader embedded behavior remains separate.

## Verification

Ten added unit cases exercise native signed/zero/missing values, actual response
fields, failed cached evidence, mismatched symbols, local filters, empty results,
Timeline partial/total failures, unsafe links and backwards-compatible adapter
rows with cancellation signals. Eleven added browser journeys cover both pages
at 1440/1024/390, Factors at 4× CPU throttling, keyboard selection/scrolling,
scoped pending/late reads, retained Timeline drafts, failures and native 200% zoom.

```sh
npm --prefix frontend test -- DirectResearch.readable intelligence.sourceReport
PLAYWRIGHT_EXECUTABLE_PATH=/path/to/installed/chrome npm --prefix frontend run test:e2e:smoke -- --workers=1 direct-research-layout.spec.ts
node docs/design/v3/retained-source-audit.mjs --check
```

Host acceptance remains open. No live provider/model, private corpus, production
DB, deployment or real account mutation was used. Backend/API routes, models,
dependencies and navigation are unchanged; unrelated backend suites were not
rerun. User-owned workspace changes remain untouched.

Eighteen synthetic captures show actual internal scroll positions, rather than
claiming all content fits on one screen. Native zoom checks outerWidth/innerWidth
≈ 2 and visualViewport.scale = 1; screenshots use CDP to avoid CSS-sized clipping.

| Workflow | Overview | Full evidence / state | Native 200% |
|---|---|---|---|
| Factors | [1440px](evidence/research-factors-overview-1440.png), [1024px](evidence/research-factors-overview-1024.png), [390px](evidence/research-factors-overview-390.png) | [1440px](evidence/research-factors-evidence-1440.png), [1024px](evidence/research-factors-evidence-1024.png), [390px](evidence/research-factors-evidence-390.png), [pending scope](evidence/research-factors-pending.png), [failed read](evidence/research-factors-unavailable.png), [tooltip](evidence/research-factors-tooltip.png) | [View](evidence/research-factors-zoom.png) |
| Timeline | [1440px](evidence/research-timeline-overview-1440.png), [1024px](evidence/research-timeline-overview-1024.png), [390px](evidence/research-timeline-overview-390.png) | [1440px](evidence/research-timeline-sources-1440.png), [1024px](evidence/research-timeline-sources-1024.png), [390px](evidence/research-timeline-sources-390.png), [partial sources](evidence/research-timeline-partial.png) | [View](evidence/research-timeline-zoom.png) |

All 1,016 frontend tests / 165 files, production build and all 263 Chrome smoke
journeys pass. After the final tooltip/date refinements, ten affected unit cases,
a production rebuild and all eleven affected browser journeys pass again. Tooltip
text contrast is checked at ≥4.5:1 at all three widths. API-reference, surface,
production-mock, retained-source, review-link/JSON and whitespace guards pass.
The inventory remains 80 leaf routes / 78 entry files, four shells and 27
redirects. Original 39 audit probes/captures remain unchanged.
