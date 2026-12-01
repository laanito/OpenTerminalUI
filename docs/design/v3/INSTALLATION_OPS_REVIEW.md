# Installation operations compatibility review

Following merged #352, this v3 slice reviews `/equity/ops` (System Monitor) and
`/equity/plugins` (Installed Plugins). Dedicated review reaches 70 render entries:
63 non-hidden plus seven hidden. All 17 remain classified hidden; ten still need
dedicated review: eight installation-wide lab entries, OMS simulator and Cockpit.
Optional Mosaic and broader maintainer acceptance remain. This is not release
preparation, a live-feed certification or host plugin lifecycle acceptance.

## Independent monitor reads

System Monitor retains feed health, configured global stops and the operational
data-quality report. Each read now has independent loading, refresh, failed/
unreadable, empty and populated states, with a combined refresh convenience.
One failed endpoint does not hide healthy unrelated reports. Reload/failure clears
previous measurements rather than leaving old values beneath an error. Generic
errors do not print raw host/provider details. No stop-writing API or execution
control is added.

Feed fields keep full provider names, true numeric zero and missing values as
distinct states. Known-zone timestamps are displayed in full UTC; missing,
unparseable or timezone-unspecified timestamps do not become local clock guesses.
Global stop records show full scope, reason and update time. An explicit false
flag is Stop disabled, not OPERATIONAL: absence of a configured restriction is
not evidence of a healthy or executing system. Unknown flags remain unknown.

DataQualityPanel has only this page as a consumer. Its former tiny fixed-layout
table becomes a focusable, horizontally scrollable native table with readable
headers and full provider/status/time text. Received/expected bar counts are
separately labelled instead of an ambiguous slash pair. All existing sortable
fields remain and expected bars gains its own heading; sort direction is exposed
with aria-sort. Numeric missing values sort last in both directions. Sorting
survives refresh; measurements are neither converted nor zero-filled.

Tick-rate inspection replaces decorative missing-data sparklines with disclosed
exact samples (last 30 returned values) and an optional relative shape. Empty or
incomplete/non-finite arrays produce no plot or fabricated zero point. Valid flat
or zero samples remain valid observations. No sample cadence, timestamp or live
coverage is invented. Raw measurement/provider definitions, latency clocks,
expected-bar calendars, status thresholds and observation freshness require v5
verification; readable rows do not verify the monitoring model.

## Retained administrator plugin actions

Installed Plugins keeps its existing list and enable/disable/reload endpoint
contracts. Wrapped full names, descriptions, versions and permissions replace
cramped one-line cards. Manifest details expose the already-returned plugin ID,
author and entry point. Empty declarations say None declared, not that Python
execution is sandboxed or automatically authorized. Host installation remains the
operator's responsibility; no marketplace, remote installation or new lifecycle
verb is introduced.

Initial loading, empty discovery and list failure are distinct. Failed reads hide
previous cards/actions and explain the existing administrator-session requirement
without claiming every error is a permissions error. Ambiguous IDs, non-boolean
state and malformed permission arrays are rejected before exposing action buttons.
Backend role enforcement, authentication and API-key authority are unchanged.
System Monitor read access is not converted into administrator-only access.

A synchronous in-flight guard and disabled controls prevent duplicate/cross-card
submissions and refresh during an action. Successful requests trigger a fresh list
read without optimistically changing enabled state. Feedback says the request
completed, not that the process is verified. A failed post-action list retrieval
is presented separately and does not resend the action. Explicit completion/error
feedback receives keyboard focus without scrolling the page; subsequent list
reads do not steal focus.

After an action error, current process state is uncertain and previous cards are
withheld until the operator explicitly refreshes. The UI does not assume rollback,
infer the new state or automatically replay the mutation. A refreshed list can
show that a change took effect despite a failed action response. This is state
reconciliation, not an added confirmation/approval flow. Existing API-client auth
refresh behavior is unchanged; these checks do not certify backend idempotency.
Unmounted pages do not apply late action feedback to another page.

## Functional boundaries

No backend, schema, API generation, model, dependency, navigation or permission
change is included. Only the monitor's previously private presentation component
and a small local formatting helper accompany the two page changes. No real
plugin was loaded/reloaded/disabled, global stop changed, provider contacted or
production database accessed.

The v5 host/functionality audit must verify actual lifecycle/reload/failure
recovery, runtime permission enforcement and operator isolation. Manifest
permissions are declarations, not proof of granted authority or sandboxing.
Existing list helpers can normalize malformed envelopes to empty arrays before
the page sees them; frontend row validation cannot reconstruct that lost context.
No host functionality acceptance follows from synthetic fixtures or readable UI.

## Verification

- All 1,233 frontend tests across 186 files pass. Thirteen new tests plus the
  retained monitor truth case cover independent failures/retry, empty versus
  unknown/zero, full names/UTC, zone-less time rejection, sorting persistence,
  complete/incomplete samples, manifest details, action contracts, synchronous
  duplicate/cross-card guards, uncertain state, post-action retrieval failure,
  focused feedback and malformed/denied/empty lists.
- Production TypeScript/Vite build passes as part of browser setup.
- Six installed-Chrome smoke journeys pass: three populated workflows spanning
  both pages at 1440/1024/390px, independent failure/empty/denied states, bounded
  mutation/state reconciliation, and actual native 200% zoom across both pages.
  They exercise keyboard table scrolling/sample disclosure, manifest disclosure,
  sorting and keyboard action completion/error focus without page errors or
  unintended main/control overflow.
- API reference, surface inventory (87 families / 497 operations), production
  mock and retained source inventory guards pass. All 355 smoke tests across
  75 files are discoverable; broad browser execution remains CI's three shards.
- Local documentation-link, changed JSON and whitespace guards pass. Unrelated
  backend suites, broad browser execution and real host lifecycle acceptance were
  not performed.

Fixtures intercept every API/WebSocket request. Only the three explicitly
matched plugin mutation paths accept synthetic POSTs; other writes are rejected.
All monitor/manifest/zoom journeys assert zero writes. The action fixture models
a failed response after a state change and a successful action followed by a list
failure. These are controlled responses, not execution of trusted host Python.
The synthetic administrator token tests rendering only, not real authentication
or authorization. Chrome's optional installation prompt is suppressed. No browser/
dependency installation or CI timeout increase was needed. One browser job runs
at a time with application/test sources frozen during it.

## Captured states

These are synthetic captures at actual viewport/internal scroll positions. Long
numeric tables remain deliberately scrollable, not clipped by the page. A capture
does not show every record/column at once. Shell placeholders/disconnected transport
reflect interception rather than a live system check.

| State | Capture |
| --- | --- |
| Read-only measured monitor | [1440px](evidence/ops-monitor-1440.png), [1024px](evidence/ops-monitor-1024.png), [390px](evidence/ops-monitor-390.png) |
| Full tick-rate sample inspection | [1440px](evidence/ops-samples-1440.png), [1024px](evidence/ops-samples-1024.png), [390px](evidence/ops-samples-390.png) |
| Complete plugin manifest | [1440px](evidence/plugins-manifest-1440.png), [1024px](evidence/plugins-manifest-1024.png), [390px](evidence/plugins-manifest-390.png) |
| Failed monitor reads | [Capture](evidence/ops-failed.png) |
| Denied plugin discovery | [Capture](evidence/plugins-denied.png) |
| Native 200% Chrome zoom | [Monitor](evidence/ops-zoom.png), [Plugins](evidence/plugins-zoom.png) |
