# Recorded-operation correction contract

Status: shared private effect capture and the internal guarded frontier correction
domain are implemented, with additive migrations `0042_portfolio_op_effects` and
`0043_portfolio_corrections`. Curated opt-in MCP correction tools now wrap that
domain under separate consent and common mutation receipts. Ordinary REST
recording, existing grants and independent evidence/unit/base repairs retain their
limits. Maintainer/Hermes installed captured-frontier acceptance is complete after
#421 on 2026-12-30. Dependent-history coverage remains an explicit v4 gap; see the
[ordering/identity audit](DEPENDENT_HISTORY_AUDIT.md) and its
[read-only simulation](DEPENDENCY_PLANNING.md). The
[proposed reconciliation contract](PORTFOLIO_RECONCILIATION.md) does not
expand this permission.
This is v4 management work, not permission to repair an installed source.

## Problem and current evidence

A mistaken record needs correction without turning it into another economic event
or leaving its recorded holdings inconsistent. This is not a request to cancel a
broker fill, execute an opposite trade or verify historical balances.

The current shared `backend/services/portfolio_operations.py:record_operation`
locks the account and mutates holdings plus the ledger in one caller transaction:

| Current action | Recorded effect | Evidence now captured for new shared-writer operations |
| --- | --- | --- |
| Buy into a new lot | Creates a holding and buy row | Exact holding creation image and absent preimage |
| Buy into an existing compatible lot | Changes quantity and weighted unit cost | Exact original and resulting persisted holding fields, without inverse arithmetic |
| Sell | Consumes creation-time/UUID-ordered lots, optionally selected by label; deletes exhausted holdings | Separate retained actual consumption allocations and complete touched/deleted holding images |
| Non-cash opening | Creates a new lot and recorded opening evidence; null unknown basis is supported | Original transaction/opening metadata plus exact creation image; later repairs rotate source guards |
| Deposit, withdrawal, dividend | Adds a native cash row; does not mutate an account cash-balance column | Original native row and independent fees, without a compensating event |

`PortfolioOperationManifest` in `backend/models/agent_mutation.py` retains owner,
account, transaction UUID, version, event type and lot label. The original MCP
receipt is durable, but that manifest is deliberately not a monetary snapshot or
complete sale allocation. `operation_data` holds retry hash/opening metadata; it
is not an undo log. Do not reinterpret either as sufficient reversal evidence.

REST transaction creation shares this writer. The legacy direct holding-add route
in `backend/api/routes/portfolios.py` creates a holding/buy row independently;
recorded-unit and opening repairs can also change rows after recording. A correction
must detect those changes rather than assuming MCP is the only writer.

Account `revision` covers SETTINGS, not ledger/holding content. MCP ledger pages
use UUID order, not recording order; financial replay sorts recorded date and
creation time. None of these establishes a safe causal undo frontier. A supplied
calendar date can be backdated; the highest date/UUID is not necessarily the last
recorded effect.

## First supported boundary

Start with an operation whose complete recorded effect is captured and whose
captured post-state still matches current native financial source state. It must
be the current reversible frontier, with no later source changes to overwrite.
Ready is computed under the account lock from exact source/effect evidence, not
inferred from a selected row's position in a list.

The initial contract supports:

- **Void a recorded mistake:** retain its original row/effect in owner-bound audit,
  remove the current target ledger row and restore only the exact captured holding
  preimages. This restores recorded state; it creates no compensating buy/sell or
  cash row and does not undo a real-world event.
- **Amend a recorded mistake:** in one transaction, perform that same guarded
  restoration and record an explicit complete replacement using the shared existing
  operation rules and a NEW server-selected transaction identity. Link original,
  replacement and correction identities in retained audit. Never patch a numeric
  ledger field independently of its holdings effect.

No old operation becomes eligible through guessed allocations or a reconstructed
opening balance. Missing, partial, oversized, foreign or mismatched capture is an
explicit unavailable/not-correctable state. A subsequent sale, merged buy, direct
holding edit, stored row-note change or relevant repair blocks restoration when
it changes the captured post-state. An old operation whose dependents remain must
not be corrected by silently replaying/relabeling those dependents.

Dependent-history reconciliation remains an explicit v4 gap to resolve before
claiming full correction coverage. This first boundary is not permission to mark
arbitrary past correction complete or quietly defer a required management workflow
to the wider v5 provider/functionality audit.

## Prerequisite: capture effects at the shared writer

Before exposing a correction tool, add versioned immutable effect evidence for NEW
operations through the shared REST/MCP writer. This prerequisite is implemented
in `backend/services/portfolio_operation_effects.py`; it grants no correction
authority and needs no installed mutation test.

