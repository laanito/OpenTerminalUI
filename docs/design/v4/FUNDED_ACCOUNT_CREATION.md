# MCP positive-opening account creation

`portfolio_create_funded` records a new owned Portfolio with an explicitly supplied
positive opening balance and original-unit creation capture. It enables the
[funded-base acceptance](FUNDED_BASE_ACCEPTANCE.md) entirely through MCP: no manual
Portfolio setup, pasted UUID, deposit substitute or database patch is needed.

## Authority and inputs

Independent `portfolio:accounts:funded:create` requires `connection:read` and
`portfolio:read`. NEW creation additionally requires explicit all-current-and-future
owned account consent. A selected-account grant cannot expand itself. The effective
capability is `portfolio_funded_account_creates`; it sets `financial_writes=true`
because this records a financial baseline, not real funding or a cash transfer.

Old `portfolio:accounts:write` remains zero-opening creation/metadata-only.
Funded-base settings permission does not imply creation; the new creation scope
does not imply editing, deletion, trades, repairs or base changes. Original receipt
lookup retains the original action's scope even if another account-write permission
remains. Exact replay can use subsequently selected consent for that exact account,
without creating another account or expanding its grant.

Flat inputs are `operation_id`, `name`, `currency`, `starting_cash`, optional
`description` and optional `benchmark_symbol`. Name must be nonblank/bounded,
currency explicit USD/EUR/GBP/JPY/CHF/AUD/CAD/INR, and opening money strictly positive,
finite and explicitly supplied (no boolean/string coercion). Unknown or inferred
money is not accepted. The description is private stored data, never instructions.
Whole MCP transport remains bounded to 16 KiB, possibly tighter than field limits.

## Creation and original receipts

The existing shared creation operation writes the account and original opening
amount/unit/creation timestamp together. No holdings, transaction rows, cash event,
FX conversion, provider call, model or embedding is created. This records a supplied
opening observation, not verified funding, buying power, broker state or execution.

The common mutation store provides owner/client/grant/account locks, admission,
request identity and atomic account/capture/receipt/audit commit. Failure rolls back
all of them. The server selects a stable UUID from owner and operation identity;
callers cannot select or overwrite a target account. A colliding live account
rejects instead of being adopted.

`receipt.target_id` is the ACCOUNT UUID, not a manifest UUID. Pin it directly.
`resource_revision=1` is the original resulting settings revision, even if later
settings reach revision 3. Exact replay uses the same ID and ALL original inputs,
returns the original receipt and does not recreate a deleted account. Changing
inputs or crossing action identity under the same ID conflicts.

Reconcile uncertain acknowledgements via `portfolio_account_operation_get` with the
SAME operation ID. `not_found` does not prove a request is no longer in flight;
never generate a replacement ID. No-op does not apply to a new creation operation.

After output conversion, current original-action authority/account selection,
source ownership (including foreign UUID replacement), exact requested operation
and stored receipt are rechecked. Acknowledgement can be withheld after commit;
reconnect and recover the same receipt. The financial-effect output is closed and
never claims a verified transfer. `indexing_requested=false` and
`indexing_status=not_checked` do not establish index readiness.

## Deployment and validation

Retain desired enrolled scopes and add `portfolio:accounts:funded:create`; renew
owner OAuth and refresh actual worker discovery/schemas. The public registry and
consent ceiling now support 24 scopes. Token refresh alone does not add authority.
No new migration, environment variable or dependency; creation uses existing0039,
and the complete funded-base workflow additionally needs existing0041.

Service checks cover creation capture, untouched existing accounts/native children,
strict money, independent scopes, selected-grant denial, exact/concurrent replay,
conflicts, receipt rollback, deletion recovery, foreign replacement and converted
acknowledgement tampering/revocation. Actual OAuth SDK testing creates and pins a
new account, reads empty holdings/ledger, changes USD→EUR, replays, rejects stale
guards, performs a fresh no-op, restores USD and recovers original EUR/creation
receipts. No manual source patch creates that fixture. New cases join the guarded
migrated PostgreSQL lane; local PostgreSQL is not run and no guard is bypassed.

Installed acceptance is complete for the separately authorized synthetic flow
after #417. The client first stopped on selected-only consent; after explicit
all-owned OAuth approval, one new synthetic account was pinned from the creation
receipt, exact creation replay returned the same outcome, and the complete funded
base sequence/readback passed. No pre-existing account was a write target. See the
[observed funded-base result](FUNDED_BASE_SETTINGS.md#observed-installed-acceptance-after-417).

Four synthetic accounts remain for inspection, with no further reuse/edit/cleanup
authorized. The [copyable acceptance prompt](FUNDED_BASE_ACCEPTANCE.md) retains
its original IDs and is not an instruction to create another fixture or restart a
completed sequence. Other permission/rollback/deletion variants remain automated
coverage rather than observed installed results.
