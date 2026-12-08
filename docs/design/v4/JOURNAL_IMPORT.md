# Atomic Journal CSV import through MCP

After merged #384, the maintainer accepts installed Hermes Journal review: read
discovery, unknown-unit nulls/withheld curves, gap pagination and oversized date
window rejection. Complete/missing-outcome variants remain covered by automated
tests; the live review corpus did not exercise every coverage state.

This slice adds bounded CSV import to the existing Journal domain. It records
Journal research entries, never Portfolio transactions, cash movements or broker
orders. Imports create new records; they do not amend existing trades or infer
duplicates from symbol/date/price similarities.

## Access and tools

All three tools require **`connection:read` + `journal:read` + `journal:write`**:

| Tool | Input and behavior |
| --- | --- |
| `journal_import_preview` | `csv_text`; validate the entire bounded batch without saving or reserving anything. Returns status, row count/keys and safe row/field issues, not trade values. |
| `journal_import` | Stable `operation_id` plus `csv_text`; all rows commit together with an original batch receipt and per-row outcome identities, or no rows commit. |
| `journal_import_get` | `operation_id`; recover the original receipt and row outcomes after response loss, including after source edits/deletions. Does not repeat import. |

An existing approved Journal writer needs only refreshed tool discovery after
deployment. There is no new scope, `.env` setting, dependency or reauthentication
requirement for that grant. Clients lacking Journal editing still need host
eligibility and explicit owner approval. Journal deletion is independently needed
to remove imported sources; deletion-only/Note-writing grants cannot import or
recover imports. Revocation and current client/grant/token state are checked at
execution, replay, recovery and before MCP result delivery. A permission change
after a write may hide its response: reconnect and reconcile the same operation ID.

Normal deployment must apply additive migration **`0032_journal_import`**. It adds
only owned batch and row outcome tables. No old credentials, request hashes,
receipts, Journal values or financial records are rewritten/backfilled. Repeated
upgrade and binary downgrade preserve outcomes. Owner deletion cascades batch
metadata; there is deliberately no Journal-source FK that could destroy recovery
evidence when an imported source is deleted.

## CSV contract

MCP accepts **1–20 data records**, at most **12,000 UTF-8 bytes**. The separate
**16 KiB whole MCP request** limit includes JSON escaping/envelope overhead and can
reject input before a tool runs. Preview is a read, not a way around transport
limits. Larger imports require explicitly reviewed separate batches, never a new
operation ID to retry an uncertain original batch.

Required exact headers:

```csv
row_key,symbol,direction,entry_date,entry_price,quantity,monetary_currency
alpha,SYNTH-MCP,LONG,2026-01-01T10:00:00Z,100,0.125,USD
beta,SYNTH-MCP,LONG,2026-01-02T10:00:00Z,110,0.25,EUR
```

Optional headers are existing Journal creation fields: `exit_date`, `exit_price`,
`fees`, `strategy`, `setup`, `emotion`, `notes`, `tags`, `rating`. Unknown/duplicate
headers, extra/missing cells, malformed quoting, empty data, duplicate row keys,
NUL characters and excessive input fail validation. UTF-8 BOM, quoted commas,
multiline narratives and Unicode values are supported. A quoted `tags` cell uses
the existing comma-separated labels. Row issue numbers are **logical CSV records**
with header 1; multiline cells mean these are not physical file line numbers.
Issues expose codes and recognized field names, never offending source values.

`row_key` is a caller-chosen stable ASCII identifier, 1–64 characters, starting
with an alphanumeric character and otherwise using alphanumerics, `.`, `_`, `:` or
`-`. It must be unique within the batch; do not generate replacement row keys on
retry. It is not a Journal UUID or integer ID. Keys bind original row outcomes
**within one batch**, not globally across independent imports. Reusing the same
trades/keys under a different batch operation can create duplicates.

All rows use the shared Journal CSV mapping and lifecycle validation. MCP requires
an explicit original monetary unit and timezone-bearing supplied dates. Quantity
is asset units; prices/fees/P&L share the recorded unit. Missing fees default to 0
under the existing creation contract; no currency, date or price is inferred.
`GBP`/`GBp` remain distinct. Aware dates normalize to the existing naive UTC store;
readback still flags unverified legacy timezone provenance. LONG/SHORT, fractional
units, positive finite prices/quantity, nonnegative fees and complete chronological
exits retain shared rules. Derived nonfinite outcomes fail before any domain write.
Narrative/tag/metadata bounds are the same as the typed single-create tool, within
the tighter CSV/transport bounds. Caller owner/resource/revision controls are not
accepted CSV columns. No external URL, file path or arbitrary HTTP target is read.

The legacy browser/HTTP CSV route shares the mapping and creation service, retaining
its existing response shape and older naive-time/unknown-unit compatibility. This
does not retrofit MCP batch identity/receipts into legacy HTTP imports or add the
previously deferred browser import UI.

## Atomicity and recovery

Every row validates before any domain write. A preview is not a reservation or
proof of persistence. A rejected import attempt starts no write, but does not
erase or disprove an earlier/in-flight attempt using that operation ID. Unexpected
storage/transport failures are conservatively uncertain: use `journal_import_get`.
`not_found` alone does not prove that an in-flight batch will never commit.

