# v4 workflow and contract inventory

Discovery after merged scope PR #367, 2026-12-03. The product minimum is agreed in
[SCOPE.md](SCOPE.md): remote MCP research/ingestion plus full Journal lifecycle and
portfolio management. Names below are candidate semantic tools, not implemented
contracts or a promise to expose every route. OAuth from the outset is selected;
see [access and operations](ACCESS_AND_OPERATIONS.md) and the proposed
[OAuth foundation](OAUTH_FOUNDATION.md) for implementation prerequisites.

The initial Hermes connection has maintainer acceptance after #372. The
[public market slice](MARKET_TOOLS.md) implements resolution/quote reads behind a
new explicit scope and has maintainer Hermes acceptance after #374. The
[daily history slice](HISTORY_TOOLS.md) reuses the bounded adjusted-close contract
behind separate opt-in consent and has maintainer Hermes acceptance after #375.
The [technical observations slice](TECHNICAL_TOOLS.md) exposes the existing three
measures and source inputs with its own scope and has Hermes acceptance after #376.
The [private Note retrieval slice](NOTE_RESEARCH.md) shares ranking, citation
and chunk helpers, checks live source identity and requires `research:notes`.
It excludes financial/promoted-Brain contexts and all other source families.
After #378, the maintainer accepts its tested covered/unrelated query behavior,
with semantic relevance still unverified. [Journal reads](JOURNAL_READS.md)
have maintainer/Hermes list/detail/paging acceptance after #379 under distinct
journal:read consent, sharing REST's
owner/filter rules and exposing currency/time limits without writes or synthesis.
The [mutation receipt foundation](MUTATION_RECEIPTS.md) is merged as #380. After
#381, the maintainer accepts installed [Note ingestion](NOTE_INGESTION.md) creation,
targeted indexing, exact replay and receipt lookup. Small-model testing is an
intentional interoperability check; its Hermes wrapper issue is documented there.
The [Journal domain slice](JOURNAL_DOMAIN.md) merged as #382. The
[Journal lifecycle](JOURNAL_LIFECYCLE.md) merged as #383, with maintainer/Hermes
synthetic lifecycle/replay/conflict/recovery acceptance. The
[Journal review tools](JOURNAL_REVIEW.md) merged as #384 with installed acceptance
for the tested unknown-unit review, paging and window rejection.
[Journal import](JOURNAL_IMPORT.md) merged as #385 with bounded atomic CSV
preview/submit/recovery, stable batch/row outcomes and no implicit indexing.
The maintainer defers its installed acceptance (2026-12-08); it is not passed.
The [shared Portfolio account layer](PORTFOLIO_ACCOUNTS.md) merged as #388 with owned domain
operations, settings revisions and atomic derived-research cleanup, reused by REST.
The [account read slice](PORTFOLIO_READS.md) now exposes list/detail/primary settings
under independent `portfolio:read` and explicit selected/all-owned account consent.
Merged as #389, it has installed acceptance for the tested all-owned single-account
connection/list/detail/primary flow. Other cases remain automated coverage; see
PORTFOLIO_READS.md. It grants no ledger/holdings/reporting reads or
writes. Funded currency-edit contracts and the rest of full Portfolio management remain work; the metadata
receipt slice below covers only its two named actions.
The [recorded holdings slice](HOLDINGS_READS.md) now adds lot list/detail and stored
lot notes under additional `portfolio:holdings` consent, requiring account reading.
This does not turn stored unit cost into ledger-replayed cost or current valuation.
Its tested all-owned two-page continuation and exact-lot detail flow has installed
acceptance after #392; unobserved cost/narrative/failure variants remain automated
coverage. The [ledger slice](LEDGER_READS.md) now adds recorded transaction list/
detail and stored rationale under independent `portfolio:ledger` plus account
reading. No balances, returns, operation JSON or durable receipts; installed ledger
acceptance covers the tested two-page buy/sell list and exact-buy detail after #393;
see LEDGER_READS.md for unobserved variants. The new [current report slice](PORTFOLIO_REPORTS.md)
adds one-account shared totals/coverage/FX under separate portfolio:report consent,
explicit reporting currency and bounded provider work. Its tested partial report
(with realized basis unavailable and other metric coverage retained) has installed
acceptance after #394. The [account metadata slice](PORTFOLIO_ACCOUNT_WRITES.md)
adds zero-cash creation, settings-revision-checked metadata edits and original
receipt recovery under separate portfolio:accounts:write plus account reading.
New creation requires all-owned consent; no funding/currency edits/deletion.
The observed synthetic create/edit/replay/conflict/recovery flow has installed
acceptance after #395. The [deletion slice](PORTFOLIO_DELETION.md) adds separate
portfolio:accounts:delete consent, bounded expiring full-content review and atomic
cascade/receipt recovery, with observed synthetic-only empty-account acceptance
after #396, plus populated six-transaction/two-holding synthetic cleanup after #399.
Both synthetic accounts are gone; remaining failure/concurrency variants retain
automated coverage. Its destructive authority
sets financial_writes=true (record removal, never funding or broker execution).
The [recorded operation slice](PORTFOLIO_OPERATIONS.md) now adds six typed event
kinds and original-outcome recovery under independent portfolio:operations:write
plus account reading. Shared transaction-owned REST/MCP writer, explicit native
amount/quantity/fee units, immutable account/transaction context and atomic derived
invalidation; no broker execution or verified affordability. The synthetic six-event
flow, explicit-null opening, exact buy replay and complete ledger/holding readback
have installed acceptance after #397/#398. A gateway restart was needed to replace
the client's stale argument schema. The [shared repair prerequisite](PORTFOLIO_REPAIRS.md)
now extracts existing REST opening-evidence and recorded-unit rules with atomic
derived-research invalidation. The [opening-evidence read slice](OPENING_EVIDENCE.md)
adds bounded current/prior evidence under separate portfolio:evidence + account
reading, with live source/account delivery checks. The synthetic read flow is accepted after #401;
[Opening repair writes and recovery](OPENING_REPAIRS.md) now follow under separate consent; the synthetic repair/replay/stale-conflict flow is accepted after #401. [Reviewed currency repairs](CURRENCY_REPAIRS.md) now add bounded source review, required fingerprints, separate write consent and durable original outcomes. The synthetic independent-unit/replay/stale/no-op flow is accepted after #403; general corrections remain work.
OHLCV/intraday, expanded analysis, broader private-source reads and explicit Brain
synthesis below remain work.

