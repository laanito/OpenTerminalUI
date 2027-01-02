# Proposed dependent-history correction contract

**2027-01-02 · private evidence storage implemented · writer remains proposed**

A recorded mistake can affect several later lots. The proposed action removes
or replaces one target, then records the entire verified later sequence under
fresh identities. Every later economic input stays fixed. The owner must see
which recorded rows will retire, where allocations will change and what happens
to existing references before choosing to proceed.

Today the [frontier tools](PORTFOLIO_CORRECTIONS.md) correct one reversible
operation. The [internal planner](DEPENDENCY_PLANNING.md) can simulate a
bounded change on a legacy account. Neither authorizes this proposal. No new
scope, tool, profile enrollment, host setup or installed test ships with
the evidence layer. Migration 0045 adds one retained table. The consent,
commit and delivery sections below describe future work.

## Implemented evidence boundary

Apply `0045_portfolio_reconciliation` after 0044. The new
`portfolio_reconciliations` table has a unique owner and operation ID pair
and a foreign key only to the owner. It starts empty. Downgrade preserves
evidence. ORM updates and deletes are blocked. As with other private audit
records, database access control remains necessary. The content checksum
detects inconsistency and cannot authenticate a privileged database writer.

`backend/services/portfolio_reconciliation.py` provides three private helpers
for a trusted caller with existing authority and locks.

- `prove_bridge` recomputes the two complete owner/account fingerprints.
  The v2 prefix must consist of the identical v1 rows with two null reference
  fields added to each. Even an internally consistent change to a note,
  quantity, original reference or identity fails. Only counts, profiles and
  fingerprints enter the retained bridge.
- `stage_manifest` requires a clean session, both bounded prefix snapshots,
  two ordered lists of already flushed effects and the independently observed
  initial and final fingerprints. It checks each generation's header budget
  before loading its bodies. It verifies all transitions from the supplied
  prefixes, replays the original and changed sequences in memory, compares
  allocations and native lot images in original identity order, and checks
  successor references against captured creation images. The stored request
  uses the common canonical hash format. The helper flushes one manifest and
  leaves commit or rollback to the caller.
- `recover_manifest` loads by owner, account and operation ID. It checks size
  before loading private JSON, verifies the canonical envelope and rechecks
  both retained chains, mappings and content hashes. It returns only the
  original dispositions and identifying metadata. Missing records return
  `None`. Invalid evidence raises an error without a partial result. Private
  verification can run after source deletion. Delivery still requires live
  authorization and the corresponding common receipt.

No production caller currently stages these records. Only disposable tests
supply synthetic successor captures. The helper records a supplied review
fingerprint, actor and revisions. It cannot establish consent, authenticate a
review, prove a storage clock, acquire the writer's locks, verify current live
membership or issue a common receipt. Those responsibilities remain with the
future commit boundary. Keep internal-only evidence ineligible for adoption
by a public retry.

## Eligibility and failure boundary

Start with one exact owned account, an active captured v1 target and **at least
one later active captured operation**. Send a frontier-only case back to its
existing review. Prove the suffix from active membership and fingerprints,
including unrelated later cash or security events. Retired branches stay out.
Support a void or a complete amendment with the same kind, symbol and stored
lot label. A label can be empty on a FIFO sale. No change to a later input,
cross-kind placement, guessed creation, automatic lot substitution or no-op.

Use the planner's full forward proof, ordering checks and limits. At most 20
operations including the target, 100 distinct original and projected lot
references combined, 100 live holdings and 500 live transactions. Keep the
[existing source, capture and complexity limits](DEPENDENCY_PLANNING.md).
Check both generations independently, including intermediate states. Apply the
aggregate suffix budgets separately to old and new captures. Reject before
loading oversized bodies. Enforce the common 65,536-byte canonical request
limit, 4,096 nodes and depth 16. Bound the new private manifest to 1 MiB,
50,000 nodes and depth 32. Require a complete review and outcome to fit the
transport limits before committing. Never trim a disposition to fit.

