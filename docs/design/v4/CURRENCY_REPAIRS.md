# Reviewed recorded-currency repairs

This slice exposes the shared [source-guard prerequisite](CURRENCY_REPAIR_GUARDS.md)
through three MCP tools. After merged #403, maintainer/Hermes reported installed
synthetic acceptance: independent holding, transaction amount and fee relabels,
exact replay/original receipt recovery, stale guard rejection without a receipt,
and a current-guard unchanged outcome. Numeric amounts, quantity, event count and
account settings stayed unchanged; no FX conversion occurred. Indexing was not
requested/checked. This is observed-case acceptance, not independent verification
of every failure/concurrency variant covered by local automation.

The synthetic currency-repair account remains populated for inspection, as does
the prior opening-repair account. Neither is authorized for deletion; the older
two synthetic accounts remain deleted. No existing account was a write target.

## Setup and authority

Apply additive migration `0037_portfolio_currency_repairs` after `0036`. It creates
original-outcome audit manifests only; it does not rewrite financial sources.
Only the owner has a foreign key: manifests survive account/source deletion, and
binary downgrade deliberately retains them for recovery.

Retain desired enrollment scopes and add **`portfolio:currency:write`**, with
`portfolio:read` and `connection:read`. Re-authorize OAuth for the intended selected
accounts or all-owned scope, then refresh discovery in the actual agent worker
(restart a gateway that retains old schemas). No new environment variable or
provider key is required. The public registry now has 19 scopes. Existing grants
do not gain this permission automatically.

`connection_status` exposes `portfolio_currency_writes`; this authority sets
`financial_writes=true` because unit labels affect accounting interpretation.
It grants bounded repair review, writing and original-outcome recovery together;
it does not grant general holdings, ledger or opening-evidence access. Those
surfaces retain their independent scopes.

## Review and repair

1. `portfolio_currency_repair_review(portfolio_id, source_kind, source_id)` accepts
   `holding` or `transaction`, with exact owned account/source UUIDs. It returns
   `ready`, `not_found` or `unavailable`. Ready includes bounded recorded symbol,
   event type, quantity, unit cost/price (cash amount for cash events), currency,
   fees and independently recorded fee currency, plus `source_fingerprint`.
   Narratives and raw operation JSON are excluded. SQL bounds the complete source
   before ORM decoding; the canonical source guard has a separate UTF-8 byte cap.
2. `portfolio_currency_repair(operation_id, portfolio_id, source_kind, source_id,
   source_fingerprint, changes, reason)` requires the exact reviewed fingerprint,
   a nonblank reason (at most 2,000 characters), and explicit supported units.
   Holding changes accept only `currency`. Transaction changes accept `currency`,
   `fees_currency`, or both; omission preserves the independent field. Empty
   changes, explicit null, unsupported case/units and additional fields reject.
3. `portfolio_currency_operation_get(operation_id)` recovers the original outcome
   using current original-target authority, including after source/account deletion.

This is a recorded-unit relabel: **no FX conversion**, price/quantity change,
paired ledger/lot correction, base-unit edit or additional cash/trade event.
Never infer the unit from a ticker, display preference or account base. Opening
transactions and holdings linked to openings require the dedicated
[opening-evidence repair](OPENING_REPAIRS.md) instead.

The fingerprint covers the whole current persisted row, including notes, under
the owned parent lock and refreshed child. It is not a source revision, history
clock, permission or durable receipt. Review is stateless: there is no expiring
review ID or one-use approval claim. A changed source rejects before mutation or
research invalidation; a new review requires a human decision, never automatic
guard refresh. A current-guard no-op commits an `unchanged` outcome and preserves
newer research.

## Durable outcomes and limits

One transaction commits source changes, scoped derived-research invalidation,
immutable before/after unit labels and reason, receipt and audit. Independent
Notes, Journal and saved evidence remain intact. There are no provider/model,
embedding or full-index-generation calls. `indexing_requested=false` and
`indexing_status=not_checked` do not establish index readiness.

`receipt.target_id` identifies the **immutable repair manifest**, not the source
holding/transaction; `repair.source_id` identifies that source. `resource_revision=1`
is the original manifest version, not a mutable source clock. Original unit labels
are recovery evidence, not current unit/amount state or complete accounting history.

On uncertainty, recover the **same operation ID** before retrying. Exact retries
keep the original source, fingerprint, changes and reason, even after the source
changed successfully; they return the original receipt without another repair or
invalidating newer research. Changed intent under an existing ID conflicts.
Current ownership, grant/account consent and live source binding are checked again
after response conversion; an acknowledgement can be withheld after commit, so
permission errors are not proof that a write failed.

Local coverage includes real SDK discovery/schema/output checks, isolated
source/replay/conflict/rollback/concurrency tests, post-commit authority changes,
migration preservation and browser consent. Currency cases join guarded migrated
PostgreSQL CI; local PostgreSQL was not run and no guard was bypassed. Installed
acceptance used a separately authorized synthetic non-opening source; the prior
opening-repair account remained untouched.

Base-currency/opening-cash denomination, general financial corrections, broader
Portfolio/research management and other v4 work remain separate roadmap items.
