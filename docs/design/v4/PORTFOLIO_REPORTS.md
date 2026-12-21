# Current Portfolio reports through MCP

This slice adds `portfolio_report(portfolio_id, reporting_currency)` for one exact
permitted owned account. It reuses `consolidate_portfolios`, the same dated-FX
reporting service as the browser/REST report. It does not call a route function,
pool ledgers, introduce a calculation method or mutate financial records.

## Authority and setup

The new permission is `portfolio:report`, requiring `portfolio:read` and
`connection:read`. Holdings and ledger permissions remain independent. Reporting
consent explicitly allows current market-snapshot and dated-FX access, derived
accounting totals and coverage evidence, without raw ledger/lot narratives.
The existing selected-account/all-current-and-future-owned choice applies.

Retain all desired scopes when using `scripts/register_oauth_client.py
--update-scopes` (replacement, not append), add `--scope portfolio:report`, then
reconnect and approve account reading plus reporting and the intended accounts.
Refresh discovery in the actual agent/worker. Minimal explicit initial OAuth
scope: `connection:read portfolio:read portfolio:report`. Existing grants gain
nothing automatically. No environment, migration or dependency change.

Consent clears reporting when its parent account permission is removed; backend
initial authorization and approval enforce the dependency too. Public discovery,
Authlib, enrollment and the store share thirteen public scopes. `connection_status`
reports `portfolio_reports`; `financial_writes` remains false.

## Result and interpretation

The reporting currency is required and restricted to USD, EUR, GBP, JPY, CHF, AUD,
CAD or INR. No automatic account/base selection or user-supplied historical date.
The configured account unit is returned separately. Source scans cover the
account's recorded rows, not just a page from the ledger read tool.

The result includes eight named metrics: market value, cost basis, unrealized P&L,
cash balance, net liquidation, realized P&L, fees and year-to-date dividends.
Each retains shared `value`, `known_value`, `complete_items`, `total_items`, `unit`
and `status`. A missing contributor keeps the affected total null; known_value
is only the sum of known components, never a substitute complete total.

- `available` means the shared calculation completed without accounting issues
  or degraded inputs; it is not an independent verification of the account.
- `partial` preserves missing accounting coverage; inspect each metric and the
  issue list. `degraded` preserves the shared FX degradation evidence.
- `not_found` treats missing, foreign and unapproved accounts identically, with
  no provider work and no default account creation.
- `scope_too_large` and `unavailable` return no metrics or financial evidence.
  They must not be interpreted as zero holdings, zero balances or partial scans.

Quote inputs preserve the adapter's selected price and reported unit when valid.
The existing snapshot adapter does not establish a provider market timestamp or
freshness for this report, so the tool does not invent them. Snapshot/cache and
FX observations are not simultaneous. `as_of` is the valuation-attempt time;
`checked_at` is result retrieval, neither is an execution/market timestamp.
FX evidence retains native/target units, requested historical date, rate/date,
source, source symbol, freshness, cache status and degradation. Missing FX never
falls back to parity. Opening cash retains the shared portfolio-creation boundary
assumption, not a verified deposit/acquisition date. Recorded legacy add/remove,
missing basis and malformed ledgers can still make results incomplete.

Unsupported recorded unit spellings (including GBp) are rejected before reporting
rather than silently uppercased into GBP by the legacy calculator. Null units
stay unknown and enter the shared missing-evidence handling. Unsupported quote
units stay unconverted. Invalid source values return unavailable without a
fabricated zero total. Broader accounting/unit/provider repair remains v5.

## Bounds and omitted data

One call scans at most 100 holdings, 500 transactions and 20 distinct held symbols.
Queries fetch limit+1 and reject excess before providers. Snapshots are requested
once per held symbol with concurrency four and eight-second attempt timeouts.
The shared engine deduplicates dated FX; the wrapper permits at most 50 actual
FX resolver calls, with the same attempt limit. Report provider/calculation work
has a 30-second deadline. Up to 50 distinct returned FX evidence rows, including
identity conversions, are allowed. Crossing either FX bound withholds all totals.
These are per-call limits, not an installed-service admission/rate-limit claim.