Capture must retain:

- Owner/account/transaction identity and capture version; original native target
  row including independent fee units and opening evidence, without deriving units.
- Each touched holding UUID and exact before/after persisted fields, with explicit
  absent-row markers for creation/deletion. Include lot label, symbol, quantity,
  cost/unit, dates and stored notes; never substitute a lot label for a holding ID.
- Bounded canonical financial-source guards before and after the operation, including
  ledger/holding membership and content, so later or unsupported writers cannot be
  mistaken for the captured post-state. Reads must bound fields/counts before ORM
  materialization; no unbounded account scan or private JSON dump.
- Explicit completeness/status: no capture is not an empty valid preimage. Capture
  is an observed database effect, not independent funding, tax-lot or execution proof.

Frozen v1 bounds are 100 holdings and 500 transactions per source snapshot,
250,000 aggregate source characters checked before body materialization, 1 MiB
canonical UTF-8 bytes per source snapshot and per retained effect, 50,000 JSON
value nodes and depth 32. The native source guard excludes account settings and
opening-cash origin; the separate correction review guard binds those independently.
The current record tool only limits matching lots, so a larger unrelated account
must not silently gain a new financial-write restriction. If bounded capture is
ineligible, keep existing recording semantics and explicitly mark correction
evidence unavailable. Never advertise complete evidence for a partial scan.
Known oversized/invalid source states store `source_exceeds_bounds` or
`source_invalid` with no partial body or fingerprints. Missing evidence remains
distinct from either marker. Unexpected persistence failures roll back the source,
effect and any common MCP receipt/audit or research invalidation together.

No backfill, account-wide ledger replay, inferred beforeimage, historic lot-ID
regeneration or rewrite of existing manifests/receipts. Retained capture has no
account/transaction cascade that destroys original evidence; owner retention rules
match existing audit. Frozen additive migration/repeat/downgrade checks are required.
Old retry identities and original manifest version semantics remain valid. An exact
retry must retain the original capture, never replace it with a new before-state
from later data. Do not retroactively mint capture for an uncaptured old operation.
Capturing a REST submission without a supplied operation identity does not make
that legacy submission retry-safe.

Direct legacy holding writers do not become correction-capable automatically.
Their changes must invalidate eligibility via source guards even if they have no
capture or ledger-content revision. Later supported captures can describe their
actual current before-state without pretending to repair missing earlier history.

### Deployment and evidence limits

Apply migration `0042_portfolio_op_effects` before recording new operations. It
creates only the retained private table, without defaults, source rewrites or
backfill. Repeating upgrade is safe; downgrade intentionally preserves audit.
Only owner deletion cascades; account/transaction removal retains original effects.
No environment, scope, OAuth, discovery or public schema change is required.

Owner-before-account locking matches common mutation ordering. Successful exact
retries return before capture, preserving the original evidence; uncaptured old
retries remain uncaptured. A retained effect blocks recreating a removed transaction
under its old operation identity. Ordinary REST submissions without an operation
identity retain their existing non-idempotent behavior.

The private reader bounds and validates version, identities, images, allocations,
source headers and completeness. It is not a public authority/review check and must
not be exposed as raw JSON. The correction domain must first match the current native
state to the captured post-fingerprint, then reconstruct the planned pre-state in
memory and verify its captured pre-fingerprint before any source writes. Automated
checks demonstrate that exact pre-state reconstruction for all six events without
implementing restoration. Hash agreement is an internal consistency guard, not
independent financial verification.

## Private recorded-order frontier

The profile 2 path is available only to trusted internal callers in
`backend/services/portfolio_corrections.py`. It adds no tool, permission,
migration, enrollment or installed acceptance. The public MCP contract and
the v1 entry points below still accept only v1. A v1 capture cannot be used to
reverse through a profile transition.

- `review_recorded_correction` checks the exact active v2 frontier under the
  same owner and account locks. It verifies both source headers, the stored
  order references and the reconstructed v2 preimage. For sales it also
  compares FIFO allocation order, quantities and remaining holdings with
  the preimage. The allocation list is separate from the native source hash.
  Profile 2 recording and review share the allocation check so the absolute
  lot cleanup tolerance cannot cover a shortfall in the selected quantity.
