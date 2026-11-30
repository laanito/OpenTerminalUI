# Futures research frontend review

Maintainer follow-up after merging #344: Futures remains hardcoded to NSE/NFO.
An explicit US/EU futures routing/provider and contract-history rebuild is tracked
in the [v5 roadmap](../../wiki/Roadmap.md#v5-direction-make-the-retained-application-work)
and `.agents/TODO.md`. This layout review does not close that functionality gap.

Following merged #343, this slice covers `/fno/futures` and the shared contract
lookup also rendered in Indian Equity context. Dedicated v3 coverage reaches
61 render entries. Strategy, Flow, 17 hidden compatibility entries, optional
Mosaic and broader maintainer acceptance remain. No release preparation.

## Separate price and contract scopes

The old page combined underlying-stock history, option markers and a separate
NFO lookup under a live-futures label. The main chart is now explicitly
**underlying history** with its routing market, request range/source interval and
native currency. Workspace expiry is not sent to the history service. Historical
candles are not merged with an unqualified futures stream; this page connects no
selected-contract history source. The last returned candle and crosshair values
have full native precision, readable OHLC/volume labels and an ISO UTC date.
Symbol/market changes reset the price workspace; timeframe changes clear hover.
No display-currency conversion or synthetic latest-price/live badge is used.

The chart leads a responsive workspace with observations and active indicators
alongside on wide screens. The shared indicator manager opens in a wide drawer;
add/configure/template behavior remains available without cramming the library
into a narrow chart rail. Volume, timeframes, chart types and alternative-chart
parameters remain available. The toolbar's extended-hours toggle now passes its
state to the existing history helper. Existing default requests/range mappings,
chart transforms and indicator calculations remain unchanged.

Option-chain markers use a native disclosure below the chart. Their symbol and
listed expiry are checked independently; all returned support/resistance levels,
fractional strikes, supplied zeros and missing fields remain inspectable. These
are option service outputs, not futures prices or forecasts. A failed marker
refresh hides prior markers without removing the independent history chart.

## Independent NFO lookup

The contract lookup is opt-in on Futures, full width below the main task. It
retains its own search, independent of the workspace symbol/expiry. The shared
Equity caller receives the same readable lookup improvements. Persistent search
labels and ordinary suggestion buttons support pointer/keyboard selection.
Debounced queries and chain results are keyed to their own inputs; late responses
cannot overwrite another underlying. Failed search, no matches, loading,
empty/mismatched/malformed chains and failed cached refreshes are distinct.
Frontend adapters reject malformed collections/scope instead of calling them empty.

All readable returned contracts have a bounded, focusable table with full names,
exchange, expiry, native INR price, change %, OI, volume, lot size and tick size.
Null/absent numbers stay missing rather than becoming zero. No arbitrary row cap
or strike rounding is introduced. Actual NFO identities alone are subscribed;
closing/changing the lookup cleans up its subscriptions. Connection state is
shown separately from quote availability. Row text identifies cached stream
records/timestamps and lookup fallback fields, without asserting freshness.
The retained secondary chart is explicitly opt-in underlying history, not a
contract-expiry series; its chart routing matches the history helper's workspace
market and has no live contract overlay.

## Boundaries and v5 findings

No backend, schema, dependency, provider, permission, broker or financial-formula
change. No orders, migrations or production access. Valid existing API contracts
remain; this does not implement US/EU futures or repair India-first F&O routing.
The legacy server may return adapter fallback contracts when no catalogue rows
exist, lacks explicit availability/degraded/time/currency provenance and may
have incomplete broker quotes. Audit that fallback and catalogue/source freshness
before treating rows as tradeable contracts. A cached stream record can be old;
connection alone is not a quote-freshness guarantee. Mixed per-field stream/
lookup timestamps remain incomplete. Historical helper/provider normalization
can also erase upstream missing volume; the view cannot recover that provenance.
Option-marker provenance and model verification stay with the
[v5 provider/model work](../../wiki/Roadmap.md#v5-direction-make-the-retained-application-work).

## Verification

Seventeen focused UI/adapter cases cover scope, full values/nulls/zeros, chart
reset/failure, independent marker retrieval, malformed/empty payloads, NFO-only
subscriptions/cleanup, cached-field disclosure, late lookup results and search
failure/retry. Five fixture-backed browser journeys cover desktop/intermediate/
narrow layouts, real underlying charts, the shared indicator drawer, keyboard
lookup/table inspection, independent failure/retry/empty states and genuine
200% Chrome zoom. Adjacent Equity/Expiry journeys run alongside. Synthetic
fixtures establish frontend behavior, not live provider or model acceptance.

All 1,128 frontend tests / 176 files and the production build pass. After the
final chart-spacing/toolbar refinement, all frontend tests and fourteen affected/
adjacent installed-Chrome journeys pass again (Futures five, Equity four, Expiry
five), with CI-mode retries unused. The API-reference, surface inventory,
production-mock, retained-source, Markdown-link/JSON and whitespace guards pass.
Full browser discovery is 314 journeys; broad execution stays in the unchanged
three-shard CI gate and is not rerun locally for this slice. Backend source is
unchanged; unrelated backend suites were not rerun. User-owned dirt is preserved.

Eight captures retain actual viewport/internal scroll positions; the numeric
table scrolls independently to inspect every field and full contract identity.
Native zoom asserts outerWidth/innerWidth approximately 2 and visualViewport.scale
of 1; CDP captures avoid CSS-sized clipping. They do not claim all rows fit at once.

| Workflow | Desktop / intermediate | Narrow / state |
|---|---|---|
| Underlying chart and observations | [1440](evidence/fno-futures-underlying-1440.png), [1024](evidence/fno-futures-underlying-1024.png) | [390](evidence/fno-futures-underlying-390.png) |
| Independent contract lookup | [All contracts](evidence/fno-futures-contracts-1440.png) | [390](evidence/fno-futures-contracts-390.png), [native 200%](evidence/fno-futures-zoom.png) |
| Studies / read failures | [Indicator drawer](evidence/fno-futures-indicators.png) | [Failed reads](evidence/fno-futures-failed.png) |
