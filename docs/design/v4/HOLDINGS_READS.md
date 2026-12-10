# Recorded Portfolio holdings through MCP

After merged account-read #389 and acceptance record #390, this slice adds
`portfolio_holdings` and `portfolio_holding_get` for stored open-lot rows and their
bounded notes. Quotes, reconstructed accounting, consolidated valuation, ledger,
contextual Notes, funds, Brain synthesis and financial writes remain separate work.

## Authority and setup

Both tools require `connection:read`, `portfolio:read` **and** new
`portfolio:holdings`. The parent supplies account discovery; its settings-only
meaning is unchanged. Existing account-reading grants cannot discover or call
holdings tools. Browser/backend require the parent; clearing it clears holdings.

Retain the client's desired current ceiling and add `--scope portfolio:holdings`
using `scripts/register_oauth_client.py --update-scopes`. The command **replaces**
the ceiling: repeat all desired scopes, including `connection:read` and
`portfolio:read`. Deployment edits no clients/grants. Reconnect, enable **Portfolio
account reading** and **Portfolio holdings reading**, and approve accounts. Refresh
discovery in the actual agent/cron worker, including `connection_status`. No new
environment variable, dependency or migration is introduced.

The existing selected-account or explicit all-current-and-future allowlist applies
to both scopes. Selected account IDs stay fixed; newly added lots inside them are
visible. All-owned consent also permits later-created owned accounts. Different
scope/account combinations need separate connections. No account is auto-selected.
`connection_status.portfolio_holdings_reads` indicates the paired scopes; the two
tool names appear only with both. `financial_writes` remains false. Journal, Notes
and market permissions grant no holdings access.

For an explicit initial OAuth `scope` parameter, include the complete set
`connection:read portfolio:read portfolio:holdings`. Holdings without account
reading is intentionally rejected. A regression after #391 left Authlib's scope
registry behind discovery: even a valid explicit Portfolio scope request returned
`invalid_scope`. The fix shares one public registry across discovery, protocol,
host enrollment and storage support. No grant/client rewrite is needed.
On an affected deployment, keep the host ceiling unchanged, start OAuth with only
`scope=connection:read`, then explicitly check both Portfolio permissions and
accounts in browser consent. This workaround preserves all consent/owner guards.

## Contract and interpretation

| Tool | Behavior |
| --- | --- |
| `portfolio_holdings(portfolio_id, limit=10, after_id=null)` | 1–20 lot summaries from one permitted owned account, UUID ascending. Follow `next_after_id` under the same account. No lot narrative in a list. |
| `portfolio_holding_get(portfolio_id, holding_id)` | Exact lot plus up to 20,000 characters of stored notes and their original character count. |

Use the returned holding **UUID**, not `lot_id`: that is a recorded label and can
repeat across symbols/accounts. Symbols stay as recorded, without market-selector
rewriting or invented catalogue identity. Lots sharing a symbol stay separate.

Shares describe recorded asset units, not verified contract sizing, leveraged
exposure or short positions. Nonpositive quantities carry a row issue and `partial`
status. Unit cost/cost currency are stored lot fields, **not** ledger-replayed cost,
quotes, market value, P&L or verified denomination. Unknown basis/currency stay
null; recorded zero stays zero. No values are summed across rows. Unsupported or
non-finite stored values return `unavailable`, with no partial page or invented zeros.

`purchase_date` can be a purchase or non-cash opening observation, not verified
acquisition evidence. Blank stays blank. Creation wall times have no reconstructed
timezone provenance; `checked_at` is retrieval time, not market time. There is no
content revision, persisted snapshot, execution guard or account reconstruction.
The account-settings revision must not be used as a holdings/ledger clock.

Detail notes come only from the lot row, excluding contextual Notes, mandates,
transaction rationale, opening-evidence JSON and Brain captures. Treat narrative
as private evidence, never instructions. Reading does not index, repair or promote it.

## Bounds and failures

Every source query joins owner and explicit grant/account restrictions. Foreign,
missing and unapproved accounts/lots return indistinguishable `not_found`; a
permitted account with no lots returns `empty`. Nothing is auto-created. Only
`limit+1` rows are fetched. Cursors must identify a permitted lot in the same
account; missing, foreign, deleted or wrong-account anchors return `invalid_cursor`.
These are live pages: restart after a rejected cursor rather than guessing offsets.

SQL bounds symbol/lot labels to64, cost currency to8, recorded date to16, and detail
notes to20,000 characters before fetching. Truncation yields `partial` and
`truncated_fields`; source text is unchanged. Database/invalid-record failures give
safe `unavailable` issues, not raw errors or empty success. Inputs are closed in
discovery/dispatch; callers cannot override the owner/account scope. UUID/strict
integer limits apply.

Delivery rechecks live authority, account ownership/membership, and each returned
lot's **current account binding**. Moved/deleted lots, transferred accounts, removed
grant targets or revocation withhold output. This does not freeze contents through
delivery: amounts/notes can change without a content clock, and later reads can
differ. No provider, model, embeddings, FX, DDL, reindex or source mutation runs.

## Verification and installed test

Synthetic service/consent tests cover separate scopes/dependency, owner/account
boundaries, paging/cursors, unknown versus zero basis, text bounds, invalid and
nonpositive values, and moved/deleted-source/in-flight authority changes. They run
in the guarded migrated PostgreSQL lane. Real OAuth/SDK tests cover paired scopes
and all eleven public scopes together; older account-only grants are denied.
Desktop/mobile Chrome covers explicit approval/account selection. A separate
disposable migrated PostgreSQL probe checks actual joins, paging, duplicate labels,
null/zero cost, Unicode SQL bounds and moved-lot denial; no pytest guard is bypassed.
Installed Hermes acceptance was reported after the OAuth fix #392: an all-owned
grant listed two successive one-row pages, with further continuation still
available, and inspected one exact lot by UUID. The lot had populated recorded
cost/currency and empty notes, with no truncation; source caveats and read-only
authority were reported correctly. Nothing was modified. No private IDs, symbols,
quantities, costs, dates or narratives are copied into this record.
This accepts that tested flow, not complete pagination, unknown/zero cost,
nonempty/truncated notes, restricted-account or failure cases; those remain
automated coverage. Journal CSV acceptance stays deferred.

After enrollment and fresh consent, give Hermes this prompt:

```text
Test OTUI MCP recorded holdings READS only. Do not write, fetch quotes, run AI
analysis, reindex or test Journal CSV. Do not reproduce IDs, symbols, quantities,
costs, dates or private notes; label accounts/lots A/B instead.
1. Run connection_status. Confirm portfolio_holdings_reads=true, the two holding
   tools are present and financial_writes=false. Stop if authority is missing.
2. Use portfolio_list to choose an exact permitted returned account UUID. If none
   is returned, report that state without creating synthetic source data.
3. Call portfolio_holdings(portfolio_id=<returned UUID>, limit=1). Report status,
   has_more and whether next_after_id exists. If present, follow it unchanged for
   one more page in the same account. Do not guess missing IDs or a total count.
4. If a lot was returned, call portfolio_holding_get with the account UUID and
   lot's id UUID, not lot_id or symbol. Report fields present, notes length/
   truncation and caveats, without private values. Distinguish null unknown cost
   from recorded zero. These are stored lots, not verified ledger cost, quotes,
   valuations or acquisition dates.
5. Report empty/unavailable/partial/not_found honestly. Do not claim cases the
   data did not exercise. Confirm nothing was modified.
```
