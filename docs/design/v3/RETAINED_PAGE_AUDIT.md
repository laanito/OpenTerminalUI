# Remaining retained-page audit after #312

**Released:** v3.0.0 was published on 2026-12-02 after merged acceptance #363,
release-prep #364 and all final candidate checks. All 80 baseline entries and
optional default-off Mosaic have dedicated presentation reviews. See the
[acceptance record](RELEASE_ACCEPTANCE.md) and [released notes](../../releases/v3.0.0.md).
The implementation sequence below retains historical statuses; there is no open
v3 release gate. Documentation/blog close-out precedes v4 curated MCP discovery.

Baseline: `4109cf2`, merged #312, which the maintainer confirms works as intended.
The main workflow reviews are complete. There are concrete page-level gaps in
other retained tools, so v3.0 still needs implementation work before final
acceptance. This makes the existing [scope](SCOPE.md) explicit; it adds no product
features, providers, algorithms or execution capabilities.

## Current implementation progress

The [Paper/Sizer review](PAPER_SIZING_REVIEW.md), merged as #314, implemented the
first batch after #313 and brought dedicated work to 22 render entries. The
[Macro/FX review](MACRO_FX_REVIEW.md) adds four destinations: dedicated work now
covers 26 render entries, including 19 of the 32
tool destinations and three shell-menu extras. #315 is merged and its frontend
is maintainer-accepted; reported sample-data/F&O concerns are recorded for v5.
The [market-overview review](MARKET_OVERVIEW_REVIEW.md) adds Heatmap, Rotation and
ETF Analytics: 29 render entries now have dedicated work, including 22 of the 32
tool destinations and three shell-menu extras; #317 is maintainer-accepted.
The separate [Crypto review](CRYPTO_REVIEW.md) adds one render/tool destination:
30 render entries now have dedicated work, including 23 tools and three shell-menu
extras. #318 is merged and its frontend is accepted; non-live derivatives are a
v5 host finding. The [Dividends review](DIVIDENDS_REVIEW.md) brings dedicated work
to 31 render entries, including 24 tools and three shell-menu extras. Dividends
work is merged as #319/#320, with the legacy income issue recorded for v5.
The [Risk review](RISK_REVIEW.md) brings dedicated work to 32 render entries,
including 25 tools and three shell-menu extras; #321 is merged and accepted.
The [Correlation review](CORRELATION_REVIEW.md) brings dedicated work to 33
render entries, including 26 tools and three shell-menu extras. Correlation host
acceptance passed through #322/#323. The [Stat Lab review](STATLAB_REVIEW.md)
brings dedicated work to 34 render entries, including 27 tools and three shell-
menu extras; #324 is merged and maintainer-tested. The
[Pair Trading review](PAIR_TRADING_REVIEW.md) brings dedicated work to 35 render
entries, including 28 tools and three shell-menu extras. Pair Trading host
acceptance remains open; #325 is merged. The [MTA review](MTA_REVIEW.md) brings
dedicated work to 36 render entries, including 29 tools and three shell-menu extras.
MTA is accepted through #326, with its Home Research card merged as #327. The
[DOM review](DOM_REVIEW.md) brings dedicated work to 37 render entries, including
30 tools and three shell-menu extras; #328/#329 are merged, host acceptance open.
The [Backtesting console review](BACKTESTING_REVIEW.md) brings dedicated work to
38 render entries, including 31 tools and three shell-menu extras (#330 merged).
The [direct research review](BACKTESTING_RESEARCH_REVIEW.md) adds governance,
algorithm composition and optimization (#331 merged), reaching 41 render entries.
The [Account/About/auth review](ACCOUNT_AUTH_REVIEW.md) adds Account, both About
variants and the three auth forms. Dedicated work covers 47 render entries, all
32 primary tools and four shell-menu extras. Ordinary menu destinations are
covered. Other direct/secondary/hidden presentation, optional Mosaic and wider
acceptance remain. The separate [password security correction](PASSWORD_SECURITY_REVIEW.md)
is merged as #333; host acceptance remains separate. The
[direct Dashboard/Data Quality review](DIRECT_DASHBOARD_REVIEW.md) brings dedicated
work to 49 render entries, with menu coverage unchanged. Other direct/F&O/hidden
routes and broader acceptance remain. The
[Factors/direct Timeline review](DIRECT_RESEARCH_REVIEW.md) adds two more entries
(51 total), preserving menu coverage. Mutual Funds, calculators and remaining
F&O/hidden presentation still need review. The
[Mutual Funds review](MUTUAL_FUNDS_REVIEW.md) now covers its eight retained
sections (52 render entries total); calculators and remaining F&O/hidden routes
plus broader acceptance remain open. The separate
[fund ownership correction](MUTUAL_FUND_OWNERSHIP_REVIEW.md) adds account isolation
and explicit legacy recovery, merged as #337; host acceptance remains separate.
It does not add UI coverage or change route classifications. The
[standalone calculator review](CALCULATORS_REVIEW.md) covers Bond Analytics and
Option Greeks, bringing dedicated work to 54 render entries. Nine remaining F&O
modules, 17 hidden compatibility routes, optional Mosaic and broader acceptance
remain open; calculator model verification stays on v5. The
[F&O chain review](FNO_CHAIN_REVIEW.md) adds the entry route and shared shell
(55 reviewed render entries). Eight other F&O modules and 17 hidden compatibility
entries remain; optional Mosaic and broader acceptance are still open. The
[F&O analytics review](FNO_ANALYTICS_REVIEW.md) adds Greeks and OI Analysis
(57 reviewed render entries), leaving six F&O modules and 17 hidden entries,
plus optional Mosaic and broader acceptance. The
[PCR/heatmap review](FNO_PCR_HEATMAP_REVIEW.md) adds two entries (59 total).
Four F&O modules, 17 hidden entries, optional Mosaic and broader acceptance remain. The
[Expiry review](FNO_EXPIRY_REVIEW.md) brings dedicated coverage to 60 render
entries. The [Futures review](FNO_FUTURES_REVIEW.md) separates underlying history,
option markers and independent NFO lookup (61 reviewed entries), leaving Strategy,
Flow, 17 hidden entries, optional Mosaic and broader acceptance. The
[Strategy review](FNO_STRATEGY_REVIEW.md) adds explicit reviewed drafts and captured
payoffs (62 reviewed entries). The [Flow review](FNO_FLOW_REVIEW.md) makes derived
activity, native records and independently modeled summaries explicit (63 reviewed
entries). All retained F&O entry pages have dedicated slices; 17 hidden entries,
optional Mosaic and broader acceptance remain. The
[Relative Strength compatibility review](RELATIVE_STRENGTH_REVIEW.md) adds the
first hidden page (64 reviewed entries total). All 17 remain classified hidden;
16 need dedicated review, alongside optional Mosaic and broader acceptance. The
[Hotlists compatibility review](HOTLISTS_REVIEW.md) adds the second hidden page
(65 reviewed entries total), preserving its table tools. Fifteen hidden entries,
optional Mosaic and broader acceptance remain; classifications stay unchanged. The
[Insider Activity compatibility review](INSIDER_REVIEW.md) adds the third hidden
page (66 reviewed entries total), retaining query/table workflows while qualifying
currency and ingestion gaps. Fourteen hidden entries, optional Mosaic and broader
acceptance remain; no route is promoted. The
[Bonds compatibility review](BONDS_REVIEW.md) adds the fourth hidden page (67
reviewed entries total), qualifying all three source gaps and retaining readable
query/table/plot workflows. Thirteen hidden entries, optional Mosaic and broader
acceptance remain; classifications stay unchanged. The
[standalone Tape compatibility review](TAPE_REVIEW.md) adds the fifth hidden page
(68 reviewed entries total), retaining the shared tape while separating scoped
quote/history context. Twelve hidden entries, optional Mosaic and broader
acceptance remain; no route is promoted. The
[installation operations review](INSTALLATION_OPS_REVIEW.md) adds System Monitor
and Installed Plugins (70 reviewed entries total), preserving read-only stop
controls and backend administrator restrictions. Ten hidden entries, optional
Mosaic and broader acceptance remain; all classifications stay unchanged. The
[Portfolio Lab authoring review](PORTFOLIO_LAB_AUTHORING_REVIEW.md) adds its
definitions/leaderboard and blend-authoring pages (72 reviewed entries total),
retaining the installation-wide notice. Eight hidden entries, optional Mosaic
and broader acceptance remain; detail/report analytics are separate reviews. The
[Portfolio Lab reports review](PORTFOLIO_LAB_REPORTS_REVIEW.md) adds definition
detail and run-report inspection (74 reviewed entries: 63 non-hidden + 11 hidden).
Six hidden entries remain: four Model Lab pages, OMS simulator and Cockpit.
Optional Mosaic and broader acceptance remain; routes stay hidden and ownership
remains installation-wide. The
[Model Lab authoring review](MODEL_LAB_AUTHORING_REVIEW.md) adds its registry,
builder and leaderboard (75 reviewed entries: 63 non-hidden + 12 hidden).
Five hidden entries remain: Model Lab detail/report/comparison, OMS simulator
and Cockpit, plus optional Mosaic and broader acceptance. No route is promoted;
execution/model/ownership verification remains later functionality work. The
[Model Lab detail review](MODEL_LAB_DETAIL_REVIEW.md) adds experiment controls,
returned observations and run history (76 reviewed entries: 63 non-hidden +
13 hidden). Four hidden entries remain: Model Lab report/comparison, OMS simulator
and Cockpit, plus optional Mosaic and broader acceptance. Engine and ownership
verification remain separate; no route is promoted. The
[Model Lab report review](MODEL_LAB_REPORT_REVIEW.md) adds readable run analytics
and bounded Monte Carlo inspection (77 reviewed entries: 63 non-hidden + 14 hidden).
Three hidden entries remain: Model Lab comparison, OMS simulator and Cockpit,
plus optional Mosaic and broader acceptance. Host metric/simulation validity and
ownership remain functionality work; hidden classifications stay unchanged. The
[Model Lab comparison review](MODEL_LAB_COMPARE_REVIEW.md) adds submitted-scope
comparison, readable metrics and exact curves/scatter inspection (78 reviewed
entries: 63 non-hidden + 15 hidden). Two hidden entries remain: OMS simulator and
Cockpit, plus optional Mosaic and broader acceptance. Host comparability/Pareto
semantics and ownership remain functionality work; no route is promoted. The
[OMS simulator review](OMS_SIMULATOR_REVIEW.md) adds labelled decimal drafts,
bounded simulation feedback and readable independent Orders/Audit reads (79
reviewed entries: 63 non-hidden + 16 hidden). Cockpit is the only hidden entry
still awaiting dedicated review. Optional Mosaic and broader acceptance remain;
execution-model verification and backend authorization stay separate. The
[Cockpit review](COCKPIT_REVIEW.md) completes dedicated frontend coverage of all
80 baseline render entries (63 non-hidden + 17 hidden). Its independent source
panels preserve preset/focus/saved-view workflows without inferred data or signal
approval. All classifications stay unchanged. Optional Mosaic and broader
maintainer/host acceptance remain open; do not infer release readiness from
baseline route coverage. The
[optional Mosaic review](MOSAIC_REVIEW.md) now covers the remaining conditional
Backtesting workspace: all configured panels, validated saved IDs, readable
catalog/commands and responsive tiles with the existing wide splitter. Its build
flag stays off by default; a dedicated bounded CI check builds that branch once.
Baseline coverage remains 80 entries. Broader cross-surface/maintainer/host
acceptance and PR CI remain open before a release decision.
The [cross-surface acceptance report](RELEASE_ACCEPTANCE.md) now records 30
existing browser journeys, 71 selected SQLite/DDL backend tests and the refreshed
manual/gallery. Local review is complete; PR CI and maintainer release acceptance
remain open. This does not certify providers or a deployed PostgreSQL stack.
The counts and examples below describe the original audit baseline unless stated otherwise.
The source ledger tracks current entry files; the 39 original browser probes and
baseline screenshots stay unchanged.

## Route coverage

The reproducible [route ledger](RETAINED_ROUTE_LEDGER.md) and
[source JSON](evidence/retained-source-audit.json) enumerate the render leaves in
`App.tsx`, rather than treating every file in `pages/` as a shipped screen:

| Inventory | Count | Meaning |
|---|---:|---|
| Leaf render-route entries | 80 | 78 distinct entry files; `/` and `/home`, and the two Security Hub paths, share implementations. |
| Layout shells | 4 | Equity, F&O, Backtesting and Account. |
| Redirect entries | 27 | Bookmarks/aliases retain their existing destinations; these are not 27 new page redesigns. |
| `PRIMARY_NAV_ITEMS` destinations | 32 | Supported/configuration-gated tool list used by the navigation menu. |
| Shell-menu extras | 4 | Home, Notes, Saved views and Account, in addition to the 32 above. |
| Hidden compatibility render entries | 17 | Includes child routes under the hidden Portfolio/Model labs; not promoted by this audit. |

The mounted icon rail is a shorter, already reviewed workflow list. The full
navigation menu also exposes F&O and F&O heatmap links separately; their module
navigation is inside `FnoLayout`. Navigation metadata alone is not proof of
provider availability or page acceptance.

Twenty render entries have dedicated v3 page work: Home (`/` and `/home`), Stock
Detail, Security Hub (base and ticker), Portfolio, Screener, Watchlist, News,
Alerts, Journal, Brain, Notes, Settings, Workstation, Launchpad and its popout,
Chart Compare, Market Context and Saved views. Their evidence remains in the
individual reviews and Portfolio acceptance report. This covers 13 of the 32
listed tool destinations and three of the four shell-menu extras. A merged PR is
recorded as merged; host testing is claimed only where the maintainer supplied it.

The remaining **20 ordinary menu destinations** are the 19 listed below plus
Account. Other direct/compatibility pages receive a bounded review of their
retained UI and availability notices; they are not a reason to build dormant
features or advertise unclassified routes.

## Browser observations

[Raw browser measurements](evidence/retained-browser-audit.json) contain 39
initial-view probes: 13 routes at 1440/1024/390 × 1000. Fresh profiles, synthetic
JWTs and selected typed read fixtures are used. The probes inspect Forex,
Commodities, Economics, Dividends, Position Sizer, Paper, Risk, Backtesting, F&O,
Account, Login, Register and Forgot access.

Forex has synthetic cross rates, candles and long bank names; Dividends has three
calendar rows; Paper has a synthetic portfolio/position and empty order/trade
lists. Position Sizer uses its current calculator defaults. Other provider reads
are deliberately unavailable. Existing frontend fallback samples on Commodities
are the page's own labelled fallback, not successful provider fixtures.

No root document exceeded its viewport width. That does **not** establish that
content fits: the shell can clip a wider descendant. Selected observed examples:

| Surface/state | Observation | Required layout work |
|---|---|---|
| Forex at 390px | A visible page descendant has 717px content inside a 390px viewport; the cross-rate section has 704px content in 364px. The screenshot cuts off matrix columns. Matrix identities use 10px text and the instruction uses 11px. | Contain/name the matrix scroller or provide a narrow view; keep pair selection and full bank names readable. |
| Paper, synthetic portfolio | Ten visible inputs/selects have neither an associated label nor an accessible name. Create/order forms and the hotkey surface precede position review; several metadata labels use 10px. | Label scope, cash, quantity, prices and order options; group existing entry/review flows, retaining their simulation contracts. |
| Position Sizer at 390px | Primary field labels such as Account size and Entry price compute to 10px; long explanatory text is 11px. | Readable labels, units and result/input hierarchy across all existing sizing methods. Preserve formulas. |
| Backtesting at 390px | Asset/Market/Data TF/Start setup labels compute to 11px. This is an initial setup probe, not a completed run. | Readable setup and disclosed secondary controls, followed by populated run/result/error checks. |
| Login/Register/Forgot access | Login/register have small-label candidates and overflow candidates. Forgot access has three inputs without associated/accessibly named labels. | Review their actual shared auth components, wrapping and labelled entry/errors. Do not change authentication contracts. |
| Commodities/Economics/F&O/Risk/Account | Small-label candidates remain in their initial views. Unavailable services limit content examined. | Dedicated populated/configuration/error review before accepting each family. |

Small-text and overflow counts are inspection candidates. Dense numerical cells,
intentional local scrolling and decorative text need judgment; source utility
classes can be overridden. The source scan covers direct entry files only, so a
zero count does not clear descendant widgets (Login and Rotation illustrate why
that distinction matters).

All 39 probes completed without navigation/probe exceptions. The intentionally
503 API reads produced 30 `AxiosError` rejection events across authenticated
shell views; these are retained in the raw evidence, not presented as clean
functional runs or newly proved provider defects. No TypeError/ReferenceError
was observed in this sample. Fixed 1500ms observations can still contain loading
or retries. These are initial probes, not populated acceptance, interaction,
zoom, accessibility or live-provider certification.

- [Mobile Forex clipping](evidence/retained-forex-390.png)
- [Desktop Forex fixture](evidence/retained-forex-1440.png)
- [Desktop Paper forms and position](evidence/retained-paper-1440.png)
- [Mobile Paper](evidence/retained-paper-390.png)
- [Mobile Position Sizer labels](evidence/retained-position-sizer-390.png)
- [Mobile Backtesting setup](evidence/retained-backtesting-390.png)

## Remaining delivery batches

These are coherent review areas, not a promise of one PR per row. Split an area
when the existing components, fixtures or review size warrant it. Paper/Sizer,
[macro/FX](MACRO_FX_REVIEW.md), [market overview](MARKET_OVERVIEW_REVIEW.md),
[Crypto](CRYPTO_REVIEW.md) and [Dividends](DIVIDENDS_REVIEW.md) now have dedicated
implementation. The [Risk](RISK_REVIEW.md), [Correlation](CORRELATION_REVIEW.md),
[Stat Lab](STATLAB_REVIEW.md) and [Pair Trading](PAIR_TRADING_REVIEW.md) passes
follow. The [MTA review](MTA_REVIEW.md) then covers the four-chart workspace;
the [DOM review](DOM_REVIEW.md) follows. The [Backtesting console review](BACKTESTING_REVIEW.md)
now covers its main workflow (#330 merged), followed by the
[direct research review](BACKTESTING_RESEARCH_REVIEW.md) for governance/algorithm/
optimizer subpages. The [Account/About/auth review](ACCOUNT_AUTH_REVIEW.md) covers
row 7, including F&O About. The separate [password security correction](PASSWORD_SECURITY_REVIEW.md)
is merged as #333. The [Dashboard/Data Quality review](DIRECT_DASHBOARD_REVIEW.md)
adds two direct entries; continue with other direct/F&O/hidden presentation.

| Order | Retained area/routes | Acceptance focus |
|---|---|---|
| 1 · implemented | Paper `/equity/paper`; Position Sizer `/equity/position-sizer` | Explicit account/symbol/unit/cash labels; readable existing calculator methods; scope and review before secondary setup; retained drafts and honest action outcomes. No new order types, sizing formulas or execution. |
| 2 · implemented | Forex, Commodities, Economics, Yield Curve | Matrix/chart containment, long names, dates, visible current scope and existing provider/fallback disclosures. No new feeds or FX accounting. |
| 3 · implemented | Market Heatmap, Rotation, Crypto, ETF Analytics | Heatmap, Rotation and ETF Analytics (#317 accepted) followed by the separate Crypto review. Responsive plots/tiles, readable filters/legends and actual existing context; populated/failure states. Provider breadth stays unchanged. |
| 4 · implemented | Dividends, Risk, Correlation, Stat Lab, Pair Trading | Group scope/setup, readable long labels and local numerical scrolling; review existing outputs and unavailable states without altering analytics. |
| 5 · implemented | MTA `/equity/mta`; DOM `/equity/dom` | Useful chart/depth space, readable instrument/interval controls, keyboard/zoom and configured versus unavailable markets. Preserve existing route/provider contracts. |
| 6 · implemented | Backtesting `/backtesting`; direct Model governance, Algorithm framework, Portfolio optimizer | Readable setup and dated run/results, bounded inspection, busy/error/draft states. Include direct subpages without expanding their capabilities or promoting experimental tools. |
| 7 · implemented | Account, About, Login/Register/Forgot access | Shared auth/account fields, long names, status/error text and keyboard/zoom. No broker/account/security-feature redesign. |
| 8 · in progress | Remaining secondary/direct and hidden compatibility routes; Dashboard/Data Quality, Factors/direct Timeline, Mutual Funds and both standalone calculators implemented | Confirm visibility classification, readable retained content or configuration/unavailable notices and bookmarks. Do not restore retired product promises. |

Rows 1–7 cover the 19 unreconciled `PRIMARY_NAV_ITEMS` entries plus Account.
The complete list of those 19 is: Commodities, Forex, About, Heatmap, Dividends,
Paper, Position Sizer, Risk, Correlation, Stat Lab, Pair Trading, MTA, DOM,
Yield Curve, Economics, Rotation, Crypto, ETF Analytics and Backtesting.

At the original baseline, outside the 36 ordinary menu destinations, 23 unreviewed non-hidden direct
entries comprise auth (3), F&O modules (10), additional Backtesting pages (3),
Dashboard/Data quality/Factors/Intelligence timeline/Mutual funds (5), and Bond
analytics/Option Greeks calculators (2). Auth and additional Backtesting routes
are now covered in rows 6–7; F&O About is also covered through its shared variant. Row 8 includes the remaining direct tools and F&O module
pass, including its explicit market/provider notices. The other 17 entries are
already hidden compatibility routes listed with reasons in the ledger/JSON;
reviewing their presentation does not change that classification.

For every implementation slice: use realistic long/populated content, preserve
saved routes/state and existing calculation/write contracts, check 1440/1024/390
and actual 200% zoom, keyboard/focus, retained drafts and failed/late reads.
Table/chart numeric density can remain deliberate; names and required actions
must be readable. Keep functionality defects in the already deferred audit unless
a repair is necessary to preserve the UI being changed, and document that boundary.

## Reproduce and validation

No application source, dependency, API, schema or navigation changes in this PR.
Production build passes. Source extraction is syntax-aware and generated artifacts
pass `--check`; its 80 render leaves + 4 shells + 27 redirects reconcile with all
111 Route declarations in `App.tsx`. JSON parse, script syntax and whitespace
checks pass. Unchanged application unit/backend/full smoke suites were not rerun.
The browser audit is a disposable diagnostic, not a new CI acceptance lane.

```sh
node docs/design/v3/retained-source-audit.mjs
node docs/design/v3/retained-source-audit.mjs --check
VITE_API_BASE_URL=http://127.0.0.1:8010/api VITE_E2E_AUTO_LOGIN=0 npm --prefix frontend run build
npm --prefix frontend run preview -- --host 127.0.0.1 --port 4185 --strictPort
# In another terminal, use the path to an already installed Chrome executable:
AUDIT_APP_URL=http://127.0.0.1:4185 PLAYWRIGHT_EXECUTABLE_PATH=/path/to/chrome node docs/design/v3/retained-browser-audit.mjs
```

The browser script only permits a local HTTP preview, intercepts every API request,
blocks writes/models/WebSockets and non-preview origins, and uses fresh contexts.
The only external origin attempted in this run was the existing flag image host,
which was blocked. No API writes were attempted or performed; browser storage
changes were confined to disposable synthetic profiles. No live providers,
models, account data or production/deployment access are used.

Release preparation still requires the remaining page work, broader acceptance
checks and maintainer approval under the existing scope.
