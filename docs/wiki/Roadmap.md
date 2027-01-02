# Roadmap

> **North star.** An open, private terminal that helps an individual invest
> *without being fooled* — by markets, by hype, or by themselves — through
> AI-native research you can grow privately. The foundational fork goals
> (Postgres-first, frontend↔backend wiring, de-India data layer) are complete;
> new work serves that mission. Bloomberg parity is pursued only "just enough to
> be credible" — the differentiation is AI-native, private, open, multi-asset.
>
> **Fork direction (US / EU / crypto).** Re-centres the platform away from the
> NSE/India-first upstream toward US, EU, and crypto markets, on a Postgres-first
> stack with a local LLM. NSE/BSE **F&O** stays supported.

## Fork: Completed

- **Postgres-first persistence** hardening (default DB; SQLite opt-in)
- **De-India data layer**: retired the NSE-CSV `/search`; unified
  `instrument_master` universe seeded from free sources — US (Nasdaq Trader
  files), EU/UK (`pytickersymbols`), crypto (CoinGecko) — with auto-seed +
  periodic refresh
- **Search quality**: accent-insensitive matching, relevance bands, and
  context-weighted ranking by the active market/asset selector; Yahoo
  long-tail fallback
- **Crypto coverage**: CoinGecko universe/search/candles + **Binance** public
  WebSocket for live spot ticks
- **Foreign-symbol routing**: EU Yahoo suffixes (`.L`/`.DE`/`.PA`/…) classify
  deterministically and bypass the NSE/Kite path
- **Market-overview de-India**: home/dashboard/ticker-tape index widgets show
  S&P 500 / NASDAQ / DOW from the existing status payload
- **Frontend cleanup**: removed dead UI and swapped India-default tickers/
  baskets for US equivalents
- **News pipeline wiring fix**: corrected the frontend news/sentiment/AI API
  paths (the FE called non-existent `/v1/...` routes) and fixed a backend route
  ordering bug that shadowed `/news/sentiment/summary`
- **Full FE↔backend API audit**: cross-checked every `frontend/src/api/*.ts`
  call against the served route table and fixed all remaining path/shape
  mismatches in one pass — backtest job flow (`/v1/backtest/jobs` →
  `submit`/`status`/`result`), crypto movers path param, mutual-fund namespace,
  watchlist items (singular→plural), plugin enable/disable, fixed-income→bonds.
  Also fixed two backend wiring bugs the audit surfaced: the `economics` router
  was imported but never mounted (every `/api/economics/*` was a 404, plus a
  dead `settings.fmp_key` attribute), and the then-current enriched
  watchlist-items GET was shadowed by the multi-watchlist router. That ownerless
  compatibility feed was subsequently retired during v1.4 consolidation.
- **Provider-agnostic LLM layer**: replaced the LM Studio-specific client with a
  generic OpenAI-compatible `LLMClient` (default **Ollama** at
  `localhost:11434/v1`, also works with LM Studio, OpenAI, OpenRouter, Groq,
  vLLM, …). Added optional Bearer `api_key`, a structured-output fallback ladder
  (`json_schema` → `json_object` → text), and collapsed the old
  LM Studio/OpenAI/Ollama-native fork in `ai_service` into one path. Config via
  `LLM_BASE_URL`/`LLM_MODEL`/`LLM_API_KEY` (legacy `LM_STUDIO_*` still honored).
- **EUR display currency**: a cross-rates-driven, instrument-currency-aware
  display engine (`lib/currency.ts` + `useDisplayCurrency`). USD/EUR/INR selectable
  with correct per-currency symbol/locale/compaction (no more ₹-for-everything),
  converting from each instrument's native currency via the existing
  `/api/forex/cross-rates` matrix; retired the hardcoded `formatInr`.
- **Sentiment engine deps**: declared the intended classifier dependencies
  (`textblob` core; FinBERT extras in `requirements-ml.txt`) so the news
  per-article sentiment runs its designed FinBERT → TextBlob → lexicon ladder
  instead of silently degrading to keyword-only.
- **Crypto fundamentals** (first feature built *from* the north star): a new
  Fundamentals tab on the crypto detail page answering "is the price backed by
  real usage, or just a story?" — tokenomics (supply %, FDV/MCap dilution) from
  CoinGecko + on-chain TVL and fee revenue (MCap/TVL, price/fees) from keyless
  **DefiLlama**, each metric annotated in plain language with conservative
  "investigate this" cues. New `GET /api/v1/crypto/fundamentals/{symbol}`.
- **Private second brain (RAG)** — *the flagship north-star feature.* An
  ask-anything research partner grounded **only in your own writing**: it indexes
  your trade journal, portfolio theses, and position/transaction notes, embeds
  them locally, and answers questions with inline citations back to the source
  notes (e.g. "what setups lose me money when I'm anxious?"). Designed as a check
  against your own biases, not a cheerleader. Chat and embedding inference stay
  on-machine when both are configured with local providers; hosted providers
  receive the selected prompts and evidence.
  Embeddings use the same provider-agnostic OpenAI-compatible endpoint as chat
  (Ollama `nomic-embed-text` by default), with a local `sentence-transformers`
  fallback. Storage is dialect-aware: **pgvector** (ANN cosine index) on Postgres,
  in-process **numpy cosine** on SQLite. New authed `POST /api/brain/ask`,
  `POST /api/brain/reindex`, `GET /api/brain/status` + a Second Brain page.
- **Generic notes capture (feeds the second brain)** — a one-step way to jot a
  thought *anywhere* so the brain has something to remember without requiring a
  full journal trade. One per-user `notes` table (symbol-optional, context tag,
  optional source link) with authed CRUD `GET/POST/PUT/DELETE /api/notes`, indexed
  as a first-class brain source. A reusable composer is wired into the
  stock/crypto detail page (Notes tab), watchlist rows, the news page (per-symbol
  reactions), and Portfolio Lab positions, plus a standalone **Notes** hub
  (`/equity/notes`, `NOTES` command).
- **Dividend calendar — real, market-agnostic data**: the `/dividends` page
  previously returned hardcoded NSE mock rows (RELIANCE/TCS/INFY). Rewired all
  four routes (`calendar`/`history`/`aristocrats`/`portfolio-income`) to the
  corporate-actions service (Yahoo/FMP), so the calendar now covers the user's
  holdings ∪ watchlist (or a default US basket), history is real per-symbol,
  aristocrats is the S&P 500 index list with **live** trailing yields, and
  portfolio income is bucketed by month. Added Yahoo's chart `events=div` feed as
  a dividend source (far richer than the next-ex-date-only `calendarEvents`, and
  works for ETFs / EU names like JEIP.DE that the old path missed), plus a
  labelled next-ex-date **projection** from historical cadence for regular
  distributors that have no free forward calendar (`type: "Estimated"`). Added a
  currency-agnostic amount parser (`extract_amount`) — the portfolio dividend
  tracker used to strip only "INR", parsing every USD/EUR dividend to 0.0 — and a
  `DVD`/`DIV` GO command. Yahoo corporate-action lookups now try the bare symbol
  first and only fall back to `.NS`/`.BO` when it yields nothing.
- **Economic calendar — de-India + empty-results fix**: the calendar always
  rendered empty because the frontend read `data.items` while the backend
  returns a bare array (now tolerant of both). De-Indianized the macro config
  and mock fallbacks (dropped the India/RBI series and events; US/EU/China
  remain), and the `/economics/indicators` route now honors the `country`
  filter the frontend already sent. When no live source is available (no key or
  a rate-limited provider) the sample fallback is flagged `sample: true` and the
  UI shows a banner, so placeholder events are never mistaken for live data.
- **Portfolio currency display fixes**: the Movement & Historical Return chart
  axis was hardcoded to INR (`formatCompactInr` with Cr/L) — now routed through
  the display-currency engine (`formatCompactMoney`). The holdings table Avg Cost
  / Current / Market Value / P&L columns rendered bare numbers (DenseTable's
  `type: "currency"` emits no symbol and no conversion), so mixed-currency
  holdings were misleading; they now convert each holding from its native
  currency (suffix-aware, e.g. `.DE` → EUR; market fallback otherwise) into the
  active display currency with the correct symbol.
- **Scheduled reports + report generation backend**: wired the per-user CRUD
  routes (`GET/POST/DELETE /api/reports/scheduled`) on a new DB-backed
  `scheduled_reports` table (rehydrated into APScheduler on boot) plus on-demand
  `POST /api/reports/generate` returning a PDF (portfolio / stock / backtest).
  Scheduled delivery emails the report via SMTP, degrading gracefully when SMTP
  env isn't configured. Unblocks the Settings scheduler + SecurityHub export.

## Product generations

OpenTerminalUI's long-term north star is a **private, AI-friendly, multi-asset
decision terminal**. It should help a user cross-check opportunities using
worldwide market context, fundamentals, technicals, sentiment, portfolio
exposure, and private research; support investing, trading, and scalping across
spot and leveraged instruments; and eventually interact with brokers through
strictly controlled execution.

The adopted release targets and later north-star themes are:

| Generation | Primary promise |
|---|---|
| **v1 — Coherent, honest fork** | One product identity, intentional surface area, accurate docs/contracts, and no accidental inherited defaults |
| **v2 — Cross-market intelligence** | Markets and asset classes explain one another instead of remaining isolated screens |
| **v3 — UX and frontend overhaul** | Existing capabilities form coherent, discoverable workflows, beginning with Portfolio |
| **v4 — LLM interface through OTUI MCP** | A curated, authenticated tool interface lets external agents use intentional terminal capabilities without arbitrary endpoint access |
| **v5 — Functionality audit and repair** | Verify retained workflows end to end, repair broken or unwired capabilities, and make provider/configuration limits explicit |
| **v6 onward — New capabilities** | Resume feature expansion toward the north star after the frontend, agent interface and existing functionality are coherent |
| **Later — Multi-dimensional validation** | Fundamentals, technicals, sentiment, regime, portfolio context, and private evidence converge |
| **Later — Decision lifecycle** | Evidence → thesis → decision → position → outcome → review becomes one traceable loop |
| **Later — Multiple horizons and instruments** | Investing, swing, intraday/scalping, spot, and leveraged workflows have explicit risk semantics |
| **Later — Controlled execution** | Broker sync matures through paper and approval-gated orders into auditable, bounded automation |

Sequencing updated by the maintainer on 2026-11-25: **v3 frontend overhaul →
v4 LLM interface → v5 functionality audit/repair → new functionality from v6**.
The later themes above retain their goals, without assigning each to a particular
major release. They are not v3 release gates. This supersedes earlier unassigned
version references for the functionality audit and agent-native interface.

### v4 direction: an intentional OTUI MCP

Long-term destination: an external agent can operate OTUI remotely through MCP.
For v4, a curated subset is enough, but the maintainer's minimum (2026-12-03)
includes **the full Journal-entry lifecycle and full portfolio management** in
addition to instrument/private/saved research and dated Notes ingestion. This
includes management writes and deletion where the domain supports them; a
read-only portfolio or create-only Journal surface does not complete the release.
See the [v4 scope discussion](../design/v4/SCOPE.md) for workflow coverage, current
contract gaps and acceptance boundaries.
The [workflow inventory](../design/v4/TOOL_INVENTORY.md) maps current contracts,
including Journal lifecycle, browser-driven Portfolio import, existing operation
receipts and missing general correction semantics. The
[access/mutation proposal](../design/v4/ACCESS_AND_OPERATIONS.md) separates named
agent grants, routine unattended writes and explicit destructive authority;
the maintainer selected **OAuth from the outset** on 2026-12-03. The
[OAuth foundation](../design/v4/OAUTH_FOUNDATION.md) defines the proposed first
implementation gate and client/consent/revocation acceptance. The
[persistent storage slice](../design/v4/STORAGE.md) adds isolated lifecycle
services and an additive migration. The [connection slice](../design/v4/CONNECTION.md)
adds opt-in consent, connection review/revocation and a separately scoped protected
connection-check tool. Research and management tools remain to implement; this is
not the v4 release gate. Hermes connection and
[public instrument resolution/quote tools](../design/v4/MARKET_TOOLS.md) have
maintainer acceptance after #374. The
[daily closing-price history tool](../design/v4/HISTORY_TOOLS.md) requires separate
explicit `market:history` consent and has Hermes acceptance after #375. The next
[technical observations tool](../design/v4/TECHNICAL_TOOLS.md) exposes the existing
three measures with explicit `market:technical` consent and has Hermes acceptance
after #376. The next [private Note search](../design/v4/NOTE_RESEARCH.md) is limited
to eligible owner-scoped Note contexts with explicit `research:notes` consent.
The tested covered/unrelated Note queries have maintainer acceptance after #378;
broader semantic accuracy remains unverified. The
[Journal read slice](../design/v4/JOURNAL_READS.md) has maintainer/Hermes acceptance
after #379 for owner-scoped list/detail/paging with independent journal:read consent.
The [mutation receipt foundation](../design/v4/MUTATION_RECEIPTS.md) is merged as
#380. Installed [Notes ingestion](../design/v4/NOTE_INGESTION.md) create/index/replay/
lookup is accepted after #381. The [Journal domain slice](../design/v4/JOURNAL_DOMAIN.md)
is merged as #382. The [Journal lifecycle](../design/v4/JOURNAL_LIFECYCLE.md) is merged
as #383 with installed Hermes synthetic lifecycle/replay/conflict/recovery acceptance.
The [Journal review tools](../design/v4/JOURNAL_REVIEW.md) merged as #384 with
installed acceptance for tested unknown-unit coverage, paging and window rejection.
[Journal import](../design/v4/JOURNAL_IMPORT.md) merged as #385 with bounded atomic
CSV preview/submit/recovery under existing Journal writing, original batch/row
outcomes and no implicit indexing. The maintainer defers installed CSV acceptance
(2026-12-08); it is not passed. The
[shared account prerequisite](../design/v4/PORTFOLIO_ACCOUNTS.md) merged as #388 with owned
Portfolio settings services, revisions and derived-research cleanup for REST reuse.
The [account read slice](../design/v4/PORTFOLIO_READS.md) now exposes account
settings list/detail/primary under independent Portfolio reading and explicit
selected/all-owned consent. Merged as #389, its tested all-owned/single-account
connection/list/detail/primary flow has installed acceptance; other scenarios
remain automated coverage. The separate
[recorded holdings slice](../design/v4/HOLDINGS_READS.md) adds lot list/detail and
stored row notes under additional holdings consent, with installed acceptance for
the tested continuation/detail flow after #392. The independent
[ledger slice](../design/v4/LEDGER_READS.md) now exposes recorded transaction rows
and stored rationale with explicit event/unit semantics; its observed two-page
buy/sell and exact-buy detail flow has installed acceptance after #393. These
source reads do not expose verified balances, operation JSON/receipts or changes.
The [current report slice](../design/v4/PORTFOLIO_REPORTS.md) now adds one-account
shared accounting totals/coverage/FX evidence under separate consent and explicit
reporting currency. Provider/source/output limits and membership delivery checks
apply; no historical-return, snapshot or independent verification claim. Its
observed partial realized-basis-gap case has installed acceptance after #394;
other scenarios remain automated coverage. The
[account metadata slice](../design/v4/PORTFOLIO_ACCOUNT_WRITES.md) now adds zero-cash
all-owned creation, revision-checked name/mandate/benchmark edits and original
receipt recovery under separate consent. Its synthetic-only observed lifecycle,
replay, stale conflict and recovery have installed acceptance after #395. The
[reviewed deletion slice](../design/v4/PORTFOLIO_DELETION.md) now adds separate
destructive consent, expiring full-source review, locked comparison, cascade and
original deletion receipts; its observed synthetic-only empty-account flow has
installed acceptance after #396. The
[recorded operation slice](../design/v4/PORTFOLIO_OPERATIONS.md) now adds native-unit
cash/trade/non-cash opening events and original outcome recovery through a shared
REST/MCP writer, under separate operation consent. No broker execution or verified
buying power. Its six-event synthetic flow, explicit-null opening, exact buy replay
and complete ledger/holding readback have installed acceptance after #397/#398.
The [shared repair prerequisite](../design/v4/PORTFOLIO_REPAIRS.md) now moves REST
opening-evidence and recorded-unit rules into a shared service with atomic derived
research invalidation. The [opening-evidence read tool](../design/v4/OPENING_EVIDENCE.md)
now adds separately consented, bounded current/prior evidence; its synthetic flow
is accepted after #401. [Opening repair writes and recovery](../design/v4/OPENING_REPAIRS.md) now have separate consent and durable outcomes, with synthetic repair/replay/stale-conflict acceptance after #401. The [reviewed currency repair slice](../design/v4/CURRENCY_REPAIRS.md) now adds bounded review, required full-source guards, independent portfolio:currency:write consent, explicit unit changes/reason and durable original-outcome recovery. Audit-only migration0037 preserves financial sources; no FX or paired ledger/lot correction. The synthetic independent-unit/replay/stale/no-op flow has installed acceptance after #403. The [opening-cash denomination prerequisite](../design/v4/OPENING_CASH_DENOMINATION.md) now prevents shared REST base edits from silently relabeling nonzero or invalid recorded opening cash; it adds no remote authority.
[Zero-opening-cash base settings](../design/v4/BASE_CURRENCY_SETTINGS.md) now add separate portfolio:base:write consent, bounded review, required revision/reason and original-outcome recovery (audit-only0038); synthetic review/change/replay/stale/no-op/restore has installed acceptance after #405. The [creation-origin prerequisite](../design/v4/OPENING_CASH_ORIGIN.md) now records original opening amount/unit/creation timestamp for new accounts (nullable metadata0039, no legacy backfill), without enabling funded-base changes.
[Validated opening-cash valuation](../design/v4/OPENING_CASH_VALUATION.md) now shares captured-unit/date handling across account accounting, consolidated/MCP reports and history. Legacy numerical assumptions are explicit/degraded; invalid captures withhold cash-dependent totals. Installed read-only report acceptance after #408 confirmed separate legacy-origin degradation and realized-P&L coverage gaps; independent schema conformance was not claimed by the client.
[Legacy opening-cash recovery](../design/v4/OPENING_CASH_RECOVERY.md) now has internal storage/domain/read integration: preserved creation capture, separate later evidence/revisions, source guards and retained original outcomes (additive0040). Reports distinguish recovered evidence without private provenance text; that internal prerequisite added no public repair tool or grant authority. Separately consented [read-only opening-cash review](../design/v4/OPENING_CASH_REVIEW.md) is now implemented under portfolio:cash:evidence; installed read acceptance is complete after #411. [Separately consented cash recovery](../design/v4/OPENING_CASH_WRITES.md) now adds flat guarded writes and original before/after receipts; installed zero-opening synthetic recovery/replay/stale/no-op/correction/original receipt acceptance is complete after #412. The [funded-base contract](../design/v4/FUNDED_BASE_SETTINGS.md) now has its unit-safe account/REST/settings read prerequisite implemented: original opening units remain distinct from current base, and unknown units remain null. Refreshed installed read acceptance after #414 is complete. The guarded shared internal funded-base operation and retained original-origin audit are implemented (audit-only0041); separately consented funded review/set/original lookup now wrap it in common receipts with current original-target delivery checks. Separately consented [positive-opening MCP creation](../design/v4/FUNDED_ACCOUNT_CREATION.md) now removes manual fixture setup: a [fully remote test](../design/v4/FUNDED_BASE_ACCEPTANCE.md) pins creation receipts instead of pasted UUIDs. Installed captured-origin creation/replay/base-change/stale/no-op/restore/original-recovery acceptance is complete after #417; four synthetic fixtures remain for inspection, with no further change/cleanup authorized. Ordinary metadata and zero-opening grants stay unchanged. The [operation-correction contract](../design/v4/PORTFOLIO_CORRECTIONS.md) now has shared immutable effect capture (0042) and the internal guarded frontier void/amend domain with retained original outcomes (0043). Exact preimages are restored atomically and independent references remain unchanged; no raw ledger patch or public correction permission is enabled. Separately consented MCP review/void/amend/original recovery and post-conversion delivery checks are implemented under portfolio:operations:correct plus account/ledger reads; amendment also needs operation recording. Maintainer/Hermes fully remote frontier correction acceptance is complete after #421 on 2026-12-30: sale void/exact restoration, buy amendment/new identities, replay/recovery, stale rejection and replacement void. Five synthetic fixtures remain without further reuse/cleanup authorization; see [the accepted protocol](../design/v4/CORRECTION_ACCEPTANCE.md).

