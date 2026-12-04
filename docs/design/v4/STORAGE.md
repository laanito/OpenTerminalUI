# OAuth persistent lifecycle foundation

Implementation slice after merged #370. The storage service and migration exist;
**OAuth/MCP HTTP endpoints, browser consent and connection settings UI are not yet
enabled**. No application MCP/Authlib dependency is added. The isolated compatibility
probe remains separate from this production storage code.

Current connection work is documented in [CONNECTION.md](CONNECTION.md): opt-in
consent, revocation and the narrow `connection:read` tool. Earlier slice boundaries
below describe their implementation stage, not the current complete status.

## Boundary and contracts

`backend/services/oauth/store.py` owns short database transactions using an injected
session factory. Its client registration and grant/code creation methods are
internal trusted-control-plane operations. A future adapter must establish host/
admin or browser consent authority before calling them; a caller-supplied owner ID
is not authentication. They must not be exposed as arbitrary HTTP/MCP methods.

- Client registration is explicit public-client pre-registration with exact
  redirect matching. HTTPS callbacks and explicitly registered native loopback
  HTTP callbacks are allowed. There is no dynamic registration or client-metadata
  URL fetcher in this slice.
- Grants bind owner, client, issuer, MCP resource, named capabilities and optional
  owned account restrictions. `None` means all owned accounts; `[]` means no
  portfolio access. Ownership is checked again for a requested account, so a saved
  account ID cannot grant access after its ownership changes.
- Only `research:read` is accepted initially. This does not authorize the future
  Journal, Portfolio or all-private-source retrieval surfaces; their capabilities
  and service checks still need implementation. No existing agent/key gains scope.
- Codes have a mandatory S256 challenge, exact redirect/client/resource binding
  and a short expiry. Only their digest and public challenge are stored. Verifiers
  are validated, compared and discarded. A code is consumed once.
- Access and refresh credentials are independent high-entropy opaque values;
  only SHA-256 digests are stored. Token-pair representations hide raw values.
  Browser access/refresh tokens and existing API keys cannot authenticate here;
  the browser JWT decoder also rejects the new opaque access values. Test/dev
  auth bypass flags do not alter this verifier.
- Refresh rotates the credential and preserves the grant's current scope. This
  initial contract accepts an omitted or identical scope, rejects widening or
  narrowing explicitly, and distinguishes an empty scope from omission.
- Access verification checks live owner/client/grant/family state, issuer/resource,
  expiration, required capabilities and any requested account. It does not cache
  principal authority across calls or bypass the target domain service's rules.
- Grants can be listed with bounded pagination and revoked only under their owner.
  Revocation is idempotent and invalidates subsequent verification/refresh. It
  cannot undo an operation already committed by another service.

## Atomicity and uncertain acknowledgements

Every lifecycle mutation first writes the grant row, serializing code redemption,
refresh and revocation across processes. PostgreSQL takes a row write lock; SQLite
serializes writers. The internal `revision` counter is a serialization primitive,
not the future user-facing financial edit revision. Mint/consume/audit share one
transaction; a failure rolls all three back. There is no network or model call
inside it.

Verified code reuse revokes its issued token family. Consumed refresh reuse revokes
that family and all descendants, without revoking independent families or agents.
The reuse revocation **commits before** the service returns `invalid_grant`.
Otherwise raising an error inside a transaction could accidentally undo it.

The replay policy is conservative: two simultaneous uses yield one issuance and
one reuse rejection, leaving that family revoked. Clients must serialize refresh
and reauthorize after a lost token-exchange acknowledgement; they must not retry
an already consumed code/refresh indefinitely. This is separate from durable
financial mutation receipts still to implement.

## Configuration and migration

`OAuthSettings` requires explicit canonical issuer/resource URLs. They are never
inferred from Host/forwarded headers. Remote URLs require HTTPS; an explicit
boolean permits HTTP only for loopback development. Query/fragment/credentials,
noncanonical or ambiguous paths, and invalid lifetime bounds are rejected.
Settings are not loaded or enabled by application startup yet; runtime environment
wiring, proxy guidance and discovery belong with the future HTTP adapter.

Initial defaults: code 5 minutes, access 15 minutes, refresh family 30 days, grant
90 days. Access/refresh expiry is capped by family/grant expiry; refresh does not
extend the family's absolute lifetime. Subsequent policy changes need explicit
review rather than silently inheriting browser-session behavior.

Migration `0025_oauth_storage` adds seven tables: clients, grants, codes, token
families, access digests, refresh digests and lifecycle audit events. It
uses portable JSON/integer epoch time types, indexed ownership/family lookups,
foreign keys and a grant/code consistency constraint. It does not backfill browser
sessions/API keys, modify financial rows or assign additional permissions.
The downgrade preserves OAuth tables and revocation evidence; earlier binaries
ignore them. No production database action was performed for this slice.

Lifecycle audit contains grant reference, event kind and time, with owner/client
identity available through the grant. It has no credentials, arbitrary input or
private research bodies. This is operational evidence, not a tamper-proof archive;
owner deletion cascades through owned OAuth records. Expired-token/audit cleanup
policy and a bounded pruning job remain to define before exposed-service release.

## Validation and remaining work

The focused local suite passes 71 tests on Python 3.12.16/SQLite (41 new storage/
migration cases plus existing auth/security checks).
New cases exercise real concurrent database sessions, reuse revocation persistence,
transaction failure rollback, restart/re-instantiation, expiry, owner/account
isolation, token-domain separation and safe URL policy. Migration tests compare
ORM/schema constraints and PostgreSQL DDL, preserve existing data, and accept a
metadata-created database. A full fresh temporary SQLite Alembic upgrade reaches
0025. The same lifecycle suite is included in the guarded disposable PostgreSQL
CI lane; its real PostgreSQL result is pending CI, not inferred from SQLite/DDL.

Next add persisted pending authorization/consent, authenticated consent and
connection review/revocation, then wire Authlib and the SDK to these services and
exercise the first protected read flow. Wire password/recovery/client-disable
policies, log redaction, request bounds, TLS/Origin/Host/proxy handling and actual
Hermes login acceptance before calling the external OAuth surface ready. The full
Journal/Portfolio management minimum and safe mutation contracts remain unchanged.
