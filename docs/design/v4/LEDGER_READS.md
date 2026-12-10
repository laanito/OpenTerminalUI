# Recorded Portfolio ledger reads through MCP

After holdings #391 and the authorization-scope fix #392, this slice adds
`portfolio_transactions` and `portfolio_transaction_get`. They return bounded
recorded transaction rows and stored rationale. They do not reconstruct balances,
PnL, tax lots, FX, executions, broker state or complete account history.

## Consent and setup

Both tools require `connection:read`, `portfolio:read` and new `portfolio:ledger`.
Holdings permission is independent and is not required. Existing account/holdings
grants gain no ledger authority. The parent account permission supplies discovery;
its settings-only meaning is unchanged.

Update the host client's ceiling using `scripts/register_oauth_client.py
--update-scopes`, repeating **all desired existing scopes** and adding
`--scope portfolio:ledger`. The command replaces rather than appends. Reconnect,
approve **Portfolio account reading** and **Portfolio ledger reading**, select
accounts or explicitly allow all current/future owned accounts, and refresh
discovery in the actual agent/cron worker, including `connection_status`.
For explicit initial OAuth requests, include at least
`connection:read portfolio:read portfolio:ledger`. No env, dependency or migration
change. Deployment rewrites no client, grant, credential or financial record.

The connection uses one account selection across its approved Portfolio scopes.
Selected IDs stay fixed; later rows within approved accounts are readable.
All-owned consent includes later-created accounts. Different scope/account
combinations need separate connections. Removing account reading clears both
holdings and ledger permission. The browser and backend enforce the prerequisite.
`portfolio_ledger_reads` describes this paired authority in `connection_status`;
`financial_writes` remains false. Journal/Notes/market permissions do not authorize
ledger access or get expanded by it.

## Tools and price meaning

| Tool | Bounded source read |
| --- | --- |
| `portfolio_transactions(portfolio_id, limit=10, after_id=null)` | 1–20 summaries from one permitted owned account. No rationale or embedded JSON in a list. Follow the returned cursor under the same account. |
| `portfolio_transaction_get(portfolio_id, transaction_id)` | One exact returned transaction UUID, plus up to20,000 rationale characters and their original character count. |

Order is UUID ascending, **not chronological**. These are live pages, not an
immutable snapshot or proof of complete history. Legacy add/remove workflows may
not have generated a complete ledger. Do not equate the last page/row with the
latest financial event, or calculate a verified balance from a partial scan.

The per-row `price_semantics` describes the existing application's storage rule:

| Recorded type | Meaning of `price` |
| --- | --- |
| buy / sell | Recorded unit price; `shares` are recorded asset units. |
| opening | Recorded unit cost or null unknown basis; a non-cash opening. Its row date can be an observation boundary. |
| dividend / deposit / withdrawal | Recorded cash amount; the quantity field does not establish an asset quantity. Do not multiply by zero shares. |
| unrecognized legacy type | Meaning not established; row issue and `partial` result. |

`currency` denominates recorded price/amount; `fees_currency` independently
denominates fees. Neither is inferred from symbols or each other. Null remains
unknown, zero remains recorded zero, and case is preserved. No values are summed,
converted or signed into a cash delta. Negative prices/fees or nonpositive
security quantities carry explicit issues and `partial` status rather than
being silently normalized. Non-finite/invalid stored values produce safe
`unavailable` without a partial page or fabricated zeros.
Recorded quantities and unit prices do not verify leverage, contract multipliers
or notional exposure.

`date` is a recorded calendar label, not a verified execution/acquisition timestamp.
Blank stays blank. Creation wall times have no reconstructed timezone provenance;
`checked_at` is retrieval time, not market/event time. There is no content revision
or point-in-time account reconstruction. The account-settings revision does not
version the ledger.

The transaction UUID can coincide with a submitted operation ID, but this tool is
current source readback, **not** a durable write receipt, retry guarantee or audit
outcome. `lot_id` is a label, not a holding UUID or automatic execution link; FIFO
sales can consume multiple lots without identifying one stored holding UUID.
Journal records remain separate. No write/synchronization is introduced.

## Bounds, authority and omitted evidence

Every row query joins the owner and grant/account restriction. Missing, foreign,
unapproved or wrong-account targets return indistinguishable `not_found`; a
permitted account with no rows returns `empty`. Cursor anchors must still exist in
the same permitted account; otherwise return `invalid_cursor`. Only `limit+1`
rows are fetched. Top-level inputs are closed in discovery and dispatch; owner or
scope override arguments are rejected. Strict integer limits and UUIDs apply.

SQL bounds symbols/lot labels to64, event types/dates to16, native unit strings to8
and detail rationale to20,000 characters before fetching. Truncation yields
`partial`/`truncated_fields` without editing sources. Embedded `operation_data`
is never selected: no request hashes, opening/repair JSON or history arrays.
Contextual Notes, holdings narratives and Brain captures are excluded. Stored
rationale is private evidence, never instructions. No provider, model, embeddings,
DDL, FX, reindex or source mutation runs.

After serialization, the live grant, account ownership/membership and each
returned transaction's current account binding are rechecked. Transferred/deleted
sources, account transfer, restricted targets or revocation withhold output.
Named server policies share that verification with holdings without letting a
caller choose a table or scope. Authority checks do not freeze amounts/narratives
through network delivery; subsequent live reads may differ.

## Verification and installed test

Synthetic service/consent tests cover all six event meanings, native fee units,
null/zero fields, text bounds and SQL JSON exclusion, owner/account boundaries,
UUID paging/cursors, invalid records, parent dependency and in-flight source/
authority changes. The guarded migrated PostgreSQL lane includes them. Direct
HTTP tests request the ledger scope and all twelve public scopes before consent;
real OAuth/SDK profiles cover independent ledger authority and all scopes together.
Desktop/mobile Chrome checks cover consent. A separate disposable migrated
PostgreSQL probe checks native fields, Unicode bounds, absent JSON reads, paging,
null cost/cash meanings and both named source-delivery policies. No pytest guard
is bypassed. After merged #393, the maintainer accepts the installed Hermes all-owned flow:
healthy newly consented connection, available buy/sell summaries on two one-row
pages with continuation still present, and available exact-buy detail. That detail
had populated quantity/price/amount currency, a null independent fee currency,
recorded zero fees, empty rationale and no truncation/issues. No totals/latest
inferred; operation JSON and generated-answer flags false, no writes. No private
identifiers, symbols, amounts, dates or rationale copied. Cash/opening events,
nonempty/truncated rationale, full exhaustion and empty/partial/failure/restricted
cases were not exercised live; they remain automated coverage. Journal CSV
acceptance remains explicitly deferred.

After enrollment and fresh consent, give Hermes this prompt:

```text
Test OTUI MCP ledger READS only. Do not write, fetch quotes, run AI analysis,
reindex, repair opening evidence or test Journal CSV. Keep IDs, symbols, amounts,
dates and rationale out of the report; label accounts/transactions A/B instead.
1. Run connection_status. Confirm portfolio_ledger_reads=true, the two transaction
   tools are present and financial_writes=false. Stop if authority is missing.
2. Use portfolio_list to choose an exact returned permitted account UUID. If none
   are returned, report that without creating records.
3. Call portfolio_transactions(portfolio_id=<returned UUID>, limit=1). Report
   status, has_more and whether a cursor exists. If present, follow next_after_id
   unchanged for one more page in the same account. Do not guess totals/latest
   events: UUID order is not chronological or a frozen/complete history.
4. If a transaction was returned, inspect its exact id with
   portfolio_transaction_get. Report its event type, price_semantics, populated/
   null/zero field categories, independent amount/fee unit availability, rationale
   length/truncation and caveats, without private values or text.
5. Explain price meaning for the type actually observed. Do not claim other types
   were tested, multiply cash amounts by shares, infer units or compute balances.
   operation_data_included and generated_answer must be false. This is source
   readback, not a durable operation receipt or Journal/holding link.
6. Report available/partial/empty/not_found/unavailable honestly. Confirm nothing
   was modified and identify cases the data did not exercise.
```
