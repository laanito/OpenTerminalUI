# Standalone Trade tape compatibility review

Following merged #351, this v3 slice reviews `/equity/tape`, the fifth hidden
compatibility page. Dedicated review reaches 68 render entries: 63 non-hidden
plus Relative Strength, Hotlists, Insider Activity, Bonds and standalone Tape.
All 17 remain classified hidden; 12 still need dedicated review. Installation-wide
labs and administrator/simulator/Cockpit surfaces remain separate, alongside
optional Mosaic and broader acceptance. This is not release preparation or a
certification of live market data.

## Preserve the reviewed tape, scope its context

The shared `TimeAndSales` component was reviewed with [Depth of Market](DOM_REVIEW.md)
and remains unchanged. Its default 500-record queries, 5-second polling, local
2,000-record buffer, deduplication, virtual scrolling, whole-unit size filter,
side/large filters, auto-follow/inspection pause and independently read summary
remain. The standalone caller opts into readable 14px labels/controls/headers and
44px buttons without changing other consumers. Tape rows remain the primary
surface, with secondary quote/history context in a right column that stacks at
narrow widths. No stretch-to-fill, dimensionless sparkline panel remains.

A visibly labelled symbol draft has explicit Load and empty-input feedback.
Normalization updates the existing workspace ticker; this is not a second symbol
store. External ticker changes update the draft. The scope distinguishes the
quote/history market hint from the tape endpoint, which accepts symbol and limit
independently of the selector. The compatibility page stays hidden from menus and
Home. No new market, ingestion or execution tool is exposed.

The page no longer invokes global `stockStore.load` or consumes its potentially
stale shared quote. Own quote/history queries bind reads to normalized ticker and
selected market; late old-scope responses cannot replace active context. Quote
reads use existing fetchStock; history retains requested 5m/1mo through fetchChart,
now with the explicit market context. Both helpers retain their existing auth,
transport bounds and provider routing. No shared API or backend change is made.

Quote context shows finite reported price and percentage independently, preserving
zero versus missing and native precision up to 12 decimals. It does not derive an
absolute change or substitute a historical close when the quote is missing. Full
company text and supplied classification currency wrap rather than truncate.
Currency is reported metadata, not an inferred currency conversion. No LIVE
badge or retrieval timestamp establishes source freshness.

## Historical bars are not executed trades

The former Micro Trend labelled its bars only by calendar day and could display
zero fallbacks while its auto-height plot had no reliable height. The revised
historical panel explicitly describes the last 60 returned rows from the requested
5-minute/1-month scope. It has a real 256px plot height, readable axes/tooltip,
chronological equally spaced observations and a disclosure with all shown closes
in original response order. Full UTC dates/times distinguish intraday rows; a
focusable horizontal scroll region keeps native values inspectable at mobile and
native 200% zoom. This is a bounded context window, not complete tape history.

Only finite close values are plotted. Missing closes reaching this page remain
gaps, not zero fills. Plotting requires at least two numeric closes and distinct
valid timestamps for every shown row. Invalid/duplicate/missing times withhold the
plot while the exact-row view retains missing values. Reported history currency
may already be inferred by the adapter. Source freshness is not invented.

Loading, manual refresh, failed/unreadable/mismatched, empty, fallback and stale
context have explicit states. Failed cached context hides the old price or closes/
plot; it does not hide a healthy tape. A tape failure/empty response likewise
leaves independently retrieved context available. Context fallback values are
withheld and explicit stale cache is labelled. Generic errors do not print raw
exception details. Both returned identities and availability markers are checked;
malformed history rows/warnings cannot silently become completed plots.

## Provider and normalization boundaries for v5

A real tick/trade adapter is still required. Without it, the shared tape returns
empty/degraded, rather than fabricating executions from OHLCV bars. Readable rows
are not aggressor-side, liquidity or scalping certification. The shared component
keeps existing summary/filter semantics and numerical formatters; it does not gain
new native-currency metadata or fractional quantity support in this slice.

The functionality audit must verify routing/universe, source time/currency,
trade-side inference before timestamp sorting, price/value rounding to two
decimals, integer/minimum-one quantity coercion and fallback-to-now timestamps in
`backend/api/routes/tape.py`. Row-side labels may therefore be inferred, even
though no ticks are synthesized from bars. Summary values come from another read
window; local “large” flags are above twice the buffered average size. Auto-follow
controls scrolling, not polling. Full trade timestamps remain in each time cell's
timestamp tooltip; local time and historical UTC labels are intentionally distinct.

The existing history adapter can coerce missing numeric fields through Number,
infer currency and discard availability/warnings before this page receives them.
The page cannot reconstruct that lost provenance. Repair and verify this centrally
in v5, without mistaking finite downstream fields for verified source observations.
This frontend pass changes no adapters, market models, schemas, dependencies,
API-key permissions or provider configuration. No live provider or production
database was accessed.

## Verification

- All 1,220 frontend tests across 184 files pass. Ten new standalone cases cover
  symbol Apply/market scope, stale global quote avoidance, zero/missing/native
  values, full UTC/60-row inspection, independent failed reads/retry, fallback/
  stale/empty/malformed/mismatched context, invalid times, old-scope completion and
  shared-loader avoidance. All twelve adjacent DOM unit cases pass.
- Production TypeScript/Vite build passes as part of browser setup.
- Eleven installed-Chrome smoke journeys pass: five standalone Tape and six
  adjacent DOM journeys. Standalone covers populated 1440/1024/390px workflows,
  virtual keyboard scrolling, filter/large/minimum-size validation, independent
  summary, full close records, scope changes, bounded loading/failure/coverage and
  actual native 200% zoom. No page errors or unintended main/control overflow.
- API reference, surface inventory (87 families / 497 operations), production
  mock and retained source inventory guards pass. All 349 smoke tests across
  74 files are discoverable; broad browser execution remains CI's three shards.
- Local documentation-link, changed JSON and whitespace guards pass. Unrelated
  backend suites, the broad browser suite and live-provider acceptance were not run.

Browser fixtures intercept API/WebSocket traffic and reject non-GET API requests.
The standalone fixture intentionally exercises the existing legacy history fallback
so missing closes and degraded metadata reach the page unchanged. This tests that
contract, not unified-provider provenance or its normalization. Long names, zero,
fractional values, missing fields, delayed requests and 80 trades are synthetic.
The optional Chrome installation prompt is suppressed for standalone captures.
No browser/dependency installation or CI timeout increase was needed. One browser
job runs at a time with application/test sources frozen during it.

## Captured states

Captures show actual viewport/internal scroll positions. Numeric records remain
intentionally scrollable; an image does not show all 60 history rows or every
column at once. Shell placeholders/disconnected transport reflect interception.

| State | Capture |
| --- | --- |
| Primary tape and scoped context | [1440px](evidence/tape-records-1440.png), [1024px](evidence/tape-records-1024.png), [390px](evidence/tape-records-390.png) |
| Independent tape summary | [1440px](evidence/tape-summary-1440.png) |
| Full UTC historical records | [1440px](evidence/tape-history-1440.png), [1024px](evidence/tape-history-1024.png), [390px](evidence/tape-history-390.png) |
| Failed context with healthy tape | [Capture](evidence/tape-failed.png) |
| Unavailable/fallback context | [Capture](evidence/tape-unavailable.png) |
| Native 200% Chrome zoom | [Capture](evidence/tape-zoom.png) |
