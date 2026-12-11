# Receipt-backed Portfolio account metadata

This slice adds `portfolio_create`, `portfolio_update` and
`portfolio_account_operation_get`. They reuse the shared account domain and
fixed mutation-receipt policies. They do not expose funding, trades, currency
changes or deletion. The follow-on [reviewed deletion slice](PORTFOLIO_DELETION.md) adds an independent
destructive permission and guarded removal. It is not included in account editing.
Full Portfolio management remains required for v4.

## Authority and setup

The new permission is `portfolio:accounts:write`, requiring `portfolio:read` and
`connection:read`. Account selection is shared with the other Portfolio scopes;
raw holdings/ledger/reporting permissions remain independent. Existing grants
never acquire editing authority from deployment or discovery alone.

Retain all desired client ceiling scopes when using
`scripts/register_oauth_client.py --update-scopes` (replacement, not append), add
`--scope portfolio:accounts:write`, then reconnect and explicitly approve account
reading and editing plus the desired account scope. Refresh tool discovery in the
actual worker. Minimal explicit initial OAuth scope:
`connection:read portfolio:read portfolio:accounts:write`. The public registry,
Authlib and browser decision support all fourteen public scopes. No environment,
dependency or migration change.

New creation requires **all current and future owned portfolios** consent.
A selected-account grant can edit only its approved existing accounts; it cannot
create an account and silently add that account to its own permission list.
Creation is discoverable under either account-selection mode, but a new create
is rejected under selected-account consent. Exact recovery/replay of an already
committed create is allowed under a later grant explicitly approving that target.

`connection_status.portfolio_account_writes` identifies this narrow authority.
`financial_writes` remains false for this permission alone: the tools cannot deposit/withdraw money, record
trades, change balances or convert/relabel an existing account's currency.
Consent explains those limits and clears editing when account reading is removed.
No broker authority follows from any of these permissions.

## Tool contract

| Tool | Input and effect |
| --- | --- |
| `portfolio_create(operation_id, account)` | Required nonblank name and explicit supported currency; optional description/benchmark. Creates one account with **zero opening cash**, no holdings or transactions. No caller-supplied owner/UUID or opening-cash field. |
| `portfolio_update(operation_id, portfolio_id, expected_revision, changes)` | Exact returned account UUID and reviewed settings revision; edits only name, description or benchmark. At least one declared change field. No currency, opening cash, financial rows or deletion argument. |
| `portfolio_account_operation_get(operation_id)` | Recover an original create/update receipt under current owner, permission and target-account authority. It does not execute or reindex anything. |

Names/benchmarks are bounded to 128/32 characters, mandates to 20,000 characters;
the whole MCP transport request cap of 16 KiB may be tighter. Creation accepts
USD, EUR, GBP, JPY, CHF, AUD, CAD or INR explicitly; a recorded unit is not
independent currency/FX verification. New creation trims name/description and
trims/uppercases a nonempty benchmark through the shared domain. Update retains
shared REST semantics: omission or null preserves, blank name preserves, empty
description clears, empty/whitespace benchmark clears and nonempty benchmark is
trimmed/uppercased. Update description retains supplied whitespace. A null-only
patch can be unchanged. The settings revision advances only on a real change.

The revision guards account **settings**, not holdings, transactions or research
content. Every new update requires it; stale versions fail without changes or a
receipt, and the agent must not auto-advance it. Funding/currency changes need a
separate denomination contract, and deletion needs a child/content guard plus
separate destructive authority. The metadata revision cannot substitute for them.
Legacy oversized account text is rejected before the shared ORM writer loads it;
it is not silently truncated to let an unrelated name edit proceed.

## Persistence, retries and derived research

Both writes run inside the established owner/client/grant locking and
transactional receipt store. New create targets use an owner/operation-derived
UUID. `(owner_id, operation_id)` is shared across all agent mutation families;
reusing it for different arguments/target/action conflicts rather than applying a
second event. Exact typed arguments are the retry contract; do not assume altered
whitespace or other semantic equivalents are an exact retry.

Source change, original-outcome receipt and bounded metadata audit commit together.
The receipt returns target UUID, resulting settings revision, action/result code,
commit time and replay flag; `record_id` is null for accounts. Exact replay returns
the original outcome without executing the writer again. Replaying a revision-1
create after an edit returns revision 1 while leaving the edited account untouched.
After response loss, use the same operation ID with the lookup tool before
retrying; never generate a replacement ID to resolve uncertainty. `not_found` is
not proof that an in-flight write cannot still commit.

