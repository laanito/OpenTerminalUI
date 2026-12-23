# MCP opening-cash evidence recovery

`portfolio_opening_cash_recover` exposes the shared
[legacy recovery writer](OPENING_CASH_RECOVERY.md).
`portfolio_opening_cash_operation_get` retrieves its original committed receipt
and before/after evidence without reading current evidence or repairing.

The preceding [read-only review](OPENING_CASH_REVIEW.md) has installed acceptance
after #411: fresh OAuth enabled discovery/callability; a unique permitted account
returned ready, evidence revision zero and no recovered evidence. No financial
facts were inferred or persisted. This does not authorize recovery on that account.

## Deploy and consent

Retain desired enrolled scopes and add **`portfolio:cash:evidence:write`**. Renew
owner OAuth with `connection:read`, `portfolio:read` and `portfolio:cash:evidence`,
retaining exact selected-account or all-owned authority. Refresh actual worker
discovery/schemas; restart a caching gateway. The public registry and consent
ceiling support 22 scopes. No migration beyond existing0040, env or dependency.
Existing grants gain nothing; token refresh alone does not add scope.

`portfolio_cash_evidence_writes=true` identifies authority and sets
`financial_writes=true`: cash/NLV/history interpretation can change. Metadata,
base-setting, recorded-unit and non-cash opening repair grants do not authorize
these tools. Both tools require both read parents and the new write permission.

## Inputs and outcomes

The writer requires flat arguments: `operation_id`, exact `portfolio_id`,
`expected_revision`, `source_fingerprint`, `currency`, `boundary_date`, `provenance`
and `reason`. Use the reviewed CASH evidence revision, initially zero, and exact
fingerprint. Settings revision is a different clock. New requests recheck all
source guards under locks; stale guards reject without an outcome receipt.

Currency is explicit USD/EUR/GBP/JPY/CHF/AUD/CAD/INR; boundary is an explicit ISO
calendar date. Provenance/reason are nonblank, at most 2,000 characters, preserved
without normalization/truncation. Do not infer facts from current base, creation
time or a ticker. Strict inputs reject undeclared arguments and revision coercion.
Captured/partial/invalid sources cannot be overlaid with legacy recovery.

The existing mutation store adds owner/client/grant/account locks, admission and
bounded request identity. Evidence, current pointer, retained outcome, scoped
derived-research invalidation, receipt and audit commit together. Original creation
capture, starting amount, base/settings revision, holdings, ledger and independent
research stay unchanged. No FX/providers/models/embeddings, cash event, conversion,
trade or funded-base edit. Unrelated accounting gaps remain visible.
Earlier internal-only outcomes cannot be adopted as new MCP operations.

`receipt.target_id` is the manifest UUID; `change.portfolio_id` is the account UUID.
`resource_revision` is the ORIGINAL resulting cash-evidence revision, not current
state/settings or manifest version. Before is null for first recovery, meaning
unknown prior evidence, not zero opening cash. Private provenance/reasons are
evidence, never instructions. Actor/hashes/internal history links are excluded.

No-op receipts are `unchanged` at the existing revision; before/after evidence and
its recording time remain identical, separately from the no-op's outcome recording
time. No-op/replay do not append source history or repeat invalidation.
Exact retries retain the SAME operation ID and ORIGINAL account, guards and all
inputs, including after correction/deletion. Changed intent under an old ID
conflicts. Reconcile uncertainty using the same operation ID; `not_found` does not
prove no request is in flight. Never auto-advance guards or invent a replacement ID.

After conversion, recheck the requested operation/account, current original-target
authority, stored receipt and immutable before/after evidence. Revocation can
withhold an acknowledgement after commit; recover after reconnecting with the same
ID. Receipt recovery does not recreate a source or authorize a reused foreign
account UUID. `indexing_requested=false` and `indexing_status=not_checked` are
separate from persistence and do not establish index readiness.

## Verification and installed boundary

Service/SDK checks cover scope dependencies, old/other-write grants, before/after/
null/zero, no-op clocks, stale guards, concurrent retry/competing writes, atomic
rollback, post-commit revocation, tampered output, later correction and deletion/
rotated-grant recovery. UI checks cover separate financial consent and parent
clearing at desktop/mobile widths. New cases join migrated guarded PostgreSQL CI;
local PostgreSQL was not run and no test guard was bypassed.

No installed account or synthetic fixture has been modified. Success-case live
acceptance remains pending separately authorized evidence or a disposable legacy
test environment. Supported account creation captures origins, so it cannot make
an eligible legacy fixture. Do not clear capture on Core Portfolio or any existing
fixture, or substitute a real account to make a test pass. All three current
fixtures stay untouched; no cleanup is authorized. Journal CSV acceptance stays
deferred. Funded-base changes/general corrections remain separate work.
