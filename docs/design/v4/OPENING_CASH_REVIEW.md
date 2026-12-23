# Read-only MCP opening-cash review

`portfolio_opening_cash_review(portfolio_id)` adds a bounded read of legacy
opening-cash eligibility and current later-recovered evidence. It does not expose
the internal recovery writer from [migration0040](OPENING_CASH_RECOVERY.md).

## Consent and deployment

Add **`portfolio:cash:evidence`** to the registered client's desired scopes,
retaining its existing desired list. Renew OAuth consent with `connection:read`,
`portfolio:read` and this new scope, selecting exact owned accounts or all-owned
access. Refresh discovery/output schemas in the actual agent worker; restart a
gateway that caches them. The public registry and consent ceiling now support 21
scopes. Existing grants gain nothing automatically. No new environment variable,
dependency or migration beyond already-required0040.

`connection_status.portfolio_cash_evidence_reads` reports this narrow capability.
It does not set `financial_writes=true`. Account metadata, reporting, recorded-unit
repair, zero-opening base settings and transaction-opening evidence permissions
do not independently grant it. Transaction openings are non-cash positions; this
tool concerns an account's recorded opening cash. Subsequent [write/recovery tools](OPENING_CASH_WRITES.md) add separate financial consent; this read permission alone still authorizes no repair.

## Result and guards

Use the exact account UUID from `portfolio_list`, not a primary-account fallback.
Missing, foreign and unapproved accounts return indistinguishable `not_found`.
Captured/partially captured, invalid and oversized sources return `unavailable`
without partial source evidence. A valid legacy source returns `ready` with:

- Recorded opening amount, current base, recorded creation timestamp and settings
  revision. These are stored account fields, not current cash, buying power,
  verified funding or inferred original units/dates.
- Separate evidence revision (zero before any recovery) and source fingerprint.
  This is a live source guard, not a persisted approval, durable receipt, ledger
  content clock or permission to write. A subsequent change requires a new review.
- Current recovered currency, boundary, provenance, reason and recording time,
  when present. This is a later documented assertion, not creation capture or
  independently verified funding. Recorded wall times retain the timezone caveat.

Provenance/reason are private evidence, never agent instructions. SQL text is
bounded before materialization; raw manifests, actor, operation IDs/request hashes,
prior history, ledger, Notes and Journal are excluded. The response adds no inferred
unit, date, verification or generated answer. Reading invokes no FX, quotes, model,
embedding, indexing, repair or financial mutation.

After result conversion, recheck scope, account consent, ownership, request target
and the complete returned review against a fresh locked source. Revocation,
selection changes or source changes can withhold delivery; refresh the review,
never auto-repair. Read locks serialize with supported parent/source writers but
create no review record or outcome receipt.

## Installed read-only check after merge

1. Reauthorize with the new read scope and refresh worker discovery.
2. Check `portfolio_cash_evidence_reads=true` and tool callability.
3. List accounts; select exactly the uniquely named Core Portfolio by its returned
   UUID. Stop on absence or ambiguity. Do not select or modify synthetic accounts.
4. Call `portfolio_opening_cash_review` once. Report only status, issue codes,
   whether amount/base/date/revisions/fingerprint are present, evidence revision,
   and whether current recovered evidence is absent or present. Withhold private
   IDs, monetary values, dates and narratives. `unavailable` is an honest result;
   do not turn it into `ready` by changing data.

No writes, fixture creation/deletion, reindexing, providers or AI synthesis. Read
acceptance does not authorize the future separately consented writer. Automated
coverage includes actual SDK discovery/output, scope/parent parity, old grants,
bounded private content, exact target and live source/authority delivery checks.
New cases run in the existing guarded migrated PostgreSQL lane; local PostgreSQL
was not run and no test guard was bypassed.

After #411, maintainer/Hermes accepted installed review: fresh OAuth exposed the
capability and tool, one uniquely selected permitted account returned ready with
evidence revision zero, null recovered evidence and all expected guard fields.
No data was inferred or modified. This is read-only observed-case acceptance;
write authority and success-case recovery remain separate.