Receipts survive source deletion and token/grant rotation. Recovery/replay still
requires current target-account consent and blocks a target now owned by another
user. Deletion never causes an old create to recreate the account. A fresh update
of a missing account fails. Source UUID readback through ledger/holding tools is
not a substitute for this immutable original-outcome receipt.

Changing a name or mandate reuses atomic owner-scoped invalidation of the
account's derived Portfolio Brain chunks. Benchmark-only/no-op edits preserve
those chunks, and replay does not invalidate later indexed evidence again.
Invalidation failure rolls back the source change and receipt together. No model,
provider, FX or embeddings are requested. Results explicitly report
`indexing_requested=false`, `indexing_status=not_checked`; a committed receipt is
not an assertion that the changed mandate is searchable. Broader concurrent index
freshness and explicit reindex workflows remain separate work.

After output conversion, delivery rechecks current grant, target-account consent
and owner binding. Changed authority can withhold an acknowledgement **after**
commit; the error instructs same-operation recovery. A missing live account may
still return its historical receipt, never a current-state claim. No source body,
mandate, balances or credentials are stored in the receipt/audit, only hashes and
outcome/actor metadata. Existing per-owner admission/retention bounds apply.

## Verification and installed test

Synthetic SQLite contracts cover zero-cash creation, replay/recovery/conflicts,
selected/all-owned boundaries, owner transfer and revocation, source deletion,
shared REST revision conflicts, preservation of financial settings, atomic/scoped
research invalidation, no-op/replay behavior, legacy text bounds, concurrent
creation retries and competing edits, and delivery changes after commit. The same
contracts join guarded migrated PostgreSQL CI; local probes do not bypass that
guard. Actual OAuth/SDK cases exercise independent editing and all fourteen scopes,
closed inputs, creation/selection rules and receipt tools. Browser consent is
checked at desktop/mobile sizes. After merged #395, the maintainer accepts the installed Hermes synthetic-only
create/replay/readback, settings edit/exact replay, deliberate stale-revision
rejection without auto-fix, and original edit receipt recovery. Zero opening cash,
metadata/revision progression and not-requested/not-checked indexing were observed.
The synthetic source was left in place for manual review/removal; no pre-existing
account was a write target. No private existing-account data or IDs copied.
Other authority, rollback, cleanup, concurrency and deleted-source variants remain
automated coverage. Receipt lookup reports replayed=true for delivery of an
existing receipt even without a prior explicit retry. Journal CSV acceptance
remains explicitly deferred.

An installed write test must use a user-approved synthetic account only. The
following prompt intentionally leaves that account for manual review/removal;
there is no MCP deletion tool in this slice. Do not edit an existing real account
or broaden OAuth account scope automatically just to pass the test.

```text
Test only OTUI MCP account metadata writes using ONE NEW SYNTHETIC account.
Creation is authorized for this test with zero opening cash. Leave it for my
manual review/removal; do not touch any existing account, financial rows or
Journal. No funding, currency edits, trades, quotes, AI analysis or reindex.
1. Check connection_status: portfolio_account_writes=true, financial_writes=false,
   and portfolio_create/update/account_operation_get are available. Confirm
   all-current-and-future-owned account consent from portfolio_list. If missing
   or selected-only, stop; do not broaden permissions yourself.
2. Choose one unique bounded ASCII operation prefix. Create with <prefix>-create,
   account={name:"SYNTH-MCP account metadata test",currency:"USD",
   description:"Synthetic MCP account lifecycle test; not investment research"}.
   Keep this exact operation ID and payload for all retries. If acknowledgement
   is uncertain, reconcile with portfolio_account_operation_get first.
3. Replay exactly once. Confirm replayed=true with unchanged target, commit time
   and original revision. Read portfolio_get using receipt.target_id and confirm
   zero starting_cash and the intended metadata. It is not current buying power.
4. Update ONLY that synthetic account with <prefix>-edit, its exact UUID, reviewed
   expected_revision and changes={description:"Synthetic reviewed mandate"}.
   Verify the receipt and current settings revision. Replay the exact original
   update once; confirm it returns the same committed outcome without a new edit.
5. Use <prefix>-stale and the OLD reviewed revision for a deliberately stale
   update to this synthetic account only. Expect resource_revision_conflict.
   Do not auto-fix it. Re-read and confirm the successful edit is unchanged.
6. Recover <prefix>-edit with portfolio_account_operation_get. Report revision,
   replay/persistence/indexing facts separately. Indexing must not be requested;
   not_checked is not proof of index readiness. Do not run any other write.
Report only observed results, omit UUIDs/operation prefixes/private existing
account data, and confirm the synthetic account is the only source modified.
```
