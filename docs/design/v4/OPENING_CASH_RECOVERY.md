# Audited recovery of legacy opening-cash evidence

Status: shared storage/domain/resolver implementation, followed by a separately
consented [read-only MCP review](OPENING_CASH_REVIEW.md).
[Separately consented MCP writes](OPENING_CASH_WRITES.md) now wrap the internal
service with shared admission/receipts and original-outcome delivery checks.
This follows the accepted read-only
[valuation slice](OPENING_CASH_VALUATION.md). Funded-base edits remain blocked.

## Current implementation and deployment

Apply additive `0040_opening_cash_recovery` after `0039` before deploying code
that selects the new account pointer. It adds `portfolio_cash_recoveries` and a
nullable `portfolios.opening_cash_recovery_id`, with no defaults, financial rewrite
or backfill. Binary downgrade retains both. Recovery records have an owner FK
but no account FK, so original audit survives account deletion. The live pointer
disappears with the account. No existing installed account was changed.

`portfolio_cash_recovery.py` provides internal owner-scoped review, guarded write
and original-outcome lookup. Callers must supply trusted actor/authority, own the
transaction and roll back on failure. Returned outcomes are flushed, not claimed
committed before caller commit. They are domain manifests, distinct from MCP
mutation receipts. The remote adapter uses the existing mutation store
for admission, receipt/audit atomicity, scoped recovery and delivery rechecks.
`recovery_manifest_id` supplies the stable server-selected target for that wrapper.

The current source is the account's pointer to an immutable original outcome;
its `prior_id` chain preserves prior evidence. Pointer-only writes preserve the
account-settings revision. Updated evidence increments its own revision; a guarded
no-op compares currency, boundary, provenance and reason exactly, creates only an
unchanged operation outcome, and leaves the current pointer/history and research
unchanged. A provenance/reason change therefore records a new evidence revision.

The shared read resolver uses a narrow scalar projection. REST and MCP reports
add `recovered`, `recovered_opening_boundary`, `evidence_revision` and
`evidence_recorded_at`; no provenance, reason, actor or raw audit bodies are exposed
there. The new recording time is server-written UTC in the existing timezone-naive
storage convention. Reconstruction can use evidence recorded later than its
historical window; it does not claim that evidence was known then. Missing, foreign,
invalid or amount-mismatched current evidence withholds cash-dependent totals.

Deletion review version 2 binds the current recovery record as well as the
account pointer. Earlier unconsumed reviews require a fresh review after deploy;
already committed delete retries still recover their original receipts.
Refresh actual MCP output schemas after deploy. The internal implementation added
no scope or OAuth reauthorization; subsequent read-only review has its own new
permission and consent, as documented above. No environment variable or dependency
is added. No installed write test is requested for this internal slice; the
subsequent remote writer requires new write consent as documented separately.

## Purpose and limit

An old account can have recorded opening cash without its original unit or
boundary having been captured. A current base label and creation timestamp are
an explicitly degraded valuation convention, not proof of those original facts.
Recovery lets an owner record documented evidence without rewriting creation
capture or pretending that evidence was known when the account was created.

Recovery does not fix missing sale basis, realized P&L coverage, ledger history or
unrecorded funding. Removing an opening-origin assumption must not remove other
report issues or promise a complete report.

## Evidence model

Keep the three `opening_cash_recorded_*` creation-capture columns unchanged.
Add a separate, owner/account-bound evidence source with a monotonic revision and
append-only prior outcomes. An untouched legacy account has evidence revision 0.
The first recovery creates revision 1; later documented corrections append a new
revision, preserving previous evidence. Revision overflow rejects atomically.

Each outcome records the original account UUID, owner, unchanged recorded opening
amount, explicit original currency, explicit calendar boundary, bounded provenance,
reason, actor and server recording time. The calendar boundary and the time the
evidence was recorded are separate. A recorded assertion is not independently
verified bank funding, market-time evidence or proof of historical availability.

This writer accepts only accounts whose three capture fields are all absent.
Partial, invalid or amount-inconsistent creation capture needs a separate repair
contract; it must not be bypassed by overlaying legacy recovery. A complete capture
also cannot be replaced through this workflow. Zero legacy cash can be documented
but gains no implied funding or trading history.

The amount is reviewed and copied from the account, never supplied as a new money
value. The writer cannot change `starting_cash`, current base, account settings,
holdings, ledger, fees, dates on those sources or existing mutation receipts.
It performs no FX, quote, model or embedding calls and creates no cash event.

## Review and conflict guards

The shared service first returns a bounded review of one exact owned account:
eligibility, recorded opening amount, current base, creation boundary convention,
settings revision, recovery revision and current recovered evidence if any.
Source text is bounded before ORM materialization. Provenance is private stored
evidence, never an instruction to an agent.

A required source fingerprint binds owner/account identity, opening amount,
current base, settings revision, creation timestamp, all three raw capture fields
and recovery revision/current evidence. It does not claim a ledger-content clock,
durable snapshot or persisted approval. The reviewed creation date is not a
default recovery date: the owner must explicitly supply the documented boundary.

Write inputs require the exact account UUID, original fingerprint, expected
recovery revision, supported case-sensitive currency, boundary date, provenance,
reason and operation ID. Currency, provenance and date are not inferred from a
ticker, current base, query, note or provider. Future/invalid dates and blank or
oversized text reject; no truncation on persistence. Strict JSON inputs must work
through the actual MCP bridge, including nullable output enums.