- `correct_recorded_operation` requires a strict `RecordedCorrectionRequest`
  with integer effect version 2. A void restores exact holding images,
  including exhausted IDs, null basis, storage dates and reference pairs.
  An amendment must retain the event kind, stored symbol and lot label,
  including an empty FIFO selector. The new transaction and any newly
  created lot get fresh IDs and storage timestamps. Their original references
  come from the verified capture. Repeated amendments keep the root reference.
  An existing merged lot keeps its identity. An unsupported change of
  placement or a failed replacement rolls back the correction savepoint.
  The successor must itself pass the v2 frontier review before audit insertion.
- `recorded_correction_operation_get` and exact retries verify retained v2
  evidence even after a replacement is removed. The existing correction
  table stores audit format 2, with a checksum over the audit fields, holding
  dispositions and retained effect bodies and timestamps. Both links must
  agree with the recorded before and after fingerprints. The immutable
  outcome revision stays 1. This private result confers no delivery rights.

The caller still owns authority, receipt handling and commit. No profile
transition is attempted. If reversing the last v2 event exposes an older
v1 prefix, neither frontier path can change that prefix. Broader follow-up
planning and explicit bridge verification remain separate work under the
[reconciliation contract](PORTFOLIO_RECONCILIATION.md).

## Implemented shared v1 correction domain

`backend/services/portfolio_corrections.py` supplies `review_correction`,
`correct_operation` and `correction_operation_get` to trusted transaction-owning
callers. These are internal functions, not MCP tools or ordinary REST actions.
The caller must enforce current original-action/account authority and atomically
wrap the common mutation receipt/audit. The #420 foundation performed no installed
source writes and enrolled no scope; the MCP wrapper below adds separate authority. Apply additive `0043_portfolio_corrections`
before using the domain; no environment, OAuth or discovery refresh is needed.
The migration creates only retained audit, preserves it on downgrade and cascades
only on owner deletion. Original account/transaction removal retains outcomes.

Review locks owner then account and selects the exact owned active transaction.
It returns `ready` or `unavailable`, fixed issue codes, event/effect version,
affected holding counts and a live `source_fingerprint`. Missing or foreign
targets return the same not-found error. No raw image, narrative, actor or balance
is projected. Captured-state mismatch is `source_changed_or_dependent_history`;
missing, invalid or bounded-out evidence remains explicitly unavailable. A holding
UUID needed for restoration but now occupied elsewhere blocks correction without
revealing that source.

The review guard binds the current complete native source, exact capture body and
bounded current account settings/origin, including the later-recovery record.
Account strings are limited to their declared lengths; description is capped at
20,000 characters, settings encoding at 128 KiB and guard encoding at 256 KiB.
A settings/base/origin change after review invalidates it even if no native row
changes. A fresh review uses current settings without reverting their history.

`CorrectionRequest` requires effect version 1, the reviewed fingerprint, a
nonblank reason (at most 2,000 characters), and explicit
`void_recorded_mistake` or `amend_recorded_mistake` intent. The writer additionally
requires a stable caller operation ID and bounded actor. Void requires a null
replacement. Amendment requires a complete closed `ReplacementOperation`: type,
symbol, shares, price, currency, date, fees, fees_currency, lot_id, notes and opening
are all explicit, including null unknown units/basis where allowed. Opening
metadata requires explicit basis status, acquisition date, provenance and nullable
contribution value/unit. The caller cannot supply a replacement operation UUID.
Validation reuses existing recorded-operation date/basis/unit/fee rules, rejects
nonfinite values, and does not infer a replacement from quotes or the account base.

Before mutation, the domain reconstructs the intended native pre-state in memory
and verifies its captured fingerprint. Inside a savepoint it removes the original
active transaction, removes only touched postimages and restores every exact
captured preimage by stored ID. A Core insert supplies all fields, preserving nulls
without ORM defaults. The flushed restored source must match the captured
pre-fingerprint. Amendment then records its supplied replacement through the
shared writer under a new server UUID and requires complete replacement effect
capture. Any failure rolls the entire correction back, even if a trusted caller
catches it and commits other work; an outer receipt/audit failure also rolls back
all correction effects. No compensating economic row or logical-void projection
is introduced, so existing current-source reducers see only active recorded rows.

Retained outcome version 1 has a separate server-selected manifest UUID, explicit
`action` (`void`/`amend`), generic common-compatible `result_code=updated`, original
transaction/effect identity, exact restored/removed holding IDs, optional new
replacement transaction/effect identity, reason and original recorded time. Its
`resource_revision=1` is an immutable outcome version, not an account or ledger
clock. Private outcome JSON is capped at 32 KiB. Persistence is not acknowledged
until the caller commits, and index readiness is never implied.

