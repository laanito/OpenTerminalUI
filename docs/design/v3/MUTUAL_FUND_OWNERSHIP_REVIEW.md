# Mutual-fund holding ownership

Merged as #337; host acceptance and explicit legacy assignment remain separate.
Separate security correction following merged #336. Normal fund-holding access
was shared despite the rest of the application using owned portfolios. This
change isolates those existing fund CRUD operations without redesigning research,
pricing models or the primary portfolio ledger. Dedicated frontend review remains
52 render entries; routine calculator/F&O/hidden-route work remains separate.

## Enforcement and migration

The three holding routes explicitly depend on the authenticated user, including
when middleware is disabled. New records bind the owner from that identity; extra
owner fields are rejected. Lists and totals query only owned rows. Missing,
foreign and unassigned IDs have the same delete 404, and admin roles do not bypass
that filter. It uses the existing authentication contract; this is not a general
authentication audit. No API-key permission expansion or public legacy-claim route.

Migration 0024 adds nullable owner metadata, a foreign key and index. Existing
rows remain unassigned without financial edits, deletions or automatic owner
selection. SQLite uses nullable inline REFERENCES without a table rebuild;
PostgreSQL adds the column/constraint/index without a backfill/default. Compatible
existing metadata-created schemas and repeated upgrades are covered. Downgrade
retains data and owner information; old application binaries without filtering
must not be restored. See [upgrade/operator guidance](../../wiki/Mutual-Fund-Ownership.md).

Legacy recovery is an interactive trusted-host command packaged in the runtime
image. It previews explicit rows and the verified target account, requires exact
confirmation and assigns only still-unassigned IDs atomically. It refuses owned,
missing or duplicate IDs and does not transfer records. No recovery command was
run against deployment data while implementing this change.

## Receipts and account changes

All provider work and output validation precede an add commit. The response is
prepared before the write; no subsequent provider lookup or row refresh can turn
a committed add into a provider-driven 500. The retained cost fallback remains
explicitly outside valuation certification. Invalid nonfinite inputs fail safely;
output overflow or commit failure cannot leave a partial new holding. Network
receipt loss is still ambiguous; no general request-id/idempotency system is added.

The frontend describes account-scoped fund holdings and the separate main ledger.
A general notice explains preserved/unassigned legacy records without disclosing
their existence or count. Holdings cache keys include the account identity and
are discarded on unmount. Confirmation and mutation state reset on account change;
old delete completions cannot refresh, clear or announce success in a new account
or an abandoned page. Signed-out views do not request balances.

## Validation boundaries

Backend HTTP tests use real access JWTs with isolated SQLite sessions: auth even
with disabled middleware, two-account/admin isolation, legacy quarantine, forged
owner/body/query inputs, owned deletion, provider failures, nonfinite values,
pre-commit output validation, commit rollback and operator confirmation/atomicity.
Migration tests preserve legacy data/indexes, enforce references, retain ownership
on downgrade, accept compatible create_all schemas and inspect PostgreSQL DDL.
A guarded PostgreSQL CI contract exercises migrated ownership, selected assignment
and deletion against the disposable service. The existing GitHub-Actions-only
PostgreSQL test guard is unchanged; local application databases are never a test
fallback. Local PostgreSQL execution is not claimed.

Frontend checks cover identity-specific caches, signed-out reads and late deletes
across account changes/unmount, plus the existing fund workflows. Host acceptance,
operator review/assignment of actual legacy rows and CI's live PostgreSQL checks
remain separate. No production database, deployment, real holdings or private
corpus was read or modified for this work.

Synthetic UI captures show the corrected account/recovery wording, not production
data or proof of backend authorization: [desktop holdings](evidence/fund-owner-holdings-1440.png),
[mobile holdings](evidence/fund-owner-holdings-390.png), and
[retained entry draft](evidence/fund-owner-entry-390.png). Backend HTTP and migration
contracts establish isolation separately.

Final local verification: the full backend run passed 2,053 tests with four
PostgreSQL-only skips. After the final nested-metadata encoding guard, 62 focused
backend tests pass with the same four skips, including the two new invalid-JSON
metadata regressions. All 1,034 frontend tests / 167 files, production build and
278 Chrome smoke journeys pass. API-reference, surface-inventory, production-
mock, source-inventory, review-link/JSON and whitespace checks pass. No local
PostgreSQL execution or deployment is claimed.
