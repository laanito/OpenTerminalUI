# Reviewed Portfolio deletion through MCP

This slice adds `portfolio_delete_review(portfolio_id)` and
`portfolio_delete(operation_id, portfolio_id, review_id)`. Deletion is separate
from account editing: it removes the account and cascaded holdings/ledger rows,
then retains the original durable outcome receipt. It is not a cash transfer,
broker order or a claim that external assets were liquidated.

## Consent, deployment and scope

Apply additive migration `0034_portfolio_delete_reviews` before using this code.
It creates only review metadata and an owner/expiry index; it does not rewrite
accounts, cash, currencies, holdings, transactions or existing receipts. Downgrade
preserves review evidence for binary rollback. ORM startup and migrated schemas
share the same table. Reviews have an owner FK but no account FK, so deletion does
not erase proof/receipt metadata; owner deletion still cascades it.

Retain all desired enrollment scopes when using
`scripts/register_oauth_client.py --update-scopes` (replacement, not append), add
`--scope portfolio:accounts:delete`, then refresh OAuth consent and actual worker
discovery. Parent `portfolio:read` is required. Editing/holdings/ledger/reporting
permissions remain independent; editing alone cannot review or delete. A selected
account grant can delete only its approved account; all-owned consent is not
required. No environment or dependency change. Public registry, Authlib, explicit
initial requests and browser decisions support all fifteen public scopes.

`connection_status.portfolio_account_deletes` identifies this destructive
permission. `financial_writes=true` now means that a connection can remove
recorded financial data through deletion; it does not imply funding, trade
recording or broker capability. Existing grants without deletion retain false.
Account editing alone remains metadata-only with financial_writes=false.

## What the review covers

Review returns a random UUID, account settings revision, lot/transaction counts,
recorded currency, whether recorded opening cash is nonzero, creation/expiry times
and fixed effect/retention semantics. It returns no source body, monetary amount,
market valuation, narrative, operation JSON or fingerprint. No provider, model or
embedding call runs. Review writes bounded operational metadata, not domain data.

The manifest is owner/target-bound and lives for ten minutes. It stores a versioned
SHA-256 of the **full bounded persisted account, holding and transaction columns**,
including amounts, notes, timestamps and embedded opening/repair evidence. Only
the hash, settings revision, counts and lifecycle metadata persist. This guards
content changes that the settings revision or a membership hash cannot detect.
Canonical JSON key ordering is used; this is a current-content comparison, not a
change-history clock, point-in-time market record or immutable economic audit.
A change later reversed to identical persisted content need not be observable.

At most 100 holdings, 500 transactions, 250,000 source-cast characters and 1 MiB
canonical UTF-8 data are accepted. SQL checks bounded row counts and text sizes
before full source materialization. Oversized, malformed or nonfinite sources
produce no usable review; no sampling/truncation authorizes partial deletion.
There are at most 100 unexpired/used-not-yet-expired manifests per owner. Expired
manifests for that owner are pruned on the next review transaction. This is bounded
per-owner metadata, not a general service admission/cleanup claim. Reviews are
not user-created research and are excluded from Brain indexing.

## Guarded commit and recovery

Review and execution use the existing owner/client/grant mutation lock order and
account lock. Current holding, operation and currency/evidence writers already
lock the parent account. Snapshot queries also lock existing children; PostgreSQL
parent FOR UPDATE blocks new foreign-key children. SQLite reserves its writer.
The supported domain writers therefore serialize against deletion. Arbitrary
administrative SQL with disabled constraints is outside this contract.

A NEW delete verifies current authority, an owner/target-matching unused unexpired
review and its fingerprint version, then recomputes all guarded content under the
locks. Any different settings/content/count, wrong/expired/used review or exceeded
bound rejects with no deletion or mutation receipt. Expiry is rechecked after the
source comparison too. Never silently obtain a replacement review to bypass a
conflict: the user must review and authorize the intended current target again.

Review consumption, source deletion, owned derived-index cleanup, durable receipt
and bounded audit commit atomically. Cleanup failure rolls all of them back.
`resource_revision` in a deletion receipt is the last removed **settings** version,
not a holdings/ledger content clock. A receipt can acknowledge removal of populated
financial records, which is why destructive consent and the financial flag matter.

For exact retries, keep the same operation ID, account UUID and review UUID.
An original committed receipt returns before fresh review/source checks, so expiry,
consumption or source absence never causes a second delete or a lost outcome.
Reusing an operation ID with another review/target/action conflicts. A consumed
review cannot authorize a different new operation. After response loss, call
`portfolio_account_operation_get` with the SAME operation ID before any retry.
Its replayed=true means an existing receipt was delivered, irrespective of whether
an earlier explicit retry happened. A not_found receipt is not proof that an
in-flight write cannot still commit.

