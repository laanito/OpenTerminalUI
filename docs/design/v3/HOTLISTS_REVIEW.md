# Hotlists compatibility-page review

Following merged #348, this v3 slice reviews `/equity/hotlists`, the second hidden
compatibility page. Dedicated review reaches 65 render entries: 63 non-hidden
plus Relative Strength and Hotlists. All 17 remain classified hidden; 15 still
need dedicated review. Insider, Bonds, Tape, labs and the administrator/simulator/
Cockpit surfaces are not accepted here. Optional Mosaic and broader acceptance
remain; there is no release preparation.

## Existing table, readable records

Retain DenseTable rather than replacing it with a second reduced table. Sorting,
keyboard row navigation, CSV, column menus/reordering/hiding/resizing, saved
column preferences and symbol context actions remain. The `hotlists-main` ID and
`dense-table:hotlists-main:columns:v1` storage key are unchanged. Display headers
now label native values; CSV retains visible-column/sorted-row semantics and raw
numbers, with blank missing cells rather than fabricated zeroes.

The caller uses readable type, 48px rows/headers and initial column widths based
on full returned company/numeric labels. Frozen identity columns scroll normally
at narrow widths rather than consuming the viewport. Existing saved widths take precedence;
users can still intentionally resize/hide columns. The eight column identities
remain, with source rank positions retained even if an unreadable symbol row is
omitted. Duplicate symbols have distinct source-position row keys. Exact native
prices, changes, percentages and volume keep missing values distinct from zero.
No fixed currency or compact-volume formatter changes their meaning. Incomplete
sparkline arrays are withheld entirely instead of filling gaps with zero prices;
valid samples, including zero, remain inspectable.

A company-name button opens a full-width, focusable inspector outside the wide
grid. It shows the full company name, exact metrics and returned sparkline
samples with their absent time metadata. Close restores focus to its button or
the grid if that row is no longer mounted. Explicit links retain existing Market,
Chart, Watchlist, Portfolio and Security destinations. The links do not themselves
create holdings or trades. Ordinary row/keyboard activation and context actions
keep their existing navigation callbacks. No second holdings/financial store or
new permission is introduced.

## Source scope and availability

The page remains hidden and explicitly says that no live screener feed is wired.
All eight categories and the existing US/India choices remain, independent of
workspace market. Authenticated requests keep list_type/market/limit 25. The
existing market-hours heuristic selects 5-second versus 60-second refresh; it
is not an exchange-calendar or live-data guarantee. The page no longer calls
rankings live or substitutes now for a missing response timestamp. The server
can generate updated_at during retrieval, so the timestamp is qualified as a
response time rather than a market observation.

Queries bind responses to list/market scope and reject malformed/mismatched
collections or availability markers. Failed cached reads hide rows, timestamp
and inspection state; late responses cannot overwrite another active scope. Timestamp-only polling
keeps an unchanged company inspection open; changed observations invalidate it.
Non-stale fallback rows/prices/sparklines are withheld. Empty/degraded results
show no sample ranking or placeholder grid. Explicit stale cache is labelled.
Scope changes reset transient table selection/sort/context while preserving the
existing saved column preferences. Backend/provider models are unchanged; the
production service still intentionally returns empty for every category.

## Readable symbol menus

Hotlists opts into a bounded, readable SymbolContextMenu through an additive
DenseTable prop. Other callers keep their default menu presentation and scrolling
settings. The queued row-focus cancellation is shared by all DenseTable callers. Its
menu width/height fit the viewport, full labels use readable type, and its own
scrolling does not dismiss it. Outside scrolling still closes it. Keyboard
navigation keeps the last action reachable at narrow widths and native zoom.
Focus moves within the menu without scrolling the page; closing restores grid
focus. Existing action IDs/default and custom action callbacks are retained; this does
not change authority for the existing watchlist or other operations.

## Boundaries

No backend, schema, provider, financial calculation, dependency, API-key or
navigation classification changes. No production/provider access. Real hotlists
still need an attributable screener source with volume, 52-week and gap data;
this UI does not wire that source or infer working market coverage from fixtures.
The existing response timestamp and rank/metric semantics need provider-side
verification before such a surface is advertised. Other hidden pages retain
their separate unavailable/admin/installation-wide boundaries.

## Verification

Twelve page cases cover scope/request defaults, table identities/callbacks,
full/native/missing/zero values, all categories/markets, full inspection/focus,
failed cached reads, malformed/degraded/fallback/stale data, incomplete sparkline
rejection, source rank positions/duplicate identities and late responses. Two
shared menu regressions cover internal versus outside scrolling, keyboard
reachability and cancellation of queued row focus after opening a menu. Existing DenseTable keyboard/reorder cases also run. Five browser
journeys cover 1440/1024/390px, sorting, CSV escaping/order, persisted column
resize/reorder/hide/show, company inspection, symbol actions, independent scope/
failure states and native 200% zoom. Adjacent Watchlist/Screener journeys run
alongside. Synthetic populated responses are not provider/model acceptance.

All 1,190 frontend tests / 182 files, production build and fifteen affected/
adjacent installed-Chrome journeys pass (Hotlists five, Watchlist five, Screener
five) on the final source. Local browser runs use CI settings with retries off
and stop at the first failure; CI configuration/retries are unchanged. The
API-reference, surface inventory, production-mock, retained-source, local
Markdown-link/JSON and whitespace guards pass. Full smoke discovery is 334
journeys / 71 files; broad execution remains in CI's unchanged three shards,
not rerun locally. No backend source changes; unrelated backend suites were not
rerun. User-owned dirt stays preserved.

Browser review exposed queued keyboard row-focus stealing menu focus, clipped
initial headers and native-zoom dynamic-viewport rounding. The grid cancels its
pending focus frame on menu opening/unmount; readable menus manage their own
focus/scroll and use actual inner-viewport dimensions. Header bounds and keyboard
focus are checked without relaxed timeouts. Thirteen captures retain actual
viewport/internal scroll positions. Native zoom measures outerWidth/innerWidth
approximately 2 and visualViewport.scale of 1; CDP capture avoids CSS-sized
clipping. The wide numerical grid intentionally scrolls independently.

| Workflow | Desktop / intermediate | Narrow / state |
|---|---|---|
| Existing grid | [1440](evidence/hotlists-grid-1440.png), [1024](evidence/hotlists-grid-1024.png) | [390](evidence/hotlists-grid-390.png) |
| Full company inspection | [1440](evidence/hotlists-company-1440.png), [1024](evidence/hotlists-company-1024.png) | [390](evidence/hotlists-company-390.png), [native 200%](evidence/hotlists-zoom.png) |
| Readable symbol actions | [1440](evidence/hotlists-actions-1440.png), [1024](evidence/hotlists-actions-1024.png) | [390](evidence/hotlists-actions-390.png), [native 200%](evidence/hotlists-actions-zoom.png) |
| Source availability | [Failed read](evidence/hotlists-failed.png) | [No provider](evidence/hotlists-unavailable.png) |
