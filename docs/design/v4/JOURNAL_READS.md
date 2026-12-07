# Owner-scoped Journal inspection through MCP

After #383's accepted lifecycle, [Journal review](JOURNAL_REVIEW.md) adds statistics,
calendar, recorded closed-P&L curves and deterministic gap checks under the same
Journal read permission. It requires explicit bounded entry-date filters and
preserves per-unit/outcome coverage. Existing list/detail contracts below remain.

After merged #378, the maintainer's Hermes report accepts the tested private Note
retrieval cases: the covered query returns citations and the unrelated query
abstains at the default cutoff. This validates those cases, not general semantic
accuracy. Direct Journal inspection is now implemented under its own permission.
After #379, maintainer/Hermes accepts list/detail and a subsequent cursor page.
This validates the tested read workflow; full lifecycle writes remain work.

## Available tools

| Tool | Input | Result |
| --- | --- | --- |
| `journal_list` | Optional typed `filters`, `limit` 1–50 (default 20), optional positive `before_id` | Bounded summaries, explicit continuation and page/coverage issues. Narratives are not selected from the database. |
| `journal_get` | Positive current integer `entry_id` and/or opaque `resource_id` UUID | One owned record with bounded narrative, or `not_found` / `unavailable`. Both supplied constrain the same record; prefer UUID after retries/deletion. |

Both require **`connection:read` + `journal:read`**. The runtime binds the owner
from the live grant, then the domain service includes that owner in every query,
including cursor and detail lookups. Foreign and nonexistent IDs share the same
not_found or invalid_cursor outcomes. There is no administrator bypass, caller
owner selector or unscoped total count. Discovery and calls are gated independently,
including suppression of a result when permission is revoked during the request.
Tool annotations are descriptive; they are not the enforcement mechanism.

Journal permission includes its recorded trade details and narrative. It does not
permit Journal writes, imports, deletion, portfolio reads, Note search, or generation.
The separate [lifecycle permissions](JOURNAL_LIFECYCLE.md) require Journal reading
as a prerequisite; read-only grants still cannot discover or call mutation/recovery
tools. Integer IDs may be reused after deletion; opaque resource UUIDs do not change
to point at a replacement record.
Likewise `research:notes` does not permit Journal access. Even when both are granted,
`research_search` retains its existing Note-only source/context boundary; no indexed
Journal text is silently added. `connection_status.private_research=true` identifies
approved private-read capability; inspect its tool list to learn the actual scope.
`financial_writes` remains false.

## Existing data semantics

The existing owner/filter/serialization rules are factored into a shared service
used by REST and MCP. Existing REST response fields, filters, unpaginated list
behavior and write contracts remain unchanged. MCP applies its own bounded projection
and typed result around those shared rules, without calling endpoint functions.

Returned prices, quantities, fees, recorded P&L and P&L percentage are stored values.
No market quote, return recalculation, FX conversion, portfolio reconciliation or
record update occurs. Quantity is explicitly **asset units**, including fractions;
fees are monetary amounts. The [shared domain slice](JOURNAL_DOMAIN.md) adds an
optional recorded `monetary_currency`, resource UUID and optimistic revision.
Legacy currency remains null with `not_recorded_in_journal`; a page with recorded
units reports `per_entry_recorded_unit_not_verified`. Case is meaningful, including
GBp versus GBP. No currency is inferred from tickers and no common denomination is
claimed for mixed records. Existing integer IDs and paging remain unchanged.

Journal timestamps use legacy timezone-less storage. Their values are returned as
recorded with `timestamp_semantics=recorded_wall_time_timezone_not_verified`.
`checked_at` is the UTC retrieval check, not a trade or market timestamp. The tool
does not convert historical wall times or reconstruct what was known at a past date.

## Filters and paging

`filters` accepts only `symbol`, `strategy`, `emotion`, `start_date`, `end_date`
and `tags`. Unknown fields (including owner/user selectors) are rejected.
Dates filter the **recorded entry date**, inclusively through the end of the last
calendar day. Start must not follow end. They are not exit dates or verified UTC
market sessions. Symbol (20 chars), strategy (100) and emotion (50) preserve REST's
case-insensitive pattern behavior: symbol adds surrounding wildcards; strategy and
emotion use the supplied pattern. SQL binds values; no arbitrary SQL is accepted.
Tags are at most 20 nonblank strings of at most 64 characters, normalized/deduplicated
like REST and matched exactly, case-sensitively with **all** tags required.

