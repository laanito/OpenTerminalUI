# External Note ingestion through MCP

After merged #380, this slice wires durable receipts into real Notes and enables
an independently approved `notes:write` capability. It does not grant Journal,
portfolio, financial-context Note, promoted-Brain Note or deletion access. Private
Note search still needs its separate `research:notes` permission. MCP remains off
by default and uses the existing same-origin OAuth transport; no new `.env` setting
or model provider is introduced.

## Enable deliberately

Update the registered client's scope ceiling using the existing host CLI. Include
all scopes that client should retain: this command replaces its ceiling. For a
Hermes registration eligible for all current tools:

```sh
python scripts/register_oauth_client.py --client-id hermes --update-scopes \
  --scope connection:read --scope market:read --scope market:history \
  --scope market:technical --scope research:notes --scope journal:read \
  --scope notes:write
```

Existing grants do not gain write authority. Reconnect and explicitly select Note
ingestion on the consent screen. The screen describes replacement authority and
optional embeddings, independently of Note search and Journal reads. Check
`connection_status.note_writes=true`; `financial_writes` remains false.

## Three bounded tools

All three require `connection:read` plus `notes:write`. The owner comes from the
current grant, never a tool argument. Source identity uses the existing HTTP
contract's owner/source/external-ID UUID, so an existing API-ingested Note is the
same record, not a duplicate.

| Tool | Purpose |
| --- | --- |
| `notes_external_status(identity)` | Look up one explicit lowercase `source` and `external_id`; return Note ID, existence and current revision, without body/search. A deleted identity retains its revision. |
| `notes_upsert_external(operation_id, note, index=true)` | Create or replace that Note with an expected revision. Return the original committed receipt and a separate indexing observation. |
| `notes_operation_get(operation_id)` | Reconcile an original outcome after response loss. No write repeat or embedding request. `not_found` is not proof that an in-flight call will never commit. |

`note` retains existing source/external ID/body/title/symbol/tags/effective-time
meaning. Source is 1–16 lowercase letters/digits/underscore/hyphen, starting with a
letter/digit; external ID is nonblank and at most 38 characters. Body is nonblank,
up to 10,000 characters; title 256; symbol 64; up to 30 input tags of 64 characters.
The adapter adds `external` and `source:<source>` tags. Context is only `general`,
`security`, `watchlist` or `news`. Extra fields, caller owner selectors and financial
contexts are rejected. The transport's existing **16 KiB total request** bound can
be tighter than character bounds, particularly with Unicode; split source material
into deliberate independent identities rather than retrying an oversized request.

`expected_revision` is required. Use status first: zero means never created; a
positive revision is required for an edit or deliberate recreation. A mismatched
revision never overwrites newer content. Inspect/review the latest state before a
new intentional edit; do not automatically substitute a newer revision into an old
request. A new operation with identical resulting content reports `unchanged`
without advancing Note recency. Omitted effective time preserves an existing value;
explicit null clears it. Supplied effective times must have a timezone and are
normalized to UTC. The existing HTTP API's null-preserves behavior is unchanged.

Choose a new stable operation ID for each intentional change. On uncertainty, keep
the **same operation ID and exact normalized request**, or use receipt lookup.
Changing target, content or expected revision under the same ID conflicts. A replay
returns the original revision/result, not the current Note: later edits and deletion
are not undone. Receipts store hashes/outcome metadata, not content or credentials.

## Shared writers and deletion

Additive migration `0029_note_revision_clocks` introduces an owner-bound clock per
Note identity, backfilling existing Notes at revision 1 without changing their text,
dates or financial data. The clock has no Note foreign key: deletion advances it
and removes the Note while retaining the clock. Recreation advances it again,
preventing the old revision-1/deleted/recreated-revision-1 ambiguity. Owner deletion
cascades clocks and receipts; downgrade preserves clock evidence.

Browser Note create/edit/delete, HTTP external ingestion and reviewed Brain
promotion all use owner serialization and advance the same clock. REST adds a
`revision` response field and optional `expected_revision` on `PUT /api/notes/{id}`.
The legacy external HTTP upsert remains unconditional. Legacy clients can still
perform their previous writes, which
now invalidate stale MCP edits. The browser sends the revision captured when the
edit starts; a 409 preserves the open draft and explains that the Note changed.
This covers application writers, not external SQL bypassing application services.

