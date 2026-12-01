# Bonds & Fixed Income compatibility review

Following merged #350, this v3 slice reviews `/equity/bonds`, the fourth hidden
compatibility page. Dedicated review reaches 67 render entries: 63 non-hidden
plus Relative Strength, Hotlists, Insider Activity and Bonds. All 17 remain
classified hidden; 13 still need dedicated review. Tape, labs and the administrator/
simulator/Cockpit surfaces remain separate, alongside optional Mosaic and broader
acceptance. This is not release preparation or provider/functionality acceptance.

## Readable retained workflows

Bond Screener, Credit Spreads and Rating Migrations remain independently selectable.
Wrapped view buttons, visible form labels, 44px controls and full-width native
records replace tiny labels, cramped header controls and abbreviated chart context.
Exact-value tables retain all eight screener, four spread and five migration fields,
with 14px type, wrapped full issuer/action text and native precision up
to 12 decimals. Numeric zero remains distinct from missing/non-finite/string data.
No fixed currency sign, default numeric zero or rating direction is invented.
An action such as Withdrawn remains its reported text, rather than a red downgrade.

Screener filters retain rating and issuer_type parameter names and the existing
AAA/AA+/AA/SOV and Corporate/G-Sec/Banking/PSU choices. Explicit Apply separates
unapplied edits from current results. Query scope is displayed and independent
of the workspace market; the inherited filter taxonomy does not establish US/EU
provider coverage. Switching views preserves the filter draft. Each table is in
a labelled, focusable horizontal scroll region for narrow viewports and native
200% zoom. This page previously had native tables, not DenseTable sorting/export
or saved-column tools; no such feature was removed.

Use the existing shared API client instead of raw axios. These GET requests now
use the existing bearer/refresh handling and 30-second transport bound. Endpoint
contracts, filters, route protection and API-key authority are unchanged. Only the
active view is fetched; keyed reads prevent a late response from replacing another
view or applied filter scope. Refresh is explicit; there are no ingestion writes.

## Spread observations and exact values

The old view called its plot a 90-day timeline while usually showing only the last
30 observations, labelled that subset a 30-day range, treated arrival order as
latest, and drew tiny decorative bars without inspectable axes. The new view
summarizes all returned records and identifies the latest chronological record
only when every date is valid and distinct. The finite spread range reports its
actual numeric record coverage, with no fixed-window claim. Source row order and
all returned values remain in the exact table.

An optional Recharts plot has readable date/value axes, tooltip and genuine plot
height. It sorts dates chronologically and uses equally spaced record positions;
it is not a continuous trading-time axis. Missing spreads remain gaps, not zeros.
At least two numeric spreads and distinct valid dates for every returned record
are required. Invalid/duplicate/missing dates withhold the plot and latest summary
rather than assigning dates or inventing a series. Their raw record fields remain
inspectable in the table. The chart discloses its spacing and the table supplies
the exact dates/numbers. No fake plot or perpetual Loading state fills empty data.

## Availability and v5 boundaries

All three methods in `backend/services/bond_service.py` still return empty arrays
with `no_live_source` degraded markers. The page stays hidden and states that no
live fixed-income source is connected. Each active query has loading, refreshing,
failed/unreadable, empty and degraded feedback. Failed cached refreshes hide old
records, context and plot; exception details are not printed to the UI. Fallback
records are withheld. Explicit stale cache is labelled without inventing a source
timestamp. The screener's status is no longer incorrectly shared with the two
other views. Empty data does not establish market-wide absence of matching bonds
or rating actions.

Source coverage and unit limitations sit in a readable disclosure. The current
contract has no currency/price basis, yield convention, spread benchmark/universe,
rating agency or reliable observation freshness metadata. Existing %/bps labels
are qualified as reported units, without conversion or independent verification.
The v5 audit must define and verify these, agency/correction provenance and the
inherited India-first filters before accepting any real feed or pricing/ranking
claim. This frontend slice does not select a provider or implement a valuation
model. No backend, schema, API generation, dependency, navigation or permission
change is included; live providers and production databases were not accessed.

## Verification

- All 1,210 frontend tests across 183 files pass. Ten focused Bonds tests cover
  applied query contracts, full text/precision/zero versus missing, chronological
  context, unknown rating actions, cached failures/retry, independent degraded
  status, fallback/stale data, malformed responses, invalid/duplicate dates and
  late responses with preserved drafts.
- Production TypeScript/Vite build passes as part of browser setup.
- Five installed-Chrome smoke journeys pass: populated 1440/1024/390px workflows,
  loading/failure/coverage states, and actual native 200% zoom. They exercise all
  three views, keyboard horizontal table scrolling, filter Apply, full native
  values, spread disclosure/plot, expanded source limits and bounded controls.
- API reference, surface inventory (87 families / 497 operations), production
  mock and retained source inventory guards pass. All 344 smoke tests across
  73 files are discoverable; broad browser execution remains in CI's three shards.
- Local documentation links, changed JSON and whitespace guards pass. Unrelated
  backend suites and live-provider acceptance were not rerun or implied.

Browser fixtures intercept all API/WebSocket traffic and reject non-GET API
requests. They use deliberately long names, fractional/negative/zero values,
missing fields, unordered dates and gaps; they do not prove provider coverage,
financial validity or ingestion readiness. Chrome's optional installation prompt
is suppressed in the fixture. No browser/dependency installation or CI timeout
increase was needed. One browser job runs at a time with application/test sources
frozen during it. These checks do not replace broader maintainer acceptance.

## Captured states

These are synthetic captures at actual viewport/internal scroll positions. A long
numeric table remains deliberately scrollable, not clipped by the page. A capture
does not show every record/column simultaneously. Shell placeholders/disconnected
transport reflect interception rather than a live market check.

| State | Capture |
| --- | --- |
| Screener and applied controls | [1440px](evidence/bonds-screener-1440.png), [1024px](evidence/bonds-screener-1024.png), [390px](evidence/bonds-screener-390.png) |
| Returned spread context and plot | [1440px](evidence/bonds-spreads-1440.png), [1024px](evidence/bonds-spreads-1024.png), [390px](evidence/bonds-spreads-390.png) |
| Rating migrations | [1440px](evidence/bonds-migrations-1440.png), [1024px](evidence/bonds-migrations-1024.png), [390px](evidence/bonds-migrations-390.png) |
| Source/units disclosure | [Capture](evidence/bonds-coverage-1440.png) |
| Failed refresh | [Capture](evidence/bonds-failed.png) |
| Unavailable source | [Capture](evidence/bonds-unavailable.png) |
| Native 200% Chrome zoom | [Capture](evidence/bonds-zoom.png) |