Rows, applicable Journal-only index invalidation, batch/row metadata, the durable
receipt and first audit event commit atomically. There is no partial-success mode.
The existing receipt hash binds owner-derived batch UUID, action and normalized
rows sorted by stable key. Semantically equivalent ordering/UTC offsets can replay;
keep the original CSV and operation ID to avoid accidental changes. A different
action, row set/key or normalized value under a committed operation ID conflicts.
Operation IDs remain owner-global across Notes and Journal actions and grants.

The batch receipt has `tool=journal_import`, `result_code=imported`, null parent
`record_id` and `resource_revision=1`: this is the immutable **batch manifest
version**, not a trade revision. Its `target_id` is the batch UUID. Each returned
row separately has `row_key`, `resource_id`, original `record_id` and original
`resource_revision=1`. Use the **row's resource UUID** with `journal_get` and later
Journal lifecycle tools, never the parent batch UUID or a possibly reused integer
alias. Edits/deletes use the actual current source revision and separate operation
IDs. Recovery returns original outcomes, not current source state. Deleting source
records does not purge batch row keys/references, original outcomes or saved evidence.

Exact replay returns the original receipt/row identities with `replayed=true`;
it creates nothing, re-commits no mutation and never resurrects deleted rows.
Concurrent authorized retries serialize to one batch. Current authority still
applies after deletion or token/client/grant rotation. Use `journal_import_get`
for batch recovery; single-entry `journal_operation_get` remains separate.

Existing owner admission bounds apply: 30 new operations/minute and 10,000 retained
receipts shared across tools. A batch counts as **one operation**, with at most 20
new sources/row metadata records. Recovery/replay remain possible at capacity.
Receipts/manifests retain metadata and hashes, not CSV bodies or trade narratives;
there is no automatic expiration/cleanup in this slice.

No embeddings, synthesis, provider/FX calls or automatic reindex are requested.
Creation invalidates owned Journal chunks for potentially reused integer source IDs
inside the transaction; other owners/source families remain untouched. Replays and
lookups do not invalidate a refreshed index. Import returns `indexing_requested=false`
and `status=not_observed`, which makes no claim about current source/index coverage.
Use explicit existing Brain indexing when needed. A committed result is not an
index failure because no indexing was requested.

## Installed Hermes acceptance

The implementation merged as #385. The maintainer deferred this installed-client
test on 2026-12-08; no passing acceptance is inferred. Keep this prompt for a later
run while continuing Portfolio prerequisites.

Use a unique short operation prefix once (ASCII, all complete IDs <=64 characters).
Hermes's wrapper needs actual object arguments/calls arrays, not double-encoded JSON;
see [Notes interoperability guidance](NOTE_INGESTION.md). CSV is one string argument.

```text
Test OTUI MCP Journal import using only TWO new clearly synthetic records.
Do not touch existing trades or Portfolio data, use arbitrary HTTP, reindex or
request models/embeddings. Confirm journal_import_preview, journal_import,
journal_import_get, journal_get and journal_delete are available before writing;
if cleanup deletion permission is missing, report and stop.

Choose one fresh short operation prefix and keep it throughout. Use this CSV:
row_key,symbol,direction,entry_date,entry_price,quantity,monetary_currency,fees,notes
alpha,SYNTH-MCP,LONG,2026-01-01T10:00:00Z,100,0.125,USD,0.01,Synthetic MCP import acceptance; not a real trade
beta,SYNTH-MCP,LONG,2026-01-02T10:00:00Z,110,0.25,EUR,0.02,Synthetic MCP import acceptance; not a real trade

Preview and confirm valid/two rows/persisted=false. Under a separate stable
prefix-invalid operation, attempt a copy with beta quantity=-1; expect rejection
before writes and import_get not_found. Do not silently fix/retry this intentional
invalid submission. Then submit the ORIGINAL valid CSV using prefix-import.
Record batch receipt separately from both row resource UUIDs/revisions. Replay
the exact same operation/CSV; verify replayed=true and unchanged original rows.
Recover with journal_import_get and read both sources by row resource UUID.

Delete only alpha using journal_delete with its actual current source revision
and a new stable prefix-delete-alpha operation. Replay the ORIGINAL import again;
verify alpha remains not_found and beta is still available. Cleanup beta with
its current revision and prefix-delete-beta; verify both row UUIDs not_found.
Finally recover the import: its original batch/row outcome identities must remain.

Report step statuses, counts, original revision/replay semantics and separate
not_observed/indexing_requested=false state. Do not reproduce private unrelated
records, balances, grants or narratives. No new operation ID may replace an
uncertain write: reconcile the SAME ID using the correct recovery tool first.
```

Local synthetic storage/CSV/REST/migration/SDK/consent checks and a separately
migrated disposable PostgreSQL probe cover validation, rollback, concurrent retries,
lost acknowledgements and recovery after deletion. Installed Hermes and PR CI remain
due. Full Portfolio management/correction/import/export/funds, fuller private/saved
research and explicit synthesis, plus operational/remote release gates remain v4 work.
