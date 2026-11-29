# Mutual-fund holdings: ownership and upgrade recovery

Mutual-fund holdings are scoped to the signed-in account. They remain separate
from the main portfolio transaction ledger: adding a fund balance does not create
its buy/sell or cash transactions there.

The list, add and delete endpoints require a valid access-token Bearer header.
New holdings use the authenticated account as owner. The request cannot specify
another owner. Listing and totals include only that account's assigned holdings;
deleting another account's, an unassigned, or a missing ID returns the same 404.
Administrators have no cross-account bypass on these endpoints. Existing research
search, comparison and other fund data routes are unchanged.

## Upgrade

Migration `0024_mutual_fund_owners` adds a nullable `user_id`, owner foreign key and
index. It neither assigns nor rewrites historical holdings. IDs, fund names,
units, costs, dates and SIP metadata are preserved. Existing shared rows remain
NULL-owned and hidden from normal API/UI access until explicitly reviewed.
An empty holdings screen after upgrade can therefore reflect unassigned legacy
rows, rather than deletion or a failed provider request. No unassigned counts or
other accounts' holdings are exposed to ordinary users.

The Docker entrypoint runs Alembic before starting the backend. For a separately
managed installation, run the normal configured migration command before
starting the updated application:

```sh
PYTHONPATH=. backend/.venv/bin/python -m alembic -c backend/alembic.ini upgrade head
```

Use the intended deployment environment/database; do not run test commands against
application data. Stop all old backend instances during deployment; do not serve
a mixture of versions with and without owner filtering. The migration
uses additive PostgreSQL DDL and an inline nullable SQLite reference, without
copying/rebuilding the fund table. Reapplying it is safe for a compatible schema.
An existing manually added SQLite owner column without its foreign key requires
schema review; the migration refuses to rebuild legacy data automatically.

Downgrade preserves the column, ownership and financial data. **Do not restore
an application binary that ignores ownership:** it could expose assigned rows as
shared data again. A schema downgrade alone does not make an old binary safe.

## Recover selected legacy holdings

A trusted host operator must independently verify the rightful account and which
rows belong to it. There is no browser/API claim route, automatic first-user
assignment, or assignment of everything to an administrator. Use the interactive
command in the configured backend environment:

```sh
docker compose exec backend python -m scripts.assign_legacy_mutual_funds
```

For a local backend, from the repository root:

```sh
PYTHONPATH=. backend/.venv/bin/python -m scripts.assign_legacy_mutual_funds
```

The command displays up to 100 unassigned rows, asks for the verified account email
and explicit comma-separated row IDs, then previews the selected rows. Commit
requires typing the exact confirmation it displays, for example:

```text
ASSIGN 2 TO owner@example.test
```

Only the selected NULL-owned rows are assigned, in one transaction. Missing,
previously assigned or duplicate IDs abort the whole selection. The command
cannot transfer already-owned rows. It accepts no command-line arguments and
refuses noninteractive input. Run it privately: its review output contains fund
balances. Repeat for further reviewed rows as needed. If it reports an uncertain
database operation, inspect ownership before retrying. No actual legacy assignment
is performed by automated tests or by preparing this change.

## Save receipts and valuation limits

Adding a holding now prepares provider-dependent valuation and validates its
response, including strict JSON/UTF-8 encoding, **before** committing. A failed provider lookup uses the retained cost
fallback, so a post-commit provider failure no longer produces an apparent failed
save. Database errors still fail the write; HTTP/network receipt loss can remain
ambiguous. This is not general server-side idempotency: inspect your holdings
before retrying an unconfirmed save. Cost-as-NAV fallback and valuation freshness
remain separate functionality work.

See the [API reference](../API_REFERENCE.md) for request constraints and the
[security review](../design/v3/MUTUAL_FUND_OWNERSHIP_REVIEW.md) for validation.