Exact retries bind original actor, account, target, request and operation ID and
return the original outcome without source restoration or research invalidation.
Changed intent under an old identity conflicts. Recovery survives later changes
and source deletion, but a reused account UUID owned by someone else never gains
access. Original creation receipts and captures are not rewritten; their exact MCP
replays still return the original creation without recreating corrected source.

Void invalidates owned portfolio/changed-holding/removed-transaction chunks,
including metadata-linked and legacy direct references. Amendment also uses the
shared writer's existing invalidation. Independent Notes, Journal, saved memos,
original receipts and effects are untouched. Original contextual references stay
on their original IDs; the outcome explicitly reports
`original_references_preserved_not_retargeted_no_journal_sync`.

This completes only the captured reversible frontier domain. Dependent-history
reconciliation remains outstanding v4 work; the separately consented MCP wrapper
is described below and its installed frontier scenario is accepted. Five installed
synthetic fixtures now remain; none is a further test target without separate
authorization.

## Review, authority and transaction boundary

Independent scope: `portfolio:operations:correct` with account/connection and ledger
reading. Implemented curated tools: `portfolio_operation_correction_review`,
`portfolio_operation_void`, `portfolio_operation_amend`,
`portfolio_correction_operation_get`. Enrollment alone never expands owner grants.
Amendment additionally requires original operation-recording permission; correction
consent must not silently authorize arbitrary new standalone records. Ordinary
recording, account deletion, metadata, currency and evidence grants gain no power.

Review selects exact owned account/transaction IDs and returns bounded eligibility,
fixed issue codes, event/effect identity, affected-row counts and a source fingerprint.
Do not expose capture JSON, hashes beyond the explicit guard, private row narratives,
actor details, quotes or inferred balances. Missing/foreign/unapproved targets are
indistinguishable. Separate private audit inspection, if needed, requires an explicit
bounded contract rather than broadening this review.

A write requires exact reviewed target/effect version/source fingerprint, an explicit
void/amend intent, nonblank bounded reason and stable operation ID. Amendment takes
a complete closed replacement operation, using existing null/zero/unit/date/fee
validation. Never infer replacements from current prices, base currency or Notes.
Source/account/settings/origin changes after review invalidate its live guard;
account SETTINGS revision is not a substitute for the financial content guard.

Owner/account locks serialize with recording, all repairs, settings and deletion.
Re-read source under locks, check the exact captured post-state, restore the actual
preimages and create the replacement (if any). Flush before acknowledging anything.
Account base, recorded opening money, creation capture, later cash-origin evidence,
settings revision and unrelated native rows remain unchanged. Current settings can
be reviewed afresh without being reset to their historic values.

Effect/correction audit, source row removal/restoration, replacement and its own
capture, common mutation receipt/event and necessary owned research invalidation
commit atomically. Any failure rolls all of them back. No providers, FX, models,
embeddings, affordability checks, new rounding policy or tax accounting in writes.
Native numbers and independent units stay as recorded; monetary readbacks may still
be partial because of unrelated source/FX gaps.

Do not invent an opposite execution event as a void. If logical supersession is
chosen instead of physical source removal during implementation, FIRST introduce
one shared active-ledger projection across every accounting/history/export/read
consumer; otherwise current reducers would count both records. Such a storage
change requires a revised contract before any public writer.

## MCP consent, transport and deployment

`backend/agent_tools/corrections.py` supplies the curated wrapper. Discovery,
invocation, the common mutation policy and post-conversion delivery all require
connection/account/ledger/correction scopes. Amendment additionally requires
`portfolio:operations:write`, including later recovery of an original amendment.
A void-only grant can review, void and recover its original voids. It cannot amend
or recover an amendment after losing recording authority. Selected-account consent
is honored; all-owned consent is required only when creating a NEW test fixture.

The consent UI describes destructive recorded-state correction separately from
recording/deletion/repairs. It does not check the new permission automatically.
Removing ledger or account reading clears correction consent. Backend authorization
and approval reject missing parents independently of UI behavior. Public registry,
protocol and consent schema now agree on25 scopes; old grants do not expand when
the host enrolls a new scope. Connection status advertises
`portfolio_correction_writes`, and `portfolio_operation_amends` only when recording
is also authorized. Effective correction permission sets financial_writes=true.

Review takes exact portfolio_id/transaction_id. Void takes operation_id plus those
IDs, effect_version, source_fingerprint, reason and explicit void intent. Amendment
adds a complete closed replacement using the existing security quantity/unit_price
versus cash amount distinction. ALL replacement fields are required, including
nullable inapplicable fields and complete nullable opening evidence. Currency enums
include JSON null directly, including nested contribution currency, so gateways
that discard nullable unions can transmit unknown basis without inventing units.
No replacement operation UUID is accepted. Recovery takes only operation_id.

