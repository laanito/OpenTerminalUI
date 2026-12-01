# Model Lab run report review

The hidden run report now puts the primary equity chart beside full metric labels
on wide screens and stacks them on narrow screens. Optional secondary plots share
space with exact record inspection instead of filling the page with empty charts.
Summary and Robustness remain explicit, keyboard-operable section controls.

Coverage reaches **77 render entries: 63 non-hidden + 14 hidden reviewed**.
All 17 hidden classifications stay unchanged. Three entries still need dedicated
review: Model Lab comparison, OMS simulator and Cockpit. Optional Mosaic and
broader maintainer acceptance remain; no release prep.

## Report behavior

- Completed, pending, failed, empty and unreadable/mismatched report states are
  distinct. Pending reports poll every 2.5 seconds; completion or read failure
  stops automatic checks. Failed reads hide previous analytics/export/simulations.
  The existing report helper/default force_refresh behavior and timeout remain.
- Full metric names and finite values distinguish actual zero from missing data.
  Extra metrics and the complete report remain inspectable. Reported win rate,
  turnover and other host metrics are not presented as independently verified.
- Equity and benchmark align on exact dates, preserving benchmark-only dates and
  missing gaps. Drawdown and Underwater use their separate returned series.
  Worst drawdowns remain the lowest eight finite observations, not episodes.
- Rolling Sharpe arrays use explicitly labelled, zero-based returned indices;
  the UI does not invent dates or prove alignment between different windows.
- Monthly cells have full month names and numeric values; percentage points are
  not multiplied again. Duplicate periods stay explicit, and invalid periods
  remain in exact records. Histogram centers are not labelled as bin boundaries;
  unequal arrays and missing counts remain inspectable without filling zeros.
- Complete trade fields retain fractional quantity/price precision and additional
  metadata. Currency is not inferred. The one-run risk/return point has compact
  values and an optional plot only when both metrics are finite.
- Plots have readable axes/legends and exact tables. Invalid/duplicate axes withhold
  a misleading plot. Numeric observation plots sort their plotted coordinates;
  exact records retain source order. Isolated Model observations remain visible as points without joining gaps. The
  shared date-series helper opts into markers only for this page; Portfolio keeps
  its default. No smoothing, forward fill or data rebasing.
- Existing authenticated HTML tear-sheet downloads replace the hardcoded window
  URL. Report and experiment identifiers are encoded in navigation links.

## Monte Carlo behavior

- Only an explicit action on a completed report submits a simulation. The client
  now sends the actual endpoint defaults: `paths: 1000`, `method: bootstrap`,
  `block_size: 20`. The old simulations/horizon_days fields were ignored by the
  endpoint. No fixed 252-session horizon or fabricated progress percentage remains.
- The actual result fields are inspected: `confidence_cones` with `p5`/`p25`/`p50`/
  `p75`/`p95`, `terminal_wealth` and `worst_case_drawdown`. Percentile lines are not
  stacked areas; terminal-wealth percentiles are not invented histogram buckets.
  Step axes are reported simulation steps, not future market dates.
- Duplicate submissions are blocked while submitting or while a known job's
  completion is unresolved. Pending job reads poll every 2.5 seconds and validate
  job/run identifiers; completion or error stops polling. A failed/mismatched
  status read clears the previous result and requires manual status recovery
  before another simulation can be started. Partial results stay withheld.
- Failed/unconfirmed submissions clear old results, keep generic actionable
  feedback and never replay POST automatically. The host may still be processing.
  Switching sections or failing a report refresh retains the known job identifier;
  report failures hide its UI and pause reads until the report recovers. Route
  changes isolate results from an old run.
- Probability is an explicitly reported fraction from 0 to 1; out-of-range values
  are flagged rather than guessed as percentages. A reported source of none or
  zero paths does not turn the host's fallback zero into a 0% market forecast.
  Complete response inspection preserves additional fields and native values.

## Functionality work remains separate

Ownership is still installation-wide, routes remain hidden, and no backend,
schema, dependency, permissions or simulation algorithm changed. Browser/unit
fixtures never invoke an actual model, job, provider or production database.
The report GET can materialize/cache results on the host; default refresh is not
an engine rerun, and this UI review does not certify report materialization.

