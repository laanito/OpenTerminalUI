# Journal lifecycle through MCP

After merged #382's shared Journal domain, this slice adds intentional lifecycle
tools. They change private Journal records, **not Portfolio transactions, cash,
positions or broker orders**. Import and analytical/review workflows remain separate
v4 work; this is not the full Journal/Portfolio release finish line.

## Authority and setup

| Scope | Authority |
| --- | --- |
| `journal:read` | Existing bounded list/detail; detail can now select an opaque resource UUID. |
| `journal:write` plus `journal:read` | Create, edit, close and reopen owned Journal records. Does not allow deletion. |
| `journal:delete` plus `journal:read` | Delete owned Journal records and their indexed chunks. Does not imply create/edit authority. |

All require `connection:read`. Recovery requires Journal reading plus the current
permission for the **original action**; editing authority cannot recover a deletion
receipt, and deletion authority cannot recover a creation receipt. Discovery hides
recovery from read-only grants. Ownership, current client/grant/token state and
required scopes are checked again at execution/replay/lookup. Live foreign and
missing resources share the same not-found error.

Update the host's registered client ceiling, preserving all scopes it should retain.
For eligibility for all current tools, including separately selectable deletion:

```sh
python scripts/register_oauth_client.py --client-id hermes --update-scopes \
  --scope connection:read --scope market:read --scope market:history \
  --scope market:technical --scope research:notes --scope notes:write \
  --scope journal:read --scope journal:write --scope journal:delete
```

This replaces the ceiling and does not expand old grants. Reconnect and explicitly
approve Journal reading, editing and, if wanted, deletion. Editing/deletion remain
disabled until reading is selected; removing reading clears both dependent choices.
The backend enforces the same prerequisite. No new environment variable, provider
or default startup enablement is introduced. Connection status adds `journal_writes`
and `journal_deletes`. `financial_writes=false` still means capital/Portfolio/broker
writes are unavailable; inspect the explicit Journal flags for research-record edits.

## Tools and identities

| Tool | Required input / behavior |
| --- | --- |
| `journal_create` | Stable `operation_id` and bounded `entry`; explicit monetary unit and timezone-bearing entry/exit dates. Can record an open or already completed trade. Server derives the resource UUID from owner/operation identity. |
| `journal_update` | Operation ID, returned `resource_id`, current `expected_revision`, nonempty `changes`. Does not transition open/closed state; it can correct an already closed exit while keeping the record closed. |
| `journal_close` | Operation ID, resource UUID, expected revision, `exit` with exit price and timezone-bearing date. Optional total fees and recorded unit. Already-closed records conflict under a new operation ID. |
| `journal_reopen` | Operation ID, resource UUID and expected revision. Clears exit/outcome of a closed record; retains entry, fees, unit and narrative. Already-open records conflict under a new operation ID. |
| `journal_delete` | Operation ID, resource UUID and expected revision, with separate deletion authority. Removes only that Journal record and its current index chunks. |
| `journal_operation_get` | Operation ID only; recover original outcome and separately observe current source/index state. Does not repeat an action or request embeddings. |

`resource_id` in tool inputs comes from a read entry's `resource_id` or a mutation
receipt's `target_id`. Never substitute the integer `record_id`: it is the original
legacy locator and may be reused after deletion. `journal_get(resource_id=...)`
reads by opaque identity. Existing integer `entry_id` remains supported; if both
are supplied they constrain the same record, with no fallback to another incarnation.

Create requests cannot choose an owner, integer ID, resource UUID or revision.
Updates reject extra/control fields such as caller owner IDs or `clear_exit`.
Omission preserves fields; explicit null clears only nullable metadata, including
recorded unit. Null tags clear tags. Null required numeric/date/symbol fields fail
merged validation without applying a partial edit. Do not silently truncate fields
or split one trade into multiple records to fit a tool limit.

New narrative input is bounded at 20,000 characters, tags at 20 labels of at most
64 characters, and existing editable source size is checked before loading its
narrative (20,000 characters and 8,192 characters of tag JSON). Oversized legacy
entries return an explicit bounded-source error for edits; deletion uses a lean
projection and does not need to fetch their narrative. The shared **16 KiB total
MCP request** limit can be tighter than field character limits, especially with
Unicode. Review/shorten a draft explicitly or use the existing browser workflow;
do not invent replacement operation IDs to work around an uncertain response.

## Units, time and outcomes

New entries require an explicit original monetary unit, shared by prices, fees and
absolute PnL. Case is preserved (`GBP` and `GBp` differ); there is no quote lookup,
FX conversion, market validation or inferred currency. Closing a legacy unknown-unit
record requires the caller to supply its original unit; a conflicting known unit
requires deliberate correction through `journal_update`. Monetary edits require a
known resulting unit. Narrative-only edits can preserve an unknown legacy unit.

Supplied dates must have an offset and normalize to UTC before the existing shared
service stores them. Unspecified legacy wall times remain unchanged and timezone
unverified. Date ordering follows normalized supplied values and preserved stored
labels; it does not reconstruct the original timezone of an old entry. Do not guess
missing timezone/denomination or automatically advance an expected revision after
conflict. Review the source and use a new operation ID for a new intentional change.