## Proposed workflow groups

Each listed action needs a bounded typed input/output. Grouping a row does not
mean a generic `action + arbitrary JSON` tool or HTTP endpoint passthrough.

| Workflow / candidate tools | Current source | Work required before exposure |
| --- | --- | --- |
| Resolve instrument; get quote/history | `backend/api/routes/search.py`, `stocks.py`; shared fetcher/provider services | Preserve listing identity, interval/period and reported units/time. Paginate/limit; expose missing/partial provider states. No new market provider. |
| Get existing technical observations | Technical input/context services and existing market-context workflow | Reuse existing bounded measures and provenance; do not promise Elliott waves or full thesis validation. |
| `research_search`; explicit `brain_ask` | `backend/services/brain/brain_service.py`, vector store/indexer; `backend/api/routes/brain.py` | Factor reusable owner-scoped retrieval/reranking/citations out of synthesis. Semantic retrieval may need embeddings; it must not automatically request answer generation. Expose unavailable/stale index distinctly from no matches. |
| List/read Brain Log and saved comparison evidence | `backend/api/routes/brain_memos.py`, `comparison_captures.py` | Preserve owner/source identity and original versus current evidence; read does not regenerate, promote or refresh. New generation is explicit. |
| `notes_upsert_external`, `notes_external_status`, `notes_operation_get` | `backend/agent_tools/notes.py`, shared revision clocks; existing external HTTP route | Implemented under explicit notes:write consent for four nonfinancial contexts. Installed create/index/replay/lookup accepted after #381; see NOTE_INGESTION.md for scope and wrapper guidance. |
| `journal_list`, `journal_get` | `backend/services/journal_reads.py`, `backend/agent_tools/journal.py`; existing REST router | Bounded read slice accepted after #379 with separate consent. See JOURNAL_READS.md for filters, paging and denomination/time semantics. |
| `journal_create`, `journal_update`, `journal_close`, `journal_reopen`, `journal_delete`, `journal_operation_get` | `backend/agent_tools/journal_mutations.py`, shared domain and fixed receipt policies | Lifecycle accepted after #383 under separate routine/delete consent. Original outcomes survive deletion; resource UUID prevents integer-alias replacement. No embeddings/Portfolio effects; see JOURNAL_LIFECYCLE.md. |
| `journal_import_preview`, `journal_import`, `journal_import_get` | `backend/agent_tools/journal_import.py`, shared CSV/domain mapping, additive manifest tables | Implemented pending installed acceptance. At most 20 rows/12,000 bytes, full validation before writes, atomic commit/receipt, stable original batch/row outcomes and replay/recovery after source deletion. No implicit embeddings/Portfolio effects. See JOURNAL_IMPORT.md; legacy HTTP import does not gain these receipt guarantees. |
| `journal_stats`, `journal_calendar`, `journal_pnl_curve`, `journal_gaps` | `backend/agent_tools/journal_review.py`, shared streak/gap helpers | Bounded entry-date review under journal:read, separate recorded units and outcome coverage, no partial aggregates after scan exhaustion. Gap pages expose facts/IDs without narratives. Tested unknown-unit/paging/window behavior accepted after #384; see JOURNAL_REVIEW.md for the precise live versus automated coverage. Legacy REST stats retain their current response contract. |
| `portfolio_list`, `portfolio_get`, `portfolio_primary_get` | Shared owned account query and `backend/agent_tools/portfolio.py` | Implemented as #389 with installed all-owned/single-account tested-case acceptance. Bounded SQL projections, live paging, explicit selected/all-owner consent and delivery-time owner/account checks; other scenarios remain automated coverage. Actual primary is earliest-created/UUID tie-break, never substituted or auto-created. See PORTFOLIO_READS.md. Expanded private source reads require additional explicit authority. |
| `portfolio_create`, `portfolio_update`, `portfolio_account_operation_get` | `backend/agent_tools/portfolio_mutations.py`; shared account domain and mutation receipts | Implemented under separate portfolio:accounts:write + account reading: zero-cash all-owned creation, settings-revision metadata edits, original receipts/replay/recovery and atomic scoped research invalidation. No currency/funding/trading/deletion. Observed synthetic lifecycle/replay/conflict/recovery accepted after #395; other variants remain automated coverage; see PORTFOLIO_ACCOUNT_WRITES.md. |
| `portfolio_delete_review`, `portfolio_delete`, original-action recovery | `backend/agent_tools/portfolio_deletion.py`; shared account deletion/receipt policies | Separate delete + account-read consent, bounded persisted 10-minute full-source review, locked content comparison and one-use consumption. Atomic cascade/cleanup/receipt; exact replay survives review expiry/source deletion. Independent Notes/Journal/saved evidence retained. Additive review-only migration0034; tested empty-account flow accepted after #396, populated synthetic cleanup/receipt recovery/not_found accepted after #399. Both targets are gone; see PORTFOLIO_DELETION.md. |
| `portfolio_opening_cash_recover`, `portfolio_opening_cash_operation_get` | `backend/agent_tools/cash_recovery.py`; shared legacy domain/common mutation store | Independent portfolio:cash:evidence:write plus cash-evidence/account reads. Flat explicit documented facts and original source/evidence guards; atomic retained before/after outcomes, receipt/admission/audit and scoped invalidation. No amount/base/ledger/holding changes or FX/providers. Same-ID original replay/recovery after correction/deletion and live delivery checks. No new migration beyond0040; installed pinned zero-opening synthetic recovery/replay/stale/no-op/correction/original-outcome flow accepted after #412. Funded-base changes are separately consented and accepted for the captured-origin synthetic case (FUNDED_BASE_SETTINGS.md); this recovery grant does not authorize them. See OPENING_CASH_WRITES.md. |
| `portfolio_opening_cash_review` | `backend/agent_tools/cash_review.py`; shared bounded legacy recovery review | Independent portfolio:cash:evidence + account reading. Read-only legacy eligibility, source/evidence guards and current recovered provenance/reason; no raw manifest, history, providers, repair or financial write authority. Live source/target/authority rechecked at delivery. Existing0040 required; new OAuth consent and actual discovery refresh. See OPENING_CASH_REVIEW.md. |
| `portfolio_create_funded` | `backend/agent_tools/portfolio_mutations.py`; shared account creation/capture and common mutation receipts | Independent portfolio:accounts:funded:create + account/connection reads and all-owned NEW-creation consent. Flat explicit positive finite opening money/currency; no native rows, cash event, providers/models/indexing. Original account UUID/revision1 receipt survives later settings/deletion, with current original-action/stored-receipt delivery checks. Zero-only create/metadata grants unchanged. Installed single-new-account creation/replay plus complete funded-base acceptance is complete after #417. See FUNDED_ACCOUNT_CREATION.md and FUNDED_BASE_ACCEPTANCE.md. |
| `portfolio_operation_correction_review`, `portfolio_operation_void`, `portfolio_operation_amend`, `portfolio_correction_operation_get` | `backend/agent_tools/corrections.py`; shared captured-frontier domain0042/0043 | Separate portfolio:operations:correct + account/ledger reading; amendment and its recovery also require operation recording. Exact reviewed effect/source guard, complete explicit replacement, atomic common receipts, immutable original outcome/references, post-conversion request/authority/stored-receipt/effect checks. No inverse trade, dependent-history replay, providers or indexing. Maintainer/Hermes installed frontier void/amend/replay/stale/replacement-void acceptance complete after #421. Five fixtures remain without further mutation/cleanup authority; dependent-history ordering/identity is the next explicit audit. See PORTFOLIO_CORRECTIONS.md, CORRECTION_ACCEPTANCE.md and DEPENDENT_HISTORY_AUDIT.md. |
| `portfolio_funded_base_review`, `portfolio_funded_base_set`, `portfolio_funded_base_operation_get` | `backend/agent_tools/funded_base.py`; shared guarded funded-base domain and audit-only0041 | Independent portfolio:base:funded:write + account reads. Positive finite recorded opening amount and valid captured/recovered original origin, required settings revision/fingerprint/intent/reason. Original native money/source fields remain unchanged; common receipts retain original settings/origin after correction/deletion. Live post-conversion authority, stored outcome and request binding. No FX/providers/models/indexing. Captured-origin installed creation/base-change/replay/stale/no-op/restore/original-recovery acceptance is complete after #417; other variants remain automated coverage. See FUNDED_BASE_SETTINGS.md. |
| `portfolio_base_currency_review`, `portfolio_base_currency_set`, `portfolio_base_currency_operation_get` | `backend/agent_tools/base_currency.py`; shared owned settings writer and opening-cash guard | Independent portfolio:base:write + account reads. Finite-zero recorded opening cash only, bounded review, required settings revision/reason and durable original before/after base/revision outcomes. No native monetary-row relabel or FX. Additive audit-only0038; synthetic zero-opening review/change/replay/stale/no-op/restore accepted after #405. Creation-origin metadata0039 now preserves new-account opening evidence without legacy backfill (OPENING_CASH_ORIGIN.md); shared origin validation/valuation is implemented across read consumers (OPENING_CASH_VALUATION.md), with explicit legacy assumptions and invalid-source withholding. Legacy recovery and its independent remote permission are implemented (OPENING_CASH_WRITES.md, additive0040). The distinct funded workflow is listed above; neither expands zero-opening grants. See BASE_CURRENCY_SETTINGS.md. |
| `portfolio_holdings`, `portfolio_holding_get` | `backend/agent_tools/holdings.py`; recorded lot rows | Implemented under additional portfolio:holdings plus parent account reading and existing account selection. Bounded SQL, UUID paging, original lot identity and unknown cost, stored row notes only; live source/account binding rechecked at delivery. No provider, ledger, valuation or financial writes. Observed continuation/detail flow accepted; see HOLDINGS_READS.md. |
| `portfolio_transactions`, `portfolio_transaction_get` | `backend/agent_tools/ledger.py`; recorded transaction rows | Implemented under portfolio:ledger plus parent account reading, independently of holdings. SQL bounds and UUID paging, explicit event-specific price meaning, native amount/fee units, rationale only in detail; no operation JSON, totals or durable write-receipt claim. Source/account binding checked at delivery. Observed two-page buy/sell and exact-buy flow accepted after #393; see LEDGER_READS.md. |
| `portfolio_report`, accounting/valuation inspection | `backend/agent_tools/reporting.py`; shared reporting/accounting service | Implemented for one exact permitted account, explicit reporting currency and separate portfolio:report plus account reading. Bounded source/provider work, shared metric completeness/known components, FX and quote-input caveats, no narratives or writes. Source membership and account authority rechecked at delivery; no content snapshot. Observed partial realized-basis gap case accepted after #394; other cases remain automated coverage; see PORTFOLIO_REPORTS.md. Multi-account/history/detail expansion remains work. |
| `portfolio_operation_record`, `portfolio_operation_get` | `backend/agent_tools/portfolio_operations.py`; shared `backend/services/portfolio_operations.py` reused by REST | Implemented under portfolio:operations:write + read, scoped to approved accounts. Six closed typed recorded events, stable original transaction UUID/outcome manifest and durable receipt after source deletion, atomic lot/ledger/index effects and delivery context checks. No broker execution, quotes/FX, verified buying power or correction. Additive manifest-only migration0035; installed six-event/unknown-opening/replay/readback acceptance after #397/#398. See PORTFOLIO_OPERATIONS.md. |
| `portfolio_opening_evidence_get` | `backend/agent_tools/opening_evidence.py`; shared evidence projection | Independent portfolio:evidence + account read, current evidence and at most five prior states, explicit history truncation and null/zero/recorded-unit semantics. SQL source bounds, no raw JSON/hashes/notes/providers or writes. Source type/identity/account/current authority rechecked at delivery. Observed synthetic current/prior evidence accepted after #401; other variants remain automated. See OPENING_EVIDENCE.md. |
| `portfolio_opening_evidence_repair`, `portfolio_opening_evidence_operation_get` | `backend/agent_tools/opening_repairs.py`; shared repair service | Independent portfolio:evidence:write plus evidence/account reads; strict full evidence, expected evidence revision, atomic existing-lot/audit/index/context/receipt effects, durable original recovery after deletion. Additive context-only migration0036; no quantity/cash/general correction. Observed synthetic repair/replay/stale-conflict flow accepted after #401; other variants remain automated. See OPENING_REPAIRS.md. |
| `portfolio_currency_repair_review`, `portfolio_currency_repair`, `portfolio_currency_operation_get` | `backend/agent_tools/currency_repairs.py`; shared recorded-unit service | Independent portfolio:currency:write plus account reading; bounded review, required full-source guard, explicit units/reason and immutable original unit outcomes. No FX, amount/quantity edit, paired ledger/lot correction or opening bypass. Atomic scoped research invalidation, no-op/replay preservation and same-ID recovery after deletion. Additive audit-only migration0037; Observed synthetic independent-unit/replay/stale/no-op flow accepted after #403. See CURRENCY_REPAIRS.md. |
| Transaction correction/reversal/amendment | No general transaction update/delete operation in current router | Audited in PORTFOLIO_CORRECTIONS.md: existing receipts lack exact consumed-lot/before-state evidence. Next prerequisite is immutable bounded shared effect capture, then guarded void/amend at a reversible frontier with retained original outcomes/references. No raw ledger patch, guessed reversal or new tool/scope yet. Dependent-history coverage remains an explicit v4 gap. |
| Portfolio/position/operation research management | Portfolio description, operation notes and owner-scoped contextual Notes | Description is editable; operation rationale is supplied on create. Notes have their own CRUD and context/ref IDs. Inventory immutable/editable fields and validate owned references; do not claim that generic note CRUD edits the transaction rationale itself. |
| `portfolio_import`, `portfolio_export` | `frontend/src/components/portfolio/PortfolioSettingsDialog.tsx`, export controls and existing backend holding/operation routes | Current import parses CSV in the browser, records buys/debits cash row by row and can partially succeed. Export is client-side from read holdings. Implement bounded reusable service contracts with explicit buy versus non-cash meaning, dates/currencies, per-row/batch receipts and resumable partial results. A remote tool cannot rely on that browser loop. |
| List/add/remove separate mutual-fund holdings | `backend/equity/routes/mutual_funds.py`, ownership service/model | Preserve owner-scoped, separate balance semantics and unassigned legacy-row protection. No fund-update route currently exists: inventory supported correction needs. Add/delete writes still need replay/conflict/audit treatment. NAV/provider validity remains v5 work. |

