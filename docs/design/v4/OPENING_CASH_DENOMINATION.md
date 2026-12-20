# Protect recorded opening-cash denomination

`PortfolioORM.starting_cash` has no independent recorded unit: reporting values
it using `PortfolioORM.currency` at the recorded account-creation boundary, and
history uses the same base. Changing only that currency can silently reinterpret
the opening amount. Native holding and transaction currency fields do not protect
this separate account-level value. This prerequisite prevents new reinterpretation
before extending MCP account-setting authority.

## Shared settings guard

The owned account is locked and refreshed, then its optional expected settings
revision is checked. Before applying **any** patch field, a different base currency
requires finite, exactly zero recorded opening cash. Nonzero, negative or invalid
opening cash rejects with 409 and a fixed denomination-specific message. Even if
a caller catches the error and commits, name/mandate/benchmark/currency/revision
and derived research remain unchanged. Current cash, holdings value or net
liquidation value are not substitutes for recorded opening cash.

Unchanged/omitted currency still allows metadata edits on funded accounts. A
finite-zero opening amount still permits an ordinary base-setting change,
including an account with recorded native-unit transactions/holdings. Their
amounts and currencies remain unchanged; this is reporting configuration, never
cash conversion, a broker action or an assertion that legacy evidence is complete.
The settings revision advances normally on a changed field; existing no-op and
research-invalidation rules remain in place.

The guard applies to the shared writer and existing REST PATCH, including callers
omitting `expected_revision`. Browser settings distinguish this case from stale
revision conflicts, retain the draft and allow restoring the original base to
save other fields. Use the existing reporting-currency selection for converted
views of funded accounts.

There is no migration, row rewrite, new environment variable, OAuth scope or MCP
tool. Account metadata MCP schemas remain closed to currency/opening-cash edits;
existing permissions gain no authority. The installed #403 currency-repair flow
and its populated synthetic source remain unchanged.

## Remaining v4 contract

This conservative guard does not finish base-currency management. The follow-on
[zero-opening-cash MCP settings](BASE_CURRENCY_SETTINGS.md) now reuse it with
independent financial consent, bounded review, required revision and durable
original-outcome recovery. The existing metadata permission does not expand.

Funded base changes require a separate immutable opening-cash denomination and
recorded boundary, with coherent reporting/history/legacy consumer behavior,
explicit conversion-versus-setting semantics, source review, conflict/recovery and
audit rules. Backfilling the *current* base label cannot establish the historical
unit of an account whose base was already edited. This guard neither corrects
those earlier records nor invents an original unit, rate, funding date or cash event.
General transaction corrections and broader v4 management remain separate work.

## Verification

Disposable shared-service/REST checks cover guarded and legacy requests, nonzero
and invalid openings, finite/signed zero, atomic multi-field rejection even when
the caller commits, preloaded stale account refresh, same-unit metadata edits,
native child preservation and browser draft recovery. These account cases join
the existing guarded migrated PostgreSQL lane; local PostgreSQL was not run and
no guard was bypassed. Existing accounting/reporting/history and MCP management
checks remain intact. No installed account or financial record was changed by
Codex; no provider/model/FX call is part of the guard.
