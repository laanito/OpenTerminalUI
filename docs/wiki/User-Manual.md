# Using the terminal

This manual describes **v3.0.0**, published on 2026-12-02 after the frontend
acceptance and release-preparation reviews. Screenshots use synthetic review
fixtures: names, balances, prices and results illustrate controls, not live
coverage or investment recommendations. Follow [Getting Started](Getting-Started.md)
for installation and [Limitations](Limitations.md) for provider availability.

## Find your way around

**Menu** opens the full tool navigator. The left icon rail provides frequent
workspaces; it is not the complete tool list. On Home, the **Launch Matrix**
groups shortcuts, including research tools. A direct bookmark still opens the
corresponding page; hidden compatibility routes do not become supported tools.

Use the GO command bar to navigate without the menu. **Ctrl/Cmd+G** focuses it;
enter `WL` for Watchlist, or `AAPL GP` for the security chart, then press Enter.
Editing a note or an open dialog keeps normal typing inside that control.
Escape closes supported menus/dialogs and returns focus to their opener.

Market controls select region, exchange and display currency. The page's applied
symbol/account/evidence labels remain authoritative: changing display currency
does not convert a trade's native denomination or relabel missing accounting.
On narrower screens, open **Market controls** and **Workspace settings** to reach
the compact toolbar options. Desktop **Show Context Rail** opens optional context;
close it to give the main workspace more room. Status details explain transport
and market status without replacing a page's own freshness or error message.

![Home workspace](../../assets/screenshots/home.png)

## Inspect an instrument

Open Equity/Stocks and select a listing, or use a direct security link. The chart
leads the page; price, market and cross-market context sit alongside it on wide
screens and stack on narrow ones. Select the intended market/listing rather than
assuming a ticker has the same exchange or currency everywhere.

Move the cursor across candles to inspect that candle's OHLCV. Leaving the chart
restores the latest candle; the separate latest quote can have a different time
and price. Use **Active indicators** for what is plotted and the indicator
management sidebar for changes. The Workstation supports linked chart panes with
per-pane controls; resize/reflow does not rewrite a saved layout.

![Chart-first instrument inspection](../../assets/screenshots/stock-detail.png)

Security Hub organizes an instrument's research sections. AI analysis is explicit
and on demand. Read the selected evidence scope, source dates and limitations;
opening a panel does not automatically request a model answer.

## Manage portfolios through operations

1. Open **Portfolio**. The top scope selector starts with all owned accounts on
   first use; a direct-linked account scope takes precedence over a preference.
   Use the same bar for **New portfolio** and the selected account's settings.
2. Review **Consolidated holdings**. Expand an instrument to inspect original
   account lots, costs/currencies, position research and available lot actions.
   Identical instruments can group across accounts; distinct listings remain
   separate. Sector and current-value allocations describe the displayed basket.
3. Choose **Record operation** for a Buy, Sell or cash movement. Select the target
   account and fill the labelled quantity, price, currency, fee and date fields.
   Check the review before recording. A sell belongs to its actual account/lot;
   consolidated scope does not create a shared cash balance.
4. Use **Add existing position** for a holding received without a new purchase.
   This records a non-cash opening. Known/unknown basis, acquisition/as-of dates
   and entry valuation are separate; leave unknown facts unknown.
5. Expand **All movements** for the selected accounts' ledger. It starts collapsed,
   like **Valuation method and coverage**, so analysis remains close to holdings.
   Lot tables support local scrolling and column/sort/CSV controls.
6. Select one account to use account-specific risk, benchmark, correlation,
   dividend, attribution, event and backtesting views. All-owned reporting does
   not invent consolidated historical analytics. Generate AI risk analysis only
   when you want it, with its stated evidence scope.

![Consolidated holdings and one scope bar](../../assets/screenshots/portfolio.png)

Portfolio settings contain mandate/account controls and existing import/export.
Legacy imports can imply buys and cash movements: inspect that meaning before
using an import as an opening balance. Repair unknown currency or opening evidence
through the affected record's action. A partial valuation is not a zero balance.
Home's approximate 30-day ledger history has its own coverage/methodology; it is
not an audited NAV or the same method as current-open-basket risk analytics.

After an uncertain write, inspect the retained result/ledger before retrying.
Keep the existing operation identity where the form offers a same-operation retry;
do not create a second operation to guess whether the first completed. See
[Portfolio Reporting](Portfolio-Reporting.md) for accounting and retry details.