## Cross-workflow prerequisites

1. Extract/reuse domain services rather than calling FastAPI endpoint functions
   with fake requests or copying their financial validation into MCP handlers.
   Browser/REST and MCP must not grow divergent implementations.
2. Journal now optionally records monetary currency/quote unit without inference;
   legacy records stay unknown until explicitly corrected. Remote writes still
   need a complete unit contract. Do not label mixed
   native-unit statistics as a verified reporting-currency total. Review currency
   setting edits too: current Portfolio update replaces `currency`, not an FX
   conversion of opening cash or recorded transactions. Narrow exposed-contract
   work belongs here; broader analytics/accounting redesign remains v5.
3. Inventory list pagination, maximum text/CSV sizes, timestamp/timezone rules,
   exact null-versus-omission behavior and field-level edit/clear semantics. These
   become schemas and contract tests, not prose-only tool instructions.
4. Notes currently schedule reindex after mutation. Journal and Portfolio write
   routers do not schedule it directly. Review index freshness/invalidation across
   all exposed research mutations, including delete and changed mandates; report
   pending/unavailable indexing without hiding a successful persisted write.
5. Extend durable mutation identity, conflict checks and audit beyond the existing
   Portfolio operation/evidence subsets. A receipt must survive response loss,
   process restart and credential rotation without turning a retry into a new
   financial event. Do not assume every current write is already retry-safe.
