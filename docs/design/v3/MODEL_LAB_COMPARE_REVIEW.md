# Model Lab comparison review

The hidden comparison page now labels its run-ID draft, keeps results tied to an
explicit submitted snapshot and presents full run identities beside the primary
chart. Readable metric tables and optional drawdown/scatter plots preserve exact
observations without filling the page with empty chart frames.

Coverage reaches **78 render entries: 63 non-hidden + 15 hidden reviewed**.
All 17 hidden classifications stay unchanged. Two entries still need dedicated
review: OMS simulator and Cockpit. Optional Mosaic and broader maintainer
acceptance remain; no release prep.

## Behavior and request scope

- A bookmark restores the draft without an automatic POST. Compare accepts two to
  six distinct opaque IDs, trims surrounding whitespace and rejects extra or
  duplicate IDs instead of silently truncating. It preserves unrelated query
  parameters and does not add duplicate history entries for unchanged IDs.
- A synchronous guard bounds duplicate submissions; the draft is frozen while a
  request waits. Failed/invalid retries clear old results and keep the draft. No
  comparison or job is automatically replayed.
- Results retain the submitted ID order even when the response arrives reordered.
  Editing a finished draft cannot relabel old charts; the submitted run list and
  a draft-changed message identify the displayed snapshot. URL/back navigation
  resets the view and invalidates older in-flight response updates.
- Run and summary identifiers must exactly match the requested set, without
  duplicates or omissions, and their reported statuses must agree. Malformed or
  foreign records fail visibly without stale analytics. A fully empty response
  has separate feedback. Diagnostic error fields are withheld in raw inspection;
  host logs retain their diagnostic role.
- Pending/failed/unknown runs retain status and report links but have metrics and
  Pareto cells withheld. Only completed runs supply plots. There is no background
  comparison polling: Compare explicitly retrieves updated status.
- Full metric names, fractional precision, actual zero and missing values stay
  distinct. Percentage labels convert reported fractions. Calmar and annualized
  volatility are retained alongside return, Sharpe, Sortino, drawdown and turnover.
  Unknown Pareto membership is not converted into exclusion.
- Equity curves are overlays, not stacked/rebased performance comparisons. Native
  values retain exact-date gaps, independent dates and source-order exact tables.
  Isolated points remain visible; invalid/duplicate dates withhold the plot while
  preserving exact records. No smoothing, forward fill or currency conversion.
- Scatter plots require finite coordinate pairs, identify complete run names and
  preserve consistent per-run colors across completed runs. The accompanying
  legend supplies numeric values and textual reported Pareto membership, so color
  is not the only signal. Omitted numeric pairs remain in metric inspection.
- The complete observation response remains inspectable, with explicit diagnostic
  redaction, including additional summary/series fields. Report navigation encodes
  IDs containing punctuation or slashes.

## Functionality work remains separate

Routes remain hidden and ownership installation-wide. No backend, schema,
dependency, API helper, permission or research algorithm changes are included.
The existing comparison POST reads reports and can materialize/cache host metrics;
it does not submit a strategy or Monte Carlo simulation. Fixtures never invoke
actual reports, jobs, providers or production database operations.

v5 must verify comparability of date ranges, starting capital, currencies, costs,
strategies and data provenance. The UI does not normalize different assumptions.
The host computes Pareto membership from return/drawdown across every requested
row, including fallback zero scores for pending/failed runs. Hiding those rows'
analytics does not repair how they may influence completed-run membership.
Pareto therefore remains reported metadata, not independent approval or advice.
Existing win/loss, turnover, benchmark alignment and missing-to-zero normalization
findings from the report review still apply. Owner isolation and report
materialization/cache/recovery need actual host acceptance.

## Validation

- All **1,313 frontend tests across 192 files** pass. Thirteen new comparison cases
  cover bookmark/validation, exact payload and numeric states, submitted snapshot,
  duplicates, incomplete-run gating, scatter pairs, source records, failed/empty/
  malformed/foreign responses, diagnostic redaction, browser-style navigation,
  old-response rejection and six-run/reordered response handling. Four retained
  Model Lab page cases still pass.
- Production TypeScript/Vite build passes as part of browser setup.
- **Eight installed-Chrome journeys** pass: seven new comparison journeys spanning
  1440/1024/390px, real SVG curves/scatter/isolated points, exact tables, keyboard
  scroll, stale drafts, failures, duplicate requests, browser-back/late responses,
  incomplete runs, invalid dates and native 200% zoom with six full IDs; plus the
  retained Model Lab compatibility flow.
- API reference (87 families / 497 operations), surface, production-mock and source
  inventory guards pass. All **396 smoke tests / 81 files** are discoverable;
  broad browser execution remains CI's unchanged three shards.
- Local documentation-link, changed JSON and whitespace guards pass. Unrelated
  backend suites and actual model/ownership functionality were not exercised.

Every API/WebSocket is intercepted; only the exact synthetic comparison POST is
allowed in the new fixture and unknown writes fail. No strategy/Monte Carlo
endpoint is allowed. Sources/tests stayed frozen during each browser run, with
only one browser job at a time. No browser/dependency installation or timeout
increase was needed.

## Captured states

Synthetic captures show actual viewport/internal scroll positions. Long tables
scroll in their labelled regions; screenshots do not expose every column at once.
Disconnected shell transport is fixture state, not a live provider check.

| State | Capture |
| --- | --- |
| Submitted identity and primary curves | [1440px](evidence/model-compare-summary-1440.png), [1024px](evidence/model-compare-summary-1024.png), [390px](evidence/model-compare-summary-390.png) |
| Source-order exact observations | [1440px](evidence/model-compare-records-1440.png), [1024px](evidence/model-compare-records-1024.png), [390px](evidence/model-compare-records-390.png) |
| Complete readable metric table | [1440px](evidence/model-compare-metrics-1440.png), [1024px](evidence/model-compare-metrics-1024.png), [390px](evidence/model-compare-metrics-390.png) |
| Finite scatter pairs and full run identities | [1440px](evidence/model-compare-scatter-1440.png), [1024px](evidence/model-compare-scatter-1024.png), [390px](evidence/model-compare-scatter-390.png) |
| Failed comparison | [Capture](evidence/model-compare-failed.png) |
| Incomplete-run gating | [Capture](evidence/model-compare-incomplete.png) |
| Native 200% Chrome zoom with six IDs | [Metrics](evidence/model-compare-zoom.png), [Submitted runs](evidence/model-compare-scope-zoom.png) |
