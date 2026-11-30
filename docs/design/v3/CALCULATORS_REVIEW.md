# Standalone calculator workflows

Following merged #337, this v3 slice reviews the retained direct routes
`/equity/bond-analytics` and `/equity/option-greeks`. Dedicated coverage reaches
54 render entries; menu visibility and all API contracts remain unchanged.
Nine remaining F&O modules, 17 hidden compatibility entries, optional Mosaic
and broader maintainer acceptance remain. This is not release preparation.

## Readable manual calculations

Both pages lead with labelled manual assumptions and compact result panels.
Controls retain 44px targets, readable labels, keyboard form submission and narrow
reflow. Large empty result placeholders are replaced with brief initial guidance.
A completed run keeps its submitted assumptions separately from editable drafts.
Pending work suppresses duplicate submission; mode/type changes or leaving the
page invalidate late results. A failed rerun clears previous output, preserves
the draft and offers manual retry without exposing provider diagnostics.
Partial output distinguishes missing fields from supplied zero values; completely
unusable responses fail explicitly. These are model calculations, not live quotes.

Bond defaults, payment frequencies, percentage conversion, nullable price/yield
solve fields and the existing POST helper are preserved. The service currently
returns coupon rate as `current_yield`; the UI calls it a **coupon-rate proxy**.
Money values use the entered units, without invented currency conversion.
Settlement, day-count and accrued-interest inputs are outside this surface.

Option defaults, call/put selection and both POST contracts are preserved. The
current backend returns annual theta, and vega/rho per full 1.00 decimal-unit
change (100 percentage points); labels now reflect those scales. The former
per-day/per-percentage-point interpretation was incorrect. The model is European
Black-Scholes with manually entered rates, dividend yield and expiry in years;
no position quantity or contract multiplier is supplied.

IV has an independent form and captured result. Enter in the premium field
estimates IV rather than running Greeks. **Use estimated IV** explicitly fills
the volatility draft to two percentage decimals; it does not silently overwrite
the draft on completion or recalculate Greeks. Applying is disabled when the
current pricing inputs/premium differ from that estimate's submitted inputs.
Existing Greek results keep their own assumptions. This explicit review step
replaces the previous automatic volatility overwrite.

## Verification and boundaries

Fixtures use synthetic finite values; they establish UI contracts and state
behavior, not pricing accuracy or live provider availability. Focused coverage
checks exact payloads, percentage scaling, mode/type changes, late/unmounted
results, retained drafts, independent IV application, failures, missing/zero
values and invalid input. Browser journeys review 1440/1024/390px, keyboard
submission, a throttled run and actual 200% Chrome zoom.

No backend, schema, financial formula, dependency, permission, navigation or
persistence changes. The v5 model audit must independently verify fixed-coupon
fractional periods, yield-solver bounds/convergence, current yield, duration,
convexity and DV01; also Black-Scholes boundaries, expiry/rate assumptions,
IV convergence/no-arbitrage and currency/contract scaling. Correct labels do
not certify the retained calculations.

Twelve focused unit cases pass, as do all 1,046 frontend tests in 168 files.
The production build and eleven focused installed-Chrome journeys pass.
API-reference, surface inventory, production-mock and retained-source guards pass.
All 289 installed-Chrome smoke journeys pass. Backend/model sources are unchanged;
unrelated backend suites were not rerun. No live providers, production DB,
deployment or financial mutations were used. Host acceptance remains open.

Sixteen synthetic captures preserve actual viewport/internal scroll positions;
they do not claim every field fits on one screen. Native-zoom captures use CDP
with outerWidth/innerWidth approximately 2 and visualViewport.scale = 1.

| Workflow | Desktop / intermediate | Narrow / state |
|---|---|---|
| Bond price | [1440](evidence/calculator-bond-results-1440.png), [1024](evidence/calculator-bond-results-1024.png) | [390](evidence/calculator-bond-results-390.png), [pending](evidence/calculator-pending.png), [failed draft](evidence/calculator-failed.png) |
| Bond yield | [1440](evidence/calculator-bond-yield-mode-1440.png), [1024](evidence/calculator-bond-yield-mode-1024.png) | [390](evidence/calculator-bond-yield-mode-390.png), [native 200%](evidence/calculator-bond-zoom.png) |
| Greeks | [1440](evidence/calculator-option-greeks-1440.png), [1024](evidence/calculator-option-greeks-1024.png) | [390](evidence/calculator-option-greeks-390.png), [native 200%](evidence/calculator-option-zoom.png) |
| Reviewed IV | [1440](evidence/calculator-option-iv-1440.png), [1024](evidence/calculator-option-iv-1024.png) | [390](evidence/calculator-option-iv-390.png) |

## PR #338 CI follow-up

The host CI run found that a page-wide exact `0` assertion also matched the
terminal's unread-alert badge. Scope zero/missing assertions to Bond results,
and explicitly supply a zero notification count in the fixture. The failing
journey now asserts that the shell badge is present, so it exercises the actual
collision rather than relying on local timing. No product source change.

The serial CI browser step took 26.6 minutes after the earlier integrity work.
CI now runs three independent, single-worker browser shards alongside integrity,
preserving all 289 journeys. Discovery checks cover 104/93/92 unique tests with
no overlaps or omissions. `build-and-test` remains an aggregate required-check
name and fails on unsuccessful integrity or shard outcomes. Failed shards retain
traces/error context. This reduces serialization, not assertion coverage; actual
hosted duration and runner availability remain to be measured by CI.

Follow-up validation: all eleven calculator browser journeys pass with the explicit
zero-count fixture; the exact failing journey also passes three consecutive runs
with CI settings and a visible zero badge. Workflow YAML/aggregate structure and
all three shard discovery outputs are checked. Hosted sharded execution remains
for GitHub Actions; the unchanged application/unit/backend suites were not rerun.