The [dependent-history audit](../design/v4/DEPENDENT_HISTORY_AUDIT.md) led to
recorded-order support in migration 0044 and a bounded [read-only simulator](../design/v4/DEPENDENCY_PLANNING.md).
The [proposed reconciliation contract](../design/v4/PORTFOLIO_RECONCILIATION.md)
covers separate consent, identity changes, atomic commit and recovery. Migration
0045 adds private manifest storage and transition verification. The private
[profile 2 frontier](../design/v4/PORTFOLIO_CORRECTIONS.md) now supports
single-operation correction. Bounded follow-up planning and authorized
delivery remain open. No account is enrolled. Broader
corrections and full Portfolio management remain open v4 work.
Broader source/domain research and explicit
Brain synthesis remain work;
no private access or financial mutations follow from public-market permissions.

Build an OTUI MCP as the preferred external-agent interface, including agents such
as Hermes. Select useful workflows and provide stable tool names, bounded inputs,
structured results, evidence dates/provenance and actionable failure states.
Do not mechanically expose the route inventory or keep granting ad hoc API-key
access to interesting endpoints. Existing documented integrations remain supported;
this direction does not revoke their contracts or remove the application's APIs.

Authentication, owner isolation, explicit read/write scope, auditability and safe
retry/confirmation behavior belong in the interface design. Distinguish research
reads, ingestion and mutations; exposing paper trading must not confer authority
for live broker execution. Exact tool inventory, transport, permissions and the
paper-trading boundary need discovery before implementation. No MCP implementation
or expansion of endpoint permissions is part of v3.

### v5 direction: make the retained application work

The v4 account-prerequisite validation also confirmed a retained scripting runtime
gap: Python execution reports timeout while its daemon worker continues running.
Repair termination/resource isolation and verify worker cleanup in v5. Until then,
run the infinite-loop timeout test in its own process so it cannot consume CPU
through the rest of the coverage suite. This does not add scripting MCP authority.

Maintainer feedback after merged #341 makes the
[US/EU PCR provider rebuild](../design/v5/PCR_US_EU_REBUILD.md) an explicit v5
workstream. A US basket/adapter exists, but non-US derivatives still route through
NSE and no EU options provider is wired. Provider selection, ratio/contract scope
and trustworthy history need rebuilding; this is not satisfied by the v3 UI pass.
The attempted FMP options path conflicts with its current official FAQ. Candidate
providers and their unverified access/granularity limits are recorded in that plan.
No v3 gate or v4 MCP implementation is added.

**Futures follow-up after merged #344:** the maintainer confirms that the
implementation remains hardcoded to NSE/NFO. Rebuilding it for verified US/EU
futures is an explicit v5 item, alongside PCR. Replace hardwired market routing,
resolve actual exchange/contract identities and expiries, connect contract history
and preserve native currency, lot/tick units and quote provenance/freshness.
Preserve intentional NSE support. Unsupported markets must report unavailable;
underlying-stock candles do not establish futures-contract coverage. Provider
selection and real-provider acceptance remain open. The v3 layout acceptance
does not complete this functionality work or expand v4's MCP scope.

Inventory supported workflows and verify frontend → API → service/provider →
persistence → displayed outcome, including configured real-provider checks where
appropriate. Start from the recorded Workstation and other legacy gaps; distinguish
product bugs, missing wiring, unsupported contracts and unavailable configuration.
Repair retained capabilities and reconcile their documentation/availability rather
than treating layout fixtures as functional sign-off. Capture safe repeatable
acceptance checks. This is the destination for the broader functionality audit
previously deferred without a version, not a mandate for new features in v3.

New analytical, decision-lifecycle and execution capabilities resume from v6
onward after these foundations; their exact release scopes remain to be agreed.

**Host findings recorded after #315 (2026-11-25):** the maintainer accepts the
macro/FX frontend, while reporting the following for v5 verification and repair:

- **F&O:** mainly hardcoded Indian values, with suspected stale content. Audit
  provenance, static fixtures, observation dates, contract expiries and refresh
  paths. Preserve intentional NSE/BSE support; distinguish market scope from
  hardcoded or stale data. Staleness has not yet been reproduced in this audit.
- **Forex:** sample data appears in the running instance. Trace the fallback
  trigger and verify authenticated provider-backed reads and freshness.
- **Commodities:** sample data appears. Verify quotes, futures curves and
  seasonality separately, including observed/projected/sample provenance.
