# Preserve creation-time opening-cash evidence

This prerequisite starts retaining evidence needed for future funded-base
management. It does **not** enable funded base edits or change valuation/history.
The [shared guard](OPENING_CASH_DENOMINATION.md) and
[zero-opening MCP contract](BASE_CURRENCY_SETTINGS.md) remain unchanged.

## Migration and capture

Apply `0039_portfolio_opening_cash` before code selecting the new model fields.
It adds three nullable metadata columns to `portfolios`, without defaults:

| Column | Meaning |
| --- | --- |
| `opening_cash_recorded_amount` | Opening amount supplied at supported account creation, including explicit zero |
| `opening_cash_recorded_currency` | Normalized creation currency, independent of later base-setting edits |
| `opening_cash_recorded_at` | Same recorded creation timestamp as the new account's `created_at` |

The shared account creator writes all three with the account in its existing
caller-owned transaction. This covers REST creation and zero-opening MCP account
creation; rollback removes the whole creation and replay does not recapture it.
No public create/update field accepts these metadata values. REST retains its
existing unknown-input compatibility, and MCP schemas stay closed.

These are **recorded creation facts**, not independently verified bank funding,
execution, FX, market timestamps or proof of historical acquisition. The writer
uses UTC, but persisted account datetime columns can be timezone-naive; future
consumers must preserve that caveat. The normalized unit follows existing account
creation rules, not a new verification of currency membership or rate support.

Supported settings edits preserve the capture, including zero-opening base changes
and mandate/benchmark edits. Nonzero-base edits still reject. There is no capture
repair or recapture endpoint. Later [legacy recovery](OPENING_CASH_RECOVERY.md)
stores separate evidence and cannot replace these creation fields.
This is an application-writer contract, not database-enforced
immutability against trusted direct SQL or an audit of every past account change.
Any later amount/metadata mismatch needs explicit treatment before valuation can
rely on the evidence.

## Legacy and rollback behavior

Existing rows remain NULL, even when current opening cash is zero. A current
base label cannot establish the original unit of a previously edited account;
the migration performs no UPDATE, backfill, conversion, cash event or inferred
funding date. Metadata/base edits do not fill legacy gaps either. Trusted imports
or raw ORM creation outside the shared creator likewise do not manufacture a
creation capture.

Repeat/partial upgrades preserve existing capture values. Binary downgrade retains
the nullable columns and their evidence. There is no table rebuild, rewrite of
existing monetary fields, default expansion or account-settings revision bump for
old rows. Existing full-source deletion reviews automatically cover these persisted
columns; a changed capture invalidates an outstanding review. Deleting the account
removes its source row as before; separately retained mutation receipts/manifests
keep their existing semantics and are not rewritten.

## Current boundary and next work

The fields are internal metadata, not a newly exposed financial-read surface.
Existing REST/MCP account projections and response schemas are unchanged. No new
scope, environment setting, discovery refresh or OAuth consent is needed. No
installed record was patched or backfilled by Codex. The three current synthetic
fixtures remain untouched; no cleanup is authorized.

The [shared valuation slice](OPENING_CASH_VALUATION.md) now validates completeness,
amount consistency, units and boundaries across accounting/reporting/history and
bounded MCP reporting. Legacy numerical conventions remain explicitly assumed and
degraded; inconsistent capture cannot silently fall back to current settings.
Audited legacy recovery, full funded-base authority/conflicts/receipts and other
v4 work remain prerequisites. Do not silently expand grants whose descriptions
authorize zero-opening changes only.

## Checks

Disposable service/REST and SDK checks cover capture, normalized currency, zero
versus NULL, atomic rollback, original replay, later setting preservation and
caller-supplied metadata rejection/ignore semantics. Frozen migration checks cover
repeat/partial upgrades, retained capture through downgrade, no legacy mutation
and PostgreSQL compilation of three nullable ADD COLUMN statements. New service
and deletion-review cases run in the existing guarded migrated PostgreSQL lane;
local PostgreSQL was not run and no guard was bypassed.

The reporting/history HTTP checks now use a fresh SQLite database for routes,
auth middleware and direct assertions, independent of prior app-lifespan tests
or a persistent temp-file schema. The fixture leaves migrated PostgreSQL CI
unchanged and issues no DDL there.