The shared REST/CSV service performs the validation and PnL arithmetic. Nonfinite
derived outcomes fail transactionally even when individual input floats are finite.
No quantity/cash operation, portfolio reconciliation or SHORT-position accounting
is inferred from a Journal entry.

## Durable receipts and retries

The fixed internal receipt registry now names Notes upsert and the five Journal
mutations. It is not a generic action/HTTP execution tool. The versioned hash binds
action, target and normalized request (including expected revision). Existing Notes
hashes stay unchanged. Operation IDs are global per owner across actions: reusing an
ID for a different action, target or request conflicts. Token/client/grant rotation
cannot turn an exact retry into a duplicate entry.

Domain mutation, applicable Journal chunk invalidation, receipt and first audit
event commit together. Unexpected failures are conservatively `outcome_unknown`;
reconcile with the same operation ID instead of guessing that rollback occurred.
An action may have committed even if permission changed before its response. A
missing receipt does not prove that an in-flight call will never commit.

Receipts return the original result, commit time, `target_id`, revision and optional
`record_id` legacy integer alias. Close/reopen report `updated`; unchanged edits can
report `unchanged`. For `deleted`, `resource_revision` is the **last removed version**,
not a newly invented live revision. `replayed=true` means the existing committed
receipt was returned; nothing was re-executed or re-committed. Deletion receipts and
older outcomes remain recoverable after the source disappears. Replaying a prior
create/delete never resurrects the old record or mutates a replacement integer ID.

Frozen additive migration `0031_agent_record_reference` adds only a nullable BIGINT
receipt alias, without a Journal foreign key, backfill, credential change or rewrite
of Notes hashes/actors/revisions. Old Notes aliases remain null. Downgrade preserves
outcome evidence. Receipts contain metadata/hashes, not narratives or trade values.
The existing shared owner admission limits (30 new operations/minute and 10,000
retained receipts), first-event audit bounds and recovery-at-capacity rules apply.

## Indexing is explicit and separate

Lifecycle tools request **no embeddings, model synthesis, provider or index DDL**.
A changed/deleted entry invalidates only its owned Journal chunks in the same
transaction; creation also clears stale chunks for a reused integer ID. Unchanged
edits, receipt lookup and exact replay do not invalidate a fresh index. Other source
families and owners remain untouched. Existing saved Brain answers/captured evidence
are not deleted or regenerated by these tools.

Every result reports a separate index observation: `current`, `missing`, `stale`,
`source_deleted` or `unavailable`, with `indexing_requested=false`, check time and
observed live revision when available. It describes the current resource, not the
original receipt revision. `current` means matching current source hashes and
internally valid stored vector shapes; current provider/model compatibility and
future freshness are not established. `source_deleted` means the resource is absent,
not that every historical capture has been purged. Use the existing explicit Brain
reindex workflow when retrieval needs refreshed Journal content. There is no durable
index job, automatic retry or newly exposed indexing tool in this slice.

## Installed-client acceptance

Use a fresh short test prefix once, retain it throughout, and supply actual returned
IDs/revisions. Hermes's bridge takes an actual `calls` array and object `arguments`,
not double-encoded JSON strings; see [Notes guidance](NOTE_INGESTION.md).

> Test only one clearly labelled synthetic Journal record through OTUI MCP. Confirm
> Journal reading/editing/deletion capabilities before writing; if unavailable,
> report and stop. Do not use existing trades, Portfolio records, arbitrary HTTP or
> API-key fallbacks. Choose a unique test prefix once; keep every resulting operation
> ID stable on retries. Create symbol SYNTH-MCP, LONG, entry 2026-01-01T10:00:00Z,
> entry price 100, quantity 0.125, fees 0.01, monetary_currency USD, notes explicitly
> saying this is synthetic MCP acceptance and not a real trade. Record receipt
> target_id (the resource UUID), record_id and revision. Repeat the exact creation
> and verify replay with unchanged original receipt. Read by resource UUID. Edit
> the synthetic narrative with a new operation ID/current revision, then verify an
> intentional stale-revision attempt is rejected without automatically fixing it.
> Close at 110 on 2026-01-02T10:00:00Z, reopen, then delete, using new operation IDs
> and actual returned revisions. Retry the exact deletion and recover its receipt;
> verify the resource UUID is not found. Report original receipts separately from
> index observations; do not call missing indexing a failed save or replay another
> write. Do not request embeddings/reindex or touch any other record. On uncertain
> responses, reconcile the same operation ID before any retry or new action.

Local validation uses synthetic service/storage/REST/migration/SDK/consent/Chrome
checks and a separate migrated disposable PG16 probe, including pre-upgrade Notes
receipt replay and lost deletion acknowledgement. After merged #383, the maintainer
accepts all seven installed Hermes synthetic lifecycle steps, including rejected
stale revision, exact create/delete replay, recovery and UUID not-found after
deletion. No indexing was requested. This does not establish small-model wrapper
compatibility. The next [unit-aware review tools](JOURNAL_REVIEW.md) remain pending
installed acceptance; import, fuller private research and all Portfolio management
remain v4 work. CRUD alone does not close the release.