Ordering is descending entry_date, then descending ID. Pass the returned
`next_before_id` with the same filters to continue. Anchors are looked up under the
same owner/base filters. A removed or no-longer-applicable anchor returns
`invalid_cursor`; it does not restart the list or reveal a foreign entry.

This is live keyset pagination, not a frozen export or snapshot. Concurrent edits
can change ordering/coverage across requests. No pagination state is persisted.

Tag filtering reuses the existing exact membership rule across SQLite/PostgreSQL,
with at most 2000 candidate records scanned per request (plus one lookahead).
If a scan budget is reached, the response is partial with `scan_limit_reached`
and a continuation, even if this page has zero entries. Continue whenever
`has_more=true`; an empty partial page is not an empty Journal. When a full result
page is found, the cursor keeps the next matching entry available for the next call.
No-tag pages fetch only their bounded page and one lookahead.

## Bounded content and failure states

List entries omit the narrative entirely. Detail reads select at most 20,001
narrative characters in SQL, return a prefix of at most **20,000**, and separately
report its original length in `notes_characters`. Output tags are bounded to 100
strings of 64 characters each. Any clipping is declared in `truncated_fields`
(`notes` and/or `tags`), with partial status and `fields_truncated`; no stored value
changes. A clipped result is not a full export and must not be blindly round-tripped
into a future write.

List statuses distinguish available, empty, partial, invalid_cursor and unavailable;
detail distinguishes available, partial, not_found and unavailable. None, zero and
missing exit values retain their stored distinctions. Non-finite/invalid source
records or database failures produce unavailable, not fabricated zero values or
raw private errors. Wrapper logs contain exception class only. No Notes index,
embedding service, chat/deep model, market provider or sample record is used.

## Consent and Hermes setup

After deploying the merged image, preserve the desired existing scopes and add
`journal:read` to the host-registered client's ceiling, then reconnect:

```sh
docker compose exec backend python -m scripts.register_oauth_client \
  --client-id hermes --update-scopes \
  --scope connection:read --scope market:read --scope market:history \
  --scope market:technical --scope research:notes --scope journal:read
hermes mcp login otui
```

Explicitly select **Allow Journal reading** on browser consent. The checkbox states
that trade details and narratives are readable and that changes/generation are
not allowed. It appears only when enabled for that client; a ceiling change or
refresh never expands old grants. Journal-only consent does not grant private Note
search; the approval summary reflects the selected combination. No new environment
variable, migration, provider or dependency is required for this slice.

Suggested installed-client acceptance prompt (results can contain private trades):

```text
Test OTUI MCP Journal reads only. Call connection_status and report capabilities.
Call journal_list(limit=2); report status, pagination and denomination/time caveats.
If entries exist, use only a returned ID for journal_get and report its read status,
quantity/fee units, whether currency is recorded, and any truncation. Follow one
next_before_id with unchanged filters if available. An empty Journal is valid;
do not create test records. Do not copy private narratives or balances into public
reports. Do not guess other IDs, call write/import/generation tools, reindex or
change anything. Journal permission does not expand research_search sources or
allow portfolio access. Keep note and Journal source identities separate.
```

## Validation and remaining work

Synthetic service/REST regressions cover ownership, all current filters, inclusive
day boundaries, stable equal-date pagination, foreign/missing cursors and details,
empty scan-budget pages, fractional units/fees, zero versus None, safe invalid-data
failure, read-only SQL and explicit text bounds. Actual SDK HTTP OAuth profiles
cover older, Journal-only and combined grants, scope-filtered discovery, owner
binding, invalid/spoofed filters, token refresh and in-flight revocation. Frontend
and desktop/mobile Chrome tests cover independent readable consent.

A migrated-database Journal contract is added to the existing guarded PostgreSQL
CI module, and the migration-only table checklist now requires journal_entries.
Local disposable PostgreSQL verification and actual CI results are recorded in the
PR; no production records, provider or deployment are involved.

Installed Hermes list/detail/paging acceptance is recorded after merged #379.
The [shared Journal domain](JOURNAL_DOMAIN.md) now implements reusable REST/CSV
lifecycle validation, revision/identity guards and recorded units. The
[lifecycle tool slice](JOURNAL_LIFECYCLE.md) merged as #383 with installed Hermes
synthetic lifecycle/replay/conflict/recovery acceptance. The
[unit-aware review tools](JOURNAL_REVIEW.md) are implemented pending installed
acceptance; bounded import remains due. Full Portfolio
management, broader protected retrieval and explicit Brain synthesis remain v4
work. These read tools do not complete the release.
