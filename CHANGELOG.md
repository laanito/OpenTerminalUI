# Changelog

All notable changes to this fork are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project aims to
adopt [Semantic Versioning](https://semver.org/spec/v2.0.0.html) from `1.0.0`.

## [Unreleased]

### Documentation
- Propose separate consent, review, atomic profile transition and receipt
  recovery for dependent Portfolio corrections. No new tool or grant is active.
- Record installed MCP captured-frontier correction acceptance, correct the
  zero-opening creation example and audit ordering/identity prerequisites for
  dependent-history correction. No new replay writer or grant is enabled.
- Record installed funded-account MCP acceptance and audit the next Portfolio
  operation-correction contract: effect capture before guarded void/amend, with
  no new financial writer or permission enabled.

### Added
- Private profile 2 Portfolio frontier corrections preserve original ordering
  references through voids and same-placement amendments. Public tools and
  grants remain unchanged. No account enrollment or migration is included.
- Portfolio migration 0045 stores private reconciliation evidence. Internal
  checks verify the v1 and v2 prefix, both capture chains and original outcomes
  after source deletion. No account enrollment or broader correction is enabled.
- Internal read-only Portfolio simulation for a single captured void or
  same-placement amendment. It verifies the original replay and reports changes
  to FIFO allocations and native lots. No broader write permission is enabled.
- Portfolio migration 0044 reserves original ordering references for future
  history corrections. Internal v2 capture, FIFO, accounting and history use
  the recorded profile. Existing accounts keep v1 and no account is enrolled.
- Internal bounded inspection of original captured Portfolio suffixes, with exact
  in-memory transition proof, active-membership filtering and ordering diagnostics.
  No replay, write approval, new public tool/scope/migration or installed test.
  The next ordering contract selects new identities with original-order provenance.
- Separately consented MCP captured-frontier operation correction: review, guarded
  void/amend and retained original-outcome recovery under
  `portfolio:operations:correct` plus account/ledger reads. Amendment also needs
  recording permission. Renew OAuth and refresh worker discovery; existing0042/
  0043 only. Full synthetic acceptance requires no manual Portfolio setup.
- Internal guarded void/amend of captured Portfolio operations at the current
  reversible frontier, with exact lot restoration, atomic explicit replacement,
  retained original outcomes and unchanged independent research references. Apply
  additive migration `0043_portfolio_corrections`. No public correction route,
  MCP tool or new grant is enabled; dependent-history coverage remains pending.
- Retain bounded private before/after effects for new shared REST/MCP Portfolio
  operations, including exact touched lots and sale allocations. Apply additive
  migration `0042_portfolio_op_effects` before new recording. Oversized/invalid
  capture is explicitly unavailable; old rows are not backfilled. No correction
  tool, new scope, OAuth refresh or public response change.
- MCP positive-opening account creation under separate
  `portfolio:accounts:funded:create` consent. Captures explicit native opening
  money atomically with original receipts, enabling fully remote funded-base
  testing without manual Portfolio setup. Zero-only creation grants stay unchanged.
- Separately consented MCP funded-account reporting-base changes and original
  receipt recovery under `portfolio:base:funded:write` plus account reading. Original
  opening money and native rows are preserved. Apply existing0041, renew OAuth
  and refresh tool schemas; ordinary zero-opening permissions stay unchanged.
- Internal guarded funded-account base settings with retained original opening-unit
  audit. Apply additive migration `0041`; no monetary conversion or source rewrite.
  Ordinary settings and existing MCP grants retain their limits; funded tools
  require the separate permission described above.
- Expose validated opening-cash unit provenance separately from current accounting
  base in account detail/primary reads and Portfolio settings. Legacy unknown units
  stay null; no conversion, new write authority or migration. Refresh MCP schemas.
- Separately consented MCP opening-cash recovery and original-outcome lookup under
  `portfolio:cash:evidence:write` plus cash-evidence/account reads. Flat guarded
  inputs, atomic audit/receipts and original before/after evidence; no amount/base
  edit, funding event or FX. Renew OAuth and refresh discovery; existing0040 only.
- Read-only MCP `portfolio_opening_cash_review`, with independent
  `portfolio:cash:evidence` plus account-read consent. Bounded legacy eligibility
  and current recovered provenance, source guards and delivery rechecks; no
  recovery writer. Renew OAuth and refresh discovery after enrolling the scope.
- Internal audited recovery of legacy opening-cash evidence, preserving creation
  capture, balances and native rows. Separate recovery revisions and retained
  original outcomes feed accounting/report/history with explicit `recovered`
  provenance. Apply additive migration `0040`; no backfill or public recovery
  route/tool/scope is enabled. Refresh cached MCP report schemas after deploy.
- Preserve creation-time opening-cash amount, currency and timestamp as internal
  metadata for new accounts. Apply additive migration `0039`; existing accounts
  remain unknown without inferred backfill. Funded base edits remain blocked.
- Separately consented MCP base-currency review, revision-checked settings and
  original-outcome recovery for accounts with zero recorded opening cash.
  Native cash/trade/holding/fee records remain unchanged; funded opening balances
  stay blocked. Apply additive migration `0038`, enroll `portfolio:base:write`
  and renew OAuth consent; see the [contract](docs/design/v4/BASE_CURRENCY_SETTINGS.md).
- Separately consented MCP review and repair of recorded holding cost currencies
  and independent transaction amount/fee currencies, with required source guards,
  recorded reasons and durable original-outcome recovery. No FX conversion or
  automatic paired ledger/lot changes. Apply additive migration `0037` and renew
  OAuth consent for `portfolio:currency:write`; see the
  [contract](docs/design/v4/CURRENCY_REPAIRS.md).

### Fixed
- Keep Journal analytics tooltips inside the plot area on narrow screens, with
  wrapped labels and stable placement instead of horizontal page overflow.
- Value Portfolio opening cash from validated recorded origins across accounting,
  reports and history. Label legacy assumptions, withhold cash-dependent totals
  for inconsistent capture, and use matching units for annualized capital.
  MCP report provenance is additive; refresh client output schemas after deploy.
- Forward embedding model, dimension hint and fallback settings from Compose to
  the backend. A configured embedding model no longer silently becomes the default
  model inside Docker. Recreate the backend after environment changes and reindex
  Brain if its embedding model/backend changes.
- Reject Portfolio base-currency edits that would silently relabel nonzero or
  invalid recorded opening cash. Preserve all settings on rejection and explain
  recovery in the browser without losing the draft. Converted reporting remains
  available separately; no balances or financial rows are converted or rewritten.
- Historical Portfolio FX requests now cover calendar-range boundaries and the
  permitted prior close, for both individual and batched valuations. A six-month
  chart cannot silently exclude an otherwise available acquisition-date rate.
- Corporate-event lookups keep the resolved listing instead of trying India
  suffixes after an empty calendar; futures/FX/indices/crypto skip company-event
  providers. Snapshots can recover a matching Yahoo chart's reported quote when
  quote feeds fail, preserving its actual currency and missing daily-change data.

## [3.0.0] - 2026-12-02

A frontend overhaul across retained workspaces, guided by readable labels and
useful space: chart-first instrument research, operation-first consolidated
Portfolio, full-width private/saved evidence and responsive specialist tools.
All 80 baseline render entries and optional default-off Mosaic have dedicated
presentation reviews. Provider/functionality gaps remain explicit for v5; v4
builds the curated OTUI MCP interface. See the [release notes](docs/releases/v3.0.0.md)
for scope, upgrade requirements and validation limits. Published on 2026-12-02
from merged #364 (`59ab9f7`) after all final candidate checks passed.

### Security
- Scope mutual-fund holdings to the signed-in owner, preserve unassigned legacy
  rows behind explicit trusted-host recovery, and prepare valuation responses
  before committing new holdings. Isolate frontend balance caches and late actions
  across account changes.
- Require the current password and an authenticated session for Account password
  changes. Retire unverified public password resets; provide interactive trusted-
  host recovery. Revoke stored refresh tokens atomically with password replacement.
  Existing access tokens retain their normal lifetime (up to 15 minutes).

### Fixed
- **Current UI documentation** — refresh the README/public-site screenshot gallery,
  add a v3-preview terminal manual and correct stale Screener instructions. Keep
  screenshot provenance and promotion local to reviewed synthetic evidence.
- **Optional Mosaic workspace readability** — show every configured panel, stack
  readable tiles on narrow screens, validate saved panel IDs and reveal panels
  from workspace commands. Preserve existing layout storage, the wide splitter,
  commands and the default-off build flag. Keep keyboard selections inside modals
  when their delayed initial-focus callback runs.
- **Cockpit readability and source scope** — move the focus chart ahead of secondary
  panels, retain workspace/focus/saved-view navigation and let readable panels flow
  without wide-layout row gaps. Clear failed reads independently, isolate account/
  focus changes, preserve portfolio currency and missing values, and expose exact
  source records instead of inferred consensus, factor or validated-signal claims.
  The route stays hidden; provider/model and backend functionality remain separate.
- **OMS simulator readability** — label native symbol, side and decimal asset-unit
  quantity; bound submissions and keep uncertain drafts. Separate confirmed or
  rejected responses from independent Orders/Audit retrieval failures, preserve
  precise fields and payloads, and reset private view state across account/role
  changes. The route stays hidden and simulated-only; broker, Paper and global
  restriction behavior is unchanged.
- **Model Lab comparison readability** — bind results and chart identities to
  submitted IDs, validate two to six distinct runs, and discard late results after
  navigation. Keep full labels, zero/missing distinctions, precise records and
  reported Pareto states; withhold incomplete-run analytics and clear failed
  comparisons. Charts preserve exact-date gaps and offer readable optional plots.
  Routes remain hidden and installation-wide; host ranking methods are unchanged.
- **Model Lab report readability** — put the main chart beside full metric labels,
  retain distinct Underwater observations, precise trade records and missing/zero
  values, and provide readable exact inspection for optional secondary plots.
  Monte Carlo uses the actual endpoint defaults and result fields, with bounded
  submissions, pending-only checks and clear recovery states; no invented progress,
  fixed horizon or missing-value forecasts. Routes remain hidden and installation-
  wide; backend research methods are unchanged.
- **Model Lab experiment detail readability** — retain full saved configuration,
  labelled train/test and grid controls, bounded job requests and independent exact
  response inspection. Clear old results on failed retries, check pending statuses
  through the existing endpoint and download HTML tear-sheets with authenticated
  API headers. Routes remain hidden and installation-wide; engine behavior is
  unchanged.
- **Model Lab authoring readability** — retain full experiment names and metadata,
  labelled filters and JSON fields, validated drafts and bounded create feedback.
  Separate save confirmation from registry retrieval failures; show reported
  recency and service states without numeric coercion or approval claims. Routes
  remain hidden and installation-wide; execution behavior is unchanged.
- **Portfolio Lab report readability** — make definition details, blend selection,
  run feedback and analytics readable across narrow screens and zoom. Preserve
  zero/missing distinctions, exact observations and labelled correlation cells;
  poll pending reports only and clear stale output on read failure. Download HTML
  tear-sheets through the authenticated API client. Routes remain hidden and
  installation-wide; engine and ownership behavior are unchanged.
- **Portfolio Lab authoring readability** — retain definitions and blend registries
  with full names, labelled fraction/JSON inputs, disclosed builders and validated
  drafts. Bound create requests and refresh beyond older list reads; keep failed
  registries/scores separate from saved-request feedback. Show actual leaderboard
  date/state fields without inferred zero scores or governance approval. Lab routes
  remain hidden and installation-wide.
- **Installation operations readability** — make System Monitor reads independent
  with full names/UTC times, sortable native metrics and honest tick-rate samples.
  Keep global stops read-only without inferring overall operational health.
  Installed Plugins retains its administrator actions with full manifests, bounded
  pending/error feedback and fresh-state reads after actions; both pages stay hidden.
- **Standalone tape readability and scope** — retain the shared virtual trade
  tape with readable controls; add explicit symbol loading and independently
  scoped quote/history reads. Remove stale global quote reuse and inferred zero
  prices/changes, show full UTC historical close records and separate context
  failures/coverage from trades. The compatibility page stays hidden.
- **Bonds compatibility readability** — retain screener, spread and rating views
  with applied filters, full issuer names, native values and independently scoped
  loading/failure/coverage feedback. Use bounded authenticated reads, show spread
  context for returned observations and disclose the plot without inventing time
  windows or rating actions. The page stays hidden; no live feed is added.
- **Insider Activity compatibility readability** — retain four query views and
  table tools with labelled applied filters, full record inspection and readable
  cluster lists. Separate unavailable/failed/stale results and missing/zero native
  values; withhold unsupported dollar totals and cross-currency chart claims.
  The page stays hidden and filing ingestion remains unwired.
- **Hotlists compatibility readability** — retain sorting, CSV and saved column/
  symbol tools with readable records, full company inspection and bounded symbol
  menus. Separate unavailable/failed/stale states and missing/zero values without
  fabricated prices, sparklines or live rankings; the route stays hidden.
- **Relative Strength compatibility readability** — make its unavailable engine
  explicit, label and apply universe/symbol scope correctly, retain full native
  observations and separate failed/empty/degraded states. Keep plots and all four
  views inspectable without promoting the hidden page or fabricating rankings.
- **Options Flow readability and scope** — label chain-derived activity and
  modeled summary periods honestly, separate applied tape filters from the
  independent basket, and expose keyboard record context with full native values.
  Distinguish missing/zero and failed/empty responses without fabricated live,
  currency, sentiment or historical-data claims.
- **Strategy Builder readability** — label fractional leg inputs and editable
  contract-size assumptions, review queued legs before assigning scope, and
  calculate payoffs explicitly. Preserve drafts through failures/scope changes,
  reject stale/mismatched runs and show exact native-unit results with qualified
  sampled risk bounds instead of hardwired INR or inferred zeros.
- **Futures research readability** — separate underlying history, disclosed
  option markers and independent NFO contracts. Give charts/indicators readable
  space, retain full native values and all contract rows, and distinguish missing,
  failed and cached observations without a blanket live-futures claim.
- **F&O expiry readability** — distinguish provider-selected expiries from
  workspace scope, retain native/missing/zero values and all returned records,
  and expose keyboard symbol inspection with clear retrieval/absence states.
  Remove hardwired INR conversion and unsupported forecast/interpretation copy.
- **F&O PCR and provider-basket readability** — separate current/history/strike
  retrieval states, retain full ratio precision and all strike rows, and show
  readable basket cards with scoped links. Validate response scope, qualify
  actual history coverage and disclose unavailable volume instead of showing OI.
- **F&O Greeks and Open Interest readability** — retain full returned values and
  fractional strikes, disclose exposure proxies with exact calculations, and
  separate analysis/distribution refreshes and failure states. Keep missing data
  distinct from zero and qualify model/provenance limits.
- **F&O entry and option-chain readability** — expose coherent module navigation,
  scope expiry selection to its symbol, label retrieval honestly, and give calls/
  puts readable native-unit columns, exact values, accessible sorting and explicit
  strategy-draft review. Distinguish failed, unavailable, missing and zero values.
- **Standalone calculator workflows** — readable Bond Analytics and Option Greeks
  forms/results, captured assumptions, scoped pending/failure handling and explicit
  review before applying estimated IV. Correct annual/full-unit Greek labels and
  identify the retained bond current-yield field as a coupon-rate proxy.
- **Mutual Funds readability and state handling** — label research and holding
  inputs, preserve full fund names and exact observations, show scoped failures,
  consolidate holding entry and disclose unwired analytics. Align existing search
  and comparison query names with their server contracts.
- **Factors and direct Intelligence Timeline readability** — preserve native signed
  scores and exact missing values, add keyboard idea selection and clear scoped
  failures. Show full Timeline sources/dates with explicit partial-source coverage.
- **Direct Dashboard and Data Quality readability** — show returned index values,
  readable report text and independent read failures. Label fixed admin responses
  as examples, with explicit access/retry states and readable task progress.
- **Mixed-market Correlation histories** — align daily UTC date labels across
  crypto and US/EU session timestamps, preserving each observed return’s date
  without filling missing prices. Conflicting daily closes remain unavailable;
  earlier matrix cache entries are bypassed. Crypto no longer starts Yahoo stock-
  calendar/dividend lookups that could generate invalid `.NS`/`.BO` requests.
- **Mixed-market Watchlist quotes** — each symbol subscribes with its own quote
  market instead of the search selector. EU subscriptions are accepted and
  polled using native Yahoo symbols, including `.MU` listings. Table, heatmap
  and export share the resolved identity; native currency/quote units are shown
  per row. Conflicting catalogue matches stay unavailable until qualified.
- **Listed-symbol identity and chart authentication** — normalized chart requests
  use the shared bearer-token/refresh handler. Supported foreign listings such as
  `MWRE.DE` retain their Yahoo symbol and EUR fallback under a stale Crypto or
  India selection, instead of becoming `MWRE.DE-USD`. Legacy chart responses
  preserve provider currency (then listing fallback), with a new cache identity;
  REST/polled quotes bypass incompatible crypto/India/US adapters for those listings.
  Genuine EUR-quoted crypto also keeps its quote currency in adapter responses.
- **Journal cash entry and fractional quantities** — new trades accept a cash
  amount and calculate asset units from the entry price, with fees entered
  separately in the symbol's quote currency. Existing trades open in units;
  decimal quantities survive saves, edits and CSV imports. Field validation
  errors identify what needs correcting and retain the draft. Migration 0023
  widens stored quantities without truncating existing records.

### Added
- **Readable Account, About and auth** — labelled local profile/settings, honest
  integration status, compact build/documentation context and shared responsive
  sign-in/registration/recovery forms. Failed drafts remain, registration reflects
  Viewer-only provisioning, and partial registration success is explicit. Auth
  transport and server behavior are unchanged; security hardening remains separate.
- **Readable Backtesting research workflows** — Model Governance, Algorithm
  Framework and Portfolio Optimizer now have labelled setup, captured submissions,
  independent failure/receipt states and bounded exact-value inspection. Setup
  can collapse around real plots; model names, fractional settings, complete
  weights and staging/metadata write semantics remain readable.
- **Readable Backtesting console** — labelled setup and disclosed execution settings,
  submitted-run identity/currency, wrapping performance metrics and chart-first
  result reading. Exact equity/trade inspection, retained failed drafts and
  independent analytics retry accompany explicit limits on inferred/synthetic
  charts. Direct governance/algorithm/optimizer reviews remain separate v3 work.
- **DOM discovery from Home** — a Depth of Market card under Markets in the
  Launch Matrix opens the existing depth and tape workspace.
- **Readable DOM and tape** — applied instrument scope, bounded local depth/tape
  inspection, labelled controls, exact provider levels and explicit degraded,
  empty and failed reads. Empty books no longer draw zero-centred ladders;
  auto-follow is separate from polling and tape sides have text labels. Quotes
  are independently scoped; shared tape callers retain the same endpoints.
- **MTA discovery from Home** — a Multi-Timeframe Analysis card under Research in
  the Launch Matrix opens the existing MTA workspace.
- **Readable Multi-Timeframe Analysis** — four plots with reliable height, readable
  scope/presets and disclosed per-chart style/EMA controls. Exact OHLCV/EMA tables
  support keyboard review. Contexts complete independently, clear old values on
  scope changes and offer manual refresh; incomplete histories no longer imply
  neutral or mixed trend alignment. Existing presets and calculations remain.
- **Readable Pair Trading Lab** — four explicit analysis workflows with labelled
  effective inputs, captured pair/period/threshold scope, separate spread and
  z-score plots and exact-value tables. Drafts survive failed runs, old results
  clear on rerun, and late inactive completions keep their scope. The fixed scan
  basket and existing statistical calculations remain unchanged.
- **Readable Statistical Lab** — labelled inputs, seven focused analysis views,
  captured run scopes and readable charts with exact-value tables. Drafts survive
  failures and analysis switches; pending and failed runs clear previous results.
  The previously blank Decomposition tab explains its unavailable workflow.
  Existing models and service defaults remain unchanged.
- **Readable Correlation workflows** — keyboard-operable heatmap/value cells,
  labelled rolling controls and exact values, readable clusters and an expandable
  merge tree. Symbol management is disclosed; click/native entry, explicit search
  ranking context and primary-portfolio read/retry states share the 20-symbol cap.
  Late responses and missing values keep their scope; valid backend calculations
  remain unchanged. Risk’s accepted read/table pattern is shared without changing
  its public imports.
- **Readable Risk workflows** — explicit overview ticker/portfolio and factor-
  period scopes, independent panel reads/retries, full-name classification/value
  tables and keyboard factor visibility controls. Stress setup is compact and
  captured per run; completed scenarios survive independent simulation/history
  failures without automatic replay. Model, currency and reference-rail scopes
  are explicit; existing providers and calculation conventions remain.
- **Readable Dividends workflows** — wrapping four-view navigation, explicit
  history draft/apply controls, readable chart/value tables and keyboard-local
  numerical scrolling. Loading, empty, failed and late reads retain correct
  scope; missing amounts differ from numeric zero. Reported totals no longer
  receive an unsupported display-currency label; currency and dated-reference
  limitations remain visible without changing providers or aggregation.
- **Readable Crypto workspace** — compact eight-module navigation, primary module
  reading order, responsive full-name panels, labelled filters and local numerical
  scrolling. Focus survives valid ranking changes, outside-board selections resolve
  through the existing search, and failed/partial/empty reads stay explicit. DeFi
  proxies are labelled; missing correlation cells no longer appear as zero.
- **Readable market-overview review** — responsive Heatmap map/list and keyboard
  group/tile inspection, Rotation plot-first controls with readable dated values
  and bounded playback, and labelled ETF draft/apply forms with scoped read/retry
  states. Long names and numerical tables stay readable; provider inputs remain.
- **Readable macro/FX workflows** — contained FX/commodity/yield tables, keyboard
  pair and contract selection, full economic-event names and focused details,
  explicit sample/static/projected scope and labelled retained yield comparisons.
  Current and spread read failures remain distinct; absent observations are not zero.
- **Readable Paper and Position Sizer workflows** — one Paper account scope,
  position/activity review before secondary tools, labelled retained order/create
  dialogs and independent read failures. Confirmed writes remain separate from
  refresh failures and stale reads. Shared hotkeys respect editable fields and
  pending submissions; the floating widget stays within the viewport. Position
  Sizer exposes its existing methods and live result with readable labels and an
  explicit currency assumption. Existing simulation and sizing formulas remain.
- **Readable responsive Launchpad** — labelled layout selection and disclosed
  management replace crowded presets; bounded dialogs manage panel choices,
  titles, symbols and linking. Long titles, headlines, template descriptions and
  popout headings wrap. Narrow screens stack panels without changing saved grid
  coordinates; desktop gestures retain arrangement/resizing with larger rows.
  Popouts use panel metadata, and deleting the last layout selects a usable default.
- **Readable grouped Settings** — Preferences, Automation, Data and Host setup
  separate account/browser tasks from operator configuration. Visible labels and
  wrapping cards replace squeezed controls/tables; existing Europe/EUR/Crypto
  preferences display correctly. Key generation uses a bounded one-time dialog
  with copy-failure feedback. Failed drafts and prior list data survive failures;
  confirmed actions remain separate from failed refreshes. Exports and dataset
  retrieval report failures explicitly; existing storage and API contracts remain.
- **Readable Alerts rules and delivery** — labelled condition groups and delivery
  fields replace squeezed controls; rule cards, history and browser defaults
  remain readable on narrow screens. Limits and notes are disclosed. Failed reads
  differ from empty lists, failed drafts survive, and confirmed writes stay
  distinct from failed or late refreshes. Unchanged expiry keeps its exact instant;
  existing rule evaluation, delivery endpoints and defaults storage are retained.
- **Readable Saved Views library** — the hub lists all owned workflow scopes
  directly, with wrapping names, destinations, dates and visible actions. Shared
  controls use a bounded dialog; save/rename forms retain failed name drafts.
  Failed reads stay distinct from empty libraries and preserve previous entries;
  existing capture, restore and saved payload formats remain compatible.
- **Readable Watchlist scope and research** — a labelled list selector and
  disclosed management replace the permanent sidebar. Full-width search and
  readable quote actions keep research notes outside the scrolling table;
  heatmaps resize with the page and expose keyboard-accessible symbols. Missing
  quotes stay unavailable with explicit heatmap coverage. Failed writes retain
  drafts for manual retry, and newly created/deep-linked list selection stays coherent.
- **Readable full-width Screener results** — presets and the independent market
  scan are disclosed; selected-company inspection works at every width without
  reserving empty side columns. Query/formula/scan fields have visible labels,
  names and explanations wrap, and narrow source/view selectors keep results
  closer to the primary query. Empty results clear the old company selection;
  failed refreshes explicitly identify retained results as unrefreshed.
- **Readable chart-first Workstation** — larger workspace setup and chart controls
  are disclosed, leaving useful plots visible. Narrow panes stack without changing
  saved desktop layouts; company names, controls and grouped candle/quote values
  remain readable. Per-pane indicators use the wide manager, symbol searches keep
  input focus, layout buttons show dimensions and chart errors remain explicit.
- **Headline-first News and readable sentiment context** — visible search/scope,
  disclosed feed filters and independent sentiment/research context with jump
  links. Headlines, full summaries and rationales remain readable alongside long
  source names and visible dates. Original feed counts stay distinct from AI
  overlays; daily values, keywords, source coverage and private notes are
  inspectable. Retrieval failures differ from empty or zero-evidence neutral
  views. Emotion metrics reflow and the gauge stays within its half-circle scale.
- **Readable Notes and Trade Journal** — labelled dated-note capture, wrapping
  source metadata and visible editing actions. Journal puts trade creation in the
  header, labels filters and separates entry expansion from editing controls;
  full notes read across the page and completeness review is disclosed. Long
  strategy names remain readable, calendars are bounded and analytics retrieval
  failures stay distinct from empty results. Failed saves retain the draft with
  a retry message. Both routes hide the unrelated single-ticker loader.
- **Readable Second Brain research** — labelled question first, readable dated
  citations and source controls, and full-width Brain Log reading with a bounded
  list and open/close focus. Memo organization is disclosed; evidence checks,
  stale warnings and reviewed promotion remain visible. Index-status failures
  show unknown counts, and the unrelated ticker loader is hidden on Brain.
- **Comparison research reading flow** — observed paths precede model setup;
  the first aligned plot opens by default, with jump links and disclosed proxy/
  provenance helpers. Full-width briefing and saved-evidence reading avoids empty
  side columns. Saved lists are bounded, and opening/closing a run moves focus
  to its review and back. Scope warnings, citations and saved-run behavior remain.
- **Readable Security Hub research** — overview/catalysts and supporting context
  use independent columns with one page scroller. Identity, actions and tabs wrap;
  metrics distinguish missing values from zero. Named research tables size to
  their content with readable headers, and missing history has an explicit state.
  Keyboard tab focus follows selection; chart comparison controls are named.
- **Home puts portfolio history first** — supporting market outlook, status and
  news occupy an independent column. Smaller desk metrics follow the history;
  desk details and valuation methodology stay available through disclosures.
  Market chips wrap, Launch Matrix reflows with matching keyboard navigation,
  and widget/AI labels, long sector names and chart axes remain readable.
- **Chart-first Equity and readable labels** — move instrument/market/cross-market
  context beside latest price; keep the chart above secondary content. Show active
  indicators separately from a wide hideable library/configuration drawer, with
  preserved instance/pane/template behavior. Shared panel titles/descriptions and
  action/badge labels are larger and wrap. v3.0 remains open for the broader
  retained-page frontend overhaul, following maintainer scope correction.
- **Portfolio keyboard and accessibility acceptance** — original-lot/activity
  rows honor their height; virtual row navigation scrolls and focuses correctly.
  Controls keep their native keys, evidence columns can be revealed/exported,
  column menus/resizing work by keyboard and confirmed saves announce their result.
  Tables follow theme tokens, light labels and focus contrast are stronger, and
  modal disclosure traversal/reduced motion are respected. Populated desktop,
  mobile and real 200% browser-zoom checks preserve existing research workflows.
- **Unknown opening basis and evidence repair** — existing positions can retain
  unknown acquisition cost without a zero placeholder. Current value/cash remain
  usable while affected cost/P&L stays unavailable. Reviewed, revision-checked
  repairs preserve prior evidence and correct basis or independent entry valuation
  without another movement, including after full sale. Migration
  `0022_unknown_opening_basis` permits nullable costs and preserves legacy data.
- **Unified Portfolio layout** — the top scope bar owns account selection,
  creation and settings. Holdings expand into original-lot tables, with one
  collapsed All movements table for the selected accounts. Sector and current-
  value distribution pies share the holdings scope/reporting currency and exclude
  cash; incomplete valuation never becomes a partial pie. Single-account analysis
  follows the same selector, with the duplicate sidebar/summary tables removed.
- **Consolidated Portfolio workflow** — all-owned positions are the default,
  with collapsible scope selection, explicit reporting currency and original-lot
  drill-down. Reviewed Buy/Sell/cash operations replace parallel entry forms.
  Existing-position entry is a secondary non-cash modal requiring documented
  basis/provenance; separate entry value drives capital-flow-aware history.
  Stable operation IDs support manual retry/result lookup. Additive migration
  `0021_portfolio_operations` preserves metadata without rewriting old rows.
- **Atomic portfolio sales and operation retries** — reject oversells before any
  holdings/ledger changes, serialize writes and retain the reviewed target/lot.
  Execution rationale no longer silently becomes a new holding thesis. Remove
  the array-indexed per-holding pseudo-performance line; retain real analytics.
- **Owner-scoped consolidated Portfolio reporting API** — read-only current
  positions across all or selected owned portfolios in an explicit reporting
  currency. Replays each portfolio separately from native amounts and dated FX;
  retains original lots, membership and evidence. Coverage is explicit per metric,
  and incomplete totals stay unavailable. Starting cash discloses its portfolio
  creation-date boundary. No UI/accounting-write/schema change.
- **Portfolio page and scope states** — shared headings, wrapping actions and
  selected portfolio/currency/benchmark context. Loading and failed reads hide
  prior figures and actions; retry preserves the requested portfolio. Empty
  lists, empty holdings and partial accounting have distinct states, and late
  responses cannot overwrite a newly selected portfolio.
- **Responsive shell foundation for v3** — a grouped Menu keeps existing tools
  reachable at every width; market/workspace controls collapse and wrap, while
  status details retain clocks, sessions and browser diagnostics. Mobile navigation
  reserves space above its fixed bar. Shared dialogs fit the viewport, preserve
  editing focus and return focus on close; background shortcuts respect them.
  Portfolio workflow/accounting migration remains separate.

## [2.8.0] - 2026-11-18

Comparison research can now be saved with its original evidence, checked answer
or failure and actual model inputs. Reopen without fetching data, rerun frozen
inputs or refresh current sources as separate linked runs. Explicitly assess
saved headlines and use selected retained opinions in a new Deep interpretation.
Text tone and asset implication remain independent; failed methods stay failed.

Standalone headline evidence defaults to 90 days from its latest recording;
saved runs protect their referenced evidence. Set `NEWS_EVIDENCE_RETENTION_DAYS=0`
to disable expiry. Home also reconstructs approximate 30-day portfolio history
from the ledger, with legacy adjustments available in a compact disclosure.

Implementation is merged through PR #283. Release-prep PR #284 passed all three
CI jobs and merged at `61599bc`. Following maintainer authorization, the annotated
tag and public GitHub release were published and verified on 2026-11-18.
Upgrade applies additive
Alembic migrations `0019_news_evidence` and `0020_comparison_captures`; Docker
runs Alembic before startup, while existing local installations must upgrade.
No dependency, provider or embedding change is required.

### Added
- **Retained headline lifecycle** — standalone headline/assessment bundles default
  to 90 days from their latest recording, with configurable expiry (`0` disables).
  Saved runs protect referenced evidence until their last reference is removed.
  History shows eligibility/protection and supports confirmed owner deletion of
  unreferenced bundles. Bounded daily cleanup preserves saved briefings and checks
  references under the writer lock; no migration or stored-payload rewrite.
- **Deep interpretation of retained sentiment** — select up to five retained
  headline observations from a saved news briefing and save a separate linked
  interpretation using frozen market evidence. Inspect original text, independent
  methods, scoring dates/inputs and checked citations; failures remain failures.
  No source refresh or rescoring runs.
- **Reconstructed portfolio history** — Home replays the primary portfolio's
  ledger across the last 30 UTC days, including cash, closed positions, fees and
  dividends. New purchases no longer reset the window. A daily inspection table
  and Portfolio HQ value sparkline expose the approximate backfill; the main
  comparison adjusts deposits/withdrawals as end-of-day flows. A new owner-only
  JWT history endpoint provides the same values. Missing records or valuation
  inputs remain explicit gaps; no database backfill or migration is required.
- **Headline sentiment in saved briefing review** — explicitly select up to ten
  saved headline references, retain assessments with cancellable progress, and
  inspect original text, methods, scoring times and model inputs. Keyword tone
  and Fast asset implication stay separate; failed models are not shown as
  neutral. Paginated retained history works after source-briefing deletion.
- **Durable selected-headline assessments (API)** — explicitly score up to ten
  headlines from an owned saved comparison, retaining exact text and independent
  keyword tone/Fast asset-implication assessments. Model failures stay failed;
  cache hits preserve original scoring times and model inputs. Owner-only reads
  work after source-capture deletion. No migration or legacy-score backfill.
- **Linked saved comparison follow-ups** — **Re-run saved inputs** reuses the last
  dispatched prompts, response format and generation settings with the current
  Deep model and frozen evidence, making one checked completion. **Refresh with
  current data** collects new evidence for the saved selection. Both save a
  separate run with inspectable lineage; deleting a source keeps its children
  usable. Progress and cancellation preserve the original and avoid automatic
  retry. No migration or provider/configuration change is required.
- **Saved comparison briefings in Market Context** — choose **Generate and save
  briefing** to retain a fresh run with its evidence, answer or typed failure and
  model inputs. Review and paginate your saved runs, inspect their original
  citations and inputs, or explicitly delete them. Reopening performs no new
  market or model work. A cancellable progress endpoint acknowledges saving only
  after commit; interrupted acknowledgement can be checked in saved history.
  Temporary generation remains available.
- **Explicit durable comparison captures (API)** — authenticated
  `POST /api/market-context/briefing-captures` generates from fresh server-fetched
  selections and retains the full bounded evidence, checked answer or typed
  failure, public model profile and dispatched model inputs, including repair
  and structured-format/token retries. Owner-scoped list/reopen/delete endpoints
  recover the original record without fetching sources or running inference.
  Additive migration `0020_comparison_captures` preserves existing research.
  Existing generation endpoints stay ephemeral.

### Fixed
- **Compact portfolio history notices** — show one collapsed legacy-adjustment
  summary, with transaction IDs, quantities and reconstruction explanations
  available on demand. Active history failures and other warnings remain visible.
- **Legacy opening portfolio positions** — reconcile legacy add/remove inventory
  with today's holdings by estimating opening quantities before the 30-day
  window's recorded trades. Home and the API expose the original quantities and
  non-cash adjustments. Keep all in-window activity, reject negative opening
  balances/remaining oversells and leave stored holdings/transactions unchanged.
- **Legacy add/remove portfolio history** — exclude unmatched sales before the
  displayed 30-day window, including their proceeds and fees, rather than blocking
  reconstruction. Warnings identify every excluded row and explain possible cash
  differences from current accounting. In-window oversells and remaining quantity
  mismatches outside the legacy opening adjustment still fail explicitly;
  no stored transaction is changed.
- **Benchmark prior close at a new holdings window** — retain earlier benchmark
  observations when the current basket starts after the last market session,
  such as a weekend. The response includes quote as-of dates and coverage bounds;
  Home shows the actual close used and diagnoses missing overlap separately from
  missing history. Very short histories return null alpha/tracking error instead
  of NaN or invented zero metrics. No portfolio/accounting migration is needed.
- **Portfolio benchmark daily alignment** — normalize daily provider timestamps
  to UTC dates before portfolio/benchmark alignment. Crypto midnight bars and US
  equity session bars no longer lose their overlap and falsely report benchmark
  history unavailable. Hourly timestamps and genuine missing-history failures
  retain their behavior; no benchmark/provider substitution or accounting change.
- **Home portfolio history** — remove the hard-coded 24–26 million demo curve
  and clear old data on failed refreshes. Resolve the actual primary portfolio
  ID, use only shared observations in the last 30 UTC calendar days, and rebase
  holdings/benchmark to 100 at the same first date on one shared vertical scale.
  Show the actual dates, base currency, history status and missing-input reasons.
  The initial current-open-holdings curve is superseded by the ledger history
  described above; Portfolio HQ now uses its value history. Overlapping polls
  and late prior-scope responses cannot replace data.
- **BTC hourly candles and inspection** — fold Yahoo's off-boundary, zero-volume
  flat quote tail into an existing crypto period candle, preserving its open and
  volume while updating close/extremes. Omit a quote-only tail when its period is
  missing instead of inventing a period open. This normalization excludes
  CoinGecko and non-fixed weekly/monthly intervals. Hovered OHLCV now takes
  precedence over the latest candle, with volume from the same selected candle;
  leaving the chart restores latest values and scope changes clear inspection.
- **Stock-chart candle refreshes** — accept OHLCV and session corrections when
  candle timestamps and row counts stay unchanged. Full history can now replace
  a flat quote-only candle. Live aggregates starting mid-candle preserve the known
  open/range and do not erase known volume with a zero sample or sum overlapping
  volumes. Identical history retains stable references to avoid render loops.

## [2.7.0] - 2026-11-09

Filing-grounded fundamentals now join selected comparison briefings. Choose
**SEC filing facts** in Market Context, generate manually and inspect exact
concepts, units, fiscal periods, filing accessions and retrieval dates. Current
SEC aggregates provide conditional research context, not verified historical
knowledge, revision order or proof of price causation. Conflicting numerical
values are withheld before output limits; missing coverage remains visible.

Implementation PRs #259–#262 are merged. The maintainer confirmed #262 as
merged and tested. Release-prep PR #263 passed build-and-test, clean-install and
postgres-contract, then merged as `4bc03cf`. Following maintainer authorization,
the annotated tag and GitHub release were published and verified on 2026-11-09.
No new provider, setting, dependency, migration, persistence
or embedding change is required. Existing host `SEC_USER_AGENT` configuration
and SEC coverage/access remain prerequisites for filing data.

### Added
- **Selected SEC filing evidence for comparisons** — the authenticated
  `POST /api/market-context/briefing-context-evidence` endpoint accepts
  `context.fundamentals: true`. It fetches each unique symbol's current SEC
  aggregate once, projects exact pair windows and returns schema-version 2
  with distinct filing references, conflicts and coverage/failure states.
  Collection shares the existing concurrency/deadline/cancellation limits.
  Requires `SEC_USER_AGENT`; no filing downloads or historical-knowledge claim.
  Unselected context retains its version-1 serialized shape.
- **Checked filing interpretation** — comparison context synthesis and its
  progress stream accept selected fundamentals, using only available mapped
  filing groups with linked price-pair references. Each usable filing asset
  must contribute evidence; conflicts, truncated disclosures and failed/empty
  checks remain explicit. Prompts distinguish fiscal periods, filing dates and
  retrieval time, without asserting historical knowledge, revision priority or
  price causation. Existing Deep routing, one bounded repair and cancellation
  apply; rejected prose is withheld and evidence survives model failure.
  The comparison briefing offers an opt-in **SEC filing facts** selector, exact
  citation inspection with concepts/units/fiscal periods, dated filing links,
  retrieval time, withheld conflicts and explicit coverage/failure states.
  Changing scope cancels pending work and discards stale results; strict browser
  validation preserves source/pair linkage and mandatory limitations.

## [2.6.0] - 2026-11-05

Technical context now reaches AI Investment Briefing, Interrogate, Second Brain
and Portfolio AI Risk Assessment through the same three descriptive measures.
Standalone snapshots preserve exact values, own dates, source identities and
missing coverage. Instrument cards collect evidence on Generate; Brain and
portfolio risk offer explicit scopes of up to three symbols. Current technical
history stays distinct from dated private research and portfolio-wide risk.
Explicit Brain Log saves retain captured evidence; reviewed promotion preserves
its historical labels instead of silently indexing transient observations.

Implementation PRs #248–#255 are merged. The maintainer confirmed the Brain fix
and Portfolio integration work as intended. Release-prep PR #256 passed
build-and-test, clean-install and postgres-contract, then merged at `fccb6b3`.
Following explicit maintainer authorization, the annotated tag and GitHub release
were published on 2026-11-05. Preparation was dated 2026-11-04; this heading is
reconciled to publication without moving the release tag.
The release includes nullable JSON migration `0018_brain_technical_context`;
Docker applies Alembic before startup. Existing local databases must upgrade.
Old memos are not backfilled or rewritten, and rollback retains captured research.
No new provider, indicator, dependency or embedding change is required.

### Fixed
- **Reliable manual Brain symbol selection** — Add stays aligned with the input
  when suggestion help disappears on blur, preventing a lost click and an
  unintended ask without technical symbols. Browser coverage waits for empty
  suggestions and verifies each selected symbol before submission.
- **Brain technical scope survives missing private matches** — explicitly
  selected technical symbols are collected even when private retrieval has no
  matches, the index is empty or query embeddings fail. The answer reports the
  private evidence gap, keeps available technical citations inspectable and
  preserves captured evidence on save. Private citations are required only when
  supplied; invented references still fail. Prompts keep long-term investment
  conclusions beyond the scope of three short-window measures. If private and
  technical evidence are both unavailable, no synthesis is requested.
- **Browser insight length parity** — the shared insight reader now accepts the
  server's expanded summary/title/point and total-text safety ceilings, instead
  of rejecting valid longer analysis with a generic request error. Unicode
  counts match Python code points; insight-specific NDJSON framing accommodates
  escaped Unicode without enlarging other model-operation frame limits. A
  backend/frontend contract check prevents the limits drifting apart again.
- **Actionable structured insight repair** — validation failures now identify
  the field and safe type/length metadata without logging provider text or
  private evidence. Streaming fallback and the existing single completion retry
  receive the validation correction instead of repeating the same prompt.
  The inherited 220-character bullet limit is now a writing preference rather
  than a rejection rule. Generous safety ceilings allow 2,000-character summaries
  and points, 160-character titles, 16,000 total text characters and 64,000 raw
  JSON characters; oversized streams close before bounded fallback. Structure/
  count checks, selected model, shared deadline and final validation remain;
  malformed object/list tone values degrade rather than crash. Text is never
  silently truncated.

### Added
- **Selected holding technical evidence for Portfolio AI Risk Assessment (v2.6)**
  — optionally choose up to three held symbols alongside existing risk metrics.
  The server verifies owner/membership before market or model work, aggregates
  recorded lot quantities and cost-currency metadata, and collects a cancellable
  15s batch using the same three observations. Per-holding references inspect
  exact dates, formulas, provenance and supporting closes, including partial
  coverage and model failures. Coverage counts symbols; no value weights or
  aggregate technical risk are computed. Missing risk metrics do not block
  explicitly selected technical evidence. Scope/holdings/metric changes cancel
  and clear old analysis, and late analytics from a prior portfolio are ignored.
  Existing risk APIs add typed optional scope/evidence; supplied risk observations
  are bounded at 32,000 serialized characters and preserved without truncation.
  Deep/default profile, deadlines and bounded repair remain. No new indicator,
  provider, route, persistence, indexing or migration is introduced.
- **Optional technical evidence for Second Brain (v2.6)** — choose up to three
  explicit instrument symbols alongside existing private-source filters. One
  bounded batch supplies the same three descriptive observations, alongside
  private research when available. Namespaced metric citations inspect exact dates,
  values, formulas, provenance and supporting closes separately from private
  citations. Current snapshots stay distinct from dated claims and historical
  knowledge; unavailable coverage preserves private evidence. Same-profile
  streaming/completion reference repair stays inside existing deadlines, and
  cancellation joins provider work. Explicit Brain Log saves retain the captured
  evidence; private citation rechecks never refresh it. Reviewed Note promotion
  includes dated capture labels rather than reusing active snapshot references.
  Nullable JSON migration `0018_brain_technical_context` leaves old memos intact
  without backfill/default and retains the column on rollback. No new route,
  provider, indicator, retrieval-ranking change or automatic indexing is added.
- **Technical context for instrument research (v2.6)** — Investment Briefing and
  Interrogate gather the three standalone observations during explicit
  generation. Answer-local metric references open exact dates, formulas,
  provenance, quality limitations and supporting closes. Missing technical
  history preserves other research inputs; reference checks share the existing
  bounded Deep repair/deadline lifecycle. Cache keys include evidence contract/
  UTC date, and Interrogate retains owner/note scope and distinct effective/
  recorded note dates. Existing research GET/stream results add typed
  `technical_context`; no new route, indexing or persistence is introduced.
- **Standalone technical snapshot foundation (v2.6)** — internal typed
  instrument requests/snapshots select a bounded recent daily window without
  creating a comparison pair. Shared original-source checks and deterministic
  20/21-close calculations preserve provenance, actual dates, stable identities
  and unavailable states. Collection makes one bounded provenance-aware history
  call and propagates cancellation; no AI consumer, new public route, cache or
  persistence is introduced. Existing v2.5 comparison contracts remain intact.

## [2.5.0] - 2026-11-02

Technical context brings a small, deterministic observation set into comparison
briefings through an explicit, default-off selection. Trend, momentum and
unannualized volatility use each asset's own eligible Yahoo adjusted observations.
Exact formulas, dates, source identities and supporting closes are inspectable;
short or unsupported history remains unavailable while prices stay usable.
Deep may offer conditional interpretations from supplied evidence. Reference
checks do not certify reasoning, source adjustments, sessions or bar completion.

Implementation PRs #242–#245 are merged. The maintainer confirmed the completed
workflow works as intended on 2026-11-02. No new provider, dependency, embedding
or database migration is introduced. Release PR #246 passed build-and-test, clean-install and postgres-contract and
merged at `fad1c95`. Following explicit maintainer authorization, the annotated
tag and GitHub release were published on 2026-11-02.

### Added
- **Technical briefing browser workflow (v2.5)** — a default-off Technical
  observations selector sits beside news/macro, including technical-only requests.
  Citations open exact metrics, formulas, own dates, provenance and supporting
  adjusted closes. Partial/unsupported inputs remain visible without invented
  zeros. Client validation rejects wrong scope, metadata, conventions, windows
  and references; changing scope cancels and clears old work without automatic
  generation or replay. No client-side indicator calculation is introduced.
- **Opt-in technical briefing evidence (v2.5)** — context APIs accept an explicit
  default-off technical selection, projected from the same fresh price snapshot
  without another history fetch. Exact per-asset metrics, source identities,
  supporting dates/values and quality caveats get packet-local references.
  Interpretation must cite usable metrics with their linked pairs and acknowledge
  each available asset; unavailable metrics and group/section IDs cannot replace
  numerical evidence. Existing Deep deadlines/repair/cancellation remain;
  price-only synthesis stays scoped.
- **Deterministic technical observations (v2.5)** — comparison responses add a
  20-close mean gap, 20-period return and unannualized sample volatility of 20
  returns, computed from the bounded adjusted-input contract. Per-metric dates,
  formulas, units, history requirements and stable observation identities make
  calculations inspectable; insufficient/invalid inputs stay unavailable rather
  than becoming zero or shorter periods. Existing price/drawdown outputs remain
  unchanged.
- **Technical input contract (v2.5 foundation)** — comparison responses expose
  independently assessed own-date Yahoo adjusted inputs, exact provenance/window
  and stable identities. A bounded source copy preserves defects and metadata
  before adapter normalization; incomplete, conflicting or unsupported inputs
  are withheld without blocking prices or fetching another provider. Adjustment,
  session and bar-completion verification remain explicitly unclaimed.

## [2.4.0] - 2026-10-31

Task-appropriate models gives quick classification and deeper research separate,
explicit generation profiles. Existing `LLM_*` settings remain Fast/default;
optional `LLM_DEEP_MODEL` selects Deep and can inherit the existing endpoint/key
when no Deep URL is set. An explicit Deep URL requires its own credentials.
Without Deep configuration, single-model operation remains supported and labelled.
Configured Deep failures never silently retry Fast. All twelve tasks share
resolved model identity and bounded request lifecycles; embeddings are unchanged.
Comparison briefings now distinguish observations from conditional interpretations,
competing explanations and evidence to investigate. Citations support observed
inputs, not proof of mechanisms. The maintainer confirmed quality, source accuracy
and response times were tested and accepted during the individual PRs.

No manual database migration is required. Experimental filing reports lazily add
a portable provenance companion table without rewriting old report columns or
guessing historical model identities. Release PR #239 passed build-and-test,
clean-install and postgres-contract, then merged at `e8aaddb`. Following explicit
maintainer authorization, the tag and GitHub release were published on 2026-10-31.

### Added
- **Explicit Fast tasks (v2.4)** — news sentiment, stock emotion and query intent
  resolve one Fast profile for health, generation, identity and bounded deadlines.
  Optional browser lifecycle endpoints announce budgets without automatic replay;
  existing APIs remain available. Sentiment/emotion caches separate Fast model
  configurations without reacting to Deep-only changes. Lexical fallbacks stay
  labelled, and query rate limits now use the authenticated owner. All twelve
  generation tasks are integrated and host-accepted.
- **Deep experimental filing extraction (v2.4)** — profile-resolved model requests
  replace the fixed 20-second caller budget. Disabled, failed or malformed model
  extraction returns explicit lexical output with a reason and selected identity.
  An additive, lazily created companion table retains provenance without altering
  existing report columns/catalyst JSON or guessing provenance for older rows.
  Report/provenance writes are atomic. A cancellable ingestion lifecycle follows
  the announced deadline without client replay; the saved-report panel distinguishes
  Deep, lexical and legacy states and hides zero-source heuristic scores.
- **Deep Brain synthesis (v2.4)** — Brain resolves its generation profile once
  before retrieval, announces identity/deadline metadata and bounds stream plus
  same-model completion fallback in one producer task. Cancel/disconnect joins
  provider work; interrupted browser streams require manual retry. Failed or
  partial answers cannot be saved; completed Brain Log saves retain the resolved
  model through existing provenance fields. Provider labels expose no endpoint.
  Embeddings, retrieval/recency behavior and database schemas are unchanged.
- **Deep shared insights (v2.4)** — stock briefings, Interrogate, market/collection
  outlooks, risk and backtest explanation share profile-resolved transport,
  health/repair deadlines and visible identity. Research cache namespaces include
  configuration fingerprints while retaining owner/note-version isolation.
  Browser cards use one cancellable lifecycle with announced operation budgets
  and manual retry after interruption; native GET/POST APIs remain available.
  Failed insights are not cached.
- **Comparison interpretations to investigate (v2.4)** — a separate structured
  hypothesis section explains possible mechanisms, competing accounts and what
  evidence would help distinguish them. Observations remain separate; citation
  links identify observed inputs, not proof of causation. Both briefing modes
  validate hypothesis structure and usable pair/source anchors. Output budgets
  accommodate the section within existing profile deadlines; initial maintainer
  feedback confirmed improved interpretation; the maintainer accepted the
  individual-PR quality/source-fidelity/latency evaluation.
- **Deep comparison briefings (v2.4)** — price-only and selected news/macro
  briefings now use one resolved profile for health, generation, bounded repair,
  server/browser deadlines and reported model. The UI distinguishes configured
  Deep from the default single-model setup; configured Deep failures never retry
  Fast. Additive `model_profile` metadata exposes no connection settings;
  no model-quality claim is made.
- **Fast/Deep generation profile foundation (v2.4)** — validated optional Deep
  model/endpoint/key/deadline/structured-output settings, explicit immutable task
  routing and a profile-aware client factory. Legacy configuration and embeddings
  remain compatible across all migrated generation workflows. An explicit
  Deep endpoint never inherits Fast credentials, and configured Deep failures do
  not silently select Fast. Call-site deadlines, identity/cache integration and
  browser labels use the same resolved profile.

### Documentation
- Reconcile the published v2.3 article/handoff, update the architecture for
  selected comparison context, and record the audited v2.4 task map and rollout.
- Record individual-PR host acceptance and consolidated local verification;
  align release metadata, README, wiki and static site for v2.4.0 preparation.

## [2.3.0] - 2026-10-28

Context beyond price extends the on-demand comparison briefing with explicitly
selected dated headlines and US/euro-area macro observations. Source coverage,
actual pair windows, exact citation targets, limitations and unknowns remain
inspectable; co-occurrence is not causation and reference validation is not
semantic fact-checking. Host testing confirmed price-only and combined-context
completion after bounded repair, while identifying the fast model's reasoning
quality as a limitation. Fast/Deep model profiles are scoped for v2.4, not this
release. No migration or new provider setting is required: FRED uses the
existing `FRED_API_KEY`, and the existing LLM configuration remains in use.
Release PR #229 passed all three CI jobs and merged. After explicit maintainer
authorization, tag and GitHub release `v2.3.0` were published from `3fb7de3` on
2026-10-28. This publication date supersedes the October 27 preparation date in
the tagged changelog; the reviewed release tag is unchanged.

### Added
- **Opt-in context briefing browser (v2.3)** — independently include dated news,
  US FRED and euro-area macro context; all default off. Scope changes cancel and
  clear previous work. See possible context separately from price observations,
  inspect exact headline/series/group/section citations, and retain explicit
  source coverage/failures even when synthesis fails. Source links, periods,
  units, flags, counts and both snapshot identities remain inspectable. Browser
  validation checks scope, structure and references, not prose truth. No silent
  replay, saving or indexing. Includes desktop and narrow-screen Chrome journeys.
- **Opt-in context briefing APIs (v2.3)** — separate authenticated evidence,
  synthesis and progress-streaming endpoints fetch selected dated headlines and
  US/euro-area macro observations within each actual price window. Bounded
  fan-out, deadlines, cancellation and isolated failures preserve useful price
  evidence. Checked output separates observations, possible context, limitations
  and unknowns; context statements link exact sources to pairs. Model failure
  retains the full packet; oversized input fails explicitly. References are not
  semantic fact-checks. Existing price-only APIs remain unchanged; the browser
  uses them when no context sources are selected.
- **Optional briefing context contract (v2.3 foundation)** — a pure server-side
  projection preserves selected dated headline and US/euro-area macro evidence
  alongside the original price packet, with local citations, source metadata,
  explicit coverage/failure states, bounded output and a complete fingerprint.
  No providers, synthesis, public API or browser behavior change in this slice.

### Fixed
- Make context-briefing citation obligations explicit before generation and give
  the existing single repair attempt specific, sanitized validation feedback.
  Log allowlisted failure codes, schema locations and required server reference
  IDs with mode/attempt/snapshot correlation, never rejected model prose or
  arbitrary extra fields. Validation, response contracts and deadlines remain
  strict and unchanged. The maintainer confirmed the context retest completed
  after repair; deeper reasoning quality is deferred to the v2.4 model profiles.
- Explicitly close/join the underlying comparison-briefing lifecycle when either
  stream wrapper closes, so in-flight source/model work does not await garbage
  collection. Headline fetch logs expose exception types rather than raw errors
  that could contain provider credentials.

### Documentation
- Record successful context-briefing repair on the host and the approved,
  not-started v2.4 Fast/Deep model-profile scope. Keep it outside v2.3 release gates.
- Record the approved v2.3 **Context beyond price** scope and review sequence;
  broader evidence work and thesis validation remain outside this milestone.
- Reconcile the README, maintained wiki and external-agent handoff with published
  v2.2.0, close its release gates and leave later minor-release scope unassigned.

## [2.2.0] - 2026-10-21

Grounded Comparison Briefing adds on-demand interpretation of a selected
cross-market comparison with inspectable snapshot-local citations, explicit
limitations and unknowns. It uses only fresh shared-UTC native provider-close
returns, not optional page panels or private research. Citation references and
structure are checked, not the semantic truth of the model's prose. Host testing
confirmed the briefing works as intended and exposed an independent crypto
quote-routing bug, also fixed and verified. No database migration or new provider
setting is required. Host acceptance and release-prep CI passed; the tag and
GitHub release were published from `039c395` on 2026-10-21.

### Fixed
- **Crypto prices on stock detail** — route both the chart and initial snapshot
  through the crypto market, preventing an unsupported Finnhub equity response
  from overriding BTC with a zero price labelled live. Reject invalid/nonpositive
  polled US/crypto quotes, preserve missing prices instead of coercing null to
  zero, and poll Yahoo crypto symbols when the Binance stream is disconnected.

### Added
- **On-demand comparison briefing browser (v2.2)** — generate from an applied
  comparison, follow progress or cancel, and inspect each citation in the exact
  fresh evidence snapshot. Scope and mandatory source caveats remain visible
  beside plain-text prose. Selection changes and failed retries clear older
  answers; interrupted streams are bounded and never silently replayed. Includes
  deterministic desktop/narrow-screen journeys. No saving or Brain indexing.
- **Citation-linked comparison briefing APIs (v2.2)** — explicit synchronous and
  progress-streaming requests build fresh server evidence and generate bounded
  observations, limitations and unknowns. Structure, packet identity and citation
  coverage are checked before publishing any prose, with one bounded repair,
  health/generation deadlines, cancellation and typed unavailable states. The
  original packet/caveats remain inspectable. Reference checks are explicitly
  not semantic fact-checking; nothing is saved or indexed.
- **Comparison briefing evidence foundation (v2.2)** — a JWT-authenticated,
  on-demand endpoint builds bounded server-derived shared-date return evidence
  with packet-local citations, a content fingerprint, source/unit/date metadata,
  partial/unavailable states and explicit scope exclusions. It rejects browser
  evidence assertions and bounds preparation to 45 seconds. The preparation-only
  endpoint does not generate prose, fetch optional panels or persist/index data.

### Documentation
- Reconcile the README, wiki and external-agent handoff with published v2.1.0;
  add a research workflow guide for market context, source-filing checks,
  time-aware private memory, Brain Log and scoped external-note ingestion.
  Correct stale privacy, historical-data and local-versus-CI test claims, and
  document the existing SEC identification setting in the environment template.

## [2.1.0] - 2026-10-18

Selected US fundamentals can now be checked against their official SEC filing
evidence from the cross-market comparison screen. Checks preserve exact company,
concept, unit and fiscal-period identity, expose source links and observed
values, and distinguish corroboration from conflicts, missing coverage and
provider failures. Host testing of NVDA found two live SEC format assumptions;
both were fixed and the maintainer confirmed the filing journey works. This
release adds no database migration and does not claim complete historical
vintages or infer that a later filing supersedes an earlier disclosure.

### Added
- **Filing-level SEC fact verification API** — a separately requested check
  validates one selected Company Facts claim against the official filing's
  listed XBRL instance, matching issuer, standard concept, unit and exact fiscal
  duration. It returns source links and distinct corroborated, differing,
  conflicting, absent, unsupported, unparseable and provider-failed outcomes.
  Downloads are paced and bounded.
- **Source-filing checks in market comparisons** — each displayed SEC fact and
  same-period differing disclosure now offers an explicit source check, with
  exact selected/observed values, filing links, acceptance metadata, dated
  results and manual retries. Browser requests allow time for the backend's
  deadline and cancel when unmounted; no filing check runs merely from opening
  the facts panel or refocusing the window.

### Fixed
- **Live SEC filing formats** — accession labels split across SEC HTML elements
  now parse correctly, and zero-padded string CIKs in submissions are validated
  against the exact requested issuer. These provider formats previously blocked
  source-filing checks before their XBRL evidence could be read.

## [2.0.0] - 2026-10-15

The first v2 release makes **cross-market context** available as an explicit,
inspectable research journey. Users select an asset and market proxies, then
see dated shared-market returns and price paths with source, currency,
adjustment, and missing-data disclosures. Optional on-demand fundamentals,
macro, news, and technical evidence remains independently labelled; none of it
proves why a price moved. Time-aware Second Brain and Brain Log work completed
in this development cycle also ships here. This major version marks the next
product generation, not a claim of a breaking migration or the full long-term
cross-market intelligence vision.

### Added
- **Exchange-local adjusted-close view** — the separate Yahoo local-date pair
  now reports exact-date adjusted coverage and, only when both paths are
  complete, an adjusted return and indexed path beside provider closes.
  Partial data never yields a shortened adjusted comparison.
- **Separate exchange-local comparison** — selected Yahoo chart closes can now
  be compared on shared exchange-local calendar dates alongside, never in place
  of, the existing UTC result. Missing timezones or ambiguous date mappings
  degrade explicitly; local dates are not verified simultaneous sessions.
- **Exchange-local date disclosure** — cross-market comparisons now show when
  selected Yahoo daily bars carry a different exchange-local calendar date
  than the UTC date used for alignment. Returns remain unchanged; this is not
  a verified exchange-session calendar.
- **First-published euro-area HICP check** — an on-demand Eurostat panel shows
  first-published flash and final EA21 annual-change values beside matching
  current months. It exposes partial failures and provider flags without
  treating the archive as dated historical availability evidence.
- **FRED real-time evidence validation** — US macro series now fail closed
  when returned real-time intervals miss the requested day or the bounded
  observation response is truncated, protecting the pair-end comparison from
  wrong-vintage or incomplete values.
- **Bounded SEC continuation cross-check** — the on-demand submission check can
  inspect up to three SEC-declared older filing slices for claims absent from
  the recent index, distinguishing unchecked dates from checked-but-absent
  accessions without implying full historical coverage or dissemination time.
- **Euro-area unemployment vintage cross-check** — the macro panel can
  separately inspect dated Eurostat unemployment releases from its sparse
  2021-onwards archive up to the pair end. It discloses provider flags, archive lag and
  changing euro-area composition without claiming complete historical
  availability or equating this series with current EA21 values.
- **Euro-area macro context pilot** — an independent on-demand panel shows
  official Eurostat HICP/unemployment and ECB deposit-rate observations in the
  pair window, including source, reference period, provider flags, and partial
  failures. It uses no API key or sample fallback and makes no historical
  release-time or asset-causality claim.
- **Price-versus-FX endpoint attribution** — eligible reporting-currency
  returns now disclose native price, FX-rate, and interaction components per
  asset and for the pair difference, using the same dated endpoint evidence.
  This is arithmetic attribution, not a causal market explanation.
- **Full shared-date FX path** — optional reporting-currency comparisons now
  expose an indexed, inspectable converted path and dated FX evidence on every
  shared observation. Missing interior rates withhold the path without
  changing valid endpoint results or the native comparison.
- **Optional reporting-currency endpoint returns** — cross-market comparisons
  can show a separate pair return in a selected currency using the exact shared
  price endpoints and dated FX evidence. Unknown/subunit quote units or missing
  rates withhold the result; native returns remain unchanged.
- **Selected-history quote-unit disclosure** — comparisons retain the quote
  unit reported by the selected Yahoo chart, including non-ISO units, and show
  when the two reported units differ. Other history paths remain unknown; no
  currency is inferred and no FX conversion is performed.
- **FRED pair-end real-time cross-check** — the macro panel can separately
  request FRED's view as of the pair's end date and show reference-period values
  that differ from, or are absent in, the current view. Changed metadata or
  failed series are not compared; daily provider vintages are not intraday
  release records or evidence of price causation.
- **Historical macro observation candidates** — comparison pairs can separately
  inspect current-vintage FRED CPI, unemployment, and policy-rate observations
  inside their actual window. The panel distinguishes reference periods from
  release timing, discloses metadata and provider failures, and never uses
  sample values or attributes price moves to macro data.
- **Price-basis diagnostics for comparisons** — paired feeds now disclose
  matching, mixed, unknown, or unavailable request-level adjustment labels.
  Where Yahoo-adjusted coverage is complete, same-date adjusted-minus-provider
  return differences show the impact on each asset and pair without changing
  the primary comparison or claiming verified corporate-action adjustments.
- **Optional SEC submission cross-check** — from the filed-facts panel, users
  can separately check displayed accession/form/filed-date claims against the
  current recent submissions index. Matched, mismatched, absent, and ambiguous
  index rows remain distinct; provider failure does not discard Company Facts.
  Older continuation files and historical dissemination are not verified.
- **Same-period SEC disclosure differences** — the API and comparison panel
  group differing accession-tagged values only when concept, unit, and fiscal
  duration match exactly. Full eligible counts precede bounded display, and
  within-accession conflicts are flagged. Groups are review candidates, not
  verified revisions, corrections, or historical provider vintages.
- **On-demand SEC filing-facts review** — the cross-market comparison screen
  can inspect each symbol's accession-tagged SEC facts within the observed
  pair window. It keeps this evidence separate from FMP candidates and saved
  captures, and explains missing configuration, ticker coverage, and provider
  failure without treating filed facts as a verified revision sequence.
- **SEC accession-tagged filing facts** — an opt-in, authenticated API checks
  exact US ticker/CIK matches and returns bounded current Company Facts for
  selected US-GAAP income and diluted-EPS concepts. It retains accession,
  filed date, fiscal period, form, concept, unit, and value without blending
  this source into FMP captures or claiming an archived vintage or revision
  sequence. Requires a host-configured SEC user agent.
- **Conflicting close-date disclosure** — market comparisons now withhold a
  UTC date when the selected chart payload contains different provider or Yahoo-
  adjusted closes for that date, rather than taking the last row. Identical
  duplicates remain usable. The API and browser report bounded conflict dates;
  overlap and adjusted coverage reflect withheld observations. Upstream adapter
  filtering is not audited.
- **Separate adjusted pair comparison** — when both selected Yahoo histories
  have adjusted closes on every primary shared date, the API and browser show
  a separate indexed path and adjusted return difference. Partial or one-sided
  coverage shows no adjusted pair; primary provider-close results are unchanged.
  Returns remain native-quote, not FX-normalized; Yahoo adjustments are
  retrospective and unverified.
- **Honest comparison price basis** — the API and browser now call the primary
  series provider closes rather than asserting every selected feed is unadjusted.
  Per-asset labels distinguish Alpaca raw and FMP non-split-adjusted requests
  from paths with unspecified adjustment basis. Calculations are unchanged;
  reported requests do not verify returned prices or make mixed-feed pairs
  decision-grade.
- **Unadjusted FMP comparison fallback** — when adapter and Yahoo daily history
  are unavailable, the comparison can use validated FMP non-split-adjusted EOD
  rows and names that feed. Empty Yahoo charts no longer mask this fallback.
  Access depends on FMP credentials/plan and symbol coverage; other FMP history
  consumers are unchanged.
- **Own-date Yahoo-adjusted observations** — cross-market comparisons now
  disclose adjusted-close coverage on each asset's own accepted dates and show
  a separate return, drawdown, and 20-close gap only when coverage is complete.
  Crypto weekends can contribute without changing the primary shared-date,
  provider-close comparison. Yahoo adjustments remain retrospective and unverified.
- **Observed fundamentals changes between captures** — an owner-scoped API and
  browser review compare two retained captures of the same symbol, showing
  source-dated candidate sets seen only earlier, only later, or with different
  values. Empty/failed captures are not compared, and observed differences are
  not labeled provider revisions or historical market disclosures.
- **Terminal-observed fundamentals as-of lookup** — an authenticated API
  selects the latest retained owner capture at or before a timezone-aware
  instant. It returns failed/empty observations without falling back to older
  successes, and distinguishes no retained capture from no provider records.
  This is not a provider revision history or proof of past market knowledge.
- **Fundamentals capture and review in cross-market context** — the comparison
  panel now lets a user deliberately capture current eligible fundamentals for
  either symbol and inspect recent saved observations, including conflicts and
  empty or failed fetches. A capture is a new fetch across eligible dates, not
  an archive of the date-limited panel or a historical market vintage.
- **Explicit fundamentals observation captures** — an authenticated,
  owner-scoped API can snapshot the source-dated values retrieved now, with UTC
  capture time, status, content hash, list/read, and explicit deletion. Conflicting
  values remain distinct. The new table does not rewrite legacy fundamentals,
  backfill past vintages, or make current-fetch records historical proof.
- **Adapter-selected Yahoo chart metadata** — market comparisons now retain
  reported split/dividend events and adjusted closes when the selected crypto
  or Yahoo adapter used a Yahoo chart. Adjusted values are aligned only to
  accepted price rows; raw comparisons are unchanged, and provider metadata is
  not an audit of adjustment quality.
- **Underlying history-feed disclosure** — market comparisons now separate
  the winning adapter from the per-request feed reported by crypto and Yahoo
  adapters, including failover. Other adapters remain unknown when they do not
  report a feed; feed identity alone does not validate prices or metadata.
- **Own-date technical observations** — comparisons now show a separate
  descriptive drawdown and 20-close gap for each asset on all of its available
  UTC close dates inside the pair window. Counts disclose dates outside pair
  overlap, notably crypto weekends; the paired path and returns are unchanged.
- **Fundamental-candidate conflict disclosure** — when a current provider
  fetch returns different numeric values for the same source-dated metric,
  period, and provider, the comparison withholds that value and shows the
  conflict instead of silently choosing the first. This is not a historical
  revision archive.
- **Separate adjusted-close observations** — where Yahoo supplies adjusted
  closes for every pair-shared date, comparisons now show per-asset adjusted
  return, drawdown, and 20-shared-close gap beside—not instead of—the primary
  comparison. Partial coverage produces no adjusted measure; adjustment quality
  and historical vintage remain unverified.
- **Adjusted-close coverage disclosure** — comparisons now report how many
  shared dates have usable Yahoo adjusted closes, or mark the selected history
  path unavailable for this metadata. The primary chart, returns, and technical
  measures remain provider-close; no vintage or adjustment audit is implied.
- **Corporate-action disclosure for comparison paths** — when a selected
  Yahoo chart response contains event metadata, its split/dividend dates appear
  beside the provider-close technical measures. Empty marker lists are not proof
  that no action occurred; paths without event metadata report unavailable.
- **Shared-date technical observations** — available market comparisons now
  show maximum observed drawdown and distance from a 20-shared-close average
  for each symbol, with explicit observation dates and insufficient-data state.
  These provider-close measures are descriptive and may reflect corporate
  actions; they are not trading signals.
- **Dated fundamentals candidates in market comparisons** — an on-demand
  panel checks each pair's observed window for source-reported revenue, net
  income, EPS, and free-cash-flow releases. Estimated dates are excluded;
  missing coverage and per-symbol failures remain explicit. Values retain
  provider units and no historical revision fidelity is claimed.
- **Private Brain retrieval evaluation harness** — a read-only runner scores
  dated, owner-reviewed cases for current/history recall, chronology order,
  unrelated-source intrusions, and index freshness. Real Hermes cases remain
  private and must be measured before changing retrieval weights.
- **Brain Log evidence change signals** — opening a saved memo compares dated
  citation identities with live owner-scoped records and marks matching,
  changed, unavailable, or unverifiable evidence. The saved answer remains
  immutable, and the UI warns before promoting a memo with changed evidence.
- **Reviewed Brain-to-Note promotion** — a saved Brain memo can become an
  editable, user-confirmed Note with provenance back to its immutable source.
  The Note enters normal indexing; the memo itself stays out of retrieval.
- **Browser Brain Log** — completed Second Brain answers can be saved explicitly
  and revisited as dated research memos with their original citations. The log
  supports title, symbol, tags, annotation, pinning, and confirmed deletion;
  partial or degraded answers cannot be saved.
- **Brain Log persistence foundation** — authenticated users can explicitly save
  completed Second Brain answers as owner-scoped, immutable research-memo
  snapshots with dated citations and model provenance. Organization metadata can
  be edited and memos can be listed, read, filtered, pinned, or deleted without
  placing derived model output back into the retrieval index.
- **Time-aware Second Brain evidence** — private-memory chunks and citations now
  carry effective, recorded, and updated timestamps. External note ingestion
  accepts an optional source `effective_at` distinct from ingestion time, and
  citation cards expose the date used by synthesis.
- **Effective-date note controls** — the Notes composer and editor can now set
  or clear when information applied, converting the browser-local value to the
  timezone-aware API contract. Notes distinguish effective time from their
  last update in the record.

### Changed
- **Raw Alpaca comparison path** — cross-market comparisons now request raw
  Alpaca stock bars regardless of the general Alpaca adjustment setting and
  disclose the selected bar feed plus raw adjustment. Other Alpaca workflows
  retain their configured setting; feed identity is not price validation.
- **Point-in-time fundamentals dating** — ingested FMP records retain their
  fiscal period end and use only source-reported filing/acceptance dates that
  follow it; otherwise availability is conservatively estimated and marked.
  Missing release dates are no longer replaced with ingestion time, FY annual
  estimates use the annual lag, and as-of snapshots prefer dated fiscal periods
  and confirmed releases. This does not yet expose fundamentals in comparisons.
- **Temporal retrieval and supersession** — Second Brain queries retrieve a
  broader semantic candidate pool and apply a bounded recency signal only among
  relevant evidence. Dated context instructs synthesis to treat newer
  incompatible evidence about the same subject as the current view, preserve and
  cite the superseded history, and report ambiguous chronology instead of
  flattening every note into an equally current claim.
- **Visible Notes and indexing lifecycle** — Notes now expose initial loading,
  request failure with retry, and the queued background-indexing state after a
  save. Manual Second Brain reindexing reports active work and its final chunk
  totals instead of looking like a stalled screen.
- **Provider-tolerant Second Brain answers** — an unsupported, empty, or
  interrupted provider stream now retries through the ordinary chat-completion
  contract and replaces partial output with the complete answer. The Brain only
  reports the LLM unavailable when both provider paths fail. Streaming now emits
  idle heartbeats for reasoning models, requires a provider completion marker,
  raises the normal Second Brain synthesis budget from 600 to 2,048 tokens, and
  retries token-limit truncation once at 6,144 rather than presenting a cut-off
  answer as successful.

### Fixed
- **Proxy suggestion clicks** — clicking a search suggestion now adds the proxy
  as reliably as selecting it with Enter; pressing the option no longer blurs
  the picker before the click can be handled.
- **FRED key in Docker Compose** — forward `FRED_API_KEY` from `.env` into the
  backend container so on-demand US macro context can use a configured key.
  The panel now labels its series as US-wide rather than
  ticker-specific and distinguishes missing configuration from empty results.

## [1.7.0] - 2026-09-15

The **"multi-currency portfolio accounting"** release completes v1 with one
explicit reporting base for mixed-market portfolios. Current values, dated
ledger activity, P&L, allocations, risk history, benchmark comparison, and
return attribution now use traceable FX evidence or expose an actionable
partial/degraded state instead of combining incompatible currencies.

### Added
- **Base-currency historical portfolio analytics** — risk metrics and benchmark
  overlays now value every retained price observation through dated FX into the
  portfolio accounting base. A batched resolver obtains one provider chart per
  currency pair instead of issuing a request per trading day, while retaining
  the same prior-close, freshness, and maximum-gap rules as point valuation.
  Attribution now separates security return, currency return, and their exact
  multiplicative interaction at portfolio and holding level, including boundary
  dates and FX rates. These endpoints identify their open-holdings methodology
  and return partial evidence instead of substituting cost basis, parity, or a
  flat benchmark when price, denomination, or FX history is unavailable. The
  constant-quantity comparison starts only once the complete current basket was
  open, so a later acquisition is not misreported as an investment gain.
- **Base-currency portfolio accounting contract** — portfolio list, detail, and
  primary Manager analytics now share one backend calculation engine. Holding
  costs and ledger activity use dated FX rates, current marks use current rates,
  fees retain their independent denomination, and realised P&L is replayed from
  converted transaction history. Reconciled open cost basis is also replayed
  from dated acquisitions, avoiding the false result produced by converting a
  multi-date foreign lot's final native average at its first date. Responses
  keep native/base evidence and the exact FX inputs, report `complete`,
  `degraded`, or `partial`, and set dependent
  totals to `null` when a quote, date, denomination, or rate is unavailable
  instead of assuming parity or zero. Deterministic tests cover mixed-currency
  totals, dated gains, YTD income, stale rates, missing inputs, and agreement
  across the three API surfaces. Portfolio Manager consumes this contract for
  its aggregate cards, base-currency position P&L, ledger cash deltas, and
  actionable partial/degraded warning instead of relabelling converted values.
- **Explicit portfolio ledger currencies** — portfolio base currency is now
  named and editable in Portfolio Manager; holding cost basis, transaction
  amounts, and fees persist their own currency fields. The additive `0014`
  migration leaves legacy denominations nullable instead of guessing from the
  portfolio, preserves supplied evidence across downgrade/version replay, and
  is covered by SQLite startup plus disposable PostgreSQL schema checks. New
  UI writes include currency, CSV imports accept a currency column, and mixed or
  unknown row-level amounts are labelled or withheld instead of silently
  formatted as the portfolio base. Legacy holding costs, transaction amounts,
  and nonzero fees with unknown denominations provide a per-row repair action
  and focused dialog instead of an unactionable warning or controls crowded into
  monetary cells.
- **Traceable FX valuation lookup** — `GET /api/forex/rate` now resolves a
  current or dated conversion between supported currencies with the provider,
  source symbol, effective timestamp, cache state, freshness, and explicit
  degraded reason. Historical requests use the last market close on or before
  the requested date, identity conversions remain auditable, and missing or
  unacceptably distant rates fail instead of silently becoming `1.0`.

### Changed
- **Base-currency dashboard and allocation convergence** — the owner-scoped
  primary-portfolio response now derives holdings, cash, net liquidation,
  unrealised P&L, day change, and sector/industry allocation from the shared
  accounting engine. Home, Cockpit, Launchpad, and exposure widgets consume the
  explicit portfolio base and accounting status instead of inferring a currency
  from holdings or filling incomplete totals with zero. Position reports retain
  one row per lot with native cost currency and portfolio base, avoiding
  currency-agnostic weighted averages in synchronous exports.
- **v1 roadmap accounting boundary** — base-currency portfolio accounting is now
  the explicit v1.7 milestone rather than an unspecified post-v1 limitation.
  The planned contract distinguishes portfolio, transaction, and instrument
  currencies; uses traceable current and historical FX inputs; normalizes ledger
  and analytics outputs on the backend; and degrades explicitly when conversion
  is incomplete.

## [1.6.0] - 2026-09-10

The **"stable baseline"** release completes v1's fork-consolidation arc: the
retained product now has deterministic browser and PostgreSQL gates, a shared
resilient AI-insight lifecycle, measured cold-route boundaries, a generated
public API contract, and a verified fresh-install path before v1.7 establishes
base-currency portfolio accounting and v2 begins cross-market intelligence.

### Added
- **Disposable clean-install verification** — CI now builds the application with
  the locked Node 22 frontend and Python 3.11 runtime, migrates and boots a fresh
  PostgreSQL/pgvector plus Redis Compose project, checks health, SPA, Swagger,
  OpenAPI, and fresh-database authentication, then destroys only its
  CI-namespaced volumes. Docker build context exclusions keep local databases and
  caches out of images, while blank template credentials preserve honest no-key
  first boot. The newly exercised deep-health endpoint now reports Redis and
  SQLite cache-tier readiness instead of failing on a missing cache method.
- **Generated API contract** — a complete checked-in OpenAPI document and human
  endpoint/family matrix now cover every backend operation, including effective
  bearer middleware, API-key permission, unauthenticated, and audited product
  state metadata. Runtime `/docs` exposes the same accurate authentication
  boundary, the schema-generator dependencies are pinned, and CI rejects
  generated-reference drift.
- **Disposable PostgreSQL CI contract** — a separate pgvector/PostgreSQL 16 job
  now migrates a fresh `openterminalui_ci` database, closes the migration gap for
  owner-scoped portfolios, notes, and API keys, and exercises portfolio plus
  external-note ingestion contracts. Normal pytest remains
  forcibly isolated on SQLite; PostgreSQL tests require GitHub Actions, an
  explicit localhost opt-in, and `_ci`/`_test` database and user names,
  preventing accidental use of the deployment database.
- **Cancellable AI insight lifecycle** — market, risk, portfolio, screener, and
  backtest insight cards now use a shared NDJSON progress contract with explicit
  cancellation and stable non-streaming fallback. Browser cancellation stops the
  server-side provider task rather than leaving inference running. Compatible
  providers now stream structured-response tokens through that lifecycle, giving
  the card real response-arrival progress while withholding sections until the
  complete result passes schema validation. Unsupported, interrupted, empty, or
  invalid streams fall back within the same bounded lifecycle.

### Changed
- **Node 24 GitHub Actions runtime** — CI action majors now use their maintained
  Node 24 implementations, removing the runner's forced compatibility override;
  the application image remains on the separately versioned Node 22 LTS baseline.
- **Faster initial terminal load** — the decorative Three.js background now
  loads after the document and browser idle boundary instead of blocking the
  first route, and stays disabled for reduced-motion or data-saver users. The
  measured production entry plus router payload falls from about 219.4 KiB to
  93.2 KiB gzip while preserving the immediate CSS terminal background. News
  now draws its small sentiment trend with accessible SVG, and Screener defers
  its optional chart workspace, removing the 134.8 KiB gzip Recharts dependency
  from both cold default routes. Backtesting now waits for a completed result
  before loading its chart, heatmap, mosaic, and 3D analytics modules, removing
  about 433.4 KiB gzip from the pre-run route path in the measured production
  build while preserving the complete result workspace.
- **Validated AI results and typed degradation** — shared insight output is
  published only when it satisfies the section schema, with one bounded repair;
  disabled, unavailable, timed-out, invalid, and provider-error states are typed
  and rendered with actionable card copy. The server owns the generation deadline.
- **Deterministic browser-test foundation** — consolidated Playwright on one
  root configuration, seeded a stable test identity, isolated each run's SQLite
  state, classified the retained legacy journeys, and restored a focused
  Chromium login plus authenticated shell/navigation smoke set to regular CI.
  Backtesting now also has a provider-free submit/poll/result smoke journey that
  verifies the production lazy result workspace with deterministic analytics.

### Fixed
- **Automation API-key listing** — map the persisted `key_prefix` field to the
  public `prefix` response contract so Settings can retrieve created keys without
  a FastAPI response-validation failure; full key secrets remain creation-only.

## [1.5.0] - 2026-09-07

The **"fork consistency"** release gives the retained product one identity and
one set of defaults and contracts. Repository links, versions, current
documentation, generic market context, and instrument currency/locale semantics
now describe OpenTerminalUI rather than leaking accidental upstream or
India-first assumptions.

### Changed
- **Portfolio holding-entry clarity** — the portfolio thesis and add-holding
  controls now share a responsive wide-screen row, while symbol, quantity, unit
  price, and purchase date have persistent visible labels and an accessible form
  grouping at every viewport size.
- **Instrument-aware currency and locale semantics** — provider currency metadata
  now takes precedence over symbol/market inference in security, portfolio, and
  screener views; chart and backtest fallbacks share the same exchange-aware
  currency map. Financial-statement units follow the currency a value actually
  resolved to, including honest native-currency fallback when FX is unavailable.
  INR is explicit on India derivatives, while generic charts, screeners, and
  timestamps no longer apply Indian digit grouping globally. Mixed-currency
  portfolio and journal aggregates are identified instead of receiving a false
  single-currency label.
- **Market-context defaults** — generic screener, backtesting, chart, factor,
  risk, report, Model Lab, Portfolio Lab, symbol-search, and paper-trading paths
  now inherit the selected market or fall back to the fork-wide US/NASDAQ
  context. New and imported chart panes use US context; legacy momentum runs no
  longer suffix US tickers with `.NS`; generated tear sheets fall back to SPY;
  and chart caches include market identity. Explicit NSE/BSE choices and the
  India/F&O surfaces remain supported.
- **Fork identity and documentation contracts** — the login, status bar, and
  About screen now share the build-time package version and canonical
  `laanito/OpenTerminalUI` repository identity. Installation, architecture,
  database, contribution, and CI guidance now match the PostgreSQL-first
  application, current paths, and regular test gate; historical plans and
  partial API notes are explicitly separated from current sources of truth.

## [1.4.0] - 2026-09-04

The **"surface truth"** release turns the inherited application map into an
intentional product contract. Reachable pages and APIs are classified, empty or
unsafe compatibility products leave primary discovery, duplicate implementations
are consolidated, and configured or degraded behavior is made explicit.

### Added
- **v1.4 product-surface inventory** — checked-in classifications cover every
  generated OpenAPI family and every primary navigation destination. A CI guard
  fails when API-family tags drift without an explicit supported, gated,
  experimental, hidden, or removal decision.

### Changed
- **AI insight generation is grounded and provider-tolerant** — malformed JSON
  from otherwise healthy OpenAI-compatible models receives one bounded retry
  before degrading, with diagnostic server logs instead of a silent false
  "LLM unavailable" result. Home's Market Outlook now supplies the live prices
  and daily changes it is interpreting, while Market Outlook and Portfolio Risk
  Assessment stay disabled when their required observations are unavailable.
- **Second Brain capture paths are discoverable** — the active application rail
  and GO bar now expose the Trade Journal, the Brain links directly to journal
  and portfolio-thesis capture, and Portfolio Manager can create and edit the
  portfolio description used as its indexed thesis. Portfolio, holding, and
  transaction citations now return to Portfolio Manager, including after a
  metadata-only reindex correction.
- **Slow AI and NSE fallback reliability** — AI insight requests now allow five
  minutes in the browser, exceeding the backend's default four-minute model
  deadline so slow local inference can finish or degrade server-side. Direct
  unauthenticated `nseindia.com` access is now opt-in; when enabled, its first 403
  opens a process-wide circuit instead of refreshing sessions and retrying every
  symbol. Kite and Yahoo `.NS` paths remain available for India market data.
- **Configuration gates are visible and documented** — the sidebar and Home
  launcher now identify provider/market-gated destinations, Settings explains
  that market-data secrets belong in the host environment rather than browser
  storage, and Automation API Keys are distinguished from provider credentials.
  The Limitations matrix now matches the retained supported, partial, and hidden
  compatibility surfaces.
- **Duplicate APIs and route aliases consolidated** — Commodities and Forex now
  mount once, the provider-backed cached Volume Profile is the sole handler for
  its URL, and the surface guard rejects duplicate OpenAPI operation IDs and
  tags. Commodities now has an explicit configuration-gated API family.
  Intentional Backtest/Screener generations are documented; redundant v1 job
  wrappers were removed. Top-level Model/Portfolio Lab aliases now preserve child
  paths and query state while redirecting into their canonical layouts.
- **Watchlists consolidated on the owner-scoped contract** — all supported UI
  reads and add actions now use `/api/watchlists`, and update, delete, and symbol
  mutations verify ownership. Reports and dividend views read only the caller's
  lists; cache and news workers receive a symbol-only union across users.
- **Experimental primary surfaces adjudicated** — Economics is now explicitly
  FRED/provider-gated, while ETF holdings/overlap, Statistical Lab, and Pair
  Trading retain supported real-data contracts. Installation-global Model Lab
  and Portfolio Lab workflows are hidden from general discovery and show a
  direct-route warning until their persisted definitions and runs are
  owner-scoped.
- **Canonical project links** — the public documentation site, README,
  contributor guide, and in-app repository links now point to
  `laanito/OpenTerminalUI`. Removed the duplicate repository-wide Pages workflow
  created during initial setup so only the maintained `docs/site` deployment can
  publish the site.
- **GitHub Pages deployment maintenance** — upgraded the Pages workflow to
  Node.js 24-compatible action majors, removed an unauthorized attempt to enable
  Pages with the default workflow token, and made workflow changes trigger a
  deployment so they are exercised after merge.
- **Primary navigation reflects usable products** — Bonds screening, Hotlists,
  standalone Insider Activity, Relative Strength, and standalone Tape are hidden
  until real production data paths exist. Their direct routes and APIs remain
  compatible and honestly degraded; configured Yield Curve and DOM workflows
  remain visible.
- **Orphan frontend cleanup** — removed superseded Home, Crypto, and Login page
  implementations plus the unreachable Breakout Scanner page and its page-only
  presentation/test files. Active Home, Crypto Workspace, authentication,
  Screener, scanner APIs, and alert infrastructure are unchanged.
- **Cockpit is an honest compatibility surface** — removed fabricated AAPL,
  P&L, risk, and FOMC values from its legacy summary API. The endpoint now emits
  empty/null sections with explicit unavailable reasons, and Cockpit is hidden
  from navigation, home/about launchers, and command discovery until it becomes
  an authenticated, owner-scoped aggregation of real services.
- **Plugins are operator-only** — removed the local Python plugin loader from
  general navigation and Ops launch links, restricted discovery and process-wide
  lifecycle endpoints to administrators, and fixed rediscovery so it no longer
  silently forgets enabled runtime state. The compatibility page now states that
  host-installed plugins are trusted code and that no marketplace exists.
- **OMS and Ops are honest compatibility tools** — removed them from general
  navigation and replaced the fabricated operational console with measured,
  read-only feed, data-quality, and kill-switch state. OMS now identifies itself
  as an internal simulator, returns only the caller's orders and audit events,
  attributes fill audits to that user, and reserves global restrictions and kill
  switches for administrators.

### Removed
- **Ownerless watchlist storage and API** — removed the legacy
  `/api/watchlists/items` endpoints, `WatchlistItem` model, and `watchlist_items`
  table after migrating every runtime consumer. Existing rows cannot be assigned
  safely because they contain no owner identity, so the migration deliberately
  does not copy them into private user watchlists.

## [1.3.0] - 2026-09-02

The **"second brain gets depth"** release. v1.3 keeps private memory grounded in
the current user's own writing while making long sources, retrieval scope,
progressive answers, deliberate automation inputs, and documentation gaps
inspectable as that memory grows.

### Added
- **v1.3 chunk-aware Second Brain memory** — long private notes, journal entries,
  portfolio theses, holding notes, and transaction notes are split into
  deterministic, lightly overlapping chunks instead of one embedding per source
  record. Stable internal chunk keys preserve the original citation `ref_id` and
  expose a zero-based `chunk_index`; incremental reindexing embeds only new or
  changed chunks and prunes stale rows after replacements are safely persisted.
- **Inspectable Second Brain evidence scopes** — ask requests can restrict
  retrieval to validated private source types while omitted filters retain the
  all-private-writing default. The index status reports per-source chunk counts,
  and the UI shows filter chips and records the exact scope used for each answer.
- **Incremental Second Brain synthesis** — compatible OpenAI-style providers can
  stream grounded answer text to the UI over an authenticated NDJSON endpoint.
  The original non-streaming API remains available, retrieval/model fallbacks stay
  complete and cited, and interrupted browser streams retry through that stable
  path rather than leaving a partial answer presented as complete.
- **API-key external note ingestion** — `read_write` keys can idempotently upsert
  an owner-scoped private note at `PUT /api/v1/notes/external` using a stable
  source/external ID pair. This supports deliberate inputs such as Hermes YouTube
  summaries, adds provenance tags, and schedules normal Second Brain reindexing.
- **On-demand journal completeness review** — the Trade Journal can explicitly
  scan the current user's entries for absent rationale, outcomes, emotions, setup
  labels, and stale open-trade thesis updates, then open each result for editing.
  Checks are deterministic and do not invent facts, advice, or notifications.

## [1.2.0] - 2026-08-31

The **"research interrogates"** release. v1.2 turns the private research layer
from passive storage into an adversarial assistant: it challenges a thesis with
asset-appropriate market evidence and the user's own notes, while the News hub
adds optional, transparent LLM sentiment without making inference automatic.

### Added
- **Adversarial Interrogate research** for equities, crypto assets, and indices.
  The structured analysis pressure-tests the bull case, identifies missing
  evidence and disconfirming signals, and grounds its challenge in semantically
  related private notes when available.
- **Crypto- and index-aware research context.** Crypto interrogation uses
  tokenomics, dilution, TVL, fees, and on-chain context; index interrogation uses
  regime, breadth, constituents, and index-level market context instead of
  pretending either asset is an operating company.
- **Crypto-native and broader ticker news.** Keyless crypto RSS ingestion,
  crypto firehose routing, index news, and EU-aware search terms improve coverage
  outside US equities.
- **Optional batched AI article sentiment.** The backend scores and caches up to
  20 headlines in one structured LLM call and falls back per article to the
  classical lexical engine when the model is disabled or unreachable.
- **News hub research workflow.** Market-wide browsing, US/Europe/India/crypto/
  index slices, search and ticker scopes, sentiment drill-in, publisher-summary
  enrichment, and explicit on-demand AI scoring of visible headline batches.

### Changed
- **Asset-aware AI research** — stock, crypto, and index briefings/interrogations
  now use domain-appropriate facts and prompts. Coins are evaluated through
  tokenomics/on-chain context and indices through regime/breadth context rather
  than being treated as companies with issuer fundamentals.
- **On-demand News hub AI sentiment** — the main market, ticker, and search news
  feeds can score visible headlines in batches of at most 20, overlay concise
  rationales, and clearly identify LLM, mixed, or lexical-fallback results.
- **More portable structured LLM output** — the requested JSON schema is carried
  in the prompt for providers that ignore `response_format`, and truncated
  structured responses receive one larger-budget retry. Frontend AI requests now
  allow enough time for local and reasoning models to complete.

### Fixed
- **Fresh AI regeneration and note grounding** — Interrogate cache keys now
  follow each user's note state, and the UI's Regenerate action explicitly
  bypasses cached briefing/interrogation results. Unavailable insight generation
  is labelled honestly instead of being misreported as a lexical fallback.
- **News routing and classification** — crypto articles are tagged at ingestion,
  coin ticker requests use the crypto firehose, index headlines resolve, and EU
  company aliases no longer bias results toward unrelated US tickers.
- **Portfolio and PostgreSQL regressions** — projected dividends are included for
  regular distributors, sells reduce or remove their holding as well as updating
  cash, and screener materialised-store introspection works on PostgreSQL rather
  than relying on SQLite-only PRAGMA calls.

## [1.1.0] - 2026-07-05

The **"portfolio becomes real"** release. v1.0 hardened the *research* half of the
north star (never show fabricated market data as live); 1.1 turns that same
integrity lens on the *portfolio* half — a real cash/transaction spine, honest
realized-vs-unrealized P&L, and the retirement of the old global, shared-across-
users portfolio (a privacy contradiction) in favour of a per-user one.

### Added
- **Portfolio cash ledger** (v1.1 "portfolio becomes real", spine) — cash is now
  derived from the transaction ledger as the single source of truth: a buy debits
  cash, a sell/dividend/deposit credits it, a withdrawal debits it, and fees always
  cost cash. New `deposit`/`withdrawal` transaction types (cash-only, no symbol).
  `GET /api/portfolios`, `/api/portfolios/{id}`, and `/api/portfolios/{id}/analytics`
  now report `cash_balance` and `net_liquidation_value` (holdings + cash).
- **Portfolio transaction UI** (v1.1) — the Portfolio Manager can now record
  buy/sell/dividend/deposit/withdrawal transactions (the endpoints existed but no
  UI ever called them), with a live cash-impact preview and a trade-history table.
  New Net Liquidation and Cash metric cards surface the ledger balance.
- **Upcoming events in the Portfolio Manager** (v1.1) — dividends, earnings and
  corporate actions for your holdings now show in the Manager's events calendar,
  not only on the legacy view / dedicated Dividends page.
- **Deep analytics on the per-user portfolio** (v1.1, consolidation) — the
  Portfolio Manager now carries everything the old view had: correlation matrix,
  benchmark-overlay equity curve, the full risk-metric set (Sharpe, Sortino, beta,
  alpha, information ratio, max drawdown), an upcoming-dividend tracker, and
  Brinson + factor **attribution** — all scoped to the selected portfolio via new
  owner-checked `GET /api/portfolios/{id}/analytics/*` and `/attribution` routes
  (with a `primary` alias for dashboards).
- **AI Risk Assessment + backtesting in the Manager** (v1.1) — the local-LLM risk
  narrative (on-demand) and the backtester (seeded from the portfolio's holdings)
  now live in the Manager.
- **Sell from a holding row** (v1.1) — each holding has a "Sell" button that
  pre-fills the transaction form (sell / that symbol / full size / current price)
  so a sale is attributed to the position instead of typed from scratch.
- **Holdings CSV export** in the Manager (it already had CSV import).

### Changed
- **The equity portfolio is now per-user, full stop** (v1.1, consolidation) — the
  Portfolio Manager (`/api/portfolios`) is the only portfolio; the legacy
  manager|legacy view toggle is gone and every surface that read a portfolio
  (home, cockpit, HUD, launchpad, correlation dashboard, risk / stress / factor /
  dividends / reports) now reads the caller's own **primary** portfolio via
  `GET /api/portfolios/primary`.

### Removed
- **The global, user-less legacy portfolio** (v1.1, consolidation) — the shared
  `Holding` table and its `/api/portfolio`, `/api/portfolio/analytics/*`,
  `/api/portfolio/holdings*` and `/api/portfolio/{id}/attribution` endpoints are
  deleted. On a shared instance every user saw and edited the *same* holdings — a
  contradiction of the "private terminal" thesis; portfolios are per-user now.
  (The global `/watchlists/items` feed is unaffected.)
- **Tax-lot accounting** (the `TaxLot` model, `/api/portfolio/tax-lots*` endpoints
  and the Tax Lot Manager UI) — a jurisdiction-specific rabbit hole where a wrong
  number is worse than none; deliberately shelved.

### Fixed
- **Import from Legacy / bulk add crashed with a 500** (v1.1) — adding a holding
  auto-generated its `lot_id` from a second-resolution timestamp, so adding the
  same symbol more than once within a second (as the legacy import does) collided
  on the `(portfolio_id, symbol, lot_id)` unique constraint. Auto lot_ids now
  carry a random suffix, and a genuine duplicate `lot_id` returns a clean `409`
  instead of an unhandled `500`.
- **Realized P&L was proceeds, not gains** (v1.1) — analytics summed
  `shares * sell_price - fees`, overstating realized P&L by the entire cost basis.
  Now computed by replaying the ledger chronologically (running average cost per
  symbol): `shares_sold * (sell_price - avg_cost) - fees`, dividends excluded
  (they remain in `dividend_income_ytd`). New pure `backend/services/portfolio_pnl.py`.
  Annualized return now uses net liquidation (holdings + cash) as current equity.
  The "Total P&L" card is relabelled "Unrealized P&L" to match what it shows.
- Multi-portfolio analytics annualized-return crashed on portfolios whose
  transactions carried bare `YYYY-MM-DD` dates (naive vs. tz-aware datetime
  subtraction); inception dates are now normalised to UTC.
- Multi-portfolio analytics used India defaults for risk metrics (risk-free `0.06`,
  benchmark `NIFTY50`); now `0.04` / `S&P500` in line with the de-India defaults.

## [1.0.0] - 2026-06-29

The first tagged release. A **hardening** milestone: a coherent, honest,
installable product where every advertised feature works or is explicitly
labelled degraded. All release buckets are complete — integrity (A), de-India
defaults (B), robustness (C), the single-source version contract (D), and
ship-with docs (E). See `docs/wiki/Roadmap.md` → *Release plan* for the full
gate and `docs/wiki/Limitations.md` for the honest keys/limitations map.

### Added
- **Private second brain (RAG)** — flagship: ask-anything research grounded only
  in your own writing (journal, theses, position/transaction notes), with inline
  citations; provider-agnostic embeddings (Ollama `nomic-embed-text` default,
  `sentence-transformers` fallback) and a dialect-aware vector store (pgvector on
  Postgres, numpy cosine on SQLite). `POST /api/brain/ask|reindex`, `GET
  /api/brain/status` + a Second Brain page.
- **Generic notes capture** — one-step note capture anywhere (stock/crypto detail,
  watchlist rows, news, Portfolio Lab, Notes hub) feeding the second brain.
- **Crypto fundamentals** — tokenomics + on-chain TVL/fees (CoinGecko + keyless
  DefiLlama); `GET /api/v1/crypto/fundamentals/{symbol}`.
- **EUR display currency** — cross-rates-driven, instrument-currency-aware display
  engine (USD/EUR/INR) with correct per-currency symbol/locale/compaction.
- **Dividend calendar (real data)** — market-agnostic calendar/history/aristocrats/
  income via the corporate-actions service (Yahoo chart `events=div` + FMP), with
  labelled next-ex-date projections for regular distributors.
- **Scheduled reports + PDF generation backend**; **provider-agnostic LLM layer**
  (OpenAI-compatible, Ollama default); **economic data terminal** (calendar +
  macro dashboard).

### Changed
- **Postgres-first** persistence (SQLite opt-in); pgvector Postgres image
  (`pgvector/pgvector:0.8.3-pg16-trixie`, no migration).
- **De-India data layer** — unified `instrument_master` (US/EU/crypto sources),
  accent-insensitive search, EU Yahoo-suffix routing; market-overview/ticker-tape
  show US indices. NSE/BSE F&O stays supported.
- **External-client robustness (1.0 bucket C).** A shared retry-with-jitter +
  per-client circuit breaker (`backend/shared/http_resilience.py`) backs off on
  429/5xx instead of hammering a depleted provider, and response caching now
  covers **Finnhub** and **Yahoo** as well as FMP (the shared multi-tier cache
  incl. the persistent SQLite L3) to stop free-tier quota burn; 429/5xx never
  cached. Finnhub no longer force-appends `.NS` to bare symbols.

### Fixed
- **Silent-mock integrity sweep (1.0 bucket A, part 1).** Audited the backend for
  code that fabricated plausible market data when a real source was unavailable
  and presented it as live. Established a standard `degraded: {reason, source}`
  marker (`backend/shared/degraded.py`) + a reusable `DegradedBanner` so the UI
  always flags non-live data. Fixed the 7 critical sites:
  - **Market status** (`/reports/market-status`): removed the hardcoded
    index/commodity values + `random` jitter (NIFTY/SP500/gold/silver/crude…);
    missing quotes now stay null and the response is flagged degraded.
  - **Heatmap treemap**: stopped seeding synthetic price/change/volume per tile;
    tiles with no live quote render neutral and the response is flagged degraded.
  - **Tape** (`/tape/*`): removed synthetic bars and invented buy/sell order
    flow; only real trade-feed data is shown, otherwise empty + degraded.
  - **Historical OHLCV** (`historical_data_service`): removed the synthetic
    random-walk fallback so backtests/charts never run on fabricated history.
  - **Macro indicators**: the no-`FRED_API_KEY` fallback is now flagged degraded
    (previously only the calendar carried a `sample` flag, the macro dash didn't).
  - **Yield curve / 2s10s** (`fixed_income`): no-key/error paths return empty +
    degraded instead of a hardcoded curve.
  - **Bonds** (`/bonds/*`): replaced the hardcoded India-only bond universe,
    spreads, and ratings with empty + degraded (no live source wired yet).
- **Silent-mock integrity sweep (1.0 bucket A, part 2).** Extended the audit to
  the high-severity sites and a few the first pass missed:
  - **Hotlists** (`/api/hotlists`): the page 401'd because it used a raw `fetch()`
    that bypassed the bearer-token client — now routed through the authed `api`
    client. The endpoint itself was 100% fabricated (hardcoded prices + seeded
    sparklines) → now empty + degraded; default market de-India'd to `US`.
  - **Insider** (`/api/insider/*`): removed the auto-seeded fabricated India
    insider universe (`source="SEEDED"`); serves only ingested trades, else
    empty + degraded. Deleted the dead, mock-only `insider_monitor.py`.
  - **ETF** (`/api/etf/*`): removed the hardcoded screener (incl. NIFTYBEES),
    the AAPL/MSFT holdings placeholder, and the `random` fund-flows; empty +
    degraded instead. ETF FE components routed through the authed `api` client
    (same latent 401 as hotlists).
  - **Shareholding**: the no-source fallback no longer fabricates a "100%
    public" cap table — returns zeros + degraded.
  - **Sector rotation (RRG)**: removed the hashed-seed synthetic price series;
    empty + degraded when the price source is unavailable.
  - **Charts** (`/chart/{ticker}` + indicators): removed the synthetic
    random-walk fallback; empty + degraded instead of a fake series.
  - **Crypto correlation**: drops assets without real return history rather than
    back-filling a synthetic sine/cosine series; flags degraded when partial.
- **Silent-mock integrity sweep (1.0 bucket A, part 3) — real Binance crypto
  microstructure + derivatives.** Replaced the last synthesized-crypto sites with
  real Binance public-REST data (new `backend/core/binance_client.py` +
  `backend/services/crypto_derivatives_service.py`):
  - **Crypto heatmap depth** (`/v1/crypto/heatmap`): `depth_bid/ask_notional` +
    `depth_imbalance` are now the real best bid/ask from the spot order book
    (`bookTicker`, one call, cached), not `volume*price`. Symbols Binance doesn't
    list read as empty depth; no order-book coverage at all flags degraded.
  - **Crypto derivatives** (`/v1/crypto/derivatives`): `funding_rate_8h` is the
    real last funding rate (futures `premiumIndex`) and `open_interest_usd` is
    real (`openInterest` × mark price), no longer derived from `change_24h`.
    24h liquidations have no Binance REST endpoint, so they are read only from the
    live `forceOrder` WebSocket stream (`BinanceDerivativesState`); until that
    runner is wired they read 0 and the response is flagged `no_live_source`
    instead of being fabricated. `DegradedBanner` wired into both crypto tabs.
- **Silent-mock integrity sweep (1.0 bucket A, part 4) — real order-book depth.**
  The `/api/depth/{symbol}` REST route and the `/ws/depth` stream returned a
  fully **synthetic** order book for every market — prices, sizes, spread and
  imbalance were all derived from a `sha256(symbol:market:levels)` hash (a site
  the earlier audit missed). Both now serve real depth via `unified_fetcher.
  fetch_depth`:
  - **Crypto** → real Binance spot order book (`/api/v3/depth`, new
    `BinanceClient.get_order_book`); the FE panel detects crypto symbols so a
    crypto detail page no longer requests depth as an equity market.
  - **India** → already had real Kite/NSE depth in `fetch_depth`, but the route
    bypassed it; it's now wired through (real).
  - **US / EU equity** → no free Level-2 source, so the book is empty +
    `degraded` (`no_live_source`) instead of fabricated; `OrderBookPanel` shows
    the degraded banner. Real US/EU L2 is a roadmap item (Interactive Brokers).
  - Depth quantities widened to floats (crypto books are fractional); the
    synthetic `orderbook_service` generator was deleted.
- **De-India defaults (1.0 bucket B).** Western-oriented defaults across the app
  (India markets stay *supported*, just not the default): watchlist symbol search
  passes the selected market through instead of forcing NSE; home/sidebar F&O
  widgets default to `SPY` (sidebar label → "EQUITY ANALYTICS"); the portfolio
  risk/attribution/lab benchmark defaults to `S&P500` (FE + backend route &
  service defaults) and the default risk-free rate is `0.04` (was `0.06`).
  `NIFTY50`/`SENSEX` remain selectable benchmark options. The F&O heatmap's
  empty/error copy is now market-neutral ("F&O options data feed") instead of
  hard-coding "Kite API key required".
- **Relative Strength stub de-India'd + degraded (1.0 bucket A).** Every `/rs/*`
  endpoint (rankings, sector-rs, chart, new-highs) previously returned hardcoded
  fake Indian rows (RELIANCE/TCS/INFY…) presented as live; they now return empty
  + `degraded` and the FE defaults the universe to S&P 500. The real RS
  computation is a tracked post-1.0 follow-up.
- **Scheduled-report 422 on missing email (1.0 bucket A).** `POST
  /api/reports/scheduled` rejected a blank `email`; it now defaults to the
  authenticated user's account email and only errors when there's genuinely no
  address.
- **Index detail page (1.0 bucket A).** Navigating to a market index (`^GSPC`,
  `^NSEI`, …) rendered the full equity tab set — Financials/Peers/Valuation/
  Earnings/Shareholding — all blank, since an index has no issuer fundamentals.
  An index now shows only the chart-backed overview + notes, with an explicit
  "fundamentals don't apply to an index" note; price/chart/performance (which do
  apply) are unchanged. `isIndexSymbol` also keeps `^NSEI` from being treated as
  an NSE equity.
- **FMP corporate-actions migrated to `/stable`.** `corporate_actions.py` was
  missed in the original `/stable` migration and still used legacy `/api/v3`
  path-segment URLs that 404'd (dividends/splits/IPO calendar). Now uses the
  stable `/dividends`, `/splits`, `/ipos-calendar` shapes, skips crypto, and
  caches 404s as empty to stop log noise.
- **Portfolio asset classification for crypto (1.0 bucket A).** Crypto holdings
  (BTC-USD, ETH-USD, …) previously fell through the market classifier to the
  NASDAQ/US default — rendering a wrong US flag and collapsing into the "Unknown"
  sector. The classifier is now crypto-aware (`is_crypto_symbol` /
  `crypto_quote_currency` in `backend/shared/market_classifier.py`): crypto pairs
  classify as a global, 24/7 asset (exchange `CRYPTO`, 🌐 flag) whose display
  currency is the pair's quote leg (so BTC-EUR reads EUR, …USDT → USD), and
  portfolio sector allocation/attribution bucket them under "Crypto" instead of
  "Unknown". EU ETPs were already classified correctly via the deterministic
  foreign-suffix map.
- Full FE↔backend API audit (`/v1/...` path/shape mismatches; unmounted economics
  router; shadowed watchlist-items route).
- Ticker tape: real commodity values (GC=F/SI=F/CL=F were missing from the fetch
  list → permanent mock), clickable duplicate scroll segment, correct index/Nikkei
  link symbols.
- Economic calendar always-empty (FE read `data.items`; backend returns a bare
  array) + de-India macro config and labelled `sample` fallback.
- Portfolio: correlation 500 on duplicate-ticker lots; display-currency on the
  movement axis and holdings table; `BTC-EUR` resolved as EUR (not USD) by reading
  the crypto pair's quote leg.

---

_Pre-fork upstream history is not tracked here; this changelog begins with the
fork's road to 1.0._
