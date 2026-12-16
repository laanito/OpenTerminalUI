# MCP opening-evidence repairs

`portfolio_opening_evidence_repair(operation_id, portfolio_id, transaction_id,
expected_revision, changes)` repairs one exact recorded non-cash opening through
the shared REST/domain writer. `portfolio_opening_evidence_operation_get(operation_id)`
recovers its original committed receipt and original account/transaction context.

## Deployment and consent

Apply additive migration `0036_portfolio_evidence_context`. Its new context table
stores only original transaction UUID, owner and account UUID. It changes no
existing financial rows or receipts and has no source/account FK, so recovery
survives deletion. Owner deletion cascades context metadata; downgrade retains it.
The revision label fits PostgreSQL's existing 32-character Alembic column.

Independent `portfolio:evidence:write` requires both `portfolio:read` and
`portfolio:evidence`, plus existing selected/all-owned account consent. Retain all
desired enrollment scopes when adding the write scope (the update script replaces
the list), reconnect OAuth and refresh actual worker discovery. Eighteen public
scopes are supported across initial requests, consent and SDK discovery. No new
environment variable or dependency. Existing grants gain nothing automatically.
`portfolio_opening_evidence_writes=true` is the narrow capability;
`financial_writes=true` reflects potential changes to lot basis and reported P&L.

## Inputs and effects

`changes` is closed: explicit `unit_price` and `currency`, complete `opening`
evidence and a nonblank reason. Known basis requires documented cost/unit and
acquisition date. Unknown basis requires explicit JSON null price/currency;
documented zero is distinct. Nullable currency enums contain null directly for
client-bridge compatibility. Supported new monetary units are USD, EUR, GBP, JPY,
CHF, AUD, CAD and INR. No unit, date or price is inferred. Numbers must be finite;
boolean quantities/prices and numeric strings are not monetary inputs.

The expected revision is the reviewed opening-evidence revision (initially zero),
not an account-settings revision or operation-manifest version. Never auto-advance
it on conflict. Acquisition cannot follow the original observation. Repairs cannot
change symbol, quantity, observation date, fees, trades, account currency or cash
events. Basis changes update an existing matching lot; fully sold lots stay absent.
Later merged buys block basis changes until reconciled, while supported provenance/
contribution-only changes preserve the mixed lot's cost. This is not a general
transaction correction, FX conversion, tax treatment or broker action.

Prior evidence, reason and recorded repair time remain in the shared audit. Its
snapshot preserves the original recorded contribution unit, including GBp, instead
of silently relabeling it. New input units remain bounded as above. Original
financial-operation receipts and request hashes are not rewritten.

## Atomicity, bounds and original recovery

The owner/client/grant/account/source locks and existing mutation store serialize
repairs. Source changes, existing-lot basis, audit history, context, receipt and
owned derived-research invalidation commit together. Notes, Journal, saved evidence
and unrelated accounts/owners are preserved. No provider, model or embedding work
runs; indexing is separately not_requested/not_checked, never implied ready.

Current account/source/lot text is bounded before shared ORM loading. Opening JSON
must fit the evidence reader's 65,536-character limit both before and after the
audit append; exceeding it rolls back the entire repair rather than truncating
history. Shared request/admission limits still apply. Revision overflow rejects.

Keep the same operation ID, account, transaction, original revision and arguments
on exact retries. The server derives the shared repair UUID internally. Replay
returns the original committed evidence revision without restoring older evidence,
repeating cleanup or recreating a source. New intent with an old revision conflicts.
On response uncertainty, recover with the SAME operation ID before any retry.
not_found does not prove an in-flight write cannot commit. Recovery retains original
repair authority and account/source binding after token rotation or source deletion;
it returns no current evidence, monetary values or narrative. Authorization is
rechecked after result conversion; a withheld acknowledgement may follow a commit.

## Verification and installed status

Synthetic checks cover null/zero, strict inputs, stale revisions, exact replay after
later repair, mixed/fully sold lots, no added transactions/cash, atomic rollback,
audit growth, concurrent retry/competing repair, owner/scope restrictions and
post-commit acknowledgement withholding. Frozen migration checks preserve existing
financial data on repeated upgrade/downgrade. Tests join guarded PostgreSQL CI;
local PostgreSQL was not run and no test guard is bypassed.

The previous installed read check confirmed scope/discovery and exhaustive absence
of openings in permitted accounts; it did not invoke the evidence reader. The maintainer subsequently accepted a new synthetic opening read/repair flow after
#401: null-to-known basis, prior history, exact replay, stale conflict without
auto-advance, unchanged quantity and one original ledger event. No real account
was a write target. The new synthetic account remains for inspection; no deletion
is authorized. Other scenarios remain automated coverage.
Both old synthetic Portfolio accounts were deleted. A future combined read/repair
test needs a separately authorized new synthetic account/opening, pinned identities,
exact replay and stale-conflict checks. No real account or previously deleted test
identity is an authorized fallback. Journal CSV installed testing stays deferred.
