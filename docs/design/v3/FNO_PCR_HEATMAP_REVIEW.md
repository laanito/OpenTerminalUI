# F&O PCR and provider-basket review

Following merged #340, this v3 slice reviews `/fno/pcr` and `/fno/heatmap`.
Dedicated coverage reaches 59 render entries. Futures, Strategy, Flow and Expiry
remain, alongside 17 hidden compatibility entries, optional Mosaic and broader
maintainer acceptance. No release preparation. No backend, schema, dependency,
permission or financial-model changes; provider/model repair stays on v5.

## Separate ratio reads

PCR now has three separately refreshed/pending/failed surfaces: current contract,
symbol-wide requested 30-day history, and contract-specific strike ratios. The
current/strike reads wait for a listed expiry; history remains available without
one and explicitly states that expiry does not filter it. Existing query keys,
request parameters, stale times, polling intervals and focus policy are retained.
Automatic error retries are disabled, with explicit manual retry controls.

Current values retain numeric precision and supplied zero. Missing ratios or
service labels are not replaced with zero or “Neutral.” The decorative capped
gauge and its implicit sentiment bands are removed: ratios above two remain
readable rather than saturating a visual scale. The returned service label and
timestamp stay visible, without a live-data claim or frontend reinterpretation.

History reports actual dated coverage, not an assumed 30 observations. Exact
snapshots remain inspectable with a single date; a trend needs two dated numeric
observations. Line segments are linear, missing metrics leave gaps, and no
bullish/bearish reference thresholds are invented. Unreadable dates are excluded
with a visible notice rather than assigned a replacement date. Both ratio series
and returned labels remain in the bounded exact table.

The strike matrix retains every readable returned row, including fractional
strikes and supplied zero, rather than thinning the plot/table after fifty rows.
The secondary plot and raw call/put OI/volume counts are disclosed. Failed cached
reads hide their previous output without erasing other successful panels. Current
contract identity is checked. Frontend history/strike adapters now reject invalid
collection envelopes or mismatched symbol/expiry metadata before returning the
same array shape to consumers. Valid request/response contracts are unchanged;
the current helper's type now retains its already returned identity/timestamp.

## Readable basket cards

Heatmap shows its returned provider basket explicitly: the workspace symbol and
expiry do not filter these global endpoints. Equal-size links preserve complete
symbol labels, values and field names at every breakpoint. All returned readable
symbols remain available; no fixed-height approximation clips small tiles.
Open-interest totals require both call/put values, with no zero substituted for
a missing side. Actual zero is preserved. Card area encodes no implied weight.

OI cards stay neutral. PCR and IV retain their legacy display thresholds with
explicit textual bands; they are not recast as trade signals. IV rank uses its
returned 0–100 scale, and ATM IV its returned percent value. Card links support
keyboard activation and open the existing symbol-scoped chain route.

The old “Volume” mode actually displayed OI. The retained choice now gives an
availability notice: volume is not supplied and OI is not substituted. No new
feed or volume calculation is added. Only the active measure's source fetches/
polls: OI/PCR share the existing OI query, IV loads on demand, and Volume triggers
neither. Failed cached baskets hide prior cards and retain measure selection for
manual retry. Genuine empty lists and malformed payloads/rows are distinguished.

## v5 provenance/model follow-up

The basket endpoints supply no per-row provider timestamp, expiry or degraded
marker and can turn provider failures into zero-valued rows. The PCR service can
return a latest snapshot or neutral zero fallback after exceptions; current
snapshots with no matching expiry are withheld here. Zero denominators become
zero ratios upstream. History has no expiry identity and its GET can seed/store
snapshots; fallback branches can attach today's date to latest/zero values.
Audit provenance, dates, GET side effects, storage/retention and availability
before certifying repeatability or live coverage. Frontend formatting cannot
recover these lost distinctions. Verify basket selection, IV rank/history and
PCR signal/denominator conventions independently. A real volume source remains
v5 functionality work, not part of this v3 presentation correction.

## Maintainer follow-up after #341

#341 is merged. PCR’s US/EU provider migration remains incomplete; the maintainer
identified it separately from this frontend work. The
[v5 rebuild plan](../v5/PCR_US_EU_REBUILD.md) records the existing US adapter,
non-US-to-NSE routing, the unsupported FMP assumption and a provider-validation
shortlist. This UI pass does not establish working US/EU data coverage.

## Verification

Sixteen added UI cases and four adapter cases cover request scopes, precision,
missing/zero, ratios above two, independent failures/refreshes, all strike/basket
rows, one-date history, invalid dates, scope-envelope validation, lazy IV reads
and unavailable volume. Five new browser journeys combine both pages at
1440/1024/390, native 200% zoom, scope/late responses, partial failure/empty states
and keyboard chain navigation. Adjacent Greeks/OI journeys run alongside them.
Fixtures are synthetic; no live providers, production DB, deployment, real
snapshot storage or financial writes are exercised. Host acceptance stays open.

All 1,098 frontend tests in 172 files, production build and ten affected/adjacent
installed-Chrome journeys pass. API-reference, surface inventory, production-mock,
retained-source, Markdown-link/JSON and whitespace guards pass. Full browser
discovery is 304 tests; the existing three-shard CI gate remains responsible for
the broad suite, which was not rerun locally for this isolated slice. Backend
source is unchanged; unrelated backend suites were not rerun. Existing user-owned
workspace changes are untouched.

Eleven synthetic captures preserve actual viewport/internal scroll positions.
Native zoom checks outerWidth/innerWidth approximately 2 and visualViewport.scale
of 1, with CDP screenshots. They do not imply all rows fit into one viewport.

| Workflow | Desktop / intermediate | Narrow / state |
|---|---|---|
| Current PCR | [1440](evidence/fno-pcr-current-1440.png), [1024](evidence/fno-pcr-current-1024.png) | [390](evidence/fno-pcr-current-390.png), [native 200%](evidence/fno-pcr-zoom.png) |
| History | [Chart and snapshots](evidence/fno-pcr-history-1440.png) | One-date coverage is checked without fabricating a trend. |
| OI basket | [1440](evidence/fno-heatmap-oi-1440.png), [1024](evidence/fno-heatmap-oi-1024.png) | [390](evidence/fno-heatmap-oi-390.png), [native 200%](evidence/fno-heatmap-zoom.png) |
| IV / failure | [IV and zero rank](evidence/fno-heatmap-iv-1440.png) | [Failed refresh](evidence/fno-heatmap-failed.png) |