Missing evidence, invalid labels, unresolved accounting ties, an unsupported
merge or creation, missing units, a sale before purchase or insufficient
selected quantity blocks the whole proposal. Unknown opening cost can stay
unknown. Keep known zero distinct. Do not fetch prices, FX, models or broker
data, infer funding, generate compensating trades or estimate tax or P&L.

## Proposed MCP authority

These names are candidates for review only. All three operations require
`connection:read`, `portfolio:read`, `portfolio:holdings`,
`portfolio:ledger` and `portfolio:evidence` on a live grant for the exact
account. Opening evidence and lot changes can be relevant even to a cash target.

| Proposed operation | Additional grants | Effect |
| --- | --- | --- |
| `portfolio_reconciliation_review` | `portfolio:history:review` | Compute a complete preview without a receipt or persisted plan |
| `portfolio_reconciliation_commit` | Review grant, `portfolio:history:write` and `portfolio:operations:write` | Apply one reviewed change and replace the verified suffix |
| `portfolio_reconciliation_operation_get` | Same as commit | Recover one original outcome by operation ID |

Both void and amend create later records, so both require recording authority.
Keep the new write grant independent of `portfolio:operations:correct`.
Neither the existing correction grant, recording grant, account administration
nor an all-owned account selection implies history access. Require explicit
client registration, new owner consent, server policy and capability discovery.
The consent text must describe the full suffix replacement, changed lot
allocations, durable audit, new IDs, account-wide order profile and unchanged
external references. Keep review and write separately selectable with enforced
dependencies. No default enrollment or upgrade of existing tokens.

Check the resource, enabled client, grant, live token, owner, scopes and current
allowed accounts at preflight, under lock, before commit and again for result
delivery after conversion. Reject a missing scope before source access. Missing,
foreign, inactive and disallowed review targets share a non-enumerating result.
An authorized caller can receive a bounded unavailability reason without raw
captures, partial IDs or a review guard. Never choose by name, primary account
or last selection. Treat notes, provenance and reasons as inert private text.

## What the owner reviews

Use a closed request with canonical portfolio and transaction UUIDs, explicit
intent, a nonblank reason of at most 2,000 characters and either null for void
or the complete validated replacement. Preserve native amounts, fee units,
opening evidence and explicit nulls. Reject omitted fields, client-selected
replacement IDs, actor overrides, caller-supplied allocations and unknown keys.

A successful review must show all of the following together.

- Exact account, target, settings revision, current and proposed profiles,
  unchanged prefix count and the original causal order of all affected rows.
- Target before and proposed after in recorded units, with fees, dates,
  lot selection and opening basis status. Show which private text fields change
  without echoing narratives. Review the supplied replacement and reason
  alongside the response. Require deliberate confirmation of that exact intent.
- Each original transaction ID and event, with a void, amend or unchanged-input
  replay disposition. List both allocation sequences, affected holding IDs and
  original and projected shares, unit basis, units and purchase labels. Mark
  missing lots separately from null basis. Include lots exhausted mid-suffix.
- Which IDs survive, retire or receive fresh successors. Refer to a future ID
  by its original ID and step position until commit. Warn that independent
  citations will keep the original IDs. Distinguish recorded order, new storage
  time and audit time. State that balances and execution are unverified.

The current simulator is only one input. A future review must add the missing
target summary, account transition, identity dispositions and output-size
checks. Compute a **separate versioned review fingerprint** over canonical
server data. Bind owner and client, exact account and target, action, reason,
replacement, settings and origin, planner version and fingerprint, old and new
profiles, complete dispositions, normalized projected states, policy version
and warnings. Bind the current grant and permitted account selection for first
application. Do not include bearer tokens or unstable wall-clock fields.
A renewed grant requires fresh review for an uncommitted proposal.
The inspection, simulation and frontier fingerprints are never interchangeable
with this guard. A fingerprint alone conveys no authority.

