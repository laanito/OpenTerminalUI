# Mutual Funds: readable research and explicit legacy scope

Post-merge correction: [holding ownership](MUTUAL_FUND_OWNERSHIP_REVIEW.md)
isolates account data and provides explicit legacy recovery. Shared-store wording
and captures below describe the original frontend slice, not the corrected API.

Continues merged #335. Reviews all eight sections at `/equity/mutual-funds`,
preserving its direct-route visibility and existing server permissions. Dedicated
v3 coverage now reaches 52 render entries, all 32 primary tools and four shell-menu
extras. Calculators, remaining F&O/hidden routes, optional Mosaic and broader host
acceptance remain open. No release preparation.

## Research first

The page leads with a readable section chooser and a collapsed holding-entry
form. It states the Indian fund/INR scope independently of the toolbar market.
Section hashes remain supported, and section buttons update the hash. Search,
detail, top-fund and comparison views use full scheme/fund-house names, readable
labels, local keyboard-scrollable tables and charts with real height. Dates and
exact observations are inspectable, zero returns remain zero, and missing returns
remain unavailable. The NAV chart retains the existing local period filter and
comparison retains the returned normalized histories without joining missing
values to zero. Tooltips use theme colours; table numerics can scroll locally.

Debounced search distinguishes short drafts, pending, failed and empty responses.
Changing its draft/category hides old results immediately; old completions cannot
replace the active scope. Fund details are keyed by code and reject a mismatched
history. Top-fund category/sort controls have persistent labels and clear applied
scope. Search selections add to a five-fund basket; duplicate entries are prevented
and individual funds can be removed. Top-fund selection opens its details.

Comparison is an explicit run with captured basket/period. Input changes clear
old results, late completions are ignored and errors retain selections for manual
retry. Results include full names, period returns and exact normalized values.
No scoring, normalization, return calculation or provider expansion is added.

Source inspection found frontend helpers sending `search`/`ids` where the existing
server expects `q`/`codes`. These two request names are corrected for search and
comparison, with a dedicated client contract test. No server routes or schemas
change; unused overlap/SIP helper mismatches remain recorded for later work.

## One labelled holding form

The duplicate detail/header forms are consolidated into one disclosure. A selected
fund has an explicit scheme code, units or cash-entry mode, native INR amount and
average NAV in INR per unit. Decimal input is accepted. The existing cash/price to
units conversion is retained but the entry mode is explicit, instead of silently
preferring the default units over an entered amount. A new selection resets the
NAV prefill so a missing NAV cannot inherit the prior fund's value.

A synchronous guard blocks duplicate saves; pending inputs/section controls are
disabled. Confirmed success identifies the captured fund/units/NAV and refreshes
stored holdings. Failed/uncertain acknowledgements retain drafts and instruct the
user to inspect holdings before retrying. Leaving the page cannot trigger a late
navigation. Writes retain the existing payload, including empty SIP transactions.

Holdings show the existing cost/current/P&L calculations and native NAV fields,
with display-currency money formatting, readable category allocation and full
category values beside the pie. Failed reads hide old balances rather than
showing zero. Deletion requires an inline confirmation, keeps rows on failure,
and reports the write confirmation separately from its follow-up read.

## Shared store and service boundaries

This is the legacy shared fund store, separate from the owned primary portfolio
transaction ledger. The UI says so, and does not label it a private selected
portfolio. Source review found that its read/write/delete routes do not provide
per-user ownership scoping. A separate ownership/security follow-up is recorded
at the top of TODO; this frontend review is not an authorization clearance. No
ownership/schema/data migration or production account mutation was attempted.

The add route commits before a later valuation lookup, so failure can follow a
committed write. Frontend wording cannot provide server idempotency. Preserve
that uncertainty and audit it separately before changing persistence behavior.
Current NAV can also fall back to cost in the service; this UI does not establish
live valuation freshness or repair that model/provider contract.

## Availability and calculator

Category Rankings, Rolling Returns and Fund Overlap previously displayed fixed
examples as analysis. Their existing section links now show compact availability
notices without invented fund-specific results. Wiring/reviewing their dormant
helpers/services belongs to the v5 functionality track.