## Capture research and ask the Second Brain

Use **Notes** for dated private research. Set an effective date when information
applies at a different time from capture. Add symbol/tags as appropriate, save,
and use Edit to revise it. Retained source dates let the Brain distinguish newer
information from older claims; a recent timestamp alone does not establish truth.
If another writer changes a Note while its editor is open, saving reports a
conflict and keeps your draft. Review the current Note before applying that draft.

**Brain** lets you ask questions over selected private source types and inspect
citations. Optional technical symbols add a separately identified current
technical scope. Indexing and model availability are separate states; inspect
progress/failure messages rather than resubmitting repeatedly. Save a useful
completed answer to **Brain Log**, reopen its evidence, and explicitly review any
promotion back into private research. Nothing is promoted automatically.

**Journal** records a trade's rationale, setup, emotion and review. For a new
entry, cash sizing converts the pre-fee trade amount to units using entry price;
asset-unit sizing is also available. Use **Recorded currency / quote unit** for
the denomination shared by prices, cash amount and fees. Symbol currency is only
a hint; blank stays unrecorded. `GBP` and `GBp` differ. Changing the unit does not
convert any values. Edits use revision/identity guards and keep drafts on conflict.
Decimal quantities and cash fees are accepted. Inspect a card to
read/edit the full entry. Journal remains separate from Portfolio transactions:
it does not create a buy or sell in the portfolio ledger. A Journal import UI and
execution linking remain future functionality work.

[Research Workflows](Research-Workflows.md) covers external note ingestion,
effective dates, saved Brain answers and their evidence boundaries.

## Compare markets and keep the evidence

Open **Market context**, choose an anchor and proxies, then apply the comparison.
Suggestions can be selected with a click or the keyboard. Inspect aligned dates,
quote/currency basis and coverage before interpreting divergence. Optional news,
macro, fundamentals and technical panels have separate scopes and availability.

Choose the briefing evidence deliberately. **Generate and save briefing** keeps
the completed comparison and its evidence. In saved review, **Re-run saved inputs**
uses the frozen inputs with the current Deep model; **Refresh with current data**
collects a new linked run. Neither replaces the old result. A citation opens the
attached evidence snapshot. Missing coverage remains missing; a plausible
interpretation is not proof of a causal market relationship.

[Research Workflows](Research-Workflows.md) explains exact source checks, saved
runs, headline judgments and retention.

## Screen, watch and organize

- **Screener:** open **Preset library · browse and run a screen**, choose/search
  a preset, or select a custom/saved source. Results occupy the main width.
  Select a company for its inspection section. The separate multi-market scan
  keeps its own inputs and results. See the [Screener guide](../USER_GUIDE_SCREENER.md).
- **Watchlist:** choose a list, add the correct listing and inspect quote/source
  coverage per row. The global market is not a filter that makes mixed-market
  holdings valid or invalid. Missing quotes stay unavailable.
- **News:** read headlines first; request AI scoring of visible batches explicitly.
  Text tone and asset implication are different judgments. Historical evidence
  retention does not turn a selected sample into whole-market sentiment.
- **Views:** inspect the saved destination and scope before Apply. Page controls
  save supported filters/tabs/ticker/workspace state, not market observations or
  model answers. Use Brain Log or saved comparison review for durable research.
- **Launchpad:** add panels from the picker, use panel settings for titles/linking,
  and save reusable layouts with Templates. Narrow screens stack panels for
  reading rather than forcing desktop geometry into a small frame.
- **Alerts:** review the condition, symbol, operator/value and delivery settings
  before saving. List retrieval failures are separate from save outcomes.

![Readable Screener results](../../assets/screenshots/screener.png)

## Use specialist tools with their coverage in view

The full Menu retains market overview, Crypto, macro/FX, dividends, risk,
correlation, Statistical Lab, Pair Trading, Multi-Timeframe Analysis, depth/tape
and Backtesting tools. Labelled setup generally precedes a submitted scope and
its results. Editing a draft does not mean an older result has been recalculated.
Expand exact observations or supporting tables when a chart is insufficient.

