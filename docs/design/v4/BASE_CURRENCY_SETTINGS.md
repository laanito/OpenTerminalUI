# Reviewed zero-opening-cash base settings

Three curated MCP tools extend the shared [opening-cash guard](OPENING_CASH_DENOMINATION.md)
without admitting funded opening balances or changing native financial rows.
After merged #405, maintainer/Hermes reported installed synthetic acceptance:
review, zero-opening USD→EUR change, exact replay/original receipt recovery,
stale revision rejection without a receipt, unchanged EUR no-op and USD restore.
The original EUR receipt still reported revision 2 while current settings were
USD at revision 3. Opening cash stayed zero; holdings and ledger stayed empty.
Indexing was not requested/checked. This is observed-case acceptance, not proof
of every failure/concurrency scenario covered by automation.

The first Hermes session had a stale tool catalogue; the new session discovered
and called all three tools. No raw tools/list diagnostic was available, so raw
protocol discovery is not claimed as installed evidence. The new empty base-test
account remains for inspection, alongside the two populated repair-test accounts;
no cleanup is authorized. Older two test accounts remain deleted.

## Deploy and consent

Apply additive `0038_portfolio_base_currency` after `0037`. It creates immutable
original-outcome manifests only, with an owner foreign key and no account foreign
key. Account deletion and binary downgrade retain recovery evidence. There is no
backfill or rewrite of balances, currencies, holdings, ledger rows or timestamps.

Retain desired enrollment scopes and add **`portfolio:base:write`**, requiring
`portfolio:read` and `connection:read`. Renew owner OAuth consent for selected
accounts or all-owned access, then refresh discovery in the actual agent worker
(restart a gateway that retains old schemas). No new environment variable or
provider is required. The public scope registry now has 20 scopes.

`connection_status.portfolio_base_writes` identifies this authority, which also
sets `financial_writes=true`: changing a base setting changes accounting/reporting
interpretation. Metadata editing and recorded-unit repair retain separate scopes
and do not silently authorize this workflow. Neither this permission nor account
reading grants general holdings, ledger, opening evidence or reporting tools.

## Workflow

1. `portfolio_base_currency_review(portfolio_id)` reads one exact permitted
   account under the owner/account locks. Ready requires a supported recorded
   base, a valid settings revision and **finite, exactly zero recorded opening
   cash**, not current cash, buying power or net liquidation value. It returns
   the base, settings revision and zero-opening predicate; no amounts, narratives,
   holdings/ledger rows or raw source JSON. SQL bounds legacy settings before
   the shared writer can materialize them. Missing/foreign/unapproved accounts
   return `not_found`; nonzero/invalid/oversized sources return `unavailable`.
2. `portfolio_base_currency_set(operation_id, portfolio_id, expected_revision,
   currency, reason)` requires the reviewed revision, an explicit supported base
   and a nonblank reason (at most 2,000 characters). Units are closed, case-sensitive
   USD/EUR/GBP/JPY/CHF/AUD/CAD/INR; null, minor-unit aliases and inferred rates/units
   are not accepted. The refreshed source is checked again for zero opening cash,
   even if an uncoordinated writer did not advance its revision. New same-base
   no-ops also require zero opening cash. Stale revisions reject, never auto-advance.
3. `portfolio_base_currency_operation_get(operation_id)` recovers the original
   committed outcome under current original-target authority, including after
   the account is deleted. It does not create an account or read current settings.

Review is a single locked settings read, not a persisted review ID, expiry/one-use
approval, holdings/ledger content clock or point-in-time account snapshot. A zero
opening amount can coexist with nonzero current cash and native positions. Setting
a different base does not convert/relabel those rows, create a cash event or prove
that legacy accounting evidence is complete. There are no provider, FX, broker,
model or embedding calls. The shared indexed text is unchanged, so existing
research chunks are preserved, including on no-op and exact replay.

## Original outcomes and retries

Base changes, resulting account settings revision, before/after base labels,
original prior/resulting settings revisions, reason, receipt and audit commit in
one transaction. Failure rolls back the setting and audit metadata together.
`receipt.target_id` is the immutable **manifest UUID**; `change.portfolio_id` is
the original account UUID. `receipt.resource_revision` is the **original resulting
account settings revision**, not manifest version 1 and not the current revision.

Exact retries keep the original operation ID, account, revision, currency and
reason. They return the original result without another change, even after later
edits, a later nonzero opening amount or source deletion. Changed intent under an
existing ID conflicts. No-op outcomes are committed as `unchanged` and retain the
existing settings revision. Original outcome fields are not current settings.

For uncertain acknowledgements reconcile the **same operation ID** before retrying;
`not_found` does not prove that an in-flight call cannot commit. Do not refresh a
conflicting revision or generate a replacement ID automatically. Current scope,
account consent, ownership and original delivery context are checked again after
response conversion. An acknowledgement can be withheld after a commit.
`indexing_requested=false` and `indexing_status=not_checked` are not index readiness.

## Validation and remaining work

Coverage includes real SDK discovery/schema/output/consent parity, zero/nonzero/
invalid sources, original/no-op/replayed outcomes, independent grants, stale and
concurrent writes, rollback, recovery after deletion/rotation, source bounds and
post-commit authority changes. Frozen migration checks preserve prior source rows,
audit columns and original outcomes through repeat upgrade/binary downgrade.
Desktop/mobile browser consent is covered. New service cases join guarded migrated
PostgreSQL CI; local PostgreSQL was not run and no guard was bypassed.

No installed account was changed by Codex. Installed synthetic acceptance above
used a separately authorized fixture; other accounts stayed untouched. All three
current fixtures remain, with no deletion authorized. Journal CSV acceptance
remains deferred.

Origin capture, shared valuation and legacy recovery are now implemented, with
installed synthetic recovery acceptance after #412. The originally empty base-test
fixture retains synthetic cash evidence at revision2 while settings remain rev3,
opening cash zero and holdings/ledger empty. It is not a funded fixture.

The [funded-base workflow](FUNDED_BASE_SETTINGS.md) now implements unit-safe
reads and an explicit separately consented writer, with installed positive-opening
synthetic acceptance pending. Existing zero-opening grants do not expand. Current labels cannot prove original units; no provider-backed
conversion occurs through a settings write. General correction, broader Portfolio/
research management and other v4 work remain separate items.
