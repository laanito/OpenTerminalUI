# Captured-frontier MCP correction acceptance

Installed acceptance: maintainer/Hermes completed the bounded scenario after #421
on 2026-12-30, across an initial run and an explicit continuation. See the observed
result below. This is a retained test protocol, not permission to run it again.

Run only after deployment of the correction tools and existing migrations0042/0043.
No new migration, environment variable or model/provider is required by this MCP
slice. Retain the client's desired enrolled scopes and add
`portfolio:operations:correct`; renew owner OAuth, then refresh discovery and
cached schemas in the actual worker. A token refresh alone does not grant consent.
The public scope registry/decision ceiling is25.

For this fully remote synthetic test, the connection needs `connection:read`,
`portfolio:read`, `portfolio:holdings`, `portfolio:ledger`,
`portfolio:accounts:write`, `portfolio:operations:write` and
`portfolio:operations:correct`, with explicit **all current and future owned**
account consent for creation. Ordinary selected-account correction remains
supported; all-owned consent is required here only to create the new fixture.
No account-delete permission is needed or exercised.

The prompt below records the accepted fresh-fixture scenario. Its fixture now
exists; do not rerun creation or adopt it for new work. This file is not
authorization for Codex to mutate installed accounts. The four older synthetic
fixtures and Core Portfolio were not write targets. Five synthetic fixtures now
remain for inspection, with no further reuse, mutation or cleanup authorized.

---

Test OTUI MCP captured-frontier correction using ONLY the one NEW synthetic account
authorized below. Do not write to Core Portfolio or any existing fixture. Do not
substitute the primary/first account, a matching symbol, lot label, manifest UUID
or an account found only by name. No manual UI/database setup is needed.

You are authorized to create exactly one zero-opening account, record the three
specified synthetic operations, void the specified sale, amend the specified
second buy and void its replacement. All writes MUST use the account UUID pinned
from the authorized creation receipt. No funding, other trades, account deletion,
settings/base/currency/evidence repair, Notes/Journal writes, quotes/providers, FX,
AI, reindexing or CSV import. Leave the fixture in place.

General stop rules:

- Use actual tool schemas and JSON objects; do not JSON-encode nested arguments.
- Stop if any required tool/permission/field is missing or any identity, recorded
  value, revision, source state or receipt does not match. Do not infer units,
  substitute economic inputs, auto-refresh a conflicting guard or invent IDs.
- Use the exact stable operation IDs below. Before EACH new write, reconcile its
  ID through its corresponding operation_get. If already committed before its
  scheduled first invocation, report that state and STOP for a resume plan; do
  not recreate/reset/reapply the fixture. The explicit replay steps below are the
  only intentional resubmissions of committed calls.
- If acknowledgement is uncertain, reconcile the SAME operation ID. not_found
  does not prove a request is no longer in flight; stop if uncertainty remains.
- The correction receipt target_id is a MANIFEST UUID. The original creation
  target_id is the ACCOUNT UUID. Original/replacement transaction UUIDs are
  separate. A holding id is not its lot_id label. Never interchange them.

1. Refresh discovery and connection_status. Require connected=true,
   portfolio_account_writes=true, portfolio_operation_writes=true,
   portfolio_correction_writes=true, portfolio_operation_amends=true and
   financial_writes=true. Require callable portfolio_list/get/create,
   portfolio_account_operation_get, portfolio_holdings/holding_get,
   portfolio_transactions/transaction_get, portfolio_operation_record/get,
   portfolio_operation_correction_review, portfolio_operation_void,
   portfolio_operation_amend and portfolio_correction_operation_get.
   Fully page portfolio_list using unchanged returned cursors. Require
   account_scope=all_owned_current_and_future and no account named exactly
   "SYNTH-MCP operation correction test". If name collision/selected-only/missing
   tool, STOP before any write. Do not change consent yourself.

2. Reconcile creation ID synth-correct-v1-create with
   portfolio_account_operation_get. If not_found with no request in flight,
   call portfolio_create ONCE:
   operation_id="synth-correct-v1-create", account={
     "name":"SYNTH-MCP operation correction test",
     "description":"Synthetic captured-frontier correction test only",
     "currency":"USD", "benchmark_symbol":null
   }.
   Zero-opening portfolio_create accepts no starting_cash input; it sets zero
   automatically. Never substitute funded creation or a deposit.
   Pin ACCOUNT_ID from the committed portfolio_create receipt.target_id.
   Verify exact metadata, USD, explicit starting_cash0, settings revision1,
   null benchmark, no truncation, and empty holdings/transactions with pagination
   complete. Never pick an account from the list as a substitute.

