# Current project state and backlog

## Private profile 2 frontier — 2027-01-02

- [x] #423 merged with internal captured-suffix inspection.
- [x] #424 merged. Add migration 0044, recorded-order keys and explicit v1/v2 capture
      dispatch. Keep legacy enrollment unchanged and reject unproved transitions.
- [x] #425 merged. Plan bounded counterfactual changes read-only, including impossible lot
      sales and unresolved ordering. No automatic enrollment or expanded grant.
- [x] #426 merged. Reconciliation contract recorded in PORTFOLIO_RECONCILIATION.md.
- [x] #427 merged. Add migration 0045, private manifest storage, prefix transition
      verification and recovery tests. No live enrollment or new permission.
- [x] Verify private v2 frontier correction, reversible replacement and recovery.
- [ ] Extend bounded private inspection and read-only simulation to v2 follow-up
      sequences. Reject unverified crossings and preserve v1 contracts.
- [ ] Verify authorized delivery and other writers before profile enrollment.
      Separate consent, atomicity tests and fresh acceptance remain required.
      Keep all five installed fixtures protected. Broader research, evidence,
      import/export, funds and deferred Journal CSV acceptance remain open.

Earlier checkpoints below are historical.

Current slice (2026-12-30, after #422 merged): internal captured-suffix inspection.
DEPENDENCY_PLANNING.md selects future new source IDs + immutable original-order
provenance, distinct from fresh storage/audit time. No backdated creation, v1
capture overwrite or implicit old-grant expansion. Ordering/profile/storage/v2
capture transition + consumer parity remain before counterfactual replay/writes.
New portfolio_dependency_plan.inspect_captured_suffix privately locks owner/account,
requires a clean flushed Session, traces only active captured post→pre transitions
backwards to exact target, verifies full reconstructed state in memory and returns
target-first original causal IDs/counts/order diagnostics + separate inspection
fingerprint. Never date/UUID causal inference, raw notes/values or hypothetical
P&L. Frozen20 steps incltarget/100 touched IDs/250000 stored capture chars/1MiB
canonical capture bytes, plus existing live limits. Header budgets before bodies;
unknown/gap/ambiguity/invalid/foreign/bounds returns no partial result. Status is
inspected/unavailable, application_supported ALWAYS false. No correction approval,
metadata/source/index/audit writes, public tool/scope/env/migration or host test.
Existing frontier writers remain unchanged and reject inspection guards/later rows.
Ordering reports accounting input ties/invalid labels and holding creation ties;
never fabricates execution/timezone proof. Five installed fixtures untouched;
no reuse/mutation/cleanup authorized. Next: ordering/effect-version prerequisites,
consumer parity, then counterfactual planner and separately reviewed broader writer.
Dependent-history remains v4; broader research/import/funds and Journal CSV pending.

- [x] Select new source identities + explicit original-order provenance direction,
      keep existing capture/receipts frozen and no broad write authority.
- [x] Private bounded structural suffix inspector, active chain proof, ordering
      diagnostics, no writes/partial plan/approval, no installed calls.
Validation:271 related inspector/correction/record/account/deletion checks pass,
followed by39 final inspector checks (overlap). Includes statement/commit hooks
proving no DML/DDL/commit, dirty-session rejection before SQL, concurrency, bounds
before capture bodies, retained branches and unchanged writer eligibility.
Compile/API/surface/mock/link/diff guards pass. New cases join migrated guarded
PostgreSQL CI; local PG not run and guard not bypassed. No installed calls/UI.

- [ ] Migrated guarded PostgreSQL CI; local PG not run, no guard bypass.
- [ ] Implement versioned order provenance/profile + consumer parity before
      counterfactual planner, independently consented writer and new acceptance.
- [ ] Broader v4 management/research/import/export/funds and deferred Journal CSV.

Earlier checkboxes below are historical.

Current slice (2026-12-30, after #421 merged): installed frontier acceptance complete.
Maintainer/Hermes reports zero-opening MCP fixture creation/pinning, buys A/B and
partial multi-lot sale, sale-void exact original restoration/replay/original lookup;
continuation accepted Buy B amendment/new source IDs/replay/recovery, rejected old
guard without commit or retry, then fresh replacement void. Final fixture has ONLY
original Buy A + original holding,qty1/unit cost100USD/lot synthetic-lot-a, unchanged
USD/zero opening/settings1/null benchmark/metadata. Original outcomes stay intact;
indexing not requested/not_checked, not readiness. No existing write targets.
FIVE fixtures now remain: earlier opening-repair,currency-repair,base-currency,
funded-base plus SYNTH-MCP operation correction test. No reuse/further mutation/
cleanup authorized. Its original creation op is synth-correct-v1-create; recover
that exact receipt for future separately authorized work, never name/primary.
Codex made no installed calls. Fix saved AccountCreate example: starting_cash is
not an input, zero is automatic; Hermes omitted it and verified returned zero.
Next source audit in DEPENDENT_HISTORY_AUDIT.md: naive suffix replay can reorder
FIFO (holding creation/id) and historical reduction (recorded date/creation/id);
accounting has date/creation with input-order ties. Immutable effects key original
transaction IDs. Ordering provenance + active/effect identity contract must precede
bounded read-only planning and any separately consented dependent writer. No replay
implementation/scope/schema/authority added. Dependent-history remains v4, not a
silent v5 deferral or full-management/release completion. Broader research/import/
export/funds and deferred Journal CSV installed acceptance remain separate.

- [x] Record maintainer/Hermes installed captured-frontier acceptance and final
      fifth-fixture state; repair creation input example, no installed calls.
- [x] Audit current FIFO/accounting/history ordering and immutable effect identity;
      keep unsafe dependent replay disabled, no ordinary grant expansion.
Validation: documentation-only; corrected creation example validates against the
actual AccountCreate model, linked v4 paths and diff checks pass. FIFO/accounting/
history ordering claims checked against current services. No application behavior,
provider, installed account, scope or schema was changed by this PR.

- [ ] Settle ordering/effect identity representation and bounded read-only planner
      acceptance before any dependent-history correction writer/authority.
- [ ] Complete remaining broader v4 management/research/import/export/fund scope;
      Journal CSV installed testing remains separately deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-29, after #420 merged): separately consented MCP correction.
New portfolio:operations:correct + connection/account/ledger reads; amend and
original amendment recovery also require operations:write. Four curated tools,
closed complete replacement/null currency schemas, immutable outcome1 + common
updated receipt. Action-bound callbacks prevent void-policy amendment/adoption of
private outcomes. Rechecks after conversion bind exact requested source/operation,
current original authority/account selection, stored receipt and immutable audit/
original-replacement effect headers. No raw capture/private source narratives.
Common callback guard permits savepoint release but blocks root Session/root-
transaction/connection commits; blocked connection attempts roll back DBAPI state.
Registry/decision25, UI destructive financial consent with both parent-clearing,
new capability flags and actual SDK discovery parity. No new env/dependency/
migration; existing0042/0043 required. Add host scope, renew owner OAuth, refresh
actual worker schemas before installed acceptance. Fully remote safe protocol in
CORRECTION_ACCEPTANCE.md creates/pins exactly one NEW zero-opening fixture; never
manual UUID/UI patch or an old fixture substitute. Codex performed no installed
writes. Existing four fixtures unchanged, no cleanup/reuse authorized. Pending:
installed correction acceptance, dependent-history v4 gap and broader research/
import/funds; Journal CSV installed test remains deferred.

- [x] Separate correction consent/tools/common mutation receipts, immutable action
      recovery, complete schemas, original target/effect and live delivery guards.
- [x] Savepoint/root-commit callback regression coverage and scope25/consent parity.
Validation:80 OAuth checks including33 actual SDK profiles pass; final two correction
profiles rechecked after callback/result binding.273 related Portfolio checks,47
Journal lifecycle/import checks and60 final correction/common-receipt checks pass
(overlap).29 consent units, production build and two isolated Chrome desktop/mobile
consent flows pass; mobile screenshot inspected. API/surface/mock/compile/diff/link
guards pass. New cases join migrated guarded PostgreSQL CI; local PG not run and
its guard not bypassed. All tests use disposable fixtures, not installed accounts.

- [ ] PR CI on migrated guarded PostgreSQL (local PG not run; guard not bypassed).
- [ ] Installed fully remote authorized NEW synthetic acceptance after host scope,
      owner OAuth and actual worker schema refresh; see CORRECTION_ACCEPTANCE.md.
- [ ] Resolve dependent-history coverage before claiming full v4 Portfolio
      management; broader research/import/funds and deferred Journal CSV separate.

Earlier checkboxes below are historical.

Current slice (2026-12-29, after #419 merged): internal guarded correction domain.
Shared review/correct/original-lookup, additive0043 retained owner-bound outcomes,
explicit intent/reason/effect1/live guard and complete closed replacement. Guard
binds complete native post-state, exact capture and bounded current settings/origin
including recovery. Plan verifies captured pre-state before writing; savepoint
removes original active row/restores exact touched preimages by ID, then optional
shared record under new server UUID with complete own capture. No inverse trade,
source replay, logical-void projection, settings/origin reset or defaulted preimage.
Original capture/receipts survive, exact replay and recovery never restore again;
changed identity/stale source/foreign reuse conflicts. Owned changed-source chunks
invalidated, independent Notes/Journal/saved memos/references untouched, no retarget.
Outcome1 common-compatible result_code updated + action void/amend, manifest UUID
separate from account/source/replacement; no committed/index-readiness claim.
No public route/tool/scope/env/OAuth/discovery change or installed test/write here.
Four existing synthetic fixtures untouched; no cleanup/reuse authorized. Next:
independent MCP correction authority/tools/receipt+delivery guards and fully remote
authorized synthetic acceptance. Dependent-history remains an explicit v4 gap;
Journal CSV installed acceptance stays deferred.

- [x] Guarded shared frontier void/amend, additive retained outcome, exact source
      restoration, complete replacement capture, savepoint/outer rollback,
      settings/origin guard, replay/recovery and unchanged original references.
Validation:273 related Portfolio checks pass, followed by107 final correction/
capture/migration checks (overlap). Includes original actual-MCP receipt replay,
all six operations, exact merged/multi-lot restore, origin/settings guards,
failed amendment/outer receipt rollback, references, bounds and concurrency with
record/deletion. Compile/API/surface/mock/diff guards pass. New cases join migrated
guarded PostgreSQL CI; local PG not run and guard not bypassed. No UI change.

- [ ] PR CI on migrated guarded PostgreSQL; local PG not run, no guard bypass.
- [ ] Independent MCP correction consent/tools/common receipts/delivery guards,
      actual SDK parity and fully remote authorized NEW synthetic acceptance.
- [ ] Resolve dependent-history correction coverage before claiming full v4
      Portfolio management. Broader research/import/funds and Journal CSV separate.

Earlier checkboxes below are historical.

Current slice (2026-12-29, after #418 merged): implement the shared private
operation-effect capture prerequisite in PORTFOLIO_CORRECTIONS.md. Additive0042
retains owner-bound exact new transaction and touched holding before/after images,
actual sale allocations and complete native-source guards. Frozen caps100 holdings,
500 ledger rows,250000 source characters before bodies,1MiB canonical source/effect,
50000 JSON values/depth32. Known invalid/oversized source becomes explicit unavailable
without blocking existing recording; unexpected storage failures roll back together.
Owner-before-account lock ordering, exact retries preserve original evidence;
retained identities cannot recreate removed source rows. No backfill, public JSON,
settings/origin edits, tool/scope/env/OAuth/discovery change or live fixture mutation.
Four existing synthetic fixtures remain untouched; no cleanup/reuse authorized.
Next: guarded shared void/amend plus retained outcomes, then separate MCP authority
and fully remote authorized synthetic acceptance. Dependent-history correction
remains an explicit v4 gap; Journal CSV installed testing stays deferred.

- [x] Shared bounded immutable effect capture, additive0042, all six event shapes,
      exact native pre-state reconstruction, merges/allocations, source guards,
      null/zero/fees, rollback/retry/owner isolation and retained deletion audit.
Validation:140 focused capture/migration/REST/MCP/repair cases,101 broader HTTP/
account/report/deletion checks (overlap),76 OAuth checks including31 actual SDK
profiles, compile/API/surface/mock/diff checks pass. SQLite HTTP fixture now uses
a disposable file with independent connections; raw assertions use that same
session factory. Migrated PostgreSQL cases added to CI; local PG not run/no bypass.

- [ ] PR CI on migrated guarded PostgreSQL (local PG not run; guard not bypassed).
- [ ] Guarded shared correction writer/outcomes, independent MCP authority and
      fully remote authorized synthetic acceptance. No installed test for capture.

Earlier checkboxes below are historical.

Current slice (2026-12-28): #417 fully remote installed acceptance complete.

- [x] Observed all-owned creation/capture/pinned receipt/replay, empty children,
      funded-base EUR settings2/replay, stale rejection/no receipt, fresh no-op,
      USD restore settings3 and original outcomes recovered. Initial selected-only
      preflight stopped before writes. Other accounts unchanged; four current
      synthetic fixtures remain, no further mutation/reuse/cleanup authorized.
- [x] Audit next financial correction prerequisite in PORTFOLIO_CORRECTIONS.md:
      current receipts lack complete lot beforeimages/allocations. Design bounded
      immutable shared effects before guarded void/amend, with original audit,
      live guards, exact restoration, source/reference/index and recovery rules.
      No new route/tool/scope/migration or installed financial write.
- [ ] Implement shared effect-capture prerequisite with frozen additive storage,
      all six event shapes/merges/multi-lot/null/fees/rollback/retry/source bounds;
      then shared correction domain, independent MCP authority and fully remote
      synthetic acceptance. Dependent-history coverage stays an explicit v4 gap,
      not silently deferred as v5 provider audit. Broader research/import/funds
      and Journal CSV installed acceptance remain separate.

Earlier checkboxes below are historical.

- [x] #417 CI: fix mobile Journal equity/day tooltip overflow using plot width,
      wrapped content and stable placement. Existing layout test now checks settled
      hover positions and full tooltip/page bounds; baseline failed,5 Chrome cases,
      TypeScript and gap unit pass. Existing MCP installed acceptance stays pending.

Current slice (2026-12-28): remove manual Portfolio fixture setup from MCP testing.

- [x] New portfolio_create_funded, explicit positive opening/currency/capture,
      separate portfolio:accounts:funded:create consent + account/connection reads
      and all-owned new creation. Old grants/zero-only create unchanged. Flat args,
      common receipt/audit/rollback, exact replay and guarded original recovery.
- [x] Registry24/consent/SDK parity, financial capability, original scope/owner/
      selection/stored receipt/request delivery guards. Shared create only; no
      native rows, cash event, providers/models/FX/indexing or new migration/env.
- [x] Fully remote copyable funded-base acceptance pins creation receipt UUID;
      no manual UI, pasted UUID, deposits or source patch. Actual SDK exercises
      create/read empty children/base change/replay/stale/no-op/restore/recovery.
- [ ] Installed acceptance after new scope enrollment, owner OAuth (all-owned) and
      actual worker discovery refresh. No installed fixture/source/cleanup action
      was performed. Existing three fixtures/Core are never fallback targets.
      See FUNDED_BASE_ACCEPTANCE.md. Journal CSV remains deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-26): #415 merged; funded MCP workflow.

- [x] Independent portfolio:base:funded:write plus account/connection consent,
      public23 scope/schema parity and separate UI parent-clearing/financial flags.
- [x] Flat guarded funded review/set/original lookup through common mutation store;
      atomic receipts/audit, original origin/settings clocks, stale/no-op/replay,
      correction/deletion/foreign-context protection and strict delivery checks.
      No native money/source/provider/index changes; ordinary REST/zero grants stay.
- [ ] Installed acceptance after deployment, new scope/OAuth and actual worker
      discovery refresh. Requires separately authorized NEW positive-opening
      captured-origin fixture through supported UI; existing fixtures/Core cannot
      be reused. No fixture creation/patch/deletion or cleanup was performed.
      See FUNDED_BASE_SETTINGS.md; existing0041 only, no env/dependency change.
      General corrections/broader v4 and deferred Journal CSV remain separate.

Earlier checkboxes below are historical.

Current slice (2026-12-26): #414 installed read-only acceptance complete.

- [x] Recovered original units/evidence clock distinct from current settings;
      legacy assumed validated unit/date remain null, no source writes.
- [x] Shared guarded funded-base domain and retained original-origin audit;
      positive valid origin, revision/fingerprint/intent/reason, owner/account locks,
      no-op/replay, rollback and preservation of monetary/source/index fields.
      Additive audit-only0041, no public writer or existing grant expansion.
- [ ] Separately consented funded MCP review/set/original outcome, common mutation
      admission/receipts/delivery checks, actual SDK parity and independently
      authorized new captured positive-opening fixture per FUNDED_BASE_SETTINGS.md.
      No existing fixture/source/cleanup action authorized. Journal CSV deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-23): unit-safe account reads after #413 merged.

- [x] Shared bounded origin summary, validated original currency/date distinct from
      accounting base and raw starting_cash; unknown/assumed/neutral/invalid stays
      null, recovered clock separate. No FX/provider/financial/source/index writes.
- [x] MCP exact/primary details with bounded owner-bound scalar projection, no raw
      recovery narratives; list remains summary-only. REST list/detail + UI settings
      original-unit display, unchanged draft/saved base and precise conflict copy.
      Portfolio thesis/holdings export audit found no opening/base pair to relabel.
- [x] Local186 related backend,71 OAuth/28 actual SDK profiles,13 settings units,
      build/four Chrome checks; API/surface/mock/link/diff guards pass. New9 read
      cases added to guarded migrated PG CI; local PG not run/no bypass.
- [x] Invalid/nonfinite REST opening amount remains null, not zero or list-wide JSON
      failure; existing MCP invalid-account behavior unchanged.19 final focused
      REST/metadata checks pass; nullable UI type checked.
- [ ] PR CI and refreshed installed read-only account schema smoke. Existing0040,
      no new scopes/OAuth/env/migration. All ordinary funded edits remain blocked.
      Current three synthetic fixtures unchanged; no cleanup authorized.
- [ ] Explicit guarded shared funded-base settings/audit, independent remote
      authority/receipts and authorized new positive-opening fixture per contract.
      General corrections/broader v4 and deferred Journal CSV remain separate.

Earlier checkboxes below are historical.

Current slice (2026-12-23): #412 installed synthetic recovery accepted; funded-base
contract before implementation.

- [x] Pinned previously empty synthetic base fixture verified from original create
      receipt. Zero opening/empty ledger+holdings; EUR evidence1, original replay,
      stale guard/no receipt, fresh no-op clocks, USD evidence2 and original EUR
      receipt recovery. Settings remain3; no other account changed. Three fixtures
      remain; no further modification/cleanup authorized. No providers/indexing.
- [x] Define funded-base contract: unit-safe opening-cash account reads/labels first,
      then explicit guarded domain/origin-aware retained outcomes and independent
      consent. No scope/route/tool/migration enabled by this documentation slice.
- [ ] Implement narrative-free account/REST opening-origin unit projection using
      shared resolver, preserving strict account scope/bounds/no provider work.
      Ordinary funded writes remain blocked; refresh transport schemas on rollout.
- [ ] Guarded shared funded-base setting plus audit, separately consented remote
      review/set/recovery, actual SDK/guarded migrated PG checks and authorized new
      funded synthetic acceptance per docs/design/v4/FUNDED_BASE_SETTINGS.md.
      General corrections/broader v4 and deferred Journal CSV remain separate.

Earlier checkboxes below are historical.

Current slice (2026-12-23): read acceptance complete; remote cash recovery/receipts.

- [x] #411 installed read-only ready/evidence0/null recovered state accepted after
      OAuth; no schema/tool error, no private financial facts inferred or changed.
- [x] Independent cash-evidence WRITE plus both read parents,22-scope parity,
      new effective write/financial flags. Flat guarded facts, common mutation
      admission/receipt/audit/locks and shared domain; original before/after and
      no-op clocks, exact replay/correction/deletion recovery, scoped invalidation.
      Post-conversion request/context/receipt/evidence/current-authority rechecks.
- [x] Local132 related backend +final19 recovery checks (overlap),71 OAuth/28 actual
      SDK profiles plus final parent/full-profile checks,26 consent unit tests,
      build/two Chrome viewport checks. API/surface/mock/link/diff guards pass.
      New cases join existing guarded migrated PG CI; local PG not run/no bypass.
- [ ] PR CI and separately authorized installed success case. Existing0040 only;
      retain desired scopes/add portfolio:cash:evidence:write, renew OAuth and refresh
      actual schemas. No existing source/fixture manipulation authorized; use owner-
      supplied explicit evidence or a disposable legacy environment. No Core writes,
      capture clearing, synthetic cleanup or index generation performed.
- [ ] Funded-base authority/conflicts/receipts, general corrections and broader v4;
      Journal CSV installed acceptance remains deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-22): #410 merged/deployed; MCP opening-cash review reads.

- [x] Independent portfolio:cash:evidence + parent account read,21-scope enrollment/
      consent/discovery/SDK parity; no old grant expansion or financial writes.
      Bounded current private provenance with exact source/target/delivery guards;
      no history/raw manifest, providers, mutation or index generation.
- [x] Local89 backend +69 OAuth/27 actual SDK profiles;25 frontend consent tests,
      build/two Chrome desktop/mobile acceptance checks. API/surface/mock guards
      current; extra invalid-source delivery case checked. Existing guarded
      migrated PG CI includes new cases; local PG not run/no bypass.
- [ ] PR CI and installed read-only review: retain scopes/enroll cash evidence read,
      renew OAuth and refresh actual gateway discovery. Existing0040 only, no env
      change. Exact uniquely named Core account; no fixture creation/write/cleanup.
- [ ] Separately consented recovery writer/common receipt admission, original
      outcome recovery and post-commit delivery; then authorized disposable legacy
      acceptance. Funded-base/general corrections/broader v4 remain separate.

Earlier checkboxes below are historical.

Current slice (2026-12-21): shared legacy recovery implementation after #409.

- [x] Additive0040 retained outcomes/current pointer; no backfill/source relabel.
      Internal bounded owner review, source/revision guards, trusted actor, own
      transaction, atomic audit/pointer/index invalidation; separate evidence clock.
      Original replay/recovery after correction/deletion, no-op preserves history.
- [x] Shared resolver/accounting/report/history and bounded REST/MCP read schemas
      distinguish later recovered evidence, expose revision/recording time without
      private provenance/reason/actor. Invalid evidence withholds cash totals.
      Deletion review v2 covers recovered source; old unused reviews require refresh.
- [x] Local274 related backend checks, final37 recovery checks,67 OAuth/26 real SDK
      profiles and16 Home adapter checks; counts overlap. Generated API/surface/mock
      guards and Markdown links pass. Guarded migrated PG includes new cases;
      local PG not run/no bypass. No installed source/test fixture changed.
- [ ] PR CI. Apply0040 before new code, refresh MCP output schemas. No new public
      tools/scopes/OAuth/env or installed write test for internal domain slice.
      Current three synthetic accounts unchanged; no cleanup authorized.
- [ ] Independently consented remote recovery through common mutation admission/
      receipts, bounded discovery/schema/authority and post-commit delivery checks;
      then explicit disposable legacy fixture acceptance. Funded-base/general
      corrections/broader v4 remain separate; Journal CSV stays deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-21): #408 merged and installed read-only report accepted.

- [x] Observed explicit legacy-origin assumption/degradation, separate unavailable
      realized P&L, and other independently complete metrics. Structured JSON
      returned, no explicit validation flag/independent conformance claimed.
      No writes; three current synthetic accounts untouched.
- [x] Define audited legacy opening-cash recovery contract: separate later evidence,
      preserved creation capture, full-source/revision guards, atomic history/audit,
      deletion-review binding and original immutable outcomes, distinct recovered
      read status, no grant expansion or funded-base edit.
- [ ] Implement shared storage/domain/resolver/read-schema integration per
      docs/design/v4/OPENING_CASH_RECOVERY.md, then independently consented remote
      surface and disposable synthetic acceptance. No existing source patches or
      cleanup authorized. General corrections/broader v4 remain; Journal CSV deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-20): opening-cash origin valuation after #407 fixed.

- [x] Maintainer confirmed embedding mapping fixed. Separately authorized legacy
      Journal unit repair completed with shared writer/revision guards and protected
      content verification; only units/normal metadata changed, stale owned chunks
      invalidated, no reindex. No private details copied; no Portfolio patch.
- [x] Shared origin resolution/FX across account accounting/report/history and
      bounded MCP reporting. Captured amount consistency/unit/date validation;
      legacy numeric assumption explicit/degraded, neutral zero preserves unknown
      provenance, bad capture/rates withhold cash-dependent totals/partial curves.
      Matching initial capital units; request-local FX deduplication.
- [x] Local183 focused backend +67 OAuth (26 actual SDK profiles),15 Home adapter
      checks; existing guarded PG lane covers new MCP cases. Local PG not run/no
      guard bypass. API schema updated; funded-base write guard remains unchanged.
- [x] Full-CI reporting fixture failures: intended complete cases now explicitly
      capture their opening origin; UTC fixture captures the supplied timestamp.
      Separate uncaptured regression verifies legacy value/degradation. Runtime
      assumption handling and strict complete/stale-rate expectations preserved.
- [ ] PR CI and installed read-only report schema check. Refresh MCP discovery/
      actual gateway output schemas; no new OAuth scope/reauth/env/migration.
      Existing0039 must be applied. Current three synthetic fixtures untouched,
      no deletion authorized; older two remain deleted.
- [ ] Audited legacy-origin evidence recovery, complete funded-base authority/
      conflict/receipt semantics; general corrections and broader v4 management.
      Journal CSV installed acceptance stays deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-20): embedding Compose fix after #406 merged.

- [x] Forward LLM_EMBED_MODEL/BRAIN_EMBED_DIM/BRAIN_EMBED_FALLBACK with runtime
      defaults; document shared Fast endpoint/key, exact model ID, process-sticky
      optional fallback and reindex after model/backend changes.
- [x] Read-only synthetic probes confirmed endpoint availability and isolated
      container-default model mismatch; no private text or configuration/index
      writes. Compose render checks cover defaults/custom model/dimension/false
      and correct workspace forwarding, with no credential output.
- [ ] PR CI/deploy. Recreate backend to apply environment; index migration after
      embedding model/backend changes is an explicit maintainer operation.
      No live recreation, .env edit, reindex or financial action performed.
- [ ] Resume origin validation/consumer/legacy-recovery/funded-base contracts;
      #406 is merged (migration0039), no new installed MCP test was required.
      Three current synthetic fixtures remain, no cleanup authorized; older two
      deleted. Journal CSV installed acceptance stays deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-20): #405 accepted; capture opening-cash origins next.

- [x] Installed synthetic base review/change/replay/recovery/stale/no-op/restore;
      original rev2 outcome retained against current USD rev3. Empty source and
      opening0 preserved, index not requested/checked. Refreshed client catalog
      worked; raw tools/list unavailable. New empty base fixture and two populated
      repair fixtures remain, no cleanup authorized. Older two stay deleted.
- [x] Additive0039 nullable internal opening amount/unit/creation timestamp, no
      backfill/defaults/financial rewrite. Shared account creation captures once
      atomically; supported settings/replay preserve, public inputs cannot set it.
      No new API/MCP/scopes/env or valuation change; funded edits still blocked.
- [x] Local162 shared/REST/repair/migration/accounting/reporting/history tests.
      Full67 OAuth checks (26 actual SDK profiles) and API/surface/mock guards pass.
      Isolate the HTTP contracts' SQLite route/auth/direct reads from prior test
      initialization; no PostgreSQL DDL or test-guard bypass. New7 account/deletion
      cases join existing guarded migrated PG CI; local PG not run.
- [ ] PR CI. Apply0039 before code selecting new account columns; no new OAuth or
      installed MCP test is required for this internal capture prerequisite.
- [ ] Validate origins/amount consistency, distinguish unknown legacy sources,
      integrate reporting/history/legacy consumers and audited evidence recovery
      before separately consented funded-base edits. General corrections/broader
      Portfolio and other v4 remain. Journal CSV installed testing stays deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-20): zero-opening MCP base settings after #404 merged.

- [x] Independent portfolio:base:write + account-read consent, bounded review,
      required reviewed settings revision/base/reason and durable original outcome.
      Only finite zero recorded opening cash; no native money/quantity/fee relabel,
      FX/providers/models/funding. Metadata grants remain closed to this action.
- [x] Additive audit-only0038; atomic source/revision/manifest/audit/receipt and
      original before/after base/settings revisions retained after deletion.
      Original manifest target/account identity separate; settings result clock.
- [x] Local110 backend +67 OAuth (26 real SDK profiles),24 consent tests/build/two
      browser checks. New24 cases added to existing guarded migrated PG CI;
      local PG not run/no bypass. API/surface/mock guards current.
- [x] PR PostgreSQL consent-test ordering failure: same-timestamp grants need not
      return newest first. Force older-first locally and select the new grant via
      the exact redeemed consent code's principal ID; verify old scopes unchanged.
      No production ordering/permissions change or PostgreSQL guard bypass.
- [ ] PR CI and separately authorized installed synthetic acceptance. Apply0038,
      retain desired scopes/add portfolio:base:write with account reading, renew
      OAuth and refresh actual worker schemas. No new env. Both prior populated
      synthetic repair accounts remain, no deletion authorized; older two gone.
- [ ] Funded-base original opening-cash denomination/boundary across reporting/
      history/legacy consumers; general corrections, broader Portfolio/research
      and other v4 work. Journal CSV installed testing stays deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-17): #403 accepted; opening-cash denomination prerequisite.

- [x] Installed synthetic currency repair acceptance: independent unit fields,
      replay/recovery, stale guard/no receipt, no-op, unchanged numbers/quantity/
      event count/settings. Index not requested/checked. Both new currency and
      prior opening test accounts remain populated, no deletion authorized.
      Older two accounts stay deleted. No private IDs/operation IDs copied here.
- [x] Shared locked base-setting guard before any patch field: nonzero/invalid
      opening cash rejects409; finite-zero edits and same-unit metadata stay.
      No conversion, source rewrite, migration or expanded MCP permission.
- [x] Browser explains denomination conflicts, retains draft, allows restoring
      the original base without pretending this is a stale settings revision.
- [x] Local195 management/repair/accounting/reporting/history checks, all-scopes
      actual SDK flow,9 UI tests/build/two settings browser cases and API/surface/
      production-mock guards pass.
- [ ] PR CI. Account tests run in existing guarded migrated PG lane; local PG
      not run, no bypass. No new installed MCP test is required for this shared
      prerequisite; no tools or scopes changed.
- [ ] Remote zero-opening base setting with separate financial authority and
      durable outcome recovery; funded base setting with independent original
      opening-cash denomination/history semantics. Then general corrections and
      broader v4 management. Journal CSV installed test remains deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-16): MCP reviewed recorded-currency repairs after #402.

- [x] Separate portfolio:currency:write/account-read authority, three bounded
      review/repair/recovery tools, required source guards and explicit units/reason.
      Independent fee units, immutable original audit, no-op/replay preservation,
      conflict/rollback/concurrency and delivery binding checks. No FX or paired
      ledger/lot correction; openings use their dedicated evidence repair path.
- [x] Additive audit-only0037, original manifests retained through source/account
      deletion and binary rollback. Public19 scopes/Decision/SDK/browser parity.
- [x] Local148 surrounding backend +64 OAuth (25 real SDK profiles),23 consent
      tests/build/two browser checks. New currency cases in guarded migrated PG
      CI; local PG not run/no bypass. Generated API reference current.
- [ ] PR CI and separately authorized installed synthetic non-opening acceptance.
      Apply0037; retain desired scopes/add currency write, renew OAuth and refresh
      actual gateway discovery. Previous opening-repair test account remains,
      no deletion authorized and not a substitute target. Older two stay deleted.
- [ ] Base-currency/opening-cash denomination, general corrections and broader v4.
      Journal CSV installed test stays deferred. See CURRENCY_REPAIRS.md.

Earlier checkboxes below are historical.

Current slice (2026-12-16): currency source-guard prerequisite.

- [x] #401 observed synthetic read/repair acceptance: unknown to known basis,
      history, exact replay, stale conflict/no receipt, unchanged quantity and one
      original event. New test account remains, no deletion authorized; older two
      accounts gone. No private IDs/times copied, no index-readiness claim.
- [x] Shared currency writers accept optional expected full-source fingerprints
      checked after parent lock/child refresh. Canonical bounded current-row guard,
      not revision/permission/history/receipt. Existing REST behavior unchanged.
- [x] Local43 guard/domain/currency +99 surrounding tests pass; API reference current.
      15 new guarded PG cases; local PG not run, no bypass. No migration/new scopes.
