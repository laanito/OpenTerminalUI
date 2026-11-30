# F&O entry and option-chain review

Following merged #338, this v3 slice reviews `/fno` and its shared shell.
Dedicated coverage reaches 55 render entries. Eight other F&O modules, 17 hidden
compatibility entries, optional Mosaic and broader maintainer acceptance remain;
there is no release preparation. Previously reviewed F&O About is regression
checked, but other modules are not claimed reviewed merely because their shell
changed. Provider/model repair stays on v5.

## Contract-first entry

Module navigation is available at every breakpoint (disclosed on mobile),
including the already retained Heatmap route. Links preserve the current symbol. Duplicate module lists
are removed from the optional right rail. Symbol/expiry labels and controls use
readable type and 44px targets. Mobile contract controls are disclosed behind a
summary that retains the active symbol/expiry; desktop controls remain visible. NSE index shortcuts are disclosed instead of
occupying a permanent second toolbar. Existing symbol defaults, URL aliases,
local storage and routing-country behavior remain. Initial URL scope is applied
before the first expiry request rather than fetching the default symbol first;
this is not a new global instrument classifier.

Expiry selection belongs to its symbol. Pending/failed/empty expiry reads have
separate states, with explicit retry. A symbol change cannot send its previous
symbol's selected expiry. Chain/summary reads wait for a listed expiry; a failed
expiry refresh hides the prior chain until scope can be confirmed. Normal expiry
polling remains at 60 seconds. The old “Live cache” label is removed: a retrieval
or refresh interval does not establish live provider coverage.

## Readable chain inspection

The chain leads with full call/put column names, exact returned numbers,
fractional strikes and a text ATM marker. The wide table scrolls inside a named,
keyboard-focusable region; its numeric matrix deliberately remains tabular.
Real sorting buttons expose `aria-sort`; prices/open interest lead, while
OI change/volume/IV activity columns and Greeks are separately disclosed.
Optional Greek columns have explicit side labels. Unknown fields/legs remain “Not supplied”; supplied numeric zero stays
zero. No Indian compact notation or display-FX conversion is applied.

Price/strike units follow returned market metadata: US → USD, NSE → INR;
otherwise they say native units. This removes the old hardwired INR formatter,
including from the shared Launchpad chain. It does not infer a currency from the
symbol/global country selector or add FX/provider contracts. The symbol/expiry
and returned timestamp remain visible, with no claim of execution freshness.

Range options preserve 10/15/20 and the existing 100 backend request. The former
“All” label is now “Up to 100 strikes each side.” With no returned ATM match,
the UI does not silently use row zero as a center. Contract summary and the
open-interest plot are disclosed below the primary table. Summary retrieval can
fail independently while the chain remains inspectable. Exact OI values remain
in the table; missing observations create plot gaps rather than invented zeros.

Failed chain refreshes clear the previous chain. Mismatched symbol/expiry or
unreadable payloads are withheld. A degraded fallback is unavailable rather than
presented as a quote; explicitly stale cached chains retain a visible qualifier.
Raw provider diagnostics are not displayed. These checks cannot detect upstream
normalization that already replaced missing fields with zero.

## Browser strategy draft and shared boundaries

Selecting a premium opens an explicit leg review. Add retains the existing
`fno_strategy_pending_legs` side/strike/price payload and `fno:add-leg` event;
it places no order and adds no backend mutation. Storage failure keeps the
selection and preserves corrupt existing data for recovery. Success confirms
once and dismisses the selection. Contract/row changes clear it, avoiding a late
selection from another displayed scope. The UI directs users to review symbol
and expiry in Strategy because the legacy payload does not include them.

Launchpad passes its current contract key/returned market into the shared table;
its existing panel/expiry/API workflow remains otherwise unchanged. Other F&O
pages keep their own implementations and are not silently certified by this PR.
No backend, schema, financial formula, dependency or permission changes.

## v5 follow-up

Verify configured F&O coverage and provenance independently, including India-first
presets/defaults and market/routing classification. The fetcher normalizes absent
legs/fields to zero in some paths; UI missing-value distinctions cannot recover
that lost provenance. Summary metrics may have default zeros too. The chain
Greek engine uses a fixed 7.1% risk-free input, an optional Mibian dependency and
zero-on-failure behavior, with its own time/unit conventions. Do not apply the
standalone calculator's conventions to it without verification. Audit IV history,
rank/percentile, OI/volume units, max pain, expiry/ATM selection and fallback paths.
The pending strategy-leg handoff needs symbol/expiry/market identity, scoping,
validation and integration review; its legacy schema remains unchanged here.

## Verification

Sixteen focused unit cases plus the existing 250-strike render-budget case pass.
Five new browser journeys cover 1440/1024/390px, keyboard sorting, exact/zero values,
explicit strategy draft writes, symbol/expiry switching, independent errors,
unavailable/empty states and actual 200% browser zoom. Related Launchpad/About
journeys are included in regression checks. Fixtures are synthetic; no provider,
production DB, real trading or portfolio mutation is exercised.

All 1,062 frontend tests in 169 files pass; after the last layout refinement,
the seventeen affected unit/performance cases pass again. The production build,
API-reference, surface inventory, production-mock, retained-source and whitespace
guards pass. All 294 installed-Chrome smoke journeys pass on the final source,
including the related Launchpad/About flows. Backend/model
sources are unchanged; unrelated backend suites were not rerun. Host acceptance
stays open, and existing user-owned workspace changes remain untouched.

Eleven synthetic captures preserve real viewport/internal scroll positions.
Native zoom checks outerWidth/innerWidth approximately 2 with visualViewport.scale
of 1; CDP captures avoid CSS-sized clipping. They do not claim that all table
columns or all controls fit in one viewport.

| Workflow | Desktop / intermediate | Narrow / state |
|---|---|---|
| Chain and routing | [1440](evidence/fno-chain-1440.png), [1024](evidence/fno-chain-1024.png), [NSE native units](evidence/fno-nse.png) | [390](evidence/fno-chain-390.png), [native 200%](evidence/fno-zoom.png) |
| Summary | [1440](evidence/fno-summary-1440.png), [1024](evidence/fno-summary-1024.png) | [390](evidence/fno-summary-390.png) |
| Plot / availability | [OI distribution](evidence/fno-open-interest-1440.png) | [Failed refresh](evidence/fno-failed.png), [provider unavailable](evidence/fno-unavailable.png) |
