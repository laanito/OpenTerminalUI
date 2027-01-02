# Captured history inspection and read-only simulation

Status as of 2027-01-01. Migration 0044 adds nullable ordering fields.
Internal capture and reduction support the recorded profile. No enrollment,
history rewrite, public tool, permission change or installed test is included.
This follows the [ordering/identity audit](DEPENDENT_HISTORY_AUDIT.md). The accepted
[frontier correction contract](PORTFOLIO_CORRECTIONS.md) remains unchanged.

## Selected implementation direction

A future dependent correction will use **new source identities and retained
original-order provenance**, not overwrite an existing transaction/effect pair.
The original target and every later operation in a fully reviewed affected suffix
must have explicit original-to-replacement dispositions. Original common receipts,
captures, independent Notes, Journal and saved evidence retain their original IDs;
no automatic symbol/lot-based reference retargeting. The unchanged prefix retains
its actual source identities and recorded values.

The future ordering contract must keep three facts distinct:

| Fact | Required meaning |
| --- | --- |
| Current source ID / creation time | Identity and storage time of the new record, not an old execution claim |
| Original ordering reference | Immutable original source identity and recorded creation label, sourced from captured evidence; used to preserve original relative order |
| Reconciliation audit time | When the reviewed change committed, independent of both recorded operation date and original ordering label |

Do not backdate fresh created_at values to hide a rewrite. Do not rely on new UUID
sort order to preserve historical ties. Later recorded economic inputs must remain
exactly as captured unless the user explicitly replaces the selected target;
missing dates/units/basis must not be manufactured. A changed target that makes a
later explicit-lot sale impossible must reject the entire future plan rather than
retarget the sale or invent stock/cash.

A changed target may introduce a holding/event kind with no original ordering
counterpart (for example cash replaced by a buy). That case needs an explicit
placement policy in a later counterfactual contract or must be rejected; never
borrow an unrelated UUID/time label and call it original provenance. Supporting
all six original event kinds in inspection does not promise every cross-kind
amendment can be reconciled.

Before enabling any writer, implement one shared ordering contract for affected
FIFO/accounting/history paths and reads/exports that describe their ordering.
The prospective recorded-order profile must preserve the original holding
creation/identity order and the transaction's recorded date/original creation/
original identity. Fresh storage time remains separately visible. Existing
accounts keep their current behavior unless explicitly entering the reviewed new
flow. The first boundary must reject ambiguous legacy accounting date/creation
ties rather than silently choose one caller's input order as truth. Invalid
ordering labels also block application; no datetime.min or inferred UTC.

Ordering metadata and any profile transition need explicit additive storage,
immutable provenance and versioned capture semantics BEFORE source replay. Keep
v1 encoding/captures frozen. New metadata cannot be silently ignored when
validating a v1 source: version dispatch must either verify an explicit transition
or reject the case. Do not backfill execution provenance or rewrite old audit.
The future broader writer also requires a separately reviewed authority boundary;
existing frontier correction grants must not expand automatically.

## Recorded profile and capture dispatch

Apply Alembic revision `0044_portfolio_recorded_order` before running the new
binary. Upgrade leaves all existing values untouched. Downgrade retains the
columns. An older binary cannot safely operate on enrolled accounts. No current
flow enrolls accounts. Private profile 2 frontier amendments carry forward
the original references under the [frontier contract](PORTFOLIO_CORRECTIONS.md).

- A NULL account `order_profile` selects legacy behavior and v1 capture. The
  original field sets, canonical bytes and input-order accounting ties remain
  unchanged. Even a single non-null reference makes a legacy snapshot invalid.
- Profile 2 selects v2. Each holding and transaction either uses its own key
  (both reference columns NULL) or carries an insert-only ORM pair
  `original_id`, `original_created_at`. Stored labels preserve the original
  ISO representation. New IDs and storage timestamps remain on the new rows.
  Capture `recorded_at` dates the evidence. A future reconciliation commit
  must retain its own audit time and old-to-new dispositions.
