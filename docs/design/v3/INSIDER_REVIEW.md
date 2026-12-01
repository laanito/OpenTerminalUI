# Insider Activity compatibility-page review

Following merged #349, this v3 slice reviews `/equity/insider`, the third hidden
compatibility page. Dedicated review reaches 66 render entries: 63 non-hidden
plus Relative Strength, Hotlists and Insider Activity. All 17 remain classified
hidden; 14 still need dedicated review. Bonds, Tape, labs and the administrator/
simulator/Cockpit surfaces remain separate, alongside optional Mosaic and broader
acceptance. This is not release preparation or live-provider acceptance.

## Readable query records

All four views remain: Recent Trades, Top Buyers, Top Sellers and Cluster Buys.
Visible labels replace placeholder-only filters; wrapped view buttons and a
responsive filter grid leave names readable at desktop, tablet, mobile and native
200% Chrome zoom. Secondary currency/coverage explanation is disclosed separately.

Recent filters have explicit Apply and unapplied-draft feedback. Server parameters
retain days/min_value/type/limit 100. Inclusive from/to dates and symbol/company
search narrow the returned rows locally; they cannot recover records beyond the
server cap. Undated rows cannot be assigned to an explicit local date interval.
Negative/empty/non-finite minimums and reversed dates cannot replace
the applied scope. Decimal native minimum values are accepted. Top views retain
90 days/20 companies; clusters retain 30 days/3 minimum insiders. Scope is independent
of the shell market selector, whose state does not establish a filing universe.
Only the active query is loaded; changing views preserves recent-filter drafts.

DenseTable remains the record surface with its recent/buyers/sellers IDs and saved
column keys intact. View changes remount the grid to keep saved per-view
preferences independent. Sorting, CSV, column tools (resize/reorder/hide/show), keyboard
row navigation and existing symbol menus remain. There are no shared component
changes. The caller opts into the already available readable context menu, uses
48px rows/headers, full initial header widths and 14px cells. Saved widths still
take precedence and deliberate horizontal grid scrolling is retained. The recent
view adds the returned company name; ranked views also expose average price.

A company-name button, row activation or View Details action opens a full-width
record inspector. It retains full company/officer/designation text, all displayed
fields, native numbers and a Security Hub link. Explicit inspection receives focus;
Close restores the triggering button or grid. Changed data, scope or a failed read
invalidates the selection. Cluster details use native expandable lists with full
names, designations, native value and latest trade date, wrapping independently
rather than crowding values beside clipped text.

## Currency, coverage and availability

The response supplies no currency identity, conversion, filing-source link or
reliable filing/market observation timestamp. Monetary values therefore remain
unconverted native numbers, with finite numeric values shown to 12 decimal places
and missing values distinct from zero. No dollar sign or compact-volume formatter
changes their apparent units. CSV retains raw numbers and blank missing values.

The former summary query fetched at most 250 rows and then presented sums as
market-wide buy/sell/net flow. Those cards and the cross-company dollar value
ladder are withheld: capped results without currency metadata cannot establish
those claims. The current record count describes response coverage only. Top
Buyers/Sellers keep the service's reported ordering, explicitly qualified as not
a currency-normalized ranking. Backend computations are unchanged.

Each active view has loading, refresh, failed/unreadable, empty and degraded
feedback. Failed cached refreshes hide previous records and inspection without
printing backend exception text. Non-stale fallback records are withheld;
explicit stale cache is labelled. No synthetic rows or market-wide inactivity
claim substitutes for empty ingestion. Refresh is explicit and bounded by the
existing query call, without background write/ingestion operations.

Production filing ingestion is still unwired. The v5 provider/functionality audit
must validate provenance, deduplication/corrections, transaction-code semantics
and currency identity/conversion before accepting rankings or aggregates. Backend
normalization or omitted metadata cannot be repaired through frontend formatting.
Navigation, API contracts, Security Hub's separate insider component, provider
configuration, models, schemas, dependencies and API-key permissions are unchanged.
No live provider or production database was accessed.

## Verification

- All 1,200 frontend tests across 182 files pass, including eleven Insider cases for
  view scopes, explicit Apply/inclusive dates, undated rows, full inspection/focus, native
  precision/zero versus missing, failed cached refresh, empty/malformed records,
  fallback/stale responses, per-view saved preferences and malformed cluster members.
- Production TypeScript/Vite build passes as part of browser setup.
- Five installed-Chrome smoke journeys pass: populated 1440/1024/390px workflows,
  independent unavailable/failure states and actual native 200% zoom. They cover
  full default headers, keyboard inspection/focus return, CSV escaping/raw native
  numbers, resize, preserved drafts/local filtering, both rankings and expanded
  cluster details. No page errors or unintended main/control overflow occurred.
- API reference, surface inventory (87 families / 497 operations), production
  mock and retained source inventory guards pass. All 339 smoke tests across
  72 files are discoverable; broad browser execution remains CI's three shards.
- Local documentation links, generated JSON and whitespace checks pass. No
  unrelated backend suite or live-provider acceptance is claimed.

Browser fixtures intercept all API/WebSocket traffic and reject non-GET API
requests. They use deliberately long names, fractional native values, zero and
missing fields; they do not prove ingestion coverage, financial validity, provider
freshness or user ownership. Chrome's optional installation prompt is suppressed
in the fixture to keep zoom inspection visible. No browser/dependency installation
or CI timeout expansion was needed. Unit suites and browser jobs may run together;
only one browser job ran at a time, with application/test sources frozen during it.

## Captured states

Captures are synthetic and show the actual viewport/internal scroll position.
A long grid/list remains scrollable; one image does not show all its records.
Shell market placeholders/disconnected transport reflect intercepted fixtures.

| State | Capture |
| --- | --- |
| Recent filters and records · desktop | [1440px](evidence/insider-recent-1440.png) |
| Recent filters and records · tablet | [1024px](evidence/insider-recent-1024.png) |
| Recent filters and records · mobile | [390px](evidence/insider-recent-390.png) |
| Full record inspection | [1440px](evidence/insider-inspection-1440.png), [1024px](evidence/insider-inspection-1024.png), [390px](evidence/insider-inspection-390.png) |
| Service-reported ranking | [1440px](evidence/insider-ranking-1440.png) |
| Expanded cluster records | [1440px](evidence/insider-clusters-1440.png), [1024px](evidence/insider-clusters-1024.png), [390px](evidence/insider-clusters-390.png) |
| Failed refresh | [Capture](evidence/insider-failed.png) |
| Unavailable ingestion | [Capture](evidence/insider-unavailable.png) |
| Native 200% Chrome zoom | [Capture](evidence/insider-zoom.png) |