Recovery is discoverable under either account editing or deletion plus reading,
but the **original action's** permission and target-account authority gate each
returned receipt. Delete-only cannot recover edit/create receipts and vice versa.
Receipts survive deletion and renewed grants; account transfer or removed target
permission withholds them. Delivery rechecks live original-action authority and
owner/target binding after conversion. A withheld acknowledgement can follow a
successful commit; errors direct same-operation recovery, never a replacement ID.

## Retained data and boundaries

Shared deletion invalidates only owned derived Portfolio/holding/transaction
chunks before database cascades remove their account/lot/transaction sources.
Independent contextual Notes, Journal entries, saved Brain/comparison evidence
and original mutation receipts are retained; they are not silently bulk-deleted
or rewritten. They can retain historical references to the deleted IDs. Derived
cache activity is not a reason to delete original research or expand the guard to
unrelated source families. Concurrent reindex freshness remains a broader research
gate; a deletion receipt does not certify vector-index readiness.

No new funding/currency-edit/trade/correction/import/export/fund tools are implied.
Those and the wider remote/research/operational contracts remain v4 work. Journal
CSV installed testing remains explicitly deferred.

## Verification and installed test

Synthetic contracts cover scalar/narrative/JSON/membership changes, expiry
including lock-wait expiry, consumption, owner/target/scope guards, rollback,
bounds/admission, original-action receipt authority, concurrent retries and
post-commit acknowledgement withholding. Frozen migration tests preserve source
rows and review evidence on repeat upgrade/binary rollback. The guarded PostgreSQL
lane gains the deletion contracts; no pytest guard is bypassed. A separate actual
PostgreSQL probe upgrades the preceding schema with populated synthetic financial
rows and checks both child-writer/deletion race orders, cascade/consumption and
expiry-safe receipt replay. SDK tests exercise complete and independent
delete-only consent; desktop/mobile browser checks cover destructive disclosure.
After merged #396, the maintainer accepts the installed Hermes synthetic-only
empty-account flow: exact-name/metadata/UUID pinning, zero-cash/zero-child review,
committed deletion, exact idempotent replay, original receipt recovery and final
not_found. The same pinned target/operation/review were retained throughout; no
other account was a write target. No private IDs, operation/review IDs, dates,
amounts or existing-account data copied. Changed-source, expiry, quota and
concurrency cases remain automated coverage, not newly claimed installed cases.

After #399, the maintainer also accepts the populated synthetic operation-account
cleanup: original pinned identity and metadata, six transaction identities and two
expected holdings verified, matching unexpired review, one committed deletion,
original cleanup receipt recovery and final not_found. The account and its children
were removed; independent contextual Notes, Journal, saved research and operation
receipts were retained. No other account was a write target. Indexing was not
requested and remained not_checked; this establishes no index-readiness claim.
Both previous synthetic Portfolio accounts are now gone. Do not recreate them or
rerun their accepted tests. No private identifiers, operation/review identities or
commit times are reproduced here.

The following initial metadata-account test prompt is archived for reference,
not fresh authorization. Its target was already deleted. A future test requires
an explicitly authorized synthetic target; no existing real account is a fallback.

```text
Test OTUI MCP deletion ONLY for the prior synthetic account named exactly
"SYNTH-MCP account metadata test". Its deletion is authorized for this test.
Do not delete or edit any other account, or fund/trade/transfer cash/reindex.
1. Confirm connection_status: portfolio_account_deletes=true,
   financial_writes=true, portfolio_delete_review/delete/account_operation_get
   available. This financial flag means record removal, not trading capability.
2. Use portfolio_list/get to identify exactly ONE matching synthetic account;
   follow returned pages if needed. Verify USD, zero recorded opening cash and
   the synthetic reviewed mandate. If absent, ambiguous, inaccessible or changed
   from this synthetic purpose, STOP without creating/substituting anything.
3. Run portfolio_delete_review on its exact UUID. Require ready, zero holdings,
   zero transactions, recorded_opening_cash_nonzero=false and USD. Inspect
   effect/retention semantics and expiry. If anything differs, STOP.
4. Choose one unique bounded ASCII operation ID. Call portfolio_delete with
   that ID, the exact synthetic UUID and the returned review_id. Keep these
   original arguments unchanged. On uncertain acknowledgement, reconcile via
   portfolio_account_operation_get first. Never auto-refresh a conflicting or
   expired review, and never generate a replacement operation ID for uncertainty.
5. Replay the exact delete once. Confirm replayed=true and unchanged target,
   last removed settings revision and commit time. Recover its original receipt.
6. portfolio_get must now return not_found for that synthetic UUID. Do not
   recreate it. Confirm no funding/trading/other-account changes or CSV test.
Report only observed results; omit IDs, operation IDs and private existing data.
```
