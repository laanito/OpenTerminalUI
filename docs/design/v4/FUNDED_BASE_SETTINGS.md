# Reviewed funded-account base settings

Status: shared operation, retained audit and separately consented MCP workflow
implemented. Captured-origin synthetic installed acceptance is complete after #417.
Apply additive audit-only migration `0041` before use. The existing
[zero-opening base permission](BASE_CURRENCY_SETTINGS.md)
and shared ordinary settings guard remain restricted to finite zero opening cash.

The origin [capture](OPENING_CASH_ORIGIN.md), [valuation](OPENING_CASH_VALUATION.md)
and [legacy recovery](OPENING_CASH_WRITES.md) prerequisites are implemented.
Installed recovery acceptance exercised a zero-opening synthetic account, not a
funded change or real-account repair. Captured-origin funded acceptance is
recorded below; that earlier zero-opening test did not cover it.
Installed unit-safe account-read acceptance after #414 confirms the separate
settings/evidence clocks and null validated units for legacy assumptions.

## Shared backend implementation

`backend/services/portfolio_funded_base.py` provides internal `review_funded_base`,
`set_funded_base` and `funded_base_operation_get`. Callers supply trusted owner and
actor identity, enforce authority and own the transaction, commit and rollback.
Domain outcomes are flushed, not committed acknowledgements or common MCP receipts.
The remote adapter wraps outcomes in the common mutation-store transaction;
internal-only outcomes cannot be adopted as newly committed MCP writes.

The review selects bounded account/capture and owner-bound recovery scalars; it
does not materialize account narratives or recovered provenance/reasons. Shared
origin validation requires positive finite opening money and recorded/recovered
evidence. The source fingerprint binds raw capture/pointer/current recovery
scalars plus settings identity and revision. Native trades alone do not rotate it.
Writes require both original guards, explicit supported base, nonblank reason
and required `reporting_base_setting_only` intent. Owner then account locks match
recovery; SQLite uses its existing immediate-write transaction convention.

Only base and settings revision change. The retained
`portfolio_funded_base_changes` manifest stores original base/revisions, reviewed
origin scalars/evidence clock, reason/intent, actor and request/source hashes.
There is an owner FK but no account FK. Exact retries recover the original outcome
after later settings/evidence changes or deletion; differing intent conflicts.
Same-base no-op still checks current eligibility/guards but preserves settings and
evidence clocks. Caller rollback restores base, revision and audit together.

The research index audit confirms that Portfolio text/metadata uses name/thesis
and creation time, while holding/transaction text uses unchanged native notes.
No indexed content changes with this base-only operation, so all chunks are
preserved. There are no provider, FX, model or embedding calls, no source evidence
rewrite, and no new deletion cascade. Existing deletion fingerprints already bind
all account columns and current recovery evidence; a changed base/revision
invalidates an old review, while retained immutable manifests are not live sources.

`0041_portfolio_funded_base` adds only the retained table, with no defaults,
backfill or account alteration. Repeat upgrade and binary downgrade retain audit.
Domain cases join the existing guarded migrated PostgreSQL lane; local checks
use disposable SQLite, never a production database or bypassed PostgreSQL guard.

## Intended effect

Change an account's current accounting base while preserving its original recorded
opening amount/unit/boundary and every native holding, ledger and fee field.
This is a reporting-setting change. It is not FX execution, a funding event,
conversion/relabeling of stored money, broker action or verification of balances.

For example, an account can retain opening cash of 100 USD at its recorded origin
while its current accounting base becomes EUR. Reads convert the USD origin at
its documented boundary; they must not treat the unchanged numeric 100 as EUR.
Valuation can remain partial because of unrelated source/FX gaps. The settings
write performs no provider lookup and promises no complete valuation or returns.

## Unit-safe read prerequisite

The [unit-safe read implementation](PORTFOLIO_READS.md) now separates the raw
opening amount's original-unit evidence from current base in MCP detail/primary,
REST list/detail and settings labels. That prerequisite added no write authority.
Its contract:

- Provide a bounded, narrative-free opening-origin projection to account-detail reads
  and relevant REST consumers/labels. Keep `currency` explicitly the current base;
  `starting_cash` remains the unchanged native recorded opening amount. Never
  replace it with a converted value to make those fields appear to match.