6. Keep account deletion, Journal deletion, bulk imports and any eventual ledger
   correction distinguishable from ordinary writes in the grant policy.
7. Existing API-key permissions are only `read`/`read_write`; their published
   authority is narrow. Current `/api` middleware does not secure a new `/mcp`
   mount. The chosen agent authentication path needs explicit enforcement.

## Delivery sequence proposed for discussion

1. Remote MCP foundation, agent grants/auth, typed results and permission/owner
   boundaries, exercised with small read tools and negative-access tests.
2. Shared mutation receipt/revision/audit foundation and Notes ingestion. Include
   restart, retry and revocation tests before calling mutations supported.
3. Complete Journal lifecycle/import/read-review workflows, including freshness.
4. Complete Portfolio account/operation/evidence/research/import/export/fund
   workflows and the agreed correction contract. Read tools can land earlier.
5. Remote-client end-to-end acceptance across research, Journal and Portfolio,
   docs/client setup, disposable SQLite/PostgreSQL parity and release review.

These are dependency stages, not fixed PR counts or promises of separate release
numbers. Research retrieval/saved evidence can proceed when its prerequisites are
ready. The v4 release is not complete at the read-only/ingestion stages. Paper
trading remains an explicit open decision; none of these grants implies live
broker execution. Wider provider repair and new analytical capabilities retain
their v5/v6+ sequence.