- The private `captured_reference` lookup requires the exact owner, account,
  transaction and expected effect version. A holding needs a creation postimage
  from a buy or opening. Later merges cannot supply one. A replacement keeps
  its root reference. This extracts candidate evidence only. A future planner
  still has to verify active chain membership, matching placement and identity.
- Profile 2 validates the complete bounded source. FIFO compares original wall
  creation and identity. Accounting and history compare recorded date, original
  wall creation and identity. Reject missing or noncanonical labels, duplicate
  origins, active original IDs, partial pairs and same-day accounting wall-time
  ties, even with different offsets. An unchanged lot can tie on creation time
  because FIFO already had an identity tie-break. No time zone is inferred.
- v2 hashes bind the profile and both reference fields on every image, including
  null pairs. v2 effects carry these images and fail the whole recording on
  invalid or oversized evidence. Retained v1 captures remain readable by exact
  version. The public correction tools and original inspector request v1 only.
  Separate private frontier functions require profile 2 and a v2 effect.
  No cross-version chain is accepted.
- MCP reporting passes private keys through to shared accounting. UUID paging
  for MCP source reads and reverse storage-time REST lists remain presentation
  orders. Neither describes economic replay. A future export must distinguish
  paging, storage and recorded order before claiming replay parity.

## Implemented original-transition inspector

`backend/services/portfolio_dependency_plan.py:inspect_captured_suffix` is a private
helper for a trusted caller with existing owner/account read authority. It is not
a way to invoke a correction or bypass consent. It requires a clean flushed
Session and takes owner, exact account and exact ACTIVE target transaction IDs.
It owns no commit, rollback, mutation receipt, index update or provider request.
Pending ORM changes are rejected before inspection can autoflush them.

Under owner-then-account locks it:

1. Checks exact ownership/active target before financial source reads. Missing,
   foreign and removed targets share the same not-found error; a retained effect
   alone does not make an inactive transaction a target.
2. Reads the existing bounded complete native snapshot and current bounded
   settings/origin. Capture headers are restricted to active source membership;
   retained inactive branches after previous void/amend are excluded.
3. Starting at the current native fingerprint, requires ONE matching active
   captured post-state. It validates that capture, exact original transaction,
   touched postimages and before/after counts, then reconstructs its exact
   pre-state **in memory** and verifies the captured pre-fingerprint.
4. Repeats backwards until the target is reached. The returned transaction IDs
   are target-first in ORIGINAL CAUSAL order, not date, UUID or creation-time
   sort order. An unchanged legacy prefix need not acquire invented captures;
   attempting to inspect an uncaptured target remains unavailable.
5. Reports counts and ordering evidence, and binds current source, exact capture
   content and current settings/origin in a separate inspection fingerprint.
   No source narratives, raw capture, values, hypothetical cash/P&L or new IDs
   are returned. The inspection fingerprint is NOT a frontier writer guard.

The return status is `inspected` or `unavailable`, never ready-to-apply.
`application_supported` is always false and cannot be supplied to its constructor.
`inspected` proves only this bounded sequence of ORIGINAL recorded transitions.
It does not prove execution time, financial completeness, economic dependency of
all later rows, or feasibility of any changed target. An ordering ambiguity can be
reported alongside an inspected original chain; it does not become an approval.

Frozen v1 inspection bounds:

- Existing live source limits:100 holdings/500 transactions,250000 source
  characters,1MiB canonical native source and existing complexity limits.
- At most20 captured operations INCLUDING the target,100 distinct touched holding
  identities,250000 aggregate stored capture characters and1MiB aggregate
  canonical capture bytes. Header budgets are checked before body loading.
- Bounded current settings/origin reuse the existing correction-domain limits.
  There is no unbounded scan of retained private captures.

Unknown/unavailable evidence, a gap, ambiguous active headers, invalid preimages,
identity conflicts or any exceeded bound return unavailable with NO partial IDs,
counts, ordering result or fingerprint. Unexpected database failures propagate;
there is no schema creation or guessed history fallback.