Provider-gated and experimental tools keep their classifications. Forex,
commodities, economic calendars and crypto derivatives have known sample/non-live
paths. F&O PCR/Futures retain India-specific wiring pending v5 review. A polished
layout does not verify live data, model validity, or simulated execution economics.
Read the page's availability notice and [Data Providers](Data-Providers.md).

Backtesting's regular console remains the default. The optional Mosaic mode is
a build-time host choice, off by default. When enabled, its Panel Catalog shows
all configured panels; Workspace commands reveal chart panels and `/bt run` uses
the current setup. Saved layouts are local to the browser. Hidden Lab/Cockpit/OMS
bookmarks do not imply new broker authority or supported production workflows.

![Backtesting results](../../assets/screenshots/backtesting.png)

## Configure access and recover from failures

**Settings** groups browser preferences, automation access, data tools and host
configuration guidance. The v4 **Agents** tab lists and revokes owned OAuth
connections when explicitly enabled by the host; see [connection setup](../design/v4/CONNECTION.md).
The initial connection check grants no private research or financial authority.
An independently approved **Note ingestion** permission lets an agent create or
replace external general/security/watchlist/news Notes. It does not allow deletion
or Journal/portfolio changes. Agents use revision checks and durable receipts for
safe retries; persistence and indexing are separate outcomes. See
[MCP Note ingestion](../design/v4/NOTE_INGESTION.md) for setup and a synthetic test.
Separately approved **Journal editing** permits create/edit/close/reopen, while
**Journal deletion** is an independent choice. Both require Journal reading and
neither records a Portfolio trade. Changed Journal chunks are invalidated; embeddings
are not requested automatically. See [Journal MCP lifecycle](../design/v4/JOURNAL_LIFECYCLE.md)
for retry recovery and a one-synthetic-record acceptance test.
**Journal reading** also exposes bounded statistics, calendar, recorded closed-P&L
curves and missing-field checks. Monetary results stay separate by recorded unit;
unknown units and missing outcomes remain explicit. This is Journal review, not
Portfolio performance or AI advice. See [MCP Journal review](../design/v4/JOURNAL_REVIEW.md)
for entry-date filters, coverage and a read-only acceptance prompt.
**Journal editing** also allows bounded atomic CSV import through MCP. Agents can
preview all rows, submit with a stable batch operation ID, and recover the original
row identities without reimporting after a lost response. Every row must validate;
no Portfolio transaction or embedding is created. See
[MCP Journal import](../design/v4/JOURNAL_IMPORT.md) for row keys, limits, migration
and a synthetic acceptance prompt. This does not add a browser import dialog.

**Portfolio account reading** is a separate agent permission. On the consent page,
select the owned accounts the agent may inspect, or explicitly choose **All current
and future owned portfolios**. Approval starts with no account selection. Settings
→ Agents shows the scope of that connection and lets you revoke it. Existing
connections need fresh consent after the host enables this capability. These tools
read account settings, mandates and recorded opening cash; opening cash is not
current cash or portfolio valuation. Reporting requires its own permission;
account editing and financial changes require distinct workflows. See [Portfolio MCP account reads](../design/v4/PORTFOLIO_READS.md)
for setup and a read-only acceptance prompt.

**Portfolio holdings reading** additionally permits recorded open-lot summaries and
the notes stored on an individual lot. It requires account reading and uses the
same account selection. Existing grants need fresh consent for this extra scope.
Unknown cost remains unknown; stored unit costs and observation dates are not
verified ledger cost or acquisition dates. Quotes, valuation, contextual Notes,
transaction history and changes are excluded. See
[recorded holdings through MCP](../design/v4/HOLDINGS_READS.md) for setup and testing.

**Portfolio ledger reading** independently permits recorded transaction summaries
and their stored rationale. It requires account reading, uses the same account
selection, and needs fresh consent for `portfolio:ledger`; holdings permission is
not a prerequisite. Price means a unit price for buys/sells, recorded cost for
non-cash openings, or cash amount for deposits/withdrawals/dividends. Amount and
fee units stay independent and unknown units remain unknown. These reads do not
calculate balances/returns, verify complete history, expose embedded operation
JSON, or establish a durable write receipt. See
[recorded ledger through MCP](../design/v4/LEDGER_READS.md) for setup and testing.