Under the same parent locking order as account settings and deletion, refresh and
recheck the source, authority, fingerprint and recovery revision before mutation.
Uncoordinated changes to amount or capture must invalidate the review even when
settings revision did not advance. Stale guards reject without an outcome receipt;
the client must not refresh guards or change economic intent automatically.
Holdings and ledger changes do not become recovery conflicts because this writer
does not edit or establish the completeness of those sources.

Evidence, prior-state audit, required owned derived-source invalidation, manifest
and operation receipt commit in one transaction. Failure rolls back all effects.
Existing deletion reviews must bind this new source; recovery invalidates an
outstanding deletion review, and deletion serializes with recovery. Do not rely
only on the existing account-column fingerprint to cover a new evidence table.

## Read consumers

Extend the shared resolver with a distinct `recovered` origin status. Never return
`recorded` for a later recovery or fill the creation columns from it. Complete
creation capture retains precedence. Partial/invalid capture remains unavailable.
Only all-absent capture can consult recovery, and recovered evidence must still
match the current recorded opening amount and pass unit/date validation. Invalid
or mismatched recovery is unavailable, with no silent fallback to the legacy
assumption. With no recovery, existing `legacy_assumed`/neutral `zero` behavior
remains unchanged.

Valid recovered evidence uses the same once-at-boundary FX path across accounting,
consolidated/MCP reports, annualized initial capital and history. Expose bounded
origin type, evidence revision and recording time so consumers can distinguish
recovery from creation capture. Reports need not reproduce private provenance or
repair reasons. Extend REST/OpenAPI and strict MCP output schemas together.

Recovery can change reconstructed historical values; that is a new reconstruction
from evidence recorded later, not point-in-time knowledge. Existing saved evidence
and original receipts remain unchanged. Preserve current approximate history
semantics; do not imply bank-verified funding availability or introduce daily
native-cash mark-to-market. Other accounting gaps remain visible.

## Authority and original outcomes

Implement the shared owner-scoped domain service before exposing remote writes.
Remote review/read and write/recovery need an explicit permission contract and
matching selected-account or all-owned consent, discovery and delivery checks.
Existing metadata, zero-opening base, recorded-unit and transaction-opening
evidence grants gain no legacy opening-cash authority. Final new scope/tool names
belong to the remote exposure slice; this document adds none to enrollment.

Keep a separate immutable original-outcome manifest, independent of the live
account FK. Its account UUID is explicit; receipt target is the manifest UUID.
Receipt resource revision is the resulting opening-cash evidence revision, not
account settings revision or a manifest-version constant. Include bounded original
before/after evidence and result semantics; never substitute current state when
recovering an old operation. Protect private provenance/reasons with the original
write/read authority rather than exposing them through account metadata reads.

Exact retries use the same operation ID and original arguments/guards, even after
later recovery or deletion. They return the original outcome without recapturing,
recreating, invalidating again or reverting newer evidence. Changed arguments
under the same ID conflict. A guarded no-op commits `unchanged` at the existing
evidence revision, without appending history; document equality rules explicitly
in the service implementation. Different documented provenance/reason is new
evidence rather than an accidental no-op.

After an uncertain acknowledgement, reconcile the same operation ID. `not_found`
does not establish that an in-flight call cannot commit. Recheck current original-
target authority after result conversion; revoked delivery can withhold an
acknowledgement after commit. Source deletion removes live recovery evidence but
retains original manifests/receipts under the established recovery/retention rules.
Indexing remains separately not requested/not checked, never implied ready.

## Implementation and acceptance sequence

1. Implemented: nullable/separate evidence storage and immutable audit manifests without
   backfill, default expansion or rewriting financial rows. Freeze repeated and
   partial upgrade behavior, PostgreSQL compilation and retained audit on downgrade.
2. Implemented: shared guarded service and resolver/read-schema integration in
   the same slice. Checks cover distinct clocks, original-null capture preservation,
   documented zero, stale source/revision, deletion races, rollback, exact replay,
   no-op equality, later correction, original recovery and isolated owners.
3. Add independently consented bounded remote review/write/recovery, registry and
   consent parity, actual SDK/bridge schema tests and post-commit delivery checks.
   Add service cases to the guarded migrated PostgreSQL lane; never bypass it.
4. Request installed acceptance on a separately authorized synthetic legacy
   fixture. Supported account creation now captures origin, so a newly created
   account is not a legacy fixture. Use a disposable test database/explicit fixture
   procedure; do not clear capture on a real account or any existing test account
   to manufacture eligibility. Verify unchanged money/rows/base, one recovery,
   exact replay, stale conflict and original outcome after a later correction.

The three existing installed synthetic accounts remain untouched. No cleanup,
backfill or real-account repair is authorized by this plan. Funded-base authority
and general financial correction remain separate follow-up work.

## Verification

Automated checks cover source/evidence clocks, protected account/child fields,
strict documented inputs, invalid/foreign/missing recovery, atomic rollback and
research preservation, competing writers, deletion races, stale deletion reviews,
no-op history preservation and original outcomes after correction/deletion.
Shared REST/report/history and actual MCP SDK output checks distinguish later
evidence without private provenance. Frozen migration tests exercise repeat/partial
upgrade, retained audit on downgrade/source deletion and PostgreSQL DDL compilation.
New domain and MCP report/deletion/SDK cases run in the existing guarded migrated
PostgreSQL CI lane; local PostgreSQL was not run and no test guard was bypassed.
