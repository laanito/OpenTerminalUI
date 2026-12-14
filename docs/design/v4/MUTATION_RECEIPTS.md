# Durable agent mutation receipts

Internal foundation after merged #379 and maintainer/Hermes acceptance of Journal
list/detail and cursor paging. Journal currency was unrecorded at that stage;
the later domain contract adds optional recorded units. Legacy timestamps remain
wall time with unverified timezone. No private test
records or corpus excerpts belong in public acceptance documentation.

The original #380 slice implemented only internal transaction rules. The follow-on
[Note ingestion workflow](NOTE_INGESTION.md) now wires real Note clocks, all
application writers, separate indexing outcomes and explicit `notes:write` consent
into this foundation. The [Journal lifecycle](JOURNAL_LIFECYCLE.md) adds fixed
create/update/close/reopen/delete policies. [Journal import](JOURNAL_IMPORT.md) adds
one fixed atomic-batch policy plus separately retained original row outcomes; its
parent receipt has no integer source ID and manifest version 1. Existing grants
do not gain new scopes; import uses already-approved Journal editing/reading.
[Portfolio account metadata](PORTFOLIO_ACCOUNT_WRITES.md) adds two fixed policies
for zero-cash account creation and revision-checked metadata edits, with no integer
record alias. Current account authority also gates replay/recovery after deletion.
[Reviewed Portfolio deletion](PORTFOLIO_DELETION.md) adds a separate fixed
policy and destructive scope, with atomically consumed content review and last
removed account-settings version in the receipt. Recovery retains original-action
authority. [Recorded Portfolio operations](PORTFOLIO_OPERATIONS.md) add one fixed record
policy and an immutable original manifest (version1, original transaction/account/
event/lot context). Receipt target is the original transaction UUID; it survives
source deletion without replaying financial effects. This is recorded cash/trade
history, not broker execution, verified buying power, currency editing or correction.

## Execution and recovery

`AgentMutationStore` receives the existing OAuth store/session factory. Each call
owns a fresh transaction. It preflights the token, locks the owner, client and
grant, then checks live authority again in that transaction. SQLite acquires its
writer with `BEGIN IMMEDIATE`; PostgreSQL serializes operations per owner across
different grants. Current authority is checked again before commit. No provider,
embedding or model call belongs inside these locks.

The caller supplies a stable operation ID (1–64 ASCII letters/digits or `._:-`,
starting with a letter/digit), a canonical UUID target and a domain-normalized JSON
request. The executor bounds depth, nodes and encoded size (64 KiB), sorts object
keys and hashes a versioned tool/target/request envelope. The domain receives a
detached snapshot of that same request. This is deterministic JSON after domain
normalization, not a claim that arbitrary equivalent JSON values hash identically.

| Situation | Outcome |
| --- | --- |
| New owner/operation ID | Domain change, original-outcome receipt and applied audit event commit together. |
| Matching ID, target and request hash | Return original committed outcome; do not execute the domain write again. Retain the first replay event. |
| ID reused with another target or request | Commit the first conflict event, then return a fixed conflict error. |
| Domain expected revision is stale | Domain raises revision conflict; no receipt or change commits. |
| Exception before commit | Transaction rolls back. Unexpected database/transport failures are reported conservatively as `outcome_unknown`. |
| Lost response or service restart | Internal lookup by owner/operation ID returns the stored original outcome after current authorization. An unknown ID returns no receipt. |

The key is `(owner_id, operation_id)`, independent of access-token rotation or a
replacement grant. Reconciliation/replay still requires current `notes:write`
authority and a mandatory domain target check. A revoked grant, disabled client,
reduced client ceiling, expired token/family, foreign owner or failed target check
cannot retrieve the receipt. No caller-supplied owner or generic HTTP action exists.

Receipts report `created`, `updated` or `unchanged`, domain revision, target,
operation ID and commit time. `original_committed_outcome_not_current_state` means
exactly that: replaying revision 1 after a later edit to revision 2 returns the old
receipt and leaves revision 2 intact. Lookup is not a current-resource read, and a
missing receipt does not establish an outcome while another operation is in flight.

## Trusted domain boundary

Both callbacks are synchronous trusted application code using only the supplied
Session. `authorize_target` must return None on success or raise a fixed safe
error; boolean guards fail closed. It must enforce current owner/context/account
authority for execution, replay and lookup, including its deliberate deleted-target
policy. It must not reject replay merely because the original edit revision is old.

`apply` validates domain input and enforces the expected revision on the actual
write, returning a typed `MutationOutcome`. It must not commit, use another
connection, perform network I/O or bypass shared writer rules. The executor rejects
async callbacks and blocks Session commits inside callbacks, so reusing a handler
that commits prematurely fails. This guard is not a sandbox against trusted code
deliberately using raw driver commits or other connections.

The [Note workflow](NOTE_INGESTION.md) implements real revision clocks and writer
serialization. Legacy HTTP writes may omit expected revisions but advance the same
clock; browser edits and MCP support compare-and-swap. The fixed Journal policies
reuse the shared Journal domain and require current Journal reading plus action-
specific editing or deletion authority. There is no generic action dispatch tool.
Nullable `record_id`, added by migration0031 without a domain foreign key, retains
the original integer Journal alias after deletion; old Notes values stay null.
Journal deletion receipts report the last removed revision. Other outcomes retain
their original meaning; `replayed` never means an action was re-committed.

## Persistence and remaining gates

Additive frozen migration `0028_agent_mutation_receipts` creates two portable tables
when absent and preserves existing domain data. Downgrade preserves receipt/audit
evidence. ORM startup and migration-only installations share the same columns,
keys and indexes. Owner deletion cascades both tables. Actor client/grant IDs are
historical labels without credential foreign keys, so credential cleanup does not
erase retry evidence. Receipts store request hashes and outcome metadata, not request
bodies, source text or credentials; audit events store actor/operation/kind/time only.
Access to these tables must still be treated as private operational metadata.

The initial Note policy retains receipts until owner deletion, caps new receipts
at 10,000 per owner and admits 30 new operations per rolling minute per owner.
Recovery/replay remain available at those limits. Audit retains the first event
of each kind per owner/operation, bounding new growth to four records per receipt;
it is not a log of every repeated poll or actor. Existing evidence is preserved.
There is no automatic cleanup or indexing outbox. Broader operator lifecycle and
remote-service admission controls remain release work. Journal lifecycle/import,
full Portfolio management and remote-client acceptance remain required for v4.

Verification uses synthetic SQLite transaction/race tests, additive migration
parity tests, existing OAuth/real SDK regressions and a separate migrated disposable
PostgreSQL 16 probe. The same receipt suite is added to the guarded PostgreSQL CI
lane; local probes do not replace its result. No production database is touched.