SIP remains the existing local illustrative fixed-return formula with defaults
5000 INR monthly / 10 years / 12%. Labels identify units and assumptions. A result
captures its inputs and remains explicitly tied to them after draft edits. Invalid,
nonfinite or unsupported zero/negative assumptions show an error rather than NaN.
No new calculator model or backend calculation route is introduced. Payment timing,
rate boundaries, tax/cost treatment and financial validity remain v5 audit work.

## Verification

Fifteen added unit cases cover server query names, unwired sections, search errors
and late results, zero/missing detail values, mismatched histories, failed and
stale comparisons, calculator assumptions, cash conversion, duplicate saves,
uncertain acknowledgements, failed holdings reads and explicit failed deletion.

Fifteen added browser journeys exercise all sections at 1440/1024/390, Search and
Top selection, details/exact observations, comparison basket changes, pending and
failed writes with fractional units, delete/cancel, source failures, late searches,
empty results and actual 200% browser zoom. Search/details at 1024 also run with
4× CPU throttling. The fake backend is synthetic and does not contact providers.

```sh
npm --prefix frontend test -- MutualFunds.readable mutualFunds.contract
PLAYWRIGHT_EXECUTABLE_PATH=/path/to/installed/chrome npm --prefix frontend run test:e2e:smoke -- --workers=1 mutual-funds-layout.spec.ts
node docs/design/v3/retained-source-audit.mjs --check
```

Host acceptance is open. Backend/models/dependencies/navigation are unchanged;
unrelated backend suites were not rerun. No live provider/private corpus,
production DB, deployment or real holding mutations were used. User-owned
workspace dirt remains untouched.

Twenty-seven synthetic viewport captures show real internal scroll positions,
not stitched claims that all content fits on one screen. Native zoom checks
outerWidth/innerWidth ≈ 2 and visualViewport.scale = 1; CDP captures avoid CSS-sized
full-page clipping.

| Workflow | Desktop / intermediate | Narrow / state |
|---|---|---|
| Search/details/top | [Search 1440](evidence/mutual-funds-research-1440.png), [1024](evidence/mutual-funds-research-1024.png), [details 1440](evidence/mutual-funds-details-1440.png), [1024](evidence/mutual-funds-details-1024.png), [top 1440](evidence/mutual-funds-top-1440.png) | [Search 390](evidence/mutual-funds-research-390.png), [details 390](evidence/mutual-funds-details-390.png), [top 390](evidence/mutual-funds-top-390.png), [read failure](evidence/mutual-funds-read-failed.png) |
| Comparison | [1440](evidence/mutual-funds-comparison-1440.png), [1024](evidence/mutual-funds-comparison-1024.png) | [390](evidence/mutual-funds-comparison-390.png) |
| Holding entry/store | [Retained save draft 1440](evidence/mutual-funds-save-failed-1440.png), [1024](evidence/mutual-funds-save-failed-1024.png), [holdings 1440](evidence/mutual-funds-holdings-1440.png), [1024](evidence/mutual-funds-holdings-1024.png), [allocation 1440](evidence/mutual-funds-allocation-1440.png) | [Retained draft 390](evidence/mutual-funds-save-failed-390.png), [holdings 390](evidence/mutual-funds-holdings-390.png), [allocation 390](evidence/mutual-funds-allocation-390.png) |
| Calculator/availability | [SIP 1440](evidence/mutual-funds-sip-1440.png), [1024](evidence/mutual-funds-sip-1024.png), [unwired 1440](evidence/mutual-funds-unwired-1440.png), [1024](evidence/mutual-funds-unwired-1024.png) | [SIP 390](evidence/mutual-funds-sip-390.png), [unwired 390](evidence/mutual-funds-unwired-390.png), [native 200%](evidence/mutual-funds-zoom.png) |

All 1,031 frontend tests / 167 files, production build and all 278 installed-
Chrome smoke journeys pass. After the final allocation-tooltip formatting change,
fifteen affected unit cases, a production rebuild and all fifteen affected browser
journeys pass again; the tooltip is checked for its currency label. API-reference,
surface, production-mock, source, review-link/JSON and whitespace guards pass.
The source inventory remains 80 leaf routes / 78 entry files, four shells and
27 redirects. The original 39 audit probes/captures remain unchanged.
