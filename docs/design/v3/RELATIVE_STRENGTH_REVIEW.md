# Relative Strength compatibility-page review

Following merged #347, this bounded v3 slice reviews `/equity/rs`, the first of
the 17 hidden compatibility render entries. Dedicated review reaches 64 entries:
63 non-hidden plus this hidden page. Navigation classification stays unchanged
at 17 hidden entries; 16 still need dedicated review. Hotlists, Insider, Bonds,
Tape, the installation-wide labs, Cockpit and administrator/simulator surfaces
are not accepted by this change. Optional Mosaic and broader acceptance remain;
there is no release preparation.

## Availability before outputs

The existing four Relative Strength endpoints intentionally return empty arrays
with `no_live_source` degraded markers. The page now prominently identifies that
missing engine and its bookmark-only compatibility status. It is not promoted in
navigation, Home or the command surface. Backend source, APIs, ownership and
provider/model behavior are unchanged; no dormant engine is built in v3.

Rankings, Sector RS, RS Chart and New Highs remain available as readable buttons
with explicit active state. A named results panel contains pending, failed,
malformed/mismatched, empty/degraded and returned-observation states. Empty views
draw no placeholder charts or fake score summaries. Failed cached reads hide
previous values/plots and offer manual retry rather than logging a silent failure
or leaving another view's observations visible. The standard non-live marker
uses readable type. Non-stale fallback observations are withheld; explicitly
stale cached observations retain a visible qualifier. This also avoids plotting
synthetic price series if a fallback response unexpectedly contains rows.

## Applied scope and retained inputs

Universe and symbol controls have persistent labels and explicit Apply actions.
Universe edits now actually affect the request, rather than only changing text
until a later tab switch. Symbols are trimmed/uppercased and encoded as a path
segment; universe parameters use the shared authenticated client's encoding.
The existing defaults remain S&P 500 and AAPL, with the backend's existing SPY
benchmark default left unchanged. A returned benchmark is displayed as metadata,
not invented when absent.

The applied request scope is separate from editable drafts and other workspace
symbol/market selections. Blank values cannot replace it; drafts survive view
switches and failed reads. Refresh uses the applied scope without submitting
unapplied text. Queries are keyed by view and its relevant scope, so a late
response cannot overwrite another active view. Rankings/chart payloads must
match the requested universe/symbol; unreadable collection shapes fail explicitly.
No automatic polling interval or new provider calls are introduced.

## Exact observations and plots

Retained hypothetical populated responses use a bounded, named, focusable table
with every readable observation, full instrument/sector/date identities, native
prices and complete score precision. Source order is preserved. Unreadable
identities are disclosed/omitted. Missing values stay missing; supplied zero and
negative scores remain visible. The old score-above-80 badge and hardwired price
rounding no longer add an inferred leadership signal or lose detail. No currency
conversion, ranking calculation or financial formula changes.

Price/Relative Strength lines and sector bars remain in a secondary disclosure,
with useful plot height, readable axes/legends and gaps for missing numeric
series. Empty/nonnumeric observations do not produce fake plots. Sector plots use
observation numbers linked to the exact table, keeping long sector names fully
readable there without clipping tiny axis labels. Signed sector values remain
on their actual scale. The table and chart keep their own bounded scroll areas.

## Boundaries and future work

These fixtures exercise retained response shapes only; production endpoints
still return no real observations. Existing Relative Strength engine/provider
work remains separate. Before claiming functional coverage, verify ranking
universe/benchmark identity, score definitions/rank periods, sector aggregation,
price/benchmark dates/units, new-high definitions and source/degraded provenance.
This review does not choose providers, implement those models, widen API-key
permissions or create multi-user/ownership behavior.

Hotlists needs its own review because its retained DenseTable has sorting, CSV,
column persistence/resizing and symbol context actions; this slice does not
silently replace those interactions. The other hidden routes have separate
provider, administrator or installation-wide boundaries. Their existence is not
a reason to advertise them or revive retired promises during v3.

## Verification

Twelve focused UI/contract cases cover the four retained endpoints, proper
parameter encoding, scope drafts/Apply/refresh, full names/zero/missing/negative
values, empty/degraded/fallback/stale states, malformed/mismatched reads,
failed cached refresh/retry, no-numeric plots, all rows and late prior-view reads.
Five fixture-backed browser journeys cover 1440/1024/390px, the four views,
keyboard Apply/scrolling, full names, source limits and genuine 200% Chrome zoom;
adjacent Flow journeys run alongside. Synthetic populated responses are not
provider/model acceptance. No production/provider access or backend writes.

All 1,176 frontend tests / 181 files, production build and ten affected/adjacent
installed-Chrome journeys pass (Relative Strength five, Flow five). The browser
failure fixture explicitly refreshes a revisited cached view before asserting
mismatched data, matching the retained cache behavior; no timeout increase or
production cache change. API-reference, surface inventory, production-mock,
retained-source, local Markdown-link/JSON and whitespace guards pass. Full smoke
discovery is 329 journeys / 70 files; broad execution remains in CI's unchanged
three shards, not rerun locally. No backend source changes; unrelated backend
suites were not rerun. User-owned dirt stays preserved.

Ten synthetic captures retain actual viewport and internal scroll positions.
Native zoom asserts outerWidth/innerWidth approximately 2 and visualViewport.scale
of 1, using CDP capture to avoid CSS-sized clipping. Not all observations fit at
once; the named exact-value table and sector plot scroll independently.

| Workflow | Desktop / intermediate | Narrow / state |
|---|---|---|
| Rankings / full identities | [1440](evidence/rs-rankings-1440.png), [1024](evidence/rs-rankings-1024.png) | [390](evidence/rs-rankings-390.png), [native 200%](evidence/rs-zoom.png) |
| Source lines and exact observations | [1440](evidence/rs-chart-1440.png), [1024](evidence/rs-chart-1024.png) | [390](evidence/rs-chart-390.png) |
| Sector / availability | [Sector scores](evidence/rs-sector.png) | [Failed read](evidence/rs-failed.png), [no engine](evidence/rs-unavailable.png) |
