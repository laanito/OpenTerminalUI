# F&O Greeks and open-interest review

Following merged #339, this v3 slice reviews `/fno/greeks` and `/fno/oi`.
Dedicated coverage reaches 57 render entries. Six other F&O modules, 17 hidden
compatibility entries, optional Mosaic and broader maintainer acceptance remain.
There is no release preparation. No backend, schema, API permission, dependency
or financial-model change; provider/model repair stays on v5.

## Read observations first

Greeks leads with full, readable labels and unabbreviated returned values by
fractional native strike. A labelled calls/puts selector changes the inspected
side without another provider request. A named, keyboard-focusable scroll region
contains the numeric matrix. Color indicates sign only, not a cross-metric
magnitude or invented normalized score. Missing legs/metrics are not rendered
as zero; supplied numeric zero remains zero.

The secondary exposure plots and exact proxy table are disclosed. Existing
formulas remain delta × OI × spot × 0.01 and gamma × OI × spot² × 0.01. Labels
explicitly say proxies: they omit contract multipliers and dealer positioning,
and are not currency-valued portfolio risk. Missing/nonfinite inputs produce
missing results/plot gaps; arithmetic overflow is withheld. Bar-chart axes include
zero so negative proxies do not start from a cropped negative baseline. Bars
render without geometry animation, avoiding transient intermediate values. The current chain
engine's returned conventions are not replaced with the separate standalone
calculator's annual/full-decimal-unit conventions.

Open Interest leads with returned max-pain/support/resistance levels and full
call/put pattern names. Fractional strikes and long labels remain available.
Empty level arrays, missing fields and supplied zeros remain distinct. Exact
buildup OI/price changes are disclosed in a separate bounded table, without
inventing an observation interval. The independently retrieved OI distribution
has readable plots and exact call/put observations; absent legs produce gaps.

Both pages wait for a listed expiry and retain existing query keys, helpers,
30-second stale time and 60-second polling. Greek range remains 30; OI analysis
and its separate chain request remain 25. Refresh controls have independent
pending/error states; automatic error retries are disabled for these reads.
Failed cached reads hide their previous output. Symbol/expiry mismatches and
unreadable collection payloads are withheld. Call/put choice survives a failed
Greek refresh. Scope changes cannot display a previous request's late result.

An analysis failure leaves a successful distribution inspectable, and the
reverse also holds. Distribution fallback markers are withheld; explicit stale
cache is labelled. No response is called live merely because it was fetched.
Coverage details state which timestamp/model metadata is absent. No raw provider
diagnostics are shown. The shared F&O shell and other module implementations
are unchanged in this slice.

## Model/provider limits for v5

The Greek route projects its source chain into a smaller payload, dropping
provider timestamp/market/degraded metadata. The OI analysis route also omits
that provenance and catches exceptions into zero/empty responses. A frontend
cannot reliably distinguish those from legitimate zeros. These upstream gaps,
missing-to-zero normalization, chain Greek units/rate/Mibian failure behavior,
OI/volume units, max-pain/support/resistance and buildup models need independent
verification. Do not infer functional or live-provider acceptance from this UI
review. This does not expand v3 into model/provider repair.

## Verification

Sixteen added unit cases check requests, full values, side switching, proxy
arithmetic/missing inputs, failed cached reads, scope/late responses, empty
results, independent OI errors/refreshes and degraded/stale distributions.
Five new browser journeys combine both pages at 1440/1024/390px, pending scope
changes, partial failures/empty/unavailable responses and native 200% zoom.
The existing chain journeys run alongside them as the adjacent regression set.
Fixtures are synthetic; no live providers, private corpus, production DB,
deployment or financial writes are exercised.

All 1,078 frontend tests in 170 files pass. After the last visual refinements,
the sixteen affected unit cases pass again. Production build, API-reference,
surface inventory, production-mock and retained-source guards pass. All ten affected/adjacent Chrome browser journeys pass on the final source. Backend/model sources are
unchanged; unrelated backend suites were not rerun. The existing complete
browser gate is discovered as 299 journeys and remains in CI's three shards;
only the ten affected/adjacent journeys run locally for this isolated slice.
Host acceptance stays open; user-owned workspace changes remain untouched.

Synthetic captures retain actual viewport/internal scroll positions. Native
zoom checks outerWidth/innerWidth approximately 2 and visualViewport.scale = 1,
with CDP screenshots; they do not claim all matrix columns fit at once.

| Workflow | Desktop / intermediate | Narrow / state |
|---|---|---|
| Greek observations | [1440](evidence/fno-greeks-observations-1440.png), [1024](evidence/fno-greeks-observations-1024.png) | [390](evidence/fno-greeks-observations-390.png), [native 200%](evidence/fno-greeks-zoom.png) |
| OI buildup | [1440](evidence/fno-oi-buildup-1440.png), [1024](evidence/fno-oi-buildup-1024.png) | [390](evidence/fno-oi-buildup-390.png), [native 200%](evidence/fno-oi-zoom.png) |
| Secondary plots / failure | [Exposure proxies](evidence/fno-greeks-proxies-1440.png), [OI distribution](evidence/fno-oi-distribution-1440.png) | [Failed Greek refresh](evidence/fno-analytics-failed.png) |
