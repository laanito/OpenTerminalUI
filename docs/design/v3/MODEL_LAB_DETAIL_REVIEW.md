# Model Lab experiment detail review

The hidden experiment page now keeps saved configuration, job controls, returned
observations and run history readable at wide/narrow widths and native browser
zoom. Train/test fields and parameter-grid bounds are explicitly labelled.
Walk-Forward and Sweep responses have independent exact-value inspection rather
than overwriting an unlabelled shared JSON box.

Coverage reaches **76 render entries: 63 non-hidden + 13 hidden reviewed**.
All 17 hidden classifications stay unchanged. Four entries still need dedicated
review: Model Lab run report and comparison, OMS simulator and Cockpit. Optional
Mosaic and broader maintainer acceptance remain; no release prep.

## Behavior and request boundaries

- Saved names, model keys, benchmark, tags, dates and complete universe/parameter/
  cost JSON remain inspectable. Run history preserves full identifiers, returned
  order and timestamps; it does not infer a separate latest-run record or approval.
- Run uses the existing API helper/default `force_refresh: false`. Walk-Forward
  retains its train/test payload; Sweep retains its grid/cap payload. All job
  actions share a synchronous duplicate/concurrency guard while a request waits.
  Inputs are frozen for that request and kept afterward. Nothing automatically
  submits or repeats a job; confirmed feedback links to its returned run.
- Walk-Forward accepts whole train days 30–2520 and test days 10–504, matching the
  endpoint schema. Sweep requires a non-empty object of non-empty arrays containing
  finite numbers, strings or booleans. It checks the Cartesian product against the
  selected integer cap (1–96) without constructing the product. Invalid drafts stay
  editable and send no request.
- Failed/unconfirmed submissions explain that processing may continue and direct
  the user to inspect history before retrying. Failed responses do not leak raw
  provider exceptions. Confirmed request feedback remains separate from a failed
  history read. Older history reads are cancelled before post-request refresh.
- Starting or invalidating an action retry clears that action's previous result.
  Walk-Forward and Sweep records retain every returned key, including late-only
  fields, plus complete raw response disclosures. Zero stays zero, missing stays
  missing, and return/drawdown fractions are explicitly labelled. Host best-result
  metadata is preserved without inventing a ranking or model-validity claim.
- Failed, mismatched or unreadable experiment reads hide old configuration,
  actions, history and results. Navigation keys the view by experiment identifier,
  ignoring results from an old experiment's in-flight action.
- Experiment history itself does not synchronize job state. Queued/running rows
  use the existing run-status endpoint, verify run/experiment identifiers and poll
  every 2.5 seconds while pending. Completion/error stops checks. Errors hide old
  status/export eligibility until a manual status retry. Completed history rows
  need no automatic reads. There is no blanket experiment-history polling.
- Completed-run HTML tear-sheets download through the authenticated configured API
  client. The existing helper gains a restricted optional Model Lab path; Portfolio
  Lab remains the default. Empty/unexpected file responses show failure feedback.
  Files are not executed inside the application; raw hardcoded window URLs are gone.

## Functionality work remains separate

Ownership is still installation-wide, and the routes remain hidden. No backend,
schema, dependency, model, permissions or engine changes are included. Fixtures
never call an actual job, provider or production database.

v5 must verify job lifecycle/idempotency/recovery, status synchronization and host
HTML authorization/content. Walk-Forward waits for one backtest then splits its
returned equity observations; UI train/test labels do not establish independently
retrained rolling windows. Sweep currently submits sub-jobs without ModelRun
history rows and uses a fixed cash/zero-fee execution configuration rather than
the saved experiment cost model. That limits history-based recovery after a
request failure. Do not equate exact inspection with validated research methods.
Existing first-ticker execution, symbol/market fallbacks, plugin availability,
parameter/cost semantics, provenance and owner isolation remain functionality
work. No client timeout was increased; a failed network request does not establish
whether host processing stopped.

## Validation and captures

- All **1,286 frontend tests across 190 files** pass. Thirteen new detail cases
  cover saved data, bounded jobs, validation, exact observations, zero/missing
  values, failed/malformed/mismatched responses, stale reads, navigation, status
  polling and authenticated HTML export. The retained Model Lab pages and Portfolio
  report cases remain covered.
- Production TypeScript/Vite build passes as part of browser setup.
- **Ten installed-Chrome journeys** pass: seven new detail journeys spanning
  1440/1024/390px, failed/empty/unreadable reads, uncertain/duplicate jobs, pending
  status checks/manual recovery and native 200% zoom; one retained Model Lab
  compatibility flow; and two targeted Portfolio report/export regressions for the
  shared tear-sheet helper. The compatibility flow is not dedicated acceptance of
  the still-unreviewed Model Lab report and comparison pages.
- API reference (87 families / 497 operations), surface, production-mock and source
  inventory guards pass. All **382 smoke tests / 79 files** are discoverable;
  broad browser execution remains CI's unchanged three shards.
- Local documentation-link, changed JSON and whitespace guards pass. Unrelated
  backend suites and actual model/ownership functionality were not exercised.

Synthetic fixtures intercept all API/WebSocket traffic. Only three exact
experiment-1 job POST paths are permitted in the new detail fixture; unknown
writes fail. Pending reads, failed responses after a synthetic job is recorded
and failed follow-up retrievals are simulated without invoking the lab engine.
Sources/tests stayed frozen during each browser run, with only one browser job
at a time. No browser/dependency installation or timeout increase was needed.

## Captured states

Synthetic captures show actual viewport/internal scroll positions. Long tables
scroll in their labelled regions; screenshots do not expose every column at once.
Disconnected shell transport is fixture state, not a live provider check.

| State | Capture |
| --- | --- |
| Saved experiment and disclosed JSON | [1440px](evidence/model-experiment-1440.png), [1024px](evidence/model-experiment-1024.png), [390px](evidence/model-experiment-390.png) |
| Walk-Forward observations | [1440px](evidence/model-walk-response-1440.png), [1024px](evidence/model-walk-response-1024.png), [390px](evidence/model-walk-response-390.png) |
| Sweep observations and complete response | [1440px](evidence/model-sweep-response-1440.png), [1024px](evidence/model-sweep-response-1024.png), [390px](evidence/model-sweep-response-390.png) |
| Full run identity/status/actions | [1440px](evidence/model-run-history-1440.png), [1024px](evidence/model-run-history-1024.png), [390px](evidence/model-run-history-390.png) |
| Failed history retrieval | [Capture](evidence/model-experiment-failed.png) |
| Confirmed request with failed subsequent read | [Capture](evidence/model-run-confirmed-read-failed.png) |
| Native 200% Chrome zoom | [Controls](evidence/model-experiment-zoom.png), [Result inspection](evidence/model-walk-zoom.png) |