- **Crypto derivatives (after #318):** non-live data observed by the maintainer.
  Verify configured provider/access coverage, timestamps and sample/fallback/proxy
  provenance. Root cause is unverified; frontend acceptance is separate.
- **Economics:** “Sample calendar events — no live source is available for this
  response.” Verify calendar wiring, configured provider access and date coverage;
  the banner alone does not establish the root cause.

These are host observations, not live functional sign-off or a verified
provider/authentication diagnosis. They do not expand the v3 frontend gate.

These are dominant promises, not isolated feature buckets. The journal is an
early decision-lifecycle foundation, derivatives contribute to broader instrument
support, and Hermes-compatible notes begin agent-native access, but none makes
its longer-term theme complete. The existing principles *don't get fooled* and *grow privately* remain trust invariants across
every generation rather than competing release themes.

The execution progression is deliberately conservative: **read-only broker sync
→ paper orders → proposed orders → human-approved execution → narrowly bounded
automation**. Permissions, idempotency, risk limits, audit trails,
reconciliation, and emergency stops are prerequisites; analysis never implies
authority to trade.

The version numbers continue to follow Semantic Versioning. A generation becomes
a major release only when its product promise and stable contracts are ready; the
table is direction, not permission to bump a major version for marketing alone.

<a id="v3-direction--technical-thesis-validation-deferred"></a>

### Later direction — technical thesis validation (deferred)

Clarified by the maintainer on 2026-11-03: the long-term technical-analysis
surface is substantially broader than v2.5/v2.6's descriptive overview. It should
include deferred methods such as Elliott-wave analysis, RSI, MACD, volume and
accumulation areas. Audit existing implementations and their data requirements
before deciding what is reusable; a route or chart overlay alone does not
establish a trustworthy analysis capability.

The research goal is to take assumptions ingested from videos and notes and
test them against the terminal's own technical evidence. Preserve the claim's
source, date, instrument, timeframe and any stated confirmation/invalidation
conditions; relate the resulting analysis back to that specific assumption.
Show support, contradiction/rejection or insufficient evidence with inspectable
inputs and limitations. Distinguish reproducible indicator calculations from
interpretive pattern hypotheses: Elliott-wave counts and accumulation-zone
interpretations can have competing explanations and must expose uncertainty.
Current revised history does not establish what was known when a video or note
was created. Volume-based work needs a suitable source/coverage contract beyond
the current adjusted-close-only foundation.

This belongs to the later multi-dimensional validation direction, not an additional
v2.6 requirement or a claim that these methods are implemented. The initial
snapshot surface preserves dated source/calculation identities so this later
validation can use traceable evidence rather than treating generated prose as
market fact. Full technical analysis remains distinct from broker execution.

### Decision-lifecycle bridge — Journal and Portfolio transactions (unscheduled)

Today Portfolio transactions are the execution/accounting ledger, while Journal
entries independently describe and score trades. A future decision-lifecycle workflow
should make the relationship explicit: when creating or editing a Journal trade,
the user can attach existing transactions from an owned portfolio and create any
missing transaction inline. For example, select an existing buy, enter a missing
sell, then confirm once to create the portfolio sell and link both executions to
the Journal entry. If the sell already exists, attach it rather than duplicate it.

The link must allocate quantities, not mark whole transactions simply
"matched": a trade may scale in/out across several executions, and one buy may
be reviewed through multiple partial closes. The portfolio ledger remains the
source of truth for quantities, cash, fees, currency, and realized accounting.
Transactions retain execution-specific rationale; Journal owns trade-level
strategy, emotion, outcome, and review. Creating a missing
transaction and its link must be atomic, owner-scoped, and idempotent. Existing
Journal SHORT entries remain journal-only until Portfolio supports short
positions. This is an unscheduled decision-lifecycle item, **not** a prerequisite
for the v2 time-aware-memory opening or a claim of broker execution support.

## v2.0.0 — Cross-market context (released 2026-10-15)

The v2.0 release scope is the **current cross-market context feature**, not the
entire long-term cross-market intelligence vision. The feature lets a user open
an asset's research context, select market proxies, and inspect actual dated
co-movement, return paths, optional currency context, source and adjustment
disclosures, and bounded on-demand evidence. It reports stale, missing, and
provider-failed data instead of constructing a plausible answer. The time-aware
Second Brain and Brain Log foundations built during this development cycle are
included, but no further Brain capability is a release gate.

Release preparation landed in PR #211. Maintainer testing then found a proxy
suggestion that could be added with Enter but not with a mouse; PR #212 fixed
that interaction. Host acceptance, tag and GitHub release are complete at
`7e467df`. Further evidence work belongs to subsequent minor versions.

v2.0 does **not** promise causation, a recommendation, automatically selected
market relationships, portfolio-wide context, grounded AI explanations, or
decision-grade adjusted technical signals. Those are candidates for later v2.x
increments, while multi-dimensional opportunity validation remains a later
north-star goal. The unresolved historical fundamentals, macro release/vintage, and
provider-session/adjustment contracts documented below are therefore not
hidden v2.0 blockers. Each needs its own explicit scope and acceptance criteria
before implementation. This boundary replaces treating every useful evidence
prerequisite as another mandatory pre-release PR.

## v2.1.0 — Filing-grounded US fundamentals (released 2026-10-18)

The next bounded cross-market evidence increment after v2.0 lets a user
inspect whether a selected SEC Company Facts value is supported by its own
filing. For the existing exact US ticker/CIK mapping, standard US-GAAP concept
set, and 10-K/10-Q forms (including amendments), connect a displayed fact to
the specific filing accession and an official filing artifact. Show the source
link, form, filed date, acceptance time when available, fiscal period, concept,
unit, and value. Compare differing values only for an exact concept, unit, and
fiscal period; do not infer which filing supersedes another.

The implementation must check the filing's own evidence before calling a value
corroborated. An inaccessible, unparsable, ambiguous, absent, or mismatched
filing must have a distinct, honest status; a submission-index match alone is
not corroboration. Fetches remain opt-in, bounded, and subject to the existing
SEC configuration and pacing rather than becoming a background archive crawl.
The release check is deterministic coverage of matching, amended/differing,
missing/ambiguous, and provider-failure cases, plus maintainer host inspection
of at least one configured US equity filing journey.

The API foundation is implemented as a separate, authenticated
`POST /api/market-context/sec-filing-fact-check`. It accepts one symbol and
selected fact, confirms an exact SEC ticker/CIK mapping and current Company
Facts membership, then checks filing metadata and reads the single XBRL
instance explicitly listed in that filing's official archive index. Exact
entity-wide concept, unit and fiscal duration are required; conflicting exact
values remain ambiguous. The response includes filing/instance links, observed
values, and recent-index acceptance metadata when available. A 2 MiB index,
12 MiB instance, XML complexity limits, a 45-second deadline and existing SEC
pacing bound each opt-in check. Unsupported instance formats and unparseable
documents have distinct outcomes.

The comparison browser now exposes **Check source filing** under each SEC fact
and each same-period differing disclosure. Its result shows the exact selected
and observed values, fiscal period, accession, source links and available
acceptance metadata, with an explicit check time. Results are scoped to the full
fact identity; a failed retry cannot leave a previous success visible. Checks
run only on demand, use a browser deadline longer than the backend's, and
support cancellation on unmount. A **Refresh SEC facts** action handles claims
that are no longer in the current aggregate. Deterministic UI tests cover
these paths. Host testing found SEC accession labels split across HTML elements
and padded-string CIKs in submissions; PR #215 fixed both formats. The
maintainer confirmed the NVDA filing journey works after that fix, completing
the feature acceptance gate. Release-prep PR #216 passed all CI jobs and merged;
the maintainer authorized publication, and tag/GitHub release `v2.1.0` were
published from `a1efc0c` on 2026-10-18.

This milestone does **not** deliver a complete historical SEC vintage, a
market-knowledge or dissemination timeline, non-US fundamentals, all XBRL
concepts or filing types, cross-issuer normalization, or automatic explanations
of past price moves. The broader revision-aware fundamentals contract and
tested historical coverage below remain later work; they are not silently
satisfied by corroborating selected filing facts.

## v2.2.0 — Grounded Comparison Briefing (released 2026-10-21)

The maintainer selected a bounded, on-demand synthesis of the user's chosen
comparison as the next outcome. It should explain what the supplied observations
show, cite the exact evidence supporting each statement, and distinguish observed
movement from possible context, conflicting evidence and unknowns. It must not
invent a cause, recommend an action or assert historical knowledge the sources
cannot establish. This is a descriptive briefing, not the full cross-market
explanation or multi-dimensional validation ambition.

The implementation sequence has three reviewable parts:

1. **Evidence contract.** Prepare bounded server-built evidence with packet-local
   citation identities, source/retrieval dates, actual pair windows, units,
   provenance and explicit coverage/caveats. Do not accept browser assertions
   as verified facts or silently fetch every optional provider.
2. **Validated synthesis.** Generate only on demand through bounded/cancellable
   model work. Require citations into the exact packet and reject malformed or
   unknown references. Distinguish unavailable evidence/model failure from a
   completed answer; a valid citation is not an automated truth verdict.
3. **Browser journey and acceptance.** Provide an explicit briefing action,
   progress/cancellation, inspectable citations and visible evidence scope.
   Selection changes or failed fresh requests must not leave an old briefing
   looking current. Deterministic tests plus configured host acceptance precede
   release preparation.

The first API slice, `POST /api/market-context/briefing-evidence`, fetches a fresh
comparison and projects only its shared-UTC native-provider-close returns.
It preserves available/unavailable pairs and fingerprints dates, values, source
metadata, ordering, caveats and explicit exclusions. `P1`–`P6` identify pair
records only within that packet. The hash is an identity, not a signature or
durable archive. A page's earlier comparison may differ from this new fetch.
The packet excludes optional news/fundamentals/SEC/macro, technical, FX,
adjusted/local-date views and private research; it must not imply those were
checked, absent or incorporated. The evidence-preparation endpoint itself performs
no synthesis and saves/indexes nothing.

The generation API now adds `POST /api/market-context/briefing` and
`/briefing/stream`, each preparing its own fresh packet. Per-statement references
must resolve to that snapshot; observations cover available pairs, and references
for materially limited/unavailable pairs and omitted scope cannot be left out.
Those structural checks do not prove that the text correctly describes a number,
states a limitation faithfully or obeys the no-advice/no-causation prompt rules.
The response explicitly labels this as reference validation, not fact-checking,
and always retains the unmodified evidence/caveat snapshot when one exists.
The stream sends progress and only the final checked result, never raw provider
tokens; non-streaming model providers work through completion calls. Health,
completion and one repair share the configured model deadline after the bounded
preparation stage. Evidence/model failures remain typed; cancellation stops work.
The comparison browser now offers **Generate briefing**, progress/cancellation,
manual retries and citations that open the attached snapshot. Prose is plain
text; source caveats remain visible beside it. Draft or applied selection,
window and reporting-currency changes invalidate previous work. The request
still includes only anchor/proxies/period, not the optional currency or panels.
Interrupted or failed retries cannot leave an older answer looking current,
and there is no automatic replay against a new snapshot. Deterministic API/UI
coverage includes desktop and narrow-screen journeys. The maintainer accepted the
live briefing on 2026-10-21 and confirmed the independent crypto quote-routing fix
from PR #221. Model capability may improve later, but is explicitly outside this
scope. Implementation, host acceptance and release verification are complete.
Release-prep PR #222 passed all three CI jobs and merged at `039c395`; following
explicit maintainer authorization, the tag and GitHub release were published on
2026-10-21. No saving/indexing is introduced. v2.3's later approved scope is
recorded below; remaining evidence ideas are not automatically release gates.

**Release gate:** citations resolve to the supplied snapshot; incomplete, stale,
conflicting, unavailable and mixed-basis inputs remain explicit; malformed,
uncited and interrupted model responses fail honestly; browser lifecycle and
identity tests pass; and the maintainer accepts a live useful briefing and a
degraded case. No new database schema is required by the initial evidence slice.

**Outside v2.2:** portfolio-wide context, automatic relationship discovery,
broader historical fundamentals/vintages, deeper macro publication-time audits,
provider acquisition as a gate, trade recommendations and execution. Saving
briefings into Brain Log or adding them to private retrieval is not implicit.
Multi-dimensional opportunity validation remains a later north-star goal. Other unchecked
items below remain later candidates, not automatically authorized follow-ups.

## v2.3.0 — Context beyond price (released 2026-10-28)

Approved on 2026-10-22: generate a briefing that connects a selected comparison
with explicitly included dated news and macro evidence. The user should
understand the comparison better than from a price summary alone and be able
to inspect the basis of each interpretation. Distinguish observed movement,
possible context, conflicts and what remains unexplained. Temporal overlap does
not establish a cause, and a valid reference does not certify model reasoning.

The review boundaries are:

1. **Deterministic context contract.** Project the existing source responses into
   a bounded, separately fingerprinted envelope around the v2.2 price packet.
   Keep exact per-pair windows, reference IDs, source links/times, units, flags,
   counts and explicit missing-data states. This first slice is implemented as a
   pure projection with tests; it performs no fetching or inference and changes
   no public API, model prompt or browser behavior.
2. **Bounded collection and interpretation.** Fetch only selected news/macro
   sources server-side, reuse existing providers, and extend generation to cite
   that exact envelope. Optional failure must preserve useful price evidence,
   not imply there was no news or relevant macro activity. Preserve deadlines,
   cancellation, no automatic replay, and the unselected v2.2 behavior. Implemented
   in separate authenticated context evidence/synthesis/stream endpoints, with
   exact source-to-pair references, explicit coverage checks and retained evidence
   on model failure. Context gets a bounded 40s collection budget (12s/source,
   three concurrent jobs) after price preparation; health/generation/one repair
   share the configured model deadline.
3. **Opt-in browser journey and acceptance.** Expose scope and explicit US/
   euro-area macro choices, source coverage and context citations; changing scope
   invalidates old work. Browser integration and deterministic desktop/narrow
   Chrome journeys are implemented. The default remains price-only; explicit
   source selections invoke the separate context endpoints. Context references
   open exact evidence, while source failures remain visible beside prose.
   Automated checks cover degraded/empty/provider-failure cases; the maintainer
   confirmed host completion for price-only and combined-context flows. Source
   inspection remains necessary: valid references do not establish useful prose.

Host feedback on 2026-10-27 confirmed price-only succeeds and selected news+macro
completed after its bounded repair. Diagnostics identified the first attempt's
`context_source_pair` violation; do not infer that the final answer was invalid
or that this diagnoses the earlier uninstrumented failure. The maintainer found
the fast model's information extraction/reasoning shallow and agreed to address
task-appropriate model routing in v2.4, not expand v2.3. Successful completion is
not a claim that all prose is fact-checked or that every host failure case was
manually tested. Backend/frontend metadata and API version are aligned to 2.3.0.
Local verification is recorded in [Releasing](Releasing.md). Release PR #229
passed build-and-test, clean-install and postgres-contract, then merged. After
explicit maintainer authorization, the annotated tag and GitHub release were
published from `3fb7de3` on 2026-10-28. No v2.3 release gate remains open. No
migration, new provider setting or Fast/Deep routing is introduced in v2.3.

News means bounded dated headlines from current feeds, not article-body research
or a complete historical archive. Treat headline text as untrusted provider data,
not instructions or verified facts. Initial macro scope is existing FRED US and
Eurostat/ECB euro-area observations, not new calendar providers. Reference dates
are not publication dates; current-vintage values cannot establish what investors
knew during the comparison window. Regions are selected, not guessed from tickers.

**Outside v2.3:** fundamentals/SEC, technical evidence, private notes, portfolio-
wide analysis, automatic proxy discovery, saving/Brain indexing, historical
market-knowledge audits, model upgrades, trade advice and execution. These do not
become compulsory sub-releases. Thesis-oriented multi-dimensional validation remains deferred; v2.3 improves contextual understanding, not an investment verdict.

## v2.4.0 — Task-appropriate models (released 2026-10-31)

Agreed on 2026-10-27, after the v2.3 host test: keep quick AI tasks responsive
without asking the same small model to perform every deep synthesis. Configure
two named generation profiles, **Fast** and **Deep**, and route tasks explicitly.
This milestone follows v2.3 closure; it is not another v2.3 release gate.

Started on 2026-10-28 after v2.3 publication and its post-release article. The
first slice audits the call sites and adds validated optional Deep settings,
immutable task/profile resolution and an explicit client-factory opt-in.
The comparison briefing integration now routes price-only and selected-context
synthesis through Deep, sharing one profile across health, repair, server/browser
deadlines and visible model identity. Deep unset retains the default model;
configured Deep failure never substitutes Fast. Shared stock/Interrogate,
market/collection, risk and backtest insights now also use Deep, with aligned
identity/deadlines and profile-aware research caches. Brain synthesis is also
integrated with an early deadline/identity announcement, bounded same-model
stream fallback, cancellation and preserved saved-model provenance. Experimental
filing analysis now uses Deep with a profile deadline, labelled lexical fallback
and durable provenance in an additive companion table; existing report columns
and historical engine values remain intact. News sentiment, stock emotion and
query intent now explicitly resolve Fast, share health/generation deadlines and
announce browser budgets/identity. Sentiment/emotion caches separate Fast
configurations; Deep-only changes do not invalidate them. Embeddings retain the
legacy factory. See the
[architecture task map](Architecture.md#model-profiles-and-task-routing-v24-foundation).
All twelve generation tasks are integrated and operationally host-accepted,
including Fast after #237 on 2026-10-31. The maintainer confirmed that answer
quality, source accuracy and acceptable response times were already tested in
the individual PRs, closing representative evaluation. The
[evaluation record](Briefing-Evaluation.md) records this acceptance without
inventing numerical timings or a controlled benchmark. Consolidated local exit
checks passed; release metadata is aligned to 2.4.0. Release PR #239 passed all
three CI jobs and merged at `e8aaddb`. After explicit maintainer authorization,
the tag and GitHub release were published on 2026-10-31. No v2.4 release gate
remains; broader v2.x candidates require their own scope decision.

**Interpretation-quality follow-up agreed 2026-10-29:** the maintainer confirmed
that comparison generation used the configured Deep model, but found the prose
too descriptive. Within this milestone's usefulness assessment, allow explicit
hypotheses, possible mechanisms, competing explanations and specific missing
evidence. Keep factual observations separate and citations anchored to their
observed inputs; they do not prove mechanisms. This deliberately extends the
initial descriptive briefing contract without adding providers, predictions,
recommendations or established causal attribution. The structured output/UI and
reference checks are implemented. After merging #233 the maintainer confirmed
the briefing works better, accepting the initial interpretation improvement.
The [briefing evaluation guide](Briefing-Evaluation.md) retains representative
cases for further assessment; no exhaustive scenario audit or cross-model quality
benchmark is claimed.

- **Fast:** sentiment scoring, classification and short summaries. **Deep:**
  Second Brain answers, comparison/context briefings, Interrogate and portfolio
  risk synthesis. Start implementation by auditing actual call sites and their
  contracts; no model-based router or automatic escalation chain.
- Each profile supports an independent model, endpoint, credentials and timeout,
  allowing one serving host or different providers. Keep embedding configuration
  independent; this work must not trigger reindexing or change embedding models.
  Never inherit credentials accidentally across provider endpoints.
- Existing `LLM_*` settings remain the Fast/default configuration. Without a
  configured Deep profile, retain legacy single-model behavior and show the
  resolved model honestly. Once Deep is configured, failure must not silently
  substitute Fast or incur an additional unrequested inference run.
- Resolve the profile consistently for client selection, health checks, request/
  repair deadlines, streaming/browser budgets and reported model identity. Show
  the selected profile/resolved model in affected AI experiences without exposing
  credentials. Keep cancellation, bounded repair, strict evidence validation,
  owner scope and existing degraded/no-model paths intact.
- Verify routing/configuration compatibility and failure isolation deterministically,
  then compare a small representative set of simple and deep tasks on configured
  models. Assess usefulness, source fidelity, citation correctness, unknowns and
  latency—not just schema validity. Profile names do not certify model quality.

**Outside v2.4:** choosing/purchasing/deploying a particular model, model training,
automatic model judges or multi-model voting, autonomous retries/escalation,
new evidence providers, broader thesis-validation features and execution. This
is bounded routing/configuration plus evaluation, not a general LLM framework.

## v2.5.0 — Technical context for comparison briefings (released 2026-11-02)

Agreed on 2026-10-31 after v2.4 publication and its chapter-20 article. Make a
small set of technical observations inspectable and optionally usable alongside
prices, selected news and macro context in the existing comparison briefing.
The outcome is a better-grounded research question, not an entry/exit signal or
a multi-dimensional investment verdict; that broader validation remains deferred beyond the UX overhaul.

Existing comparison panels already expose drawdown, a 20-close moving-average
gap, and separate provider-close/adjusted and shared-date/own-date views. Reuse
those foundations. Their current labels do not establish verified adjustment
quality, exchange sessions or historical vintages. A panel being open does not
authorize its contents as model evidence.

### Bounded delivery

1. **Price and sampling contract.** Audit the current comparison paths and
   choose a bounded supported path for technical evidence. Carry actual provider,
   price basis, adjustment meaning, observation dates/count, calculation window,
   freshness and missing/conflicting-data reasons. Distinguish provider-reported
   adjustments from what has actually been checked. Keep each asset's own
   accepted observations for its technical calculations, including crypto
   weekends; never substitute the pair's shared-date sample. Do not claim
   verified exchange sessions when only calendar dates are known. Withhold
   technical evidence that cannot satisfy the selected contract, leaving the
   price comparison usable. Do not audit every adapter or acquire new providers.
2. **Small deterministic observation set.** Start with a 20-close moving-average
   gap (trend), a 20-period close-to-close return (momentum), and unannualized
   dispersion of 20 close-to-close returns (volatility). Existing drawdown can
   remain as supporting context. Specify formulas, required warm-up, exact as-of
   dates, units and sampling; the return measures need at least 21 accepted
   closes. Never silently shorten a period, interpolate gaps, mix raw/adjusted
   values or let the model calculate the measures. Do not imply that 20 equity
   observations and 20 crypto observations span identical calendar periods.
   Insufficient or unreliable input yields an unavailable observation.
3. **Opt-in briefing evidence and browser inspection.** Add an explicit technical
   context selection, default off. Build bounded server-derived evidence with
   stable packet-local references, exact observation identities and caveats.
   The Deep briefing may cite supplied measures in observations or conditional
   hypotheses, but cannot invent indicator values, thresholds, trading signals
   or causal certainty. Coverage/failure states remain visible. Cancellation,
   model identity, bounded repair/deadlines and exact citation navigation retain
   the v2.4 contract; optional technical failures do not invalidate prices.
4. **Acceptance and release closure.** Test calculations and evidence fidelity
   with deterministic normal/flat, split/dividend, missing/conflicting-date and
   insufficient-history fixtures. Include equity versus crypto sampling and
   an unavailable leg. Browser checks cover selection, inspection, cancellation
   and degradation at desktop/narrow widths. Maintainer feedback on individual
   PRs records usefulness, source fidelity and acceptable response time as work
   lands; carry that evidence into release acceptance. Run consolidated release
   checks and align README/wiki/changelog before publishing.

**Exit condition:** a user can explicitly include the bounded technical set in
a comparison briefing, inspect the exact values/basis/dates behind its citations,
and receive useful conditional interpretation alongside existing news/macro
context. Ineligible evidence stays visibly unavailable; the original price-only
path and its sampling remain unchanged.

**Outside v2.5:** general indicator libraries, decision-grade trading signals,
recommendations, strategies/backtests, automatic proxy discovery, portfolio-wide
or private-note synthesis, Brain indexing, saving comparison briefings, new
calendar/data providers, complete split/dividend or exchange-calendar audits,
historical knowledge/vintage reconstruction, broker integration and execution.
The open technical-quality ledger below is narrowed only by the supported path
delivered here; it is not permission for an unbounded prerequisite sequence.

The first input-contract slice merged as #242. It adds bounded
per-asset source-consistency assessment without changing primary prices, making
new provider calls or including technical inputs in model evidence. Original
Yahoo fields survive adapter normalization, so dropped rows and duplicate source
dates cannot disappear from this assessment. Adjustment quality, sessions and
bar completion remain explicitly unverified. See the
[technical contract and source audit](Technical-Context.md). Deterministic
mean-gap, return and unannualized sample-volatility observations merged as #243,
with exact windows, warm-up requirements, per-metric unavailable
states and source-bound identities. Existing price/drawdown results remain intact.
Opt-in technical briefing evidence/validation merged as #244.
It projects the same fresh comparison, binds references to exact metrics/pairs,
requires coverage of each usable asset and preserves technical-quality caveats.
Default-off browser selection and exact metric/source/date inspection merged
as #245, with strict technical-envelope and reference checks. Scope changes
cancel and clear old work. The maintainer tested and accepted the completed
workflow on 2026-11-02. Implementation and host acceptance are complete;
consolidated local exit checks passed (1,517 backend tests, 600 frontend tests
and sixteen Chrome smoke journeys). Metadata is aligned to 2.5.0. Release-prep
PR #246 passed build-and-test, clean-install and postgres-contract and merged at
`fad1c95`. Following explicit maintainer authorization, the annotated tag and
GitHub release were published on 2026-11-02. No v2.5 release gate remains. Split PRs
where review benefits: contract/calculations, briefing integration, browser
journey and release closure are review boundaries, not a fixed PR quota.

## v2.6.0 — Technical context across AI research (released 2026-11-05)

Agreed on 2026-11-02 after v2.5 publication. Reuse the existing 20-close mean
gap, 20-period return and unannualized sample volatility of 20 returns in four
AI experiences. These are a useful initial technical layer, not comprehensive
technical analysis. No additional indicators are required for this milestone.

- **AI Investment Briefing:** provide relevant instrument-level technical
  observations alongside the existing research inputs.
- **Interrogate this coin:** let the adversarial review question a crypto thesis
  using supported technical observations, including its own calendar dates.
- **Portfolio AI Risk Assessment:** expose relevant holdings-level technical
  context, with explicit coverage and position relevance. Individual volatility
  measures must not be presented as portfolio volatility or risk without a
  justified aggregation method and the required joint history.
- **Second Brain:** make relevant technical observations available alongside
  retrieved research, preserving the Brain's time-aware source/citation behavior.
  Distinguish a current technical snapshot from a dated note and from evidence
  that was actually available at a past time. Do not silently index transient
  observations or generated interpretations as durable research facts.

Audit each workflow's current inputs before designing its integration. Reuse
the supported source/calculation contract where applicable, with exact values,
units, dates, freshness, provenance and quality caveats. Keep unavailable or
short history explicit and preserve usable existing evidence. Evidence inclusion
and coverage should be clear to the user; model interpretation must remain
distinct from deterministic observations. Retain Deep routing, owner scope,
bounded deadlines/cancellation and honest failure handling.

### Delivery sequence and acceptance

1. **Standalone instrument evidence.** Generalise the comparison-pair-bound
   input/calculation contract into a reusable instrument snapshot, with explicit
   lookback/as-of dates and sufficient warm-up (20 closes for the mean gap;
   21 for return/volatility). Preserve formulas, own-date sampling, provenance,
   freshness, stable identities and unverified quality dimensions. Keep existing
   v2.5 comparison semantics compatible; do not manufacture a comparison pair
   merely to collect single-instrument evidence.
2. **Instrument research consumers.** Integrate AI Investment Briefing and
   Interrogate this coin with inspectable technical evidence and clear coverage.
   Technical observations can support or challenge the narrative, without being
   treated as valuation, liquidity, positioning or entry-timing evidence.
3. **Second Brain.** Add bounded relevant-symbol selection and current technical
   snapshots alongside retrieved research. Preserve temporal/source citations
   and make snapshot timing distinct from the effective dates of research notes.
   Current observations cannot reconstruct historical investor knowledge.
4. **Portfolio risk consumer.** Add bounded holdings coverage and position
   relevance. Separate per-holding behaviour from portfolio-wide risk; no new
   covariance/correlation or portfolio-volatility calculation is required.
5. **Evaluation and release closure.** Verify source/calculation compatibility,
   short/unavailable/stale inputs, scope, relevant symbol/holding limits, cache
   freshness, cancellation and citation/evidence inspection. Evaluate whether
   the added context improves each workflow's answers on configured models;
   retain individual-PR host feedback through consolidated release acceptance.

**Exit condition:** all four workflows can use relevant, dated, inspectable
technical evidence while preserving their existing useful inputs and clearly
stating missing coverage. No model-computed indicators or fabricated values.
Implementation started on 2026-11-03. Standalone snapshot models/collection and
shared source checks/calculations merged as #251. The Investment Briefing and
Interrogate consumers merged as #252, with automatic
bounded technical collection on explicit Generate, exact metric references and
browser inspection, safe unavailable coverage, and contract/date-aware cache
keys alongside existing profile/owner/note scoping. Same-symbol note dates stay
distinct from current technical history. Brain merged through #253–#254 with
an explicit optional scope of at most three symbols, separate private
and per-asset metric citations, a bounded cancellable batch, same-model reference
repair and exact browser inspection. Explicit Brain Log saves retain captured
evidence through nullable JSON migration `0018_brain_technical_context`; older
memos are not backfilled, private citation rechecks do not refresh markets and
only reviewed promotion creates a new Note. Private ranking/embeddings and
automatic indexing remain unchanged. Portfolio risk merged as #255 and the
maintainer confirmed it works as intended:
explicit selection of up to three held symbols, server-owned membership and lot
quantities/cost-currency metadata, per-holding metric inspection and symbol-count
coverage. No value weights or aggregate technical risk are computed. Missing
risk metrics do not block selected technical evidence. Scope changes clear/cancel
old browser work, including a guard against late analytics from prior portfolios.
Release-prep #256 passed build-and-test, clean-install and postgres-contract,
merged at `fccb6b3`, and the maintainer authorized publication on 2026-11-05.
The annotated tag and GitHub release are published; no release gate remains.
Recorded host acceptance is qualitative and scoped to the tested workflows;
no numerical latency or independent source/reasoning benchmark is inferred.
No new provider, indicator
or public route is added. Host feedback exposed an overly
strict private-match gate: the follow-up allows explicit technical scope to
continue without private matches, labels the gap, requires only supplied
citations and skips synthesis if neither evidence source is usable. Three
short-window measures still cannot establish a long-term buying case.
The maintainer confirmed #254's Brain fix after merge, including the Add-button
blur/layout correction. Carry that acceptance forward. Release approval does
not imply a numerical latency or independent reasoning-quality benchmark.
Split PRs around reviewable shared-contract and consumer changes; no fixed PR
count is agreed.

**Outside v2.6:** additional indicators (including RSI/MACD), longer-horizon trend
expansion, volume/liquidity or derivatives-positioning feeds, new providers,
portfolio correlation/risk engines, historical technical reconstruction, trading
signals and broker execution. These remain later candidates. The inherited
layout audit below leads into the v3 frontend overhaul after v2 is finished.

## v2.7.0 — Filing-grounded comparison briefings (released 2026-11-09)

Agreed after v2.6 closure and its chapter-22 article. Bring filing-grounded
fundamentals into the comparison briefing, starting with a coverage audit and
an explicit interpretation contract. Started on 2026-11-06 with the internal
projection and [coverage audit](Fundamentals-Briefing-Contract.md). The audit
selects the existing SEC duration facts; the FMP/Yahoo PIT projection does not
retain units, fiscal start or accession. Conflicts are checked across all eligible
records before display limits. Explicit per-symbol fetching and a pair-linked
version-2 evidence envelope are implemented. Checked synthesis now uses mapped
filing/pair references, mandatory asset coverage and material limitations under
the existing Deep profile and bounded repair. The opt-in browser selector and
exact filing-group inspection are implemented, including scope cancellation,
strict client validation and desktop/narrow regression coverage. Implementation
PRs #259–#262 are merged, and the maintainer confirmed #262 as merged and tested.
Release-prep PR #263 passed all three CI jobs and merged as `4bc03cf`. Following
explicit maintainer authorization, v2.7.0 was tagged/published and verified on
2026-11-09. No v2.7 release gate remains.
No migration, provider, setting, dependency, persistence or embedding change is
introduced. Existing SEC configuration/access and source coverage still apply.
See the verification ledger in [Releasing](Releasing.md).

- Audit the existing SEC/FMP evidence paths, metric identities, units, fiscal
  periods, filing dates, conflicts and historical/revision coverage before
  selecting the eligible evidence set.
- Define a bounded, versioned briefing input with inspectable source references,
  dates and availability states. Keep current fetched facts, retained terminal
  observations and verified historical availability distinct.
- Let the briefing interpret eligible filing evidence alongside the selected
  comparison context, with conditional implications, alternatives and explicit
  gaps. Withhold unsupported historical attribution and revision claims; a
  filing date alone does not establish what investors knew at a trading instant.
- Preserve the existing briefing when fundamentals are unselected. Verify source
  references, conflicts, missing coverage and provider failures, then obtain
  maintainer feedback before release preparation.

The audit should determine a reviewable delivery sequence; no fixed PR count is
assigned. New providers, broad regional expansion, complete historical archives,
full technical thesis validation and frontend redesign are outside this scope.
Other v2 evidence gaps remain candidates, not compulsory releases before v3.

## v2.8.0 — Durable news and sentiment evidence (released 2026-11-18)

The approved final v2 increment is implemented through merged PR #283.
Release-prep PR #284 passed all three CI jobs and merged at `61599bc`. The
maintainer authorized publication; **v2.8.0** was tagged, published and verified
on 2026-11-18. No v2.8 release gate remains. v3 follows v2 close-out and begins with
Portfolio UX, without pulling optional backlog work into another v2 minor.

The delivered workflow saves complete bounded comparison evidence/results and
actual dispatched model inputs. Owner history reopens without inference; frozen
input reruns and current-source refreshes create separate linked children.
Explicit headline assessment retains exact supplied text, independent keyword
tone and Fast asset implication, original scoring/cache provenance and failures.
Up to five selected retained observations can inform a new checked Deep run using
frozen market context. Original captures remain unchanged.

The maintainer chose a **90-day standalone retention default** on 2026-11-17,
configurable via `NEWS_EVIDENCE_RETENTION_DAYS` (`0` disables). Saved runs protect
their references; owner deletion rejects pinned evidence. Bounded daily cleanup
waits one interval before its first sweep. Additive migrations 0019/0020 preserve
legacy research. Home ledger-history and BTC candle fixes discovered during the
milestone are included. See the [news evidence contract](News-Evidence-Contract.md)
and [release ledger](Releasing.md#v280-verification-ledger-released).

### Sentiment decision-model evaluation candidate

The maintainer highlighted [Ollama's System One support](https://ollama.com/blog/ollama-now-supports-jev-style-decision-models).
The announcement documents Ollama 0.35+ native `/v1/systemone` access and local
`nimble`/`tev1` decision models. This is a local evaluation option for the planned
structured scorer, not a drop-in chat-model name or an adopted new release gate.
Compare bounded finance-headline/target-asset judgments against the existing
baseline/Fast scorer before choosing a default. Preserve insufficient evidence
separately from neutral, exact rubric/model/input/output provenance and actual
scoring times. Deep interpretation remains a separate task. General benchmark or
confidence claims do not establish calibration on the terminal's own corpus.
No model installation, runtime-version verification or adapter is implied here.

### Evidence and replay contract

- Retain immutable snapshots of the exact title and supplied summary/excerpt used
  for scoring or synthesis, source URL/publisher, reported publication time,
  terminal retrieval/capture time, content identity and relevant symbol context.
  Record whether the input was headline-only, included a summary or was truncated.
  Snapshotting supplied text does not require crawling or archiving full articles.
  Later edits to the same URL create a new version; they never overwrite evidence
  already referenced by an analysis.
- Keep sentiment assessments append-only and linked to their precise text
  snapshot and scoring context, including the target instrument when relevant.
  Record score/label/rationale, engine/method/model identity, prompt/calculation
  version, scoring time and fallback/failure status. Rescoring produces a new
  assessment. Preserve the distinction between text tone, an inferred implication
  for a particular asset and actual observed investor sentiment; audit the
  existing scoring semantics before reuse. Confidence is not automatically a
  calibrated probability, and legacy unversioned scores must remain labelled.
- Capture the complete bounded comparison evidence packet and selection at
  analysis time, including prices and any selected macro/fundamental/technical
  inputs. Durable news alone cannot reproduce an analysis if its other inputs
  are fetched anew. Retain source/assessment IDs, original citations, schema and
  calculation/prompt versions, public model/profile identity and generation
  parameters, the rendered model input needed for inspection/re-run, and the
  completed answer or typed failure. Never persist connection credentials or
  authentication headers. Preserve recorded/retrieved/scored/generated times
  separately from source publication times; do not backdate old records into
  verified point-in-time market knowledge.
- Reopening a captured analysis loads its original evidence and result without
  provider fetches or inference. An explicitly requested re-run from captured
  inputs creates a separate linked result and preserves the original; a refresh
  from current sources is a different, newly captured analysis. Model/provider
  changes and nondeterminism mean replayable evidence does not promise identical
  newly generated prose. Record model-version limits honestly.

### Retention and ownership

Persist evidence used by an analysis independently of short-lived response/LLM
caches. The retention window for unreferenced article/assessment/run snapshots
must be explicit and configurable before cleanup is enabled. The agreed default is **90 days** from the latest capture/assessment recording;
`NEWS_EVIDENCE_RETENTION_DAYS=0` disables expiry. Saved runs do not automatically
expire. Protection does not restart the underlying recording-age clock.
This plan does not prescribe a new expiry for the existing global news table.

Saved analyses pin their referenced evidence for as long as those analyses are
retained. Ordinary TTL cleanup must not break their citations; deduplicated data
remains until all retaining references are released. Unsaved/expired captures
follow the agreed policy. Show retention/expiry status in the review flow.
Explicit deletion must be owner-authorized; if a retained analysis can lose a
source through such deletion, show that loss rather than silently replacing it
from the network. Retention cleanup is bounded and reference-aware; owner deletion rejects pinned
records. Saved JSON references are checked under short owner writer locks without
a schema migration or old-row rewrite.

Saved analysis and assessment access must enforce ownership, including lookup
by evidence/hash IDs. Existing installation-wide public news is not implicitly
made private; any shared immutable text storage must not expose another user's
analyses, research selections or private annotations. Choose the storage/access
boundary explicitly during the schema audit. Preserve PostgreSQL/SQLite parity;
review additive migrations, legacy-row preservation and cleanup on disposable
DBs before rollout. Migrations 0019/0020 add owner-scoped research tables; lifecycle cleanup adds
no further schema or old-row rewrite.

### Delivery and acceptance

1. Audit the existing ingestor, live news fallbacks, baseline scores, on-demand
   Fast scoring/cache and comparison collector. Define text/assessment/analysis
   identity, retention and ownership, including legacy provenance gaps, before
   reusing a score as durable historical evidence.
2. Implement the reviewed persistence/migration and capture contracts, with
   immutable revisions, safe deduplication, owner boundaries and reference-aware
   expiry. A cache hit must still be tied to the retained text/context/method
   that produced it; never relabel an old assessment as newly scored.
3. Add explicit, bounded sentiment of selected dated headlines and checked Deep
   interpretation using those retained references. Keep missing/failed/mixed
   scores, duplicate reports and incomplete feed coverage visible. A headline
   sample does not establish whole-market sentiment, future returns or causation.
4. Provide capture/reopen, explicit re-run versus refresh, citation inspection,
   retention/deletion UX and scope cancellation. Verify that provider edits,
   changed model results, cache expiry and backend restart cannot silently alter
   retained evidence or conclusions. Test SQLite/PostgreSQL persistence, owner
   isolation, retained versus unreferenced pruning and missing-source handling;
   obtain maintainer feedback before release preparation.

These are reviewable boundaries, not four compulsory PRs. Full web crawling,
complete historical news archives, calibrated market-wide sentiment, automatic
private-memory indexing, provider expansion, technical thesis validation and the
major frontend overhaul are outside this release. Historical macro
vintages and economic-calendar reliability remain separate candidates.
Capture is bounded to the comparison workflow; this does not redesign Brain Log
or the journal/portfolio decision lifecycle.

<a id="future-major-frontend-overhaul--layout-audit-as-discovery"></a>

## v3.0.0 — UX and frontend overhaul (released 2026-12-02)

The maintainer reported inherited overflow and poor stacking on 2026-11-02 and
initially requested a whole major frontend initiative. On 2026-11-14 the release
priority became explicit: **finish v2 first; v3 is the UX overhaul before further
feature expansion**. Finish the currently approved v2 scope and release close-out;
optional evidence backlog items do not automatically justify more v2 minors.
v2.8.0 is now published and its post-release documentation/blog are merged.
The maintainer authorized v3 discovery on 2026-11-18. Presentation reviews now
cover all 80 baseline render entries and optional default-off Mosaic; consolidated
acceptance and current manual/screenshots are merged as #363. The
[v3.0.0 release](../releases/v3.0.0.md) was published on 2026-12-02 from merged
#364 (`59ab9f7`) after all final candidate checks passed. The stable release is
marked latest and its annotated tag is verified. Multi-dimensional/technical
validation remains a later goal.

The [v3 discovery pack](../design/v3/README.md) contains a 27-view synthetic
Chrome audit, before/after Portfolio screenshots and an interactive local study.
The initial implementation bounded v3.0 to a shared foundation and Portfolio.
**Maintainer correction, 2026-11-20: v3 is the frontend overhaul.** Portfolio's
completed pilot is not a release gate for the whole frontend. Populated page
hierarchy, readable names/control labels, and usable secondary tools across
retained screens remain in v3.0; they are not automatically deferred to v3.x. The reviewed [acceptance criteria](../design/v3/SCOPE.md)
bound implementation. Non-cash receipts require accounting/history support, including
capital contributions in kind distinct from cash and acquisition cost. The study
does not change production behavior or establish those APIs.

The first implementation slice adds the responsive shell Menu, bounded shared
dialogs, wrapped/collapsible controls and status details, with reserved mobile
navigation space. All 834 frontend tests and 45 browser smoke journeys pass.
The next slice adds shared page/scope/data-state patterns, consumed by Portfolio's
modes and manager. Selected name/currency/benchmark remain visible; loading and
failed reads hide prior figures, retry preserves scope, and empty/partial states
are explicit. All 838 frontend tests, build and 47 browser smoke journeys pass.
Read-only consolidated reporting now adds `/api/portfolios/report` for all or
selected owned portfolios in an explicit reporting currency, preserving native
inputs, independent ledger replay, original lots and per-metric coverage. See the
[reporting contract](Portfolio-Reporting.md), including its opening-cash date
assumption and conservative identity grouping. The screen now uses that report
as its default, with original-lot expansion and a floating one/all selector.
Reviewed transactions are primary; a secondary modal records known/unknown-basis
non-cash openings with independent contribution valuation. Operations are atomic,
oversells are rejected and stable IDs support manual retry/result lookup.
The layout follow-up makes the top bar the single selection/creation/settings
entry, with original-lot tables per holding and one collapsed All movements table.
Sector/current-value allocation share the holdings area and complete reporting-
currency values. Advanced analysis follows that same selector directly below,
without a second portfolio list or duplicate holdings table. Unknown-basis
receipts and audited opening-evidence repair are now implemented: nullable cost,
independent current value/cash, weighted-pool P&L coverage and repairable entry
valuation/history without another movement. Repairs remain accessible after full
sale and retain revision/retry identity. Migration 0022 preserves existing data.
The populated keyboard/zoom/accessibility pass is complete locally, including
80-lot navigation, hidden evidence export, theme/contrast, real 200% browser zoom
and research editing regression coverage. See the [acceptance report](../design/v3/ACCEPTANCE.md).
Portfolio acceptance #293 is merged. The accepted Equity slice #294 moves context
beside latest price, keeps the chart above the fold, splits active studies from
a wide indicator-management drawer and improves shared panel/label readability.
The accepted Home slice #296 puts portfolio value/history first, with independent context,
readable widgets/axes and responsive launch controls; see the
[Home review](../design/v3/HOME_REVIEW.md). The accepted Security Hub pass #297 adds
independent research/context stacks, wrapping identity/actions, explicit missing
history and content-sized named tables; see the
[Security review](../design/v3/SECURITY_REVIEW.md).
The accepted comparison pass #298 puts observed paths first and uses full-width
briefing/saved-evidence reading with bounded lists and citation/focus preservation;
see the [comparison review](../design/v3/COMPARISON_REVIEW.md).
The accepted Brain pass #299 puts the question first, improves dated citations and
uses a bounded log list/full-width memo reader while preserving evidence checks
and reviewed promotion; see the [Brain review](../design/v3/BRAIN_REVIEW.md).
The accepted Notes/Journal pass #300 makes dated capture, source metadata and editing readable,
puts trade creation beside the page title, and gives full-width entry review its
own keyboard control. Completeness review is secondary; analytics failures and
save errors remain explicit. See the [Notes/Journal review](../design/v3/NOTES_JOURNAL_REVIEW.md).
The accepted News pass #301 puts readable headlines before secondary setup, with independent
sentiment/research context, explicit original-versus-AI labels, disclosed helpers
and honest failure/empty states. See the [News review](../design/v3/NEWS_REVIEW.md).
The Workstation pass discloses larger setup tools, preserves readable plot height
and per-pane controls, and reflows narrow matrices without rewriting saved layouts.
It reuses the wide indicator manager for each pane; existing replay, comparison,
persistence and chart tools remain available. See the [Workstation review](../design/v3/WORKSTATION_REVIEW.md).
The maintainer accepted #302's layout but reports functional gaps in Workstation
and other unspecified legacy areas. This is not live functional sign-off. A
broader functionality audit/repair track is assigned to v5 (see Backlog / unscheduled); it does not expand this frontend milestone.
The [Screener review](../design/v3/SCREENER_REVIEW.md) gives results full width,
discloses presets and the independent scan, labels query/formula controls and
keeps company inspection accessible at every width; #305 is maintainer-accepted.
The subsequent [Watchlist review](../design/v3/WATCHLIST_REVIEW.md) replaces the
permanent rail/crowded toolbar with readable scope/search, full-width notes and a
responsive heatmap. The [Saved Views review](../design/v3/SAVED_VIEWS_REVIEW.md)
then makes the all-scope library and shared scoped dialogs readable, preserving
capture/restore compatibility (#309 merged). The [Alerts review](../design/v3/ALERTS_REVIEW.md)
then labels and reflows the rule editor, history and delivery defaults, keeping
failed drafts and retrieval/confirmation feedback explicit; #310 is maintainer-
accepted. The [Settings review](../design/v3/SETTINGS_REVIEW.md) groups preferences,
automation, data and host setup with readable labels/cards and retained drafts.
The [Launchpad review](../design/v3/LAUNCHPAD_REVIEW.md) follows merged #311 with
readable panel/template controls and visual reflow that preserves saved geometry.
After maintainer-accepted #312, the [remaining-page audit](../design/v3/RETAINED_PAGE_AUDIT.md)
identifies concrete layout gaps in other retained tools: twenty ordinary menu
destinations awaited review at that baseline. The [Paper/Sizer review](../design/v3/PAPER_SIZING_REVIEW.md)
implements two (#314 merged). The [macro/FX pass](../design/v3/MACRO_FX_REVIEW.md)
implements four more (#315 merged, frontend maintainer-accepted). The
[market-overview pass](../design/v3/MARKET_OVERVIEW_REVIEW.md) adds Heatmap, Rotation
and ETF Analytics (#317 merged and maintainer-accepted). The separate
[Crypto review](../design/v3/CRYPTO_REVIEW.md) covers its eight modules (#318 merged,
frontend accepted; non-live derivatives recorded for v5). The
[Dividends review](../design/v3/DIVIDENDS_REVIEW.md) covers its four retained views
(#319/#320 merged, legacy income issue recorded for v5). The
[Risk review](../design/v3/RISK_REVIEW.md) covers overview/factors/stress (#321
merged and maintainer-accepted). The
[Correlation review](../design/v3/CORRELATION_REVIEW.md) follows with matrix,
rolling-pair and cluster workflows (#322 merged). Host testing exposed a daily
timestamp-alignment failure for mixed markets; a focused backend correction
normalizes UTC date labels and excludes crypto stock-calendar lookups. #323 is
merged and maintainer-confirmed working. The [Stat Lab review](../design/v3/STATLAB_REVIEW.md)
adds readable retained analyses, captured runs and exact tables, with an honest
notice for the previously blank Decomposition workflow; #324 is maintainer-tested.
The [Pair Trading review](../design/v3/PAIR_TRADING_REVIEW.md) adds four explicit
captured-run workflows, readable plots and exact values (#325 merged). The
[MTA review](../design/v3/MTA_REVIEW.md) adds readable four-chart contexts, exact
observations and independent scoped reads (#326 maintainer-accepted). Home’s
Launch Matrix links to it under Research (#327 merged). The
[DOM review](../design/v3/DOM_REVIEW.md) adds readable book/tape inspection,
scoped quotes and explicit retrieval/coverage states (#328 merged; Home shortcut
#329 merged); host acceptance is open. The [Backtesting console review](../design/v3/BACKTESTING_REVIEW.md)
adds readable setup, captured run identity and bounded result inspection (#330
merged). The [direct research review](../design/v3/BACKTESTING_RESEARCH_REVIEW.md)
adds Model Governance, Algorithm Framework and Portfolio Optimizer (#331 merged).
The [Account/About/auth review](../design/v3/ACCOUNT_AUTH_REVIEW.md) brings dedicated
work to 47 render entries, all 32 primary tools and four shell-menu extras.
Both About variants and three auth forms are included. Ordinary menu coverage
is complete; other direct/secondary/hidden presentation, optional Mosaic and
broader host acceptance remain. The separate [password security correction](Password-Management.md)
is merged as #333; host acceptance remains separate. The
[Dashboard/Data Quality review](../design/v3/DIRECT_DASHBOARD_REVIEW.md) adds two
direct routes, bringing dedicated work to 49 entries with menu coverage unchanged.
Other direct/F&O/hidden routes and broader acceptance remain. The
[Factors/direct Timeline review](../design/v3/DIRECT_RESEARCH_REVIEW.md) brings
dedicated work to 51 entries, preserving menu coverage. Mutual Funds, calculators,
remaining F&O/hidden presentation and broader acceptance are still open. The
[Mutual Funds review](../design/v3/MUTUAL_FUNDS_REVIEW.md) adds its eight sections
(52 render entries total), without backend or navigation expansion. Calculators
and remaining F&O/hidden presentation still need review. A separate
[fund ownership correction](Mutual-Fund-Ownership.md) isolates holdings and retains
legacy records behind explicit operator assignment, merged as #337; host acceptance
remains separate. The [standalone calculator review](../design/v3/CALCULATORS_REVIEW.md)
adds Bond Analytics and Option Greeks (54 reviewed render entries). Nine remaining
F&O modules, 17 hidden compatibility routes, optional Mosaic and broader acceptance
remain open. Pricing/model verification stays on v5. The
[F&O chain review](../design/v3/FNO_CHAIN_REVIEW.md) adds the entry workflow and
shared shell (55 reviewed render entries). Eight other F&O modules, 17 hidden
compatibility routes, optional Mosaic and broader acceptance remain. The
[F&O analytics review](../design/v3/FNO_ANALYTICS_REVIEW.md) adds Greeks and OI
Analysis (57 reviewed render entries). Six other F&O modules, 17 hidden entries,
optional Mosaic and broader acceptance remain. The
[PCR/heatmap review](../design/v3/FNO_PCR_HEATMAP_REVIEW.md) adds two entries
(59 total), leaving four F&O modules, 17 hidden entries, optional Mosaic and
broader acceptance. The [Expiry review](../design/v3/FNO_EXPIRY_REVIEW.md) adds
the source-scoped basket dashboard (60 reviewed entries), leaving Futures, Strategy,
Flow, hidden-route review and broader acceptance. The
[Futures review](../design/v3/FNO_FUTURES_REVIEW.md) separates underlying history,
option markers and independent NFO lookup (61 reviewed entries), leaving Strategy,
Flow, 17 hidden entries, optional Mosaic and broader acceptance. The
[Strategy review](../design/v3/FNO_STRATEGY_REVIEW.md) adds readable reviewed drafts,
explicit calculation and captured results (62 reviewed entries). The
[Flow review](../design/v3/FNO_FLOW_REVIEW.md) makes derived activity, native
records and independently modeled summaries explicit (63 reviewed entries).
All retained F&O entry pages have dedicated slices; 17 hidden entries, optional
Mosaic and broader acceptance remain. The
[Relative Strength compatibility review](../design/v3/RELATIVE_STRENGTH_REVIEW.md)
adds the first hidden page (64 reviewed entries total); 16 others, optional Mosaic
and broader acceptance remain. All 17 retain their hidden classification. No
Relative Strength engine/provider implementation is included. The
[Hotlists compatibility review](../design/v3/HOTLISTS_REVIEW.md) adds the second
hidden page (65 reviewed entries total) with its table interactions preserved.
Fifteen hidden entries, optional Mosaic and broader acceptance remain. Hotlists
still has no live screener feed; no provider work or navigation promotion is added. The
[Insider Activity compatibility review](../design/v3/INSIDER_REVIEW.md) adds the
third hidden page (66 reviewed entries total), retaining readable query/inspection
workflows without inferring currency or whole-market totals. Fourteen hidden
entries, optional Mosaic and broader acceptance remain. Filing ingestion stays
unwired; classifications are unchanged. The
[Bonds compatibility review](../design/v3/BONDS_REVIEW.md) adds the fourth hidden
page (67 reviewed entries total), with readable records, explicit filters and
qualified spread context. Thirteen hidden entries, optional Mosaic and broader
acceptance remain. All three bond services still lack a live source. The
[standalone Tape compatibility review](../design/v3/TAPE_REVIEW.md) adds the fifth
hidden page (68 reviewed entries total). The shared tape remains unchanged;
quote/history context is scoped and readable without inventing order-flow
coverage. Twelve hidden entries, optional Mosaic and broader acceptance remain. The
[installation operations review](../design/v3/INSTALLATION_OPS_REVIEW.md) adds
System Monitor and Installed Plugins (70 reviewed entries total). Global stops
remain read-only and plugin lifecycle gates stay administrator-only. Ten hidden
entries, optional Mosaic and broader acceptance remain; no route is promoted. The
[Portfolio Lab authoring review](../design/v3/PORTFOLIO_LAB_AUTHORING_REVIEW.md) adds
two pages (72 reviewed entries total): definitions/leaderboard and blend authoring.
The ownership notice and hidden classification remain. Eight hidden entries,
optional Mosaic and broader acceptance remain; execution/report analytics are
separate reviews.
The [Portfolio Lab reports review](../design/v3/PORTFOLIO_LAB_REPORTS_REVIEW.md)
adds definition detail and run-report inspection: 74 reviewed entries (63
non-hidden + 11 hidden). Six hidden entries remain: four Model Lab pages, OMS
simulator and Cockpit, plus optional Mosaic and broader acceptance. Lifecycle,
cache freshness, model/data semantics and ownership remain functionality work;
fixture acceptance does not certify the host engine.
The [Model Lab authoring review](../design/v3/MODEL_LAB_AUTHORING_REVIEW.md)
adds its registry, builder and leaderboard: 75 reviewed entries (63 non-hidden +
12 hidden). Five hidden entries remain: Model Lab detail/report/comparison, OMS
simulator and Cockpit, plus optional Mosaic and broader acceptance. Model/plugin
availability, first-ticker execution and market fallback, cost semantics, score
normalization and owner isolation remain functionality work; saved JSON does not
establish execution coverage.
The [Model Lab detail review](../design/v3/MODEL_LAB_DETAIL_REVIEW.md) adds
experiment controls, returned observations and run history: 76 reviewed entries
(63 non-hidden + 13 hidden). Four hidden entries remain: Model Lab report/
comparison, OMS simulator and Cockpit, plus optional Mosaic and broader acceptance.
Status reads and HTML downloads use existing endpoints; UI fixtures do not certify
job lifecycle or model validity. v5 must verify Walk-Forward's single-backtest
partitioning versus independently retrained windows, Sweep's fixed costs and
absence of ModelRun history rows, and timeout/idempotency/recovery.
The [Model Lab report review](../design/v3/MODEL_LAB_REPORT_REVIEW.md) adds run
analytics and bounded Monte Carlo inspection: 77 reviewed entries (63 non-hidden +
14 hidden). Three hidden entries remain: Model Lab comparison, OMS simulator and
Cockpit, plus optional Mosaic and broader acceptance. v5 must verify cash-flow-
based win/loss statistics, quantity/equity turnover, trailing-array benchmark
alignment, server zero normalization and Monte Carlo sampling/calibration and
process-local job recovery. UI inspection does not certify these models.
The [Model Lab comparison review](../design/v3/MODEL_LAB_COMPARE_REVIEW.md) adds
submitted-scope comparison, readable metrics and exact observations: 78 reviewed
entries (63 non-hidden + 15 hidden). Two hidden entries remain: OMS simulator and
Cockpit, plus optional Mosaic and broader acceptance. v5 must verify cross-run
period/capital/currency/cost comparability and Pareto membership influenced by
host fallback scores for incomplete runs. UI gating does not repair that ranking
or establish model validity; ownership remains installation-wide.
The [OMS simulator review](../design/v3/OMS_SIMULATOR_REVIEW.md) adds labelled
decimal drafts, bounded simulation feedback and readable independent Orders/Audit
reads: 79 reviewed entries (63 non-hidden + 16 hidden). Cockpit is the only hidden
entry still awaiting dedicated review; optional Mosaic and broader acceptance
remain. v5 must verify quote/currency routing, pre-trade units/exposure semantics,
zero-cost simulated fills and multi-commit atomicity/idempotency/recovery. The
existing user-scoped orders and administrator audit scope stay unchanged; this
review does not establish live execution authority.
The [Cockpit review](../design/v3/COCKPIT_REVIEW.md) completes dedicated frontend
coverage of all 80 baseline render entries (63 non-hidden + 17 hidden). No route
is promoted: source availability, provider/model validity and hidden compatibility
status stay explicit. Optional Mosaic and broader maintainer/host acceptance
remain before any release decision. v5 must verify the unwired aggregator,
source/unit/market normalization, risk/exposure coverage and incomplete-adapter
metadata; this is not an AI/technical-context feature expansion.
The [optional Mosaic review](../design/v3/MOSAIC_REVIEW.md) covers the remaining
conditional Backtesting UI, with readable responsive panels, validated layouts
and accessible commands. The existing build flag remains off by default; one
bounded flagged CI check reuses an existing shard. All 80 baseline entries plus
this conditional branch now have dedicated presentation review. Broader
cross-surface/maintainer/host acceptance and PR CI remain open before release;
provider/model/backend validity stays separate.
The [cross-surface acceptance report](../design/v3/RELEASE_ACCEPTANCE.md) completes
the local acceptance/documentation pass: 30 existing browser journeys, 71 selected
SQLite/DDL backend tests, an updated manual and all 18 gallery screenshots. PR CI
and the maintainer's release decision remain open; no version bump or release is
authorized by route coverage or synthetic fixtures.
Auth/direct and secondary/hidden
routes keep their existing classifications and receive bounded presentation
checks. Populated, keyboard/zoom and maintainer acceptance remain open.
No new feature backlog is added to that usability
work. v3.0.0 is now published after acceptance #363 and release-prep #364;
all final candidate checks passed. No v3 release gate remains. Post-release
documentation/blog close-out precedes v4 curated MCP discovery. See the design pack's
[implementation tracking](../design/v3/README.md#first-implementation-slice-responsive-shared-shell).

Portfolio is the first concrete workflow workstream:

- Default to an overview of consolidated positions by instrument. Support one
  portfolio or all owned portfolios, with drill-down into portfolios and lots.
  Preserve native currencies, explicit reporting/base-currency accounting, FX
  coverage and missing-value semantics when consolidating.
- Make **Record operation → Buy / Sell** the primary entry flow. Keep **Add an
  existing position / Transfer in** as an explicit non-cash alternative. Today's
  Add holding route creates a buy transaction; moving its form alone does not
  implement this alternative. Define auditable opening-position/transfer ledger
  semantics, original lot/cost/date/currency provenance and unknown basis without
  fabricating a purchase, cash movement, deposit or profit. Preserve v1 accounting
  integrity and PostgreSQL/SQLite ownership/migration safety.
- Put execution-specific thesis/rationale on the operation. Preserve optional
  portfolio mandate/constraints and ongoing position thesis as distinct concepts.
  Align later Journal links with those operations rather than duplicate executions.
- Replace the permanently reserved left portfolio column with a floating,
  collapsible portfolio selector/drawer. Keep the selected scope visible when
  closed; account for keyboard use, focus and narrow layouts.

This work improves how existing capabilities are used. It does not absorb the
broader validation algorithms, new instruments, broker execution or agent APIs.
Detailed migration/acceptance slices will be scoped during discovery.

Start with an inventory at wide desktop, intermediate and narrow widths using
realistic long content and populated data. Identify affected screens and shared
layout causes, then use those findings to propose coherent navigation, information
hierarchy, reusable layout patterns and a staged migration/acceptance plan for
the overhaul. Preserve research, portfolio and evidence-inspection workflows.

Include container sizing, wrapping, stacking order and spacing in the audit.
Keep intentional scrolling contained within tables/charts rather than clipping
content or causing page-wide overflow. The audit is discovery for the major
initiative, not a minor-release sweep. Concrete regressions can still receive
focused fixes as needed without starting the overhaul.

## v2 opening principle — time-aware memory

> **Intelligence begins with time-aware memory.** Before markets can explain one
> another, the terminal must distinguish current belief from historical belief,
> preserve how a thesis changed, and surface contradictions instead of flattening
> every note into equally valid context.

The Second Brain is therefore the first v2 evidence foundation. Its initial
temporal contract:

- keeps source-effective time distinct from recording and update time, including
  optional `effective_at` metadata supplied by Hermes-style ingestion;
- retrieves a wider semantic candidate set and applies a bounded recency signal
  only within semantically relevant evidence, so a new unrelated note cannot win
  merely by being new;
- gives the model dated excerpts and explicit conflict rules: newer incompatible
  evidence about the same subject represents the current view, while the older
  evidence remains citable history and ambiguity must be named;
- exposes evidence dates on citations so the user can audit which chronology
  informed the answer.

This is an iterative contract, not a claim that memory is solved. A larger real
Hermes corpus should drive evaluation of topic identity, explicit supersession,
source-specific decay, retrieval diversity, index freshness, and contradiction
handling before cross-market synthesis depends on it.

A read-only [retrieval evaluation runner](Brain-Retrieval-Evaluation.md) now
scores private, dated cases against the existing index without calling the chat
model or reindexing. The maintainer accepted the initial recency/citation behavior
after live corpus testing; real case curation and measured tuning remain optional
quality work, not a gate on the first cross-market slice. The checkout does not
contain the host's Hermes corpus.

### v2 derived memory — Brain Log and research memos

Second Brain answers disappear with the page session unless a client explicitly
saves one. Neither a portfolio thesis nor a position note is the right default
destination: those fields represent a current user-owned belief, while a Brain
answer is a derived synthesis of cited evidence at one point in time. v2
therefore adds an owner-scoped **Brain Log** whose durable unit is a saved
**research memo**.

The initial contract:

- completed answers remain transient until the user chooses **Save**; saving
  captures the question, complete answer, evidence scope, citation snapshot and
  evidence dates, generation time, and provider/model metadata;
- a memo may be titled, tagged, annotated, associated with a symbol, pinned, and
  deleted without changing the underlying evidence records;
- citations remain navigable and the memo records enough source identity or
  hashes to show when cited evidence has since changed. A saved answer is an
  immutable historical synthesis, not something silently regenerated in place;
- Brain memos are **not indexed as Second Brain evidence by default**. Feeding
  model output back into retrieval would let prior synthesis amplify itself and
  blur the boundary between user/external evidence and derived interpretation;
- explicit, reviewable promotion turns a memo into evidence: first **Promote to
  Note**, then carefully scoped actions to update a position thesis, portfolio
  thesis, or create a Journal entry. The user edits and confirms the promoted
  text, and provenance links back to the originating memo;
- Notes continue to hold user-authored or externally ingested evidence; theses
  hold the current canonical belief; Journal records decisions, actions, and
  outcomes; Brain Log preserves what the system concluded from a dated evidence
  set.

The owner-scoped storage/API foundation now provides save/list/read/delete,
editable organization metadata, immutable citation/content snapshots, and model
provenance without indexing memos. The browser Second Brain page now offers
explicit Save answer and a Brain Log with dated snapshots, editable organization
details, and confirmed deletion. A reviewed **Promote to Note** action now lets
the user edit and confirm a draft before creating a separate, indexed Note with
typed provenance back to the memo. The memo detail view now compares saved
citation identities with live owner-scoped source records, marking changed,
unavailable, or unverifiable evidence while preserving the historical answer.
That is a change signal, not factual verification or contradiction resolution.
Thesis/Journal promotion follows only if real usage justifies it. Automatic
persistence, automatic re-indexing, autonomous thesis replacement, and treating
model output as an independent fact are outside this first boundary.

### v2 first cross-market slice — observed comparisons

The first journey asks: **how did an asset move alongside selected market proxies
over the same dated window?** The initial backend contract is an experimental
`POST /api/market-context/compare`: one anchor, up to six selected comparison
symbols, and a 1/3/6-month window. It returns pairwise daily-close returns only
on shared UTC dates, with the actual start/end, observation count, latest source
dates, freshness, and explicit unavailable reasons. It does not silently fill
missing dates or treat a provider failure as a zero return.

The contextual `/equity/market-context` page now opens from stock, Security Hub,
and crypto research. Users can choose the anchor, up to six proxies, and the
window; the page shows dated results, overlap, stale/unavailable states, and
explicit source caveats. Each available pair also exposes the aligned daily
path, rebased to 100 on its first shared close, as an on-demand chart and exact
observation table. Missing dates are not interpolated. After host testing
confirmed the initial function, instrument-search suggestions and one-click
proxy choices make symbol selection less dependent on memorized tickers. The
comparison calculation remains
experimental and price-only; optional dated news and calendar panels are
bounded context, not the full v2 cross-market explanation promise. Returns are
in each instrument's native quote currency, **not** FX-normalized portfolio returns;
the comparison now identifies each symbol's selected history path, including
which adapter won failover, or leaves it unknown when no usable history was
returned. The comparison now also records the underlying feed reported for
each request by the crypto and Yahoo adapters, while keeping the winning
adapter separate; other adapters leave their internal feed unidentified unless
they report it. Crypto/Yahoo adapters now retain event metadata and adjusted
closes from that same selected chart, aligning adjusted values only to rows
accepted by the adapter. Missing metadata remains unavailable, and a named
feed does not verify data quality. Neither relative returns nor
co-movement establish causation. Full fundamentals, historical macro
release/vintage evidence, sentiment, and decision-grade technical evidence become separate later layers
only when they have honest coverage and provenance contracts.

The comparison also preserves the selected Yahoo chart's reported quote unit
through adapter normalization and discloses it per asset. A unit may be a
non-ISO denomination (for example a subunit), so it is not automatically an
FX conversion code. FMP/Alpaca paths and absent metadata remain unknown.
Different reported units are highlighted; no currency is guessed and the
native-quote paths or returns are not FX-normalized. An optional reporting-
currency view now converts only the pair's exact shared start and end closes
using dated rates from the existing FX valuation service. It discloses each
rate's source, timestamp, and degraded status; unknown or unsupported quote
units (including subunits) and missing rates withhold that view. This endpoint
comparison is not a converted daily path, verified price denomination, or
portfolio return, and it does not alter the primary native comparison.
When rates cover every original shared date, a separate indexed path converts
each provider close into the selected currency and exposes each dated FX input.
An interior gap withholds the entire path without shrinking its date window;
valid endpoint-only returns remain available. Neither converted path nor the
native one is verified corporate-action-adjusted performance.
The endpoint result also separates each asset's native price, FX-rate, and
multiplicative interaction contributions, plus their anchor-minus-comparison
difference. This reuses the portfolio's return identity; it is descriptive
arithmetic rather than evidence that FX caused either market to move.

The Alpaca comparison path now explicitly requests raw stock bars even when
other Alpaca workflows are configured for a different adjustment. It reports
the selected Alpaca bar feed and raw adjustment with the winning adapter, so
the selected raw request does not silently depend on deployment settings.
This identifies the request made, not the completeness or correctness of the
returned bars or their exchange-session calendar.

The direct FMP comparison fallback now requests non-split-adjusted EOD bars,
validates and normalizes usable rows, and identifies that feed. An empty Yahoo
chart no longer counts as successful comparison history and cannot hide the
fallback. The general FMP full-history path remains unchanged. FMP access,
symbol coverage, raw-price quality, and historical completeness are not assured.

The primary API and browser now identify their series as native-quote provider
closes rather than asserting all feeds are unadjusted. They disclose Alpaca raw
and FMP non-split-adjusted request bases per asset; other selected paths remain
unspecified. This is request provenance, not verification of returned price
adjustments, and mixed-basis pairs cannot be treated as decision-grade signals.

Within each selected chart payload, conflicting closes mapped to one UTC
date are now withheld separately for provider and Yahoo-adjusted series;
identical duplicates remain usable. The comparison reports counts and up to
20 latest withheld dates per asset. Pair overlap and adjusted coverage reflect
the remaining dates. Upstream adapter filtering is not audited; this does not
detect cross-fetch disagreements or verify the provider's price history.

The same aligned closes now support a first descriptive technical layer:
maximum observed drawdown with its peak/trough dates, and the last close's
percentage gap from the previous 20 shared closes. Fewer than 20 observations
leave the latter unavailable. The calculation uses each pair's actual shared
dates without interpolation, so crypto weekends disappear alongside a weekday-
only proxy. Feed adjustment policies may differ; splits or other corporate actions
may distort or retrospectively change the measures. When a selected Yahoo chart response includes event
metadata, the comparison discloses reported split/dividend dates inside the
observed window. An empty list is not proof that no action happened, and paths
without event metadata remain unavailable. Markers do not adjust the path
or technical measures. The panel also reports complete, partial, or unavailable
Yahoo adjusted-close coverage on the exact shared dates; values are not used
in the primary comparison. A separate descriptive observation now calculates
adjusted return, drawdown, and 20-shared-close gap for each asset only when its
Yahoo adjusted series is complete on every pair-shared date; a partial series
does not silently shrink the window. The original path, returns, and measures
remain provider-close. Provider coverage is not verification of adjustment quality
or historical vintage. When both assets have complete Yahoo adjusted closes
on those exact shared dates, a separate adjusted pair path and return difference
are now available. Partial or one-sided coverage cannot produce that pair; the
primary provider-close comparison is unchanged. A separate own-date observation now calculates
provider-close drawdown and 20-close gap for each asset within the same observed
pair window, reporting how many additional dates were used. This keeps crypto
weekends visible without changing the shared-date comparison. Provider UTC
dates are not verified exchange sessions, so these are not standard per-asset
daily indicators, trading signals, or causal explanations. A parallel Yahoo-
adjusted own-date view now reports coverage on every accepted close date for
each asset in that same window. It calculates return, drawdown, and 20-close
gap only when all those dates have adjusted values; a missing crypto weekend
cannot be silently dropped just because pair-shared weekdays are complete.
The primary returns and shared-date measures remain unchanged. Adjustment
quality, historical vintage, provider session calendars, and deeper provider
provenance remain prerequisites for decision-grade technical evidence.
Selected Yahoo charts now also disclose when accepted bar timestamps map to
different UTC and exchange-local calendar dates, with bounded examples. This
exposes possible cross-market session misalignment but does not change the
shared-UTC calculation or certify exchange trading dates.
A separate Yahoo-only view now aligns accepted provider closes by each asset's
reported exchange-local calendar date, with its own window, path, returns, and
counts of withheld ambiguous mappings or colliding local dates. It is unavailable
when either selected path lacks valid Yahoo timezone metadata or sufficient
local-date overlap. The original UTC comparison remains unchanged. Equal local
dates do not establish simultaneous closes, verified trading sessions, comparable
provider adjustments, or a decision-grade signal.
On the same selected local dates, the panel now also reports Yahoo adjusted-close
coverage per asset. Only complete two-sided coverage yields a separate adjusted
local pair path and return difference; missing adjusted dates never shorten that
path silently. Yahoo's retrospective adjusted values still do not prove the
adjustment method, historical vintage, or decision-grade comparability.
The comparison now also classifies the two selected close feeds as matching,
mixed, unknown, or unavailable *reported* adjustment bases. Complete Yahoo-
adjusted series show the adjusted-minus-provider return difference for each
asset on identical shared or own dates, and for the pair's return difference
on shared dates. This quantifies a field difference without attributing it to
splits or dividends or validating provider adjustments. The primary returns,
window, and open technical-quality gate are unchanged.

Dated news is the first candidate for that next layer. As a prerequisite, new
live-feed and background-ingested articles without a parseable source publication
date are discarded instead of silently receiving the fetch time. Previously
stored news is not retroactively date-verified. The on-demand comparison view
now places linked, source-dated headline candidates alongside each pair's actual
shared-close window. It checks at most 50 current keyless-feed candidates per
symbol, shows at most eight matches per symbol, and exposes partial feed failure.
The result is neither a complete historical record nor evidence that a headline
caused a price move. Full fundamentals, historical macro release/vintage evidence, and
decision-grade technical context remain later evidence layers.

As a prerequisite for fundamentals context, the existing point-in-time ingest
now preserves the actual fiscal period end, rejects release dates before that
end, and never substitutes ingestion time for a missing release date. Source-
reported dates and conservative estimates remain distinguished in as-of
snapshots. This improves the stored data contract but does **not** make a
current snapshot historically known or verify revisions. The comparison now
offers a separate on-demand candidate panel: for each symbol, it fetches
current provider records and shows only source-reported filing/acceptance dates
within the pair's actual window for revenue, net income, EPS, and free cash
flow. Estimated release dates are excluded; empty and failed checks are
explicit. If one current fetch contains different values for the same metric,
fiscal period, release date, and provider, the disputed numeric value is
withheld and the conflict is disclosed rather than selecting an arbitrary
first row. This does not identify a revision sequence. Provider units are not
normalized across issuers or currencies. The
retrieval is not a historical vintage archive, so these candidates cannot yet
explain past price moves or establish exactly what was known on a given day.
An explicit, owner-scoped capture API now records a normalized set of distinct
source-dated values, retrieval status and UTC capture time as an immutable
snapshot. Repeated captures can reveal what this terminal observed changing
after the first capture; they do not backfill earlier provider vintages or
establish what the market knew on the source-reported release date. Users can
now deliberately capture either symbol from the comparison's fundamentals
panel and review recent saved values there; the capture fetches all currently
eligible dates, not just the pair's bounded panel response. No automatic
capture is claimed. A versioned as-of API can now select the latest retained
owner capture at or before a timezone-aware instant, including failed/empty
observations. Deletion can make old captures unavailable, so no retained capture
is not proof that none ever existed. This remains a terminal-observation timeline,
not a provider revision archive. Users can also compare adjacent retained captures
for the same symbol. The API compares complete value sets by source-dated metric
identity and reports differences without assigning a revision order to values
inside a capture. Empty or failed observations are not comparable. A candidate
appearing or disappearing between fetches does not prove a new disclosure or
retraction. Tested historical coverage
and a revision-aware explanation contract remain future work.
An opt-in, authenticated SEC filed-facts API provides a separate US-equity
evidence path. Exact ticker/CIK mapping precedes a current Company Facts fetch;
bounded standard US-GAAP duration facts retain accession, filed date, period,
form, concept, unit, and value. This is not merged into the FMP panel or saved
captures. The current SEC aggregation does not provide a retained historical
vintage, complete market coverage, or an inferred revision sequence. Coverage
and revision-aware interpretation remain open gates.

The comparison screen can inspect this SEC evidence on demand for each symbol
in the pair's observed date window, separately from current FMP candidates and
saved terminal captures. It shows accession and units rather than reducing
differing filed facts to one inferred revision. Missing configuration, exact
ticker coverage, and provider failures remain distinct.
An explicit same-period difference view now groups only exact SEC concept,
unit, and fiscal-duration matches. It reports complete eligible group/disclosure
counts before bounding the display, retains accession and filing date, and
flags conflicts even within one accession. These are value-difference candidates
from the current SEC aggregate, not verified corrections, an as-of archive,
or proof that a later filing superseded an earlier fact. Historical coverage
and revision-aware interpretation remain open gates.

Users can optionally cross-check displayed accession, form, and filed-date
claims against the current SEC *recent* submissions index. The browser also
requests up to three SEC-declared continuation files covering claimed filing
dates; API callers default to recent-only. This separate request cannot erase
Company Facts evidence on failure. A match adds SEC-reported submission metadata;
a miss or unchecked range does not invalidate a filing. Date-based selection
can miss a filing if the claimed date is wrong, and older files beyond the cap
are not checked. An acceptance timestamp is not proof of market dissemination
or a complete historical vintage. The wider revision-aware gate remains open.

A first macro-context candidate now uses the same pair window to request the
configured Finnhub/FMP economic calendar on demand. Unlike the legacy calendar
surface, this evidence path never falls back to sample events: missing keys and
provider errors are explicit. It identifies the responding provider and caps the
display at 30 returned events while reporting the match count. Coverage can be
incomplete, event impact can be unknown, and a global calendar event is neither
automatically relevant to either asset nor evidence that it caused a move.
The calendar remains distinct from economic-series evidence. An additional
on-demand FRED panel now checks three US macro series (consumer prices,
unemployment, and the effective federal funds rate) for reference-period dates
inside the pair window. It shows provider title, units, frequency, retrieval
time, the requested current real-time date, and per-series failures. No sample
fallback is used. These current-vintage values may have been revised, and an
observation's reference date is not its public release date. Historical release
timing, tested vintages, wider regional coverage, and asset relevance remain
future prerequisites for macro explanations.
An optional second request now asks FRED for its daily real-time view at the
pair's end date and contrasts values on the same reference dates with the
current view. Missing values, changed values, provider failures, and changed
units/frequency remain distinct. Response, series, and observation real-time
intervals must cover the requested day; truncated windows are feed errors.
This is a provider-returned daily historical
view, not a locally preserved snapshot, exact intraday publication timeline,
or guarantee of what any market participant saw. Wider release-time and
coverage validation remain open.
An independent euro-area pilot now checks the same pair window against
Eurostat's EA21 HICP annual-change and seasonally adjusted unemployment
series and the ECB's euro-area deposit facility rate. It is on demand, public,
source-labelled, and never uses sample data. Monthly observations are labelled
by reference month and may be revised; the ECB rate is an observed level, not
a scheduled release event. Provider flags, retrieval time, and partial failures
remain visible. This is not a FRED-style historical-vintage cross-check:
release timestamps, point-in-time availability, geographical expansion, and
asset relevance remain open gates.
Eurostat's separate first-published HICP dataset now supports an optional
EA21 annual-change check. It keeps flash and final values separate and shows
same-reference-month differences from the current EA21 series. It does not
provide per-value publication timestamps in this response, so the comparison
cannot establish what was available at the pair end; archive retrieval today
is not a saved historical snapshot.
Eurostat also maintains a separate, sparse unemployment-vintage archive.
The optional pair-end check reconstructs the latest archived euro-area (changing
composition) unemployment value per reference month with a release date no
later than the pair end. The archive itself is updated about two months after
the source release and can omit vintages; these rows are not compared directly
with current EA21 values or extended to the HICP and ECB datasets. This remains a
bounded historical cross-check, not complete point-in-time macro coverage.

## Release plan

The fork has shipped v1.0 through v1.7, closing the coherent-fork arc with
trustworthy multi-currency accounting. v2 begins by making private evidence
temporally meaningful before adding a cross-market intelligence layer. See
[Releasing](Releasing.md) for mechanics and `CHANGELOG.md` for curated history.

> **What "stable" means here.** For a private-investing terminal whose north star
> is *don't get fooled*, integrity outranks feature count: no silent mock data
> masquerading as live, no broken links, no wrong-currency numbers, honest
> limitations. 1.0 finishes that pass.

### v1.0.0 — Stable ✅ released 2026-06-29

Shipped. All buckets (A–E) complete; tagged `v1.0.0`. The smoke matrix was
accepted unverified for this release (manual; automation is a TBD follow-up).
The checklist below is kept for historical reference.

**A. Integrity — the "don't get fooled" bar**
- [ ] **Silent-mock audit** — sweep services that fabricate data on a failed
  fetch (the commodity bug served `2100.0 + random` as a live gold price). Audit
  the `random`/`mock`/`placeholder` paths under `backend/services` &
  `backend/api/routes`; wire real data, or label it degraded (generalise the
  econ-calendar `sample: true` + banner pattern). Nothing fabricated may look live.
- [x] **Portfolio asset classification** — crypto holdings used to fall through
  to the NASDAQ/US default (wrong US flag + "Unknown" sector). The market
  classifier is now crypto-aware (`is_crypto_symbol`/`crypto_quote_currency` in
  `backend/shared/market_classifier.py`): crypto pairs classify as a global, 24/7
  asset (exchange `CRYPTO`, 🌐 flag, currency = the pair's quote leg, so BTC-EUR is
  EUR), and portfolio sector allocation buckets them under "Crypto" rather than
  "Unknown". EU ETPs already classified correctly via the deterministic foreign
  suffix map (`.DE`/`.PA`/…).
- [x] **Index detail page** — an index (`^GSPC`/`^IXIC`/`^NSEI`…) now renders an
  index-aware detail view: chart/price/performance (which apply) plus an explicit
  "issuer fundamentals don't apply to an index" note, with the blank equity tabs
  (Financials/Peers/Valuation/Earnings/Shareholding) hidden. `isIndexSymbol` also
  keeps `^NSEI` off the NSE-equity path.
- [x] **Scheduled-report 422** — `POST /api/reports/scheduled` now defaults a
  missing `email` to the authenticated user's account email and only errors when
  there's genuinely no address.
- [x] **Relative Strength API is fully mocked + India-only** — all four `/rs/*`
  endpoints (`backend/api/routes/rs.py`: rankings, sector-rs, chart, new-highs)
  now return empty + `degraded` instead of hardcoded fake Indian data, and the FE
  defaults the universe to S&P 500 (`RelativeStrengthPage.tsx`). The real
  computation is a tracked follow-up (see "Relative Strength engine" under
  Degraded stubs → real data).

**B. De-India defaults — the western-oriented release identity**
- [x] **Watchlist default** — `WatchlistManager` symbol search no longer forces
  NSE for non-NASDAQ markets; it passes the selected market through for context
  ranking (default country is US → NASDAQ).
- [x] **F&O India defaults** — home/sidebar F&O widgets now default to `SPY`
  (`HomePage.tsx`, `Sidebar.tsx`); the sidebar label is market-neutral ("EQUITY
  ANALYTICS"). Portfolio/Attribution/ModelLab/PortfolioLab risk benchmark now
  defaults to `S&P500` (FE + backend route/service defaults; risk-free rate
  0.06 → 0.04). `NIFTY50`/`SENSEX` remain selectable options; F&O stays
  India-*supported*, just not the default.
  - Remaining (out of scope, separate concern): `OpsDashboard` batch-backtest
    universe label and the screener default universe (`screener/engine.py`) still
    read `NIFTY50`/`nse_500`.
- [x] **F&O Heatmap copy de-India'd** — the `/fno/heatmap` page
  (`frontend/src/fno/pages/HeatmapPage.tsx`) empty/error copy is now
  market-neutral ("F&O options data feed") instead of hard-coding "Kite API key
  required"; the backend OI/IV basket is already US-optionable (`pcr_tracker.
  DEFAULT_SYMBOLS` = SPY/QQQ/AAPL/…).
  - Remaining (verification, not blocking): confirm the OI/IV pipeline actually
    populates end-to-end for the US basket
    (`fno/services/option_chain_fetcher.py` `/api/option-chain-equities` +
    `iv_engine`); if US options don't flow through, wire the US option source
    (us_options_adapter). Tracked as a post-1.0 verify item.

**C. Robustness**
- [x] **429 backoff / circuit-breaker + wider caching** — done: a shared
  retry-with-jitter + per-client circuit breaker
  (`backend/shared/http_resilience.py`) backs off on 429/5xx, and persistent
  response caching now covers FMP, **Finnhub** and **Yahoo**
  (`backend/core/*_client.py`).
- [ ] **Config/key clarity** — document which features need which keys; ensure
  every keyless/rate-limited degradation is honestly labelled in-UI (no silent
  fallbacks). See bucket E.

**D. Release mechanics**
- [x] **Single version source of truth** — backend `app_version` and
  `frontend/package.json` reconciled to `1.0.0`. The frontend now derives its
  version solely from `package.json` (Vite `__APP_VERSION__`) — the duplicate
  `constants.ts` `APP_VERSION` was removed so the footer can't drift. Surfaced in
  the `/health` payload and the UI footer (`StatusBar`).
- [x] **`CHANGELOG.md`** — curated from the fork history (Keep a Changelog
  format); `[Unreleased]` covers the full road to 1.0.
- [ ] **Tag `v1.0.0` + GitHub release** notes — the final cut, after bucket E +
  green CI (see `Releasing.md`).
- [ ] **Release smoke matrix** — SQLite vs Postgres(+pgvector) × with-keys vs
  no-keys; confirm CI (pytest+coverage, Vitest, Playwright smoke) green.

**E. Docs (ship-with-release)** — all in [Limitations](Limitations) (canonical) +
condensed in the README.
- [x] **"Out-of-the-box vs needs-keys" matrix** — per-feature table (FMP/Finnhub/
  FRED/LLM/Kite/…): what works keyless vs what unlocks with a key vs how it
  degrades.
- [x] **Honest Limitations section** — no live economic-calendar source (sample
  fallback); dividend forward dates are *estimates*; RS/bonds/hotlists/insider/
  tape degraded stubs; US/EU L2 depth has no free source; crypto liquidations
  until the WS runner; index detail is index-aware (chart/perf + notes, no
  inapplicable fundamentals).
- [x] **`Releasing.md`** (checklist + version-bump steps) and **upgrade notes**
  (the `pgvector/pgvector:0.8.3-pg16-trixie` image swap).

> **Historical sequencing principle (decided 2026-06-30, completed through
> v1.3).** Releases alternated between the two trust halves: *don't get fooled*
> (research/integrity) and *grow privately* (portfolio/second brain). This shaped
> v1.1–v1.3 while depth/coverage flowed underneath. On 2026-09-03 the broader
> product-generation roadmap above superseded it for future release selection;
> both halves remain invariants.

### v1.1 — Portfolio becomes real

The first additive release after the 1.0 hardening pass, and the one that makes
the **"grow privately"** half usable. Built on the **Portfolio Manager** (the
per-user, multi-portfolio `/portfolios` system), which now has a real transaction
ledger. **RELEASED as v1.1.0 (2026-07-05)** — PRs #61–#74:

- ✅ **Portfolio cash & transactions** — the spine. Cash is *derived from the
  transaction ledger* as the single source of truth (`backend/services/
  portfolio_cash.py`): a buy debits cash, sell/dividend/deposit credit it, a
  withdrawal debits it, fees always cost cash. `deposit`/`withdrawal` transaction
  types added; `cash_balance` + `net_liquidation_value` on list/detail/analytics;
  a Record-Transaction form + trade-history table in the Manager.
- ✅ **Realized vs. unrealized P&L** — realized is now capital gains (cost basis
  subtracted via chronological ledger replay, `portfolio_pnl.py`), *not* proceeds;
  dividends stay as income. Cards relabelled Unrealized / Realized.
- ✅ **Dividends in the Portfolio Events Calendar** — the events calendar now
  renders in the Manager, fed by its holdings.

**Portfolio consolidation (legacy → Manager)** — the remaining v1.1-adjacent work.
The pre-fork **legacy** `/portfolio` is a single, *global* holdings table
(`Holding`: no `user_id`, no cash, no transactions) shared by every user of an
instance — a privacy leak in any multi-user deploy and a feature split (rich
analytics live on legacy; real accounting lives on the Manager). Plan:
  - ✅ **A. Reachability** — the Manager was only reachable via `?view=manager`;
    added a two-way toggle so the default legacy view links to it. *(shipped)*
  - ✅ **B. Migration/import** — a one-click "Import from Legacy" migration path
    (cost basis preserved) plus a CSV importer that accepts the legacy
    `avg_buy_price` column. *(shipped; the Import-from-Legacy button was a
    transient migration aid, removed in C once the legacy table was deleted — the
    CSV importer stays.)*
  - ✅ **C. Retire the global model** — DONE in v1.1 (PRs #67–#74). Ported the rich
    analytics (correlation/benchmark/risk/dividends + Brinson **attribution**, plus
    the AI risk narrative and backtesting) onto the per-user Manager; introduced a
    per-user **primary** portfolio and repointed every consumer (dashboards + risk/
    stress/factor/dividends/reports/workers) to it; then **deleted** the global
    `Holding`/`TaxLot` tables, the legacy `/api/portfolio*` routes, and the legacy
    view. The shared-across-users portfolio (the privacy leak) is gone. The
    analogous ownerless watchlist-items system was retired during v1.4; canonical
    watchlists now use the per-user `/api/watchlists` contract.

> **Explicitly out of scope (removed from the timeline 2026-06-30):** tax lots /
> cost-basis accounting. It's a rabbit hole where a *wrong* number is worse than
> no number — high effort, high correctness risk, jurisdiction-specific, and easy
> to mistake for tax advice. Not scheduled; revisit only with a narrow, low-risk
> scope.

### v1.2 — Research interrogates

The **"don't get fooled"** half: 1.0 made the data honest *passively* (no
fabrication); v1.2 makes the product *challenge you* rather than just store your
notes. **RELEASED as v1.2.0 (2026-08-31)** — PRs #76–#94.

- ✅ **Adversarial Interrogate affordance** — shipped for equities, crypto, and
  indices, grounded in semantically related private notes. Asset-aware prompts
  and facts use company fundamentals for equities, tokenomics/on-chain evidence
  for coins, and regime/breadth context for indices.
- ✅ **Crypto and multi-asset news coverage** — crypto-native keyless RSS,
  crypto-firehose ticker routing, index news, EU-aware search resolution, market
  browse slices, and publisher-summary enrichment.
- ✅ **LLM-based per-article sentiment** — one optional structured call scores a
  visible batch of at most 20 headlines. Results are cached per article and each
  result identifies LLM or lexical fallback; the main News hub never invokes the
  LLM until the user asks.
- ✅ **Provider robustness and freshness** — structured schemas are included in
  prompts for providers that ignore `response_format`, truncated output gets one
  larger-budget retry, long-running calls have realistic frontend timeouts, and
  Regenerate explicitly bypasses cached briefing/interrogation results.

The milestone deliberately stopped at the smallest coherent research arc.
Long-note chunking, proactive journal gaps, market-data/news corpus expansion,
streaming Second Brain answers, per-source filters, and the real Relative
Strength engine remain post-v1.2 backlog rather than being implied release gates.

### v1.3.0 — The second brain gets depth ✅ released 2026-09-02

Released as **v1.3.0 (2026-09-02)** — implementation PRs #96–#101, release PR
#102, and tag/release `v1.3.0` at `293f911`.

The **"grow privately"** half returns to the foreground. Before v1.3, the Second
Brain already answered from a user's journal, theses, and notes with citations,
but each source record became a single embedding, all source types were searched
together, and synthesis arrived only after the model had finished. v1.3 makes
that memory useful as it grows without changing its trust boundary: **answers
remain grounded only in the current user's own writing.**

The release promise is: **the Second Brain can read long thinking in useful
pieces, show which parts of the private record it searched, answer progressively,
and point out what the user has not documented well enough to know.**

1. **Chunk-aware private memory — the storage foundation.** Long notes and other
   substantial sources are split deterministically into bounded, lightly
   overlapping chunks with stable identities. Incremental reindexing updates only
   changed chunks and prunes stale ones; citations still resolve to the original
   source record. SQLite/numpy and PostgreSQL/pgvector must behave equivalently.
2. **Source-aware, inspectable retrieval.** `POST /api/brain/ask` accepts an
   optional validated source scope covering notes, journal entries, portfolio
   theses, holding notes, and transaction notes. The UI exposes the same filters,
   shows per-source index counts, and makes the active evidence scope visible.
   Omitting the filter preserves the current all-private-sources behaviour.
3. **Progressive answers with an honest fallback.** Add an incremental synthesis
   route for OpenAI-compatible providers that support streaming, while keeping the
   existing non-streaming endpoint backwards compatible. Citations and degraded
   states remain complete even if streaming is unsupported, interrupted, or the
   model is unavailable; retrieval-only output must still work.
4. **Deliberate external note capture.** A write-scoped API key can idempotently
   upsert a private note using a stable source/external ID pair, enabling selected
   summaries from tools such as Hermes to enter the normal Second Brain index
   without sharing a browser JWT. This is narrow note ingestion, not automatic
   external-corpus indexing or a general MCP interface.
5. **On-demand journal-gap review.** A user-triggered review identifies missing
   rationale, outcomes, emotions, setup labels, and stale theses in the private
   record, then links back to entries worth completing. Deterministic completeness
   checks should carry the basic signal; the LLM may explain patterns but may not
   invent the absent facts or turn gaps into buy/sell advice.

**Release gate:** ownership isolation, stable chunk/citation identity,
incremental pruning, filter parity across both vector backends, stream
interruption, provider fallback, and frontend behaviour are covered by tests. The
no-model path remains useful and explicitly labelled, and the release smoke matrix
covers SQLite plus PostgreSQL/pgvector.

**Explicitly out of scope:** a general MCP interface, automatic market/news corpus
indexing, autonomous background notifications, cross-user memory, trading
recommendations or execution, the real Relative Strength engine, and paid-feed
coverage. Broader external corpora still need a separate provenance design.

### v1.4.0 — Surface truth ✅ released 2026-09-04

Released as **v1.4.0 (2026-09-04)** — implementation PRs #103–#119, release PR
#120, and tag/GitHub release `v1.4.0` at `2999a42`.

The first consolidation release audits what the product exposes before adding
more of it. Inventory every navigable frontend destination and public API family,
then classify it as **supported**, **configuration-gated**, **experimental**,
**hidden**, or **remove**. This includes duplicate/orphaned paths and the current
degraded surfaces: Relative Strength, bonds/fixed-income screening, hotlists,
insider ingestion, ETF flows, tape/time-and-sales, US/EU Level-2, crypto
liquidations, and the sample economic calendar.

The outcome is not automatically to implement every feed. Paid or unresolved data
must not hold v1 hostage. Each surface receives an explicit product decision;
verified dead or duplicate paths are removed, compatibility paths are retained
only for documented consumers, navigation/contracts receive regression coverage,
and Limitations matches what remains reachable.

The audited classification and live follow-up sequence are maintained in
[Product surface inventory](Surface-Inventory.md). Its checked-in API registry
must remain aligned with the generated OpenAPI tags.

**Exit condition:** every reachable page and API is intentional and truthfully
classified, and primary navigation does not advertise an unexplained empty
product.

### v1.5.0 — Fork consistency ✅ released 2026-09-07

Released as **v1.5.0 (2026-09-07)** — implementation PRs #122–#124, release PR
#125, final user-test UX fix #126, and tag/GitHub release `v1.5.0` at `1d2f3ca`.

Make the retained surface belong unambiguously to this fork: replace accidental
upstream identity and stale versions/links; distinguish intentional India support
from inherited India-first defaults; finish instrument-aware currency/locale
cleanup; and reconcile architecture, installation, contribution, configuration,
API, and release documentation with the PostgreSQL-first application. Remove or
label obsolete compatibility and historical documents that appear authoritative.

Implementation is complete through the identity/documentation pass, shared
US/NASDAQ generic defaults, and the instrument-aware currency/locale pass.
Provider currency metadata now wins over inference; unavailable FX keeps native
labels and units; mixed-currency aggregates are not presented as one currency.
Release preparation, host/user verification, final holding-entry clarity fix,
tag, and GitHub release are complete.

**Exit condition:** a new human or external agent encounters one product identity
and one accurate set of defaults, commands, contracts, and sources of truth.

### v1.6.0 — Stable baseline ✅ released 2026-09-10

Released as **v1.6.0 (2026-09-10)** from `0dc86db` after implementation PRs
#132–#137, release PR #138, host/user verification, and the API-key list response
fix in PR #139.

The first browser-foundation pass consolidated the divergent Playwright
configurations, made authentication and each run's SQLite state deterministic,
classified all retained journeys, and restored a small Chromium login and
authenticated shell/GO-bar set to the regular gate. The first promoted journey replaces
Backtesting's retired empty-result assumptions with a deterministic
submit/poll/result journey that exercises the lazy equity and trade-analysis
workspace without a backend or provider. Continue promoting valuable journeys
only after their fixtures are independent of live providers and retired pre-v1
behavior.

The first LLM lifecycle pass gives POST-based market, risk, portfolio, screener,
and backtest cards shared cancellable NDJSON progress, server-owned deadlines,
typed failures, strict response validation with one bounded repair, and stable
non-streaming fallback. Cached briefing/interrogation GETs are now abortable but
retain their existing contract. Compatible providers now stream structured
response tokens for shared POST insight cards, exposing real response-arrival
progress while withholding sections until validation; unsupported, interrupted,
or malformed streams remain on the bounded completion/repair fallback. The first
performance pass defers the
decorative Three.js scene until document load plus browser idle and skips it for
reduced-motion/data-saver users, reducing measured production entry plus router
JavaScript from ~219.4 to ~93.2 KiB gzip. The next route pass removes the 134.8
KiB gzip Recharts dependency from cold News and default-table Screener loads via
an accessible inline sentiment trend and a lazy visualization boundary. A third
pass keeps Backtesting's chart, heatmap, mosaic, and 3D result modules behind a
completed-result boundary, removing about 433.4 KiB gzip from the measured
pre-run route path. Continue expensive news/AI/market-data profiling; close the high-risk test
gaps found by the surface audit. The first database-parity lane now migrates a
disposable PostgreSQL 16/pgvector service in CI and exercises owner-scoped
portfolio and external-note ingestion while keeping normal tests forcibly on
isolated SQLite and restricting PostgreSQL targets to disposable GitHub Actions
services. The complete generated API contract now pairs a checked-in OpenAPI
document with a human endpoint/family matrix, including effective bearer,
API-key permission, unauthenticated, and product-state metadata; CI rejects
route, schema, auth, and classification drift. The clean-install CI lane now
builds the locked Node 22/Python 3.11 image, migrates a fresh isolated
PostgreSQL/pgvector volume, boots the documented Redis-backed Compose stack, and
checks health, SPA, Swagger, OpenAPI, and a fresh-database authentication round
trip before deleting its GitHub-run-ID-namespaced project and volumes. It refuses
self-hosted runners. CI actions use maintained Node 24-based majors independently
of the application's Node 22 LTS baseline. Release preparation, final host/user
verification, the discovered API-key serializer fix, tag, and GitHub release are
complete.

The v1 arc now closes on base-currency portfolio accounting. Cross-market
intelligence can connect intentional interfaces and comparable values instead of
building across inherited ambiguity or display-only currency conversion.

**Exit condition:** the retained fork installs, documents, navigates, degrades,
and tests as one dependable product, ready for the v1.7 accounting contract.

### v1.7.0 — Multi-currency portfolio accounting ✅ released 2026-09-15

Released as **v1.7.0 (2026-09-15)** after roadmap PR #140, implementation PRs
#141–#145, and release preparation PR #146. Host testing exposed one release
blocker: unknown legacy currencies were honest but unactionable. PR #147 added
per-record repair controls; host testing confirmed them and prompted PR #148,
which moved repair to a rightmost row action and focused dialog. The maintainer
verified the final UX before the tag and GitHub release were published from
`0473307`; see [Releasing](Releasing).

Make a portfolio's existing `currency` field an explicit accounting base rather
than merely a cash/display label. Every aggregate monetary value must be
calculated from compatible units or withheld with an actionable degraded state.
This is the last planned v1 milestone because trustworthy cross-market
comparison in v2 depends on trustworthy cross-currency portfolio truth.

- **Define the ledger contract.** Record the native/transaction currency for
  trades, cash movements, dividends, and fees; define portfolio currency as the
  reporting base; and migrate existing rows conservatively without rewriting
  amounts whose currency cannot be established. The additive `0014` migration
  and Portfolio Manager now persist this evidence explicitly; legacy rows stay
  nullable for later remediation rather than inheriting a guessed denomination.
- **Add current and historical FX valuation.** Convert present positions with a
  current, timestamped rate and acquisition/disposal cash flows with a dated
  rate. Cache rates with provider and freshness metadata, and return partial or
  degraded results when a required rate is unavailable rather than silently
  using `1.0`, a seeded fallback, or a stale display value. The shared
  `GET /api/forex/rate` resolver now establishes this traceable input contract;
  subsequent ledger and analytics work consumes it rather than implementing
  another conversion path.
- **Normalize portfolio calculations on the backend.** Return base-currency cash,
  cost basis, market value, net liquidation value, realised/unrealised P&L,
  income, fees, allocation, exposure, and historical performance. Keep native
  amounts alongside converted amounts where they explain the result. Portfolio
  list, detail, and Manager analytics now use one shared engine for current
  valuation plus dated ledger/cost/P&L conversion, returning traceable native and
  FX evidence with complete/degraded/partial status. Primary dashboard summaries
  and sector/industry allocations now use the same engine. Risk metrics and
  benchmark overlays convert retained native prices with dated FX into the
  portfolio base. Their stated methodology follows today's open holdings from
  the first date when the complete current basket existed; it does not claim to
  reconstruct closed positions or a full ledger time-weighted return.
  The subsequent Home correctness follow-up adds a separate, read-only 30-day
  ledger reconstruction: daily cash/holdings/NAV and approximate end-of-day-flow
  adjusted returns, including sold positions and daily inspection. Portfolio HQ
  consumes its reconstructed values. This is not retained NAV or exact intraday
  time-weighted performance; no corporate-action replay or missing-trade/funding
  inference is provided. The current-basket analytics above remain separate.
- **Separate investment and currency effects.** Attribute security return and FX
  return independently wherever the available history supports it; never imply
  that a currency move was instrument performance. The attribution response now
  exposes security, currency, and multiplicative interaction components that
  reconcile exactly to base-currency return, with holding-level boundary dates
  and FX rates.
- **Align every consumer.** Portfolio Manager, dashboard summaries, Journal,
  reports, risk/analytics, backtests seeded from a portfolio, and AI context must
  consume the same backend accounting contract. The display-currency selector
  may re-express a result, but must not become an alternative calculation path.
  Portfolio Manager, Home, Cockpit, Launchpad, and current allocation views now
  use backend base totals and accounting status. Position reports preserve each
  lot's native cost currency instead of aggregating incompatible units. The
  Journal does not aggregate portfolio money; current backtest submission uses
  explicit assets rather than a portfolio seed; and AI risk narrative consumes
  supplied metrics rather than calculating portfolio totals. Historical risk,
  benchmark, and attribution consumers now use dated base-currency observations
  and expose incomplete evidence instead of filling gaps.
- **Protect portability and ownership.** Ship additive Alembic migrations and
  SQLite/PostgreSQL parity coverage without touching deployment databases in
  tests. Preserve per-user ownership across portfolio, transaction, and derived
  accounting endpoints.
- **Close the release contract.** Cover mixed-currency buys/sells, fees,
  dividends, deposits/withdrawals, unavailable and stale rates, historical
  valuation, and legacy-row migration with deterministic tests and documented
  API semantics.

**Exit condition:** a mixed-currency portfolio has one explicit base currency;
its ledger, current totals, P&L, allocation, and supported history reconcile in
that currency from traceable FX inputs, while incomplete conversions are clearly
partial rather than numerically misleading. v2 may then compare markets and
assets on a sound accounting base.

### Continuous — depth & coverage (demand-pulled, not a release theme)

Real work, but "fill the map" rather than a north-star arc — thread it in by what
users actually hit, across whichever release is in flight.

- **Equity Level-2 depth via Interactive Brokers** — US & EU equity depth has no
  free real source, so `/api/depth` returns empty + `degraded` for those markets
  today (India already has real depth via Kite/NSE). Commit: add an **IBKR**
  adapter (`reqMktDepth` through the IB Gateway/TWS API) as the equity L2 source
  for **both US and EU**, gated on the user's per-exchange IBKR market-data
  subscriptions — mirroring how Kite is wired for India. Rationale: one account
  covers US + EU + more; full L2 elsewhere is paid/per-exchange. Alternatives
  considered and rejected as the primary path: Databento (US-only, pay-per-use),
  Polygon (mostly top-of-book for stocks), IEX DEEP (free but IEX-venue-only),
  direct Xetra/Euronext feeds (enterprise pricing). Watch item: the MiFIR EU
  consolidated tape (not live yet) could later provide a single EU source.
- **Heatmap EU / crypto coverage** — `HeatmapMarket` is IN|US only
  (`backend/api/routes/heatmap.py`); add EU + Crypto universes/selector (reuse the
  `instrument_master` EU rows + crypto universe).
- **Economic calendar — daily & weekly views** — currently month-grid only
  (`EconomicTerminal.tsx`); data is date-stamped, so add day/week ranges.
- **Crypto Market Depth tab** — DONE: `/api/depth` + `/ws/depth` serve real
  Binance spot order-book depth for crypto (the panel detects crypto symbols and
  routes there). Previously the whole depth endpoint was a synthetic hash-seeded
  book for every market.

### Integrity invariants (continuing the 1.0 sweep)

1.0's silent-mock audit was a **one-time manual pass** that found ~17+ fabrication
sites across four sweeps. Because they kept surfacing in successive passes, we
patched every site we found but **never proved there were no more**. These items
turn that into an enforced, ongoing guarantee.

- **Mock-detection guard (near-term integrity item).** A CI/lint check over the
  service + route layers that **fails the build** on fabrication patterns —
  `random`/`randint`, hardcoded price-like constants, `sha256(...)`-seeded
  generators, `mock`/`placeholder`/`fake`. Two jobs: surface whatever the manual
  sweep missed, and stop new mocks from sneaking back in. Cheap, directly serves
  the north star, and is the honest continuation of the 1.0 audit (a one-time
  audit → an invariant). Ships on its own merit, independent of v1.1/v1.2.
- **Data provenance / freshness UI — PARKED, gated on the guard above.** "Live ·
  Yahoo · 14:32"-style badges are tempting (extend "don't get fooled" past *fake*
  to *stale*), but provenance is a **force-multiplier on whatever is actually
  behind the number**: on honest data it builds trust; on a *missed* mock it
  stamps a credibility label on a lie — strictly worse than no badge. So it is
  unsafe until (a) fabrication is **provably** gone (the guard), and (b) it is
  derived **structurally from the fetch layer** (which provider answered,
  timestamp, cache-hit — riding the same machinery as the `degraded` marker, which
  already carries `source`), **never** a hand-written per-panel label that can lie.
  Build only after both hold. (Decided 2026-06-30.)

### e2e suite (rehabilitation active — 2026-09-08)

A deterministic `@smoke` subset of the Playwright specs
(`frontend/tests/e2e/`) now runs in Chromium on every PR and push to `main`.
The broader suite remains manual while its pre-1.0 assumptions are rehabilitated:

- `hotkey-trading` / `multi-timeframe` expect India defaults (`RELIANCE`, `TCS`)
  — changed by the de-India work; the shell now defaults to US symbols.
- `dom-ladder` expects hardcoded synthetic bid/ask (`120`/`110`) — the fabricated
  order book was deleted (PR #45); US depth is now honestly empty + `degraded`.
- `correlation-dashboard`, `statlab-v2-tabs`, `terminal-shell-go-bar` depend on
  live data unavailable in headless CI (NSE 403s, Binance 451, no API keys).

The canonical configuration is the root `playwright.config.ts`; suite classes and
promotion rules are documented in `frontend/tests/e2e/README.md`. Authentication
uses a fixed test identity and each run starts on a process-scoped SQLite database.
Promote individual journeys only after post-de-India fixtures remove live upstream
requirements; do not make the whole legacy suite a gate by assertion-count alone.

### Degraded stubs → real data

The silent-mock sweep (#41/#42) replaced fabricated data with honest
`empty + degraded` responses. That stops the integrity problem but leaves these
surfaces as **stubs until a real source is wired** — they must not stay stubs
forever. Each needs a live integration (or removal if we decide the surface
isn't worth keeping). Pull into a milestone as data sources are chosen.

- **Bonds & fixed income** (`/api/bonds/*` — screener, credit spreads, ratings
  migration) — no live provider. Needs a fixed-income feed (e.g. FRED for
  rates/spreads, a bond reference-data provider for the screener/ratings). Until
  then the Bonds page is empty + degraded. v5 must establish currency/price
  basis, yield conventions, spread units/benchmark/universe, source observation
  dates and rating agency/correction provenance. Review the inherited India-first
  rating/issuer-type filters when choosing US/EU coverage; frontend validation
  and readable plots do not verify those provider/model assumptions.
- **Hotlists / movers** (`/api/hotlists`) — needs a market screener feed exposing
  the fields a basic quote lacks: volume, avg volume, 52-week high/low, prior
  close/open (for gainers/losers/most-active/52w/gap/unusual-volume). `QuoteResponse`
  alone can't drive it.
- **Insider trades** (`/api/insider/*`) — needs an ingest pipeline populating
  `InsiderTrade` (e.g. SEC Form 4 for US; Finnhub/FMP insider endpoints). Routes,
  filtering, ranking, and cluster detection already work on real rows — only the
  data feed is missing. Before functional acceptance in v5, also verify filing
  provenance, deduplication/corrections, transaction-code semantics and currency
  identity/conversion for ranking and aggregation. The v3 compatibility UI
  qualifies the existing capped, currency-less query contract; it does not
  validate these backend assumptions.
- **Relative Strength engine** (`/rs/*`) — once v1.0 stops the mock (empty +
  degraded, see bucket A), build the real computation from price data we already
  fetch: *rankings* = N-month relative-performance percentile (IBD-style RS rating)
  across a US universe (`us_sp500_symbols.txt`/`us_nasdaq100_symbols.txt`) via
  `fetch_history`, cached; *sector RS* = reuse the real `sector_rotation` service
  (sector ETFs vs SPY); *RS chart* = real price ÷ benchmark series, normalized;
  *new-highs* = universe members at/near their 52-week high with a high RS rating.
  Needs batch-history caching for the universe scan (the perf concern).
- **ETF screener & fund flows** (`/api/etf/screener`, `/api/etf/flows`) — need an
  ETF data provider. (ETF **holdings**/**overlap** already use real Yahoo
  `topHoldings`; they degrade only when Yahoo returns nothing.)
- **Installation-wide lab authoring** — ownership isolation remains a prerequisite
  for wider exposure. v5 must verify parameter/constraint feasibility and blend
  execution semantics, candidate-window/market ranking and zero-score normalization,
  status-derived service governance, and provider/currency/benchmark provenance.
  The existing form maps EU/CRYPTO to NASDAQ and the leaderboard uses US/India;
  readable scope labels do not establish wider market support. v3 authoring fixes
  form/read-state handling, not the lab engines or ownership model.
- **Installation operations** (`/api/ops/*`, `/api/plugins*`) — v3 improves the
  hidden monitor and local administrator presentation; v5 still needs measured
  feed coverage/clock/latency/bar-expectation and health-threshold verification,
  plus host plugin permission/lifecycle/reload/failure recovery acceptance.
  Manifest permissions are declarations, not sandbox guarantees. Check list
  helpers that normalize malformed envelopes to empty arrays. UI fixtures do not
  certify Python execution, stop enforcement or multi-user host isolation.
- **Tape / Time & Sales** (`/api/tape/*`) — needs a real trade/tick feed adapter
  (`get_recent_trades`). Without it the tape is empty + degraded; we deliberately
  do **not** synthesize ticks or buy/sell order flow. v5 must verify adapter
  routing, side inference before timestamp sorting, 2-decimal price/value rounding,
  integer/minimum-one size coercion, fallback-to-now timestamps and source/currency
  provenance. Separately audit history adapters that coerce missing numeric
  values or discard availability/warnings before the frontend receives them.
- **Crypto market depth & derivatives** — existing Binance adapters (host live
  correctness requires v5 verification: non-live derivatives reported after #318).
  Earlier implementation status: heatmap
  depth is now real top-of-book from spot `bookTicker`; derivatives funding +
  open interest are real from futures `premiumIndex` + `openInterest`. Both flag
  `degraded` when Binance is unreachable. **Remaining**: 24h **liquidations** have
  no Binance REST endpoint (the old `allForceOrders` was removed) — they require
  the live `!forceOrder@arr` WebSocket stream feeding `BinanceDerivativesState`;
  until that runner is wired, liquidations read 0 and the response is flagged
  `no_live_source`. Wiring that WS runner is the open follow-up.

**Key-gated, not stubs** (these work today once a key is set — no new source
needed, just configuration): the **yield curve / 2s10s** and **macro indicators**
return live data with `FRED_API_KEY`, and **market status / heatmap / charts /
sector-rotation** return live data from Yahoo/adapters — they only show
`degraded` when the key is absent or the upstream fetch fails.

### Backlog / unscheduled

Real but unscheduled; pull into a milestone when it fits.

- **Journal CSV import UI (later functionality release, outside v3.0)** — expose
  the existing authenticated import endpoint through a discoverable upload flow,
  documented template, explicit units/currency guidance and actionable row errors.
  Audit validation, partial-write and duplicate behavior before specifying preview
  and retry. #304 fixed fractional quantities and cash entry in the editor; it
  did not add an import UI. The maintainer confirmed that PR merged and frontend
  validated. Target functionality version remains unassigned.
- **Legacy feature functionality audit and repairs** — maintainer feedback after
  #302 accepts Workstation's layout but reports functional gaps there and in other
  unspecified areas, possibly previously masked by the frontend. Start with
  Workstation and inventory affected retained workflows before scoping repairs.
  Reproduce failures with configured integrations and distinguish provider/access
  limits from defects, stubs and unwired controls. Prioritize subsequent fixes
  from that evidence. Layout acceptance and fixture browser checks do not establish
  live functional correctness. Assigned to v5; this is outside
  the current v3 frontend-overhaul gate. Include Dividends native-currency and
  conversion metadata, resolved holdings/duplicate-ticker scope, missing amounts
  coerced to zero, ex-date/payment-date semantics, annual/monthly estimate coverage
  and the curated aristocrat reference dated 2025. The v3 screen labels these
  limitations without changing provider or aggregation logic.
  **Host feedback after the Dividends layout pass:** Portfolio Income is reported
  unreliable, showing an unexpectedly small annual projection without currency.
  The maintainer identifies this as pre-existing and unrelated to the frontend
  PR. Reconcile the result with owned holdings, quantities, dividend/yield units
  and provider coverage in v5; no root cause has been independently verified.
  Risk source findings also require v5 verification: equal-weighted overview and
  simplified beta/alignment, zero history sentinels, country/count classification
  shares, factor proxy calibration/shared model state, fixed 1Y exposure context,
  heuristic whiskers and daily-return sums. Stress uses stored purchase-cost
  values and inferred sectors without established currency conversion; the FX
  shock retains an INR factor and Monte Carlo is independent of the selected
  scenario. Audit current-portfolio resolution and the process-local global run
  history’s durability/ownership (its authenticated route does not filter by
  user). v3 makes these limits visible without certifying or repairing the models.
  Statistical Lab needs its missing Decomposition editor/results in a later
  functionality release. Audit pair-column identity fallback, currency/adjusted
  basis and calendar overlap, business-day forecast dates for crypto, model
  calibration/zero sentinels, Hurst and Granger interpretation, and regime
  classification/annualization. The v3 presentation preserves service defaults
  and reported units; synthetic fixtures do not certify model accuracy.
  Pair Trading also needs native identity/currency/adjusted basis and exact-date
  joins verified, scan-wide versus per-pair overlap and omitted-pair coverage,
  non-finite/half-life sentinels, calibration/full-sample fitting, return and exit
  accounting, and absent trading/financing costs. Its sorted-basket cache identity
  needs directional OLS/order verification (unlike Correlation’s order-preserving
  cache). v3 keeps the fixed basket and existing model operations unchanged.
  MTA retains legacy BSE→NSE/non-India→NASDAQ chart mapping and US/IN search.
  Verify picker race/metadata behavior, interval/period coverage, history fallback,
  currency/adjusted basis and malformed/missing bars. Its EMA20 alignment and
  nearest-bar crosshair are retained heuristics, independent of overlay selection.
  Metadata/warnings are not consumed by the page; v3 is not indicator certification.
  DOM’s later source/provenance review must also inspect inferred volume-at-price
  bars, market fallback and missing/stale quote/depth presentation.
  The DOM slice suppresses empty projected rows, clears failed reads and surfaces
  returned levels/coverage without provider repair. Audit missing tick metadata,
  0.01/four-decimal grid assumptions, midpoint/reference semantics, relative bars,
  US/EU L2 coverage and market mapping. Tape needs independent routing, integer
  quantity/two-decimal price coercion, inferred sides/timestamps, local dedup/order,
  buffered versus summary windows and currency/freshness review. The frontend
  adds no live or paper order authority.
  Backtesting requires a separate model/provenance audit: equity-curve rows can
  substitute equity for missing OHLC and infer volume from position. Verify native
  identity/currency and market/interval coverage, adjustments/data versions,
  strategy defaults/custom-script behavior, execution-cost consistency, local
  fallback analytics and validation semantics. The fixed 10-bps display estimate
  differs from submitted execution settings. Empty optimizer trials currently
  produce an illustrative sensitivity grid; 3D liquidity/IV and parameter/regime
  surfaces are projections, not observed order books/options or fitted models.
  Monte Carlo is unseeded. Compare's legacy request omits timeframe. Audit
  lookahead, date alignment and mathematical validity independently of this
  frontend review; no live provider/model or execution certification is implied.
  Mutual Funds needs independent service/model verification: rankings, rolling
  returns and overlap were fixed frontend examples; their retained views now show
  availability notices. Verify remaining helper/route contracts, AMFI/mfapi
  coverage, return periods, NAV dates, normalization/alignment, INR/display-FX and
  cost-as-current-NAV fallbacks. The local SIP formula is illustrative; review
  rate boundaries, payment timing, rounding, costs and tax assumptions. A separate
  ownership correction now isolates its fund store and quarantines preserved
  unassigned rows behind explicit host recovery (#337 merged); host acceptance
  remains open. Provider-dependent response work precedes create commit, but general
  network idempotency is still separate. It remains outside the primary ledger.
  Standalone calculators require independent model verification: fixed-coupon
  bond fractional periods, settlement/day-count/accrued interest, yield-solver
  bounds/convergence, current-yield formula (currently a coupon-rate proxy),
  duration/convexity and DV01 conventions. Verify European Black-Scholes
  boundaries, expiry/time units, dividend/rate assumptions, implied-volatility
  convergence/no-arbitrage bounds and contract/currency scaling. v3 labels the
  current annual theta and full-decimal-unit vega/rho; it does not certify models.
  The [dedicated US/EU PCR rebuild](../design/v5/PCR_US_EU_REBUILD.md) records
  the maintainer’s #341 follow-up, current routing defects and a source-backed
  provider shortlist. Replace non-US-to-NSE fallback with explicit capabilities,
  audit the unsupported FMP attempt and validate venue/expiry/strike completeness
  before claiming US/EU coverage.
  Expiry still uses an India-led basket plus a small snapshot-universe subset;
  audit source-picked dates/day clamping and missing per-row time/market/currency/
  degraded provenance. Its v3 view is scoped as a provider basket, not global/live
  coverage. Futures now separates underlying-stock history from an independent
  legacy NFO lookup/stream; verify actual contract history/identity before
  claiming US/EU futures. Audit fallback contracts when catalogue rows are absent,
  broker coverage, quote timestamps, cached field mixing, lot/tick units and
  provenance. The frontend makes no selected-contract history or live-data claim.
  Strategy presets also hardcode 50 units/lot and may turn missing premiums into
  zero. v5 must verify contract multipliers/currency, the ±10% sampled spot grid
  and minimum step, finite extrema/tail bounds, sampled/interpolated breakevens,
  strategy naming, reward/risk convention and rounding. The model does not value
  calendar spreads or execution costs. Its approximate margin is not validated
  broker margin. The v3 UI makes these inputs/results reviewable but certifies
  neither provider nor model accuracy; queued leg identity still needs repair.
  Flow is chain-derived activity, not trade prints: its baseline is a current-
  chain/OI proxy despite a 20-day-average docstring, premiums use a fixed 100
  multiplier, call/put determines bullish/bearish labels, and event times add
  artificial offsets (invalid/missing times can become now). The 5-day summary
  repeats weighted current observations into earlier dates, not durable history.
  v5 must replace these time/history assumptions, verify actual provider/universe/
  contract/multiplier/currency/baseline/classification coverage and preserve
  degraded/observation provenance before claiming live or historical flow.
  PCR/heatmap follow-up: basket responses omit per-row time/expiry/degraded
  metadata and normalize errors into zeros. PCR current can fall back to latest
  snapshots/neutral zeros; zero denominators become zero ratios. History has no
  expiry identity, can seed/store snapshots during GET, and fallback branches
  can label latest/zero observations with today’s date. Audit provenance/dates,
  storage/retention and GET side effects. Heatmap volume was an OI substitute;
  its view now gives an availability notice pending a real source in v5.
  F&O Greeks/OI routes drop chain provenance (timestamp/market/degraded metadata);
  OI analysis also catches exceptions into zero/empty outputs. Preserve those
  markers before claiming trustworthy availability or distinguishing model zeros
  from failure. Audit exposure proxies separately: current formulas omit contract
  multipliers and dealer positioning and are not portfolio/currency risk.
  F&O chain follow-up: verify provider coverage, expiry/market classification,
  normalized missing-to-zero fields, OI/volume units and summary provenance. Its
  separate Greek engine uses a fixed 7.1% rate, optional Mibian and zero-on-failure
  behavior; verify units/IV/rank history independently. The pending browser
  strategy-leg handoff lacks symbol/expiry/market identity and needs scoping and
  integration review; v3 preserves its legacy contract with explicit review.
  Factors require independent verification of signed score/rank/percentile
  semantics, universe/fundamentals/price coverage, dates and explanation provenance.
  The GET ideas route does not declare the frontend request's quintile parameter;
  verify filtering before claiming top-quintile selection. v3 shows native signed
  values instead of a 0–100 radar/percentage interpretation. Timeline combines
  scheduled and publication timestamps, account-wide alerts and symbol reads;
  verify market/ownership/date-window mappings, IDs, duplication, malformed or
  embedded unavailable responses and source completeness. Its six current source
  buckets do not include model signals or validated runs. Read-failure disclosure
  is separate from durable news evidence or live integration acceptance.
  Direct Dashboard/Data Quality also need service verification: admin health and
  backfill return fixed examples, not measured telemetry or jobs. The v3 UI labels
  them explicitly; no re-sync controls are introduced. Legacy reports/events has
  no live source, movers is unwired and bulk deals retains NSE/INR assumptions.
  Verify native field/currency mappings, configured availability, quote freshness
  and earnings/calendar coverage independently of deterministic layout tests.
  Account needs a later audit of browser-wide rather than per-user local records,
  credential retention/export semantics, sequential saves and the legacy broker/
  integration/security-preference fields. They are local metadata, not active
  connections or enforced policy. Registration now reflects server-enforced
  Viewer provisioning; no permissions/API/session redesign is included. Auth
  recovery verification is addressed by the merged #333 security correction;
  host acceptance remains separate; see [Password Management](Password-Management.md).
  Broader auth assurance remains separate from frontend acceptance.
  Direct research workflows also need independent service/model verification:
  framework model/parameter bounds, fraction-labelled risk thresholds, simulation
  accounting currency, benchmark alignment and alpha's no-benchmark fallback.
  Audit optimizer feasibility, covariance/expected-return assumptions, frontier
  versus selected-model consistency, annualization, risk-contribution units and
  complete signed weights. Governance requires run/registry permissions and
  ownership review, metadata/execution-profile overwrite semantics, audit records
  and staging meaning. The UI preserves its fixed default-model/staging target;
  no model deployment, production promotion or execution authority is added.
  Correlation also needs provider/native-identity and omitted-symbol coverage,
  adjusted-price/return and currency basis, complete-case date alignment, backend
  undefined-correlation zero filling, cache order/freshness and rolling/regime/
  linkage semantics verified. Signed ascending coefficients are not an independence
  ranking; static baskets and search-context ranking do not establish live coverage.
- **Portfolio Movement sub-1Y timeframes** — add 1M/3M/6M ranges with finer
  granularity (the chart is 1Y/monthly only).
- **Notes capture from the general News feed** — notes work in News *ticker* mode
  only; allow per-article capture from any News mode.
- **Reliable economic-calendar provider** — host testing of the v2 comparison
  panel returned a provider failure despite configured keys. Inspect provider
  responses and account access, then validate a dependable calendar source or
  replace the adapters. This remains unscheduled; the comparison panel must
  stay live-only and explicitly unavailable on failure. The separate legacy
  calendar may still show its clearly labelled sample fallback.
- **Config/key management** — cleaner provider credential handling (deferred).

## Completed

- Terminal Noir base shell + semantic theme tokens
- GO Command Bar + ticker tape + market status bar
- Launchpad workspace and panel ecosystem
- Security Hub tabbed ticker workspace
- DenseTable reusable high-density data table
- Chart sync foundations + volume profile integration
- Multi-portfolio backend + manager UI
- Multi-market screener + formula mode
- News sentiment components and trend chart
- **Economic Data Terminal** (Calendar + Macro Dashboard)
- **AI Research Copilot** (Natural Language Query engine)
- **US Stock Options Support** (Greeks + IV Rank/Percentile)
- **Sector Rotation (RRG)** Map implementation
- **Redis Quote Bus** for distributed quote broadcasting
- **Multi-Watchlist System** with Treemap Heatmap mode
- **Intraday Backtesting** with Vectorized NumPy Engine
- **Keyboard Navigation System** (Bloomberg-style global hotkeys)
- **Advanced Reporting Engine** (Bloomberg-quality PDF export)

## In Progress

- Full parity and hardening for all Section 3 UX acceptance details
- Full parity and hardening for remaining Section 4 feature packs
- Additional chart/portfolio/scanner deep test coverage

## Next

- Broaden chart context actions across all chart surfaces
- Expand portfolio analytics (alpha/beta/tracking-error/up/down capture)
- Market-open scheduler semantics for scanner alerts
- Performance pass for chunk splitting and initial load footprint
