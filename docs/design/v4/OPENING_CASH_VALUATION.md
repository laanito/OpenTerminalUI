# Validate opening-cash origin across read consumers

This slice consumes the [creation capture](OPENING_CASH_ORIGIN.md) through one
read-only resolver. It changes no account, capture, holding, ledger or Journal
source. Funded-base edits remain blocked by the shared writer and MCP contract.

## Origin states

| `origin_status` | Interpretation and valuation |
| --- | --- |
| `recorded` | All three capture fields are present, finite/supported, have a usable recorded boundary, and the captured amount equals current recorded opening cash. Use the captured unit/date independently of current base settings. This is consistency validation, not verified bank funding. |
| `recovered` | All creation fields are absent and separate later evidence matches the opening amount with a valid unit/boundary. Use that evidence, exposing its revision and later recording time. This does not turn it into creation-time or point-in-time knowledge. |
| `legacy_assumed` | All capture fields are absent and opening cash is nonzero. Retain the old current-base/creation-date numerical convention, but label the assumption and degrade the result. Do not persist inferred provenance or authorize a funded edit. |
| `zero` | Uncaptured recorded opening amount is zero. Its value is neutral without inventing a native currency or date; those provenance fields remain null. |
| `unavailable` | Capture is partial, invalid, future-dated or amount-inconsistent, or the legacy amount/unit/boundary is unusable. Never fall back to current base when a capture exists but fails validation. |

Captured or recovered zero retains its unit/date and needs no FX lookup. Unit spelling
is preserved: unsupported/minor-unit spellings are not uppercased into a different
unit. Validation makes no source writes and performs no legacy backfill.

## Shared valuation and evidence

`portfolio_opening_cash.py` converts valid nonzero opening money at its recorded
boundary into the requested accounting/reporting base. Single-account list/detail/
analytics, consolidated reports and bounded MCP reporting now share this path.
Annualized-return initial capital uses the same converted opening value as final
equity, rather than comparing different units. Existing flow restrictions remain.

Opening cash never enters the low-level already-in-base input as if conversion
had happened. Each request shares FX results/failures by source/target/date with
holding/ledger conversions. Provider failures, invalid rates, mismatched supplied
pair/date and nonfinite converted values do not become parity or zero. Identity
rates stay explicit in the opening component and are not listed as fetched
provider observations. FX exceptions produce fixed messages, not upstream bodies.

The `opening_cash` component contains native amount/unit, reporting value,
recorded boundary, FX when applicable, `origin_status` and `origin_issue`. Later
recovery adds `evidence_revision` and `evidence_recorded_at`; its method is
`recovered_opening_boundary` rather than `portfolio_creation_boundary`.
Cash-dependent complete totals become null when opening valuation is unavailable;
independently known holdings and ledger components remain visible. Legacy assumed
values stay numerically compatible and explicitly degraded, with one short reason
instead of repeated per-row warnings.
Existing bounded-loader/admission failures can still withhold the whole report.

This trace is available in REST accounting/report members/history and in the
existing `portfolio_report` MCP response. The MCP projection selects only bounded
capture scalars alongside current account data; no narratives or raw operation
JSON are added. Existing account/report permissions and post-delivery authority
checks remain in force. Membership fingerprints remain membership-only; they do
not become account-content revisions or durable snapshots.

## Historical reconstruction

History uses the same origin unit and boundary, converts once and carries the
result in accounting base while replaying the recorded ledger. This retains the
existing convention, not a new multi-currency cash wallet or daily native-cash
mark-to-market. Opening money is still applied from earliest recorded activity or
creation as documented by the approximation; origin capture does not prove when
funds were available. Current-source reconstruction is not point-in-time evidence.

Invalid origin or unavailable dated FX returns no partial curve. The Home adapter
has readable labels for these causes and retains its existing unavailable/stale-
curve behavior. No date, currency, rate or funding event is invented to fill a gap.

## Deployment and acceptance

The original valuation slice required existing metadata migration0039. The later
internal recovery integration additionally requires migration0040; neither adds
an environment variable, public write tool or OAuth scope. **Refresh MCP discovery/output schemas**
after deploy; restart a gateway that retains old strict schemas. Reauthorization
is not required. The report output adds provenance, and neutral-zero boundaries
can now be null. Generated OpenAPI documents those response changes.

Automated coverage includes original-unit/date conversion across all consumers,
annualized capital consistency, explicit legacy assumptions, zero versus absent
provenance, invalid/partial/mismatched capture, FX failure/identity/deduplication,
known-component preservation, scoped MCP projection and schema transport. New MCP
cases run in guarded migrated PostgreSQL CI; local PostgreSQL was not run and no
test guard was bypassed.

After #408 merged, maintainer/Hermes completed the installed read-only report
check. The response exposed `legacy_assumed` opening evidence and its explicit
degradation separately from an unavailable realized-P&L metric. Independently
complete metrics stayed available; no source was repaired. The client received
structured JSON with the expected new fields; it had no explicit validation
result, so this is not claimed as independent schema conformance verification.

[Audited legacy-origin recovery](OPENING_CASH_RECOVERY.md) now has shared storage,
guarded internal writes and read-consumer integration. Independently consented
remote recovery, complete funded-base authority/conflicts/receipts,
general financial corrections and broader v4 management remain work. This does
not expand a grant that authorizes zero-opening changes only. Current synthetic
fixtures remain untouched; no cleanup or index generation is part of this slice.
