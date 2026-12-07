# Durable agent mutation receipts

Internal foundation after merged #379 and maintainer/Hermes acceptance of Journal
list/detail and cursor paging. Journal monetary currency remains unrecorded and
legacy timestamps remain wall time with unverified timezone. No private test
records or corpus excerpts belong in public acceptance documentation.

This slice implements storage and transaction rules, **not an enabled write
tool**. `notes_upsert_external` is the first reserved operation; `notes:write` is
accepted only by trusted internal storage services. Public OAuth discovery,
authorization, consent and MCP tool registration do not enable it. Existing
connections, API keys, REST writes and Notes indexing keep their current contracts.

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
| Matching ID, target and request hash | Return original committed outcome; do not execute the domain write again. Record replay event. |
| ID reused with another target or request | Commit conflict audit, then return a fixed conflict error. |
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

**Real Note revisions and all Note writer paths are not wired into this foundation.**
The tests use a synthetic revisioned domain, not an assertion that current REST
writes already participate in compare-and-swap. No Journal or financial write
operation is supported by this executor yet; each needs its own typed contract,
authority policy and transaction integration before exposure.

## Persistence and remaining gates

Additive frozen migration `0028_agent_mutation_receipts` creates two portable tables
when absent and preserves existing domain data. Downgrade preserves receipt/audit
evidence. ORM startup and migration-only installations share the same columns,
keys and indexes. Owner deletion cascades both tables. Actor client/grant IDs are
historical labels without credential foreign keys, so credential cleanup does not
erase retry evidence. Receipts store request hashes and outcome metadata, not request
bodies, source text or credentials; audit events store actor/operation/kind/time only.
Access to these tables must still be treated as private operational metadata.

Before enabling Notes ingestion: share revision enforcement across every Note
writer, preserve effective-date/external-ID identity, define absent/deleted-target
rules, separate committed persistence from post-commit indexing status, expose
bounded typed receipt recovery, and add explicit OAuth consent. Receipt/audit
retention, admission/rate limits and capacity policy remain release gates; there is
no automatic cleanup or indexing outbox in this slice. Journal lifecycle/import,
full Portfolio management and remote-client acceptance remain required for v4.

Verification uses synthetic SQLite transaction/race tests, additive migration
parity tests, existing OAuth/real SDK regressions and a separate migrated disposable
PostgreSQL 16 probe. The same receipt suite is added to the guarded PostgreSQL CI
lane; local probes do not replace its result. No production database is touched.
