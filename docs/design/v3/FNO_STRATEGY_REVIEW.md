# Strategy Builder frontend review

Following merged #345, this v3 slice reviews `/fno/strategy`. Dedicated coverage
reaches 62 render entries. Flow, 17 hidden compatibility entries, optional Mosaic
and broader maintainer acceptance remain. No release preparation or provider/
financial-model repair is included.

## Review the draft, then calculate

Readable leg cards replace the fixed-width sidebar of unlabelled controls.
Each call/put/action, fractional strike, per-unit premium, whole lots and units
per lot has a persistent label. Expiry and model quantity assumptions remain
visible. The legacy 50-unit default is retained but explicitly identified and
editable; it is not presented as a verified market-specific contract multiplier.
Blank inputs remain blank; negative premiums, nonpositive strikes and fractional/
unsafe lots or lot sizes cannot be submitted. Supplied zero premium is valid.
Strike/type edits do not silently reprice a premium from a different contract.

Payoff calculation is now an explicit action instead of an automatic POST on
every keystroke. The existing successful payload/endpoint and backend formulas
remain. A run captures ordered submitted legs, draft symbol/expiry, native unit
assumption and the chain timestamp when the draft began. The payoff endpoint
itself accepts no symbol/market identity; these scope labels are captured client
context, not new backend provenance. Editing a leg, removing/adding legs or
changing workspace scope clears the displayed result. In-flight results cannot
overwrite newer edits, selected presets or another scope. No automatic retry
adds another calculation; a failed run keeps the editable draft.

Draft scope is retained separately from workspace scope. Switching symbol/expiry
or a failed expiry refresh does not discard the draft or silently reinterpret it;
calculations remain disabled until the user switches back or explicitly clears
it for the new scope. Loading a preset explicitly replaces the draft and still
requires review and a separate calculation. Preset list/loading/failure and chain
reads have independent states. Long preset names remain inspectable; the old
first-eight shortcuts no longer duplicate/crowd the setup.

## Queued option legs need a scope review

The existing `fno_strategy_pending_legs` schema and `fno:add-leg` event remain.
The payload has no symbol, expiry or market identity, so opening Strategy no
longer silently consumes it. A disclosed queue review lists every leg and its
unknown original scope. Import explicitly assigns the current workspace scope
and editable legacy quantity defaults. The raw queue is rechecked immediately
before consumption; changed/corrupt/unavailable storage is preserved and no
partial or duplicate import is appended. Storage is removed only after validation
and immediately before the synchronous append. Other-tab/storage events refresh
the queue view without implicitly importing. Saved server strategies are not
introduced; the editable draft remains browser-session state.

## Captured results and honest units

Results lead with full native numbers, missing-versus-zero distinctions, the
returned service name, signed net premium, qualified sampled profit/loss bounds,
reward/risk ratio and returned breakeven spots. INR/display-currency formatting
is removed. Draft quote units follow the matching chain's market metadata when
available, otherwise native units; no FX conversion or verified multiplier is
implied. A subsequent chain refresh does not reprice or relabel a captured run.

A real-height, linear payoff plot shows all returned samples. Empty samples get
an explicit no-curve message. Exact samples and ordered submitted legs remain in
a bounded keyboard-scrollable disclosure. Malformed samples or returned legs
that differ from the submitted inputs withhold the response. Missing summary
metrics are not filled with zeros or an inferred “Custom” model classification.
Preset failures keep the existing draft; failed payoff retries keep no previous
curve. Raw provider diagnostics are not exposed.

## Boundaries and v5 findings

No backend, schema, provider, dependency, permission or execution-authority change.
No broker calls/orders or production data access. The existing chain range 25,
query identities, default stale/poll intervals and valid API bodies remain;
reads wait for listed expiry and validate scope/degraded availability. Manual
hypothetical inputs remain possible when chain quotes are unavailable. This is
not new US/EU provider coverage or certification of the model.

The retained backend builds presets with a fixed lot size of 50 and can convert
unavailable premiums to zero. Its default grid is roughly ±10% around mean
strike with a minimum 10-unit step; values are rounded, breakevens sampled/
interpolated and finite extrema are grid bounds. Unlimited labels derive from
net call quantity. Audit tails (including puts at spot zero), multiplier/currency
units, name detection, rounding, grid completeness, breakevens and the reward/risk
convention in v5. It treats all legs at one hypothetical expiry, without calendar-
spread time value, execution costs or broker margin validation. The approximate
margin field remains undisplayed; no new model claim is made. The legacy queued
handoff still needs attributable symbol/expiry/market identity and integration
verification in v5, beyond this explicit frontend review.

## Verification

Nineteen focused UI/adapter/draft tests cover decimal/blank/zero fields, multiplier
edits, explicit payloads, native units, captured results, scope/expiry changes,
failed/late runs, missing/malformed/mismatched responses, presets and late preset
responses, reviewed queue imports and corrupt/changed/failing storage. Five new
browser journeys cover populated desktop/intermediate/narrow layouts, keyboard
calculation/table inspection, exact samples, queue review, failed/retried drafts,
scope switching and genuine 200% Chrome zoom. Adjacent Futures and option-chain
journeys run alongside. Fixtures are synthetic and do not establish live provider
coverage or payoff-model accuracy.

All 1,147 frontend tests in 178 files, production build and fifteen affected/
adjacent installed-Chrome journeys pass (Strategy five, Futures five, chain five).
The final native-zoom capture framing also passes separately in CI mode; actual
zoom and bounds assertions remain. API-reference, surface inventory, production-
mock, retained-source, local Markdown-link/JSON and whitespace guards pass. Full
browser discovery is 319 journeys / 68 files; broad execution remains in the
unchanged three-shard CI gate, not rerun locally for this slice. No backend source
changed; unrelated backend suites were not rerun. User-owned dirt is preserved.

Ten synthetic captures retain actual viewport and internal scroll positions.
Native zoom measures outerWidth/innerWidth approximately 2 and visualViewport.scale
of 1; CDP captures avoid CSS-sized clipping. Not every field/row fits at once;
scroll the workspace and the bounded exact-sample region to inspect the rest.

| Workflow | Desktop / intermediate | Narrow / state |
|---|---|---|
| Reviewed leg draft | [1440](evidence/fno-strategy-draft-1440.png), [1024](evidence/fno-strategy-draft-1024.png) | [390](evidence/fno-strategy-draft-390.png) |
| Captured payoff | [1440](evidence/fno-strategy-payoff-1440.png), [1024](evidence/fno-strategy-payoff-1024.png) | [390](evidence/fno-strategy-payoff-390.png), [native 200%](evidence/fno-strategy-zoom.png) |
| Review and recovery | [Queued leg review](evidence/fno-strategy-queued.png) | [Failed calculation](evidence/fno-strategy-failed.png), [scope change](evidence/fno-strategy-scope.png) |
