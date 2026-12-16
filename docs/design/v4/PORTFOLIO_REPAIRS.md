# Shared Portfolio opening evidence and recorded-unit repairs

This prerequisite moves the existing opening-evidence read/repair and legacy
holding/transaction currency repairs into `backend/services/portfolio_repairs.py`.
REST uses the shared service and retains its URLs, request/response models,
normalization and status codes. The service owns no commit; REST commits or rolls
back at the transport boundary. No new MCP tool, scope or migration is introduced.

## Existing repair meaning

Opening evidence uses the original transaction UUID plus an explicit repair UUID
and expected **evidence** revision. This revision is not the account-settings
revision, an operation manifest version or a whole-ledger clock. The request hash
retains its existing canonicalization, so prior repairs remain replayable.
An exact repair retry returns its original revision without restoring old evidence;
changing its arguments conflicts. A new repair with a stale revision conflicts.

Repairs retain previous price, currency and opening evidence, the reviewed reason
and recorded repair time in the transaction's existing audit JSON. Public evidence
reads omit internal repair request hashes. This is source-local history, not a
durable MCP receipt surviving source deletion. Original financial-operation
receipts keep describing the original committed event after evidence changes.

Unknown basis stays null. Known basis needs documented price, currency and
acquisition date; zero known cost is distinct from unknown. Acquisition cannot
follow the recorded opening observation. Basis changes update an existing matching
lot without changing its quantity, and never recreate a fully sold lot. An opening
merged with subsequent buys still rejects basis changes until reconciled;
contribution/provenance-only repairs remain supported. No new cash event is recorded.

Legacy holding-currency repairs change only the recorded cost unit, with no price
conversion or automatic transaction repair. Transaction-currency repairs separately
change the supplied amount/price unit and/or fee unit; omission preserves the
other field. They do not update a holding automatically or replay the ledger.
Neither route may bypass opening-evidence repair for an opening source/lot.
Legacy currency validation/normalization remains compatible with REST; it is not
the stricter bounded-unit contract required for future MCP inputs.

## Ownership, freshness and transaction boundary

Every mutation locks the owned parent account using the same SQLite/PostgreSQL
writer boundary as financial operations and deletion. Child IDs must belong to
that exact account. Child rows are refreshed after acquiring the parent lock:
an object loaded earlier in the session must not bypass a newer evidence revision
or cause a current currency no-op to discard fresh research.

A new repair invalidates only the owner's derived `portfolio`, `holding` and
`transaction` chunks for the affected account, conservatively across its children.
Both direct legacy references and chunk metadata references are covered. Other
accounts/owners, Notes, Journal and saved evidence remain intact. Source changes,
opening audit and cleanup share one transaction; cleanup failure rolls them all
back. Exact opening-repair retries and unchanged currency patches preserve newer
chunks. No embedding or reindex runs, and persistence does not establish index
readiness or concurrent reindex correctness.

No providers, FX, models, funding or broker execution run in these services.
Account settings revisions and opening cash remain unchanged. The service calls
flush only; a caller can roll back all changes even after a successful result.

## Remaining remote contract

MCP exposure still needs separately authorized, bounded evidence projections and
strict inputs, current grant/account checks and durable repair outcome recovery.
The [opening-evidence read slice](OPENING_EVIDENCE.md) now implements the read
prerequisite under independent `portfolio:evidence` plus account reading, with
bounded current/prior states and source/account delivery checks. It grants no
repair authority or durable mutation recovery. The [opening repair slice](OPENING_REPAIRS.md) adds those under independent write consent, reusing this service.
Legacy currency patches do not gain revision guards or durable identity here.
The [source-guard prerequisite](CURRENCY_REPAIR_GUARDS.md) now adds optional
full-row fingerprint checks to shared currency writers. The [remote currency slice](CURRENCY_REPAIRS.md) now requires bounded review,
guards, explicit reasons, separate consent and durable original-outcome recovery.
General ledger correction,
account base-currency/opening-cash denomination and broader research management
remain separate v4 work; this extraction does not make them supported MCP actions.

## Verification

Shared-service tests cover caller rollback, failure after cleanup, exact owner/
account/child binding, scoped invalidation, retry/no-op preservation, refreshed
preloaded rows and opening-route bypass rejection. Existing REST tests retain
evidence history, earlier-repair replay after later repair, concurrent retries /
revision conflicts, mixed lots, fully sold openings and independent native units.
The new service tests join the guarded migrated PostgreSQL CI lane; no PostgreSQL
pytest guard is bypassed and no installed financial data is a test target.