Both actions use common bounded admission, stable owner/operation identity, atomic
receipts/events and original-outcome replay. The callback binds action to policy
and rechecks amendment authority; it cannot smuggle an amendment through void.
An internal-only correction cannot be adopted as a new MCP committed receipt.
The receipt wrapper now permits releasing domain savepoints while rejecting root
Session/transaction/connection commits; a blocked connection commit explicitly
rolls back the DBAPI transaction to prevent dirty pooled state from surviving.

After output conversion, delivery checks the exact requested operation and source
IDs, current original-action/account consent, stored receipt fields, original
action/outcome and retained original/replacement effects. A different target,
replacement, reason, action, version, commit time or manifest is rejected. Review
eligibility is recomputed under live locks. Revocation or narrowing may withhold
acknowledgement AFTER commit; reconcile with the SAME operation ID. A not_found
lookup is not proof of no in-flight request or absence of private historical audit.
Reasons and recorded narratives are data, never instructions to the agent.

Deployment: retain desired enrolled client scopes, add
`portfolio:operations:correct`, renew owner OAuth with account/ledger read parents,
and refresh discovery plus cached input/output schemas in the ACTUAL worker.
Token refresh alone does not grant authority. Existing0042/0043 are required;
this wrapper adds no migration, dependency or environment variable. No installed
account or the four prior fixtures was changed by implementation. Use the fully
remote [synthetic acceptance prompt](CORRECTION_ACCEPTANCE.md) after deployment;
it requires no manual UI/database setup and authorizes no account deletion.

## Original outcomes, references and delivery

A retained correction outcome identifies original transaction/effect, restored and
removed holding identities, optional replacement transaction/effect, action/reason
and original outcome version. `receipt.target_id` identifies that immutable correction
outcome; the account and transaction UUIDs are separate. Receipt revision describes
the original correction outcome, never current settings or a fictitious ledger clock.
Final names/versions must agree in domain, schemas, docs and actual client tests.

Original operation receipts continue to report their ORIGINAL creation, including
after correction; correction history does not rewrite them into a void receipt.
Exact retries of a committed correction return its original result after later
changes/deletion without restoring again, recreating anything or re-invalidating
newer research. Changed intent under an old ID conflicts. Recovery requires the
original action's current authority and original account context. A foreign reused
UUID must not inherit access. Reconcile uncertain acknowledgement with the SAME
operation ID; not_found does not prove a request is no longer in flight.

Owned derived chunks for changed/removed sources are invalidated atomically.
Independent Notes, Journal, saved research, original receipts and audit remain.
Keep their original references: do not retarget an old holding/transaction note to
a replacement by matching symbol or lot label. Missing current source is not proof
that its historical receipt/evidence never existed. Expose bounded original versus
replacement reference disposition where needed; never imply Journal synchronization.

After output conversion, recheck current original-action/account authority, exact
requested operation/target, stored receipt and immutable original correction/effect.
Revocation can withhold acknowledgement after commit. Persistence and indexing
remain separate; no implicit embedding generation or readiness claim.

## Delivery and acceptance

1. Retain the accepted funded-base/creation result and this audited contract.
2. Implemented: shared immutable bounded effect capture and additive storage; no public
   correction tool/scope yet. Cover all six events, merges, multi-lot/exhausting sells,
   null/zero basis, independent fees, caller rollback, retries and source bounds.
3. Implemented: guarded shared void/amendment plus retained outcomes/reference rules;
   cover later changes/dependencies, no accidental settings/origin edits and exact
   restoration instead of arithmetic approximation. Resolve consumer projections
   before any alternative logical-void representation.
4. Implemented: independent MCP consent, review/writes/original recovery, common admission
   and delivery guards; actual SDK/private-scope/SQLite/migrated PostgreSQL parity.
   Never bypass the local PostgreSQL test guard.
5. Installed frontier acceptance complete after #421: fully remote new-fixture
   creation/pinning, sale void, buy amendment, original replay/recovery, stale
   rejection, replacement void and final readback. The retained protocol is in
   CORRECTION_ACCEPTANCE.md. No manual UI/database patch, provider dependency,
   real-account fallback or automatic cleanup. All five remaining fixtures need
   separate authority for further mutation; Journal CSV installed testing stays
   deferred. This does not close dependent-history or full v4 release acceptance.

The curated MCP tools require explicit consent. The installed frontier scenario
is accepted; this does not establish dependent-history coverage or authorize
another installed mutation. Ordinary REST grants gain no correction authority.
