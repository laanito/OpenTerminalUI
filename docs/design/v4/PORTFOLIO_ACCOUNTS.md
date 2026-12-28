# Shared Portfolio account settings

This prerequisite extracts account management from the REST router into
`backend/services/portfolio_accounts.py`. It prepares reuse by MCP without
publishing Portfolio tools or expanding OAuth scopes. `financial_writes` remains
false. Journal CSV import installed acceptance is deferred at the maintainer's
request (2026-12-08), not passed; that does not block this prerequisite.

The follow-on [MCP metadata slice](PORTFOLIO_ACCOUNT_WRITES.md) now reuses this
foundation for zero-cash creation, revision-checked name/mandate/benchmark edits
and durable receipt recovery under separate consent. Currency edits, funded
creation, financial operations and deletion remain outside that permission.

## Shared lifecycle and ownership

The service creates, looks up, updates and deletes owned accounts. It flushes
without committing; the caller owns the transaction and authorization. Missing
and foreign accounts both return 404. Mutation lookups reserve a SQLite writer
or lock the owned PostgreSQL account row. It calls no provider, model or embedding
service and records no trades, cash movements or FX conversions. Account deletion
retains the existing database cascades that remove its holdings and ledger rows.

`primary_account` is a pure lookup: earliest creation date, then account UUID as
the stable tie-break. An empty owner has no primary account. The legacy
`primary_portfolio(create=True)` wrapper retains its documented default-account
creation and commit behavior for existing REST consumers. A future MCP primary
read must use the pure lookup; there is no primary-set workflow to invent.

New input limits match name/benchmark storage bounds (128/32 characters), cap
new thesis text at 20,000 characters, and reject non-finite or negative opening
cash. Currency remains a normalized three-letter ISO-style code, not verified
ISO membership. Existing persisted descriptions are not truncated or revalidated
when a caller patches another field.

The shared creator now also preserves [creation-time opening-cash evidence](OPENING_CASH_ORIGIN.md)
in nullable metadata fields (migration0039), with no inferred backfill of old rows.
This adds no public input or funded-base edit capability. The creation timestamp
is recording evidence, not a verified funding time.

The legacy REST patch contract is retained:

| Input | Effect |
| --- | --- |
| Omitted field or explicit null | Preserve current value |
| Blank name after trimming | Preserve current name |
| Empty description | Clear thesis |
| Empty/whitespace benchmark | Clear benchmark; otherwise trim and uppercase |
| Description on create / update | Trim on create; preserve supplied update text |
| Currency | Normalize; blank/null preserves. A different base requires finite zero recorded opening cash; otherwise 409 before applying any field. See [denomination guard](OPENING_CASH_DENOMINATION.md). |

REST continues ignoring unknown input fields for compatibility. Remote schemas
must be closed, explicitly bounded contracts rather than reuse that permissiveness.

## Account-settings revision

Accounts have a BIGINT `revision` beginning at 1. ORM account updates and deletes
check the loaded version; a changed account field advances it. No-op patches do
not. List/detail responses and create/update acknowledgements expose the version.
REST update accepts optional `expected_revision`; delete accepts the same query
parameter. A stale guard returns 409 without applying the mutation or invalidating
research. Legacy clients may omit the guard and retain their prior behavior.

The browser captures the account revision when settings open. Background refresh
cannot silently replace that guard. A conflicting save keeps the draft and asks
the user to close, refresh and review; no automatic retry is sent. Settings deletion
also sends the captured revision. This is concurrency protection, not a durable
mutation receipt, deletion tombstone, idempotent account creation, or edit history.

**This is an account-settings clock, not a content clock.** Holdings, ledger rows
and contextual Notes can change independently. It cannot certify that a caller
reviewed the current contents of an account before deleting it.

Frozen migration `0033_portfolio_account_revision` adds only
`revision BIGINT NOT NULL DEFAULT 1` if absent. It does not rebuild tables, convert
money, rewrite cash/holdings/transactions, or backfill economic history. Downgrade
retains version metadata for binary rollback. Deploy the migration before code
that selects the new column, as with other additive model changes.

## Research freshness

Changing a name or thesis removes only that owner's derived `portfolio` Brain
chunks for the account, including legacy direct source IDs and current chunk
metadata references. Benchmark/currency-only changes and no-ops preserve these
chunks: neither field is currently part of the indexed portfolio thesis text.

Account deletion also removes that owner's `holding` and `transaction` chunks
for children before database cascades remove their source rows. Other owners,
other accounts and other source families are preserved. Invalidation shares the
source transaction; failure rolls everything back. No implicit reindex runs, and
no saved Brain Log or comparison capture is rewritten. Source persistence and
derived-index readiness remain separate facts. Concurrent reindex/source freshness
still needs the broader research contract; removing chunks is not acceptance of
a complete Portfolio MCP retrieval workflow.

## Gates before remote Portfolio mutations

- Define receipt/replay/recovery and bounded account read contracts with explicit
  portfolio authority and current grant restrictions.
- Guard base-currency changes. Existing REST edits relabel `currency` without
  converting `starting_cash`. Preserve that compatibility here, but do not expose
  it as an agent-safe conversion. Specify opening-cash denomination/evidence first.
- Define account deletion review, independent destructive authority, and a
  content guard covering child changes. A settings revision alone is insufficient.
- Share existing atomic operation rules, then define correction/amendment, research,
  currency/evidence repair, import/export and separate fund contracts. No raw ledger
  update/delete substitute or Journal-to-Portfolio synchronization is introduced.

The operation writer is now shared with MCP and has installed synthetic acceptance.
The [shared repair service](PORTFOLIO_REPAIRS.md) is the next prerequisite: REST now
reuses its opening-evidence and recorded-unit rules, while remote repair permissions,
bounded projections and durable mutation contracts remain to be implemented.

These are remaining v4 prerequisites, not reasons to declare full Portfolio
management delivered. See [the workflow inventory](TOOL_INVENTORY.md).

## Verification

Synthetic service/REST/migration/browser tests cover owner boundaries, captured
revisions, no-ops, legacy patch behavior, stale update/delete rejection, rollback,
research cleanup and pure primary lookup. The service tests also run in the guarded
migrated PostgreSQL CI lane. A separate disposable PostgreSQL 16 probe verifies an
actual previous-schema upgrade preserves cash/currency/thesis/date values, competing
settings writes yield one success and one conflict, and JSON-source cleanup and
child foreign-key cascades work. No production database or installed agent write
is part of these checks.

Local broad validation runs offline coverage separately from the 15 SDK OAuth
cases that bind a loopback HTTP server. The legacy scripting infinite-loop
timeout case runs alone: its daemon keeps executing after timeout and can consume
CPU/interfere with reporting in a shared process. Its isolated test passes, which
does not establish worker termination. Some inherited route tests also consult
configured providers when networking is enabled. These test-harness/runtime gaps
are recorded for follow-up; they are not Portfolio regressions or provider sign-off.


## Positive-opening creation is separately consented

The zero-opening portfolio_create contract above is unchanged. The separate
[portfolio_create_funded workflow](FUNDED_ACCOUNT_CREATION.md) now records explicit
positive opening money with original-unit capture under
portfolio:accounts:funded:create plus account reading and all-owned creation
consent. It shares the atomic account writer and original account receipt recovery;
ordinary metadata grants gain no new authority. This records a supplied financial
baseline, not a transfer or verified funding. It enables the
[entire funded-base acceptance through MCP](FUNDED_BASE_ACCEPTANCE.md), with no
manual account setup or pasted UUID.
