# Recorded Portfolio operations and durable recovery

This slice adds `portfolio_operation_record(operation_id, portfolio_id, operation)`
and `portfolio_operation_get(operation_id)`. They record supplied financial events
through the same transactional domain now reused by REST. They do **not** execute
broker orders, transfer real cash, verify buying power/affordability or reconcile
an external account. Negative derived cash is not a funding guarantee or a newly
introduced rejection policy; the existing recorded-ledger semantics remain.

## Deployment and permission

Apply additive migration `0035_portfolio_op_manifests` before use. It adds only
immutable original-outcome/context metadata, without altering existing holdings,
transactions, currencies, cash or receipts. Owner deletion cascades manifests;
account/transaction deletion does not. Downgrade preserves recovery metadata.
No environment/dependency change.

Retain all desired enrollment scopes when using
`scripts/register_oauth_client.py --update-scopes` (replacement, not append), add
`--scope portfolio:operations:write`, reconnect and approve operation recording
plus parent account reading and the intended account selection, then refresh
actual worker discovery. Minimal explicit initial OAuth scope:
`connection:read portfolio:read portfolio:operations:write`. Public discovery,
Authlib and browser decisions support sixteen public scopes. Existing grants gain
nothing automatically. Metadata editing, deletion, holdings, ledger and reporting
permissions remain independent; this permission does not imply those tools.

`portfolio_operation_writes=true` identifies operation-recording authority.
`financial_writes=true` means recorded financial state can change; consult exact
capabilities, since deletion also sets this flag. Neither implies broker access.

## Typed inputs and financial meaning

Inputs are closed. No owner, raw action, arbitrary JSON, transaction UUID or
source-state override is accepted. `date` is an explicit recorded ISO calendar
date, never an inferred execution timestamp; future dates reject. Symbols are
stored labels, not independently verified listing IDs. Use the actual authorized
recorded/provider symbol, not a guessed alias or an invented resolved identity.
No quote, provider, FX, model or embedding work runs inside the operation.

| type | Required meaning |
| --- | --- |
| `deposit`, `withdrawal` | Positive total `amount`, explicit currency, optional fees with their own recorded unit. Uses CASH; no quantity/unit_price/lot. This records a supplied cash event, not a transfer request. |
| `dividend` | Positive total `amount`, explicit currency and symbol; optional independently denominated fees. No quantity/unit_price/lot. |
| `buy`, `sell` | Symbol, positive asset-unit `quantity` and positive `unit_price`, explicit native price currency. Fees are independently denominated; a nonzero fee requires fees_currency. No cash amount field. |
| `opening` | Symbol/quantity, explicit `unit_price` and `currency`, and opening evidence. Known basis requires documented cost/unit/acquisition date; unknown basis requires explicit null cost/unit plus unknown basis status. No cash or fees move. |

Amounts/quantities/prices/fees must be finite JSON numbers; booleans and numeric
strings are not silently converted into monetary values.

Only USD, EUR, GBP, JPY, CHF, AUD, CAD and INR are accepted as recorded monetary
units. Missing fee units are permitted only for recorded zero fees. Units are not
inferred from symbol, base currency or each other. Holdings remain asset units,
not verified contract multipliers, leverage or short exposure. Overselling is
rejected; there is no short-position execution contract here.

Opening evidence retains the shared `basis_status`, acquisition_date, provenance
and optional independently documented contribution value/currency. Unknown cost
stays null, never zero; a zero documented known basis is distinct. Opening dates
retain the shared acquisition-before-observation rule and no future observation.
The contribution metadata does not turn an opening into a cash deposit.

The MCP currency enums include JSON `null` directly, including optional fee and
contribution units. This preserves explicit unknown units through client bridges
that strip nullable union branches. Unknown-basis openings must still send both
`"unit_price": null` and `"currency": null`; omitting either is invalid. No price
or currency may be substituted to bypass a client validation failure. This schema
compatibility fix requires refreshed tool discovery, with no new scope, environment
variable or migration.

A supplied lot_id is a stored label, not a holding UUID. Buys can deliberately
merge a compatible known-cost/native-unit lot; openings require a new lot. With
no label, buys/openings use the stable original transaction UUID as a new lot
label. Sales consume the selected label or the existing creation-order/UUID FIFO
order. The returned sale label does not provide complete multi-lot allocation.
The shared oversell and sale-before-recorded-opening checks remain atomic.

