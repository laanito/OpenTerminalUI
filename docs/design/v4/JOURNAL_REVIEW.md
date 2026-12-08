# Bounded Journal review through MCP

After #383, the maintainer accepts the installed Hermes lifecycle test: synthetic
create/replay/read/edit, rejected stale revision, close/reopen/delete and deletion
replay/recovery. The synthetic source was removed; indexing was never requested.
That acceptance does not claim small-model wrapper interoperability or import.

This next slice exposes deterministic review under existing **`connection:read` +
`journal:read`** consent. It reads the same owned records as Journal inspection.
No additional scope, client-ceiling change, migration, environment variable or
dependency is needed. Refresh client tool discovery after deploying. A connection
without Journal reading must still obtain explicit owner approval for that scope.
Private Note search and Portfolio access remain separate.

## Four named tools

| Tool | Result |
| --- | --- |
| `journal_stats` | Counts, recorded outcomes, win rate, percentage coverage and streaks; monetary measures separated by recorded unit. Use strategy/emotion/tag filters to drill down. |
| `journal_calendar` | Daily entry counts and recorded closed P&L, separated by recorded unit. Day is recorded exit date when present, otherwise entry date. |
| `journal_pnl_curve` | Cumulative recorded closed P&L, starting from zero for the selection, separately per recorded unit. Each point includes original entry/resource identity and revision. |
| `journal_gaps` | Missing rationale/outcome/emotion/setup/unit and stale open-record updates. Bounded live pages; no narrative text or generated advice. |

All require a `filters` object with inclusive `start_date` and `end_date`, covering
at most **366 calendar days**. These select **recorded entry dates**, matching the
existing Journal list filter. They are not exit dates or a market-time window.
Consequently calendar buckets and curve points can close outside the selected
entry-date window. Dates and legacy wall-clock timestamps remain unverified.

```json
{
  "filters": {
    "start_date": "2026-01-01",
    "end_date": "2026-01-31",
    "symbol": "BTC-USD"
  }
}
```

Optional `symbol`, `strategy`, `emotion` and `tags` share Journal list matching:
symbol substring and strategy/emotion case-insensitive SQL matching; every supplied
tag must match exactly. SQL LIKE wildcards retain existing matching semantics.
The caller cannot supply an owner. There is no generic action/SQL/HTTP passthrough.

## Money and outcome coverage

There is **no cross-unit monetary total or curve**. Recorded units are not verified
against instruments or FX; case is preserved (`GBP` and `GBp` differ). A null unit
is an unknown-unit coverage bucket, not a shared currency: all of its monetary
statistics/calendar values are null and it has no curve. Counts and recorded
outcome signs can still be inspected. There is no inferred currency or FX lookup.

Closed means an exit price is recorded. Statistics use stored finite P&L and P&L
percentages rather than recomputing or verifying them. Each unit reports open/closed
counts, recorded outcome count, missing closed P&L and missing exit dates. Missing
closed P&L withholds that unit's monetary aggregate/curve; other complete units
remain readable and the overall result is partial. An undated closed outcome can
still contribute its recorded P&L to statistics, but withholds the unit's curve and
streaks. The calendar explicitly uses the entry date if no exit date was recorded.

Zero is retained as a breakeven outcome. Win rate uses only closed records with
stored P&L; an empty denominator is null. Percentage averages use only supplied
percentages for the corresponding winning/losing records, with explicit percentage
coverage. Missing values are never substituted zeros. Profit factor is null when
there are no recorded losses. Largest win/loss is null if that outcome does not
exist. Streaks follow exit date, entry date and ID; breakeven resets the streak.

Open records count in statistics/calendar but contribute no closed P&L. Unexpected
stored exit dates/P&L on open records are flagged, rather than silently treating
them as closed. A known-unit group with no closed outcomes has a zero closed-P&L
sum, but null averages and win rate. The curve is **not Portfolio equity, investment
return, verified economic performance, a cash ledger or lifetime history**. It starts
at zero over the selected records and contains no live prices or unrealized P&L.

## Bounds, gaps and freshness

Each request uses one bounded, owner-filtered SELECT: at most **500 candidates**
before applying tag filters (501st row detects excess). Too many candidates or more
than 32 unit buckets returns `scope_too_large` with no partial review. Narrow entry
dates or SQL text filters; do not sum overlapping responses into a purported total.
All kinds share this candidate bound, including gap review. Database/source/numeric
failures return `unavailable`, never an old result or fabricated zeros. Nonfinite
derived aggregates also fail safely. Results are live reads, not persisted evidence
or snapshots spanning multiple calls; `checked_at` is retrieval time.

Analytics do not fetch narrative/tag bodies unless tags are needed for filtering.
Gap review inspects at most 20,001 narrative characters to enforce its 20,000 bound;
tag filtering reads at most 8,193 JSON characters to enforce its 8,192 bound.
Oversized/malformed source material returns unavailable rather than truncating facts
and pretending the review was complete. Narrative text is never included in gaps.

Gap rules for rationale/outcome/emotion/setup and stale updates share the existing
REST helper; MCP adds unknown monetary unit. `thesis_update` means an open record's
last update (else creation, else entry) is at least `stale_after_days` old. This
assumes UTC for unverified legacy wall times and does not interpret thesis content.
Default age is 30 days, configurable 1–365. Gap counts cover the full selection;
`items` has default limit 20, configurable 1–50. Continue with `next_before_id` as
`before_id` and identical filters/age. Live changes can invalidate a cursor; foreign
and missing cursors share the same `invalid_cursor`. Start over after reviewing
that result rather than guessing IDs. No stable multi-request snapshot is promised.

The tools request no model, embedding, provider, source indexing or domain write.
Current authorization is checked before work and again before result delivery;
revocation while review is running withholds the response. `generated_answer=false`
is explicit. The REST routes retain their legacy response shapes and monetary
aggregation behavior; this slice does not silently change existing frontend stats.

## Installed-client acceptance

```text
Test OTUI MCP Journal REVIEW only. Do not write, import, reindex or synthesize.
Call connection_status and confirm journal_stats, journal_calendar,
journal_pnl_curve and journal_gaps are available under Journal reading.
Use journal_list(limit=2) to choose a real recorded entry-date window of at most
366 inclusive days; if empty, report that honestly and test an explicit empty
window. Call all four review tools with the same filters. For gaps use limit=1
and follow one next_before_id with identical filters and stale_after_days.
Report status, matched_entries, unit/outcome coverage and caveats, without copying
private narratives, balances or trade identifiers into public material.
Check that unknown-unit money is null, currencies remain separate, missing outcomes
are not replaced with zeros, and the curve is labelled recorded closed P&L rather
than Portfolio returns. No missing state needs to be manufactured. Confirm an
over-366-day request is rejected. If scope_too_large, narrow entry dates once and
report both results. Report partial/empty/unavailable states honestly; partial
coverage from unknown units can be expected, not a fully denominated result.
Nothing should be modified and no model/provider/index call should be requested.
```

Synthetic service/REST/consent regressions, real SDK permission/revocation profiles
and a separate migrated disposable PostgreSQL probe cover these contracts. After
merged #384, the maintainer accepts installed Hermes discovery, unknown-unit nulls
and withheld curves, gap pagination and oversized-window rejection. The live corpus
did not exercise missing-outcome or known-unit variants; automated tests cover them.
[Bounded Journal import](JOURNAL_IMPORT.md) adds stable batch/row outcomes, pending
installed acceptance; broader private research, explicit synthesis, full Portfolio
management and operational release gates remain open. This does not close v4.