v5 must verify metric semantics: current trade win/loss statistics derive from
BUY/SELL cash-flow signs, turnover divides quantity by equity, and benchmark
alignment uses trailing array lengths. Host normalization can replace missing
metrics/observations with zeros before the UI receives them; the UI cannot recover
missing provenance. Annualization and rolling-window conventions, dates, currency,
fees and first-ticker/provider assumptions need functional acceptance.

Monte Carlo currently selects trade-price returns when at least eight exist,
otherwise equity returns, with data-derived path length. Verify trade matching,
fees/units, invalid observations, bootstrap method/calibration and reproducibility.
Jobs live in a process-local memory dictionary: host restart, multiple workers,
reload/bookmark recovery and durable job discovery remain gaps. A missing job
cannot be assumed safe to resubmit, and an unconfirmed submission may have no
recoverable client identifier. Authentication/authorization and host HTML content
need actual host acceptance; synthetic fixtures only check the client contract.

## Validation and captures

- All **1,300 frontend tests across 191 files** pass. Fourteen new report cases
  cover exact observations, zero/missing distinctions, report gating/polling,
  cached failures, actual MC payload/result shapes, duplicate submits, partial
  results, status recovery, section/report failure retention and late old-run
  completions. Retained Model Lab page cases still pass.
- Production TypeScript/Vite build passes as part of browser setup.
- **Ten installed-Chrome journeys** pass: seven new report journeys spanning
  1440/1024/390px, real SVG charts/isolated points, exact tables, keyboard scroll,
  failures, pending report/MC polling and native 200% zoom; one retained Model Lab
  compatibility flow; two targeted Portfolio report/export regressions for the
  optional shared plotting parameter. Portfolio's default marker behavior stays
  unchanged. The compatibility flow is not dedicated comparison-page acceptance.
- API reference (87 families / 497 operations), surface, production-mock and source
  inventory guards pass. All **389 smoke tests / 80 files** are discoverable;
  broad browser execution remains CI's unchanged three shards.
- Local documentation-link, changed JSON and whitespace guards pass. Unrelated
  backend suites and actual model/ownership functionality were not exercised.

Every API/WebSocket is intercepted; only the exact synthetic run-1 Monte Carlo
POST is allowed in the new report fixture, and unknown writes fail. No live
reports or simulations are used. Sources/tests stayed frozen during each browser
run, with only one browser job at a time. No browser/dependency installation or
timeout increase was needed.

## Captured states

Synthetic captures show actual viewport/internal scroll positions. Long tables
scroll in their labelled regions; screenshots do not expose every column at once.
Disconnected shell transport is fixture state, not a live provider check.

| State | Capture |
| --- | --- |
| Primary chart and full metrics | [1440px](evidence/model-report-summary-1440.png), [1024px](evidence/model-report-summary-1024.png), [390px](evidence/model-report-summary-390.png) |
| Undated rolling values and exact records | [1440px](evidence/model-report-rolling-1440.png), [1024px](evidence/model-report-rolling-1024.png), [390px](evidence/model-report-rolling-390.png) |
| Monthly values and duplicates | [1440px](evidence/model-report-monthly-1440.png), [1024px](evidence/model-report-monthly-1024.png), [390px](evidence/model-report-monthly-390.png) |
| Reported Monte Carlo percentile lines | [1440px](evidence/model-report-cone-1440.png), [1024px](evidence/model-report-cone-1024.png), [390px](evidence/model-report-cone-390.png) |
| Terminal wealth and drawdown summaries | [1440px](evidence/model-report-wealth-1440.png), [1024px](evidence/model-report-wealth-1024.png), [390px](evidence/model-report-wealth-390.png) |
| Failed report read | [Capture](evidence/model-report-failed.png) |
| Unconfirmed new simulation | [Capture](evidence/model-report-mc-unconfirmed.png) |
| Native 200% Chrome zoom | [Monthly inspection](evidence/model-report-zoom.png), [Monte Carlo](evidence/model-report-mc-zoom.png) |
