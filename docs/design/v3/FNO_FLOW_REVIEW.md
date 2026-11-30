# Options Flow frontend review

Following merged #346, this v3 slice reviews `/fno/flow`. Dedicated work reaches
63 render entries, including every retained F&O entry page. The 17 hidden
compatibility entries, optional Mosaic and broader maintainer acceptance remain.
This does not certify F&O provider/model functionality or prepare a release.

## Derived activity, explicit scope

The existing service derives activity from option-chain snapshots; it is not an
execution tape. The page now says so prominently. Service timestamps are not
trade times, and call/put service labels are not evidence of buyer/seller intent.
The old “Live every 60s” copy, dollar/Indian compact formatting, inferred bearish
styling, capped heat bars and new-record pulse are removed. A new identifier or
retrieval is not proof of a new trade. Exact native numbers, missing fields,
zero values and full returned classifications remain readable without conversion.

The activity source retains its independent blank-symbol/default basket,
100,000 minimum and 100-record request limit. Workspace symbol/expiry never
filtered it, so their independence is now explicit. Symbol/minimum are labelled
editable drafts with an Apply action; blank minimum is not zero, invalid inputs
cannot replace the applied scope, and refresh does not submit unapplied drafts.
Side, expiry and sorting remain local operations over returned rows. They do
not trigger a new scan or alter the independent summary. Visible/readable/source
counts are distinguished; the source count is not inferred as zero. Expiries
missing from a new response retain an explicit not-returned selection rather
than silently switching to all.

All readable matching records remain in a bounded focusable table. Full symbols,
UTC dates, native strikes/premiums, volume/OI changes, IV, heat/volume scores and
service labels are available without an arbitrary client row cap. Numeric zero
sorts ahead of missing values; invalid times remain missing. Unreadable identity
rows are disclosed rather than crashing the table. Explicit-symbol mismatches
withhold the tape. A failed cached read hides prior records and selected context;
late responses remain bound to their own applied query.

## Record inspection and independent summary

Each row has a real Inspect button with expanded state. Keyboard activation
focuses a full-width context section outside the wide numeric table, with
readable spot/ATM/PCR, volume proxy and call/put observations. Close returns focus
to the originating button. Filtering or changed response data invalidates an
old selection. Context is attached returned evidence, not a fresh quote. The
existing full-chain link changes symbol focus; it explicitly does not guarantee
that the target uses this record's expiry or recreates the observation.

The basket summary is disclosed below the primary records with its own period
selector and refresh/failure states. Tape and workspace filters do not affect
its default service basket. The 1-day choice is labelled service aggregation;
the 5-day choice is labelled **modeled projection** because the implementation
repeats weighted current activity into earlier dates. The immediate explanatory
copy makes clear that this is not observed history.

Summary numbers preserve zero versus missing and do not infer a sentiment split
or first “most active” market-wide winner. A real-height, non-stacked plot shows
available model bins with gaps for missing series values. Exact model dates,
values and every readable returned ranked symbol remain in bounded disclosures.
Empty or nonnumeric series do not draw a placeholder curve. Bad timestamp bins
are disclosed/omitted, and malformed envelopes/collection shapes fail explicitly.
Tape and summary can fail/retry independently without retaining misleading prior
rows/totals/plots. Raw provider diagnostics remain hidden.

## v5 provider/model findings

No backend, schema, provider, financial formula, dependency or permission change;
no orders, production writes or live-provider checks. Existing successful API
bodies and query identities/stale/poll intervals remain. The frontend adapters
reject malformed envelopes instead of turning them into fake empty/zero results.

The service defaults to eight Indian symbols, selects the first listed expiry
and uses a 24-strike chain range. Despite its 20-day-average docstring, its
baseline is a current-chain/OI proxy. Premium is volume × last price × 100,
without verified contract multiplier or per-row currency/exchange provenance.
Heat is a bounded composite, and call/put alone drives bullish/bearish labels.
Times add row-dependent offsets to a chain timestamp, with invalid/missing time
falling back to now. The 5-day summary copies current rows into earlier weighted
date bins and inflates modeled counts/totals; it is not durable trade history.
Chain degraded provenance is dropped, and missing values can already be zeros.

v5 must verify actual provider/universe/contract capabilities, volume/OI units,
multiplier/currency semantics, baselines, classification and freshness; replace
invented event times and repeated history with attributable observations before
claiming a trade tape or repeatable historical flow. Preserve intentional NSE
support while establishing explicit US/EU availability. The v3 presentation makes
these limits visible and does not treat them as model acceptance.

## Verification

Seventeen focused UI/adapter cases cover explicit/default scope, drafts/zero/
blank minimum, refresh versus Apply, local filters/sorting, exact full values,
keyboard context/focus restoration, independent failed cached reads, malformed/
mismatched/partial payloads, missing scores/dates and late applied-scope results.
The old non-gated Flow journey is rewritten as five deterministic smoke journeys
covering 1440/1024/390px, inspection, explicit scope, modeled periods/exact bins,
independent failures and real 200% Chrome zoom. Adjacent Strategy journeys run
alongside. Fixtures verify frontend behavior, not provider/model accuracy.

All 1,164 frontend tests / 180 files, production build and ten affected/adjacent
installed-Chrome journeys pass (Flow five, Strategy five). After final table-action
wrapping refinement, all seventeen affected unit/adapter cases pass again,
alongside five Flow journeys with CI settings. API-reference, surface inventory, production-mock,
retained-source, local Markdown-link/JSON and whitespace guards pass. Full smoke
discovery is 324 journeys / 69 files; broad execution stays in the unchanged
three-shard CI gate, not rerun locally for this slice. No backend source changed;
unrelated backend suites were not rerun. User-owned dirt is preserved.

The first browser pass caught a plot assertion matching both the chart and its
legend SVGs. It now targets the actual chart application; no timeout/assertion
relaxation or journey removal. Visual review also caught the Inspect action
wrapping inside the wide table; its label stays on one line and browser checks
retain a height bound. Ten captures preserve actual viewport/internal scroll
positions. Native zoom asserts outerWidth/innerWidth approximately 2 and
visualViewport.scale of 1, with CDP capture to avoid CSS-sized clipping. Not all
rows/fields fit at once; the numeric tables scroll independently.

| Workflow | Desktop / intermediate | Narrow / state |
|---|---|---|
| Returned activity | [1440](evidence/fno-flow-records-1440.png), [1024](evidence/fno-flow-records-1024.png) | [390](evidence/fno-flow-records-390.png) |
| Keyboard context | [1440](evidence/fno-flow-context-1440.png) | [390](evidence/fno-flow-context-390.png), [native 200%](evidence/fno-flow-zoom.png) |
| Independent modeled summary | [1440](evidence/fno-flow-summary-1440.png), [1024](evidence/fno-flow-summary-1024.png) | [390](evidence/fno-flow-summary-390.png), [failed activity read](evidence/fno-flow-failed.png) |
