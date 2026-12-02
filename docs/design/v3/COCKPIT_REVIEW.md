# Cockpit frontend review

Cockpit now puts the focus chart and quote together before secondary information.
Readable source panels flow in wide columns without equal-row gaps and stack on
narrow screens. Full names, values and exact tables replace tiny labels, clipped
cards and inferred metrics. Workspace presets still determine which panels appear.

Coverage reaches **80 baseline render entries: 63 non-hidden + all 17 hidden**.
No hidden entry awaits a dedicated frontend review. Classifications remain
unchanged: Cockpit and the other compatibility routes are still hidden. Optional
Mosaic and broader maintainer/host acceptance remain; this is not release prep.

## Behavior and preserved workflow

- URL/store focus, Load Focus, holding/quick-focus buttons, US/India workspace
  controls, navigation shortcuts, all five presets and saved-view capture retain
  their roles. Full names wrap; controls have explicit labels and readable sizes.
  Secondary shortcuts and saved views share a disclosure instead of pushing the
  chart behind a large launch grid.
- The six-month daily chart has labelled axes, visible isolated observations and
  source-order exact records. Missing values stay gaps; dates come from returned
  timestamps rather than invented sessions. Daily sentiment has an optional plot
  and exact observations. Invalid/duplicate dates withhold misleading plots.
- Source failures clear previous data independently. Primary portfolio data is
  never replaced by a fabricated empty, complete USD portfolio. Account/role,
  market and focus changes key the view and discard older private/focus completions.
  Shared quote/history hooks retain their existing query contracts and polling.
- Primary-portfolio values use the reported accounting currency, including daily
  profit/loss. A USD focus quote cannot relabel EUR portfolio totals. Partial
  accounting withholds totals and exposure allocation; returned holding rows stay
  inspectable as reported base values. Unknown quote currency stays unknown.
- Number formatting accepts finite numbers, not `Number(null)`/empty-string zeros.
  Actual zero remains visible. Sentiment percentage-point fields are not rescaled
  based on magnitude: 0.5 means 0.5%, not 50%. Risk scopes remain separate and VaR/
  EWMA values retain native-unit labels where the response lacks unit metadata.
- Analyst recommendations use the actual recommendation_trends records; missing
  consensus/target fields do not produce inferred recommendations. Peers, source
  counts, events and holdings have readable exact tables and full names.
- Headline data stays scoped to the requested ticker. Empty/failed focus news does
  not inherit unrelated compatibility headlines. Dates/symbols are not assigned
  to events when missing. Only HTTP(S) article links are clickable.
- Exposure grouping retains sector/currency/factor/correlation choices. Complete
  non-negative primary holding values support base-currency sector/native-listing
  groupings; unknown native-currency metadata stays explicit. Profitable holdings
  are not fabricated factor exposures; absent factor/correlation fields remain
  unavailable. No new risk/provider endpoint is introduced.
- Model and Portfolio Lab leaderboard reads remain the existing GETs with limit 4,
  now with independent failure states instead of a helper that masked failure as
  empty results. Returned records are not labelled validated models or signals.
  The priority stack is explicitly a fixed navigation order, not a live ranking,
  inferred alert state or investment recommendation.
- Timeline uses the existing report adapter to expose failed-source metadata and
  the returned records. It does not claim broader coverage than news/alerts/events/
  earnings/insider/corporate actions. The compatibility aggregator has its own
  inspectable coverage panel and cannot substitute for owner-scoped sources.
- AI Portfolio Briefing stays on demand, using the existing collection helper.
  A symbol-set change resets its context. No model is assumed or automatically
  invoked. Saved-view capture preserves market/focus/preset/panel metadata.

## Functionality work remains separate

No backend, schema, dependency, API helper, permission, provider or AI/research
algorithm changes are included. No actual provider, model, job, order or production
database action was invoked. The route remains hidden; fixture rendering does not
establish product/provider support or release readiness.

v5 must verify the unwired compatibility aggregator, actual analyst/peer/risk
provider coverage, source unit conventions and market routing. Some existing
helpers omit market routing or normalize malformed envelopes into empty arrays.
The shared chart adapter can coerce missing numeric values before this page sees
them; the frontend cannot reconstruct source provenance from those zeros. Crypto's
shared quote hook can return an identity-only placeholder, so the page withholds
missing price rather than presenting it as live. Primary portfolio/risk analytics
retain their existing SPY reference and ownership contracts; verify multi-market
comparability and native-currency metadata on the host. A factor/correlation mode
needs valid data, not a UI proxy. Source adapters' degraded/sample metadata and
partial timelines still need functional acceptance. Wider technical-context/AI
integration remains deferred; this pass does not extend the briefing inputs.

## Validation

- All **1,331 frontend tests across 194 files** pass. Eight new Cockpit cases cover
  scope/currency, zero/missing and percentage semantics, unsafe links, independent
  read failures, partial accounting, timeline source gaps, exposure modes, presets,
  and old-focus/account response isolation.
- Production TypeScript/Vite build passes as part of browser setup.
- **Six installed-Chrome journeys** pass across 1440/1024/390px and native 200%
  zoom: populated panels, real price/sentiment SVG plots, exact tables, keyboard
  navigation/scroll, independent failures, partial accounting, focus/back routing,
  all five workspace presets and saved-view capture without saving.
- API reference (87 families / 497 operations), surface, production-mock and source
  inventory guards pass. All **408 smoke tests / 83 files** are discoverable;
  broad browser execution remains CI's unchanged three shards.
- Local documentation-link, changed JSON and whitespace guards pass. Unrelated
  backend suites, live models/providers and actual authorization were not exercised.

Every API/WebSocket is intercepted; all writes fail in the new browser fixture.
No AI generation or saved-view persistence is invoked. Sources/tests stayed frozen
during each browser run, with only one browser job at a time. No browser/dependency
installation or timeout increase was needed.

## Captured states

Synthetic captures show actual viewport/internal scroll positions. Long tables
scroll in their labelled regions; screenshots do not expose every column at once.
Disconnected shell transport is fixture state, not a live provider check.

| State | Capture |
| --- | --- |
| Focus chart and quote | [1440px](evidence/cockpit-focus-1440.png), [1024px](evidence/cockpit-focus-1024.png), [390px](evidence/cockpit-focus-390.png) |
| Primary portfolio accounting | [1440px](evidence/cockpit-portfolio-1440.png), [1024px](evidence/cockpit-portfolio-1024.png), [390px](evidence/cockpit-portfolio-390.png) |
| Full focus headlines and source scope | [1440px](evidence/cockpit-sources-1440.png), [1024px](evidence/cockpit-sources-1024.png), [390px](evidence/cockpit-sources-390.png) |
| Reported lab records | [1440px](evidence/cockpit-labs-1440.png), [1024px](evidence/cockpit-labs-1024.png), [390px](evidence/cockpit-labs-390.png) |
| Independent failures / partial accounting | [Capture](evidence/cockpit-failed.png) |
| Quant preset | [Capture](evidence/cockpit-preset-quant.png) |
| Saved-view capture dialog | [Capture](evidence/cockpit-saved-view.png) |
| Native 200% Chrome zoom | [Focus](evidence/cockpit-zoom.png), [Portfolio](evidence/cockpit-portfolio-zoom.png) |
