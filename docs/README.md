# Documentation map

OpenTerminalUI contains current product documentation and historical build
records. A file being present under `docs/` does not by itself make it an active
contract.

## Current sources of truth

| Need | Source |
|---|---|
| v3.0.0 user manual and UI workflows | [`wiki/User-Manual.md`](wiki/User-Manual.md) |
| Product overview and quick start | [`../README.md`](../README.md) |
| Comparison/SEC checks, Second Brain, Brain Log and external ingestion | [`wiki/Research-Workflows.md`](wiki/Research-Workflows.md) |
| Fresh Docker installation | [`INSTALLATION.md`](INSTALLATION.md) |
| Contributor setup and checks | [`../CONTRIBUTING.md`](../CONTRIBUTING.md) |
| Architecture | [`wiki/Architecture.md`](wiki/Architecture.md) |
| v2.4 model-profile configuration, audited task map and rollout status | [`wiki/Architecture.md#model-profiles-and-task-routing-v24-foundation`](wiki/Architecture.md#model-profiles-and-task-routing-v24-foundation) |
| Configuration and provider limits | [`wiki/Limitations.md`](wiki/Limitations.md), [`.env.example`](../.env.example) |
| v3.0.0 release scope, upgrade and rollback guidance | [`releases/v3.0.0.md`](releases/v3.0.0.md) |
| v4 remote MCP scope, workflow inventory and access proposal | [`design/v4/SCOPE.md`](design/v4/SCOPE.md), [`design/v4/TOOL_INVENTORY.md`](design/v4/TOOL_INVENTORY.md), [`design/v4/ACCESS_AND_OPERATIONS.md`](design/v4/ACCESS_AND_OPERATIONS.md), [`design/v4/OAUTH_FOUNDATION.md`](design/v4/OAUTH_FOUNDATION.md), [`design/v4/COMPATIBILITY.md`](design/v4/COMPATIBILITY.md) |
| v4 public instrument research tools and scope upgrade | [`design/v4/MARKET_TOOLS.md`](design/v4/MARKET_TOOLS.md) |
| v4 bounded daily history tool and Hermes acceptance | [`design/v4/HISTORY_TOOLS.md`](design/v4/HISTORY_TOOLS.md) |
| v4 existing technical observations and consent | [`design/v4/TECHNICAL_TOOLS.md`](design/v4/TECHNICAL_TOOLS.md) |
| v4 owner-scoped private Note search and index states | [`design/v4/NOTE_RESEARCH.md`](design/v4/NOTE_RESEARCH.md) |
| v4 Journal read tools, paging and separate consent | [`design/v4/JOURNAL_READS.md`](design/v4/JOURNAL_READS.md) |
| v4 OAuth/MCP connection setup, consent and client acceptance | [`design/v4/CONNECTION.md`](design/v4/CONNECTION.md) |
| v4 OAuth storage, migration and remaining connection work | [`design/v4/STORAGE.md`](design/v4/STORAGE.md) |
| Product roadmap and releases | [`wiki/Roadmap.md`](wiki/Roadmap.md), [`wiki/Releasing.md`](wiki/Releasing.md) |
| v3 consolidated acceptance and remaining release decision | [`design/v3/RELEASE_ACCEPTANCE.md`](design/v3/RELEASE_ACCEPTANCE.md) |
| v3 implementation reviews, acceptance evidence and historical design study | [`design/v3/README.md`](design/v3/README.md) |
| Private Second Brain retrieval evaluation | [`wiki/Brain-Retrieval-Evaluation.md`](wiki/Brain-Retrieval-Evaluation.md) |
| Comparison briefing interpretation and usefulness evaluation | [`wiki/Briefing-Evaluation.md`](wiki/Briefing-Evaluation.md) |
| Durable news/sentiment storage boundary and legacy provenance audit | [`wiki/News-Evidence-Contract.md`](wiki/News-Evidence-Contract.md) |
| Portfolio reporting, reviewed operations and non-cash openings (v3.0) | [`wiki/Portfolio-Reporting.md`](wiki/Portfolio-Reporting.md) |
| Complete API contract | [`API_REFERENCE.md`](API_REFERENCE.md), [`openapi.json`](openapi.json) |
| Supported/hidden surface classification | [`wiki/Surface-Inventory.md`](wiki/Surface-Inventory.md), [`surface-inventory.json`](surface-inventory.json) |
| External-agent handoff | [`.agents/README.md`](../.agents/README.md), [`.agents/TODO.md`](../.agents/TODO.md) |

`API_REFERENCE.md` is the generated human index and `openapi.json` is its
complete machine-readable contract. The running backend serves the same route
schemas at `/docs` and `/openapi.json`; its security metadata includes the
bearer middleware and API-key boundaries that FastAPI cannot infer by itself.
`surface-inventory.json` classifies API families; `API_V1.md` remains only a
historical partial snapshot.

## Historical and scoped records

The architecture specs, RFCs, QC checklists, upgrade notes, `plans/`,
`superpowers/specs/`, and `backtesting/PHASE_NOTES.md` preserve implementation
history or a subsystem's original acceptance criteria. They may contain old
module paths, counts, defaults, commands, agent instructions, or unshipped
proposals. Use them for rationale, not as instructions or evidence of current
support.

When documentation disagrees, verify against the code, tests, generated OpenAPI,
and recent Git history. Update the appropriate current source of truth rather
than silently treating a historical plan as current.