Issue and degradation lists show at most 20 entries each, with original counts
and `details_truncated`; metrics still reflect the complete bounded source set,
not just the displayed issues. Native source identifiers in accounting issues
retain their meaning. The tool does not return position/transaction detail,
narratives, Notes/Brain material, embedded opening/repair histories or hashes.
SQL selects only required financial fields and the bounded opening acquisition-date
JSON leaf needed to preserve the shared engine's historical-FX meaning. It never
materializes full operation JSON or stored narratives. This narrow internal leaf
use is not raw operation-data exposure or a repair API. Resolver exceptions use a
fixed safe message rather than returning upstream error text/URLs.

Queries join account ownership. After output conversion, a fixed report policy
rechecks the live grant, selected/all-owned mode, account ownership/membership and
a bounded fingerprint of all contributing holding and transaction UUIDs. Added,
deleted or transferred sources withhold delivery. The fingerprint tracks source
membership only: amounts, account settings and narratives can change during work.
It is not a content revision, historical snapshot, durable write receipt or
reconciliation guarantee. Full concurrent content clocks remain work before
safe remote mutations. No LLM, embeddings, index work or financial writes run.

## Verification and installed test

Synthetic tests cover parity with shared calculations, native dated FX and fee
units, missing costs/quotes/FX, empty and foreign accounts, source/provider/output
bounds, opening acquisition-leaf semantics, safe failures, consent dependency,
old-grant denial and in-flight source/authority changes. The same contract joins
the guarded migrated PostgreSQL lane. Direct initial OAuth and actual SDK tests
include independent reporting and all thirteen scopes; browser tests cover
separate consent at desktop/mobile sizes. After merged #394, the maintainer accepts the installed Hermes one-account USD
report attempt: partial from realized_basis_unavailable accounting issues only;
market value, cost, unrealized P&L, cash, net liquidation, fees and dividends kept
their per-metric coverage, while realized P&L remained null. Known components were
not substituted for complete totals. Quote inputs and historical/current dated FX
were present with no degradation; narrative/raw-JSON/generated-answer flags false
and no source changes. No private IDs, symbols, balances, amounts, dates or mandates
copied. Other account/currency/budget/failure variants remain automated coverage.
FX rate_at identifies the rate observation; requested_date is the requested
conversion date. Neither establishes the valuation time of portfolio securities.
Journal CSV testing remains explicitly deferred.

After deployment/enrollment/consent, give Hermes this read-only prompt:

```text
Test OTUI MCP Portfolio reporting only. Do not modify records, repair evidence,
run AI analysis, reindex or test Journal CSV. Reports may fetch current snapshots
and dated FX. Keep private identifiers, symbols, balances, amounts, dates and
narratives out of the report; label the account A.
1. Run connection_status. Confirm portfolio_reports=true, portfolio_report is
   available and financial_writes=false. Stop if authority is missing.
2. Use portfolio_list to choose an exact returned permitted account UUID. If
   there are none, report that without creating anything.
3. Call portfolio_report with that portfolio_id and reporting_currency="USD".
   Report actual status and configured-versus-reporting unit, source row counts,
   issue/degradation counts and truncation, and per-metric coverage/status plus
   whether value is populated, null or zero. Withhold private numerical values.
4. Describe whether quote/FX evidence exists and its time/freshness caveats. Do
   not infer market timestamps from as_of/checked_at. known_value is only known
   components, not a complete total when coverage is incomplete.
5. Confirm narratives_included, operation_data_included and generated_answer
   are false. A membership fingerprint is not a content revision or receipt.
6. Report only observed cases. Do not force failure cases or infer complete
   history, historical returns or verified account/broker state. If unavailable
   or scope_too_large, report that without lowering scope or inventing totals.
Confirm nothing was modified.
```

## Opening-cash provenance update

The [shared origin valuation](OPENING_CASH_VALUATION.md) now adds bounded
`opening_cash` evidence to `portfolio_report`: validated recorded capture, separate
later recovered evidence, explicit legacy assumption, neutral zero or unavailable
origin. [Internal recovery](OPENING_CASH_RECOVERY.md) adds evidence revision and
recording time without private provenance text; refresh cached output schemas
after migration0040/deploy. No public recovery tool or new authority is enabled.
Invalid capture/recovery withholds
cash-dependent totals; other known components remain visible. Refresh strict MCP
output schemas after deployment; no new OAuth scope or reauthorization is needed.
The creation boundary remains unverified as a deposit date, and membership hashes
remain membership-only. Installed refreshed-output acceptance is pending.