- [ ] PR CI; next MCP currency repair needs bounded review, required guards, separate
      authority, strict units/reasons/audit and durable original-outcome recovery.
- [ ] Denomination/general corrections/remaining v4. Journal CSV test deferred.

Earlier checkboxes below are historical.

Current slice (2026-12-16): guarded opening-evidence repairs.

- [x] #400 merged; read scope/discovery confirmed, no permitted opening source.
      Available-source installed evidence read remains unexercised.
- [x] Independent repair scope/both read parents; strict evidence revision and
      inputs; shared atomic source/lot/audit/index/context/receipt, original outcome
      recovery after deletion. Metadata-only0036, no financial row rewrite.
- [x] Local139 surrounding backend +61 OAuth checks (24 SDK profiles),22 consent
      tests/build/two browser checks and migration/API/surface/mock guards.
      Repair cases join guarded PG CI; local PG not run/no bypass.
- [ ] PR CI and separately authorized synthetic read/repair installed acceptance.
      Apply0036, keep desired scopes/add portfolio:evidence:write with evidence /
      account reads, re-OAuth/worker refresh. No real-account or deleted-ID fallback.
- [ ] Remaining currency repair/denomination/general correction/other v4 work.
      Journal CSV installed test deferred; both previous test accounts are deleted.

Earlier checkboxes below are historical.

