# Legacy currency repair source guards

This prerequisite adds an optional `expected_source_fingerprint` keyword to the
shared holding/transaction currency repair services. Existing REST calls preserve
their behavior. No new endpoint, MCP tool, scope, database column or migration is
introduced. The upcoming remote currency repair contract must require the guard;
the optional default exists only for compatibility with current callers.

## Review and conflict meaning

`currency_source_fingerprint(row)` hashes an already authorized, freshly loaded
persisted holding or transaction. Its versioned canonical JSON includes source
table and every persisted column: identity/account, numeric values, units, dates,
notes and transaction operation/evidence JSON. JSON key order does not change it.
Null, zero and recorded unit case remain distinct. No normalization, conversion,
inferred acquisition date or currency is applied during fingerprinting.

The repair takes the owned account's writer lock and refreshes the exact child
before comparing the expected fingerprint, then applies the existing shared
currency-only rules. A stale source returns 409 before changes or research cleanup,
even if the requested unit now happens to match. A malformed fingerprint returns
422; absent/foreign/wrong-account rows retain their existing non-disclosing errors.
Opening sources/lots still require the separate opening-evidence workflow.

This guards the current row, not account settings, linked lots/ledger consistency,
an external broker, a history clock or point-in-time financial evidence. Changing a
row and restoring identical persisted contents may restore its fingerprint. It is
not a revision, signed authorization, durable snapshot, operation ID or receipt.
An exact uncertain retry after a successful change requires original-outcome
reconciliation before this source guard; silently refreshing the guard would
bypass review. Currency repairs still relabel recorded units without FX conversion
or automatic paired holding/transaction changes.

## Bounds and transaction boundary

Canonical source is limited to 262,144 UTF-8 bytes and rejects nonfinite numbers,
invalid encodings and unsupported scalar shapes. Errors contain no source body or
hash. The helper does not authorize or bound ORM loading: future remote review
adapters must enforce ownership and SQL source bounds before calling it, then bind
the reviewed target, expected state and permitted action to their guarded workflow.

Successful edits and owned derived-research cleanup remain one caller-owned
transaction. Callers may roll back. An unchanged currency patch with a current
guard preserves newer research. Independent Notes, Journal and saved evidence
remain untouched, and no indexing, providers, FX or models run.

## Remaining remote work

MCP exposure still needs separately consented bounded review, required source
guards, strict native/fee-unit inputs, reason/audit treatment and durable original
receipt recovery after source deletion. Account base-currency/opening-cash
denomination and general transaction correction remain separate contracts. This
prerequisite does not publish currency writes through MCP.

Synthetic service checks cover current/stale/no-op/rollback behavior, preloaded
children, notes and embedded-evidence changes, JSON ordering, minor units,
ownership, opening bypass rejection and bounded/private errors. They join guarded
migrated PostgreSQL CI; local PostgreSQL was not run and no guard is bypassed.
