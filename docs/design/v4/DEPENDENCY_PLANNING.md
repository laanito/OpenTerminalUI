# Captured history inspection and the next ordering contract

Status: internal structural inspection implemented, 2026-12-30. No public tool,
permission, migration, order-profile change, source rewrite or installed test.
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

This selects the identity/provenance direction. Storage/profile/version transition
and consumer parity remain prerequisites, not implemented schema claims. A
counterfactual replay preview and writer are later slices; the current inspector
below does not calculate what changing or removing an operation would do.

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

Next: implement the chosen ordering/effect-version prerequisites and parity checks,
then a bounded read-only COUNTERFACTUAL planner that can validate explicit target
changes and unchanged later economic inputs. Only after that, define a separate
reviewed permission/plan commit/recovery contract and new synthetic acceptance.
Dependent-history correction and the broader v4 management/research/import/fund
scope remain open. Journal CSV installed acceptance remains separately deferred.