**Portfolio reporting** separately permits `portfolio_report` for one approved
account and an explicit reporting currency. It requires `portfolio:report` plus
account reading; raw holdings and ledger consent are independent. It may fetch
market snapshots and dated FX, and returns shared accounting totals, per-metric
coverage, issues and evidence. A null total stays unavailable; known components
are not complete totals. Valuation/check times do not establish quote freshness.
No stored narratives, historical returns, repairs or financial changes are included.
Retain existing enrollment scopes when adding this permission, refresh OAuth
approval and actual worker discovery. See
[current reports through MCP](../design/v4/PORTFOLIO_REPORTS.md) for limits and a
read-only acceptance prompt.

**Portfolio account editing** separately permits `portfolio_create`,
`portfolio_update` and `portfolio_account_operation_get` under
`portfolio:accounts:write` plus account reading. New creation needs explicit
all-current-and-future-owned account approval and starts at zero opening cash;
a selected-account connection can only edit approved metadata. Updates require
the reviewed account-settings revision and accept name, mandate and benchmark
only. They cannot change currency/cash, fund accounts, trade or delete portfolios.
Exact retries return original receipts without repeating the change. On an
uncertain acknowledgement, recover the same operation ID before retrying.
No automatic reindex runs; a committed receipt is separate from index readiness.
Keep desired existing enrollment scopes, add the new permission, then refresh
OAuth approval and actual worker discovery. See
[account metadata through MCP](../design/v4/PORTFOLIO_ACCOUNT_WRITES.md) for precise
null/clear behavior, limits and a synthetic-account-only test prompt.

**Portfolio account deletion** requires separate `portfolio:accounts:delete`
plus account reading. `portfolio_delete_review` supplies a ten-minute impact and
source-content review; `portfolio_delete` removes only the exact approved account
and its holdings/ledger when that review still matches under lock. Source changes,
expiry or oversized data reject the delete; do not auto-refresh a failed review.
Independent Notes, Journal, saved evidence and receipts remain. Existing editing
consent cannot delete. For uncertain results, recover the SAME operation ID with
`portfolio_account_operation_get` before retrying; original-action permission is
required. `portfolio_account_deletes=true` and `financial_writes=true` indicate
record-removal authority, not funding/trading/broker capability. Apply additive
migration0034, add the scope while retaining desired existing client scopes, and
refresh OAuth consent plus worker discovery. See
[reviewed deletion](../design/v4/PORTFOLIO_DELETION.md) for precise limits and a
prompt restricted to removing the previous synthetic test account.

**Portfolio operation recording** requires separate `portfolio:operations:write`
plus account reading. `portfolio_operation_record` records a supplied buy/sell,
cash deposit/withdrawal/dividend or non-cash opening in the exact approved account.
Use amount for cash events, asset quantity and unit_price for trades, explicit
native currency and independent fee currency for nonzero fees. Unknown-basis
openings require explicit null cost/unit and provenance. This changes recorded
cash/holdings; it does not execute broker trades, transfer cash or verify buying
power. Recover uncertain outcomes through `portfolio_operation_get` using the
SAME original ASCII operation ID before any retry; the returned immutable manifest
version is not a current account/ledger revision. Retain desired enrollment scopes,
add the permission, refresh OAuth/discovery and apply additive migration0035. No
provider/model/index generation runs; changed derived research is invalidated.
See [recorded operations](../design/v4/PORTFOLIO_OPERATIONS.md) for all field/lot
semantics, bounds and a new-synthetic-account-only acceptance prompt.

Terminal API keys are separate from model/provider keys;
see [API reference](../API_REFERENCE.md) for actual route/scope support. API browsing
is available at the backend's `/docs`. Account password changes require the current
password; operator recovery is described in [Password Management](Password-Management.md).

For quote integrations, REST `meta.timestamp` is response-generation time and
`meta.source` identifies OTUI. Use `meta.quote_source`, `meta.quote_time` and
`meta.quote_time_semantics` for upstream provenance; MCP returns the same provider
fields as `source`, `quote_time` and `quote_time_semantics`. A fresh response does
not establish a fresh quote. See [market-tool metadata](../design/v4/MARKET_TOOLS.md).

For failed retrieval, refresh the affected panel; observe whether old results were
cleared or are explicitly labelled previous. For a failed model run, check its
status and retry manually. For an uncertain financial/research save, inspect the
retained records before trying again. A transport success or an empty chart alone
does not establish data completeness.