Account detail/primary now expose bounded original opening-unit provenance under
existing account reading; MCP list stays summary-only. REST/settings labels retain
raw opening amount separately from current base. Unknown original units stay null;
no raw recovery narratives or new authority. Refresh cached output schemas; see
PORTFOLIO_READS.md. Installed read acceptance after #414 is complete. The shared
internal funded-base operation and retained original-origin audit now implement
the next prerequisite (audit-only0041; see FUNDED_BASE_SETTINGS.md). Separately
consented portfolio_funded_base_review/set/operation_get now use the common mutation
store under portfolio:base:funded:write + account reads, with exact guards, retained
original-origin/settings outcomes and post-conversion delivery checks. Ordinary
REST/zero-opening grants stay unchanged. Fully remote creation plus captured-origin
funded-base installed acceptance is complete after #417. Four synthetic fixtures remain untouched after acceptance;
no further reuse/cleanup authorized. Shared effect capture and guarded frontier
correction are implemented (0042/0043), with separately consented MCP review/void/
amend/original recovery. Installed frontier correction acceptance is complete after
#421 under CORRECTION_ACCEPTANCE.md; a fifth synthetic fixture remains with only
original Buy A and its holding. No further reuse/cleanup is authorized. The next
ordering/identity direction and internal structural inspection are recorded in
DEPENDENCY_PLANNING.md after DEPENDENT_HISTORY_AUDIT.md. No counterfactual replay
or broader writer is enabled; dependent-history remains an explicit v4 gap.
