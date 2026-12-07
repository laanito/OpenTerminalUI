# Shared Journal lifecycle contract

After merged #381 and installed Notes create/index/replay/recovery acceptance,
this shared domain prepared Journal writes. The follow-on
[MCP lifecycle slice](JOURNAL_LIFECYCLE.md) merged as #383 with installed Hermes
acceptance for separately approved routine/destructive tools. The
[review slice](JOURNAL_REVIEW.md) adds bounded unit-aware reads. Journal import and
full Portfolio management remain v4 requirements.

## Shared application service

`backend/services/journal_writes.py` owns create/update/delete validation and PnL
calculation. REST and CSV creation use it; future MCP callbacks must reuse it.
It binds the supplied trusted owner in every lookup, flushes without committing,
and performs no provider, model, indexing or Portfolio operation. The caller owns
the transaction. Foreign and missing entries return the same not-found error.

Updates validate the merged candidate before changing the ORM record. Required
trade fields cannot be cleared with null. Optional text/rating/unit fields can be
cleared; null tags mean an empty tag list. Closing requires exit date and price;
`clear_exit` clears both and outcome. A new exit combined with `clear_exit` is
rejected. LONG/SHORT, fractional asset units, finite positive prices/quantity and
nonnegative fees retain the existing arithmetic. Invalid schema fields return 422;
invalid merged records return 400, stale guards 409 and foreign/missing IDs 404.
No change here links Journal entries to Portfolio executions or changes cash.

Timezone-bearing inputs normalize to naive UTC for the existing timezone-less
storage. Legacy naive wall times are preserved. No per-row timezone provenance is
backfilled, so Journal read tools retain their conservative timezone-unverified
flag. Stronger remote timestamp/provenance semantics remain part of the MCP write
contract; a retrieval timestamp never establishes a trade's original timezone.

## Record identity and revisions

Each new entry has an opaque UUID `resource_id` alongside its existing integer
`id`, plus an optimistic `revision` beginning at 1. ORM updates/deletes check the
loaded revision; stale writers cannot overwrite or delete a newer version.
Updates that change no stored value need not advance the revision.

REST update accepts optional `expected_revision` and `expected_resource_id`.
Delete accepts the same guards as query parameters. The browser sends the captured
pair for edits, deletes and tag changes; older clients can omit them and retain
legacy last-write behavior. A conflict keeps an edit draft. Bulk tag actions remain
individual transactions: completed rows are not undone if another row conflicts;
feedback asks the user to review refreshed entries before retrying.

The UUID distinguishes a new incarnation if SQLite reuses a deleted integer ID,
even when both records start at revision 1. It is not a new Brain source ID or a
Portfolio transaction ID. This is not yet a durable Journal mutation receipt,
delete tombstone registry or retry-safe import contract; those must be specified
and wired before MCP writes are published.

Frozen additive migration `0030_journal_domain` adds the identity/revision/unit
columns and unique resource index. It assigns legacy identities in batches of
500 using a frozen owner/integer-ID UUID derivation, establishes revision 1 as a
new tracking baseline, and leaves currency unknown. It preserves prior IDs,
quantities, fees, outcomes, text, dates, indexes and any existing identity/revision/
unit metadata. It adds columns in PostgreSQL without rebuilding the trade table.
Downgrade preserves the metadata; this is not historical edit reconstruction.

## Explicit monetary units

`monetary_currency` records the denomination shared by entry/exit prices, fees and
absolute PnL. It is optional for compatibility, is never inferred on the backend,
and preserves case: `GBP` and `GBp` are different units. Supported syntax is a
letter followed by up to 15 letters/digits, not a claim of verified ISO membership,
provider denomination or FX support. A unit correction changes no numeric amount;
it is not a currency conversion.

The form offers an explicit recorded-unit field. Symbol-derived guidance is only
a hint and does not populate that field. Blank means unrecorded; a user must
explicitly supply the unit, including for legacy entries. Cards use the recorded
unit or label it unrecorded; they do not silently apply a ticker-derived currency.
The UI withholds monetary aggregate labels for mixed/unknown units. Existing REST
statistics still contain their previous raw aggregates; those are not verified
reporting-currency totals. Unit-aware analytical contracts remain required before
exposing those results through MCP; broader analytics repair remains later work.

CSV accepts the optional `monetary_currency` column. Existing CSV files continue
to import with unknown units. Input/row bounds, durable batch/row receipts and
explicit repeat/partial-failure semantics remain prerequisites for MCP import.

Journal list/detail add resource ID, revision and recorded unit. Legacy unknown
entries still return null unit and `not_recorded_in_journal`; pages containing a
recorded unit report `per_entry_recorded_unit_not_verified`. This describes the
returned records, not global coverage or common denomination.

Brain chunks include recorded unit and changed revision/incarnation metadata.
Untouched legacy baseline metadata backfill preserves the prior source hash;
actual edits and replacement incarnations alter it. Existing source references
remain integer Journal IDs. This slice does not automatically reindex Journal
writes or claim an existing index is fresh; the future write interface must report
persistence and indexing separately.

## Verification and next slice

Synthetic service/REST/read/migration tests cover rollback, owner boundaries,
close/reopen, stale revisions, reused integer IDs, unit case and legacy data.
The guarded PostgreSQL lane gains an actual migrated-database service contract.
A separate disposable PG16 probe checks legacy migration preservation, concurrent
updates, stale ORM writers and read projection. Focused frontend/Chrome journeys
cover the recorded unit and captured edit guards. PR CI remains pending.

The [lifecycle slice](JOURNAL_LIFECYCLE.md) implements explicit named mutation
policies/scopes, original-outcome receipts/lookup and typed create/edit/close/reopen/
delete tools with bounded inputs and atomic index invalidation. It requests no
embeddings. Installed acceptance and full import/read-review
coverage and installed-client acceptance remain required before completing v4.