Ordering evidence explicitly reports invalid transaction labels, accounting
same-date/same-wall-creation tie groups, same-symbol holding-creation tie groups
and invalid/conflicting holding labels. Offset/naive labels follow the current
reducers' wall-label comparison; the result never establishes a timezone or market
execution order. Holding UUID ties have an existing identity tie-break; accounting
input-order ties remain ambiguous. Neither is silently repaired by inspection.

## Read-only counterfactual simulation

`backend/services/portfolio_counterfactual.py:plan_counterfactual` is internal.
It requires existing read authority and a clean, flushed session. It shares the
inspector's owner/account locks, active v1 trace, prefix proof, settings and
bounds. Private images stay inside the service. It never calls the writer,
allocates a replacement ID, enrolls an account or requests external data.

A caller supplies an exact account and active target plus a nonblank reason
and either a void with null replacement or an amendment with a complete
replacement. Amendments must keep event kind, symbol and stored lot label.
A changed date, quantity, native price, unit, fee or opening input must still
pass the shared operation rules. A no-op amendment is unavailable.

1. Reconstruct the verified prefix and check recorded ordering on all active
   transactions, including unchanged legacy rows. Reject ambiguous accounting
   ties and missing or conflicting labels. Existing holding ties use identity.
2. Replay the original suffix forward in causal order in memory. Require exact
   agreement with each native post-state fingerprint and every original sale
   allocation. An original structural inspection can pass while this fails.
3. Restart from the same prefix. Omit or replace only the target. Reuse each
   later recorded input and its original placement. Merged buys recompute unit
   basis. FIFO sales can consume different quantities from different original
   lots. A nonempty label still restricts the sale to that exact lot. Reject
   insufficient quantity, an unknown or later purchase date on a consumed lot,
   incompatible basis, missing required units or a merge that would now require
   a fresh lot. Unknown opening cost stays distinct from a recorded zero.
4. Check the combined set of original and projected touched IDs against the
   100-holding limit, including additional prefix lots a sale would consume.
   The 20-step limit includes the target. No truncation or partial plan.

A simulated result reports each original transaction's disposition, affected
original holding IDs, both sets of sale allocations and final lot changes
(quantity, unit basis, currency and purchase date). Missing shares denote an
absent lot. It omits notes, reasons, private images and replacement IDs.
The fingerprint binds the inspection, proposal including reason, dispositions,
allocations, projected native state and changes. It is separate from the
existing frontier guard. Every result has `application_supported=false`.
Unavailable results contain no partial steps, changes or fingerprint.

This is a native-lot simulation. Cash events remain in the causal sequence,
but it makes no claim about buying power, exchange rates, valuation, tax,
complete history, feasibility of a storage migration or permission to write.
The public correction contract and original receipts are unchanged.

## Verification and next gate

Disposable SQLite and guarded migrated PostgreSQL cases cover original causal
order despite reversed dates/UUIDs, all six events, merges and partial/exhausting
sales, unknown basis, retained inactive branches, legacy prefix/missing target,
header-before-body bounds, corrupt/gapped/ambiguous evidence, metadata guards,
ordering ties, foreign identity reuse, no source changes or narrative leakage,
dirty-session protection and serialization with recording/deletion. Current
frontier writers continue rejecting non-frontier targets and inspection guards.

No installed source or the five existing fixtures was inspected or modified.
No host scope, owner OAuth, discovery refresh or installed Hermes test is required
for this internal slice. Local PostgreSQL was not run and its safety guard was
not bypassed; these cases join the migrated CI lane.

The [proposed reconciliation contract](PORTFOLIO_RECONCILIATION.md) covers
separate consent, enrollment, atomic commit and original-outcome recovery.
Migration 0045 and the private evidence helpers implement isolated storage
and prefix transition proof. The private domain supports the profile 2
frontier. Public delivery and bounded v2 follow-up planning remain open.
No broader writer is enabled. Fresh synthetic acceptance remains required.
Dependent-history correction and the broader v4 management/research/import/fund
scope remain open. Journal CSV installed acceptance remains separately deferred.