Names/symbols/lot labels follow storage bounds, rationale up to10,000 characters,
opening provenance up to2,000; whole MCP body cap16KiB may be tighter. Before source
ORM loading, legacy account text is bounded and matching lots are limited to100,
with at most100,000 rationale characters and bounded other text fields. Invalid
source numerics or overflow fail without a new financial record/receipt. These
bounds are not new validation of the entire account's economic history. Existing
float accounting is retained; no exact-decimal or tax-lot redesign is implied.

## Shared writer, invalidation and transaction boundary

`backend/services/portfolio_operations.py` owns the existing request/opening
models and operation rules, independent of FastAPI. It locks the owned account,
flushes without committing and performs no network work. The REST adapter keeps
its established response/request shapes and legacy UUID/source-row replay behavior,
commits at the route boundary and translates domain errors. MCP uses that same
writer inside the durable mutation transaction, not a route call or a second set
of financial rules. Nonfinite computed notionals/merged positions reject.

New operation writes conservatively invalidate only the owner's derived Portfolio,
holding and transaction chunks for that account before lots can be removed.
Invalidation, financial rows, manifest, original receipt and bounded audit commit
together. This freshness improvement is shared with REST. Any later validation or
cleanup failure rolls everything back. Replay returns before re-invalidation,
preserving newer indexed evidence. No implicit reindex runs; results separately
report indexing_requested=false and indexing_status=not_checked. This does not
establish concurrent index readiness or rewrite saved Brain/Journal/Notes sources.

## Original outcome, identity and recovery

The owner/ASCII operation ID derives a stable transaction UUID. `(owner_id,
operation_id)` retains the shared cross-tool identity/conflict rule. Keep EXACT
original operation ID, account and typed arguments for retry. A deliberate new
event needs a new ID, but uncertain acknowledgement must never be resolved by
inventing a replacement event ID. Changed arguments/target/action conflict.

The immutable manifest records original transaction UUID, account, event type,
lot label and version1, without source amounts, rationale, credentials or body.
Receipt target_id is that original transaction UUID. resource_revision=1 means
**original-outcome manifest version**, not the settings version, current mutable
transaction revision or an account-wide ledger clock. Mutable source readback or
legacy REST operation lookup is not this durable receipt.

Exact retries return the original committed receipt/manifest without repeating
cash, lot or index effects. Recovery survives process/token/grant changes and
account/transaction deletion, without recreating anything. A current grant still
needs original account authority; owner/account transfer, restricted targets,
revocation or a live transaction moved to another account withhold output.
Post-conversion delivery rechecks current manifest/account/source binding too.
A withheld acknowledgement can follow a committed event; use
`portfolio_operation_get` with the SAME original ASCII operation ID first.
`not_found` is not proof that an in-flight write cannot still commit.

The receipt/context never changes to describe later currency/evidence repairs.
It is not a monetary audit snapshot, current balance, broker fill, reversal or
correction facility. The original intent/body must be retained by the caller if
needed; only its hash and original outcome metadata are retained in receipts.
General correction/amendment, currency/evidence repair, research management,
import/export and separate funds remain v4 work, along with broader research,
remote-client, admission and operational gates. Journal CSV acceptance stays deferred.

## Verification and installed test

Synthetic tests cover six event kinds, native fee units, fractional quantities,
unknown-basis openings, lot merges/selected sales, oversells, historical bounds,
source bounds/overflow, identity replay/conflict, atomic cleanup/rollback,
concurrent retries/competing sales and committed-delivery authority changes.
Existing REST operation tests continue exercising the same shared rules. Frozen
migration checks preserve existing financial rows and manifest evidence. Guarded
PostgreSQL CI gains the new contracts; no pytest guard is bypassed. Real OAuth/SDK
profiles cover independent operations and all sixteen scopes; browser tests cover
separate explicit financial consent at desktop/mobile sizes. Real SDK coverage also
checks discovered nullable enums, unknown-opening persistence and exact replay.
Installed maintainer/Hermes acceptance after #397/#398 covers all six event kinds,
explicit-null unknown basis, exact buy replay without duplication, and complete
six-transaction/two-holding readback with unchanged recorded opening cash. The
synthetic account remains populated for inspection; deletion is not authorized.
No existing real account was a write target. Other variants remain automated
coverage; Journal CSV installed testing stays deferred.

