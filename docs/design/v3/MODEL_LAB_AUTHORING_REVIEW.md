# Model Lab registry and authoring review

The hidden Model Lab entry now prioritizes readable saved experiments and
leaderboard records. A disclosed builder keeps JSON fields labelled and large
enough to edit. Registry filters share a compact row, records wrap full names,
and numeric tables scroll within their own keyboard-focusable region.

Coverage reaches **75 render entries: 63 non-hidden + 12 hidden reviewed**.
All 17 hidden classifications stay unchanged. Five entries still need dedicated
review: Model Lab detail, report and comparison, OMS simulator and Cockpit.
Optional Mosaic and broader maintainer acceptance remain; no release prep.

## Behavior

- Saved records preserve full names, model keys, descriptions, tags, dates,
  benchmark and identifier links. A disclosure holds secondary metadata.
- Labelled tag/model filters retain the existing request contract and affect only
  the experiment registry. Suggestions come from currently returned records, not
  an asserted complete catalog. Returned tags can be appended without duplicates.
- The builder preserves the experiment payload and custom model keys. Names/model
  keys and ordered valid dates are checked before submission. Universe, parameter
  and cost JSON must be objects and cannot contain non-finite numeric values.
  Unknown model-specific fields are preserved, not reinterpreted by the UI.
- Workspace market fallback stays explicit; universe JSON still overrides that
  default. A user-supplied benchmark is kept across workspace changes.
- Saving freezes the submitted draft and blocks duplicate requests. A confirmed
  save links to its new identifier and refreshes the registry beyond older reads.
  Separate feedback survives a failed follow-up retrieval. Unconfirmed saves keep
  the draft and ask the user to inspect records before manually retrying; there
  is no automatic POST replay or model execution.
- Registry and leaderboard reads fail independently and hide stale records/scores.
  Empty data, loading and unreadable rows have distinct feedback. Request keys bind
  late responses to their original filters and leaderboard market.
- Finite zero is displayed as zero; absent numeric fields stay missing. Recency
  displays/sorts reported dates. The actual `governance_state` string is shown as
  service state, with a warning that it is not independent governance approval.
  Sorting is local to returned rows, not a global ranking claim.

## Scope and later verification

Ownership remains installation-wide and routes remain hidden. No backend, schema,
dependency, API permission or engine change is included. Creating a configuration
is separate from running a model or placing a trade. Dedicated detail, run-report
and comparison acceptance follows separately.

v5 must verify model/plugin availability and parameter/cost semantics. Current
execution uses the first supplied ticker, a fallback symbol/market and legacy
US/India routing; preserving JSON does not establish multi-symbol or EU/crypto
execution support. Initial cash and position-fraction zero values are normalized
by the host. Benchmark/data provenance, asynchronous job lifecycle and owner
isolation need functional acceptance. Leaderboard candidate-window filtering,
server missing-score-to-zero normalization and status-derived service states
remain model/service concerns. The existing list helper turns malformed response
envelopes into an empty array before the page can inspect them; central adapter
normalization needs later review. The page rejects unreadable rows it receives.

## Validation

- All **1,273 frontend tests across 189 files** pass. Eleven new authoring cases
  cover payloads/custom fields, market fallback, filters, date/JSON validation,
  zero/missing values, date/state sorting, cached failures, duplicate saves,
  unconfirmed writes and late filter/market responses. Four retained page cases
  pass; their list fixture now stubs leaderboard reads instead of reaching a server.
- Production TypeScript/Vite build passes as part of browser setup.
- **Eight installed-Chrome journeys** pass: seven new authoring journeys spanning
  1440/1024/390px, failed/empty/malformed reads, uncertain or duplicate saves,
  post-save read failure, an older initial-read race, and native 200% zoom; plus
  the retained detail/report/comparison compatibility flow. That retained flow
  does not establish dedicated acceptance of those three pages.
- API reference (87 families / 497 operations), surface, production-mock and source
  inventory guards pass. All **375 smoke tests / 78 files** are discoverable;
  broad browser execution remains CI's unchanged three shards.
- Local documentation-link, changed JSON and whitespace guards pass. Unrelated
  backend suites and actual model/ownership functionality were not exercised.

Browser fixtures intercept all API/WebSocket traffic; only an exact synthetic
experiment-create POST is permitted in the new authoring fixture. The retained
flow uses fake reports/comparison responses. No real model, strategy job, provider
call or production database was invoked. Sources/tests remained frozen during
each browser run, with only one browser job at a time. No browser/dependency
installation or timeout increase was needed.

## Captured states

Synthetic captures show actual viewport/internal scroll positions. Long tables
scroll within their labelled region; screenshots do not expose every column at
once. Disconnected shell transport is fixture state, not a live provider check.

| State | Capture |
| --- | --- |
| Registry and full saved identity | [1440px](evidence/model-registry-1440.png), [1024px](evidence/model-registry-1024.png), [390px](evidence/model-registry-390.png) |
| Labelled builder and retained JSON | [1440px](evidence/model-builder-1440.png), [1024px](evidence/model-builder-1024.png), [390px](evidence/model-builder-390.png) |
| Reported leaderboard date/state | [1440px](evidence/model-leaderboard-1440.png), [1024px](evidence/model-leaderboard-1024.png), [390px](evidence/model-leaderboard-390.png) |
| Independent read failures and kept draft | [Capture](evidence/model-authoring-failed.png) |
| Native 200% Chrome zoom | [Builder](evidence/model-builder-zoom.png), [Leaderboard](evidence/model-leaderboard-zoom.png) |