- Identify `recorded`, `recovered`, neutral zero, legacy assumption and invalid
  evidence separately. Expose a validated original unit/boundary only when supported
  by capture/recovery; unknown units stay null rather than inheriting current base.
  Include recovery revision/time when applicable, without private provenance text.
- Implemented detail shape: `opening_cash_origin` with `origin_status`, `currency`,
  `boundary_date`, `evidence_revision`, `evidence_recorded_at` and `origin_issue`.
  Here `currency`/boundary describe validated original evidence only. They are
  null for an unverified legacy assumption or neutral uncaptured zero; existing
  reporting's explicitly assumed numerical convention remains separately labeled.
  A detail can therefore show `starting_cash=100`, current `currency=EUR` and
  opening-origin `currency=USD` without suggesting that money was converted in
  storage. Do not copy the report's assumed legacy unit into a validated-unit field.
- Reuse the shared origin resolver and bounded recovery projections. No providers,
  money conversion or raw audit/narrative materialization for account reads.
  Existing report/history evidence remains separate from account metadata.
- Audit shared research text, exports and UI/API labels that combine opening cash
  and current base. Prevent mislabeled money from becoming an indexed assumption.
  Update API reference, strict MCP output schemas, tool descriptions and tests
  together. Refresh clients retaining closed output schemas after deployment.

This prerequisite adds no funded-write authority or inferred evidence. Keep the
ordinary REST patch and zero-opening MCP behavior unchanged while it is delivered.

## Eligibility, review and conflicts

Funded eligibility requires finite, strictly positive recorded opening cash and a
valid independent origin in state `recorded` or `recovered`. The origin amount must
exactly match `starting_cash`; currency/boundary and recovery binding must validate.
Legacy assumptions, absent/partial/invalid capture, stale or foreign recovery,
amount mismatches and invalid dates cannot authorize an edit. Do not repair them
automatically. Zero-opening accounts continue through the existing zero workflow.

A bounded owned-account review returns current base/settings revision, opening
amount, validated original unit/boundary/origin status, any evidence revision and
recording time, plus a source fingerprint. Exclude provenance/reasons, raw audit,
holdings/ledger bodies, quotes, rates, valuations and generated answers.
Missing/foreign/unapproved targets must remain indistinguishable.

The fingerprint binds owner/account identity, current base/settings revision,
opening amount/creation timestamp, raw capture fields, recovery pointer and the
current bounded recovery source. It is a live guard, not a persisted approval,
ledger-content clock, quote/FX snapshot or independent verification. Concurrent
native trades do not become content conflicts solely because they occurred.

Writes require the exact account, reviewed settings revision AND fingerprint,
explicit supported target base, nonblank bounded reason and explicit fixed intent
`reporting_base_setting_only`. Refresh the source under the same owner/account
locking order as recovery, settings and deletion. Revalidate origin and guards
even for a new same-base no-op. Evidence changes that do not advance settings
revision must still invalidate the review. Reject stale guards without an outcome
receipt; never auto-advance them or recapture original facts from current labels.

## Authority and shared writer

New independent scope: `portfolio:base:funded:write` plus `portfolio:read` and
`connection:read`, with exact selected-account or all-owned owner consent.
Curated tools: `portfolio_funded_base_review`, `portfolio_funded_base_set` and
`portfolio_funded_base_operation_get`. Registry, consent ceiling, discovery and
actual SDK schemas include the new permission (25 public scopes). Retain desired
enrolled scopes, add the funded scope, renew owner OAuth with both read parents,
then refresh discovery and cached input/output schemas in the actual worker.
Token refresh alone does not add authority. No new environment variable, dependency
or migration beyond existing0041 is required.

The new permission authorizes only this bounded narrative-free review and funded
setting workflow. It does not imply zero-opening base changes, origin recovery,
cash-evidence narratives/history, trading, holdings/ledger reads or corrections.
Those remain independently consented. Existing `portfolio:base:write`, cash-evidence
write, metadata and currency-repair grants gain no funded authority. The funded
capability sets `financial_writes=true` because accounting interpretation changes.