Current slice (2026-12-15, after #399 merged): bounded MCP opening evidence next.

- [x] **Previously populated synthetic account cleanup.** Maintainer/Hermes
      acceptance: original UUID/metadata/six receipts/two holdings verified,
      unexpired source review, one committed delete, receipt recovery and final
      not_found. Independent research/receipts retained; no other write target.
      Indexing not requested/checked; no live Codex financial call. Both previous
      synthetic Portfolio accounts are gone; do not recreate or rerun cleanup.
- [x] **Opening-evidence reading.** portfolio_opening_evidence_get under separate
      portfolio:evidence + account reading/target consent. Public 17-scope OAuth /
      Decision/browser/SDK parity. Shared projection, single bounded SQL JSON read,
      current evidence + five prior states, explicit truncation/units/dates/revision,
      no raw source JSON/hashes/notes. Recheck source type/binding and live authority
      after conversion. No write scope, financial change, provider/model or index.
- [x] **Local validation.** 174 surrounding backend and 59 OAuth checks including 23
      real SDK profiles; 21 consent unit tests/build/desktop-mobile smoke. 17 new
      evidence cases added to guarded migrated PG CI; local PG not run, no bypass.
- [ ] **PR CI / installed evidence acceptance.** No env/migration/dependency change.
      Retain desired client scopes, add portfolio:evidence, re-OAuth for intended
      accounts and refresh actual worker discovery. Read existing source only;
      do not keep/recreate the cleanup target to manufacture an available case.
- [ ] **Remaining v4.** Remote evidence/currency repair writes with strict inputs,
      separate authority and durable recovery/conflict rules; base-currency/opening
      cash denomination, general corrections and broader management/research /
      remote gates. Journal CSV installed test remains explicitly deferred.

Earlier implementation snapshots and checkboxes below are historical.

Current slice (2026-12-15, after #398): operation test accepted; shared repairs next.

- [x] **Installed operation observed-case acceptance.** Six synthetic event kinds,
      explicit-null unknown opening, exact buy replay without duplication, complete
      ledger/holding pagination and unchanged recorded opening cash. Gateway restart
      replaced stale cached schemas. Account left populated; no deletion authorized,
      no existing real-account write, no private IDs/times copied. Do not rerun.
- [x] **Shared repair prerequisite.** Extract existing REST opening evidence/read/
      repair and legacy holding/transaction currency rules to a flush-only owned
      service. Preserve route schemas, repair identity/hash/revision/history, mixed
      lots and fully sold behavior. Refresh preloaded children under parent lock;
      atomic scoped derived cleanup, exact retry/no-op preservation, caller rollback.
      No new MCP tool/scope/migration/env or live financial action.
- [x] **Local checks.** 187 targeted shared-service/REST/MCP tests, current generated
      API reference, surface inventory and production-mock guards; two real SDK
      profiles (all scopes / operation-only) pass. 20 new service
      cases added to guarded migrated PostgreSQL CI; local PG not run, no bypass.
- [x] **Fixed-clock layout fixtures.** Reproduced Home/Quant and Security Hub
      sign-out from host-date tokens versus historical browser clocks overflowing
      refresh timers. Audited ten clock-using suites; all eight historical-clock
      suites now share fixtures/session.ts. All 37 cases pass across Brain,
      comparison, Home/history, News, Notes/Journal, Security Hub and Workstation,
      including native zoom. UI assertions/timeouts retained; unexpected-refresh
      guards in Home/history/Security. Two host-relative clock suites unaffected.
- [ ] **PR CI / next remote repair contract.** Bounded opening-evidence projections,
      strict inputs, independent authority and durable outcome/recovery. Legacy
      currency patch routes still lack revision/receipt guarantees; define them
      before remote writes. Base-currency/opening-cash denomination, general
      corrections and other v4 workflows remain. Journal CSV testing deferred.

Earlier implementation snapshots and checkboxes below are historical.

Current slice (2026-12-15): #397 merged; operation acceptance partially exercised.

- [x] **Observed installed operation writes.** Five synthetic events committed:
      deposit, buy, sell, dividend, withdrawal. Unknown opening blocked at client
      currency-enum validation; no substitute economic inputs or new IDs authorized.
- [x] **Nullable operation-unit compatibility.** Explicit null in currency, fee-unit
      and opening contribution-unit enums survives client nullable-union stripping.
      Missing opening fields and invalid units still reject. 32 operation tests and
      57 OAuth tests pass, including 22 SDK profiles, unknown-opening persistence /
      exact replay and discovered schemas. Installed normalizer probe passes.
- [ ] **Fix PR CI / installed operation completion.** Deploy fix and refresh actual
      worker tool discovery; no env/scope/migration change. Preserve pinned synthetic
      account + all original payloads/IDs, reconcile original opening operation,
      record only if missing, then original buy replay and six-event/two-holding
      readback. Do not rerun account creation or the five committed events. No
      deletion authorized; leave the account for inspection. Journal CSV deferred.

Earlier implementation snapshots and checkboxes below are historical.

Current slice (2026-12-14): #396 merged; synthetic deletion acceptance recorded.

- [x] **Installed deletion observed-case acceptance.** Pinned synthetic-only empty
      account review/delete/replay/recovery/not_found, no other write target. No
      private IDs/values/times copied. Other deletion variants remain automated.
- [x] **Shared recorded operations and durable recovery.** portfolio_operation_record/
      get under independent portfolio:operations:write + account read, selected/all
      target scope and original transaction/account delivery checks. Six typed cash/
      trade/non-cash events, native amount/quantity/fee units, explicit unknown basis.
      Extracted shared flush-only REST/MCP domain, parent-locked lot rules, atomic
      source/immutable manifest/receipt/audit/owned derived cleanup. No repeated
      effects on replay/source deletion; manifest version1 NOT a ledger clock.
      financial_writes true (recording), not broker execution, real transfers,
      verified buying power or correction. No providers/FX/models/index generation.
      Additive metadata-only0035_portfolio_op_manifests, no financial row rewrite.
- [x] **Local checks.** Backend2564 pass/7 PG skips, coverage80.77%;22 real SDK
      profiles + isolated legacy scripting timeout pass. Frontend1371/build,
      desktop/mobile consent, API/surface/mock guards and33 operation/migration
      checks pass. Actual migrated disposable PostgreSQL validates previous-head
      preservation, concurrent retry/competing sale/shared native rules and durable
      deleted-source recovery; no guard bypass. Unshipped Alembic label shortened
      to fit32 chars; actual upgrade repeated successfully, no column widening.
- [ ] **Operation PR CI / installed acceptance.** Apply0035, retain desired client
      scopes/add operation write, refresh owner target consent + actual worker
      discovery. No env/dependency change. Prompt in PORTFOLIO_OPERATIONS.md uses
      ONE NEW synthetic account and six supplied events, leaves it for inspection;
      no real/primary/reused account fallback or real execution is authorized.
- [ ] **Remaining v4.** Currency/opening/evidence repair, financial corrections,
      research management/import/export/separate funds, broader saved research/
      synthesis and remote/admission/lifecycle/index-freshness gates. Journal CSV
      installed test remains explicitly deferred; legacy providers/runtime/methods
      retain v5 repair scope.

Earlier implementation snapshots and checkboxes below are historical.

Current slice (2026-12-11): #395 merged; metadata synthetic-flow acceptance recorded.

- [x] **Installed metadata acceptance.** Synthetic create/replay/readback, guarded
      edit/replay, stale conflict without auto-fix, original receipt recovery and
      not-requested/not-checked indexing. Only synthetic writes targeted; it remains
      for authorized cleanup. No private existing-account values/IDs copied.
- [x] **Reviewed account deletion.** Independent portfolio:accounts:delete + read,
      separate from metadata editing, selected/all-owned targets. financial_writes
      true reflects record removal only; no funding/trading. Persisted10-min one-use
      full-source review guards bounded account/holdings/ledger content, not merely
      metadata revision/membership. Owner/target/expiry/content checked under shared
      parent/child locks; consumption/cascade/derived cleanup/original receipt atomic.
      Independent Notes/Journal/saved evidence/receipts retained. Exact replay survives
      expiry/source deletion; recovery/delivery require ORIGINAL action authority.
      Additive metadata-only migration0034; no financial rewrite/env/dependency.
- [x] **Local checks.** Backend2531 pass/7 PG skips, coverage80.77%;21 real SDK
      profiles + isolated legacy scripting timeout pass. Frontend1370/build,
      desktop/mobile consent and API/surface/mock guards pass. Focused deletion/
      migration tests include extra expiry-after-wait and delivery invalidation.
      Actual disposable migrated PostgreSQL proves prior financial data unchanged,
      both writer/delete race orders, cascade/consumption and expiry-safe receipt
      replay; no PG pytest guard bypass or live DB action.
- [ ] **Deletion PR CI / installed acceptance.** Apply0034, keep desired enrollment
      scopes/add deletion, refresh owner target/destructive consent and actual worker
      discovery. PORTFOLIO_DELETION.md prompt permits ONLY the previous synthetic
      account if expected test metadata/zero cash/zero children remain; else stop.
- [ ] **Remaining v4.** Currency/opening-cash denomination, financial-operation
      receipts/corrections, evidence/research/import/export/separate funds, broader
      saved research/synthesis and remote/admission/lifecycle gates. Concurrent index
      freshness and general cleanup remain work. Journal CSV installed testing
      explicitly deferred; legacy provider/runtime/method repairs remain v5.

Earlier implementation snapshots and checkboxes below are historical.

Current slice (2026-12-10): #394 merged; reporting observed-case acceptance recorded.

- [x] **Installed report acceptance.** One-account USD attempt partial from realized
      basis gaps only, other metric coverage retained, quotes/dated FX and time/
      known-component caveats preserved, no narratives/raw JSON/generated answers
      or source changes. No private data copied; other cases remain automated.
- [x] **Account metadata writes + original receipts.** portfolio_create/update/
      account_operation_get, separate portfolio:accounts:write + account read,
      parent dependency and shared explicit account consent. NEW create requires
      all-owned and always zero opening cash; selected-only cannot expand itself.
      Metadata-only update needs reviewed settings revision. No funding, currency
      edits, trades or deletion; financial_writes false. Shared REST domain/fixed
      receipt policies, atomic invalidation, retry/conflict/rotation/deleted-source
      recovery and post-conversion account-target authority. No providers/indexing
      requests; index state explicitly not_checked. See PORTFOLIO_ACCOUNT_WRITES.md.
- [x] **Local checks.** Backend2508 pass/7 PG skips, coverage80.62%;20 real SDK
      profiles + isolated legacy scripting timeout pass. Frontend1369/build,
      desktop/mobile consent, API/surface/mock guards pass.14 account contracts
      include rollback, source/permission/delivery changes and concurrency. Actual
      migrated disposable PostgreSQL validates replay/race/revision/native settings,
      scoped JSON index cleanup and deleted-source recovery; no guard bypass.
- [ ] **Account metadata PR CI / installed acceptance.** Keep desired client scopes,
      add portfolio:accounts:write and refresh owner consent/account choice plus
      actual worker discovery. No env/dependency/migration. Prompt authorizes one
      synthetic zero-cash account only and leaves it for manual review/removal.
- [ ] **Remaining v4.** Currency/opening-cash denomination, child-content/destructive
      deletion, financial-operation receipts/corrections, evidence/research/import/
      export/separate funds, broader saved research/synthesis and remote/admission/
      lifecycle gates. Journal CSV installed testing remains explicitly deferred.
      Provider/test-runtime/retained-method repairs remain v5.

Earlier implementation snapshots and checkboxes below are historical.

Current slice (2026-12-10): #393 merged; ledger observed-case acceptance recorded.

- [x] **Installed ledger acceptance.** All-owned two-page buy/sell summaries with
      continuation still present; exact-buy detail, independent amount/fee unit
      states, zero fees/empty rationale/no truncation and read-only flags. No private
      data copied; other event/narrative/failure/exhaustion variants remain automated.
- [x] **Current report read slice.** portfolio_report for one exact permitted
      account + explicit reporting currency under independent portfolio:report and
      parent account reading. Same shared dated-FX reporting engine, metric
      completeness/known components, FX/quote caveats, bounded SQL/provider/output,
      safe errors and delivery-time authority/source-membership fingerprint.
      No content revision/snapshot/receipt, narratives/raw JSON/models or writes.
      Public13-scope registry/consent/SDK parity. See PORTFOLIO_REPORTS.md.
- [x] **Local verification.** Offline backend2490 pass/7 guarded PG skips, coverage
      80.58%;19 actual SDK profiles + isolated legacy scripting timeout pass.
      Frontend1368/build, desktop/mobile consent and API/surface/mock guards pass.
      All21 reporting contracts pass. Standalone migrated disposable PostgreSQL
      validates JSON leaf/native fee FX, shared metrics, no narratives and source
      membership delivery. No guard bypass.
- [ ] **Report PR CI and installed acceptance.** Keep desired client scopes, add
      portfolio:report, refresh OAuth approval/account selection and actual worker
      discovery; no env/dependency/migration change. Prompt in PORTFOLIO_REPORTS.md.
- [ ] **Remaining v4.** Safe financial mutations/receipts/recovery, base-currency
      denomination/content-aware deletion, operation/correction/evidence/research/
      import/export/separate funds, broader saved research/synthesis and remote/
      admission/lifecycle gates. Multi-account/history/detail report expansion
      remains work. Journal CSV installed test explicitly deferred; legacy test-
      runtime/provider and retained-method repairs remain v5.

Earlier implementation snapshots and checkboxes below are historical.

Current slice (2026-12-10): #392 merged; holdings tested-case acceptance recorded
and bounded ledger/transaction reads implemented. See LEDGER_READS.md.

- [x] **Installed holdings observed-case acceptance.** All-owned account, two
      successive one-row pages with more still available, exact-lot detail with
      populated cost/currency and empty notes, correct caveats/read-only flags.
      No private values copied. Unknown/zero cost, nonempty/truncated notes, full
      exhaustion and failure/restricted cases remain automated coverage.
- [x] **Ledger source reads with separate consent.** portfolio_transactions/get,
      portfolio:ledger + parent account read (not holdings), shared selected/all
      account choice, public registry/12-scope direct auth parity and UI dependency.
      SQL text bounds/live UUID pages, explicit per-event price meanings and
      independent recorded native fee units; detail rationale only. No operation
      JSON, totals/balances/returns, source completeness or durable receipt claim.
      Named source-delivery policies recheck current owner/account binding for
      holdings and transactions; no financial writes or content-version guarantee.
- [x] **Local checks.** Backend2471 pass/7 PG skips/19 isolated, coverage80.62%;
      18 real SDK profiles + standalone scripting timeout pass;1367 frontend/build,
      desktop/mobile consent and API/surface/mock guards pass. Actual disposable
      migrated PG checks event meanings/null versus zero/independent units/Unicode
      bounds/JSON exclusion/paging and both source-binding policies; no PG guard bypass.
- [ ] **Ledger PR CI / installed acceptance.** Keep desired client ceiling scopes,
      add portfolio:ledger with portfolio:read, reconnect/approve accounts and
      refresh actual worker discovery. No env edit. Use LEDGER_READS.md's prompt;
      don't publish private IDs/values/rationale. Holdings acceptance is distinct.
- [ ] **Remaining v4 Portfolio/research/ops gates.** Reporting/accounting evidence
      under explicit authority, receipts/recovery, safe currency/denomination and
      content-aware deletion, operation/correction/research/evidence/import/export/
      separate funds and broader saved research/synthesis/remote/capacity controls.
      Journal CSV installed testing remains explicitly deferred; legacy test-
      runtime/provider isolation follow-ups remain v5, no new crypto retest claim.

Earlier implementation snapshots and their checkboxes below are historical.

Current fix (2026-12-09): #391 merged; OAuth explicit-scope regression reproduced
and fixed. See HOLDINGS_READS.md and CONNECTION.md.

- [x] **OAuth scope registry parity.** Share public scopes between Authlib,
      discovery, CLI enrollment and store support; direct explicit Portfolio
      initial requests formerly failed400 invalid_scope despite SDK/browser-add
      coverage. Preserve client ceilings, owner consent and parent/target guards;
      internal research:read stays storage-only. Fixed-code auth rejection logging
      preserves query/state/credential redaction.
- [x] **Focused checks.**97 OAuth/store/account/holding checks and17 real SDK
      profiles pass. Explicit account/holdings/all11 URL scopes reach consent and
      token exchange; unknown/unregistered/missing-parent scopes reject without
      new grants. Registry versus advertised/decision schema parity is guarded.
- [x] **Current fix local verification.** Offline backend2459 pass/7 PG skips/18
      isolated, coverage80.45%;17 SDK cases plus standalone scripting timeout and
      API/surface/mock guards pass. Frontend and database shapes unchanged.
- [ ] **Hotfix PR CI / installed retest.** No new environment/migration/dependency/
      client changes; no installed holdings
      sign-off inferred. For explicit requests require connection:read portfolio:read
      portfolio:holdings. Affected-host workaround: request connection:read only,
      then approve both permissions/accounts in browser, preserving host ceiling.
- [ ] **Remaining v4 gates unchanged.** Installed holdings acceptance pending;
      Journal CSV explicitly deferred, prior account-read acceptance remains
      distinct. Ledger/reporting reads, full management/corrections/receipts and
      broader research/operations/remote gates remain work.

Earlier implementation snapshots and their checkboxes below are historical.

Current slice (2026-12-09): #390 merged. Recorded holdings reads implemented;
see `docs/design/v4/HOLDINGS_READS.md`.

- [x] **Holdings/lot reads with separate authority.** portfolio_holdings/get,
      additional portfolio:holdings + parent portfolio:read, shared account selection,
      old-grant isolation and dependency UI/backend. Bounded joined SQL, stable UUID
      paging/anchors, unknown cost versus zero, stored lot notes with truncation.
      No ledger valuation/providers/models/embeddings/DDL/source writes or content
      clock. Delivery validates actual current lot/account binding as well as grant/
      owner, withholding moved/deleted or no-longer-permitted private source rows.
- [x] **Local checks.** Offline backend2452 pass/7 PG skips/18 isolated cases,
      coverage80.43%;17 real SDK profiles and standalone scripting timeout pass;
      frontend1366/build and desktop/mobile consent tests pass. Actual disposable
      migrated PostgreSQL projections/paging/Unicode truncation/null-vs-zero and
      moved-source denial pass, without bypassing pytest PG guard.
- [ ] **Holdings PR CI and installed acceptance.** Preserve desired client ceiling
      scopes, add portfolio:holdings (requires portfolio:read), reconnect/approve
      accounts and refresh worker discovery. No env edit. Use HOLDINGS_READS.md's
      read-only prompt; no private values/narratives/IDs in public documentation.
      Prior installed account-settings acceptance is not holdings acceptance.
- [ ] **Next Portfolio v4 work.** Bounded ledger/transaction and reporting evidence
      under additional authority; safe denomination/currency change, receipts,
      content-aware destructive deletion and full operation/correction/research/
      evidence/import/export/separate-fund contracts remain. No current financial
      MCP writes. Broader private/saved research/synthesis and ops/remote gates remain.
- [ ] **Earlier deferrals stay open.** Installed Journal CSV explicitly deferred;
      no new installed crypto retest claimed. Legacy scripting worker termination
      and inherited provider-dependent test isolation remain v5 follow-ups.

Earlier implementation snapshots and their checkboxes below are historical.

Current slice (2026-12-09): #389 merged; installed Portfolio account SETTINGS reads
accepted for the tested all-owned/single-account case. See
`docs/design/v4/PORTFOLIO_READS.md`.

- [x] **Bounded account reads/consent.** portfolio_list/get/primary_get under
      separate portfolio:read; explicit selected/all-owned accounts (future accounts
      only with explicit all choice), no auto-creation/primary substitution, bounded
      SQL projections/text/cursors and post-result owner/account authority rechecks.
      Closed discovery/input dispatch. No financial writes, models/providers/index
      work, new dependency/env/migration. Scope does not grow to other private data.
- [x] **Local checks.** Offline coverage2440 pass/7 PG skips/17 isolated cases;
      coverage80.51%. All16 real SDK scope profiles and standalone scripting timeout
      pass;1365 frontend/build, desktop/mobile Chrome consent flow, API/surface/mock
      guards and standalone actual migrated PG read/consent/delivery probe pass.
      Focused added invalid-cash and safe delivery-failure cases also pass.
- [x] **Installed account-read tested-case acceptance after #389.** Fresh consent,
      connection/capabilities, all-owned single-account list (no further page),
      detail metadata/caveats and permitted primary all reported available; no
      source modifications. No private IDs/mandates/amounts copied to repo.
      Pagination, selected-account exclusion, empty/not-found/truncation and
      in-flight changes remain automated coverage, not newly claimed live cases.
- [ ] **Remaining Portfolio v4 workflows.** Holdings/lots, ledger/reporting evidence
      with additional explicit read authority; receipts/recovery, safe opening-cash
      denomination/base changes and content-aware destructive deletion; operation
      management/corrections, research/evidence repair, import/export and separate
      funds. Current settings revision is not a ledger/holdings clock.
- [ ] **Deferred/remaining gates stay open.** Installed Journal CSV explicitly
      deferred by maintainer, installed crypto metadata retest unresolved; broader
      private/saved research and synthesis, operational lifecycle/capacity and remote
      release acceptance remain v4. Legacy scripting worker termination and inherited
      test-provider isolation remain recorded below for v5; no scope creep here.

Earlier implementation snapshots and their checkboxes below are historical.

Current slice (2026-12-08): #387 merged. Portfolio account-domain prerequisite
implemented; no Portfolio MCP authority enabled. See
`docs/design/v4/PORTFOLIO_ACCOUNTS.md` for precise contracts and remaining gates.

- [x] **Shared owned account prerequisite.** Flush-only account lifecycle/pure
      primary lookup; settings-only revision0033, REST/browser optional captured
      guard and stale409/draft retention; atomic owned derived-research cleanup.
      Migration metadata only; synthetic SQLite/HTTP/migration/browser and separate
      actual disposable PostgreSQL16 preservation/concurrency/rollback/cascade checks.
- [x] **Local validation.** Offline coverage2423 pass/7 PG skips; coverage80.35%.
      All16 excluded cases pass separately:15 loopback SDK and1 isolated legacy
      timeout. Frontend1362/build, focused Chrome flow, API/surface/mock guards and
      disposable PostgreSQL preservation/concurrency probes pass. Single-process
      make gate was stopped at legacy daemon/reporting interference; no full
      one-command gate pass claimed. Test/runtime follow-ups below.
- [ ] **Current PR CI/review.** No installed Portfolio MCP claim. No new scopes/
      environment/client reauth for this slice.
- [ ] **Portfolio account remote contracts.** Bounded reads, receipt/replay/recovery,
      current explicit account authority, opening-cash denomination guard for base
      currency edits, destructive consent plus child-content review/concurrency guard.
      Settings revision is not a ledger/holdings version. Full operation/correction/
      research/evidence/import/export and separate fund management remain v4 work.
- [ ] **Installed Journal CSV acceptance — explicitly deferred by maintainer.**
      Not passed; later synthetic prompt retained in JOURNAL_IMPORT.md. Continue
      Portfolio prerequisites without requiring this test now.
- [x] **Installed futures quote tested-case acceptance after #386.** Maintainer
      reports CL=F, GC=F, SI=F and SPY control; no book values copied to repo.
- [ ] **Installed crypto metadata retest after #387.** coingecko is in current
      source enum and fresh SDK accepts it; old cached schema reproduces rejection.
      Refresh affected discovery/worker and check deployed schema, no OAuth reauth.
      No successful installed retest reported. Missing actual time remains partial.
- [ ] **Remaining v4 research/release gates.** Broader private/saved research,
      explicit synthesis, operational capacity/lifecycle and remote acceptance.
- [ ] **v5 scripting timeout runtime repair.** Existing `/scripting` execution
      uses a daemon thread; returning timed_out does not stop its code. The
      infinite-loop timeout test leaves a busy worker alive in the coverage
      process. Isolate that test for validation now; later implement termination/
      resource isolation and prove no worker survives timeout. Not an MCP surface
      or a Portfolio change in this PR.
- [ ] **Test-harness isolation follow-up.** Some inherited route tests still call
      configured quote/LLM providers; network-enabled broad runs can wait on them.
      Stub those dependencies deliberately. For this slice use offline coverage,
      separate loopback SDK tests and a separate timeout-test process; do not
      infer real-provider acceptance from these runs.

Earlier implementation snapshots and their checkboxes below are historical.

Current fix (2026-12-08): #386 merged. BTC quote provenance follow-up preserves
actual CoinGecko update time/Yahoo market time through adapter -> shared fetcher ->
REST/MCP. Existing REST timestamp/source are response/application metadata; newly
explicit fields separate them from upstream. No time fabricated from retrieval,
freshness remains unestablished, generic adapters stay partial. Shared helper and
synthetic REST/MCP/SDK coverage; no new scopes/env/migration/reauth. See MARKET_TOOLS.md.

- [ ] **Installed metadata acceptance/CI.** Resolve BTC-USD, quote its exact ID;
      report actual provider/time semantics and remaining issues. REST meta.timestamp
      must not be interpreted as market freshness. Missing provider time is valid
      partial coverage. Separate calls need not share one price/timestamp snapshot.
      Do not publish private book/grant details. Prior import/futures gates unchanged.

Earlier implementation snapshots and their checkboxes below are historical.

CI follow-up (2026-12-08, #386): fixed real Journal chart-tooltip overflow on mobile
by bounding/wrapping tooltip content; deterministic hover regression retained main
bounds checks. Fixed native-zoom test attempting to dismiss PWA banner behind modal:
force banner presence, close modal/check focus, then dismiss. Five focused Chrome
checks incl native200% and Journal unit checks pass; CI remains pending. Earlier
futures quote and Journal import installed-acceptance gates remain unchanged.

Current fix (2026-12-08): #385 merged; Journal import installed acceptance remains
pending. MCP native futures quote compatibility is fixed separately from roadmap
work. Quote type gate now permits mapped =F futures; exact Yahoo quote/chart route
skips equity classification/FMP profiles and Indian providers, retaining Yahoo quote
then FMP quote then chart metadata priority. Initial #386 FMP quote bypass caused
a CI failure; restored and covered through all three feeds per symbol.
History/technicals and contract specifications
are not broadened. No new scopes/env/migration/reauth. MARKET_TOOLS.md records scope.

- [ ] **Installed futures quote acceptance/CI.** Resolve CL=F, GC=F, SI=F and quote
      only returned canonical IDs. Report source, price unit, provider market time
      and issues honestly; no Portfolio or paper-book writes. No source prices or
      private book details in public docs. Journal import acceptance also remains due.

Earlier implementation snapshots and their checkboxes below are historical.

Current v4 slice (2026-12-07): #384 merged; installed Hermes accepts tested Journal
unknown-unit review, paging and over-window rejection. Next PR adds bounded atomic
MCP CSV import, not a browser UI or legacy HTTP retry retrofit. See JOURNAL_IMPORT.md.

- [x] **Installed Journal review tested-case acceptance.** No private data copied;
      known-unit and missing-outcome variants remain automated-test coverage only.
- [x] **Bounded Journal import implementation.** Preview/atomic submit/recovery,
      stable operation/row keys and original outcomes, 20 rows/12k UTF8 bytes plus
      transport bound, shared domain/CSV mapping, additive metadata migration0032,
      current authority and safe unknown-ack recovery; no implicit indexing/Portfolio.
- [ ] **Installed import acceptance and PR CI.** One two-row synthetic batch only;
      invalid-row rejection, exact replay, readback, deletion/no resurrection and
      retained original outcome recovery. Existing read/write grants need discovery
      refresh; cleanup requires separate delete scope. Prompt in JOURNAL_IMPORT.md.
- [ ] **Portfolio MCP management prerequisites.** Shared owned account/operation
      services and revision/correction/evidence contracts, then full account/lot/
      ledger/research/analytics/import/export/fund workflow, not read-only exposure.
- [ ] **Remaining v4 research/release gates.** Broader private/saved research and
      explicit synthesis, operational capacity/lifecycle controls and remote acceptance.

Earlier implementation snapshots and their checkboxes below are historical.

Current v4 slice (2026-12-07): #383 merged; Hermes accepts synthetic Journal lifecycle,
replay, rejected stale revision and durable deletion recovery. Next PR adds bounded
unit-aware Journal review under existing Journal reading. No new permissions or
domain writes; REST helpers shared without rewriting legacy frontend aggregates.
See docs/design/v4/JOURNAL_REVIEW.md for bounds, coverage and read-only acceptance.

- [x] **Installed Journal lifecycle acceptance.** Synthetic source removed; no
      embeddings requested. Larger-model run accepted; small-model wrapper remains
      a compatibility target. Keep private test details out of repository artifacts.
- [x] **Journal review implementation.** Stats/calendar/recorded PnL curve/gaps;
      bounded entry window/source scan, per-unit/unknown coverage, no partial totals
      after scan exhaustion, no model/providers/writes or inferred currencies.
- [ ] **Installed review acceptance and PR CI.** Read-only prompt in JOURNAL_REVIEW.md.
- [ ] **Bounded Journal import.** Stable batch/row identity, complete validation,
      repeat-safe receipts/recovery, explicit atomic/partial semantics; shared CSV
      parsing/domain rules. Lifecycle plus review alone does not complete Journal.
- [ ] **Remaining v4 workflows/gates.** Fuller private/saved research and explicit
      synthesis, full Portfolio management/corrections/import/export/funds, remote
      acceptance and operational lifecycle/capacity controls remain required.

Earlier implementation snapshots and their checkboxes below are historical.

Current v4 slice (2026-12-07): #382 merged. Journal MCP lifecycle is implemented
with fixed named receipt policies, typed bounded create/edit/close/reopen/delete,
separate write/delete consent (both require Journal read), opaque resource IDs and
original outcome recovery. record_id alias retained in nullable migration0031;
existing Notes hashes/outcomes preserved. Atomic Journal-only chunk invalidation;
no embedding/provider/Portfolio actions. Index observation stays separate from
persistence; deleted receipts retain last removed revision, not a new live version.
Synthetic service/REST/migration/SDK/frontend/Chrome checks and actual disposable
PG16 old-Notes-upgrade/concurrent/lost-delete-ack probes pass. CI and installed
Hermes acceptance pending. See docs/design/v4/JOURNAL_LIFECYCLE.md. No production
actions, dependency or environment changes. Full v4 finish line unchanged.

- [x] **Journal MCP lifecycle implementation.** Typed CRUD/close/reopen and original
      receipt recovery, current authority and revision/resource guards, bounded source
      inspection and atomic invalidation; no implicit indexing or Portfolio effects.
- [ ] **Installed lifecycle acceptance.** Fresh explicit read/edit/delete consent;
      one labelled synthetic record only, same-operation replay, stale revision,
      close/reopen/delete recovery and UUID readback. Do not copy real data into docs.
- [ ] **Journal import and review/analytics.** Bounded reusable import with stable
      batch/row receipts, repeat/partial semantics; bounded stats/calendar/curve/gap
      contracts with truthful unit coverage. Remain required before v4 is complete.
- [ ] **Full Portfolio MCP management.** Continue the agreed account/operation/
      evidence/correction/research/import/export/fund scope after Journal prerequisites.

Current v4 slice (2026-12-07): #381 merged; installed Notes create/index/exact replay/
lookup accepted. Small-model testing is intentional, not a reason to require a
larger model to mask interface issues. Hermes bridge array/object fix is documented
without publishing real private content or IDs. Next PR prepares Journal domain:
shared lifecycle service, explicit optional unit, resource UUID and optimistic
revision; migration0030 preserves old trade values/unknown units. Browser/API/CSV
share rules; guarded edits/deletes reject stale version/identity; read tools expose
recorded units without inference or FX. No Journal MCP write capability yet.
See docs/design/v4/JOURNAL_DOMAIN.md for remaining timestamp/index/import gates.
Local focused checks and disposable PG16 migration/concurrency probe pass; CI pending.

- [x] **Installed Notes tested-case acceptance.** Create, targeted index, same-op
      replay and receipt recovery after #381. Live edit/conflict not claimed.
- [x] **Journal reusable domain prerequisite.** Shared validation/PnL, optional
      recorded unit and immutable record identity plus revision; legacy compatibility.
- [ ] **Journal MCP lifecycle.** Explicit routine/destructive scopes and named
      durable receipt policies; typed bounded create/edit/close/reopen/delete and
      recovery. Preserve owner checks, expected identity/revision, original outcomes,
      time/unit semantics and truthful indexing states. Read-review/import remain
      required; do not mark the release complete at CRUD alone.
- [ ] **Journal analytics denomination boundary.** REST raw legacy aggregates are
      not FX-normalized totals. Define per-unit/unknown coverage before MCP exposure;
      broader analytics repair remains later functionality work.

Current v4 slice (2026-12-07): #380 merged. Note ingestion is implemented with
explicit notes:write consent, real shared Note revision clocks and targeted
post-commit embeddings. See docs/design/v4/NOTE_INGESTION.md. Stable HTTP identity,
CAS/replay/recovery and delete/recreate clocks; no financial/promoted-Brain contexts,
Note deletion, Journal/Portfolio writes or implicit private search permission.
Browser/API/promotion share clocks; read content/revision captured consistently.
Migration0029 is additive metadata backfill only. Initial owner-wide admission:
30 new ops/minute,10k retained receipts; recoveries still work. Retain clocks and
receipts until owner deletion; audit first event per operation/kind bounds growth.
No durable indexing job/auto retry; timeout may leave unverified completion.
Local synthetic backend/SDK/frontend/Chrome checks and migrated disposable PG16
probe pass. PR CI and installed Hermes acceptance pending; no production action.

- [x] **Notes domain integration.** All application Note writers advance durable
      clocks. MCP requires expected revisions; legacy HTTP clients remain compatible.
      Explicit write consent, bounded recovery and separate targeted indexing exist.
- [ ] **Installed Notes write acceptance.** Reconnect with explicit notes:write;
      use the documented one-synthetic-Note test, never existing private research.
      Confirm retry/conflict/revision and persistence/indexing states.
- [ ] **Wider operational controls.** Initial per-owner mutation bounds/retention
      are implemented; service-wide admission, operator lifecycle/capacity management,
      client disable administration and remote acceptance remain release gates.

Current v4 slice (2026-12-07): #379 merged; Journal read/list/paging accepted by
maintainer/Hermes. Current work is internal durable receipt/audit storage, not a
public write tool. See docs/design/v4/MUTATION_RECEIPTS.md. Atomic domain/receipt/
audit transaction, same-request replay across tokens/grants, changed-request
conflict, live authority and bounded recovery are implemented with synthetic
revisioned-domain tests. notes:write remains reserved/internal. Migration0028 is
additive, no domain backfill; downgrade preserves evidence. SQLite/migration/auth/
SDK checks and a separate migrated disposable PG16 probe pass; guarded PG CI is
extended and pending. No production action or private corpus copied into docs.

- [x] **Journal read tested-case acceptance.** #379 list/detail and live keyset
      paging accepted. Unrecorded currency/unverified timezone remain explicit;
      Journal read does not expand Note search, portfolio access or write authority.
- [ ] **Enable Notes writes only after domain integration.** Shared revision/CAS
      across all writers, stable external identity/effective dates, target ownership
      and deleted-target policy, separate persistence/indexing outcomes, bounded
      typed recovery and explicit consent. Receipt foundation is not completion.
- [ ] **Mutation release controls.** Define receipt/audit retention and admission/
      capacity limits before public exposure; implement lifecycle cleanup without
      destroying retry evidence. No automatic cleanup/indexing outbox exists yet.

Current v4 slice: #378 merged; tested covered/unrelated Note retrieval is maintainer
accepted, broader semantic relevance unverified. Next scoped PR adds bounded owner
Journal list/detail with distinct journal:read consent; no mutations, generation,
indexing, portfolio reads or implicit search-source expansion. Recorded monetary
currency and legacy timestamp timezone remain unverified. See JOURNAL_READS.md for
setup/paging/truncation and Hermes prompt. Local service/REST/auth/browser/build
checks and a separate migrated disposable PG16 probe pass; CI and installed Journal
acceptance pending. No production action, env variable, migration or dependency.
Full Journal/Portfolio lifecycle/receipt/correction finish line remains open.

- [x] **v4 private retrieval tested-case acceptance.** #378 is merged and the
      maintainer/Hermes accepts the covered/unrelated query retest, including
      cutoff/selection diagnostics and honest abstention. Broader semantic
      relevance remains unverified; numeric selection does not prove absence.
      Keep labelled corpus calibration private; do not publish note snippets/IDs
      or silently retune the browser Brain. Earlier progress snapshots below are
      historical; current Journal work and its pending gates are described above.

PR #377 CI follow-up: additive migration 0027_brain_chunks fixes the legacy missing
Alembic table, preserving runtime-created index rows and optional native vectors.
PostgreSQL's migration-only checklist now requires it. Two migration regressions
plus 23 Note retrieval cases pass; disposable PostgreSQL 16 probes verify the old
failure, fresh migrated retrieval/freshness and legacy-data/native-vector retention.
No production DB/deploy action; existing CI guards unchanged. GitHub rerun pending.

Current v4 slice (2026-12-06): #376 merged and technical tool is maintainer/Hermes
accepted. Next PR adds bounded research_search over owner-scoped eligible Notes
with fresh research:notes consent. No financial/promoted-Brain contexts, other
private domains, synthesis or auto-index/DDL. Shared ranking/citations/chunk helpers
and live source freshness; model identity cannot be verified beyond dimensions in
the legacy index. See `docs/design/v4/NOTE_RESEARCH.md` for bounds/setup/test prompt.
Local synthetic checks pass; PR/PostgreSQL CI and installed private-embedding
acceptance pending. No production corpus/provider/deploy/client/DB action. Broader
domain research, explicit Brain generation and full Journal/Portfolio writes
remain required v4 work. Earlier snapshots below are historical.

Current v4 slice (2026-12-06): #375 merged; Hermes accepts bounded daily history
for tested listings. Next scoped PR adds instrument_technical, the existing three
descriptive measures with formulas/IDs and source inputs, behind new explicit
market:technical consent. No LLM/private research, full TA, indexing/capture or
financial authority. See `docs/design/v4/TECHNICAL_TOOLS.md` for setup/test prompt.
93 service/evidence and 61 OAuth/store cases pass; PR CI and installed technical
acceptance remain pending. No production DB/deployment/client config action.
Catalogue index/SAP.DE findings remain open. Earlier snapshots are historical.

- [ ] **v5 — verify sparse/repeated crypto history quality.** The 2026-12-06
      Hermes history report includes repeated UNIBTC closes. Review configured
      provider provenance, liquidity/activity and native observation dates before
      making a stronger data-quality claim. Current row/schema acceptance does
      not establish these properties. No interpolation or runtime provider repair
      is added to v4; observations retain current-source verification limits.

Current v4 slice (2026-12-05): #374 merged; Hermes resolution/quote workflow is
maintainer-accepted. Daily close history is the next scoped PR, with separate
market:history consent, bounded exact-ID/current-source evidence and no private
or write authority. See `docs/design/v4/HISTORY_TOOLS.md` for setup/test prompt.
Local backend/HTTP/frontend/browser/build checks pass; PR CI and installed-history
acceptance pending. No DB repair, deploy or host configuration performed. Catalogue
index consistency and SAP.DE coverage below remain unconfirmed. Earlier progress
snapshots below are historical.

- [ ] **v4 host acceptance — catalogue lookup repair/coverage.** #373 merged;
      Hermes tool auth/discovery works. Resolver fix removes redundant ID reloads
      and passes 46 focused cases plus host read-only search checks. Separately,
      host catalogue primary-key index misses existing IDs confirmed by sequential
      scan in the same read-only snapshot. No repair executed; review targeted
      host reindex guidance in `docs/design/v4/MARKET_TOOLS.md` and retest exact-ID
      quotes afterward. SAP.DE is absent; EU population remains a separate host
      coverage task. No production DB/data/client configuration or deploy change.

Current v4 slice: #372 is merged; maintainer confirms initial Hermes OAuth and
connection check. Public catalogue resolution and exact-ID quotes are the next
scoped PR; see `docs/design/v4/MARKET_TOOLS.md`. Explicit market:read consent,
host-enabled client ceiling and fresh connection are required; old grants never
gain authority automatically. No new environment variable/migration or private
research/financial writes. Scoped backend/HTTP/frontend/browser checks and build
pass; PR CI and new-tool Hermes/provider acceptance remain pending. No production
DB/deploy/client configuration action. Earlier snapshots below are historical.

- [ ] **v4 — finish curated research and management workflows.** Follow
      `docs/design/v4/TOOL_INVENTORY.md`: bounded history/technical and protected
      research, then full Journal lifecycle and Portfolio management, with owner/
      account grants, receipts, revisions, safe retries/corrections and audit.
      Public quote observations are ephemeral, not durable evidence or advice.
- [ ] **v4 — close exposed-service foundation gates.** Wider client/TLS/proxy
      acceptance, admission policy, client disable administration, lifecycle/audit
      retention and scheduled cleanup remain open. Initial local Hermes login
      does not establish these gates or new-tool acceptance.

Current post-v3 fix: historical Portfolio FX window truncation and native event/
quote retrieval. June 1 EURUSD was outside the actual Dec 3 six-month chart;
calendar-aware lookback plus prior-close allowance fixes both single/batch paths.
No missing values, basis or realized P&L are invented. Company calendars no longer
probe unrelated India listings; native chart metadata can recover unavailable
quotes. Scope/URL persistence was confirmed; generic chooser text is unchanged.
121 targeted backend cases, one existing selection/reload browser journey and
integrity/API guards pass. No production DB/financial record/schema change or
release publication in this fix. Blog chapter 25 is pending in praderasblog#122;
v4 work is not started. Earlier release snapshots below are historical.

v3.0.0 was published on 2026-12-02 after merged #364 and all final candidate CI
checks. The stable GitHub release is verified latest; annotated tag points to
`59ab9f7fdaaf459561db51159e02dcf2c4cbc43f`. No v3 release gate remains. Current work
is documentation-only release close-out, followed by the usual blog article;
then v4 curated MCP discovery. No v4 runtime work or v5 provider repair is started.
See `docs/releases/v3.0.0.md` and the released verification ledger. No production
deployment/database action was performed. Earlier progress snapshots below are
historical; the v5 findings remain open.

- [ ] **v5 — rebuild Futures beyond hardcoded NSE/NFO.** After merging #344,
      the maintainer explicitly confirms the remaining NSE-only implementation.
      The v3 presentation pass does not resolve market/provider wiring. Replace
      hardwired routing with explicit verified US/EU futures capabilities while
      preserving intentional NSE support. Resolve exchange/contract identity,
      expiry-aware contract history, native currency, lot/tick metadata and quote
      freshness/provenance. Underlying-stock history is not contract history.
      Unsupported markets must remain explicitly unavailable. Provider selection
      and live acceptance are still open; no runtime work is added to v3/v4.

- [ ] **v5 — rebuild PCR for explicit US/EU provider coverage.** #341 is merged;
      maintainer feedback identifies a backend/data gap beyond its UI. US basket/
      adapter code exists, but non-US chains fall through to NSE; Europe needs
      explicit options routing/provider identity. The attempted FMP options path
      contradicts its official FAQ; do not count it as working coverage or suggest
      upgrading FMP for options. Audit the yfinance path and evaluate provider/
      entitlement samples (Tradier US; IBKR with non-US caveats; venue-specific
      Euronext/Eurex EOD candidates). Define OI/volume PCR, expiry/strike/universe
      scope, completeness and dates, then rebuild durable attributable history
      with additive migrations and legacy preservation. No provider purchase or
      runtime implementation in v3. See `docs/design/v5/PCR_US_EU_REBUILD.md`.

- [x] **Mutual-fund holding isolation merged as #337; host acceptance open.**
      Explicit authenticated CRUD binds/filter owners; admins do
      not bypass isolation. Additive nullable migration 0024 preserves unassigned
      legacy rows without rewriting/assigning financial data. They remain hidden
      until an independently verified host operator assigns selected IDs using
      `python -m scripts.assign_legacy_mutual_funds`. No production assignment or
      DB mutation performed. Provider/output work precedes create commit; network
      receipt loss remains ambiguous without general idempotency. Account cache/
      late-action isolation is covered. See `docs/wiki/Mutual-Fund-Ownership.md`
      and `docs/design/v3/MUTUAL_FUND_OWNERSHIP_REVIEW.md`. The existing PostgreSQL
      test guard remains unchanged; its live contracts run only in disposable CI.

- [x] **Auth recovery verification hardening merged; host acceptance open.**
      #332 is merged. Account password changes require Bearer auth and the current
      password. The unverified reset returns 410 without account reads/writes.
      Interactive trusted-host recovery requires independent owner verification.
      Password replacement and refresh revocation are atomic; access JWTs retain
      their normal 15-minute lifetime. No migration or production mutation.
      See `docs/wiki/Password-Management.md` and the password security review.
      #333 is now merged; host acceptance remains separate.

Maintainer sequencing update (2026-11-25): **v3 frontend overhaul; v4 LLM
interface through a curated OTUI MCP; v5 retained-functionality audit and repair;
new capabilities from v6 onward.** Prefer intentional agent tools over ad hoc
API exposure. Preserve existing integration contracts; no MCP implementation,
API-key permission expansion or broad functionality audit in v3. v4 discovery
must define tool inventory, authentication/ownership, read/write permissions,
structured evidence/results and retry/audit boundaries, including paper trading
without live execution authority. See `docs/wiki/Roadmap.md` Product generations.
#318 is merged; Crypto's frontend is maintainer-accepted. Host testing reports
non-live Crypto derivatives; audit configured provider coverage/provenance in v5
without assuming a cause. #319/#320 are merged, including the pre-existing
Portfolio Income finding. #321 is merged and Risk is maintainer-accepted.
#328/#329 are merged, including Home's Markets → Depth of Market shortcut.
#331–#363 are merged, including the Futures NSE/NFO-only v5 clarification.
Current slice: v3.0.0 release-prep PR. Versions/OpenAPI/CHANGELOG and candidate
upgrade notes are aligned; README/wiki distinguish unpublished v3 from published
v2.8.0. See `docs/releases/v3.0.0.md` for migration/legacy ownership/password/
rollback boundaries. Local build and 13 health/settings/migration tests pass.
Final release-prep PR CI/merge precede tagging; no tag/release/deployment or
production DB action performed. Main's clean-install/PostgreSQL checks passed
at the one-time prerequisite read; integrity/browser shards were still running.
Do not infer later results or monitor them. Keep v4 implementation after v3
release and documentation/blog close-out. The following acceptance slice is
historical:
Current slice: v3 consolidated acceptance/documentation. Thirty existing
cross-surface browser journeys and 71 selected temporary-SQLite/DDL backend tests
pass. The new manual, wiki entry points, Screener guide, README and public site
reflect the implemented UI; all 18 gallery screenshots now use reviewed synthetic
v3 captures. Screenshot promotion uses a local manifest/check, no live login/job.
See `docs/design/v3/RELEASE_ACCEPTANCE.md`. Local cross-surface/documentation review
is complete; PR CI and the maintainer's release decision remain open. No version
bump/tag/release, production DB action or expansion into v4/v5 is authorized.
The following Mosaic slice is historical:
Current v3 slice: optional Mosaic workspace. All configured panels render in
readable responsive tiles; validated saved IDs, explicit catalog/command controls
and modal focus preserve the existing browser storage and command contracts.
The build flag stays off by default; dedicated flagged CI reuses one existing
shard's browser/dependencies. All 80 baseline entries plus this conditional branch
have dedicated frontend review. No classification change or release prep.
See `docs/design/v3/MOSAIC_REVIEW.md`. Broader cross-surface/maintainer/host
acceptance and PR CI remain open. No provider/model/job/order/production DB action
was invoked. Backtesting algorithms/provider validity remain v5 work.
The following Cockpit slice is historical:
Current v3 slice: Cockpit. Focus chart/quote and readable independent source
panels preserve presets, navigation, saved views and on-demand briefing. Coverage
reaches all 80 baseline render entries (63 non-hidden + 17 hidden); no hidden entry
awaits dedicated review. Classifications stay unchanged. Optional Mosaic and
broader maintainer/host acceptance remain open; no release prep. See
`docs/design/v3/COCKPIT_REVIEW.md`. v5 must verify the unwired aggregator, actual
provider/analyst/peer/risk coverage, source units and routing, adapters that mask
malformed envelopes or coerce missing history values, identity-only crypto quote
placeholders, SPY reference comparability, factor/correlation availability and
degraded/sample metadata propagation. Do not equate reported lab records with
validated signals or infer source coverage from empty data. No wider AI/technical
integration or actual provider/model/job/order/production DB action was invoked.
The following OMS slice is historical:
Current v3 slice: OMS simulator. Labelled decimal drafts, bounded simulation
feedback, independent readable Orders/Audit records and account/role state resets
preserve the existing endpoints. Coverage reaches 79 entries (63 non-hidden +
16 hidden reviewed). Cockpit is the only hidden entry awaiting dedicated review;
optional Mosaic and broader acceptance remain. No release prep. See
`docs/design/v3/OMS_SIMULATOR_REVIEW.md`. v5 must verify quote/native-symbol/currency
routing, market-cap/price ADV proxy and notional-versus-quantity units, aggregate
exposure versus per-order checks, side/inventory and zero-cost fill assumptions.
Orders/fills/status/audit use separate commits: audit atomicity, partial persistence,
idempotency, recovery and fill access through parent ownership. List helpers mask
malformed envelopes as empty arrays before page validation; review normalization
centrally. Actual auth/role enforcement needs host acceptance. No real simulation,
provider or DB action was invoked. The following comparison slice is historical:
Current v3 slice: Model Lab comparison. Labelled two-to-six distinct IDs,
submitted-scope results, bounded requests, navigation/late-response guards and
readable metric/curve/scatter inspection preserve the comparison endpoint.
Coverage reaches 78 entries (63 non-hidden + 15 hidden reviewed). Two hidden
entries remain: OMS simulator and Cockpit. Optional Mosaic and broader acceptance
remain; no release prep. See `docs/design/v3/MODEL_LAB_COMPARE_REVIEW.md`. v5 must
verify cross-run period/capital/currency/cost comparability and Pareto membership
affected by host fallback zero scores for pending/failed runs. UI analytics gating
does not repair that ranking. Report materialization/caching, metric definitions,
provenance and installation-wide ownership still need host functional acceptance.
No actual report/job/provider/DB was invoked. The following report slice is
historical:
Current v3 slice: Model Lab run report. Readable charts/metric labels, exact
observations and bounded Monte Carlo use existing endpoints and actual fields.
Coverage reaches 77 entries (63 non-hidden + 14 hidden reviewed). Three hidden
entries remain: Model Lab comparison, OMS simulator and Cockpit. Optional Mosaic
and broader acceptance remain; no release prep. See
`docs/design/v3/MODEL_LAB_REPORT_REVIEW.md`. v5 must verify cash-flow-sign win/loss
statistics, quantity/equity turnover, trailing-array benchmark alignment and
server missing-to-zero normalization. Monte Carlo needs trade matching/fees/units,
bootstrap calibration/reproducibility and process-local job durability/discovery/
restart/multi-worker recovery. Its path length is source-derived, not fixed 252
sessions. Report materialization/caching and host auth/HTML content still need
functional acceptance. No actual engine/provider/DB action was invoked. The
following detail slice is historical:
Current v3 slice: Model Lab experiment detail. Readable saved JSON, labelled job
controls, bounded submissions, independent exact responses, pending-only status
checks and authenticated HTML exports preserve existing endpoints/payloads.
Coverage reaches 76 entries (63 non-hidden + 13 hidden reviewed). Four hidden
entries remain: Model Lab report/comparison, OMS simulator and Cockpit. Optional
Mosaic and broader acceptance remain; no release prep. See
`docs/design/v3/MODEL_LAB_DETAIL_REVIEW.md`. v5 must verify lifecycle/idempotency/
recovery and host HTML authorization/content. Walk-Forward currently partitions
one backtest's observations rather than proving independently retrained rolling
windows. Sweep submits sub-jobs without ModelRun history rows and uses fixed
cash/zero-fee costs instead of the saved cost model, limiting history recovery.
Preserve these findings alongside first-ticker/market fallback, provenance and
ownership work. No real engine/provider/DB action was invoked. The following
authoring slice is historical:
Current v3 slice: Model Lab registry, experiment builder and leaderboard. Full
saved identity, labelled filters/JSON, validated retained drafts, bounded save
feedback and date/state-aware ranking preserve existing contracts. Coverage
reaches 75 entries (63 non-hidden + 12 hidden reviewed). Five hidden entries
remain: Model Lab detail/report/comparison, OMS simulator and Cockpit. Optional
Mosaic and broader acceptance remain; no release prep. See
`docs/design/v3/MODEL_LAB_AUTHORING_REVIEW.md`. v5 must verify model/plugin
availability and parameter/cost semantics; execution currently uses the first
ticker and legacy market/symbol fallbacks, including unsupported-market fallback.
Initial cash/position-fraction zero values are normalized on the host. Also audit
benchmark/data provenance, job lifecycle, ownership, leaderboard candidate-window
filtering and missing-score-to-zero normalization. The list helper masks malformed
envelopes as empty arrays before page validation; review normalization centrally.
No actual engine/provider/DB action was invoked. The following report slice is
historical:
Current v3 slice: Portfolio Lab definition detail and run reports. Readable run
controls, explicit uncertain submission feedback, pending-only polling, exact
observations and authenticated HTML downloads preserve existing contracts.
Coverage reaches 74 entries (63 non-hidden + 11 hidden reviewed). Six hidden
entries remain: four Model Lab pages, OMS simulator and Cockpit. Optional Mosaic
and broader acceptance remain; no release prep. See
`docs/design/v3/PORTFOLIO_LAB_REPORTS_REVIEW.md`. v5 must verify synchronous run
lifecycle/timeout recovery/idempotency, pending-report cache freshness and host
HTML export authorization/content, alongside engine/model/data semantics and
installation-wide ownership isolation. No actual run/provider/DB was invoked.
The following authoring slice is historical:
Current v3 slice: Portfolio Lab definitions/leaderboard and blend authoring.
Readable saved records, labelled fraction/JSON fields, disclosed builders,
validated retained drafts and duplicate guards preserve create contracts. Post-save
refresh cancels older reads; independent failures hide stale registries/scores.
Recency and service state use actual date/string fields without approval claims.
Coverage reaches 72 entries (63 non-hidden + nine hidden); eight hidden entries still
need dedicated review. Classification remains 17 hidden entries. Optional Mosaic
and broader acceptance remain; no release prep. Portfolio Lab detail/report, four
Model Lab entries, OMS simulator and Cockpit remain separate. See
`docs/design/v3/PORTFOLIO_LAB_AUTHORING_REVIEW.md`. Lab ownership remains installation-
wide and hidden. v5 must verify parameter/constraint feasibility, blend execution
semantics, candidate-window/market ranking, server zero-score normalization and
status-derived governance, plus provider/currency/benchmark provenance and legacy
EU/CRYPTO→NASDAQ mapping. No engine/model or owner-isolation work is included.
Ops v5 must verify measured coverage,
clocks/latency, bar expectations and health thresholds; plugin runtime permissions,
reload/failure recovery and API helper malformed-envelope normalization still need
functional/host acceptance. UI fixtures do not load trusted Python code.
Tape v5 must verify adapter routing/coverage,
side inference before timestamp sorting, 2-decimal price/value rounding,
integer/minimum-one quantity coercion and fallback-to-now timestamps. History
adapter Number(null) normalization and discarded availability/warning metadata
can obscure source gaps before this page receives them; audit centrally in v5.
Bonds v5 must define currency/price basis,
yield conventions, spread units/benchmark/universe, source dates, rating agency
and non-India filter taxonomy before functional acceptance. No provider was added.
Insider v5 follow-up must validate filing
provenance/deduplication/corrections and currency-aware aggregation/ranking;
legacy totals currently omit currency and the UI cannot recover that metadata.
Pricing/model verification
stays on v5: bond current yield is currently a coupon-rate proxy; audit fractional
periods, yield-solver bounds/convergence, duration/convexity and DV01. Also verify
Black-Scholes boundaries/time units, IV convergence/no-arbitrage, contract/currency
scaling and Greek conventions. No model formulas were changed in this UI slice.
See `docs/design/v3/CALCULATORS_REVIEW.md`.
F&O v5 follow-up: verify configured provider/provenance and India-first routing,
zero normalization of missing legs/fields, OI/volume units, IV/rank/percentile,
max pain and expiry/ATM handling. The separate chain Greek engine uses a fixed
7.1% rate, optional Mibian and zero-on-failure behavior; independently verify its
units. The pending browser strategy-leg payload lacks symbol/expiry/market
identity and needs scoping/integration review. v3 preserves that legacy contract.
Greek/OI projections omit source-chain timestamp/market/degraded metadata, and
OI analysis catches exceptions into zero/empty outputs. v5 must preserve provider
provenance before claiming trustworthy availability. Independently audit exposure
proxies (currently no contract multiplier/dealer positioning) and OI pattern/level
models; frontend missing-value handling cannot recover upstream normalization.
PCR/basket v5 follow-up: preserve per-row timestamp/expiry/degraded provenance;
audit zero-denominator/error-zero and latest-snapshot fallbacks. History has no
expiry identity, can seed/store during GET and can date fallback/latest/zero
values as today. Review storage/retention, dates and read side effects. Real
heatmap volume remains unwired; v3 provides an availability notice only.
Expiry's backend still begins with NIFTY/BANKNIFTY and a small snapshot subset,
chooses dates and clamps invalid/past days to zero without per-row provenance.
Futures now separates underlying-stock history and independent NFO lookup/stream.
v5 must verify actual contract-history scope, fallback contracts when catalogue
rows are absent, broker coverage, timestamps/field mixing, lot/tick units and
availability provenance. The v3 frontend does not establish US/EU futures.
Strategy v5 follow-up: presets fix lot size at 50 and may normalize unavailable
premiums to zero. Verify native currency/multiplier units, sampled ±10% grid and
minimum 10-unit step, rounding, finite extrema/tails (including put downside),
sampled/interpolated breakevens, name detection and reward/risk conventions.
Calendar-spread time value/costs and broker margin are not established. The
unscoped queued-leg schema still needs symbol/expiry/market identity; explicit
frontend review does not repair that provenance. Backend formulas stay unchanged.
Flow v5 follow-up: the default basket is India-led; its advertised 20-day baseline
is actually a current-chain/OI proxy. Verify premium volume × last × fixed 100,
native units/multipliers, heat/classification and chain degraded provenance.
Record times add artificial row offsets (bad/missing time can become now), and
5-day summaries copy weighted current activity into earlier dates/counts/totals.
Replace those assumptions with attributable observations/durable history before
claiming a trade tape, live intent or repeatable historical flow. Preserve NSE
support while establishing explicit US/EU provider availability. No v3/v4 repair.
After merged #322, host feedback exposed mixed-market daily joins failing on
different session timestamps plus crypto calendar lookups trying .NS/.BO. A
focused backend correction normalizes UTC date labels, preserves observation
dates, versions matrix cache identity and skips crypto Yahoo corporate calendars/
dividends. Host retest passed; this does not complete v5's broader model audit.
Stat Lab's seven retained analyses now have readable setup/results and captured
run states. The previously blank Decomposition tab has an availability notice;
its missing editor remains v5 work. Stat Lab host acceptance passed. Pair Trading
now has four explicit captured-run workflows, labelled effective inputs, readable
plots/tables and retained failed drafts. Pair Trading host acceptance is open.
MTA now has readable chart scope/controls, reliable real plot height, exact tables
and independent scoped reads; #326 is maintainer-accepted. Four ordinary menu
destinations remained before DOM. Its readable book/tape implementation brings
coverage to 37 render entries, 30 tools and three shell-menu extras, with host
acceptance open. The Backtesting console brings dedicated work to 38 render
entries, 31 tools and three shell-menu extras. Two ordinary destinations remain:
About and Account; direct/auth/secondary/hidden presentation remains open.
The direct Backtesting review brings coverage to 41 render entries, with the
same 31 tools and three shell-menu extras. Account/About/auth brings this to
47 render entries, all 32 tools and four shell-menu extras. Ordinary menu
destinations are covered; other direct/secondary/hidden presentation, optional
Mosaic and broader acceptance remain open. #333 is merged. The direct Dashboard/
Data Quality slice brought dedicated work to 49 render entries without changing
route visibility. Factors/direct Timeline brought this to 51; Mutual Funds now
brings it to 52. Calculators and other F&O/hidden routes remain. Provider/model
repair stays on v5; the separate legacy-store security finding is tracked above.

Maintainer confirmed #294 merged and working. The v3 release north star is
**no wasted blank spaces and no unreadable labels**, with the accepted Equity
layout as the reference. Keep the primary task visible, related context together
and secondary controls discoverable. Preserve useful breathing room; do not
fill space with new features or compress labels. Review populated remaining
pages at desktop/mobile widths and 200% zoom. See `docs/design/v3/SCOPE.md`.
Broader v3 acceptance remains open.

Maintainer feedback after #302: **merged; Workstation layout accepted only**.
Functional gaps remain in Workstation and other unspecified legacy areas, possibly
previously obscured by the broken frontend. Do not infer live functional sign-off
from the layout acceptance or deterministic browser fixtures. A broader feature
functionality audit and repair work is assigned to v5;
start with Workstation, inventory the other affected workflows before scoping
repairs, and distinguish provider/configuration gaps from defects or unwired UI.
This does not expand the v3 frontend-overhaul gate. Screener remains next.

Completed layout work **v3 Workstation chart visibility and readable controls** (#302, 2026-11-22),
after maintainer-confirmed merged and tested #301. Workspace setup is disclosed;
tabs, status, active pane and layout controls remain visible. Plots retain useful
height and narrow matrices reflow without rewriting saved desktop layouts.
Company names, symbols, grouped OHLC/quote metadata and script labels are readable.
Pane tools have their own row; existing replay/export/surface tools and market/
session metadata remain inspectable in Chart tools. Other TradingChart callers
keep their default presentation. Symbol fields keep focus and full search names.
Per-pane indicators reuse the wide manager/shared modal; pane shortcuts pause
inside shared modals. Fullscreen clears shell chrome but stays below dialogs.
Resize restoration, snapshots, capacity/add/remove, comparisons and per-pane
indicator identity retain their contracts. The unrelated global loader is hidden.
See `docs/design/v3/WORKSTATION_REVIEW.md`: 854 frontend tests / 141 files, build,
all 104 installed-Chrome smoke journeys and final affected checks pass, including
six new populated/narrow/six-pane/failure/native-200%-zoom cases. Mock/surface/
whitespace guards pass. No backend/API/schema/dependency, calculation, acquisition
or persistence-format changes; no production access or deployment.
Screener is a separate next PR, followed by broader retained-page and maintainer/
host acceptance. Do not prepare a v3 release on these local checks alone.

Completed **v3 News headline-first reading and sentiment context** (#301, 2026-11-22),
after maintainer-confirmed merged and tested #300. Headlines lead; desktop has
an independent context rail and narrow views have context jump links. Search and
scope remain visible, with sort/period/markets in a labelled native disclosure.
Original feed counts stay separate from content-keyed AI overlays; per-row engine
labels, Fast/model identity, lexical fallback and retry remain visible. Long
sources, full summaries/rationales, dates and emotion metadata are readable.
Keywords, daily values, source coverage and private ticker notes are disclosed.
Feed failure, empty results and absent sentiment stay distinct; ticker-card
errors are explicit. Emotion metrics reflow and the gauge's arc remains inside
its half-circle scale without changing input values. The global ticker loader
remains because ticker scope uses it. See `docs/design/v3/NEWS_REVIEW.md`.
Validation: 854 frontend tests / 141 files, build and all 98 Chrome smoke
journeys pass, with five new populated/narrow/failure/native-200%-zoom cases.
Mock, surface and whitespace guards pass. No backend/API/schema/dependency,
provider/model/scoring/retention or saved-evidence changes; no production access.
Next: Workstation/Screener, then broader retained-page/maintainer acceptance.
v3 release preparation remains gated on that work.

Completed **v3 Notes and Journal readable capture and review** (#300, 2026-11-21),
after maintainer-confirmed merged #299. Notes put labelled prose first, with
symbol/effective-time fields alongside each other when space permits, readable
source/date badges and visible editing actions. Dated payloads, queued-index
notices and Brain Log source links retain their contracts. Journal places Add
Trade in the header, labels filters and separates native entry expansion from
edit/delete controls. Full notes read across the page; completeness review is
secondary. Form groups/ratings are named and failed saves retain drafts with an
explicit retry message. Analytics distinguish retrieval failure from empty data;
strategy names wrap and the calendar scrolls locally. Both routes hide the
unrelated ticker loader. See `docs/design/v3/NOTES_JOURNAL_REVIEW.md` for evidence
and validation. No backend/API/schema/accounting/model/dependency changes or
production access; Journal/Portfolio transaction integration remains deferred.
Validation: 854 frontend tests / 141 files, production build, all 93 Chrome
smoke journeys and final affected checks pass. Review includes synthetic
1440/1024/390px and measured native 200% zoom evidence. Mock/surface guards pass.
Next: News and Workstation/Screener, then broader populated/host acceptance.
No release preparation yet.

Completed **v3 Second Brain question and saved-research readability** (#299)
(2026-11-21), after maintainer-confirmed merged #298. Labelled question first;
explicit private scope and optional technical selection follow, with readable
controls/citation titles/dates and inspectable embedding metadata. Brain hides
the unrelated global ticker loader. Index-status failure shows unknown counts.
Brain Log has a bounded list and full-width reader with open/close focus; memo
organization is secondary, but recheck/stale warnings, promotion/deletion and
update errors remain visible. Same-memo updates do not reset reading/edit focus.
See `docs/design/v3/BRAIN_REVIEW.md`: 854 frontend tests / 141 files, build and all
88 installed-Chrome smoke journeys pass, including five new populated/narrow/
native-200%-zoom/index-failure cases. Mock/surface/whitespace guards pass.
No retrieval/recency/prompt/model/provider/indexing/API/schema/dependency change;
captured evidence, stream completion, save, recheck and reviewed promotion retain
their contracts. No production access or deployment. Next: Notes/Journal, then
News and Workstation/Screener. Broader v3 acceptance stays open; no release prep.

Completed comparison slice **v3 comparison research hierarchy and saved-evidence readability**
(2026-11-21), after maintainer-confirmed merged #297. Observed comparisons now
precede briefing setup, with the first aligned path open and source/FX/technical
data still distinct. Jump links reach observations or briefing/saved research.
Use one full-width reading flow here: long evidence/model inputs beside a short
price column leave a large blank area. Do not restore that split merely to mimic
Equity's useful short context rail. Proxy search/suggestions and detailed source
alignment are disclosed; freshness, conflicts, quote-unit differences, price-basis
warnings, explicit briefing exclusions and coverage failures stay visible.
Saved lists are bounded; opening a run focuses its full-width review and closing
returns to its list entry. Fresh generation, frozen reruns, refresh, retention,
deletion and all source/model provenance keep their existing contracts. See
`docs/design/v3/COMPARISON_REVIEW.md`. Brain/Notes/Journal and News/Workspace reviews
remain open; no release prep, backend/provider/model/schema/dependency changes.
Comparison verification: 854 frontend tests / 141 files and build pass; all 83
Chrome smoke journeys pass, with all 12 comparison/citation/saved-run journeys
passing again after the final full-width adjustment. Four new cases cover three
widths and actual native 200% zoom. Source/mock/whitespace guards pass; screenshots
are synthetic, not live provider/model acceptance. Do not monitor CI unless asked.

Completed Security slice **v3 Security Hub hierarchy and research readability** (2026-11-20),
after maintainer-confirmed merged and tested #296. Security overview/catalysts and
price/classification context now have independent stacks; the shell owns page
scrolling, avoiding mobile bottom gaps. Identity/actions/tabs wrap, metrics use
readable definition lists and history has explicit loading/empty/error states.
Research tables have headings, named local scrolling, content-sized viewports and
readable wrapping headers. Stable table IDs/column tools/exports and compatibility
tabs remain. Missing metrics stay unavailable and genuine zero fields survive
fallback selection. Tab keyboard focus now follows selection; the Hub connects
tabs to a named panel. Comparison add/remove controls have visible/named actions.
Filing extraction/model provenance remains unchanged. See
`docs/design/v3/SECURITY_REVIEW.md` for fixtures, evidence and validation.
No backend/API/schema/provider/model/dependency change; no production access.
Security verification: all 854 frontend tests / 141 files, production build and
all 79 installed-Chrome smoke journeys pass, including five new populated Hub
cases/native 200% zoom and existing filing provenance/lexical fallback checks.
Production-mock, surface-inventory and whitespace guards pass. Native zoom uses
full Chromium; fixtures and screenshots do not establish live provider correctness.

Completed Home slice **v3 Home hierarchy and readable dashboard labels** (2026-11-20),
after maintainer-confirmed merged #295. Equity #294 is accepted and is the layout
reference. Home now places portfolio value/history before the small desk metrics,
with independent market-outlook/status/news context; desk details/clocks and long
valuation methodology use native disclosures. The market strip wraps, Launch
Matrix reflows with matching keyboard row movement, and long sector/source names
remain readable. History axes fit their values and hover uses actual plot bounds.
No provider, model, accounting, schema or dependency change. Home, shared widget,
dashboard and AI labels use at least 12px; keep other page reviews open.
See `docs/design/v3/HOME_REVIEW.md` for evidence and validation.
Home verification: 854 frontend tests / 141 files and build pass; 73 full smoke
journeys pass, then six Home checks pass after the final preview adjustment and
the additional native Home 200% zoom check passes separately. Synthetic screenshot
evidence is in the review. No backend rerun for this frontend-only slice.

Completed Equity slice and standing scope correction: **v3 is the
frontend overhaul, not a Portfolio-only release.** The maintainer reported Equity
context pushing the chart below the fold, unreadable indicator management and
unreadable name labels generally. This supersedes earlier instructions that put
all other page redesigns outside v3.0. Do not propose release prep on the strength
of Portfolio's completed pilot/automated acceptance alone.

Stock Detail now keeps its real chart/controls first, with latest price,
instrument/market identity and cross-market context in a 280–320px right column
at desktop/tablet widths. Mobile keeps chart first and context below. The toolbar
wraps, keeps candle OHLCV visible and avoids another quote/context strip above the
chart. Fullscreen/volume/session controls and quote/indicator data paths are
preserved. The NFO-only FuturesPanel is scoped to Indian instruments instead of
showing an unrelated NSE futures search on US/crypto pages.

Active indicators have a compact, readable summary with independent per-instance
show/hide/remove controls. The wide hideable right drawer owns searchable full
indicator names, categories/favorites, template tools and custom JS. Templates/
custom tools have their own disclosure near the search; they are not buried below
the whole catalogue. Parameter editing uses a bounded nested TerminalModal with
Save/Cancel, native form submission and separate Escape/focus behavior. Existing
instance/pane/scale metadata, favorites, template scope and per-symbol storage keys
are preserved. Names are memoized so crosshair/tick renders do not rebuild the
catalogue. No indicator algorithm/model/provider/backend/schema/dependency change.

Shared panel names are 14px and descriptions 12px with normal tracking/wrapping;
headers/actions can wrap instead of truncating. Action and badge labels have 12px
readable defaults. These are shared improvements, not a claim that every literal
9–11px legacy label or every page hierarchy has been fixed. Dense numerical tables
can stay deliberately compact; meaningful names cannot rely on clipping/tooltips.

Validation: all **854 frontend tests / 141 files**, production build and **69
installed-Chrome smoke journeys** pass. New BTC desktop/tablet/mobile journeys
exercise chart-before-fold, side context, library width, full labels, nested
configuration cancel/save, templates, focus return, summary hide/remove and reload
persistence. An AAPL case exercises equity chart/performance context with typed
synthetic fundamentals. Existing BTC OHLCV hover/live quote, Portfolio/native
200% zoom, Brain, comparison/evidence and Notes/Journal editing cases pass. New
summary tests cover duplicate instance independence and metadata hiding. Screenshots
reviewed. API-reference, surface/mock and whitespace guards pass. All fixtures
are synthetic; no deployment/production DB or real model/provider writes. The
unchanged backend suite is not rerun. Do not monitor CI unless asked.

PR #294 CI follow-up: the native 200% zoom test must launch the full browser with
`channel: "chromium"`; Playwright's default separate headless shell does not apply
the profile zoom preference. Keep the actual browser/CSS-width ratio and visual
scale assertions. Installed-Chrome verification passes; bundled-browser local
verification was blocked by a stalled installer extraction. CI installs the full
browser already. Failed zoom runs attach measured viewport/browser metrics.

`docs/design/v3/SCOPE.md`, design README, Portfolio acceptance report and wiki
roadmap now reflect the maintainer's 2026-11-20 correction. Portfolio's financial
and migration contracts remain accepted: independent native/datetime FX accounting,
unknown basis as SQL NULL, stable operation and audited repair identities, owner
boundaries, no invented cash/profit, and migration 0022 retaining old/unknown data.
Do not re-open unchanged financial feature scope or remove research/Brain identities.

Next: continue with populated Screener hierarchy/results, following Stock
Detail/Home/Security/comparison, Brain #299, Notes/Journal #300, News #301 and
the Workstation pass described above; broader retained-page acceptance stays open.
Correct clipped names/controls and secondary content dominating the main task;
do not only rerun shell navigation tests and call those pages redesigned. Work
in reviewable PRs and retain evidence/failure/async contracts. The broader frontend
acceptance gate and host review remain open. No release prep/version bump yet;
v2.8.0 remains published and deployment stays with the host agent.

Published **2026-11-18: v2.8.0 — Durable news and sentiment evidence**.
Implementation through retention/deletion PR #283 is merged at `0e7a383`.
The maintainer confirmed merge; carry forward earlier accepted portfolio/BTC
fixes without requesting duplicate tests. Backend/frontend/lock/OpenAPI and
README/site labels align to 2.8.0. Release-prep PR #284 passed build-and-test,
clean-install and postgres-contract and merged at `61599bc`. The maintainer
explicitly authorized tagging/publication. The annotated tag and public,
non-prerelease GitHub release were published and verified on 2026-11-18.
Remote v2.8.0 resolves to `61599bcc510f38661757dbd419d4b502f5303f88`; do not move it.
No v2.8 release gate remains; the approved v2 feature scope is closed.
Deployment stays with the host agent; do not monitor CI unless requested.

The milestone saves bounded comparison evidence/results and actual model inputs;
reopen is offline, rerun freezes inputs with current Deep, refresh collects new
sources. Both follow-ups retain separate lineage. Selected exact headline text,
independent keyword tone/Fast asset implication, scoring/cache provenance and
failed methods are durable. Selected retained observations inform a new checked
Deep run with frozen market context. No automatic Brain indexing or calibrated
whole-market sentiment claim. Notes, Brain and public legacy news retain their
existing lifecycle.

Upgrade adds additive Alembic `0019_news_evidence` and
`0020_comparison_captures`. Docker upgrades before startup; existing local
installations must upgrade their configured database. Downgrades preserve research
tables; a disposable SQLite full-chain upgrade/downgrade to 0018/re-upgrade passed.
No production database was accessed. No dependency, provider, indicator or
embedding change. Guarded PostgreSQL and clean-install CI passed in #284; this
does not claim a production deployment by the coding agent.

The agreed unreferenced evidence default is 90 days from latest recording;
`NEWS_EVIDENCE_RETENTION_DAYS=0` disables expiry. Compose forwards it; restart
backend after changing it. Saved runs never automatically expire and protect
references until the final retaining run is deleted, without resetting age.
Owner bundle DELETE gives 404 for unknown/foreign IDs, 409 for references.
Cleanup is daily, bounded to 100 bundles and delayed one interval after startup.
Short owner locks serialize writes/deletion (PostgreSQL READ COMMITTED/SQLite
writer reservation); no model call holds the lock. Mid-generation source removal
produces a known unsaved outcome. Conservative JSON matching can overretain and
scales with owner history. No lifecycle migration/backfill is needed.

Post-bump `make gate` passed compilation, API/surface/mock guards, 1,914 backend
tests (three PostgreSQL-only skipped; 78.49% coverage), production build and all
830 frontend tests/133 files. All 39 installed-Chrome smoke journeys passed.
Compose configuration, both generated fixture checks and version consistency
passed. Local Python 3.12.16/Node 26.7.0 checks differ from CI Python 3.11/Node 22.
See `docs/wiki/Releasing.md`. v3 remains the
Portfolio-first frontend overhaul after v2 close-out. Do not start another v2
feature minor. Post-release docs #285 and bilingual chapter 24 (blog #121) are merged per
maintainer confirmation. v3 discovery #286, shared shell #287 and Portfolio page states #288 are merged; consolidated read reporting is the current slice. Deployment stays with the host agent.

Previous published baseline **2026-11-09:** **v2.7.0 — Filing-grounded comparison briefings**
is published from `4bc03cf`, the merge of release-prep PR #263. Implementation
PRs #259–#262 are merged; the maintainer explicitly confirmed #262 as merged
and tested. Carry that acceptance forward. Backend/frontend/lock/OpenAPI and
public version labels align to 2.7.0. Post-bump `make gate` passed compilation,
API/surface/mock guards, 1,739 backend tests (one skipped; 77.54% coverage),
production build and 730 frontend tests. All 26 post-bump installed-Chrome smoke
journeys passed with one worker. Compose, fixture parity and version consistency
checks passed. Local Python 3.12.16 / Node 26.7.0 are distinct from CI's supported
Python 3.11 / Node 22 and disposable PostgreSQL/fresh-stack lanes. Release-prep
#263 passed build-and-test, clean-install and postgres-contract, then merged.
Following explicit maintainer authorization, the annotated tag and public,
non-prerelease GitHub release were published and verified on 2026-11-09. The
remote tag resolves to `4bc03cfd71febaa87169c62b977e739b6197aaaf`; do not move it.
No v2.7 release gate remains. See `docs/wiki/Releasing.md`.

The bounded SEC aggregate, exact concept/unit/duration grouping, full-set conflict
checks, per-symbol collection, version-2 references, checked Deep synthesis and
opt-in browser inspection are complete. Current aggregates do not establish
historical investor knowledge, revision order or exact filing corroboration.
No migration, provider, setting, dependency, persistence or embedding change.
Deployment stays with the host agent. Finish the approved v2 scope first;
v3 now targets the UX/frontend overhaul,
beginning with Portfolio. Broader technical validation remains a later theme.

Previous published baseline **2026-11-05:** **v2.6.0 — Technical context across AI research**
is published from `fccb6b3`, the merge of release-prep PR #256. The maintainer
explicitly authorized publication after merge. The annotated tag and public,
non-prerelease GitHub release were created and verified on 2026-11-05. All three
release-prep CI jobs passed: build-and-test, clean-install and postgres-contract.
No v2.6 release gate remains. Deployment belongs to the host agent.

Implementation PRs #248–#255 delivered the same three deterministic daily
observations to Investment Briefing, Interrogate, optional Brain symbol scope
and selected portfolio holdings. Exact values/own dates/source IDs and missing
coverage remain inspectable. No new indicator, provider, dependency or embedding
change. Current revised history is not historical investor knowledge, and
reference validation does not certify reasoning or source quality. Preserve the
maintainer's #254 Brain-fix and #255 Portfolio acceptance; do not request duplicate
tests for those resolved paths. Release approval is not a numerical latency or
independent model/source benchmark.

Consolidated post-bump `make gate` passed compilation, API/surface/mock guards,
**1,667 backend tests** (one skipped; **77.29% coverage**), production build and
**681 frontend tests**. All **24 installed-Chrome smoke journeys** passed with
one worker. Compose configuration and backend/frontend/lock/OpenAPI/public-label
version consistency passed. Local Python 3.12.16 / Node 26.7.0 checks are distinct
from CI's successful Python 3.11 / Node 22, fresh-stack and disposable PostgreSQL
lanes. Fixtures establish contracts, not live inference quality.

Upgrade includes nullable JSON migration `0018_brain_technical_context`, with
no default/backfill or old-row rewrite. Docker applies Alembic before startup;
existing local DBs must upgrade. A disposable SQLite full-chain check verified
legacy memo preservation, NULL preservation, rollback retention and re-upgrade.
No production DB was used locally. Saved Brain snapshots remain captured; private
citation rechecks do not refresh market data. Only reviewed promotion creates an
indexed Note. Private ranking/embeddings are unchanged. Missing private matches
or risk metrics do not block explicitly selected technical evidence; Brain skips
synthesis if neither private nor technical evidence is usable.

Portfolio technical scope explicitly selects up to three current held symbols.
Ownership/membership precede market/model work. Recorded quantities/cost currencies
and symbol-count coverage do not establish value weights or aggregate risk.
Per-holding H#.# references inspect the same three observations; shared 15s batch,
Deep/default deadlines and cancellation preserve failures. Scope changes clear
old output, and late prior-portfolio analytics are ignored.

Post-release documentation #257 and bilingual chapter 22, “The question we
almost lost” (`praderasblog` #119), are merged. The changelog records Nov 5
publication separately from Nov 4 preparation without moving the tag.
Blog deployment belongs to the host agent.

The latest completed milestone is **v2.7 — Filing-grounded fundamentals in comparison
briefings**, beginning with a coverage/revision audit and a bounded interpretation
contract. The SEC projection/audit (#259), collection (#260) and checked
synthesis (#261) are merged. The browser now offers opt-in SEC filing facts
with strict version-2 validation, exact citation focus, original concepts/units,
fiscal/filing/retrieval dates, disclosure links and conflict/gap states. Scope
changes abort and discard late work. Existing Deep routing, bounded repair and
deadlines apply; failed models retain validated evidence. Unselected context
retains version 1. Shared server-generated fixtures have a repository-owned
regeneration/check command. The maintainer confirmed #262 as merged and tested;
release/publication is complete. Post-release docs #264 and bilingual chapter 23
(`praderasblog` #120) are merged; host publication remains outside this repo.

The next proposed increment is **v2.8 — Durable news and sentiment evidence**.
On 2026-11-11 the maintainer required durability for news/sentiment references
so analyses remain inspectable/repeatable. Plan immutable text snapshots,
versioned method/model/context-linked assessments and complete captured analysis
inputs/results, with replay distinct from re-run or refresh. Saved analyses pin
referenced evidence; unreferenced retention is configurable with the agreed
90-day default (2026-11-17). Preserve owner boundaries and PostgreSQL/SQLite safety.
Capture/review/follow-up foundations are merged through #272. Durable headline scoring/review, checked Deep sentiment linkage and retention are implemented; see the
current v2.8 checklist below.
See
`docs/wiki/Fundamentals-Briefing-Contract.md` for the audit and delivery sequence.
The inherited layout audit is the discovery step for a dedicated
v3 frontend overhaul after v2 close-out; it is not a minor-release
cleanup item. RSI/MACD, volume, accumulation, Elliott-wave hypotheses and
independent validation of video/note assumptions remain later north-star work.
See Roadmap/TODO and `docs/wiki/Releasing.md`.

Previous post-release audit: **2026-10-28**, against **v2.3.0** at `3fb7de3`.
Release-prep PR #229 passed build-and-test, clean-install and postgres-contract,
then merged. Following explicit maintainer authorization, the annotated tag and
GitHub release were published on 2026-10-28. Backend/frontend/API metadata are
aligned to 2.3.0; no v2.3 release gate remains. Host completion, bounded repair
and the fast-model quality limitation are recorded below. v2.4 Fast/Deep profile
work started on 2026-10-28 after the bilingual chapter-19 blog article was published
(blog PR #116); broader v2.x evidence work remains for discussion, not automatic
execution.

This is a handoff, not an immutable roadmap. Before taking an item, verify it
against recent Git history, code, and tests. Move shipped work to the completed
section and update this file in the same PR when priorities materially change.

## Released baseline

### v1.0.0 — integrity and portability

- PostgreSQL-first Docker deployment with SQLite compatibility.
- US/EU/crypto instrument universe, search, quotes, charts, and market-aware
  routing; US/NASDAQ defaults replace the old India-first defaults.
- Crypto live spot ticks via Binance and crypto fundamentals via CoinGecko and
  DefiLlama.
- Instrument-aware USD/EUR/INR display conversion.
- Provider-agnostic OpenAI-compatible LLM layer with Ollama defaults.
- Private notes and second-brain retrieval with pgvector/PostgreSQL and a local
  SQLite/numpy fallback.
- Integrity sweep: unsupported or unavailable data returns explicit degraded or
  sample states instead of plausible fabricated values.

### v1.1.0 — portfolio becomes real

- Per-user multi-portfolio system is the only portfolio model; the global legacy
  portfolio was removed.
- Cash is derived from the transaction ledger, with deposit/withdrawal support.
- Honest realised/unrealised P&L, portfolio analytics, attribution, events,
  reporting, AI risk narrative, and portfolio-seeded backtesting.
- Tax-lot accounting was deliberately removed and remains out of scope.

### v1.2.0 — research interrogates

- Adversarial **Interrogate** experiences for equities, crypto, and indices,
  grounded in semantically related private notes.
- Asset-aware briefing/interrogation facts: equity fundamentals, crypto
  tokenomics/on-chain evidence, and index regime/breadth context.
- Crypto-native RSS, crypto/index ticker routing, EU-aware news resolution, and
  a market/search/ticker News hub with publisher-summary enrichment.
- Explicit, on-demand LLM sentiment for visible News batches, with per-article
  caching and transparent classical fallback.
- Structured-output portability, truncation retry, realistic request timeouts,
  and explicit fresh regeneration of cached AI research.
- Portfolio and PostgreSQL correctness fixes described in `CHANGELOG.md`.

### v1.3.0 — the second brain gets depth

Released 2026-09-02. The implementation landed through PRs #96–#101 and release
preparation through PR #102. The release is tagged and published; there is no
remaining v1.3 release task.

- [x] **Chunk long sources deterministically.** Long notes and journal text are
      split into bounded, lightly overlapping chunks with stable internal keys;
      citation metadata retains the original source record and chunk index.
      Reindexing embeds only new/changed chunks, persists replacements before
      pruning stale rows, and uses the same storage path for SQLite and
      PostgreSQL/pgvector.
- [x] **Make retrieval source-aware and inspectable.** The ask API validates
      filters for notes, journal, portfolio theses, holding notes, and transaction
      notes; status exposes per-source indexed chunk counts; and the Second Brain
      shows selectable source chips plus the evidence scope attached to each
      answer. Omitted filters still search all of the user's own writing.
- [x] **Stream synthesis without weakening fallbacks.** Compatible OpenAI-style
      providers stream incremental answers through `/api/brain/ask/stream`, while
      the existing non-streaming `/api/brain/ask` contract remains unchanged.
      Retrieval-only and model-unavailable paths emit complete, honestly labelled
      results, and interrupted browser streams retry through the stable endpoint.
- [x] **Accept deliberate external note capture.** A `read_write` API key can
      idempotently upsert an owner-scoped note through
      `PUT /api/v1/notes/external`, keyed by a short source and external ID. This
      supports pipelines such as Hermes summaries of selected YouTube videos and
      schedules normal Second Brain reindexing without exposing browser JWTs.
- [x] **Add an explicit journal-gap review.** The Journal page now runs an
      explicitly requested, deterministic completeness review that identifies
      missing rationale, outcomes, emotions, setup labels, or thesis
      updates and opens the relevant owner-scoped entry for editing. It does not
      run silently, invent missing facts, issue trade directives, or become a
      background notification engine.
- [x] **Close the automated release contract.** Tests cover chunk boundaries,
      incremental pruning, source filters, ownership, SQLite/pgvector query
      parity, stream interruption, provider degradation, and frontend fallback
      behaviour. User docs, changelog, and backend/frontend versions are aligned
      for v1.3.0.
- [x] **Publish v1.3.0.** The release-prep branch merged, the maintainer
      authorised the release after the verification sequence, and tag/release
      `v1.3.0` points to `293f911`.

Explicitly out of v1.3: general MCP tooling, automatic external market/news corpus
indexing, autonomous advice or trading, cross-user retrieval, the Relative
Strength engine, paid market-data adapters, and general dashboard coverage work.

## Remaining v1 plan — consolidate the fork

The maintainer selected **a coherent, honest fork** as the v1 completion promise.
Do not pull unrelated feature ideas into v1 merely because they are listed in the
continuous backlog. The work proceeds in four minor-release arcs; exact PR
boundaries should follow the audit rather than being guessed in advance.

### v1.4 — surface truth

- [x] Inventory every navigable frontend destination and public backend API
      family, including duplicated, orphaned, compatibility, and experimental
      paths. The baseline is recorded in `docs/wiki/Surface-Inventory.md` and
      `docs/surface-inventory.json`; keep the OpenAPI-tag check passing.
- [x] Classify each exposed feature as **supported**, **configuration-gated**,
      **experimental**, **hidden**, or **remove**. Record the user-visible contract
      and owner for every retained degraded surface.
- [x] Decide each current stub explicitly: Relative Strength, bonds/fixed-income
      screening, hotlists, insider ingestion, ETF flows, tape/time-and-sales,
      US/EU Level-2, crypto liquidations, and the sample economic calendar. A
      decision may be to implement, gate, hide, or remove; v1 does not require
      buying or inventing a feed. Five wholly empty standalone products are now
      hidden from primary navigation; useful mixed surfaces remain classified
      with their narrower limitation.
- [x] Remove verified dead/duplicate UI and obsolete backend paths, preserving
      compatibility aliases only when they serve a documented consumer. Add
      regression coverage for changed navigation and contracts. The first four
      orphan pages and the page-only Breakout Scanner component/test island have
      been removed. Cockpit is now hidden from discovery: its compatibility API
      returns explicit empty/degraded sections instead of fabricated portfolio,
      risk, and event values. Plugins are also hidden from general discovery and
      their process-wide lifecycle is admin-only; repeated discovery now preserves
      enabled runtime state. OMS and Ops are hidden compatibility tools: invented
      operational panels were removed, OMS data/audit are user-scoped, and global
      compliance controls are admin-only. The remaining experimental destinations
      have now been adjudicated: Economics is configuration-gated; ETF Analytics,
      Statistical Lab, and Pair Trading have supported real-data computation
      contracts; installation-global Model Lab and Portfolio Lab workflows are
      hidden from discovery with explicit direct-route warnings. Duplicate
      backend mounts, the shadowed Volume Profile implementation, redundant
      frontend wrappers, and duplicate lab route trees are now consolidated;
      intentional Backtest and Screener generations are recorded.
- [x] Align `docs/wiki/Limitations.md` with the resulting product surface. The
      sidebar and Home launcher now identify configuration-gated destinations,
      and Settings distinguishes host-managed provider secrets from automation
      API keys.
- [x] Close user-test release blockers: keep browser AI deadlines beyond the
      backend model timeout, disable direct public NSE scraping by default, and
      open a process-level circuit on the first opted-in NSE 403.
- [x] Close private-record capture gaps: expose Journal in the active icon rail
      and GO bar, make portfolio descriptions visibly editable as Second Brain
      theses, and return portfolio/position/transaction citations to Portfolio
      Manager rather than the unrelated installation-global Portfolio Lab.
- [x] Make shared AI insight cards tolerate one malformed structured response
      within the existing deadline, log the real degradation cause, ground the
      Home Market Outlook in its displayed live observations, and prevent Market
      Outlook/Risk Assessment generation when their required facts are absent.
- [x] Close the automated v1.4 release contract: align backend/frontend versions,
      changelog, roadmap, public site, release ledger, and agent handoff for
      v1.4.0.
- [x] Publish v1.4.0. The maintainer completed host/user verification, release PR
      #120 merged, and tag/GitHub release `v1.4.0` point to `2999a42`.

**Exit:** every reachable page and API is intentional and truthfully classified;
the primary navigation does not advertise an unexplained empty product.

### v1.5 — fork consistency

- [x] Replace accidental upstream repository identity, stale hard-coded versions,
      clone links, and obsolete screenshots/copy across the app and documentation.
- [x] Establish the canonical fork identity and documentation hierarchy. Shared
      frontend constants now own the build-time version and
      `laanito/OpenTerminalUI` URL; the login no longer carries a v1.0.0 label;
      current docs are distinguished from historical plans and partial API notes.
- [x] Audit inherited India-first defaults in screener, backtesting, charts,
      reports, and model tooling. Keep intentional NSE/BSE/F&O support, but make
      the configured market or the global fork default drive generic workflows.
      Shared frontend/backend contracts now fall back to US/NASDAQ, while
      explicit India selections still route to NSE/BSE, INR, and NIFTY.
- [x] Finish instrument-aware currency and locale cleanup. Provider currency
      metadata now wins over symbol/exchange inference; charts, backtests,
      security financials, screeners, portfolio exposures, Journal entries, and
      India derivatives pass an explicit native currency. Failed FX conversion
      keeps both the native value and its native unit, generic surfaces no longer
      inherit `en-IN`, and mixed-currency aggregates are identified rather than
      relabelled as one currency.
- [x] Reconcile architecture, installation, contribution, API, configuration,
      and release documentation with the actual PostgreSQL-first application and
      current commands.
- [x] Remove or clearly document stale compatibility code and historical design
      documents that otherwise look authoritative.
- [x] Close the automated v1.5 release contract: align backend/frontend versions,
      changelog, roadmap, public site, release ledger, and agent handoff for
      v1.5.0.
- [x] Publish v1.5.0. Release PR #125 merged, final user testing identified and
      closed the ambiguous Portfolio holding-entry layout in PR #126, and the
      maintainer verified the result. Tag/GitHub release `v1.5.0` point to
      `1d2f3ca`.

Start with a repository-identity and documentation audit because it establishes
the names, links, commands, and sources of truth used by every later cleanup.
Then take inherited market defaults and currency/locale semantics as separate
behavioural passes with focused regression coverage. Finish by adjudicating
compatibility code and historical documents against the now-consistent product.
PR boundaries may combine adjacent findings when they share one contract; do
not turn a mechanical grep result into an unrelated omnibus rewrite.

**Exit:** a new human or agent encounters one fork identity and one accurate set
of defaults, commands, contracts, and sources of truth.

### v1.6 — stable baseline

- [x] Rehabilitate the valuable Playwright journeys using deterministic fixtures
      and seeded authentication, then restore an appropriate browser smoke set to
      the regular gate. The foundation pass consolidated the root configuration,
      isolated database state, made auth deterministic, classified the 29 legacy
      spec files, and restored login plus authenticated shell/GO-bar coverage to
      regular Chromium CI. The first promoted journey replaces Backtesting's obsolete
      empty-state assertions with a deterministic submit/poll/result fixture and
      exercises its lazy equity and trade-analysis workspace in the regular
      backend-free smoke gate; promote further journeys incrementally.
- [x] Replace per-card LLM request handling with a shared, cancellable job
      lifecycle: server-owned deadlines, provider capability detection, bounded
      retry/repair, typed failure states, and SSE or NDJSON progress/streaming
      with a stable non-streaming fallback. Publish structured insight sections
      only after schema validation, and cover interruption, malformed streams,
      slow providers, cancellation, and fallback behavior. The first lifecycle
      pass adds typed NDJSON progress, browser-to-provider cancellation, strict
      validation with bounded repair, and stable fallback for POST-based market,
      risk, portfolio, screener, and backtest cards. Cached briefing/interrogation
      GETs are abortable but still use their existing non-streaming contracts.
      Compatible providers now stream structured-response tokens for the shared
      POST cards, with real received-character progress and final-only validated
      publication; unsupported or malformed streams fall back through the bounded
      completion/repair path.
- [x] Profile and reduce initial frontend load/chunk cost and the most expensive
      news, AI, and market-data paths without weakening correctness or fallbacks.
      The first measured pass moves the decorative Three.js scene behind the
      document-load/browser-idle boundary and respects reduced-motion/data-saver;
      production entry plus router JavaScript falls from ~219.4 to ~93.2 KiB
      gzip. A route-level pass replaces the small News trend with accessible SVG
      and defers Screener visualizations until a non-table view is selected, so
      neither cold default route pulls the 134.8 KiB gzip Recharts vendor chunk.
      A third pass defers Backtesting result charts, heatmaps, mosaic UI, and 3D
      panels until a completed result exists, removing about 433.4 KiB gzip from
      the measured pre-run route path.
      Further route-level and expensive data-path profiling remains.
- [x] Expand high-risk SQLite/PostgreSQL, provider-failure, navigation, portfolio,
      scanner, and chart regression coverage identified by the v1.4 audit. The
      first database-parity lane migrates a disposable PostgreSQL 16/pgvector CI
      service and runs owner-scoped portfolio plus external-note ingestion
      contracts; normal tests remain locked to isolated SQLite, and guarded
      PostgreSQL targeting is GitHub-Actions-only and rejects deployment database
      names and hosts.
- [x] Generate the complete public API reference and
      supported/configuration-gated/experimental/hidden family matrix from the
      running OpenAPI schema plus the audited surface inventory. The checked-in
      JSON contract and human index describe bearer, API-key permission, and
      unauthenticated boundaries per operation, and CI rejects drift.
- [x] Verify a clean install in CI by building the locked Node 22/Python 3.11
      image, starting an isolated default PostgreSQL/pgvector plus Redis stack,
      applying Alembic to a fresh volume, and checking health, SPA, Swagger,
      OpenAPI, and fresh-database authentication. The GitHub-hosted-runner-only
      verifier uses a run-ID-namespaced project and unmistakable CI database
      identity, then destroys only those disposable volumes. Local database and
      cache files are excluded from the Docker build context. CI action majors
      use their maintained Node 24 runtime while the application stays on the
      independently versioned Node 22 LTS baseline.
- [x] Complete automated v1.6 release preparation: align backend/frontend
      versions, changelog, roadmap, public site, generated API version, release
      ledger, and agent handoff.
- [x] Publish v1.6.0. Release PR #138 merged; host/user testing then found the
      API-key list response mismatch, PR #139 fixed it without a migration and
      passed the full CI gate, and tag/GitHub release `v1.6.0` were published
      from `0dc86db`.
- [x] Identify the final prerequisite before v2: backend base-currency portfolio
      accounting, now planned as v1.7 rather than left as a post-v1 limitation.

**Exit:** the retained fork installs, documents, navigates, degrades, and tests as
one dependable product; v1.7 can establish comparable cross-currency values
across those intentional interfaces.

### v1.7 — multi-currency portfolio accounting

- [x] Treat each portfolio's existing `currency` as its explicit accounting base
      and distinguish it from instrument/native and transaction currencies.
- [x] Persist currency on trades, cash movements, dividends, and fees through an
      additive, backwards-compatible migration. Do not guess and rewrite legacy
      amounts when their currency cannot be established safely.
- [x] Add current and historical FX-rate lookup with timestamp, provider,
      freshness, cache, and explicit unavailable/degraded semantics.
- [x] Normalize backend cash, cost basis, market value, net liquidation,
      realised/unrealised P&L, income, fees, allocations, exposures, and supported
      history into the portfolio base currency while retaining explanatory native
      amounts. The shared accounting engine and portfolio list/detail/Manager
      analytics contract now cover current holdings plus dated ledger, cost,
      income, fee, and realised-P&L conversion with explicit partial/degraded
      semantics. The primary dashboard contract and sector/industry allocations
      now use the same values. Risk metrics and benchmark overlays value their
      retained price history in the portfolio base and expose partial/degraded
      status. Historical analytics deliberately describe the current basket from
      the first date all its positions were open; they are not a transaction-
      ledger reconstruction of closed positions.
- [x] Separate security return from FX return where the available price and rate
      history supports it. Attribution exposes security, currency, and exact
      multiplicative interaction components with dated boundary evidence.
- [x] Move Portfolio Manager, dashboard summaries, Journal, reports,
      risk/analytics, portfolio-seeded backtests, and AI context onto the shared
      backend accounting contract; keep display conversion presentation-only.
      Portfolio Manager, Home, Cockpit, Launchpad, and current allocation views
      now consume it. Position exports preserve native lot currency rather than
      aggregating unlike costs. Journal has no portfolio-money aggregation, the
      backtest submit contract accepts explicit assets rather than seeding from
      a portfolio, and AI risk narrative accepts supplied metrics rather than
      recomputing them. Historical risk and attribution now use dated base-
      currency observations and withhold unsupported results.
- [x] Add deterministic mixed-currency and migration coverage on SQLite and
      disposable PostgreSQL, including buys/sells, cash flows, fees, missing and
      stale rates, and historical valuation. The PostgreSQL gate exercises the
      additive schema and accounting contract; deterministic service tests cover
      batched prior-close FX and exact return decomposition.
- [x] Document the API contract, migration behavior, limitations, and operational
      FX dependencies; align versions, changelog, public site, roadmap, release
      ledger, and external-agent handoff for v1.7.0.
- [x] Add an explicit owner-scoped UI/API repair path for unknown legacy holding
      costs, transaction amounts, and nonzero fees found during host testing.
- [x] Move legacy-currency repair out of value cells into a row-level action and
      focused dialog after host feedback on table readability.
- [x] After PR #148 moved repair into a row action and focused dialog, repeat the
      host smoke matrix in `docs/wiki/Releasing.md`, then tag and publish
      `v1.7.0` from `0473307` on 2026-09-15.

**Exit:** mixed-currency ledger activity and portfolio analytics reconcile in one
explicit base currency from traceable FX inputs, and missing conversions produce
partial/degraded output instead of misleading totals. Only then turn the v2
cross-market-intelligence promise into concrete journeys and contracts.

### v2 opening — time-aware private memory

- [x] Carry effective, recorded, and updated timestamps into Second Brain chunks,
      prompts, API citations, and visible citation cards. Existing notes fall
      back to their update/creation time; external ingestion can supply the
      source's distinct `effective_at` time.
- [x] Retrieve a wider semantic candidate pool, then apply a bounded recency
      signal only to candidates close to the best semantic match. Do not let an
      unrelated recent note displace relevant older evidence.
- [x] Tell synthesis to resolve incompatible evidence about the same subject by
      chronology, cite the superseded and current views, retain history, and
      state when supersession is ambiguous.
- [x] Expose `effective_at` in the manual Notes composer/editor, including clear
      semantics, timezone-safe serialization, visible Notes loading/failure
      states, queued-indexing feedback, and manual-reindex progress/results.
- [x] Fall back to ordinary chat completion when a configured provider rejects,
      interrupts, or returns no visible text from Second Brain streaming; only
      degrade after both provider paths fail. Follow-up host testing added idle
      heartbeats, terminal-marker validation, a 2,048-token normal synthesis
      budget, and a 6,144-token truncation retry so a silent reasoning phase or
      truncated `200` cannot masquerade as a finished answer.
- [ ] **Deferred quality follow-up, not a v2 opening gate:** curate private dated
      cases from the growing Hermes corpus and use the read-only evaluation
      runner to measure recall, unwanted hits, chronology, and freshness before
      tuning topic identity or source-specific decay. The maintainer accepted the
      initial time-aware behavior after testing against a substantial live corpus;
      no measured private-case run has been claimed or checked in.
- [x] Add the owner-scoped Brain Log persistence/API foundation. Research memos
      snapshot the question, complete answer, source scope, dated citations and
      content hashes, generation time, and provider/model metadata; only title,
      tags, annotation, optional symbol, and pin state can be edited. Listing,
      reading, filtering, and deletion remain owner-scoped.
- [x] Keep saved Brain memos out of retrieval by default so derived model output
      cannot recursively become its own evidence.
- [x] Add the browser **Save answer** and Brain Log experience on top of the
      stable memo contract, including organization controls and explicit delete.
- [x] Compare citation content identities with current evidence and show when a
      saved memo is stale without silently rewriting its historical snapshot.
- [x] Add a reviewed **Promote to Note** bridge with provenance back to the memo.
      Defer position/portfolio-thesis and Journal promotion until observed Brain
      Log usage justifies those transitions; never replace canonical beliefs or
      record decisions without explicit user confirmation.

**Boundary:** this establishes temporal evidence semantics and a durable backend
home and browser surface for explicitly saved derived synthesis, plus an explicit
reviewed bridge into Notes. Citation identity checks expose changed, missing, or
unverifiable evidence; they do not adjudicate whether the answer is true. The
system does not automatically make model output an independent source, persist
conversations, replace user-owned beliefs, make the full cross-market
intelligence promise, or claim that contradiction handling is solved.

### v2.0 release gate — cross-market context

The maintainer accepted the experimental cross-market context feature as
sufficient scope for v2.0, now released with time-aware Brain and Brain Log.
No additional feature is a v2.0 gate. In particular,
the unchecked evidence-quality and relationship ambitions below belong to later
v2.x work, not an implicit queue of pre-release PRs.

- [x] Provide an authenticated browser and API journey for an asset against
      selected cross-market proxies, with dated price paths, native returns,
      optional reporting-currency context, provenance, freshness, and explicit
      unavailable/partial states. Keep local-date and adjusted Yahoo views
      separately labelled and the primary UTC result unchanged.
- [x] Prepare a v2.0.0 release PR: update versions and release notes, verify
      documentation, run the documented automated checks and smoke matrix where
      available, and obtain normal maintainer review. Do not tag from the
      preparation PR alone.
- [x] Complete maintainer host acceptance after release preparation merges:
      exercise a
      US/equity pair, a cross-currency or EU pair, a crypto/weekday-market pair,
      and an unavailable/degraded history case. Check source dates, quote units,
      provider and timezone caveats, and the available on-demand evidence panels. Record
      any actual defect as a v2.0 blocker; missing provider coverage is not a
      blocker when the UI reports it honestly. Tag and publish only after this
      acceptance and any required fixes.

### v2.1.0 released — filing-grounded US fundamentals

This starts **after v2.0 release**, not as another v2.0 gate. Keep the existing
SEC concept, form, and exact ticker/CIK limits; do not broaden provider coverage
to make this milestone appear complete.

- [x] Add a bounded, on-demand API check of selected Company Facts claims against
      their own official filing artifact. Link the accession and show form,
      filed date, acceptance time when available, exact concept/unit/period,
      value, and an explicit corroborated, mismatched, ambiguous, missing,
      unsupported, or provider-failed outcome. A submissions-index match is
      not sufficient to mark a value corroborated.
      `POST /api/market-context/sec-filing-fact-check` accepts one symbol and
      displayed fact, rechecks current Company Facts membership, and inspects
      one archive-listed XBRL instance. Exact entity-wide concept/unit/duration
      matches are required. Unparseable data is distinct from absent data.
      Documents are limited to a 2 MiB index and 12 MiB instance, with a 45-second
      request deadline and existing SEC pacing. Acceptance metadata is included
      only when the current recent-submissions row matches; older absent rows
      leave acceptance unknown. Amendments remain separate observations.
- [x] Expose the check in the comparison journey without replacing current
      Company Facts evidence on failure. Preserve distinct same-period values
      and avoid inferred revisions, supersession, or price-move causation.
      Each fact/disclosure has a **Check source filing** action with exact values,
      source links, dated results, loading/error states and explicit retries.
      Fact identity (including accession, period, unit and value) scopes the
      cached result. Browser requests allow 60 seconds for the backend's
      45-second deadline, cancel on unmount and do not refetch on window focus
      or reconnect. **Refresh SEC facts** can recover a claim no longer present
      in the current Company Facts response.
- [x] Test API matching, amendment/different-value, absent/ambiguous, and failure
      paths deterministically, including namespace/unit/context and XML/download
      limits.
- [x] Test the browser integration for opt-in requests, exact fact identity,
      amendment/conflict isolation, source links, unavailable states, retry and
      cancellation. A failed fresh check cannot retain a visible success badge.
- [x] Perform one configured US-equity host check: open an equity comparison,
      show SEC filed facts, choose **Check source filing** under one fact, and
      inspect its source links, exact concept/unit/period/value, result and
      acceptance metadata. Check a differing disclosure if available and verify
      that a failed check preserves the original facts. Then complete normal
      release preparation and maintainer acceptance before tagging v2.1.
      The first host NVDA test exposed accession-label markup and padded-string
      submission CIK formats absent from the original fixtures. Both now have
      regression coverage. A direct live check of accession
      `0001045810-26-000075`, Revenues/USD for 2026-04-27 to 2026-07-26,
      corroborates 96,221,000,000 with three matching instance facts. The
      maintainer merged/deployed PR #215 and confirmed the issue fixed,
      completing this host gate.
      Retained historical vintages, full filing coverage, and a revision-aware
      explanation contract remain separate later v2.x work.
- [x] Prepare v2.1.0 metadata: bump backend/frontend versions together, update
      release notes, regenerate the API reference and run local automated gates.
      Backend: 1,074 passed/one skipped, 74.24% coverage. Frontend: 389 passed.
      Production build, three Chrome smoke tests, compile, mock guard, surface
      inventory, generated-contract check and Compose configuration all pass.
- [x] Complete normal release-prep PR/CI review, including CI's clean-install
      and disposable PostgreSQL contract jobs, and merge preparation PR #216.
- [x] After explicit maintainer release authorization, tag and publish v2.1.0
      from `a1efc0c` on 2026-10-18.
- [x] Reconcile the README, current wiki and agent handoff with the published
      release, including research entry points, API/auth boundaries, provider
      configuration, portfolio limitations and actual local/CI test commands.

### v2.2.0 released — Grounded Comparison Briefing

Approved outcome: an explicit, cited synthesis of the selected comparison that
separates observed movement, possible context, conflicts and unknowns. No causal
or investment-advice claims, inferred historical knowledge, portfolio-wide
context or automatic relationship discovery. Keep this release bounded.

- [x] Build the first deterministic evidence contract: JWT-authenticated
      `POST /api/market-context/briefing-evidence` accepts only anchor/proxies/
      period, fetches a fresh server comparison and returns a fingerprinted
      packet with local citation IDs, exact pair dates/returns, source/unit
      metadata, freshness and caveats. Preserve provider failures without
      inventing zeros. Bound preparation to 45 seconds and cancel on deadline.
      This first packet is shared-UTC native provider-close returns only. Its
      explicit exclusions are not claims of absent data. No model, optional
      provider fan-out, persistence, UI or Brain indexing is added in this slice.
- [x] Add bounded, cancellable on-demand synthesis with per-statement references
      validated against the exact packet; unknown/missing references and malformed
      responses must fail honestly. Citation validity is not truth verification.
      `POST /api/market-context/briefing` and `/briefing/stream` prepare their own
      fresh packet; clients cannot supply evidence or packet assertions. The
      stream sends progress and a final checked result, not unvalidated provider
      tokens. Health, completion and one repair share the configured model
      deadline. All-unavailable evidence skips inference; typed failures retain
      the packet/caveats where available. Cancellation closes preparation and
      generation. This is reference/structure checking, not semantic verification
      of numbers, causal wording or recommendations in model prose; prompt rules
      constrain those claims and the output explicitly carries that limitation.
- [x] Add the browser action, lifecycle states, exact evidence scope and
      inspectable citations. Prevent selection changes, failed retries and
      interrupted work from retaining misleading old results. Do not claim
      optional evidence panels informed the answer unless included explicitly.
      Render model text as untrusted plain text; citation navigation must resolve
      through the attached packet, not model-provided links. Display the fixed
      scope notice and mandatory packet caveats alongside the prose.
      Generation is opt-in; progress and cancellation never publish partial
      prose. Draft/applied symbol, period or reporting-currency changes clear
      previous work. The browser allows the announced evidence/model deadlines
      plus transport margin, without heartbeat extensions or automatic replay.
- [x] Add deterministic API/UI coverage, including malformed/truncated/stalled
      streams, cancellation, failed retries, plain-text output, exact snapshot
      citation navigation and desktop/narrow-screen browser journeys.
- [x] Obtain configured host acceptance of a useful briefing plus degraded
      evidence/model cases before release prep. Verify cited source values and
      scope, mandatory caveats, selection changes, cancellation and manual retry.
      The maintainer confirmed on 2026-10-21 that the briefing worked as intended
      and the merged crypto fix resolved the price issue. A smarter model may
      improve quality but is explicitly outside this release; do not extend scope.
- [x] Prepare backend/frontend 2.2.0 metadata, dated changelog and release docs.
- [x] Complete the local release gate and record results in Releasing.md:
      `make gate`, six Chrome smoke tests and Compose configuration validation.
- [x] Merge release preparation with all CI jobs green (including disposable
      PostgreSQL contracts and clean install): PR #222 merged at `039c395`.
- [x] After explicit maintainer authorization, tag and publish v2.2.0:
      annotated tag and GitHub release published on 2026-10-21.
- [x] After publication, reconcile release-preparation notices in README/wiki
      and the agent handoff. The customary blog retrospective is a separate PR
      in `praderasblog`; deployment remains outside the coding agent's scope.

Host testing after PR #220 exposed an independent crypto stock-detail regression:
the chart still used the equity market, overriding valid crypto ticks with a
Finnhub unsupported-symbol zero. The hotfix aligns chart/snapshot routing,
rejects invalid US/crypto quotes and adds Yahoo polling for disconnected crypto
streams. PR #221 merged and passed maintainer testing. This does not change
Binance's existing USDT-to-USD-symbol mapping;
denomination fidelity remains a separate gap, not solved by this hotfix.

### v2.3.0 released — Context beyond price

Approved goal: the selected comparison briefing connects price observations with
explicitly included, dated news and macro evidence. Keep observed movement,
possible context and unknowns distinct; co-occurrence is not causation. Acceptance
is improved understanding over a price-only summary, with an inspectable basis
for every interpretation and honest degradation when optional sources fail.

- [x] Establish the deterministic optional-context contract. A separate
      fingerprinted envelope contains the original price-only packet and
      selected per-pair news/macro sections. Preserve source times/links,
      units, flags, original coverage counts and declared output caps; empty,
      failed, not-prepared and missing-price-window states stay distinct.
      Context sections, groups, headlines and series have local references.
      First slice is pure projection/tests only: no API or generation change.
- [x] Collect selected context server-side with bounded fan-out/deadlines and
      cancellation, skipping unselected sources and pairs without valid windows.
      Reuse existing current keyless headlines and US FRED/euro-area observations;
      expose explicit region choices rather than inferring ticker relevance.
      Provider exceptions must not leak keys or become successful empty searches.
      Separate JWT-only `/briefing-context-evidence`, `/briefing-context` and
      `/briefing-context/stream` routes leave old price-only requests unchanged.
      Price preparation has 45s, context 40s total/12s per source with three
      concurrent jobs; identical macro region/window requests share one fetch
      within the operation. Completed sources survive optional deadlines.
- [x] Extend bounded generation/reference checks to the exact context envelope.
      Treat provider text as untrusted evidence, preserve mandatory source
      caveats, distinguish possible context from observation/unknowns, and retain
      useful price-only interpretation when selected optional context is absent.
      Preserve the unselected v2.2 contract and no automatic replay behavior.
      Observations use price references; possible context requires an available
      headline/series and its linked pair. Selected sections, missing inputs and
      material coverage/flags must be disclosed. Health, completion and one repair
      share the configured model deadline; no unchecked deltas are emitted.
      Evidence above 120,000 serialized characters fails explicitly without
      dropping sources. Completion output allows 4,800 tokens. Both stream
      wrappers now close/join their lifecycle immediately on cancellation.
- [x] Add opt-in browser controls, scope/coverage inspection and context citation
      navigation. Scope changes cancel/invalidate prior work; an open optional
      page panel is never implicit consent to include it in model evidence.
      Independent news/US/euro-area checkboxes default off; all-off uses the old
      price-only endpoint. Source coverage remains visible on model failure.
      All packet-local section/group/headline/series references open/focus the
      exact evidence with source links, dates, counts, units and flags. The
      context stream reader adds the server collection budget to its deadline,
      validates the selected scope and rejects unresolved/misclassified refs.
- [x] Complete deterministic API/UI coverage and maintainer host completion
      checks for price-only and combined-context flows. Automated tests cover
      partial, empty, missing-key and timed-out states. Evaluate claims, not
      just valid citation identifiers; model quality remains explicitly limited.
      Automated source/synthesis tests and desktop/narrow Chrome journeys are
      implemented. Maintainer host completion was confirmed on 2026-10-27;
      this does not certify useful reasoning or every degraded live journey.
      Do not interpret mocked browser evidence as model-quality acceptance.
      Host feedback on 2026-10-27: price-only works, but selected news+macro failed
      validation after both attempts. Prior logs discarded the exact cause.
      Generation now receives a server-derived reference-requirements checklist;
      the existing repair receives an allowlisted reason, schema paths and missing
      server reference IDs. Both attempts log sanitized diagnostics. Contracts,
      validation rules and deadlines are unchanged. Retest on 2026-10-27 logged
      `context_source_pair` on attempt 1 and the maintainer confirmed completion
      after repair; price-only also works. This identifies the instrumented first
      attempt, not the earlier uninstrumented failure. The fast model's shallow
      extraction/reasoning remains a quality limitation; the maintainer agreed
      to defer dual-model routing to v2.4. Do not claim semantic fact-checking or
      manual completion of every degraded host case. Release-prep review and
      explicit publication authorization remain separate from this scope decision.
- [x] Align backend/frontend 2.3.0 metadata, dated changelog, generated API version,
      public README/site, roadmap, limitations and release verification ledger.
- [x] Complete the local release gate and record its results in Releasing.md:
      `make gate`, eight Chrome smoke journeys and Compose configuration passed
      on 2026-10-27. Full backend: 1,280 passed/one skipped, 76.05% coverage;
      frontend: 504 tests across 112 files. Deployment was not rebuilt.
- [x] Merge release preparation after CI/review: PR #229 passed build-and-test,
      clean-install and disposable PostgreSQL contracts, then merged at `3fb7de3`.
- [x] After explicit maintainer authorization, tag and publish v2.3.0 from the
      reviewed merge: annotated tag and stable GitHub release published on
      2026-10-28. No deployment rebuild or teardown was performed.
- [x] Reconcile preparation notices and release handoff in post-release docs.
      The changelog now records October 28 publication rather than October 27
      preparation; the tag remains on the reviewed merge. The chapter-19 release
      article is published in ES/EN; v2.4 starts below without reopening v2.3.

Excluded: fundamentals/SEC, technical measures, private notes, portfolio-wide
context, automatic proxy discovery, saving/Brain indexing, trade recommendations,
execution and new providers. Initial macro scope is existing US/euro-area
reference-period observations, not economic-calendar feeds or historical market-
knowledge reconstruction. Model upgrades are not an implementation gate.

### v2.4.0 — Task-appropriate models (released 2026-10-31)

Agreed on 2026-10-27; implement only after v2.3 closure. Canonical scope is in
`docs/wiki/Roadmap.md`, not a new v2.3 acceptance gate.

- [x] Audit generation call sites and define explicit Fast/Deep task routing.
      Fast covers sentiment/classification/short summaries; Deep covers Brain,
      comparison briefings, Interrogate and portfolio risk synthesis.
      `llm_profiles.py` defines the closed map; Architecture records each caller
      and its intended profile. Comparison briefings, shared insights, Brain
      and filing analysis plus all three Fast tasks are migrated.
- [x] Support independent profile model/endpoint/credentials/timeout, preserving
      existing `LLM_*` behavior when Deep is unset. Never accidentally forward
      credentials across endpoints. Embeddings stay independent and unchanged.
      Optional `LLM_DEEP_*`, aliases/YAML and Compose forwarding are implemented.
      Partial/invalid configuration is rejected safely; an explicit Deep URL
      never inherits Fast credentials, even for the same endpoint. Resolver and
      opt-in client factory are implemented. Structured-output mode is profile-specific.
- [x] Resolve health checks, model requests, repair/stream/browser deadlines and
      displayed profile/model identity consistently. Configured Deep failures
      must remain explicit, not silently fall back to Fast or trigger escalation.
      Price-only/context comparison briefings now share one profile snapshot for
      transport, health, bounded repair, model identity and announced browser
      deadlines. No comparison prose cache exists. Shared insight integration is
      completed below. All generation callers are integrated; representative
      evaluation was accepted through individual-PR host testing.
- [x] Test backward compatibility, task routing, failure isolation, secret handling
      and cancellation/deadlines; assess usefulness/source fidelity/latency on a
      small representative simple/deep task set with configured models.
      Foundation tests cover configuration, task choices, secret handling,
      explicit endpoint isolation and unchanged legacy embedding requests. The
      comparison operation/browser deadlines and visible identity are covered,
      including configured Deep isolation and default-model compatibility.
      All callers are integrated; on 2026-10-31 the maintainer confirmed quality,
      source accuracy and response times were tested in the individual PRs.
      Comparison integration checks (2026-10-29): 206 focused backend tests,
      106 frontend tests, production build, eight installed-Chrome smoke journeys
      and API/surface/mock guards passed. No live model-quality evaluation ran.
- [x] After maintainer feedback confirmed Deep routing but aseptic prose, add
      an explicit hypothesis contract to both briefing modes: interpretation,
      conditional mechanism, alternative and distinguishing evidence. Keep
      observations separate, require usable pair/source anchors, and expose
      inspectable citations labelled as observed inputs rather than causal proof.
      Initial output budgets increase to 3,200/6,400 tokens within unchanged deadlines.
      Checks (2026-10-29): 233 focused backend tests, 115 frontend tests, production
      build, eight Chrome smoke journeys and API/surface/mock guards passed.
      Chrome exposed a repeated-citation focus bug; citation clicks now always
      refocus their evidence target, covered at desktop and narrow widths.
- [x] Host acceptance of the initial interpretation improvement: after merging
      #233 the maintainer reported “this works better”. The representative cases
      in `docs/wiki/Briefing-Evaluation.md` remain available for further review;
      this feedback does not claim an exhaustive scenario audit or model benchmark.
- [x] Integrate shared stock briefings, Interrogate, market/collection outlooks,
      risk and backtest explanations with Deep, identity, operation/browser
      deadlines and research cache fingerprints. Preserve owner/note-version
      scoping. Health/stream/completion/repair share one model budget; overall
      stream/research GET budget adds 60 seconds for preparation, plus 15 seconds
      browser margin. All cards use the lifecycle; no automatic client replay.
      Native GET/POST compatibility endpoints remain. Failed insights are not cached.
      Checks (2026-10-29): 133 focused backend tests, all 530 frontend tests,
      production build, eight installed-Chrome smoke journeys and API/surface/mock
      guards passed. Chrome covers visible Deep identity, regeneration and an
      interrupted research stream requiring manual retry. After #234 merged,
      maintainer testing confirmed shared insights work as intended.
- [x] Integrate Brain synthesis with one Deep/default profile before retrieval,
      preserved model provenance and no answer cache or embedding/schema change.
      A queued identity/budget event precedes retrieval; an owned producer bounds
      streaming plus same-model fallback and joins cancellation. Overall operation
      allowance is model timeout plus 120 seconds preparation; browser margin is
      15 seconds. Interrupted browser streams require manual retry; Cancel and
      page unmount stop the request. Partial/degraded answers remain unsaveable.
      Brain Log retains the actual model via existing provenance columns; live
      profile metadata is additive. Provider labels reveal no endpoint/hostname.
      Checks completed on 2026-10-30: 127 focused backend tests, all 545 frontend
      tests, production build, ten installed-Chrome smoke journeys and API/surface/
      mock guards passed. New browser journeys cover both widths, model provenance
      in Brain Log saves and interrupted streams without replay or partial saving.
- [x] Brain host acceptance: after #235 merged, the maintainer confirmed it works
      as intended. This records operational feedback, not an exhaustive scenario audit.
- [x] Integrate filing analysis with the selected Deep/default profile, replacing
      the fixed 20-second caller cap. Respect global disable and explicit lexical
      mode; return labelled fallback/reason on failed or invalid model extraction,
      with no Fast substitution. Persist public model/failure metadata atomically
      in a portable companion table while leaving old report columns/catalyst JSON
      intact and historical model provenance unknown. Add an optional ingestion
      lifecycle and shared bounded browser reader without replay; label saved
      model/lexical/legacy states and suppress zero-source heuristic display.
      Checks (2026-10-30): 96 focused backend tests (including SQLite persistence,
      atomic rollback, old-row compatibility and PostgreSQL DDL compilation), all
      551 frontend tests, production build, twelve installed-Chrome smoke journeys
      and API/surface/mock guards passed. No live PostgreSQL rollout/model-quality
      benchmark is claimed. After #236 the maintainer confirmed it works as expected.
- [x] Filing host acceptance after #236: maintainer reported it works as expected.
      This is operational acceptance, not a claim that every fallback was tested.
      Reports remain experimental/global, not private Brain evidence or SEC checks.
- [x] Integrate explicit Fast routing for news sentiment, stock emotion and query
      intent. Freeze one profile across health/generation, bound model calls, expose
      identity and operation budgets through optional browser lifecycles, and retain
      native APIs. Sentiment/emotion caches include Fast configuration fingerprints;
      failed model fallbacks are not cached. Query rate limits use the authenticated
      owner. No automatic Deep escalation or browser replay. Emotion keeps its
      existing five-minute refresh, with automatic failure/focus retries disabled.
      Checks (2026-10-30): 111 focused backend tests, all 553 frontend tests and
      production build, fourteen installed-Chrome smoke journeys and API/surface/
      mock guards passed (477 operations across 87 API families). Browser checks
      cover visible Fast identity for sentiment, emotion and query at both widths.
- [x] Fast host acceptance after #237: on 2026-10-31 the maintainer reported
      it merged and worked as intended. All generation integrations now have
      operational host acceptance; no exhaustive model benchmark is claimed.
- [x] Assess representative simple/deep task usefulness, source fidelity and
      latency before milestone exit/release checks. The cross-task review and
      recorded host findings are in `docs/wiki/Briefing-Evaluation.md`. On
      2026-10-31 the maintainer clarified this was already tested in individual
      PRs and accepted it for release. No numerical timings/benchmark are claimed.
- [x] Consolidated local exit gate on 2026-10-31: `make gate` passed compilation,
      API/surface/mock guards, 1,461 backend tests (one skipped; 76.33% coverage),
      production frontend build and all 553 frontend tests. This is the local
      SQLite gate; clean-install/PostgreSQL checks remain CI responsibilities.
      All fourteen installed-Chrome smoke journeys also passed at desktop/narrow
      widths. These use deterministic provider fixtures, not live model scoring.
- [x] Prepare 2.4.0 backend/frontend/lock and generated API metadata, dated
      changelog, README/wiki and static-site version labels. No dependency,
      embedding or additional schema changes are part of release preparation.
      Post-bump checks: 99 focused backend tests, four frontend identity tests,
      production build, API/surface/mock guards and version consistency passed.
- [x] Release-prep PR #239 passed build-and-test, clean-install and postgres-contract
      and merged at `e8aaddb`. After explicit maintainer authorization, the
      annotated v2.4.0 tag and GitHub release were published on 2026-10-31.
- [x] Reconcile README/wiki/agent handoff with the actual release commit/date.
- [x] Bilingual chapter 20 in `../praderasblog` PR #117 merged and published;
      maintainer confirmed completion. The ES/EN article, dedicated hero and
      content/JSON checks are complete; deployment belongs to the host agent.

No model acquisition/deployment, training, voting/model judges, autonomous
escalation, new evidence or broader thesis-validation features are included.

### v2.5.0 — Technical context for comparison briefings (released 2026-11-02)

Agreed on 2026-10-31. Canonical scope/exit criteria are in
`docs/wiki/Roadmap.md`; v2.4 is released and its article is published.

- [x] Audit current comparison price/sampling paths and define one bounded
      supported technical-evidence contract: provider, price/adjustment basis,
      dates/counts, window, freshness and missing/conflicting input. Keep own
      observations (including crypto weekends) separate from pair-shared dates;
      reject ineligible evidence without blocking the price comparison.
      Implemented as additive per-asset `technical_inputs` in comparison responses.
      Explicit Yahoo provenance, daily/source/quote/timezone metadata and complete
      positive adjusted values must match selected rows. A bounded private source
      copy survives normalization so duplicate/missing/dropped data cannot be
      silently repaired by that layer. Crypto requires contiguous own dates.
      Stable input IDs and freshness/date-shift counts accompany available inputs;
      unavailable legs expose reasons without partial values. This checks observed
      source consistency, not adjustment methodology, sessions or bar completion.
      No new provider call, indicators, UI controls or technical LLM evidence yet.
      See `docs/wiki/Technical-Context.md` for the contract and audit findings.
      Checks: 180 focused backend tests passed, including existing comparison,
      adapter, briefing evidence/context and route behavior. Generated API,
      surface inventory (477 operations/87 families), mock and whitespace guards
      passed. No live-provider quality audit or model inference was performed.
- [x] Add/reuse deterministic 20-close moving-average gap, 20-period return and
      unannualized 20-return volatility with explicit formulas, warm-up,
      units/conventions and unavailable states. Preserve existing drawdown;
      no silent period shortening, mixed raw/adjusted inputs, gap interpolation
      or model-computed indicators.
      Additive `technical_indicators` expose fixed-formula values, exact dates,
      counts, source identity and per-metric status. Return/volatility require
      21 closes; exactly 20 yields a partial set with only the mean gap. Volatility
      is sample standard deviation (ddof=1), in percentage points, not annualized.
      Source quality flags/freshness survive calculation; non-finite arithmetic
      and inconsistent input metadata are withheld. Original technical/drawdown
      fields and briefing evidence projection remain unchanged.
      Checks (2026-11-01): 193 focused backend tests passed, including known
      numeric series, exact warm-up thresholds, raw/adjusted differences,
      own-date equity/crypto windows, finite arithmetic and briefing exclusion.
      Generated API, surface inventory (477 operations/87 families), mock and
      whitespace guards passed. No UI/model/provider inference run is claimed.
- [x] Extend server-owned briefing evidence and validation with explicitly
      selected technical context, bounded local references, coverage and caveats.
      Deep may interpret supplied measures conditionally; citation checks do not
      certify mechanisms or authorize trading signals.
      `context.technical` defaults false and can be the only selected source or
      combine with news/macro. One fresh comparison supplies both prices and
      technical inputs; no second history fetch. Projection rechecks identity,
      windows/provider and recalculated metrics; source defects withhold technical
      context without dropping prices. Metric refs `C#A#T#` require linked `P#`;
      every usable asset must be cited and source-quality groups acknowledged.
      Missing metrics are known only for limitations/unknowns. Existing Deep
      profile, repair/deadline/cancellation and evidence-size cap remain intact.
      Checks: 287 focused backend tests and 115 frontend compatibility tests
      passed, including mixed/partial/zero evidence, exact references, coverage
      repair, all 24 sections, one history fetch per symbol and cancellation/
      timeout cleanup. Generated API/surface/mock and whitespace guards passed.
      No live-provider/model-quality run or technical browser UI is claimed.
- [x] Add default-off browser selection and exact technical evidence inspection;
      preserve profile/deadline/cancellation/repair behavior and the price-only
      path. Optional technical failure leaves available price/news/macro usable.
      The Technical observations checkbox sits beside existing context choices.
      Metric citations focus exact values, dates, formulas and source/quality
      caveats; supporting adjusted closes are expandable. Partial/unavailable
      values stay explicit. Client validation covers scope, identity, conventions,
      windows/history, supporting points and reference/coverage rules using
      backend-generated fixtures. No client-side indicator calculation or
      automated semantic/source-quality verification is claimed.
      Checks (2026-11-02): all 600 frontend tests, production build, sixteen
      installed-Chrome smoke journeys and API/surface/mock/whitespace guards
      passed. New checks use backend-generated complete/partial/unavailable/mixed
      fixtures and exercise scope, metadata/date/reference rejection, citation
      refocus, supporting tables and degradation at desktop/narrow widths.
      Maintainer host testing accepted the workflow as working as intended on
      2026-11-02 after #245; no numerical latency benchmark is claimed.
- [x] Verify calculations and fidelity across normal/flat, split/dividend,
      missing/conflicting/short history and equity/crypto sampling fixtures, plus
      desktop/narrow browser journeys. Record host usefulness/fidelity/latency
      feedback during the individual PRs and carry it into release acceptance.
      Covered by technical input/indicator/evidence fixtures and sixteen Chrome
      smoke journeys; maintainer accepted the completed workflow after #245.
- [x] Run consolidated local exit checks and align release documentation/metadata.
      On 2026-11-02, `make gate` passed 1,517 backend tests (one skipped; 76.81%
      coverage), 600 frontend tests, compilation, production build and API/surface/
      mock guards. All sixteen installed-Chrome smoke journeys passed. Metadata
      is 2.5.0; after the bump, 59 focused backend tests, four frontend identity
      tests, build/guards and version consistency passed. No dependencies or
      schema changed. Local tests use SQLite; PostgreSQL/clean-install run in CI.
- [x] Release-prep PR #246 passed all three CI jobs and merged at `fad1c95`.
      Following explicit maintainer authorization, the annotated v2.5.0 tag and
      GitHub release were published on 2026-11-02. Deployment stays with the host.
- [x] Post-release docs #247 and chapter 21 in `praderasblog` PR #118 merged;
      maintainer confirmed. Blog deployment belongs to the host; no live-site
      publication check is claimed here.

No v2.5 release gate remains. Post-release docs and the article are merged;
v2.6 scope and sequence are agreed below. Local exit checks and
host acceptance are complete; retain them without requesting duplicate tests. Reuse
existing descriptive technical panels; do not turn their broad historical
quality caveats into an open-ended adapter/provider audit. No recommendations,
new providers, private-research/portfolio-wide synthesis or broker execution.
Broader multi-dimensional thesis validation remains later north-star work; v3 is UX.

### Current maintenance — shared structured insight repair

Maintainer reported repeated `InvalidInsightResponse` / invalid section-point
failures using `gpt-6-luna` at a local OpenAI-compatible gateway (2026-11-02).
The gateway is reachable and one synthetic briefing passed the existing schema;
the original point's type/length cannot be recovered from the old generic log.
Do not label this blanket model/stream incompatibility.

- [x] Give stream fallback and the existing one completion retry safe validation
      feedback (field path/type/length), keeping original evidence/model/deadline
      and strict structure/count validation. Log the final failing field without
      raw model or private source text. Reject malformed tone objects/lists
      gracefully. Maintainer questioned the legacy 220-character point limit:
      it is now a writing preference, not a hard rejection rule. Safety ceilings
      are 2,000 chars per summary/point, 160 per title, 16,000 total text and
      64,000 raw JSON; oversized streams close before bounded fallback.
      Checks: 85 focused helper/client/profile/Interrogate/stream tests passed,
      plus API/surface/mock/whitespace guards. The internal generation schema
      reflects the new ceilings; public API, provider settings, dependencies
      and database schema are unchanged.
- [x] Backend repair/length revision #249 merged. Follow-up host feedback on
      2026-11-03 exposed a missed duplicate browser contract: its 600/48/220
      character limits rejected valid longer server results with the generic
      request error. Frontend limits now match the server, including 16,000
      total text characters and Python-style Unicode code-point counting.
      Insight-only NDJSON frames allow escaped Unicode; other operations retain
      their 64,000-character framing cap. A backend test checks the frontend's
      actual limits file against the server constants to prevent drift.
      Checks: all 609 frontend tests, 58 focused backend tests, production build,
      eighteen installed-Chrome smoke journeys and API/surface/mock/whitespace
      guards passed. New browser journeys exercise longer valid briefing and
      Interrogate output, rejection of over-limit data, stale-answer clearing
      and explicit retry at desktop/narrow widths with deterministic fixtures.
- [x] Browser parity fix #250 merged; the maintainer confirmed the original
      issue is fixed. Carry that host acceptance forward.

### v2.6.0 — Technical context across AI research (released 2026-11-05)

Agreed on 2026-11-02; canonical scope/acceptance in `docs/wiki/Roadmap.md`.
Reuse the three v2.5 measures; no additional indicators are required.
Implementation started on 2026-11-03. Sequence: standalone evidence → instrument
briefing/Interrogate → Second Brain → portfolio risk → evaluation/release.

- [x] Generalise the pair-bound technical input/calculation contract into a
      standalone instrument snapshot with explicit lookback/as-of dates and
      sufficient 20/21-close warm-up. Preserve v2.5 comparison compatibility,
      formulas, own dates, provenance, freshness and quality caveats.
      Internal `technical_snapshots.py` request/build/collection models now expose
      requested versus observed own-date windows, safe failures and content IDs.
      One provenance-aware fetch, 15s default / 45s maximum, with cancellation;
      no internal cache, AI consumer, new public route, persistence or migration.
      Bounds come from original timestamps so dropped bad edges stay visible.
      Shared source/calculation helpers preserve v2.5 pair output and pinned IDs.
      Checks: 49 standalone snapshot tests and 246 existing comparison/evidence/
      route/fetcher/synthesis tests passed; API/surface/mock/whitespace guards
      passed. Deterministic fixtures only, no live provider/model run. Foundation
      merged as #251; consumer integrations follow below.

- [x] Give **AI Investment Briefing** relevant instrument-level technical evidence.
- [x] Give **Interrogate this coin** supported, dated crypto technical evidence
      for adversarial thesis review. Applies to stock/index/coin research cards.
      Explicit Generate gathers optional standalone evidence within a 15s budget,
      including fetcher startup, alongside existing facts/news/owned notes.
      Typed `technical_context` on existing GET/stream results supplies exact
      metric references and at most 21 supporting closes. Available metrics must
      be cited; unknown/unavailable refs share the existing selected-model bounded
      repair. Source/model failure keeps honest coverage; browser inspection opens
      exact/repeated refs and clears old prose/evidence on new generation.
      Cache contract/UTC-date keys complement existing model/owner/note versions;
      Regenerate bypasses cache. Direct notes carry effective/recorded timestamps,
      without changing semantic retrieval queries or embeddings. No new route,
      provider, persistence, indexing or portfolio/Brain integration in this slice.
      Checks: 158 focused backend tests, all 644 frontend tests, production build,
      twenty installed-Chrome smoke journeys and API/surface/mock/whitespace guards
      passed. Backend-generated complete/partial/unavailable/zero/crypto fixtures
      anchor client validation; browser checks use deterministic sources/models.
      Consumer slice merged as #252; its separate model-quality verdict was not
      recorded before overall release approval. No numerical benchmark is claimed.
- [x] Give **Portfolio AI Risk Assessment** holdings-level technical context with
      explicit coverage/relevance. Optional default-empty selection of at most
      three positive-quantity held symbols, validated against the authenticated
      portfolio before market/model work. Recorded lot quantities and known/
      unknown cost currencies provide position context, without value weights,
      valuations/FX or technical risk aggregation. Symbol-count coverage and
      per-holding H#.# refs inspect the same exact three observations. Missing
      portfolio risk metrics do not block selected technical evidence. Shared
      cancellable 15s batch, same Deep/default profile/deadline/reference repair;
      source/model failures retain honest coverage. Scope/holdings/metric changes
      clear/cancel old analysis; versioned loading ignores late prior-portfolio
      analytics. Risk inputs are typed and bounded at 32,000 serialized JSON
      characters without slicing; client-supplied metrics remain distinguished
      from server-owned position evidence. No new provider, indicator, route,
      persistence, indexing or migration. #255 merged; the maintainer confirmed
      the Portfolio workflow works as intended. Checks: 186 focused backend, all 681 frontend, production build,
      22 existing Chrome journeys plus two new desktop/narrow portfolio journeys
      after fixing an unrelated attribution fixture; API/surface/mock guards.
      Backend-produced fixtures anchor browser contracts. No live provider/model
      quality claim; evaluation/release closure remains open.
- [x] Give **Second Brain** bounded relevant-symbol selection and current
      technical observations alongside matching private research. Explicit
      default-empty scope of at most three unique symbols; no ticker inference,
      private source/ranking/embedding changes or automatic indexing. One 15s
      batch, up to three collectors, with cancellation and skipped/partial/
      unavailable coverage. Separate private [n] and per-asset [T1.1] references;
      preserve note dates versus current snapshots, horizon limits and unknown
      historical knowledge. Require private and usable per-asset citations with
      bounded same-profile repair; exact browser inspection checks final capture
      consistency and never replays inference. Explicit Brain Log saves retain
      evidence as captured via nullable JSON migration 0018 (no default/backfill,
      old-row rewrite or destructive downgrade); private rechecks never refresh
      markets. Reviewed promotion adds dated capture footnotes and relabels local
      refs before creating a separate Note. Initial implementation merged as
      #253, followed by the accepted #254 correction below. Checks: 157 focused backend tests; all 662 frontend tests;
      production build; twenty existing Chrome smoke journeys plus two new
      desktop/narrow Brain save/reopen/inspection/promotion/degradation journeys;
      API/surface/mock/whitespace guards. Deterministic fixtures only, no live
      model/provider or local PostgreSQL acceptance claimed. Disposable PostgreSQL
      CI now runs memo API/ownership contracts and checks the nullable column.
      #253 merged. Host feedback showed missing private matches incorrectly
      skipped explicitly selected technical evidence. Follow-up: collect selected
      history with enabled generation even for no matches, an empty index or
      failed query embeddings. Clearly label the private gap; preserve failed
      search versus missing notes in prompts. Private citations are required only
      when supplied; per-asset technical reference rules and invented-reference
      rejection remain. With neither evidence type usable, skip synthesis.
      Technical-only answers retain inspectable/savable evidence and an explicit
      short-window/long-term investment limitation. No new schema or migration.
      Follow-up checks: 85 focused backend, all 664 frontend, build, four Brain
      Chrome journeys and API/surface/mock guards; no live model quality claim.
      #254 merged; maintainer confirmed the issue fixed, including stable manual
      Add after suggestion help disappears on blur. A deterministic browser
      regression now waits for the helper state and verifies selected chips.
      Carry this host acceptance forward; do not reopen that resolved issue.

Audit current inputs per workflow and reuse v2.5's bounded source/calculation
contract where applicable. Keep exact values/units/dates, freshness/provenance,
unavailable states and quality caveats inspectable; preserve existing usable
inputs, Deep routing, owner scope, deadlines/cancellation and failure handling.
- [x] Verify automated shared contracts and all four workflows: missing/short/
      stale history, bounded scope, cache freshness, inspection/citations and
      cancellation. Consolidated post-bump gate: 1,667 backend passed, one skipped,
      77.29% coverage; all 681 frontend tests; production build; API/surface/mock
      guards; all 24 Chrome journeys with one worker; Compose config validates.
      Disposable full-chain SQLite legacy upgrade/rollback/re-upgrade passed.
- [x] Record the maintainer's #254 Brain-fix and #255 Portfolio acceptance.
      Preserve its scope: #252 is merged but has no separately recorded model
      quality verdict. Fixtures are not a live quality/latency benchmark.
- [x] Prepare 2.6.0 metadata, dated changelog, README/wiki/limitations, migration
      guidance and release verification ledger before publication, recorded below.
- [x] Complete release review: the maintainer merged #256 and explicitly
      authorized publication. Preserve scoped host acceptance; no independent
      source/model-quality or numerical latency benchmark is implied.
- [x] Release-prep CI passed build-and-test, clean-install and postgres-contract.
      #256 merged at fccb6b3; annotated tag and public GitHub release v2.6.0 were
      published and verified on 2026-11-05. No release gate remains.
- [x] Prepare post-release README/wiki/changelog/agent reconciliation for review.
      Correct publication date from Nov 4 preparation to Nov 5 without retagging.
- [x] Merge post-release docs #257 and bilingual chapter 22 (`praderasblog` #119).
      Deployment/publication to the running host belongs to its agent.

No extra indicators, longer-horizon trend expansion, volume/liquidity feeds,
portfolio correlation/risk engine, new provider, historical reconstruction,
trading signal or broker execution is included. PR boundaries follow reviewable
changes, not a fixed count. The layout audit leads into a dedicated future major frontend overhaul.

Unchecked evidence-ledger entries below remain later candidates unless the
bounded v2.3/v2.4/v2.5 sequence explicitly includes them.

### v2.7.0 — Filing-grounded comparison briefings (released 2026-11-09)

Started 2026-11-06. See `docs/wiki/Roadmap.md` for the bounded scope and
`docs/wiki/Fundamentals-Briefing-Contract.md` for the source audit and sequence.
SEC evidence collection, checked synthesis and browser integration are implemented and accepted. Release publication is complete.

- [x] Audit SEC/FMP coverage, metric identities, units, fiscal periods, dates,
      conflicts and revision limits. Start with SEC duration facts; the current
      FMP/Yahoo PIT projection lacks units, fiscal start and accession.
- [x] Define an internal version-1 SEC projection with exact concept/unit/duration
      grouping, full-set conflict checks before 8-group/3-disclosure output caps,
      packet-local references, generated filing links and a fingerprint including
      omitted eligible records. Withhold conflicting values/metadata; preserve
      missing coverage and failure states. Retrieval is not historical availability,
      and later accessions do not establish revision order. Regression tests cover
      conflicts beyond inspector caps, identity, dates, scope and determinism.
- [x] Connect explicitly selected fundamentals to bounded per-symbol fetching
      and a versioned pair-linked context envelope. One aggregate fetch per unique
      symbol covers all exact pair windows; no-window pairs skip collection.
      Keep nested filing snapshots intact and map local F# to outer C#A#F#.
      Preserve cancellation and configuration/coverage/provider failures under
      shared 3-source/12s-per-source/40s-context budgets. Regenerate exposed API
      docs. The original evidence-only restriction is lifted by checked synthesis.
- [x] Integrate selected filing evidence into synchronous/streaming comparison
      synthesis. Only available mapped groups with linked pairs can support
      context/hypotheses; require each usable asset to contribute evidence and
      disclose asset/conflict/truncation limits. Preserve exact concepts, units
      and durations; prompt against inferred revisions, historical knowledge,
      growth/valuation calculations and causal verdicts. Extend safe repair refs
      through C30/F8; keep Deep routing, one repair and existing ceilings/deadlines.
      Test mixed/maximal sources, gaps/conflicts, safe repair, failed-model evidence
      retention, user-JWT auth and cancellation of collection/inference.
- [x] Add opt-in browser SEC filing facts, alone or with other selected sources.
      Match strict client validation to version-2 identity/count/reference rules,
      numeric conflicts, official links and asset/limitation coverage. Citation
      buttons focus exact groups with original concepts/units, fiscal periods,
      filing/retrieval dates, accessions and omitted/conflict counts. Distinguish
      missing configuration, unsupported scope, empty checks and provider failures;
      retain validated evidence on model failure. Scope/selection changes cancel
      and discard late work. Server-generated fixtures are reproducible with
      `PYTHONPATH=. backend/.venv/bin/python -m backend.tests.generate_filing_briefing_fixture [--check]`.
      Component/protocol and desktop/narrow browser tests cover the journey.
- [x] Complete implementation review and maintainer acceptance: PRs #259–#262
      are merged; the maintainer confirmed #262 as merged and tested. Preserve
      that acceptance without inventing source/model-quality or latency benchmarks.
- [x] Prepare 2.7.0 metadata, Nov 9 changelog, README/wiki/agent updates and
      consolidated verification ledger. Post-bump gate: 1,739 backend tests
      (one skipped; 77.54% coverage), 730 frontend tests, build and guards; all
      26 Chrome smoke journeys pass. Compose, fixture parity and version checks
      pass. No DB migration or new deployment setting.
- [x] Release-prep #263 passed all three CI jobs and merged as `4bc03cf`.
      Following explicit maintainer authorization, tag and public non-prerelease
      v2.7.0 were published/verified on 2026-11-09. No release gate remains.
- [x] Prepare post-release README/changelog/wiki/agent reconciliation for review.
- [x] Post-release docs #264 and bilingual chapter 23 (`praderasblog` #120)
      are merged. Deployment/publication remains with the host agent.

New providers, broad regional expansion, full historical archives, technical
thesis validation and frontend overhaul are outside this milestone. Remaining
v2 evidence ideas do not automatically become compulsory sub-releases.

### Stock-detail candle refresh correction — 2026-11-14

- [x] Fix StockDetail and shared realtime history guards dropping in-place OHLCV
      corrections at unchanged row counts/timestamps. Keep stable references only
      for identical normalized values and session metadata.
- [x] Preserve known open/extremes/volume when a legacy streaming aggregate starts
      within a seeded candle. Do not sum overlapping volume totals; partial stream
      coverage is not full-period traded volume.
- [x] Regress flat quote-only daily bars replaced by full history, interior/session
      corrections, identical-reference stability, page-to-chart forwarding and
      mid-candle streaming overlays. Production build and all 734 frontend tests
      passed (125 files). PR #268 merged; maintainer retest reported the same
      issue. These guards were real defects but insufficient to resolve it.
- [x] Follow up on confirmed BTC-USD / 1h / unchanging hover. Read-only running
      endpoint inspection reproduced a flat zero-volume quote at 10:36:33 after
      its real 10:00 period. Coalesce recognizable off-grid Yahoo quote tails into
      an existing fixed UTC crypto candle; preserve open/volume, update range/close.
      Drop a quote for a missing period without inventing an open or switching
      to differently grained fallback. Leave CoinGecko/weekly/monthly behavior.
- [x] Select one complete OHLCV source in StockDetail: crosshair before latest.
      Forward selected candle volume, clear on scope change and restore latest
      through the current callback on chart leave. Unknown volume stays unknown.
- [x] Replay the captured running BTC payload through normalization. Pass 30
      focused backend tests, all 737 frontend tests (125 files), production build
      and generated API check. Both installed-Chrome crypto stock-detail smoke
      journeys pass, including a real hourly hover/leave regression.
- [x] Harden #269's browser regression after its three-candle pixel scan failed
      in CI despite passing locally. Target Lightweight Charts' upper interaction
      canvas, populate a fitted 40-candle history, hold Date/tick/fixture times
      consistent across hour boundaries, and retry assertions on all five actual
      displayed OHLCV values after one stable hover. Keep leave/latest assertions.
      Five stress runs passed at 6x CPU throttling; temporary throttling was removed
      and the full 27-test installed-Chrome smoke suite passed with one worker.
      The original scan also passed locally under throttling, so the precise CI
      timing/coordinate sequence was not reproduced. This follow-up changes tests
      only; it preserves the production candle/hover fixes and their expectations.
- [x] Maintainer confirmed "that fixed it" and authorized continuing after #269
      merged at `cf03cf4`. Carry this deployed-view acceptance forward.

### v2.8 planning — Durable news and sentiment evidence

Maintainer requirement agreed 2026-11-11: news and sentiment used as references
must remain durable for a retention period so an analysis can be revisited with
its original evidence. The proposed headline-sentiment increment must include
this foundation. Storage, scoring/review, Deep integration and the agreed
90-day retention lifecycle are implemented; maintainer release review remains. See `docs/wiki/Roadmap.md` and
`docs/wiki/News-Evidence-Contract.md` for the contract and boundaries.

- [x] Audit existing ingestion/live/cache paths and baseline/Fast scoring. Record
      truncation, URL uniqueness, missing method/time and implicit target gaps in
      `News-Evidence-Contract.md`; preserve legacy scores without invented provenance.
- [x] Add initial owner-scoped exact-text/assessment contracts and insert-only
      storage helpers, with UUID records, versioned payloads, exact-input hashes,
      independent capture/scoring/recording times and composite ownership FK.
      Additive `0019_news_evidence` preserves legacy data and rollback research.
      SQLite round-trip/migration/ownership and PostgreSQL DDL tests pass locally;
      actual PostgreSQL round-trip/owner-FK coverage is added to the guarded CI lane.
      Foundation PR #266 is merged. Existing ingestion/scorers are not wired to
      those tables. No automatic cleanup runs.
- [x] Agree an explicit configurable unreferenced retention window: 90 days
      (maintainer decision 2026-11-17), with `0` disabling expiry. Keep evidence
      pinned while a saved analysis references it; define expiry, shared-reference
      release and owner-authorized deletion/missing-source behavior.
- [x] Finish explicit text/assessment integration into comparison captures.
      Durable scoring/review and selected retained Deep follow-ups are implemented
      below. Preserve original methods/model/prompt/context and scoring times;
      each new analysis embeds selected evidence, never overwrites the source.
- [x] Add explicit JWT comparison capture/list/reopen/delete APIs (PR #267 merged). Retain complete
      bounded evidence/result or typed failure, normalized selectors, public model
      identity and exact dispatched JSON bodies including augmentation, client
      format/token retries and repair; never credentials/settings. Reopen uses DB
      only. `0020_comparison_captures` is additive/rollback-retaining. Captures hold
      evidence inline and do not yet reference text/assessment rows. No automatic
      expiry; legacy generation/browser paths stay ephemeral. Locally 305 focused
      tests pass (three PostgreSQL-only checks skipped), with a new actual migrated
      PostgreSQL JSON/ownership/deletion contract in the guarded CI lane.
- [x] PR #270 merged: browser generate-and-save with cancellable progress and a
      commit-confirmed receipt. Temporary generation remains available. List,
      paginate, reopen original scope/evidence/result, inspect citations and
      original dispatched inputs, and confirm deletion. Reuse the same evidence
      renderer; reopening performs no market/model work. Retention stays explicit.
      Abort and ignore late save/list/detail responses on scope changes; recover
      ambiguous completion via saved list, never an automatic model retry.
      List SQL projects selection/summary fields instead of full JSON envelopes.
      No schema/settings/provider/dependency or API-key changes.
- [x] Verify 310 focused backend tests (three guarded PostgreSQL checks skipped),
      all 756 frontend tests/127 files, production build, API/surface/mock guards
      and 29 installed-Chrome smoke journeys. Saved price/context reload, citation
      inspection, plain-text input display and deletion pass at desktop/narrow
      sizes; final pagination refresh was rechecked on both new browser journeys.
- [x] Add captured-input reruns versus separately linked current-data refreshes.
      JWT-only `/{id}/rerun/stream` reuses the last actual dispatched request,
      including repair/schema/format/token settings, changing only the model to
      current Deep. One checked completion, no new prompt augmentation, repair,
      token/format fallback or market collection. Fresh `/{id}/refresh/stream`
      collects current evidence for the saved selection using current prompts.
      Both create immutable independent children with parent ID/hash/generation
      time/request-index lineage; deleting a parent keeps children usable.
      Empty strict request bodies prevent browser-supplied prompts or provenance.
      Integrity/ownership/format checks precede streaming. Raw original evidence
      is preserved; typed model failures retain no partial prose. If a rerun
      stops before dispatch, its prepared request remains independently usable.
      Browser actions disclose current Deep behavior, progress, cancellation and
      source linkage. Original disabled/no-request captures offer refresh only.
      No migration, provider, settings, dependency or API-key scope changes.
      Model aliases/nondeterminism limit equivalence. API/wiki docs are updated.
- [x] Verify 325 focused backend tests (three PostgreSQL-only checks skipped),
      all 766 frontend tests/127 files, production build and API/surface/mock
      guards and all 31 installed-Chrome smoke journeys. Desktop/narrow saved
      follow-up journeys cover exact scope, current
      model, both lineage kinds, original preservation and deleted-source review.
      The guarded PostgreSQL contract now checks lineage JSON projection and
      child survival after parent deletion. PR #272 is merged.
- [x] Implement explicit durable selected-headline scoring APIs using existing
      evidence tables. POST `/{capture_id}/sentiment` selects 1–10 owned saved
      headline citations and exact news-group target symbols. Reject browser text,
      invalid/duplicate references, unsupported evidence and integrity failures
      before scoring. Deduplicate exact selected source/target pair copies while
      retaining all selected citation IDs. No live article fetch or legacy-score
      promotion. Atomically retain text plus separate deterministic keyword-tone
      and Fast asset-implication assessments; model failures remain failed with
      no fabricated neutral, baseline fallback or confidence. Missing verdicts
      remain explicit alongside valid ones. Current comparison results are unchanged.
      Preserve exact batch prompts/schema/targets, public profile, actual dispatched
      bodies/times and original scoring times through owner/profile/context cache
      hits. Cache TTL15min is not evidence retention; cache I/O bound2s. GET source
      sentiment pages and `/api/news/evidence/{snapshot_id}` return raw retained
      payloads without providers/models; deletion of source does not hide records.
      The synchronous POST may finish after a client disconnect; list before
      manually retrying an ambiguous reply. No migration, old-row rewrite,
      provider/dependency/API-key changes or cleanup. UI/Deep integration is next.
- [x] Verify 370 focused research/scoring tests plus 57 legacy news/auth tests,
      API generation check, surface inventory (487 operations/87 families), mock
      and whitespace guards. Three PostgreSQL-only tests remain in guarded CI;
      extend that lane with nested origin JSON filtering and owner-only reads.
      No frontend behavior changed in that slice. PR #273 is merged.
- [x] Add saved-headline selection/review in Market Context saved briefings. Explicit
      1–10 reference/target checkboxes use saved text, not current live page data.
      New JWT `/sentiment/stream` shares synchronous scoring/storage, Fast budget
      and cancellable post-commit lifecycle. Reject invalid scope before headers;
      discard late receipts on cancellation/scope change and recover ambiguous
      acknowledgement through retained history, never automatic model retry.
      New JWT `GET /api/news/evidence` exposes paginated owner history; review
      works without a source and after source deletion. A current saved-run filter
      can widen to all retained observations. Inspection shows original text,
      truncation/scope/dates, source ID/hash/citations, methods/model, independent
      tone/asset outcomes, failed verdicts, cache reuse and escaped batch inputs.
      Tone labels become positive/negative/neutral; no combined sentiment signal
      or confidence is invented. Client receipts check exact selection/source and
      dedup coverage. Parent mutation controls disable during scoring; closing
      remains available. Source deletion confirms independent assessments remain.
      No migration/settings/provider/dependency/API-key change; Deep is not wired.
- [x] Verify 373 focused backend tests (three PostgreSQL-only skipped), all 795
      frontend tests/129 files, production build, all 33 installed-Chrome smoke
      journeys and API/surface/mock/whitespace guards (489 operations/87 families).
      Extend guarded PostgreSQL history ownership coverage. Desktop/narrow journeys
      verify selection, reload, original inputs, cache/failures, deleted-source
      history and no horizontal overflow. Pin the existing Hermes Node path for
      local browser runs if the Homebrew node/simdutf installation is inconsistent;
      no repo/host runtime repair was needed. PR #274 is merged and tested; carry
      maintainer acceptance forward.
- [x] Integrate selected retained sentiment with checked Deep interpretation:
      one to five snapshot observations, one version per headline/target, exact
      source/owner/text/hash/method/target checks before streaming. Freeze original
      market context; no provider collection or Fast scoring. Envelope v3 R# refs
      require source/pair matching, completed-method consideration and limitations
      for every selected method. Failures/disagreements stay independent; do not
      pool scores, invent neutral verdicts or claim market-wide sentiment.
      Save a separate linked child with complete original scoring inputs and
      retained references, preserving originals. Reopen/rerun stays self-contained
      after source deletion; fresh refresh omits old opinions. No migration.
- [x] Verify all 1,898 backend tests (three PostgreSQL-only skipped), all 825
      frontend tests, production build and all 37 installed-Chrome journeys;
      API/surface (491 operations/87 families), mock and whitespace guards pass.
      Extend native PostgreSQL JSON/ownership coverage in the guarded CI lane;
      add deterministic server/browser fixture generation and parity checks.
- [x] Maintainer confirmed Deep sentiment integration PR #282 merged. Preserve
      that acceptance; configured-model quality is not a calibrated benchmark.
- [x] Implement configurable retention/expiry, shared-reference protection,
      owner bundle deletion and missing-source UX with short writer locks.
      Preserve saved runs and embedded evidence. No schema migration/backfill.
- [x] Validate lifecycle age/cache recording, protected/shared/foreign references,
      bounded cleanup, worker delay/shutdown, SQLite save/prune races and a Deep
      selection removed during generation. Add native PostgreSQL coverage to the
      guarded CI lane. Full suites: 1,914 backend passed/three skipped, 830 frontend
      passed, build and 39 installed-Chrome journeys passed.
- [x] Maintainer confirmed retention PR #283 merged. Begin release validation and
      documentation/version preparation for 2.8.0; preserve prior host acceptance.
- [x] Release-prep PR #284 passed all three CI jobs and merged at `61599bc`.
      With explicit authorization, publish and verify annotated tag/public release
      v2.8.0 on 2026-11-18. No v2 release gate remains.
- [x] Reconcile post-release README/wiki/changelog and external-agent context.
- [x] Maintainer confirmed post-release docs #285 and bilingual chapter-24
      blog #121 merged; v2 close-out complete. Deployment stays with the host agent.

Replay means recovering original evidence/results and enabling a new run from
those inputs, not promising identical LLM prose. The agreed 90-day retention,
expiry/deletion policy and cleanup are implemented above.
Explicit scoring/comparison integration is implemented above. The storage foundation
performs no production operations during development; normal upgrade applies its
additive migration.

### Compact Home history adjustment notices

- [x] Maintainer confirmed #280 reconstruction works. Replace the verbose legacy
      warnings with one collapsed summary; retain details on demand and keep
      active input errors/FX warnings visible. No accounting/API changes.
      Verify 24 focused frontend tests, production build and desktop/mobile
      disclosure expansion/collapse in the existing Home journeys.
- [ ] Maintainer review of the compact notice presentation.

### Legacy opening inventory reconstruction

- [x] After deployed #279, handle remaining development-era add/remove quantity
      differences with explicit non-cash opening adjustments for legacy symbols
      only. Anchor current shares minus net recorded in-window trades. Return
      original/estimated opening shares and signed deltas; Home displays them.
      Preserve all in-window trades, reject negative required opening balances
      and remaining chronological oversells, keep new/undated holdings strict.
      No stored holdings/transactions, synthetic trades or cash movements.
- [x] Verify 48 backend checks, 23 focused frontend tests, production build, both
      Home browser widths and API/whitespace guards. Cover positive/negative
      adjustments, imported holdings, subsequent sales, synthetic multi-symbol
      legacy artifacts, unchanged cash and invalid recent inventory scenarios.
- [ ] Maintainer review and deployed-data validation.

### Legacy add/remove history compatibility

- [x] Per maintainer authorization after deployed #278, ignore unmatched sale
      rows before the 30-day window, including proceeds and fees. Return explicit
      excluded-row identities and render warnings; disclose cash divergence from
      current accounting. No stored transaction is changed. Keep matched sales,
      in-window oversell errors and final quantity reconciliation.
- [x] Verify 42 backend checks, 22 focused frontend tests, production build, both
      Home browser widths, generated API and whitespace checks. Cover excluded
      unknown-currency rows, unchanged input records, matched sales, mismatch
      failures, window-boundary failures and visible exclusions at both widths.
- [ ] Maintainer review/deployed validation of the legacy compatibility path.

### Actual Home portfolio history — explicitly authorized follow-up

- [x] Replace Home's current-basket comparison with a separate owned, JWT,
      read-only 30-day ledger history API. Replay all recorded cash/trades/fees/
      dividends, including sold positions; a new purchase cannot reset history.
      Reuse shared transaction/fee FX accounting, use daily security FX and carry
      only prior native closes (maximum seven days). Reconcile quantities before
      fetching; expose missing inputs/mismatches rather than infer records.
- [x] Label reconstruction approximate. Document opening-cash and end-of-day flow
      assumptions, current-ledger/provider revisions, lack of corporate-action
      replay and short/new portfolio coverage. Keep raw NAV distinct from the
      flow-adjusted return index and preserve NAV if a benchmark/index fails.
- [x] Restore Portfolio HQ's sparkline from reconstructed NAV; add a daily
      cash/holdings/value/external-flow/source-date inspection table. Preserve
      failed-refresh clearing, single-flight polling and scope invalidation.
      Existing Manager risk/benchmark endpoints keep their current-basket scope.
- [x] Verify 65 backend checks, all 817 frontend tests, production build and
      all 35 Chrome smoke journeys; API/surface (490 operations/87 families),
      production-data and whitespace guards pass. History cases cover closed
      positions, new purchases, cash flows, dividends, separate fee currencies,
      daily FX, missing/future prices, quantity gaps and owner/read-only access.
- [ ] Maintainer PR review and deployed-data validation.
      No production queries, database writes/migration or claimed retained NAV.
      This authorization supersedes the Home reconstruction deferral below.

### Home portfolio history correctness — separate fix

- [x] Trace the misleading 30D graph to hard-coded sample points, stale state after
      failure, older-window fallback, end-value rescaling and independently drawn
      axes. Resolve the primary portfolio ID before requesting existing analytics;
      remove fabricated fallback and the false net-liquidation sparkline.
- [x] Plot shared dated observations from exactly the last 30 UTC calendar days;
      sort/deduplicate, withhold conflicting dates, and filter both lines jointly.
      Rebase both series to 100 on the same first shared date, with one scale.
      Display primary scope/name, actual dates/count, benchmark and base currency,
      current-open-holdings methodology and missing/degraded input reasons.
      Empty/failed/partial/unsupported history has no curve, not old/sample data.
      Separate historical endpoint from retrieval-check time; no live-sync claim.
      Single-flight polling and request invalidation prevent scope/result races.
- [x] Verify all 814 frontend tests/130 files, production build, production-data
      and whitespace guards, and all 35 installed-Chrome smoke journeys. New
      desktop/narrow journeys cover actual primary ID, divergent ending returns,
      failed-refresh clearing, missing FX, old-window rejection and recovery.
      No backend/API/schema/settings/provider/dependency or DB changes.
- [x] Harden #275's Home browser clock test after CI timed out at both widths.
      Pause fake time before navigation, fast-forward one polling interval at a
      time and wait for request count plus UI state. Verify five total history
      requests. Avoid replaying all timer/animation ticks with `runFor`; do not
      raise timeouts. Six repeated width-specific tests and all 35 full smoke
      journeys pass locally after correction; production code is unchanged.
- [x] PR #275 is merged. Preserve the existing explicit
      limitation: current-open-holdings analytics are not cash-flow-adjusted
      transaction-ledger/NAV performance. Full reconstruction remains deferred;
      do not conceal this by relabelling an indexed basket as account wealth.

### Portfolio daily history alignment — Home follow-up

- [x] Diagnose the reported sole `benchmark_history_unavailable (^GSPC)` issue.
      The route is user-owned, not the retired shared portfolio. Reproduce valid
      crypto midnight and index 14:30 UTC bars being erased by exact-timestamp
      reindexing. Normalize daily Yahoo bars to UTC dates; keep intraday timestamps
      and existing FMP daily labels, past-close carry-forward and no future fill.
      Do not substitute SPY, a different provider or guessed currencies.
- [x] Add regressions for Yahoo/FMP combinations, weekend history, no future fill,
      UTC day rollover, intraday preservation and genuinely absent benchmark data.
      Verify 70 relevant backend tests, 29 Home frontend tests, production build,
      both Home browser journeys, generated API, production-data and whitespace
      guards. Add daily-calendar disclosure to Home and documentation. No schema,
      dependency/settings/accounting change or production database operation.
- [ ] Maintainer review/deployment check of the daily-alignment fix. Local source
      fixtures reproduce the exact error; direct inspection of the live instance
      was unavailable. Keep full transaction-ledger/NAV performance deferred.

### CI browser runner compatibility — #276 follow-up

- [x] Pin only `build-and-test` to `ubuntu-24.04` after moving `ubuntu-latest`
      selected 26.04 and Playwright 1.58.2 failed before installing Chromium.
      Validate YAML and unchanged other job semantics; inspect the locked SDK's
      Ubuntu24 dependency table and successful Linux-target install dry-run.
      No dependency upgrade, skipped test, altered Node/Python or other runner
      changes. Actual Ubuntu dependency installation remains a hosted CI check.
      Record the pin and upgrade boundary in Releasing; update the open #276.

### Benchmark seed before holdings window — follow-up to merged #276

- [x] Reproduce the still-reported benchmark error when the whole current basket
      begins after the benchmark's last session. Resolve prior closes in the
      original source series; do not remove Friday before filling a weekend
      basket. Keep past-only daily labels and current quantities/FX/ownership.
- [x] Add per-point benchmark_as_of and optional coverage bounds. Distinguish no
      prior close from absent history. Home exposes source dates and unavailable
      coverage, rejects benchmark closes outside its 30-day window, and still
      requires two observations. Return null alpha/tracking error with fewer than
      two paired returns; fix Portfolio Manager's missing-as-zero display. Update
      API schema/types/generated reference. No database migration is required.
- [x] Verify 78 backend tests, all 818 frontend tests/131 files, production build,
      all 35 Chrome journeys and API/surface/mock/whitespace guards. Regressions
      exercise weekend-start raw-provider history, no future-date backfill,
      one/two-point serialization, source dates, stale quotes and coverage UX.
- [x] #277 is merged/deployed: the maintainer confirms the chart now appears.
      The two-day coverage exposed its current-basket limitation and led to the
      separately authorized ledger reconstruction above. Keep the CI OS pin.

### v2 evidence implementation ledger — shipped work and later gaps

The completed entries below shipped in v2.0/v2.1. Unchecked entries remain later
v2.x candidates; they are not additional v2.2 gates. The bounded briefing scope
above does not authorize unsupported causal or historical explanations.

- [x] Add an experimental, authenticated comparison API for one anchor and
      selected market proxies. It aligns daily closes by shared UTC dates,
      reports the actual window/coverage/freshness, and leaves unavailable
      histories explicit instead of fabricating a cross-market signal.
- [x] Add a contextual browser comparison journey from equity and crypto
      research. The user can choose one anchor and up to six proxies across
      1/3/6-month windows; the page shows dated, pairwise returns, overlap,
      current/stale/unavailable states, and source/FX caveats. Host testing
      confirmed the initial function. Instrument-search suggestions for
      anchor/proxy symbols and quick-add/remove proxy choices followed UX feedback;
      keep the comparison math experimental and price-only while wider evidence
      coverage matures.
- [ ] **Later v2.x, not a v2.0 gate:** Extend from price co-movement into
      cross-market explanation only when
      fundamentals, macro, sentiment, and technical evidence have their own
      freshness/provenance contracts. Do not infer causation from correlated
      price moves or treat native-quote returns as FX-normalized performance.
  - [x] Tighten the existing point-in-time fundamentals ingestion prerequisite:
        source-reported filing/acceptance dates cannot precede the fiscal end,
        missing/invalid dates are never replaced with ingestion time, FY annual
        estimates use the annual lag, and dated fiscal ends take precedence in
        as-of snapshots. Estimated dates remain explicitly marked. This does
        not verify historical revisions or source coverage.
  - [x] Add an on-demand fundamentals release-candidate panel for each pair's
        observed window. It fetches current provider records, retains only
        source-reported filing/acceptance dates and a bounded metric set,
        reports no-usable-records or per-symbol feed failure, and never treats
        estimated dates or current snapshots as historical evidence. Values
        retain provider units and are not cross-issuer comparisons.
  - [x] Withhold conflicting numeric values for the same source-dated metric,
        fiscal period, and provider instead of silently taking the first
        candidate. Report conflict counts and identities separately; conflicting
        current-fetch rows are not verified historical revisions.
  - [x] Add an explicit, owner-scoped append-only capture foundation for
        source-dated current-fetch candidates. Store the terminal's UTC retrieval
        time, all distinct eligible values (including conflicts), status, and a
        stable content hash; list/read and explicit owner deletion stay scoped.
        No old provider vintages are backfilled, and capture does not assert
        market knowledge before the terminal observed the records.
  - [x] Add an explicit browser capture/review journey from each available
        comparison's fundamentals panel. Saving fetches current eligible records
        across dates rather than archiving the bounded panel response. Show the
        owner's recent captures and original values, including conflicting or
        failed/empty observations, without implying historical market knowledge.
  - [x] Add a versioned, owner-scoped terminal-observation as-of lookup. It
        selects the latest retained capture at or before a timezone-aware
        requested instant, including failed/empty fetches instead of silently
        falling back to an older success. Deletion can remove past observations;
        no retained capture does not prove none ever existed. This is not a
        provider vintage or market-knowledge timeline.
  - [x] Compare two retained owner captures of the same symbol by source-dated
        metric identity and complete observed value sets. Show only-in-earlier,
        only-in-later, and differing-value sets in the API and browser. Failed
        or empty captures are not comparable; observed differences are not
        verified provider revisions, retractions, or new market disclosures.
  - [ ] **Later v2.x:** Establish a versioned/revision-aware fundamentals evidence contract
        and tested historical coverage before using these candidates to explain
        old price moves or asserting what was known at a past point in time.
    - [x] Add a separate, opt-in SEC Company Facts API for exact US ticker/CIK
          matches and accession-tagged US-GAAP filing facts. It preserves filed
          date, fiscal period, form, concept, unit, and value, but current SEC
          aggregation is not a complete archived vintage or revision sequence.
    - [x] Expose SEC filed facts on demand in the browser for each symbol inside
          the pair's observed window, independently of FMP candidates and
          captures. Show identifiers, units, bounded coverage, and distinct
          configuration, mapping, and provider-failure states.
    - [x] Group differing SEC values only by exact standard concept, unit, and
          fiscal start/end, across all eligible facts before display caps.
          Retain accession/date/form for each bounded disclosure, flag multiple
          values within one accession, and never label a group a verified
          amendment, revision, or historical market-knowledge sequence.
    - [x] Add a separately triggered SEC recent-submissions cross-check for
          displayed accession/form/filed-date claims. Match only the current
          recent index, keep absent/ambiguous/mismatched claims distinct, and
          leave filed facts visible if this additional provider request fails.
    - [x] Extend the opt-in cross-check to at most three SEC-declared continuation
          files selected by claimed filing date. Keep uncovered, absent, ambiguous,
          and mismatched claims distinct; older files beyond the cap and historical
          dissemination remain unverified.
  - [x] First news-provenance prerequisite: live news parsing and background
        ingestion no longer invent a publication date when the source omits or
        corrupts one. Undated rows are skipped; previously stored rows are not
        retroactively verified.
  - [x] Add an on-demand, dated-headline context layer with source links and
        explicit retrieval/coverage limits. It checks current keyless feeds for
        each symbol inside the selected pair's actual overlap window, reports
        partial feed failure, and never treats headlines as causal attribution
        or a complete historical archive.
  - [x] Identify the selected history path for each symbol in the observed
        comparison, including which adapter won failover, and leave the path
        unknown when there is no usable history. This is not, by itself,
        end-to-end feed identity.
  - [x] Add per-request underlying-feed disclosure for the crypto and Yahoo
        history adapters, preserving the selected adapter separately across
        failover. Other adapters leave their internal feed unknown unless they
        report it; feed identity is not data-quality verification.
  - [x] Make the comparison's Alpaca bars request explicitly raw even when the
        general Alpaca adapter is configured for adjusted bars, and disclose
        the selected Alpaca bar feed and raw adjustment on that path. Other
        Alpaca workflows retain their configured adjustment. Feed disclosure
        does not verify pricing or exchange-session completeness.
  - [x] Make the comparison's direct FMP fallback use its non-split-adjusted
        EOD feed rather than the split-adjusted full feed, normalize only valid
        unambiguous rows, and disclose that feed. Empty Yahoo charts no longer
        suppress this fallback. FMP access and symbol coverage remain conditional;
        this does not verify raw-price quality or historical completeness.
  - [x] Correct the comparison's blanket unadjusted-close claim. The API now
        identifies selected provider closes and reports each asset's request-level
        adjustment basis (Alpaca raw, FMP non-split-adjusted, or unspecified),
        including unknown/unavailable paths in the browser. This does not verify
        returned prices or resolve mixed-basis pairs.
  - [x] Preserve only the selected Yahoo chart's reported quote unit across
        adapter normalization and disclose it per comparison asset. Leave
        FMP/Alpaca and missing chart metadata unknown rather than inferring
        USD or ISO FX convertibility; the primary native-quote returns do not
        change; later opt-in FX views require a supported reported unit.
  - [x] Add an opt-in reporting-currency endpoint-return view for pairs with
        supported ISO quote units. Use the existing dated FX valuation service
        on the exact shared start/end dates, disclose all four rate inputs and
        degraded sources, and fail closed for unknown/subunit units or missing
        rates. Native returns and paths remain unchanged; this is not a daily
        FX-normalized path or a verified adjustment basis.
  - [x] Add a separate opt-in reporting-currency path on every original
        pair-shared date when dated FX covers the entire path. Inspect each
        converted index and its FX rate/date/source; withhold the whole path
        if an interior rate is unavailable, while preserving valid endpoint
        evidence and the primary native path. This is retrospective context,
        not verified adjusted performance or a trading indicator.
  - [x] Break each eligible converted endpoint return into native price,
        FX-rate, and multiplicative interaction components, with a matching
        anchor-minus-comparison difference. Reuse portfolio attribution math
        and the four existing dated rates; this is arithmetic, not a causal
        explanation or verification of provider price adjustments.
  - [x] Retain split/dividend events and adjusted-close values from the same
        selected Yahoo chart used by crypto/Yahoo adapters. Align adjusted
        values to rows the adapter actually accepted, without changing the raw
        price path or making a second provider request. Missing metadata stays
        unavailable; feed identity and coverage do not verify adjustment
        correctness or historical vintage.
  - [x] Add an on-demand, live-only economic-calendar layer for each pair's
        observed date window. It requires configured Finnhub or FMP access,
        reports provider and missing-key/error states, never uses the legacy
        sample calendar, and treats events as global context rather than asset
        attribution or proof of causation.
  - [x] Add a separate on-demand US macro-observation candidate panel for the
        pair's actual window. Fetch three named FRED series with provider title,
        units, frequency, requested current real-time date, reference-period
        values, and per-series failure states; never use legacy sample values.
        Reference dates are not release dates, and current revised values do
        not establish what was known during the price window.
    - [x] Allow an explicitly requested FRED daily real-time view and an
          on-demand comparison against the pair-end date. Show changed or
          absent reference-date values only when both feeds return comparable
          units/frequency, and keep provider failures distinct. This is not an
          intraday release audit or proof that a market participant saw a value.
    - [x] Validate FRED response-level, series, and observation real-time
          intervals against the requested day; reject truncated observation
          windows as per-series feed errors instead of presenting a misleading
          historical comparison. This does not validate intraday release timing.
  - [x] Add a separate on-demand euro-area pilot from official public feeds:
        Eurostat EA21 HICP annual change and seasonally adjusted unemployment,
        plus the ECB deposit facility rate. Show reference period, units,
        source, provider flags, retrieval time, and partial failures without
        sample values or a false historical-vintage claim. Keep the US FRED
        panel independent and do not infer relevance from a ticker.
    - [ ] **Later v2.x:** Validate release timestamps and historical vintages before using
          these euro-area values for point-in-time macro explanations; extend
          geography only with explicit series, coverage, and freshness checks.
      - [x] Add a narrowly scoped Eurostat unemployment-vintage check from the
            separate 2021-onwards archive. For each reference month, select
            the latest archived release dated no later than the pair end;
            disclose release date, provider flag, current archive retrieval time, changing
            euro-area composition, and two-month archive lag. Sparse or
            missing vintages cannot establish complete historical knowledge.
      - [x] Add a separate on-demand Eurostat HICP first-published check for
            EA21 total annual change, retaining flash and final release types,
            provider flags, partial failures, and same-month differences from
            current EA21 values. The dataset lacks a per-value publication
            timestamp here, so this does not establish pair-end availability.
  - [x] Expose the exact shared-close trajectory behind each available pair,
        rebased to 100 at the first shared date, with an on-demand chart and
        inspectable observation table. No missing dates are filled in; the path
        remains native-quote, not FX-normalized or causal evidence.
  - [x] Add a first deterministic technical-observation layer on that same
        shared-date path: maximum observed drawdown with peak/trough dates and
        the latest gap from a 20-shared-close average. Missing observations are
        never filled, and fewer than 20 shared closes leave the average gap
        unavailable. These provider-close measures can be distorted by
        corporate actions and are descriptive, not trading signals.
  - [x] Disclose dated split/dividend markers when the selected Yahoo chart
        response contains event metadata, filtered to the pair's observed
        window and shown beside the provider-close technical measures. A source with no
        reported markers is not certified action-free; paths without event
        metadata remain unavailable. This does not adjust the price series.
  - [x] Report complete/partial/unavailable coverage of provider-supplied Yahoo
        adjusted closes on the exact pair-shared dates. This is retrospective
        availability metadata only; primary paths, returns, and technical measures
        remain unchanged, and a complete count does not verify adjustment
        correctness or historical vintage.
  - [x] Expose a separate descriptive adjusted-return and technical-observation
        contract for each asset only when Yahoo adjusted closes cover every
        pair-shared date. Keep primary comparison results unchanged and partial
        adjusted series unavailable; this does not verify adjustment quality,
        source vintage, or all adapters' deeper provider identity.
  - [x] Add a separate Yahoo-adjusted pair result on the primary comparison's
        exact shared dates only when both assets have complete adjusted-close
        coverage. Include the dated indexed path and adjusted return difference;
        partial or one-sided coverage produces no pair result. The primary
        provider-close result remains unchanged, and retrospective adjusted
        values are not verified vintage or decision-grade evidence.
  - [x] Withhold conflicting provider-close and Yahoo-adjusted observations
        that resolve to the same UTC date instead of keeping the last value.
        Retain identical duplicates, disclose withheld-date counts and a bounded
        latest-date list per asset, and let coverage/overlap reflect the missing
        dates. This only detects conflicts still present in the selected chart
        payload; upstream adapter filtering, source accuracy, and historical
        completeness are not audited.
  - [x] Add a separate provider-close own-date technical observation for each asset
        inside the actual pair window. Report its observation count and dates
        beyond the pair overlap so crypto weekends no longer silently vanish
        from this descriptive view. The primary comparison remains shared-date;
        provider UTC dates are not verified exchange sessions.
  - [x] Report Yahoo-adjusted close coverage on each asset's own accepted dates
        within the pair window. Calculate a separate adjusted own-date return,
        drawdown, and 20-close gap only when every own date is covered, including
        crypto weekends. Never shrink the window to available adjusted values;
        keep primary provider-close and pair-shared outputs unchanged. Provider
        adjustment correctness and session calendars remain unverified.
  - [ ] **Later v2.x:** Add a split/dividend-adjusted and provider-provenance contract before
        treating technical measures as decision-grade cross-market signals;
        separate native per-asset sessions from pair-shared sampling when
        users need standard daily indicators (notably crypto weekends). The
        provider-close adjustment labels are only a request-level prerequisite.
    - [x] Label matching, mixed, unknown, and unavailable *reported* pair price
          bases without claiming an audit. On complete Yahoo-adjusted dates,
          quantify adjusted-minus-provider return differences for each asset
          and the pair on exactly the same dates; keep the primary series and
          broader technical-quality gate unchanged.
    - [x] Disclose when accepted Yahoo daily bars have different UTC and
          exchange-local calendar dates using the selected chart's timezone
          metadata. Show bounded examples and unknown metadata explicitly;
          do not realign returns or claim exchange-session verification.
    - [x] Add a separate Yahoo-only exchange-local calendar-date comparison
          using accepted provider closes and both reported timezones. Withhold
          ambiguous UTC-to-local mappings and colliding local dates, and leave
          the original UTC result untouched. Same local date does not imply
          simultaneous closes, verified exchange sessions, or adjusted prices.
    - [x] On that exact local-date pair, show Yahoo adjusted-close coverage per
          asset and a separate adjusted pair path only when every shared local
          date has an accepted adjusted value. Do not shrink to partial coverage
          or change the primary UTC and provider-close local results. This is
          retrospective Yahoo data, not verified adjustment quality or vintage.

## Current handoff boundary

- v1.4.0 is released at `2999a42`. Its implementation and documentation sequence
  is complete: surfaces are classified, empty products are hidden, compatibility
  boundaries are explicit, ownerless watchlists and verified duplicates/orphans
  are removed, and configuration-gated navigation explains its deployment
  requirements. User testing identified and closed slow-AI and repeated-NSE-403
  release blockers in PR #117. PR #118 then exposed Journal and portfolio-thesis
  capture and repaired Brain citation destinations. Continued live testing found
  that a healthy Gemma provider intermittently returned malformed structured
  output and that Home/Risk cards could ask for analysis without factual inputs;
  PR #119 added a bounded retry and factual generation gates. Release PR #120,
  maintainer verification, tag, and GitHub release completed the milestone.
  v1.5 PR #122 completed repository identity and documentation reconciliation;
  PR #123 moved generic workflows to shared US/NASDAQ defaults while preserving
  explicit India behavior; PR #124 completed instrument-aware currency and locale
  semantics. Release PR #125 completed automated preparation. Final user testing
  then found that the newly adjacent portfolio thesis left holding-entry fields
  ambiguous; PR #126 added visible labels, semantic grouping, and a responsive
  layout. The maintainer verified the fix, and tag/GitHub release `v1.5.0` were
  published from `1d2f3ca`. v1.6 implementation completed through PR #137:
  deterministic browser smoke, resilient streamed insight jobs, measured route
  boundaries, PostgreSQL parity, generated API contracts, and disposable clean
  installation are all regular gates. Release PR #138 merged; host/user testing
  exposed an API-key list serializer mismatch, fixed in PR #139. The maintainer
  verified the result, and tag/GitHub release `v1.6.0` were published from
  `0dc86db`. v1.7 implementation completed through PR #145: explicit ledger
  currencies, traceable current/historical FX, shared base accounting, aligned
  consumers, base-currency history, and security-versus-FX attribution. This
  release preparation merged in PR #146. Host testing then exposed missing UI
  remediation for intentionally unknown legacy denominations; PR #147 added
  per-record owner-scoped repair and passed functional host testing. PR #148
  moved its crowded inline controls to row actions and a focused dialog. The
  maintainer verified the result, and tag/GitHub release `v1.7.0` were published
  from `0473307` on 2026-09-15.
- Hermes-style pipelines can already send selected summaries through
  `PUT /api/v1/notes/external` with a `read_write` API key and stable
  source/external ID. Do not design a broad MCP surface unless it is explicitly
  prioritised; provenance and permission semantics remain the prerequisite.
- A bilingual v1.3 retrospective was merged in `praderasblog` PR #104. Blog
  deployment belongs to the host agent and is outside this repository's scope.
  The bilingual v1.4 retrospective was merged as PR #108, series order 11.
  The bilingual v1.5 retrospective merged as PR #109, series order 12. Verify
  later article history in the blog repository before extending the series.

## Other product work

These are the clearest remaining items from the current roadmap and code state.
They are demand-pulled or later-generation inputs, not a substitute for the
ordered v1.7 milestone above.

- [ ] **v3 UX/frontend overhaul.** v2 close-out is complete. Discovery started
      with Portfolio on 2026-11-18. Maintainer correction on 2026-11-20 keeps
      retained-page hierarchy/readability in v3.0; Portfolio acceptance alone does
      not authorize release prep. Shared improvements are not a whole-page audit.
      See `docs/design/v3/README.md`, `AUDIT.md`, `PORTFOLIO.md` and `SCOPE.md`.
      - [x] Initial synthetic 27-view wide/intermediate/narrow audit, screenshots
            and source review; explicitly record unasked/empty research limits.
      - [x] Interactive standalone Portfolio scope/positions/lots/operation study,
            responsive screenshots and browser interaction review at three widths.
      - [x] Propose shared patterns, accounting/receipt boundaries, delivery order
            and concrete release acceptance; preserve existing feature access.
      - [x] Maintainer confirmed discovery/design PR #286 merged; scope accepted.
      - [x] First shared-shell slice: grouped navigation, responsive controls,
            status details, mobile bottom-nav space and bounded/focus-safe shared
            dialogs. 834 frontend tests, build and 45 browser journeys pass.
      - [x] Shared page/scope/data-state patterns consumed by Portfolio modes and
            manager; read failures clear prior details, retry preserves scope and
            late reads are ignored. 838 frontend tests/build/47 browser journeys pass.
      - [x] Complete the bounded Portfolio keyboard/native-zoom/accessibility pass;
            retain populated research/direct-link/saved-view regression coverage.
            See docs/design/v3/ACCEPTANCE.md for evidence and limits.
      - [x] Read-only owner-scoped consolidated reporting API: explicit currency,
            native dated FX, independent account replay, original lots, conservative
            identity and per-metric coverage. No UI/write/schema migration yet.
      - [x] Default consolidated screen and reviewed transactions; secondary
            documented-basis non-cash opening modal. Independent contribution
            valuation/history, atomic quantity checks, stable-ID retry/result
            lookup and additive nullable metadata migration; old rows preserved.
      - [x] Explicit unknown-basis receipt accounting and audited opening evidence
            repair (including contribution valuation), revision-safe retry and
            closed-position access. Migration 0022 retains legacy/NULL data;
            current value/cash remain independent of cost/P&L coverage.
      - [x] Unified selection/creation/settings bar; no duplicate sidebar or
            account holdings table. Per-holding lot tables, one collapsed All
            movements table, sector/value allocation alongside holdings, and
            single-account analysis driven by the same scope. Research/import/
            export/repair remain accessible. 844 frontend tests/build/57 browser
            journeys pass; original design audit remains baseline evidence.
      - [x] Equity chart-first/right-context layout, active-study summary and wide
            indicator drawer with preserved settings/templates; readable shared
            panel/action/badge labels and wrapping headers.
      - [x] Home portfolio/history-first layout, independent supporting rail,
            readable populated widgets/axes, wrapping market strip and responsive
            Launch Matrix with matching keyboard movement; preserve history failures.
      - [x] Populated Security Hub hierarchy/readability pass beyond Stock Detail:
            independent overview/context, wrapping identity/actions, explicit
            history/table states, content-sized tables and keyboard tab focus.
      - [x] Populated comparison research: observed paths first, full-width
            evidence/saved-answer reading, inspectable source disclosures and
            bounded saved lists with focus movement/return. Preserve citations,
            explicit scope, coverage warnings and saved-run lifecycle.
      - [x] Populated Brain question/citation/technical-evidence readability and
            full-width saved-memo reading, bounded list and focus, with reviewed
            promotion/stale checks and immutable answers preserved.
      - [x] Populated Notes/Journal hierarchy/readability review: labelled dated
            capture, readable sources, full-width journal notes, distinct review
            and editing controls, named forms and explicit save/load failures.
            See `docs/design/v3/NOTES_JOURNAL_REVIEW.md`; host acceptance remains open.
      - [x] Journal save follow-up: cash amount divided by entry price by default,
            separate labelled cash fees, optional asset-unit input, fractional
            API/model/CSV quantities and actionable 422 errors retaining drafts.
            Migration 0023 widens quantity; downgrade retains fractions. #304
            merged and frontend-validated by the maintainer; no production
            database changed during development.
      - [x] Populated News hierarchy/readability review: headlines first, readable
            sources/prose/dates and distinct original/AI/context/private scopes;
            preserved on-demand scoring and explicit failure/empty states.
            See `docs/design/v3/NEWS_REVIEW.md`; host acceptance remains open.
      - [x] Populated Workstation hierarchy/readability review: chart height,
            disclosed workspace/surface tools, full names/grouped values,
            visual-only matrix reflow/restoration, focus-safe symbol search,
            wide per-pane indicators and fullscreen/dialog layering.
            #302 merged; maintainer accepts the layout. Live functionality is
            not signed off; broader legacy functional audit is deferred below.
            See `docs/design/v3/WORKSTATION_REVIEW.md`.
      - [x] Populated Screener hierarchy/readability/results review: full-width
            results, disclosed preset library/separate scan, readable labelled
            query/formula controls and narrow source/view selectors. Company
            inspection works at all widths with explicit focus/return; failed
            refreshes distinguish retained results and empty runs clear selection.
            See `docs/design/v3/SCREENER_REVIEW.md`; #305 merged and tested by
            the maintainer.
      - [x] Watchlist retained-page follow-up: readable scope/search and disclosed
            management, full-width notes with focus return, local quote scrolling
            and responsive accessible heatmap with explicit missing-quote coverage.
            Preserve search/row routes, subscriptions and list ownership contracts.
            See `docs/design/v3/WATCHLIST_REVIEW.md`; host acceptance remains open.
      - [x] Reported listed-symbol hotfix after merged #306: authenticate normalized
            chart requests, preserve supported Yahoo suffixes under conflicting
            Crypto/India hints, retain provider/listing native units and bypass
            incompatible adapters in legacy chart/REST/polled quote paths. Crypto
            adapter must never manufacture `MWRE.DE-USD`; genuine EUR pairs keep
            EUR. #307 merged and maintainer-confirmed fixed; no schema/stored-data
            migration.
      - [x] Mixed Watchlist quote follow-up after verified #307: resolve each
            symbol from catalogue/explicit listing instead of selected search
            market; accept EU socket/REST tokens and poll native symbols. Table,
            heatmap and export use the same token and native units; catalogue
            ambiguity stays explicit. Additive read metadata, no migration or
            stored-list rewrite; #308 merged and maintainer-tested successfully.
      - [x] Saved Views hub and shared controls: all owned scopes visible directly,
            readable names/destinations/dates/actions, bounded scoped/nested name
            dialogs, retained drafts and distinct load/empty/failure states.
            Preserve capture/restore contracts and ignore stale scope responses.
            See `docs/design/v3/SAVED_VIEWS_REVIEW.md`; #309 merged.
      - [x] Alerts retained-page follow-up: readable cards, labelled conditions/
            delivery fields, disclosed notes/limits, bounded editor and independent
            rule/history failures. Failed drafts survive; confirmed writes and
            old pending reads stay separate. Keep delivery defaults key/format,
            precise unchanged expiry and existing rule/delivery payloads.
            See `docs/design/v3/ALERTS_REVIEW.md`; #310 merged and maintainer-tested.
      - [x] Settings retained-page follow-up: grouped Preferences/Automation/Data/
            Host setup, labelled controls, wrapping key/schedule/alert cards,
            bounded one-time-key dialog with copy failure/manual-save route and
            retained drafts. Reads fail independently; confirmed writes survive
            later read failures. Preserve preference, key, alert, report/export
            contracts; reflect existing EU/EUR/Crypto values without resetting them.
            See `docs/design/v3/SETTINGS_REVIEW.md`; #311 merged.
      - [x] Launchpad retained-page follow-up: labelled layout scope and disclosed
            management, bounded picker/panel editor, full titles and readable
            embedded/template/popout content. Narrow hosts stack without changing
            saved x/y/w/h; only explicit desktop grid gestures write geometry.
            Preserve panel/link/template contracts and use explicit popout metadata.
            Restore an editable active default after final-layout deletion.
            See `docs/design/v3/LAUNCHPAD_REVIEW.md`; #312 merged and maintainer-
            confirmed working, including the CI sizing/focus follow-up.
      - [x] Reconcile remaining retained routes/navigation and initial layout
            probes. See `docs/design/v3/RETAINED_PAGE_AUDIT.md`, generated ledger
            and source/browser evidence: 80 render entries, 4 shells, 27 redirects;
            39 initial probes, not populated/keyboard/zoom or live-provider sign-off.
            Twenty ordinary menu destinations still need page review. The initial
            icon-rail pass does not complete the frontend overhaul.
      - [x] Paper + Position Sizer: labelled scope/cash/asset quantities/
            prices and readable calculator methods/results; preserve existing
            simulation writes and formulas, with retained drafts and honest errors.
            Unified embedded hotkey account, guarded/captured writes, independent
            scoped reads and confirmation/refresh separation; responsive floating
            widget, editable-input/held-key protection and explicit missing/estimated
            quote labels. See `docs/design/v3/PAPER_SIZING_REVIEW.md`; host acceptance
            remains open. Eighteen ordinary menu destinations still need review.
      - [x] Macro/FX: Forex, Commodities, Economics and Yield Curve; contain
            matrices/charts, show full names and existing provider/fallback scope.
            Full-name event agenda and focused details, named local table scrollers,
            keyboard selection, current/partial failure states and labelled retained
            yield comparisons. Existing calculations/provider coverage retained;
            see `docs/design/v3/MACRO_FX_REVIEW.md`. #315 merged; frontend accepted. Fourteen
            ordinary menu destinations remain. Broad functional certification is v5.
      - [x] Market overview: Heatmap, Rotation and ETF Analytics;
            responsive plots/tiles, readable filters/legends and existing context.
            Native group/list/tile navigation, dated rotation values outside SVG,
            cleaned-up bounded playback and submitted ETF drafts/scoped retries.
            Stable unlinked symbol snapshots prevent a React popout render loop.
            See `docs/design/v3/MARKET_OVERVIEW_REVIEW.md`; #317 merged and accepted.
            Eleven ordinary menu destinations remain after this implementation.
      - [x] Crypto market overview: eight modules/shared panels; active-module-
            first reading order, compact labelled navigation, readable full names
            and contained tables. Focus/scopes remain coherent across ranking,
            filters, outside-board selection and late search/window responses.
            Read/failure/empty/partial states, true zeros and modelled DeFi proxies
            are explicit. See `docs/design/v3/CRYPTO_REVIEW.md`; #318 merged and
            frontend accepted. Non-live derivatives are a v5 host finding.
      - [x] Dividends: four readable views, explicit applied history symbol,
            cancellable scoped reads/manual retries, accessible numerical tables,
            currency-unspecified totals and dated reference scope. See
            `docs/design/v3/DIVIDENDS_REVIEW.md`; host acceptance open. Nine
            ordinary menu destinations remain after this implementation.
      - [x] Risk: explicit overview ticker/portfolio and factor-period scopes,
            independent scoped reads/retries, readable chart/HTML values and
            captured stress setup. Completed scenario results survive independent
            simulation/history failures; no automatic run retry. Shared ticker
            rail scope is explicit. See `docs/design/v3/RISK_REVIEW.md`; #321
            merged and maintainer-accepted. Eight ordinary destinations remained.
      - [x] Correlation: disclosed symbol management, explicit search ranking
            context/native entry, keyboard heatmap pairs, readable rolling values
            and cluster/merge inspection. Scope/retry/search guards discard old
            responses; missing coefficients differ from zero. See
            `docs/design/v3/CORRELATION_REVIEW.md`; #322/#323 merged and accepted.
      - [x] Stat Lab: seven retained analyses, labelled scoped inputs, independent
            captured runs/drafts, manual retries, readable plots/exact HTML values
            and honest Decomposition availability. See
            `docs/design/v3/STATLAB_REVIEW.md`; #324 merged and maintainer-tested. Dedicated
            work covers 34 render entries, 27 tools and three shell-menu extras.
            Six ordinary menu destinations remain after this implementation.
      - [x] Pair Trading: explicit test/spread/backtest/fixed-basket scan runs,
            captured inputs/results, readable separate spread/z-score plots and
            exact values, missing/zero states and bounded keyboard tables. See
            `docs/design/v3/PAIR_TRADING_REVIEW.md`; host acceptance open. Dedicated
            work covers 35 render entries, 28 tools and three shell-menu extras.
            Five ordinary menu destinations remain, starting with MTA/DOM.
      - [x] MTA: four real plots, readable scope/presets and disclosed independent
            controls, exact OHLCV/EMA tables, scoped read clearing, independent
            completion and honest incomplete trend states. See
            `docs/design/v3/MTA_REVIEW.md`; #326 maintainer-accepted. Home Research
            now has a full-name launcher card for the existing workspace. Dedicated work
            covers 36 render entries, 29 tools and three shell-menu extras.
            Four ordinary menu destinations remain, starting with DOM.
      - [x] DOM: readable applied symbol/context, local ladder centering, scoped
            quote context, empty/degraded/failed book states, exact returned
            levels and readable virtual tape with explicit auto-follow and
            independent summary. See `docs/design/v3/DOM_REVIEW.md`; host
            acceptance open. Shared tape callers receive the component update;
            their wrapper pages remain separate direct-route review work.
            Three ordinary menu destinations remain after this implementation.
      - [x] Backtesting console: readable labelled setup/disclosed execution,
            submitted-run identity/currency, wrapping performance metrics,
            chart-first results and bounded exact equity/trade/log inspection.
            Analytics retry and late-read guards preserve completed-run scope.
            See `docs/design/v3/BACKTESTING_REVIEW.md`; host acceptance open.
      - [x] Direct Backtesting governance/algorithm/optimizer subpages:
            labelled/collapsible setup, captured inputs/receipts, independent
            action states, explicit catalogue retry and bounded exact values.
            Complete signed weights and unavailable-versus-zero metrics remain
            visible; fixed staging/metadata replacement semantics are explicit.
            See `docs/design/v3/BACKTESTING_RESEARCH_REVIEW.md`; host acceptance
            open. Dedicated work covers 41 entries, 31 tools/three shell extras.
      - [x] Account, both About variants and login/register/forgot-access:
            readable local profile, disclosed secondary controls, real build
            identity/documentation and labelled shared auth forms. Failed drafts,
            partial registration, Viewer-only provisioning and native zoom are
            covered. Existing storage/formats and auth transport remain; urgent
            recovery hardening is tracked separately above. See
            `docs/design/v3/ACCOUNT_AUTH_REVIEW.md`; host acceptance open.
      - [x] Secondary/direct/F&O and hidden compatibility presentation pass:
            preserve classifications/bookmarks, readable retained controls and
            configuration/unavailable notices; do not build dormant features.
            Each remaining slice needs populated/long content, 1440/1024/390,
            actual 200% zoom, keyboard/focus and error/draft/late-read checks as
            specified in the audit. Source metrics alone are not acceptance.
            Dashboard/Data Quality implemented; see
            `docs/design/v3/DIRECT_DASHBOARD_REVIEW.md`. Actual index snapshots,
            readable long deal/event text, independent read failures and explicit
            fixed-example admin responses; host acceptance open. Dedicated
            coverage is 49 entries, with menu/visibility classifications unchanged.
            Factors/direct Timeline implemented next; see
            `docs/design/v3/DIRECT_RESEARCH_REVIEW.md`. Native signed factor values,
            keyboard selection, readable exact evidence, scoped reads and Timeline
            source failures are covered; dedicated coverage is 51 entries. Host
            acceptance remains open. Mutual Funds needs a separate workflow review.
            Mutual Funds' eight sections are now reviewed; see
            `docs/design/v3/MUTUAL_FUNDS_REVIEW.md`. Readable research and captured
            comparison/calculator results, one labelled holding form, safe draft/
            acknowledgement presentation and explicit unwired sections. Coverage
            is 52 entries; host acceptance remains open.
            Subsequent dedicated reviews complete all 80 baseline entries
            (63 non-hidden + 17 hidden); see the review chain in
            `docs/design/v3/RETAINED_PAGE_AUDIT.md`, ending with Cockpit.
            Optional Mosaic is also reviewed behind its unchanged default-off
            flag; see `docs/design/v3/MOSAIC_REVIEW.md`. No routes are promoted.
            This checkbox records implemented presentation coverage, not broader
            maintainer/host acceptance or provider/model/backend correctness.
      - [x] Local cross-surface frontend and documentation acceptance review:
            30 existing installed-Chrome journeys; 71 selected accounting,
            operations, ownership and migration backend tests on temporary
            SQLite/compiled PostgreSQL DDL. Updated manual, UI instructions and
            all 18 gallery screenshots. See
            `docs/design/v3/RELEASE_ACCEPTANCE.md`; no new browser cases added.
      - [x] Maintainer release acceptance, final PR CI and release
            review after retained-page work; keep PostgreSQL/SQLite
            ownership, migration, currency and history safety. No production DB
            operations during development or implicit expansion into later scope.
            Acceptance/manual/screenshot #363 and release-prep #364 are merged.
            All final candidate integrity/browser/aggregate/PostgreSQL/fresh-stack
            checks passed; the merged tree matches the tested candidate. v3.0.0
            is published and verified latest at 59ab9f7. No production DB action
            or deployment performed. Synthetic fixtures/CI are not a claim that
            every live provider or retained method has host acceptance; v5 keeps
            those documented gaps. Finish documentation/blog close-out before v4.
- [ ] **v4 — External LLM interface through OTUI MCP.**
      After merged #371, `docs/design/v4/CONNECTION.md` documents the opt-in
      same-origin OAuth/MCP connection foundation. Migration 0026, persisted
      browser/owner/CSRF consent, atomic grant/code creation, real Authlib/SDK
      transport, Settings → Agents, exact client-enrollment CLI and dedicated
      connection:read tool are implemented. Runtime defaults off. No private
      research or financial tools yet. Password-version-bound browser approval,
      grant/pending invalidation on verified password/recovery, worker-cache bypass
      and bounded/Host/Origin/logging boundaries are included. Local focused checks
      and real SDK/Chrome journeys pass; guarded PostgreSQL CI awaits its result.
      Actual Hermes/production proxy acceptance, rate/admission policy, client
      disable admin and lifecycle/audit retention/cleanup remain before wider
      exposed-service release. Then research and complete Journal/Portfolio tools.
      After merged #370, `docs/design/v4/STORAGE.md` records persistent lifecycle
      services and additive migration 0025. Code/refresh/revoke serialize on the
      grant row; reuse revocation commits even when returning an error. Only
      research:read is accepted; no routes, browser consent, startup enablement
      or runtime MCP/Authlib dependency yet. SQLite lifecycle/migration tests and
      fresh full temporary Alembic upgrade pass; guarded PostgreSQL CI includes
      the same lifecycle suite (result pending). Next: persisted pending consent,
      actual consent/connection review/revocation, adapters and protected reads;
      define cleanup/password/client-disable policies and run Hermes acceptance.
      After merged #369, `docs/design/v4/COMPATIBILITY.md` records an isolated
      executable SDK/Authlib probe: 20 Python 3.11 loopback-HTTP cases locally
      passing, current/legacy SDK clients, PKCE/resource/scope/code/refresh checks.
      Candidate mcp 2.3.0/Authlib 1.9.11 pins are probe-only; app dependencies and
      runtime are unchanged. Path-filtered CI added; host/Hermes/production consent
      acceptance remains due. Next: persistent OAuth/grant/code/token-family
      services and atomic lifecycle/isolation tests on SQLite/PostgreSQL, then
      consent/review/revocation and minimal protected MCP read workflow.
      #367 is merged. Discovery inventory and proposed access/mutation model are
      in `docs/design/v4/TOOL_INVENTORY.md` / `ACCESS_AND_OPERATIONS.md`. They map
      current services and missing contracts, including browser-driven partial
      imports, primary-account semantics, Journal denomination/retry/revision,
      index freshness and ledger correction. Proposed named agent grants separate
      reads/routine writes/destructive actions; private retrieval cannot bypass
      domain/account restrictions. After merged #368 the maintainer selected
      OAuth from the outset (2026-12-03). `docs/design/v4/OAUTH_FOUNDATION.md`
      specifies proposed connection/consent/revocation and implementation gates.
      Verify SDK/authorization-server fit and real client enrollment before
      persistent OAuth/grants plus a minimal protected read tool. No static-key
      fallback or implicit browser-token reuse. No runtime/permission/API/schema
      change is implemented yet.
      Maintainer minimum, 2026-12-03: remote agent operation is the long-term
      destination. The v4 subset must include full Journal lifecycle and full
      portfolio management, including writes, not only research/read/ingestion.
      See `docs/design/v4/SCOPE.md`: owned-account management, ledger operations,
      non-cash openings/evidence repair, research/settings and existing import/
      export/fund management inventory; Journal CRUD, close/reopen and import.
      Resolve safe ledger correction/reversal semantics and write retry/conflict/
      audit prerequisites during v4 discovery. Journal/Portfolio execution linking
      remains separate deferred functionality; paper/broker authority is not
      implied. This is scope discussion, not runtime implementation approval.
      Discover and prioritize a curated workflow/tool inventory for agents such
      as Hermes; avoid arbitrary endpoint passthrough and ad hoc permission grants.
      Define authentication, ownership and read/write scopes, bounded inputs,
      structured results with evidence dates/provenance, actionable failures,
      retry/idempotency/confirmation and audit behavior. Decide paper-trading tool
      boundaries explicitly; no live broker authority follows from research or
      paper access. Preserve existing integrations. Select transport/SDK and
      implementation slices during v4 discovery, outside the v3 frontend gate.
- [ ] **v5 — Audit and repair retained feature functionality.**
      Mutual Funds: three retained analytical views were fixed frontend examples
      (rankings, rolling returns, overlap), now honest availability notices.
      Verify/wire their service contracts, remaining ids/codes and SIP verb/body
      mismatches in unused helpers, AMFI/mfapi provider coverage, INR/display-FX
      semantics, missing NAV falling back to cost, compare alignment/normalization,
      return periods and timestamps. The local SIP formula is illustrative and
      still requires positive rates; review zero/negative rate behavior, timing,
      precision, costs/taxes and assumptions independently. Search/comparison q/
      codes fixes are narrow frontend contract repairs, not provider acceptance.
      Legacy-store ownership and ambiguous post-commit failures need the separate
      review above; this screen does not enter the primary portfolio cash ledger.
      Factor source review: verify native signed score/rank/percentile semantics,
      requested quintile filtering (the GET route does not accept quintile),
      underlying universe/fundamentals/price coverage, low-volatility mapping,
      computation dates, methodological validity and explanation provenance.
      v3 renders returned fields directly rather than assuming 0–100 percentages.
      Timeline combines different event/publication timestamps, scheduled future
      entries and account-wide alert history with symbol reads. Verify market/
      ownership/limit/window mappings, missing IDs/timestamps, duplicate ordering,
      malformed/embedded unavailable responses and coverage. Current aggregation
      has six source buckets, not model signals/validated runs. Transport failure
      disclosure does not certify successful source completeness or durable news
      evidence retention. Home/Cockpit's embedded presentation is unchanged.
      Direct Dashboard/Data Quality source review: admin data-quality health and
      backfill endpoints return fixed examples, not measured telemetry or jobs.
      Audit/replace those contracts independently; the v3 UI labels them honestly
      and adds no re-sync/write controls. Legacy reports/events has no live source;
      movers has no source, bulk deals is NSE-only and assumes native INR. Verify
      actual report fields/currency/coverage and configured NSE availability;
      earnings provider/window completeness and timestamp freshness also need
      functional review. Frontend fixtures do not certify those services.
      Host feedback after #315 (2026-11-25; frontend accepted):
      - [ ] F&O appears mainly hardcoded to Indian values; content may be stale.
            Audit static/seeded versus provider-backed values, observation dates,
            contract expiries and update paths. Staleness is suspected, not yet
            reproduced. Preserve intentional NSE/BSE F&O support; Indian scope
            alone is not proof of a bug or authorization to remove it.
      - [ ] Forex includes sample data in the running instance. Trace the exact
            fallback trigger and verify authenticated provider-backed retrieval.
      - [ ] Commodities includes sample data. Distinguish quote, term-structure
            and seasonality coverage; separate projected curves from sample and
            observed values, and verify provenance/freshness per panel.
      - [ ] Economics displays “Sample calendar events — no live source is
            available for this response.” Verify calendar wiring, configured
            provider access, dates/coverage and failure reporting. Do not infer
            missing keys or a specific root cause from this banner alone.
      These reported data/functionality gaps are v5 work, not new v3 release gates.
      After #302, the maintainer accepted Workstation's layout but reported
      functional gaps there and in other unspecified areas, possibly previously
      masked by the frontend. Start with Workstation, inventory affected retained
      workflows, reproduce failures with real configured integrations and separate
      provider/configuration limits from implementation defects, stubs or unwired
      controls. Scope and prioritize repairs from that evidence. Layout acceptance
      and fixture smoke checks are not live end-to-end functional sign-off.
      Launchpad review also identifies existing template-only embedded slots,
      market-wide watchlist/heatmap quote lookups and zero fallbacks (including
      missing yield/quote observations), silent hosted layout-sync failures and
      possible edits racing hydration. Verify mixed native identities/units,
      missing-data semantics and hosted persistence; test actual popout detach/
      recall/return and linked context across windows. The layout checks establish
      typed popout URLs/readability, not the full live integration contract.
      This is deferred work, not an expansion of the v3 frontend-overhaul gate.
      Include macro/FX's static central-bank reference freshness, nominal currency
      score semantics, commodity normalization/projected contract fidelity, macro
      units and calendar coverage/timezones. Their v3 source/sample labels and
      deterministic layout checks do not certify live provider correctness.
      Verify authenticated Forex/Commodities retrieval: their existing page-local
      requestJson helpers use raw fetch without the shared API client's bearer
      handling; AuthMiddleware requires bearer auth for these paths. This can
      turn an authentication gap into a labelled sample fallback. Reproduce with
      configured auth before scoping repair; v3 fixtures do not validate it.
      Market-overview follow-ups: verify Heatmap coverage/period/sizing/native
      currency/quote freshness; Rotation's benchmark histories, fixed plot-window
      outliers/missing trails and stock routes; ETF provider coverage, flow units
      and weight/overlap conventions. HoldingsViewer currently divides weights
      by 100 before formatPercent, while overlap passes weights directly. Audit
      source contracts before changing these transforms; v3 retains the numbers
      and cannot certify live numerical correctness from layout fixtures.
      Host testing after #318 reports Crypto derivatives are non-live. Reproduce
      with configured integrations; verify timestamps, sample/fallback/proxy
      provenance and provider/access coverage before choosing a repair. Frontend
      acceptance does not establish live data. No root cause verified yet.
      Crypto follow-ups: existing market client sends sortBy/sortOrder while the
      backend declares sort_by/sort_order; verify/fix that adapter contract in v5.
      Audit quote/native identity/freshness and existing chart normalization/global
      market interaction, basic helpers discarding metadata, index membership vs
      filtered board preview, sector/depth basket semantics and estimates, funding/
      OI/liquidation coverage/zero sentinels, DeFi proxy coefficients/provenance vs
      observed on-chain fundamentals, correlation return-history alignment and
      partial coverage. Review hidden-module polling load; v3 preserves cadence,
      request limits and transports rather than certifying providers/calculations.
      Dividends: audit native-currency metadata and mixed-currency income before
      presenting a base-currency projection; these responses supply no currency.
      Maintainer host feedback after the Dividends layout pass reports Portfolio
      Income is not working well: an unexpectedly small, currency-unspecified
      annual projection. Reported as pre-existing, unrelated to the layout PR;
      not independently reproduced or diagnosed. Include an end-to-end comparison
      against actual owned holdings, quantities, dividend/yield units and source
      coverage before choosing a repair. Keep this on v5's functionality track.
      Verify resolved holdings scope/duplicate tickers, missing calendar amounts
      coerced to zero, ex-date vs payment-date assumptions, scheduled vs yield-only
      annual/monthly coverage, estimated event provenance and stale curated
      aristocrat membership/streaks (reference dated 2025). v3 labels limitations
      but does not change accounting, provider or aggregation semantics.
      Risk follow-ups: overview equal-weighting and simplified beta benchmark,
      positional return alignment, missing-history zero sentinels and classifier
      country/count shares under the sectors field. Verify factor proxy/model
      calibration, shared engine state, fixed 1Y exposure context vs selected
      attribution period, heuristic confidence whiskers and arithmetic daily-
      return sum vs compounded returns. Stress uses stored purchase cost as
      current value, inferred sectors and a legacy INR shock; verify native/base
      currencies, prices, shock application and Monte Carlo calibration. The
      simulation is independent of the selected scenario. Audit process-local
      global run-history durability/ownership and portfolio-id resolution; the
      existing authenticated history route does not filter rows by user. Scope
      and source review are not live model/financial/ownership certification.
      Correlation follow-ups: provider/native symbol identity and omitted names,
      adjusted-price/return and quote-currency basis, complete-case date alignment
      across markets, insufficient history and backend undefined-correlation zero
      filling. Audit matrix cache identity/order and real timestamps/coverage,
      rolling observation/regime semantics, hierarchical linkage/distance and
      singleton averages. The UI preserves signed ascending pair ranking; strong
      negatives do not establish independence. Presets are static baskets and
      search context ranks existing matches without adding provider coverage.
      The post-#322 correction fixes exact-timestamp joins for daily UTC labels
      and prevents crypto Yahoo stock-calendar/dividend suffix fallbacks. Other
      legacy bare-equity suffix fallback behavior remains for v5 verification.
      UTC date labels do not synchronize closes or equalize elapsed return
      horizons across trading calendars. Cache keys already preserve symbol order;
      the contrary assertion in the initial Correlation review was corrected.
      Statistical Lab: implement the missing Decomposition workspace editor/results
      only in a functionality release (endpoint exists; original tab was blank).
      Audit native symbols and `_get_pair` positional column fallback, currency/
      adjusted-price basis, overlap and missing-data handling. Forecast business-
      day dates need crypto/calendar verification; review calibration, fallbacks
      and zero sentinels. Verify cointegration half-life/z-score/signal semantics,
      Hurst thresholds, Granger lag selection/multiple comparisons and volatility
      regime classification/annualization/probabilities. v3 preserves valid API
      payloads, defaults and reported units; synthetic frontend acceptance does
      not certify statistical models, live coverage or investment usefulness.
      Pair Trading: verify native identity, adjusted/currency basis and exact-
      timestamp cross-market joins. The scan drops dates across its available
      basket before testing each pair and can omit unavailable symbols/pairs;
      audit per-pair coverage and disclosure. Review non-finite-to-zero coercion,
      half-life 9999 sentinel, model calibration, full-sample fitting/lookahead,
      return denominator, exit/trade accounting and costs. Pair scan cache sorts
      basket identity although OLS direction follows supplied symbol order;
      verify cache orientation/freshness. This is separate from Correlation's
      already order-preserving cache. No model/provider repair is inferred from
      synthetic frontend acceptance; no live or paper orders are placed here.
      MTA: verify legacy BSE→NSE and non-India→NASDAQ request mapping, US/IN search
      context and shared picker search race/metadata behavior. Inspect available
      4h/intraday periods, normalized/legacy history fallback, currency/adjusted
      basis and missing/duplicate/sorted bars. Preserve EMA seeding and nearest-bar
      crosshair semantics until model review; EMA20/±0.5% alignment is a heuristic,
      independent of the selected overlay. Currency metadata/warnings currently
      are not consumed by this page. v3 does not certify provider/indicator values.
      DOM source observations for its later audit: inferred volume-at-price bars,
      market fallback and missing/stale quote/depth presentation need provenance
      review. No DOM fixes or provider validation are included in the MTA slice.
      DOM follow-up: empty books now suppress projected rows, failed reads hide
      old books/tape/summary values and backend degraded markers are visible.
      Inspect tick metadata (wire tick_size may be zero), the legacy 0.01/four-
      decimal grid assumption, centering around a book midpoint labelled as a
      last price by the service, relative bar normalization and unmatched levels.
      The inferred yellow price shading is removed; returned levels are exposed.
      Audit US/EU L2 availability, selector→IN/CRYPTO/US mapping, tape's independent
      default-exchange routing, integer quantity coercion/two-decimal prices,
      inferred sides and timestamp fallback. Verify local deduplication identity,
      ISO-string ordering, buffered versus separately fetched summary windows,
      currency and freshness/provenance. No provider/calculation repair or live
      order authority is inferred from synthetic frontend acceptance.
      Backtesting: audit equity→OHLC fallback and inferred position-based volume,
      native identity/currency/market/interval coverage, adjustments/data-version
      handling, strategy/custom-script contracts, execution-cost consistency and
      locally derived fallback analytics. Fixed 10-bps display estimates differ
      from submitted execution profiles. Empty optimizer trials synthesize an
      illustrative sensitivity grid; 3D liquidity/IV and parameter/regime surfaces
      are projections. Monte Carlo is unseeded and comparison omits timeframe.
      Verify mathematical/validation/lookahead/date semantics independently of
      frontend acceptance; no live provider/model or execution certification.
      Direct research: audit framework model/parameter bounds, provider/history
      alignment, risk-threshold fraction conventions, accounting currency and
      benchmark/alpha fallback semantics. Verify optimizer feasibility, return/
      covariance/annualization assumptions, frontier versus selected-model
      consistency, signed weights and risk-contribution units. Governance needs
      run/registry ownership/permissions, audit/overwrite semantics and staging
      meaning reviewed. v3 preserves fixed default-model/staging and the empty
      execution-profile registration payload; no model deployment or execution
      authority is added, and frontend acceptance does not certify these models.
- [ ] **Evaluate local decision models for bounded sentiment.** The maintainer
      highlighted Ollama's native `/v1/systemone` support (0.35+, nimble/tev1):
      https://ollama.com/blog/ollama-now-supports-jev-style-decision-models
      Compare narrow finance headline/target/rubric judgments with baseline/Fast
      scoring. Preserve ambiguity vs neutral and versioned provenance. No adapter,
      model installation, runtime verification or adoption is implied; this is
      not a new mandatory v2 gate. Deep synthesis remains a separate task.
- [ ] **Full technical thesis validation (later direction).** The maintainer's
      2026-11-03 clarification covers Elliott waves, RSI, MACD, volume and
      accumulation areas beyond the v2.5/v2.6 overview. Test assumptions from
      ingested videos/notes against the terminal's own technical evidence, linked
      to the claim's source/date/instrument/timeframe and invalidation conditions.
      Show support, contradiction/rejection or insufficient evidence; distinguish
      deterministic indicators from competing interpretive pattern hypotheses.
      Audit existing implementations/data coverage before reuse. This is deferred
      north-star work, not a new v2.6 gate. See the roadmap's later technical-validation direction.
- [ ] **Relative Strength engine.** Replace the intentionally degraded `/rs/*`
      endpoints with a real, tested IBD-style computation. Never restore the old
      fabricated Indian rankings.
- [ ] **Rewrite/rehabilitate Playwright E2E.** A small deterministic Chromium
      smoke set now gates PRs. The remaining specs are classified in
      `frontend/tests/e2e/README.md`; update their fixtures and assertions before
      promoting them from the manual suite.
- [ ] **Expand test depth.** Continue chart, portfolio, scanner, provider-failure,
      and PostgreSQL/SQLite coverage, especially around recent v1.2 paths.
- [ ] **Performance pass.** Reduce initial frontend load/chunk size and inspect
      expensive news/AI/market-data paths without weakening correctness.

## Data coverage and honest gaps

- [ ] **US/EU equity Level-2 depth.** No free general source is wired. Current
      behaviour must remain empty + degraded. The planned direction is an IBKR
      adapter gated by the user's exchange subscriptions.
- [ ] **EU and crypto heatmaps.** The heatmap universe remains IN/US-oriented;
      extend it using `instrument_master` and the crypto universe.
- [ ] **Economic calendar provider reliability.** Host testing of the v2
      comparison panel returned `provider_error` with configured keys. Check the
      failing provider responses and account access, then validate a dependable
      forward/historical calendar source or replace the adapters. Keep the
      comparison panel live-only with an explicit unavailable state; never
      substitute the legacy sample events as evidence. This is unscheduled, not
      a blocker for the current price-comparison work.
- [ ] **Economic calendar views.** Add daily/weekly views to the legacy
      month-grid calendar. Its sample fallback must remain visibly labelled.
- [ ] **Degraded data surfaces.** Bonds/fixed income, hotlists/movers, insider
      trades, portions of ETF screener/flows, and tape/time-and-sales still need
      real sources or fuller implementations. Preserve degraded markers until a
      genuine feed is connected.
- [ ] **Crypto liquidations.** Wire the Binance `forceOrder` WebSocket runner if
      this remains absent; do not invent REST liquidation values.
- [ ] **Broader realtime/depth coverage.** EU/crypto derivatives and non-spot
      depth remain demand-driven follow-ups beyond existing crypto spot/depth.

## UX and domain follow-ups

- [ ] **Journal CSV import UI (later functionality release, outside v3.0).**
      Maintainer requested frontend access to the existing authenticated
      `POST /api/journal/import-csv` after #304 was merged and frontend-validated.
      Add a discoverable import action with a documented template, explicit
      asset-unit quantity/cash-fee semantics, validation feedback and safe retry
      behavior. Audit the current endpoint's validation and duplicate behavior
      before designing preview/confirmation; do not imply it already supports
      dry-run or deduplication. No import UI ships in #304 or this layout pass.
- [ ] **Link Journal trades to Portfolio transactions (later decision lifecycle).**
      Let a user select existing portfolio buys/sells when journaling a trade, or
      enter a missing transaction inline and create it in the chosen portfolio
      with the journal link in one atomic operation. Track assigned quantities,
      not just matched/unmatched IDs: one trade may span multiple buys/sells,
      and one buy may be closed across multiple journaled trades. Keep portfolio
      transactions authoritative for execution, holdings, cash, fees, currency,
      and derived P&L; Journal owns strategy, reasoning, emotion, and review.
      Prevent duplicate transactions, enforce owner/portfolio boundaries, and
      keep SHORT entries journal-only until portfolio short-position accounting
      exists. This is unscheduled, not a v2 release gate.
- [ ] Finish remaining EUR/native-currency presentation cleanup in stock detail,
      F&O, screener, chart, heatmap, and backtesting surfaces. Convert values or
      display their native currency; never merely swap the symbol.
- [ ] Add 1M/3M/6M portfolio movement ranges with suitable granularity.
- [ ] Allow notes capture from articles in every general News mode, not only
      ticker mode.
- [ ] Broaden chart context actions across chart surfaces.
- [ ] Expand portfolio analytics where useful (alpha/beta/tracking error and
      upside/downside capture are named roadmap candidates).
- [ ] Add market-open scheduler semantics for scanner alerts.

## Maintenance and documentation debt

- [x] Curate the v1.2 changelog and align the backend/frontend version contract.
- [x] Refresh `docs/wiki/Architecture.md` for the PostgreSQL-first deployment,
      SQLite sidecar/fallback roles, current migration paths, auth boundary, and
      owner-scoped research architecture.
- [x] Reconcile contributor setup, CI, and `make gate`; remove the missing
      `backend/requirements-dev.txt` command and keep Playwright explicitly
      manual-only.
- [x] Refresh `docs/wiki/Limitations.md` for post-v1.0/v1.1 behaviour and verify
      every listed degraded surface against current routes.
- [ ] Improve provider credential/config management before relying on paid APIs.
- [ ] Consider the deferred Docker Python 3.11 → 3.12 upgrade only with dependency
      and CI verification.

## Deliberately retained scope

- India NSE/BSE F&O remains supported and provider-specific under `backend/fno/`.
  It is not the global product default, but it should not be accidentally broken.
- SQLite remains supported even though Docker defaults to PostgreSQL.
- Local Ollama remains the default LLM path; hosted providers are optional.
- Tax-lot/tax accounting remains unscheduled unless a narrowly scoped,
  jurisdiction-aware design is explicitly approved.
