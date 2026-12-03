# v4 scope discussion: operate OTUI through MCP

Maintainer direction, 2026-12-03: the long-term destination is an external agent
operating OTUI remotely through MCP. v4 delivers a curated subset toward that
destination. Its minimum includes the full Journal lifecycle and full portfolio
management, alongside the research/ingestion capabilities proposed in discussion.
A read-only Portfolio or create-only Journal interface does not complete v4.

This records the product boundary, not a finalized tool inventory, transport,
authentication implementation or authorization to begin runtime work.

The next discovery pass is the [workflow/contract inventory](TOOL_INVENTORY.md)
and [proposed access/mutation model](ACCESS_AND_OPERATIONS.md). They name current
service coverage and prerequisites; exact client support and
permissions remain proposals until settled. The maintainer subsequently selected
OAuth from the outset; see the [OAuth foundation](OAUTH_FOUNDATION.md).

## Minimum capability groups

| Group | Required workflow coverage |
| --- | --- |
| Instrument research | Resolve listings; retrieve quotes, bounded history and existing technical observations with units, dates and availability. |
| Private research | Search dated Notes, theses and Journal records with source references. LLM synthesis is explicit rather than an automatic prerequisite to evidence retrieval. |
| Saved research | Reopen existing Brain Log entries and comparison evidence while preserving their original identity/provenance. |
| Ingestion | Upsert dated Notes using stable external identities, preserving existing Hermes integrations and retry behavior. |
| Journal lifecycle | Create, list/filter, inspect, edit, close, reopen and delete entries; preserve decimal units, fees, dates, rationale/tags and calculated outcomes. Include existing CSV import and relevant statistics/calendar/gap-review capabilities in the inventory; model-backed review remains explicit. |
| Portfolio management | Create/list/inspect/update/delete owned portfolios; manage their existing settings, mandate and supported primary-account workflow. Inspect consolidated positions, original lots, ledger and existing accounting/analytics evidence. Record buys/sells, deposits/withdrawals/dividends and reviewed non-cash openings; manage position/operation research and repair supported currency/opening evidence. Inventory existing import/export and the separate owner-scoped mutual-fund holding workflow. |

“Full management” refers to coherent management of the current application domain,
not an expansion into broker execution, new asset classes or a new accounting
engine. Mutual-fund balances retain their separate ownership/accounting contract;
exposing them does not create transactions in the equity cash ledger. Paper
trading is a separate capability decision, not an implied authority of Portfolio
or Journal tools.

## Contract gaps that discovery must resolve

- Journal currently has authenticated owner-scoped CRUD, explicit exit clearing
  for reopening, CSV import and read/review endpoints. Its write retry, concurrency
  and audit contracts need review before agent use; the presence of a route is
  not sufficient acceptance.
- Portfolio has owned-account CRUD and recorded operations, including stable
  operation IDs and supported evidence repairs. There is no general transaction
  update/delete endpoint in the current Portfolio router. Define safe correction,
  reversal or amendment semantics for management mistakes, preserving cash,
  holdings, fees, references and audit history. Do not silently drop that workflow
  from the minimum or expose raw row mutation as a substitute.
- Classify current import/export, primary selection, research fields and separate
  fund management by actual supported workflow. Name missing prerequisites in the
  tool matrix. Narrow contract work needed for these management workflows belongs
  in v4; the wider retained-provider/functionality audit remains v5.
- Journal and Portfolio remain separate records. Full lifecycle access does not
  silently introduce the previously deferred execution-linking/synchronization
  feature or create duplicate ledger operations.

## Remote access and operation semantics

Design for an authorized external client reaching an OTUI installation remotely;
a local-only demo does not establish that destination. Hermes is the initial
concrete client scenario. OAuth from the outset is selected (2026-12-03), with
remote Streamable HTTP as the implementation baseline; SDK/protocol versions and
client interoperability still need verification.

Reuse owner identities and business rules. Define per-agent capabilities for
market/private research reads, Journal reads/writes, portfolio reads/writes,
Notes ingestion and destructive management actions. Existing keys do not silently
acquire new authority. Routine writes within the configured grant should not
require repeated human confirmation; define approval policies where needed for
destructive or separately restricted actions. An agent's configured authority
and server validation determine what it may do.

Mutations need bounded inputs, native units/currencies and dates, stable operation
identity or an equivalent safe-retry contract, revision/conflict behavior,
receipts and an audit trail. Owner isolation applies to list/detail/mutation,
streaming, cached results and retries. Unknown acknowledgements require result
lookup/reconciliation rather than blind replay. Evidence/provider failures remain
structured and partial instead of being replaced with plausible data.

## Acceptance shape

Use a remote client and disposable owned data to exercise the complete intended
workflow: create an account, record cash and a fractional purchase, inspect lots
and reporting, manage research/settings, record a sale and test the agreed
correction path. Separately create/read/edit/close/reopen/delete Journal entries,
exercise supported import, and verify that none duplicates Portfolio executions.

Verify retries, conflicts, revocation and another owner's inaccessible data across
those workflows. Read-only and initial ingestion slices can land incrementally;
the v4 milestone still requires the agreed management lifecycle. Exact tool names,
release subdivisions, SDK/auth choices and PR boundaries follow the contract
inventory rather than being frozen by this scope discussion.