Implement an explicit shared domain operation with required intent/source guards,
not an `allow_nonzero` flag in public metadata patches. The trusted operation may
change only `currency` and the resulting account SETTINGS revision after origin
validation. It must not update capture, recovery pointer/evidence clock, starting
cash, native rows, source dates or prior operation outcomes. A same-base no-op
preserves settings revision, evidence and existing derived research.

Source change, original manifest, common mutation receipt/audit and necessary
owned derived-source invalidation commit atomically. Use current mutation-store
admission/bounded request rules. No provider, FX, model or embedding calls. Verify
that any research invalidation is limited to sources whose interpreted text changes;
independent Notes, Journal and saved evidence remain intact. Indexing is separately
not requested/not checked, never implied ready. Financial writes require caller
transaction rollback on failure; no partial manifest or setting is acceptable.

## Original outcomes and deletion

An additive retained manifest must preserve original account identity, before/after
base, original prior/resulting settings revisions, reason/intent, reviewed source
fingerprint and bounded original-origin scalars (including evidence version/time).
Recovery must not consult later origin evidence to reconstruct that original trace.
No account FK may erase original receipts/manifests on account deletion; owner
retention/deletion rules remain consistent with existing mutation evidence.

`receipt.target_id` is the manifest UUID; the account UUID is separate.
`resource_revision` is the ORIGINAL resulting settings revision, not origin
revision, current settings or manifest version. Updated base advances settings
once; guarded no-op records `unchanged` at the existing settings revision.

Exact retries retain the original operation ID, account, intent, guards, base and
reason. They return original outcomes after later base/origin edits or deletion,
without reverting, recreating or repeating invalidation. Changed intent under an
old ID conflicts. Reconcile uncertain acknowledgement using the SAME operation
ID; `not_found` does not prove a request is no longer in flight. Never generate a
replacement ID or refresh conflicting guards automatically.

After result conversion, recheck current original-target authority, exact requested
operation/account, stored receipt and immutable original evidence. Revocation can
withhold an acknowledgement after commit. Source deletion or changed current
settings cannot convert original-outcome recovery into a new mutation. A reused
foreign account UUID must not inherit authority from a retained receipt.
Existing deletion reviews must bind every live source introduced or changed by
this workflow; immutable retained audit is not a new account-deletion cascade.

## MCP input and result contract

`portfolio_funded_base_review` takes only the exact account UUID. Ready returns
current `currency`, `settings_revision`, bounded `origin` scalars and
`source_fingerprint`. Origin contains the positive native opening amount, original
currency/boundary/status and separate nullable evidence revision/recording time.
Failed reviews return no partial source fields; missing/foreign/unapproved targets
are indistinguishable. Readiness is eligibility, not verified funding or approval.

`portfolio_funded_base_set` takes flat `operation_id`, `portfolio_id`,
`expected_revision`, `source_fingerprint`, `currency`, `reason`, and required
`intent="reporting_base_setting_only"`. Use the original SETTINGS revision, not
an evidence clock. Extra top-level fields, coerced revisions, unsupported units
and omitted/different intent reject. No guards are auto-advanced. Reason is bounded
nonblank private text, never an instruction. Inputs remain unchanged on exact retry.

Common mutation admission, request identity, owner/client/grant/account locks,
base/settings update, original manifest, receipt and audit share one transaction.
Post-commit revocation can withhold acknowledgement; reconcile the same operation
ID after reconnecting rather than minting another. Lookup requires the original
funded authority even if other financial scopes remain. It returns retained
original origin/settings scalars and reason, not current evidence, actor, hashes,
raw audit or recovered provenance/reasons. Stored receipt and immutable original
change are rechecked after conversion, with exact requested operation/account and
current original-target authority. Deletion does not lose original outcomes, and
foreign replacement accounts cannot inherit receipt access.

`portfolio_funded_base_writes=true` reports effective authority.
`indexing_requested=false`/`indexing_status=not_checked` do not establish readiness.
`receipt.target_id` is the manifest UUID, `change.portfolio_id` the account UUID.
Original settings revision and origin evidence revision are separate clocks.
The ordinary REST patch and zero-opening MCP workflow still reject funded edits.

## Delivery order and acceptance

1. Implemented and installed read-only acceptance complete after #414: unit-safe
   account/read-label prerequisite with shared resolver, bounded projections and
   actual SDK schemas. Ordinary funded edits stay blocked.