3. Record Buy A with portfolio_operation_record, ACCOUNT_ID, and
   operation_id="synth-correct-v1-buy-a", operation={
     "type":"buy", "symbol":"SYNTH-CORRECT", "date":"2026-01-02",
     "quantity":1, "unit_price":100, "currency":"USD",
     "fees":1, "fees_currency":"GBP", "lot_id":"synthetic-lot-a",
     "notes":"Synthetic MCP correction test; no actual execution"
   }.
   Pin BUY_A_TRANSACTION_ID from the original operation receipt and verify it
   matches operation.transaction_id. Read holdings and pin A_HOLDING_ID from
   the returned holding id, not the lot label. Require qty1, unit cost100USD.

4. Record Buy B similarly, operation_id="synth-correct-v1-buy-b", operation={
     "type":"buy", "symbol":"SYNTH-CORRECT", "date":"2026-01-02",
     "quantity":2, "unit_price":120, "currency":"USD",
     "fees":0, "fees_currency":null, "lot_id":"synthetic-lot-b",
     "notes":"Synthetic MCP correction test; no actual execution"
   }.
   Pin BUY_B_TRANSACTION_ID and original B_HOLDING_ID. Require exactly two
   holdings A qty1@100USD and B qty2@120USD and two buy transactions; no remainder.

5. Record the sale with operation_id="synth-correct-v1-sale", operation={
     "type":"sell", "symbol":"SYNTH-CORRECT", "date":"2026-01-03",
     "quantity":2, "unit_price":130, "currency":"USD",
     "fees":0.5, "fees_currency":"GBP", "lot_id":"",
     "notes":"Synthetic MCP correction test; no actual execution"
   }.
   Pin SALE_TRANSACTION_ID. Verify three exact recorded transactions and one
   holding, original B_HOLDING_ID qty1@120USD. A must be absent. No extra rows.

6. Review exactly ACCOUNT_ID + SALE_TRANSACTION_ID with
   portfolio_operation_correction_review. Require ready, event_type sell,
   effect_version1, restored_holdings_count2, removed_holdings_count0 and a
   present source_fingerprint. Save this EXACT review as SALE_REVIEW.
   Void only this sale with portfolio_operation_void:
   operation_id="synth-correct-v1-void-sale", portfolio_id=ACCOUNT_ID,
   transaction_id=SALE_TRANSACTION_ID, effect_version=SALE_REVIEW.effect_version,
   source_fingerprint=SALE_REVIEW.source_fingerprint,
   reason="Synthetic recorded-sale correction", intent="void_recorded_mistake".
   Require committed/updated, immutable receipt revision1, correction.action void
   and exact original account/transaction IDs. Verify A_HOLDING_ID qty1@100USD
   and original B_HOLDING_ID qty2@120USD are restored; exactly two buy rows remain.
   Replay the EXACT void call, retaining its original review/arguments/ID. Require
   replayed=true with same manifest, commit time and revision; no second effect.
   Recover it with portfolio_correction_operation_get. Original sale
   portfolio_operation_get still reports its ORIGINAL created outcome, while the
   active sale transaction_get is not_found. Do not interpret that as a new sale.

7. Review exactly ACCOUNT_ID + BUY_B_TRANSACTION_ID. Require ready at this newly
   restored frontier and save the exact new guard as BUY_B_REVIEW.
   Amend only that buy with portfolio_operation_amend:
   operation_id="synth-correct-v1-amend-buy-b", portfolio_id=ACCOUNT_ID,
   transaction_id=BUY_B_TRANSACTION_ID, effect_version=BUY_B_REVIEW.effect_version,
   source_fingerprint=BUY_B_REVIEW.source_fingerprint,
   reason="Synthetic recorded-buy correction", intent="amend_recorded_mistake",
   replacement={
     "type":"buy", "symbol":"SYNTH-CORRECT", "date":"2026-01-02",
     "quantity":3, "unit_price":110, "amount":null, "currency":"USD",
     "fees":0.75, "fees_currency":"GBP", "lot_id":"synthetic-lot-b",
     "notes":"Synthetic explicitly amended record; no actual execution",
     "opening":null
   }.
   All replacement fields are explicit. Do not supply a replacement operation ID.
   Require committed/updated, action amend, revision1. Pin REPLACEMENT_TRANSACTION_ID
   from correction.replacement_transaction_id; it must differ from original buy,
   account and correction-manifest IDs. Require replacement_effect_version1.
   Verify two active transactions: original Buy A and that replacement. Holdings:
   original A_HOLDING_ID qty1@100USD and a NEW holding id qty3@110USD with lot label
   synthetic-lot-b. Original B_HOLDING_ID and BUY_B_TRANSACTION_ID must be absent.
   Original Buy B receipt still reports its original creation. The new holding
   must not reuse/retarget the original holding identity merely by matching label.
   Replay the EXACT amendment with original guard/arguments/ID. Require replayed
   receipt with unchanged manifest/commit/version and no extra source rows.

