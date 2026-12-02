# v3 frontend acceptance review

Local cross-surface review completed on **2026-12-02**, against merged #362
(`6fc8efe`). All 80 baseline render entries (63 non-hidden + 17 hidden), plus the
optional default-off Mosaic branch, have dedicated presentation reviews. The
maintainer confirmed the individual slices, most recently Mosaic, working.

This local report merged as #363; release preparation merged as #364.
**v3.0.0 was published on 2026-12-02** after all final candidate checks passed.
See the [released notes](../../releases/v3.0.0.md) and
[release ledger](../../wiki/Releasing.md#v300-verification-ledger-released).
The annotated tag points to `59ab9f7fdaaf459561db51159e02dcf2c4cbc43f`.
No deployment or production DB operation was performed by the coding agent.

The check descriptions and criteria table below preserve what was known at the
local review, before its PR and final release gates completed. This supersedes
neither the historical [Portfolio pilot report](ACCEPTANCE.md) nor the individual
page reviews. No v3 release gate remains; provider/functionality limits remain
explicit for later work.

## What was checked now

Thirty existing deterministic Chrome journeys pass with one worker, no retries
and no new test cases. The production frontend builds with Mosaic disabled.
Application source and tests stayed unchanged during this documentation slice.

| Existing browser suite | Passing journeys | Scope |
| --- | ---: | --- |
| responsive-shell | 6 | 1920/1440/1024/390/320/720px, Menu/GO, compact controls, theme, context rail and status |
| portfolio-acceptance | 4 | 1440/1024/390px, long content, original-lot keyboard inspection, CSV, themes/contrast and actual 200% zoom |
| portfolio-consolidated-workflow | 8 | Desktop/mobile consolidated scope, reviewed operations, non-cash openings, uncertain retry and incomplete currency/results |
| portfolio-opening-evidence | 2 | Unknown basis, independent entry valuation and same-repair retry |
| research-editing-shell | 2 | Notes/Journal save/cancel and keyboard scope through Menu/GO |
| brain-technical | 2 | Opt-in technical scope, saved inspection and reviewed promotion |
| crypto-stock-detail | 2 | Crypto quote/Deep lifecycle and real-chart hourly OHLCV inspection |
| saved-comparison-briefings | 4 | Saved review, citations, deletion and frozen rerun versus fresh linked refresh |

Browser HTTP APIs use the existing fixture responses; writes, model results
and job responses are synthetic. Portfolio acceptance blocks WebSockets and
crypto intercepts its internal quote socket; other shell transport can remain
disconnected. This does not certify external
providers, real model quality, server authorization or a deployed host matrix.
The optional Mosaic branch's six flagged browser journeys and 12 captures were
verified separately in merged #362; its CI check runs once after normal shard 3.

Seventy-one selected backend tests pass for Portfolio accounting/routes, reviewed
operations, unknown-basis/operation metadata migrations and mutual-fund ownership/
owner migration. The standalone selection initially lacked its shared database
tables. It was rerun after importing the test isolation guard and initializing a
new private temporary SQLite database before running those seven files. No
production URL was used or test guard bypassed. Migration tests also compile
PostgreSQL DDL; that is not native PostgreSQL execution.

API reference (87 families / 497 operations), surface, production-mock and source
inventory guards pass. Normal smoke discovery remains 408 tests / 83 files;
full browser execution stays in the three CI shards. The 1,341 frontend tests /
195 files passed on the unchanged application baseline in #362; they were not
repeated for prose/image changes. Local Python is 3.12; CI retains Python 3.11.
Native PostgreSQL contracts and a fresh Docker stack remain the existing guarded
CI lanes. No host checks or CI monitoring were performed here.

## Scope criteria and remaining decision

The numbers refer to [the agreed scope gate](SCOPE.md#concrete-release-acceptance).

| Criteria | Evidence and limits |
| --- | --- |
| 1, 11, 12 — reachable responsive controls, long content, keyboard and accessibility | Current shell/Portfolio journeys and every dedicated page review cover populated hierarchy and narrow/zoom inspection. Current native zoom measures 1440 outer / 720 CSS pixels with visual scale 1. Portfolio samples 720 text elements per theme at each standard width; minimum Noir contrast is 5.01:1, Light Desk 5.38:1. Classic Bloomberg and reduced motion are asserted too. These sampled checks are not a full screen-reader/accessibility certification of every page/custom colour. |
| 2–4 — explicit account scope, consolidation, ownership and accounting | Current consolidated/acceptance browser journeys plus SQLite accounting/ownership tests. Original listing/lot identities, missing/zero and native/reporting denomination remain separate. Native PostgreSQL/deployment parity stays in CI/host review. |
| 5–7 — reviewed operations, non-cash openings and safe retry | Current consolidated/opening browser journeys and backend operation tests cover fees/currencies, unknown basis, non-cash receipt, oversell/ownership/revision and repeat identity. No synthetic browser response alone establishes atomic host writes. |
| 8–10 — entry points, research identities and analysis | Existing page reviews retain settings/import/export, saved views, mandates/position research, direct bookmarks and analytical tools. Current research/Brain/comparison journeys recheck the main saved-evidence boundaries. Journal-to-transaction linking remains deferred. Analysis still has its declared account/method scope. |
| 13 — shared-shell research regressions and page hierarchy | Current crypto candle/Deep, comparison/saved-run, Brain/Log/promotion and Notes/Journal journeys pass. The Equity, comparison, Brain and Notes/Journal reviews separately establish their populated page layouts. |
| 14 — integrity and database safety | Current 71-test SQLite/DDL selection, unchanged app's unit/build results, API/source guards and existing guarded CI. Full integrity coverage, three browser shards, optional Mosaic, native PostgreSQL and fresh-stack results must pass for the acceptance PR. No production DB work. |
| 15 — maintainer release acceptance | Individual slices are merged/accepted; this consolidated report and documentation refresh await PR review. Release prep follows an explicit maintainer decision. |

[The retained-page audit](RETAINED_PAGE_AUDIT.md) links the full implementation
chain. Provider gaps, samples, hidden compatibility, research-method validity and
unwired retained functions remain recorded for v5; the v3 frontend does not certify
or silently replace them. v4 remains the curated OTUI MCP interface; new
capabilities begin at v6+. No new feature backlog was pulled into acceptance.

## Documentation and screenshot acceptance

The [terminal manual](../../wiki/User-Manual.md) describes the actual v3 controls:
Menu/GO and compact shell, chart/indicator hierarchy, one Portfolio scope bar,
operation-first entry, separate non-cash openings, collapsed movements, saved
research and failure/retry behavior. The Screener guide now follows its current
preset disclosure, result inspection and separate multi-market scan.

README, wiki Home/Features/Getting Started and the documentation map link that
manual and distinguish the unreleased interface from tagged v2.8. All **18 gallery
images** now come from implemented v3 browser evidence. The public documentation
site's hero and six gallery entries reference those current images instead of
pre-overhaul assets. Its captions no longer promise a particular six-pane layout
or imply consolidated risk analytics. Old design/legacy assets remain historical.

[The screenshot manifest](../../../assets/screenshots/manifest.json) maps every
image to its source. Most retain the reviewed individual-slice capture; Portfolio
is recaptured in this acceptance run. The screenshot publishing helper now copies
only curated evidence and supports `--check`; it no longer logs into a real
account or drives real jobs. No credential, live source or network is needed.

Current acceptance captures:

- [Consolidated Portfolio overview](evidence/release-acceptance-consolidated-1440.png).
- Portfolio long-content/theme inspection: [1440px](evidence/release-acceptance-portfolio-1440.png),
  [1024px](evidence/release-acceptance-portfolio-1024.png),
  [390px](evidence/release-acceptance-portfolio-390.png).
- Native [200% Chrome](evidence/release-acceptance-zoom.png), with
  [measured geometry](evidence/release-acceptance-zoom.json).
- Contrast samples: [1440px](evidence/release-acceptance-contrast-1440.json),
  [1024px](evidence/release-acceptance-contrast-1024.json),
  [390px](evidence/release-acceptance-contrast-390.json).

Local screenshot-byte parity, documentation links/assets, changed JSON, script
syntax and whitespace are checked before commit. No additional CI job or browser
case is added for this documentation review.
