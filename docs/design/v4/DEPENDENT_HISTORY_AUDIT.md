# Dependent-history correction: ordering and identity audit

Status: source audit, 2026-12-30. Its follow-up now selects new source identities
plus original-order provenance. Internal structural inspection and bounded
read-only simulation are described in [the planning contract](DEPENDENCY_PLANNING.md).
No reconciliation writer, new permission or installed mutation is enabled.
Migration 0044 adds dormant recorded-order support. The observations below
describe legacy accounts.
The [frontier contract](PORTFOLIO_CORRECTIONS.md) and its installed acceptance
remain valid; this audit does not broaden what existing correction consent allows.
Dependent-history coverage stays an explicit v4 management gap.

## Why the current boundary remains necessary

The shared writer mutates current holdings in recorded-operation order. Its effect
capture binds the complete native before/after state, not just the chosen symbol.
The correction domain requires current state to match the chosen effect's exact
post-state. It therefore conservatively rejects later cash events and unrelated
source changes as well as actual same-position dependencies. This is intentional
bounded eligibility, not proof that every rejected row depends economically on the
target. Dropping that guard would not establish safe broader correction.

Current immutable evidence records one effect per transaction ID. Original common
receipts identify original transactions and original outcome version1. A suffix
rewrite cannot overwrite those captures or silently make original receipts describe
new effects. It must explicitly account for original and replacement identities,
independent Notes/saved evidence, invalidation and original-outcome recovery.

## Verified source constraints

| Concern | Current source | Consequence for reconciliation |
| --- | --- | --- |
| Holding consumption | `backend/services/portfolio_operations.py:record_operation` orders matching lots by holding `created_at`, then holding `id`; an optional `lot_id` filters by stored label | New holding timestamps or UUIDs can change consumption order, including a tie with an unchanged prefix holding. A lot label is not a holding UUID. |
| Native mutation sequence | `backend/services/portfolio_operation_effects.py` captures before/after fingerprints containing active holdings and ledger membership/content | Recorded calendar dates and UUID-sorted ledger pages do not establish causal insertion order. Retained inactive effects must not be mistaken for active history. |
| Accounting reduction | `backend/services/portfolio_accounting.py:_tx_sort_key` uses recorded transaction date and creation time | Equal keys preserve supplied input order. There is no explicit UUID tie-break in this helper. Do not claim it already shares history's total order. |
| History reconstruction | `backend/services/portfolio_history.py:reconstruct_portfolio_history` sorts recorded date, creation label and transaction ID | Replacing transaction UUIDs or creation timestamps can change historical tie order even when monetary fields are copied. |
| Input membership/order | MCP reporting reads source IDs in ascending order; REST consumers include both UUID-ordered and unordered transaction queries | Do not assume every caller supplies the same tie order to accounting. A new reconciliation path must not silently resolve that existing ambiguity differently. |
| Effect identity | `backend/models/portfolio_operation_effect.py` uses transaction ID as the primary key | Reusing an old ID cannot mint a second immutable effect generation. The shared writer also blocks recreation under retained effect identity. |

These are observed implementation constraints, not verified historical execution,
tax-lot allocation or an instruction to redesign the accounting engine in v4.

## Required decisions before a reconciliation writer

1. **Active history and proof.** Define a bounded complete suffix from active source
   membership and captured native transitions under owner/account locks. Reject a
   gap, missing/unavailable capture, unsupported edit or ambiguous chain. Do not
   sort by date/UUID and call that causality; do not reconstruct missing legacy
   beforeimages or include retained inactive branches after previous corrections.
2. **Ordering provenance.** Define how unchanged later operations retain their
   documented order relative to the unchanged prefix and each other, including
   equal timestamps. A fresh storage/ingestion time must not masquerade as an old
   execution time. Before choosing new source identities, specify the distinction
   between current record identity, original ordering evidence and new audit time.
   Audit the affected accounting/history/FIFO/read/export consumers together.
   Reject unresolved ambiguous cases rather than introducing a new rounding,
   valuation or jurisdictional cost-basis policy.
3. **Effect generations and references.** Choose an explicit immutable original-to-
   replacement representation (new source identities or versioned active effects),
   including restored/deleted holdings. Either choice needs a consumer/capture
   contract before implementation. Preserve original receipts and snapshots;
   never retarget a Note or saved citation by matching symbol/lot label. If adding
   ordering metadata, freeze new capture semantics and safe legacy eligibility;
   do not quietly change v1 fingerprints or rewrite existing effects.
4. **Review and authority.** Show the bounded affected operation/holding set and
   supplied target replacement separately from unchanged later recorded economic
   inputs. Bind the complete plan, source, settings/origin, intent and reason.
   Existing correction consent explicitly describes the captured frontier: a
   dependent-history writer needs a separately reviewed authority boundary and
   renewed owner consent, not silent expansion of old grants. No new scope name
   or tool is enrolled by this audit.
5. **Failure and atomicity.** If the proposed correction makes a later explicit-lot
   sale impossible, changes an unsupported dependency, loses required evidence or
   exceeds frozen bounds, reject the complete plan. Do not invent purchases,
   opening quantities, cash, acquisition dates, prices or substitute lot targets.
   A successful future commit must atomically include every source/effect/reference
   disposition, common receipt/event and necessary owned chunk invalidation.
   It must recover the original reviewed outcome on retry after later changes.

## Next deliverable and acceptance gate

The ordering/effect-identity direction and original-transition inspector are now
recorded in DEPENDENCY_PLANNING.md. The recorded profile and v2 capture now reject unverified version transitions.
Read-only simulation now covers a single void or same-placement amendment.
A reviewed enrollment and recovery contract remains ahead of any broader writer.
Before enabling that writer, demonstrate unchanged-prefix preservation and cases
covering:

- A buy amended before a partial/exhausting multi-lot sale; explicit versus empty
  lot labels; unknown and known-zero opening basis; independent fee currencies.
- Backdated records, equal date/creation keys, a tie with an unchanged prefix lot,
  later unrelated cash/security rows and history that already contains a void/amend.
- Uncaptured legacy rows, later repairs/direct edits, missing or oversized evidence,
  impossible replay, stale/revoked/narrowed authority and concurrent mutations.
- Unchanged original receipts/captures, explicit reference dispositions and no
  provider/FX/model/embedding or inferred-finance dependency.

A dry-run plan is not authorization to apply it or proof that wider history is
complete. Any installed acceptance requires a newly authorized synthetic fixture
and fully remote creation/pinning. The five current fixtures and Core Portfolio
are not replay or cleanup targets. Broader Portfolio research/import/export/fund
work and the deferred Journal CSV installed test remain separate; this audit does
not declare v4 full management or release acceptance complete.