8. Deliberate stale guard probe: call portfolio_operation_void with
   operation_id="synth-correct-v1-stale", portfolio_id=ACCOUNT_ID,
   transaction_id=REPLACEMENT_TRANSACTION_ID, effect_version1,
   source_fingerprint=the OLD BUY_B_REVIEW.source_fingerprint,
   reason="Synthetic stale correction probe", intent="void_recorded_mistake".
   Require correction_source_changed rejection. Do not auto-refresh or retry this
   write. Reconcile same ID: not_found. Verify replacement and both holdings
   remain unchanged. If it commits or another error occurs, STOP and report.

9. Freshly review exactly ACCOUNT_ID + REPLACEMENT_TRANSACTION_ID. Require ready;
   then void ONLY that replacement using the exact new effect version/fingerprint,
   operation_id="synth-correct-v1-void-replacement",
   reason="Synthetic replacement cleanup", intent="void_recorded_mistake".
   Require committed/updated, action void, immutable revision1. Recover both the
   amendment and original sale-void receipts: their original action/source/
   replacement/commit identities must remain unchanged after this later correction.

10. Final readback with pagination complete: exactly one active transaction,
    BUY_A_TRANSACTION_ID, and one holding, A_HOLDING_ID qty1 with unit cost100USD.
    No sale, original Buy B, replacement row or extra cash event is active.
    Account metadata/USD/starting_cash0/settings revision1/null benchmark unchanged.
    Starting_cash is opening cash, NOT current cash or buying power. Report
    persistence, replay, immutable outcome versions and indexing separately:
    indexing_requested=false/indexing_status=not_checked is not index readiness.
    Retained original receipts/effects remain historical evidence, not current
    ledger rows or real execution proof. Do not infer broader correction coverage.

Report observed pass/fail only, omitting UUIDs/fingerprints/private existing account
content. State that only the newly pinned synthetic account was a write target,
that it is left populated with Buy A for inspection, and that no deletion, provider,
AI, index, CSV or unrelated source work was done. If any step blocks, report the
last committed step and stop; do not invent results or repair the protocol.


## Observed installed result — 2026-12-30

The maintainer supplied Hermes's reports; Codex performed no installed calls.
The new fixture was created entirely through MCP and pinned from the original
creation receipt. Its name is **SYNTH-MCP operation correction test** and its
creation operation ID is `synth-correct-v1-create`. Future separately authorized
work must recover that exact original receipt, not select by name or primary.
Account/holding/transaction UUIDs and fingerprints are deliberately omitted here.

Observed, across the initial report and continuation:

- Connected current authority, all required tools and all-owned creation consent;
  the pinned account's metadata/USD/zero opening/settings1/null benchmark matched.
- Buys A/B and the partial multi-lot sale were recorded. Sale void committed,
  restored both exact original holding identities/quantities and left two buys.
  Exact replay returned the same manifest/commit/version without another effect;
  active sale lookup was missing while its original creation receipt remained.
- A fresh review of Buy B was ready. Amendment committed with a new transaction
  and holding identity, quantity3/unit cost110USD and explicit fee0.75GBP. Original
  B sources were absent, original A remained, and the original Buy B receipt still
  reported its original creation. Exactly two active transactions remained.
- Exact amendment replay and separate recovery retained the original manifest,
  commit time, version and replacement identity with no extra source rows.
- The old Buy B guard used against its replacement was rejected with
  `correction_source_changed`; no auto-refresh/retry occurred, same-ID lookup was
  not_found and current holdings/replacement remained unchanged.
- A fresh replacement review was ready. Its void committed. Original amendment
  and sale-void outcomes remained intact after that later correction.

Final fixture: exactly original Buy A and its original holding, quantity1/unit
cost100USD/lot `synthetic-lot-a`. Account name/description/USD/starting_cash0/
settings revision1/null benchmark remained unchanged. The fixture is left populated
for inspection; it is not an authorized target for subsequent work or cleanup.
Original immutable outcome versions are1; replay reports receipt delivery, not a
new commit. All receipts reported indexing_requested=false/indexing_status=
not_checked, which does not establish index readiness. Starting cash is original
opening cash, not current cash or buying power.

No existing account was a write target. No account deletion, funding, unrelated
trade/settings/repair, Notes/Journal writes, quotes/providers, FX, AI, reindexing
or CSV work was performed. Selected-only consent, revocation and broader event/
boundary combinations retain their automated coverage; this installed result does
not claim those variants or dependent-history correction were exercised.

The initial creation example incorrectly included starting_cash, which the actual
zero-opening input schema does not expose. Hermes omitted that unsupported field
and verified the returned zero; the saved fresh-fixture example above is corrected.
The initial delivered instructions ended after the sale void; a continuation gave
the exact remaining operation IDs, replacement payload and stale/fresh guards.
The completed continuation did not recreate or repeat the earlier trades.
