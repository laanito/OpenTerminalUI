# Portfolio Lab definition and report review

The hidden definition detail and run report now use readable labels, complete
record inspection and explicit request states. The primary equity chart sits
beside metrics on wide screens; narrow layouts stack without squeezing labels.
Coverage reaches **74 render entries: 63 non-hidden and 11 hidden reviewed**.
All 17 hidden classifications remain unchanged. Six entries still need dedicated
review: four Model Lab pages, OMS simulator and Cockpit. Optional Mosaic and
broader maintainer acceptance remain; this is not release preparation.

## Behavior and boundaries

- Definition detail preserves saved policy, dates, benchmark, universe and
  constraints. Blend selection is explicit; baseline submission remains possible
  when the blend registry fails. A vanished selected blend cannot be submitted.
- Run submission retains the existing payload and blocks duplicates. Feedback
  distinguishes a returned run from an uncertain request; failed responses never
  automatically replay a run. Refreshing history can reveal a run that persisted
  before its response failed. Route changes discard old submission feedback.
- Only reported queued/running histories and reports poll every 2.5 seconds.
  Completed reports and failed reads require manual refresh. Failed reads hide
  previous analytics; pending/failed runs do not expose completed analytics.
- Missing metrics and matrix cells remain missing; actual zero stays visible.
  Exact tables preserve all contribution keys, source rows and additional series.
  Monthly duplicates are explicit rather than silently overwritten. Correlation
  uses its own reported labels and shows out-of-range values without heat coloring.
- Plots require usable distinct dates and finite values, align only on exact dates
  and do not forward-fill. Secondary plots are optional; complete native tables
  remain inspectable. Contribution plots limit displayed lines to ten while exact
  tables retain every supplied asset key, including late-only keys.
- Tear-sheets use the existing authenticated API client and download the endpoint's
  HTML attachment. Empty or unexpected content produces visible failure feedback.
  The file is not executed inside the application; there is no hardcoded new-window
  URL bypassing the configured API base or bearer headers.

Installation-wide ownership warnings and hidden routes remain. No backend,
schema, dependency, permissions, model or engine change is included. No actual
run, provider call or production database operation was performed.

## Later functionality verification

The host currently computes a run synchronously after committing its running
record. v5 must verify lifecycle, timeout recovery, idempotency and pending-report
cache freshness; fixture polling does not certify host behavior. Also verify
constraint feasibility, blend semantics, score normalization, benchmark/currency/
cost basis, data provenance and analytics definitions. Existing installation-wide
ownership still needs isolation. Authenticated fixture downloads demonstrate the
client contract, not live server authorization or generated HTML correctness.

## Validation

- All **1,262 frontend tests across 188 files** pass, including 15 new cases and
  four retained lab page cases. Production TypeScript/Vite build passes.
- **Eight installed-Chrome journeys** pass: seven new detail/report journeys plus
  the retained lab flow. Coverage includes 1440/1024/390px, real SVG charts, exact
  tables, keyboard scroll, missing/zero/duplicate values, pending polling, uncertain
  submission recovery, stale-read clearing, HTML download and native 200% zoom.
- Every API/WebSocket is intercepted. Only the exact synthetic run POST is allowed
  in the new fixture; unexpected writes fail. No real engine or database runs.
- API reference (87 families / 497 operations), surface, production-mock and source
  inventory guards pass. All **368 smoke tests / 77 files** are discoverable.
  Broad browser execution remains CI's unchanged three shards; unrelated backend
  suites and actual model/ownership functionality were not exercised.
- Local documentation-link, changed JSON and whitespace guards pass.

## Captured states

Synthetic captures show actual viewport/internal scroll positions. Exact tables
intentionally scroll horizontally; screenshots do not expose every row at once.
Disconnected shell transport is fixture state, not a live provider check.

| State | Capture |
| --- | --- |
| Definition and run controls | [1440px](evidence/lab-detail-1440.png), [1024px](evidence/lab-detail-1024.png), [390px](evidence/lab-detail-390.png) |
| Equity plot and metrics | [1440px](evidence/lab-report-1440.png), [1024px](evidence/lab-report-1024.png), [390px](evidence/lab-report-390.png) |
| Correlation and monthly inspection | [1440px](evidence/lab-matrix-1440.png), [1024px](evidence/lab-matrix-1024.png), [390px](evidence/lab-matrix-390.png) |
| Additional observations | [1440px](evidence/lab-additional-1440.png) |
| Failed report read | [Capture](evidence/lab-report-failed.png) |
| Unconfirmed run request | [Capture](evidence/lab-run-unconfirmed.png) |
| Native 200% Chrome zoom | [Definition](evidence/lab-detail-zoom.png), [Report](evidence/lab-report-zoom.png) |