The installed client's cached argument schema outlived a discovery refresh. A
gateway restart exposed the fixed enum including JSON null and allowed the exact
original opening payload to commit. Check the actual argument schema, not just
capability names, before retrying after deployment. No alternative economic inputs
or replacement operation identities were used.

For any future continuation after partial writes, keep the already pinned synthetic account
and exact original payloads/operation IDs. Reconcile the original opening with
`portfolio_operation_get` before retrying it; do not generate a replacement ID or
change its economic inputs. After confirming the opening, finish the original buy
replay and readback. Do not rerun creation or the five committed writes, and do not
delete the account. The initial-run prompt below is not a continuation procedure.

This initial-run prompt is retained for future explicitly authorized tests; do not
restart the already accepted installed test. It creates ONE new synthetic account
and leaves it for inspection.
Do not reuse the previous metadata-test account: its deletion was already accepted.

```text
Test only synthetic OTUI MCP operation RECORDING. Creating ONE NEW zero-cash
account named "SYNTH-MCP operation recording test" and the six synthetic events
below is authorized. No real account may be a write target. No broker execution,
quotes, FX, AI analysis, reindex, correction, CSV or deletion is authorized.
1. Confirm connection_status: portfolio_operation_writes=true, financial_writes=true;
   operation record/get, account create/get/list, recorded holdings and transaction
   reads available. Creation requires all-owned consent; if authority is missing,
   STOP without broadening it or choosing an existing account.
2. Exhaust account-list pagination. If that exact synthetic name already exists
   or uniqueness cannot be established, STOP. Choose one unique bounded ASCII
   prefix and fix each operation ID before any write. Create <prefix>-account
   with name above, currency USD, description "Synthetic operation test only".
   Pin its receipt.target_id as TARGET for EVERY subsequent call. Verify exact
   name/description/USD/zero opening cash and empty holdings/transactions first.
3. Record these six operations on TARGET only, all dated "2026-01-02", with
   notes="Synthetic MCP test; no actual execution" and their own fixed IDs:
   - <prefix>-deposit: type deposit, amount1000, currency USD
   - <prefix>-buy: type buy, symbol SYNTH-MCP, quantity2, unit_price100,
     currency USD, fees1, fees_currency USD
   - <prefix>-sell: type sell, symbol SYNTH-MCP, quantity1, unit_price110,
     currency USD, fees1, fees_currency USD
   - <prefix>-dividend: type dividend, symbol SYNTH-MCP, amount5, currency USD
   - <prefix>-withdrawal: type withdrawal, amount100, currency USD
   - <prefix>-opening: type opening, symbol SYNTH-OPEN-MCP, quantity1,
     unit_price=null, currency=null,
     opening={basis_status:"unknown",provenance:"Synthetic test; basis unknown"}
   Keep EXACT original arguments for retry. On any uncertain acknowledgement,
   reconcile SAME ID through portfolio_operation_get first. Never replace an ID.
4. Replay the exact buy once and recover its original receipt. It must not add
   another buy or restore sold quantity. The original manifest version is1,
   not a current account/ledger revision. Inspect original transaction UUIDs via
   transaction_get and recorded holdings. Require six transactions total, one
   SYNTH-MCP unit remaining, one SYNTH-OPEN-MCP unit with null basis, and no other
   source changes. Do not fetch quotes or call this verified buying power.
5. Report persistence/replay/indexing separately; indexing must be not requested
   and not_checked. If a call conflicts, is limited or uncertain, STOP with the
   exact stage reached; never auto-fix economic inputs or create a substitute ID.
Leave the populated synthetic account for my review. Report only observed results,
omit IDs and private existing-account data, and confirm EVERY write used TARGET
except the single authorized account creation.
```


## Next: correction effects, not raw row edits

The [audited correction contract](PORTFOLIO_CORRECTIONS.md) records why the current
original-operation receipt is insufficient for undo: merged buys overwrite stored
cost/quantity, sales consume/delete lots without a retained allocation, and direct
holding/repair writers can change current state. Capture exact immutable effects
at the shared writer before any reviewed void/amend tool. This enables no new
scope or correction now, and the six-event creation/replay semantics above remain
unchanged. Downstream-dependent correction coverage remains an explicit v4 gap.