Commit takes the same complete request plus review version, review fingerprint,
explicit confirmation and one new common operation ID. Recompute the review
under lock. Any changed input, source, settings, origin, active membership,
capture, authority or policy requires a new review. A failed review cannot be
promoted to a write by supplying its inputs again.

## One atomic application

Follow the [common mutation transaction](MUTATION_RECEIPTS.md). Use one
server-selected tool policy and a deterministic manifest UUID in a dedicated
namespace derived from owner and operation ID. The common request hash covers
the tool, manifest target and exact commit request. Keep the original request
independent of the current access token. No client callback, nested
commit, provider, background job or independent child receipt.

1. Acquire the existing SQLite writer reservation or PostgreSQL owner lock,
   then client, grant and exact account locks in existing order. Reauthorize.
   Check the owner-wide receipt key **before requiring an active original
   transaction**. Handle duplicates as described below. Only new writes enter
   admission checks and locked review. Keep a clean flushed domain session.
2. Build the complete identity map. Allocate collision-checked server UUIDs
   for the amended target and every later transaction, even an unchanged cash
   event. A void has no successor. Retain every original effect, manifest and
   receipt. Forbid reuse of active or retained identities. Never mint a second
   common recording receipt for a replayed operation.
3. Invalidate owned portfolio and affected child research chunks in the same
   transaction. Include both current and legacy reference fields, retired,
   restored and replacement IDs, including exhausted holdings. Capture old
   membership before removal. Preserve other owners and independent Notes,
   Journal, saved evidence and citations. Request no reindex and claim no
   index readiness.
4. Remove only verified suffix rows and reconstruct the exact prefix from
   captured preimages. Verify its v1 fingerprint before enrollment. An
   exhausted prefix holding returns under its original ID only after proving
   absence and no identity conflict. Keep prefix ledger IDs, storage times and
   values. A later merge updates that same prefix lot. A lot created inside
   the suffix gets a fresh ID even if subsequently exhausted. Record all
   original-to-new, restored, retained, retired and exhausted dispositions.
5. Set profile 2 once in this transaction. Record the resulting account
   revision separately from the manifest version. Verify and retain a bridge
   between the exact v1 prefix and the same v2 prefix with null reference
   pairs. Bind both fingerprints, counts and profile values. Never compare the
   two hashes for equality or reinterpret an old effect as v2.
6. Apply the changed target if present and every later event in causal order
   using a dedicated provenance-aware path sharing the recording rules.
   Insert original reference pairs from verified creation images, with fresh
   storage times. Carry every later recorded input exactly, including notes,
   fee currencies and opening metadata. Keep old retry hashes with the old
   evidence. Do not fabricate client submissions for generated successors.
   Translate allocations through the map. Require complete v2 effects with a
   continuous pre/post chain starting at the v2 prefix. Verify each step
   against the reviewed projection after mapping fresh IDs to original
   references. Compare economic fields and allocations exactly. Validate
   fresh storage and audit fields separately. Abort on any discrepancy.
7. Flush and reread the final bounded state. Verify final membership, order,
   holdings, captures and settings. Store the immutable private manifest,
   common receipt and applied event, reverify authority and commit once.
   A known precommit failure rolls back every source, profile, invalidation,
   evidence and receipt change. An uncertain commit or lost response requires
   recovery. Never infer rollback from a timeout.

## Retention and recovery

Propose a new additive, owner-bound immutable manifest with unique owner and
operation ID. Keep it through account and transaction deletion under the
existing owner retention policy. No cascade from active financial rows.
Retain actor client and grant, request hash, exact reviewed request and guard,
original account and target, disposition map, both prefix proofs, original and
replacement effect IDs, versions and content hashes, initial and final source
guards, account revisions, audit time and a bounded original result. Preserve
the distinction between the private reason and the public receipt. No new
evidence in logs, general search or discovery.