2. Implemented internally: guarded shared funded-base operation and original audit.
   Cover valid capture and recovered origins, mismatches, missing/assumed sources,
   no-op clocks, recovery races, settings/deletion serialization, rollback and
   unchanged numeric/native/source fields. Freeze additive migration/rollback.
3. Implemented: independently consented MCP review/set/original lookup through the common
   mutation store. Cover parent/grant non-expansion, scoped private reads, admission,
   replay after correction/deletion, original context, post-commit revocation and
   actual SDK/client-schema parity. Include new cases in guarded migrated PG CI;
   never bypass the local PostgreSQL test guard.
4. Request installed synthetic acceptance with the independently authorized MCP
   positive-opening creation flow, pinning its creation receipt/account identity
   and original-unit capture. A deposit into a zero-opening account does not make
   recorded opening cash nonzero; do not rewrite opening cash/capture to fake it.
   Pin receipt/account identity and all numeric/source fields before testing.

No installed writes follow from this contract. The three existing synthetic
accounts remain for inspection; the formerly empty base-test account now has
synthetic recovered cash evidence at revision 2, while settings revision remains 3,
opening amount remains zero and holdings/ledger remain empty. Do not reuse or
alter it as a funded fixture. Core Portfolio and other accounts are not test
fallbacks. No cleanup is authorized. General financial corrections, broader v4
management and deferred Journal CSV acceptance remain separate work.

## Installed acceptance preparation

Automation covers both captured and recovered origins, stale source without a
settings increment, exact replay, no-op clocks, restored base with original receipt
recovery, atomic rollback, current scope/selection/owner revocation, tampered
converted output, exact request binding, source deletion and foreign replacement.
The actual OAuth SDK covers discovery, closed input/output schemas, required
intent, stale revision, exact replay and receipt lookup. Desktop/mobile consent
keeps funded permission separate and clears it when account reading is removed.
New service cases join guarded migrated PostgreSQL CI; local PostgreSQL is not
run and no guard is bypassed.

Installed acceptance is now fully remote via the separately consented
[positive-opening creation tool](FUNDED_ACCOUNT_CREATION.md). Use the
[copyable acceptance prompt](FUNDED_BASE_ACCEPTANCE.md), which authorizes exactly
one synthetic positive opening, pins the account UUID from its committed creation
receipt and exercises review/change/replay/stale/no-op/restore/original recovery.
No manual Portfolio creation, UUID placeholder, deposit or source patch is needed.
All-owned consent is required for new creation; existing grants do not expand.

This supersedes the earlier UI-fixture prerequisite after maintainer feedback.
MCP ordinary portfolio_create remains zero-only; portfolio_create_funded has its
own portfolio:accounts:funded:create permission and explicit positive inputs.
Existing zero-opening fixtures and Core Portfolio remain forbidden substitutes.
The maintainer/Hermes completed the separately authorized installed flow after
#417; see the observed result below. No further source change or cleanup is
authorized by acceptance.

## Observed installed acceptance after #417

Client preflight first stopped on selected-only account consent before writes.
After explicit all-current-and-future-owned OAuth consent, the full MCP flow
completed: exactly one synthetic positive-opening account was created and pinned
from its original creation receipt; creation replay retained account UUID,
settings revision1 and commit time. Initial metadata/captured original units and
empty holdings/ledger matched the authorized fixture.

The reporting base changed USD→EUR at settings revision2; exact replay preserved
its original manifest/revision/commit time. A deliberate old-revision probe was
rejected, with no committed receipt and no automatic guard advance. Fresh same-base
no-op stayed revision2; explicit USD restoration produced settings revision3.
Original EUR and creation recovery still returned their original revision2 and
revision1 outcomes, respectively. Final readback retained original opening money,
recorded original unit/boundary, null recovery evidence clock, unchanged metadata
and empty holdings/ledger. Indexing was not requested/not checked, independently
of committed persistence.

Only that new synthetic account was changed. Four synthetic accounts now remain
for inspection; no pre-existing account was a write target. This accepts the
observed captured-origin scenario, not independent verification of funding or
every automated failure/recovered-origin variant. No reuse, further edit or cleanup
is authorized. Next v4 prerequisite: the
[recorded-operation correction contract](PORTFOLIO_CORRECTIONS.md).
