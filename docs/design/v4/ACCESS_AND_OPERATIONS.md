# v4 proposed access and mutation model

Proposal after scope #367, 2026-12-03. Product scope is agreed; authentication,
exact capabilities, SDK/transport pins and detailed correction semantics still
need a decision. This document proposes behavior rather than claiming code exists.
See the [workflow inventory](TOOL_INVENTORY.md) for actual contracts and gaps.

## Connection and authority

An owner connects a named agent once, choosing its capabilities and, where useful,
which owned portfolios it can manage. The agent can then operate unattended within
that grant. No generic administrator credential, browser password or user ID in
tool arguments confers authority. Existing browser sessions, Notes ingestion and
old terminal API keys retain their contracts without implicit privilege expansion.

Proposed capability boundaries (names not frozen):

| Capability group | Authority |
| --- | --- |
| Market research read | Public instrument/history/technical evidence through supported terminal workflows. |
| Private research read | Selected private source types and saved evidence, always owner-scoped. Portfolio and Journal data also require their corresponding read authority; a generic search permission cannot bypass a domain restriction. |
| Notes ingestion/write | Stable external upsert; any broader contextual Note write requires an owned target/reference and the corresponding domain authority. |
| Journal read / write / delete / import | Read/list, ordinary lifecycle edits including close/reopen, deletion and bulk ingestion as distinct choices. |
| Portfolio read / write / delete / import / correction | Reporting/ledger reads; normal account/operation/research/evidence management; account deletion, imports and financial correction separately grantable. Restrict to explicit owned accounts or all owned accounts as chosen at grant time. |
| Model generation | Explicit Brain/briefing generation, with domain evidence permissions, time/cost bounds and recorded model/source scope. Evidence retrieval alone does not grant inference. |

Existing server permissions still apply; a grant cannot elevate the owner's
server authority. Apply the same restrictions to discovery, calls, receipts,
exports, streamed events and cached/retrieved private evidence. An index holding
Journal/Portfolio text must not leak those domains through a broader research
search. Revocation and grant changes must affect subsequent calls and replays.

Ordinary granted writes need no repeated human confirmation. Destructive or
restricted operations may require a separately enabled capability or an owner-
configured approval policy. Decide that policy explicitly; a client-supplied
`confirm=true` is not a substitute for authorization.

## Authentication decision pending

Preferred interoperability direction: remote Streamable HTTP using the standard
MCP HTTP authorization flow, issuing resource-bound tokens against OTUI account/
agent grants. This needs protected-resource discovery and an authorization-server
integration; the existing login JWT/API-key implementation is not already that
flow. Reuse trusted identity and revocation, not browser-token impersonation.

Alternative for the first Hermes deployment: an explicitly limited private-client
profile using a newly issued, scoped/revocable agent credential. That can simplify
headless configuration but must not be presented as standard OAuth discovery or
universal MCP-client compatibility. Existing `otui_` keys do not automatically
become such credentials. The maintainer preference is being discussed; do not
implement both profiles by default or silently lock in one here.

References checked 2026-12-03:
[standard transports](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports),
[HTTP authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization).
Choose and test an SDK/protocol version compatible with the project's runtime and
actual clients before pinning dependencies. A mounted `/mcp` endpoint needs its own
verified authentication boundary: the current browser middleware guards `/api`,
not arbitrary mounts. Session IDs, tool visibility and descriptive annotations
are not authorization.

## Mutation contract

- Use a caller-stable operation identity for each intended mutation, plus typed
  target/input and the expected resource revision where applicable. Persist a
  receipt atomically with the domain write. Bind identity to owner, operation,
  target and canonical payload hash; conflicting reuse returns a conflict.
- Replaying the same authorized operation returns its stored receipt rather than
  creating another Journal entry, account, import row or financial event. Credential
  rotation must not turn a retry into a new operation. Recheck current authority
  before returning a cached receipt or resolving an uncertain outcome.
- A stale revision must conflict rather than silently overwrite another actor's
  changes. Validate all economic/ownership invariants in the shared service.
  Do not hold database transactions/locks while waiting for model/provider calls.
- Define batch import validation/commit boundaries and row identities explicitly.
  Report committed, rejected and unattempted rows so recovery does not repeat
  earlier purchases. Do not claim an existing partial browser import is atomic.
- Give writes a clear persisted outcome, resource/revision and receipt/operation
  identity. Indexing and other follow-up work have separate status. Losing an HTTP
  response or cancelling a call does not prove a committed write was undone.
- Audit actor/grant, tool, target, operation, outcome and timestamps with appropriate
  retention/access. Never log credentials, and do not copy private research bodies
  into broadly accessible protocol/audit logs by default. Storage/retention and
  revision/receipt migrations need additive SQLite/PostgreSQL-safe design.

Use MCP's actual protocol errors for protocol problems, and typed domain results
for missing/partial evidence, denied scope, conflicts and uncertain acknowledgements.
Do not ask the model to infer whether a write happened from an exception string.

## Next decisions

Settle the initial remote authentication/client profile, capability boundaries
and destructive-action policy. Then specify ledger correction and import semantics,
shared service/receipt/revision changes, and slice the implementation using the
inventory. The agreed Journal/Portfolio management lifecycle remains the finish
line; these prerequisites must not quietly reduce it to read-only access.