The common receipt targets the manifest UUID, uses result `updated`, no
record ID and resource revision 1 for the immutable outcome. Return the original
ID map and dispositions with commit time. Never imply those successors are
still active. Validate stored actor, tool, request, receipt, manifest, bridge
and both retained chains on replay, lookup and delivery. Check each retained
effect against its manifest hash and adjacent fingerprints. The v1 chain starts
at the old prefix and ends at the original live source. The v2 chain starts at
the new prefix and ends at the committed source. Compare the bridge endpoints
to the recorded prefix proofs. This recovers the committed claim without
copying unrelated prefix rows into the manifest. A new review that must cross
a bridge requires independent reconstruction and verification of both prefix
encodings under lock. Receipt recovery alone cannot establish that proof.

A missing or corrupt link makes the context unavailable. Do not reconstruct a result from live rows.

| Situation | Required behavior |
| --- | --- |
| Matching owner, operation ID, tool, target and request hash | Reauthorize the original account and return the stored result with replay marked. Skip admission, active-target lookup, simulation and writes to financial rows. |
| Same ID with different request, target or tool | Return a conflict without disclosing the other result. Never adopt an internal-only manifest. |
| Timeout or restart | Look up the exact operation ID. A missing receipt can mean a request is still in flight. Under valid authority retry only the identical request and ID. Never issue a new ID to resolve uncertainty. |
| Later account edits, trades or replacement retirement | Return original evidence after current checks, even if a new review would differ. A renewed grant needs full current authority over the same account. |
| Disabled client, revoked or narrowed access, deleted or reassigned account | Withhold the result. Retention does not grant delivery rights. Recheck even if commit succeeded. |
| Old recording or correction retry | Return its own original receipt under its original policy. Never redirect it to a successor or recreate a retired source. |

Keep common bounded replay, lookup and conflict events. An unknown ID or
unrelated tool lookup returns no matching receipt. A matching receipt with
invalid evidence is an error, never a new write opportunity.

## Gates before enabling any writer

- **Storage and transition proof implemented privately.** Disposable tests
  cover repeated migration, rollback, reconstruction with no live suffix,
  corrupt or oversized bodies and foreign evidence. No enrollment is enabled.
- **Preserve account capabilities.** The [private v2 frontier](PORTFOLIO_CORRECTIONS.md)
  can now restore and amend one exact v2 effect. The public correction tools
  and original inspector remain v1-only. Before enrollment, prove authorized
  delivery under the existing narrow frontier policy and a bounded v2
  follow-up path under the new authority. Reject unverified bridge crossings. Test direct holding additions, repairs, reporting,
  history, exports, deletion and ordinary recording on enrolled accounts.
  Document profile limits and prevent incompatible older binaries from writing.
- **Atomicity and isolation.** Test injected failures after each step, parallel
  retries, conflicting IDs, concurrent recording, repair, deletion, grant
  narrowing and revocation on disposable SQLite and guarded migrated PostgreSQL.
  Verify exact pre-state after rollback, one outcome on success, unchanged
  independent references and denial after result conversion if authority changes.
- **Consumer and consent tests.** Cover all six events, merges, explicit and
  empty sale labels, prefix ties, unknown versus zero basis, backdating, fees
  in different units, stale reviews, impossible sales and later unrelated rows.
  Test closed SDK schemas, client ceilings, new consent, capability reporting,
  old-token denial and response limits before exposing tools.
- **Separate installed acceptance.** Obtain fresh authorization for a newly
  created synthetic account, pinned remotely by its exact creation receipt.
  Exercise review, stale rejection, commit, lost-response recovery, duplicate
  retry, later edits and original receipt recovery. No reuse, inspection or
  cleanup of the five protected fixtures. Never substitute a named or primary
  portfolio. This proposal authorizes no installed calls.
