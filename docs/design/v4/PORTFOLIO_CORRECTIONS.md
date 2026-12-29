# Recorded-operation correction contract

Status: shared private effect capture is implemented for new operations, with
additive migration `0042_portfolio_op_effects`. Correction writers, routes, tools
and scopes remain design only; no new grant authority is enabled. Existing public
recording responses and independent evidence/unit/base repairs remain unchanged.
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
opening-cash origin; future correction reviews must bind those independently.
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
not be exposed as raw JSON. Future restoration must first match the current native
state to the captured post-fingerprint, then reconstruct the planned pre-state in
memory and verify its captured pre-fingerprint before any source writes. Automated
checks demonstrate that exact pre-state reconstruction for all six events without
implementing restoration. Hash agreement is an internal consistency guard, not
independent financial verification.

## Review, authority and transaction boundary

Proposed scope: `portfolio:operations:correct` with account/connection and ledger
reading. Proposed curated tools: `portfolio_operation_correction_review`,
`portfolio_operation_void`, `portfolio_operation_amend`,
`portfolio_correction_operation_get`. These names are NOT enrolled or implemented.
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
3. Implement guarded shared void/amendment plus retained outcomes/reference rules;
   cover later changes/dependencies, no accidental settings/origin edits and exact
   restoration instead of arithmetic approximation. Resolve consumer projections
   before any alternative logical-void representation.
4. Add independent MCP consent, review/writes/original recovery, common admission
   and delivery guards; actual SDK/private-scope/SQLite/migrated PostgreSQL parity.
   Never bypass the local PostgreSQL test guard.
5. Installed acceptance must be fully remote: explicitly authorize a NEW synthetic
   account through supported MCP creation, pin receipt/account/transaction identities,
   record supplied test events and exercise correction/replay/conflict/readback.
   No manual database/UI fixture patch, quote/provider dependency, real account
   fallback or automatic cleanup. Prior four fixtures remain untouched until
   separately authorized; Journal CSV installed testing stays deferred.

The implemented capture prerequisite does not make void/amend available. No
installed source change or new financial authority follows merely from this document.