## Indexing is a separate outcome

A receipt confirms Note persistence even if the configured embedder is offline.
With `index=true`, only that Note's deterministic chunks are embedded, after the
receipt transaction has committed and with no locks held during provider work.
No synthesis, other-source indexing or index DDL occurs. The adapter rechecks live
OAuth/target authority and the saved revision before committing vectors and pruning
only that Note's old chunks. Existing native pgvector columns are mirrored for this
Note; no extension, column or index is provisioned. Without that column, canonical
JSON embeddings remain available to the existing fallback paths.
When native mirroring is incomplete, Brain search uses its existing canonical JSON
ranking for the selected owner/source scope, rather than silently omitting newly
ingested rows from a partially populated native index.

Indexing has a 20-second cooperative deadline. A database worker may finish after
cancellation; `unavailable` is not proof that no index write occurred. Inspect the
current state with receipt lookup. Status is `current`, `missing`, `stale`,
`not_requested` or `unavailable`, with a check timestamp. `current` means matching
current source hashes and valid vectors, not verified embedding-model identity or
future freshness. An old receipt does not reindex a newer Note revision. A retry of
the same operation can retry indexing without repeating the Note write. There is
no durable indexing job/outbox or automatic retry; the existing explicit Brain
reindex workflow remains available.

## Admission and evidence retention

New operation IDs are limited to **30 per owner per rolling minute**, across
clients/grants, and **10,000 retained receipts per owner**. Old receipt recovery and
same-operation retries remain available at those limits. A rate/capacity rejection
returns `mutation_admission_limited` and commits no new Note or receipt. Do not
rotate IDs to evade it. Receipts and revision clocks are retained until owner
deletion; they are not silently expired, since doing so could turn a retry into a
new mutation. Durable audit records retain the first occurrence of each operation/
kind (`applied`, `replayed`, `conflict`, `looked_up`), not every repeated poll or actor.
New audit growth is at most four records per retained operation; first actor/time
metadata remains private. Existing audit evidence is preserved.

These are conservative initial ingestion controls. Wider remote-service admission,
client administration and operator cleanup/export policies remain v4 release work;
this does not complete the Journal/Portfolio lifecycle scope.

## Installed Hermes acceptance

Reconnect with explicit write consent before testing. Synthetic acceptance prompt:

> Test only the OTUI external Note workflow. You may create and edit one clearly
> synthetic Note, source `hermes_test`, using a unique external ID of at most 38
> characters. Do not modify any existing research, Journal or portfolio record.
> Check connection status; inspect the new identity and report its revision. Create
> it with expected revision 0 and a stable operation ID, then retry exactly that
> call and verify the same Note/revision with replayed=true. Inspect its receipt.
> Intentionally try a changed body under that same operation ID; report the conflict
> without choosing a new ID automatically. Make one deliberate synthetic edit with
> a new ID and the current expected revision, then try another ID with the stale
> revision and verify rejection. Report persistence separately from indexing,
> including missing/unavailable states, without inventing success. Do not run a
> full Brain reindex or synthesize an answer. Leave the labelled synthetic Note for
> manual cleanup; there is no MCP deletion permission. Do not publish private text.

After merged #381, the maintainer accepts installed Hermes creation, targeted
indexing, exact same-operation replay and receipt lookup. The live test kept the
original identity, revision and commit time. Broader live edit/conflict coverage
is not claimed; those paths have synthetic regression coverage.

Small models are intentional interoperability targets. The installed test exposed
a Hermes bridge formatting issue: `tool_call 'calls' is not valid JSON` means a
malformed JSON-encoded `calls` string was rejected by the bridge. Use its advertised
array/object envelope, without double-encoding. For example, a read-only lookup:

```json
{"calls":[{"name":"mcp__otui__notes_operation_get","arguments":{"operation_id":"synthetic-operation-1"}}]}
```

The nested Note schema worked once the wrapper was corrected; no OTUI schema
change or larger model was required. A reconstructed valid payload is not the raw
failed call. Diagnose the actual wrapper without exposing credentials/private
logs, and reconcile uncertain writes under their original operation IDs.

Local verification uses synthetic domain/cross-writer/concurrency/indexing tests,
real OAuth/MCP SDK profiles, migration checks, desktop/mobile Chrome consent and
isolated disposable PostgreSQL. This acceptance does not complete the v4 release.
