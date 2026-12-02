# OpenTerminalUI Wiki

OpenTerminalUI is a self-hosted research terminal for US/EU equities and crypto,
with intentional provider-gated NSE/BSE F&O support. **v3.0.0 — A readable terminal**
was published on **2026-12-02** from `59ab9f7`, after acceptance #363 and release-prep
#364. All final candidate integrity, three browser shards, aggregate, fresh-stack
and PostgreSQL checks passed. See the
[v3.0.0 release](https://github.com/laanito/OpenTerminalUI/releases/tag/v3.0.0).

The overhaul covers the shared shell, all 80 retained render entries and optional,
default-off Mosaic: chart-first instrument research, operation-first consolidated
Portfolio and readable private/saved evidence. The [terminal manual](User-Manual.md)
and current screenshots describe the implemented workflows. Synthetic UI evidence
does not certify live providers or experimental model methods.

Read the [release notes](../releases/v3.0.0.md) before upgrading: migrations
0021–0024 preserve legacy data, while mutual-fund rows need explicit trusted-host
ownership recovery to reappear. Password reset and rollback limits are also
covered. Deployment belongs to the host operator; no production DB action was
performed by the coding agent. v4 targets a curated OTUI MCP, v5 retained
functionality/provider repair, and v6+ new capabilities.

> **North star.** An open, private terminal that helps an individual invest *without being fooled* — by markets, by hype, or by themselves — through AI-native research you can grow privately. Bloomberg parity is pursued only "just enough to be credible"; the differentiation is being AI-native, private, open, and multi-asset. See the [Roadmap](Roadmap) for the full direction.

## v3.0.0 release candidate

The frontend/manual/screenshot acceptance work is merged through #363. Versions
and generated API metadata now prepare v3.0.0; its release-prep PR must pass checks
and merge before tagging. Read the [release notes](../releases/v3.0.0.md), especially
upgrade/ownership recovery and rollback limits. v2.8.0 remains the published tag.

## Current Product Focus

- Terminal Noir shell (dark-first, dense UI, keyboard-first)
- GO Command Bar + ticker tape + market status bar
- Launchpad multi-panel workspace
- Security Hub (DES-style) for ticker-centric research
- DenseTable component for high-throughput market tables
- Chart workstation with crosshair sync, overlays, and volume profile
- Portfolio manager + multi-market screener + alerts/news sentiment
- Crypto fundamentals: tokenomics, on-chain TVL & fees, valuation ratios (CoinGecko + DefiLlama)
- Provider-agnostic Fast/Deep model profiles (Ollama default) for research synthesis,
  news sentiment, emotion and query classification
- User-selected cross-market comparisons with dated source, currency and coverage disclosures
- On-demand SEC source-filing checks for exact selected US facts
- Explicit comparison briefings with snapshot inspection, cancellation and
  visible evidence scope, explicit saved review and linked rerun/refresh; no automatic indexing
- Time-aware private Notes/Second Brain and saved Brain Log research memos
- Base-currency portfolio accounting with explicit partial results when FX is missing

## Quick Links

- [Terminal manual — v3.0.0](User-Manual.md)

- [Mutual-fund ownership and upgrade recovery](Mutual-Fund-Ownership.md)

- [Password changes and operator recovery](Password-Management.md)

- [Getting Started](Getting-Started)
- [Features](Features)
- [Research Workflows](Research-Workflows) — comparisons/SEC checks, dated notes, saved answers and external ingestion
- [Portfolio Reporting](Portfolio-Reporting) — v3 read-only API, scope and accounting limits
- [Architecture](Architecture)
- [Data Providers](Data-Providers)
- [Limitations](Limitations) — what works keyless vs. needs keys, and honest caveats
- [Contributing](Contributing)
- [Roadmap](Roadmap) — current release scope and later, unscheduled generation work
- [Releasing](Releasing) — how we cut a tagged release

## Smoke Routes

- `/equity/stocks`
- `/equity/security/:ticker`
- `/equity/launchpad`
- `/equity/chart-workstation`
- `/equity/compare`
- `/equity/market-context` (contextual comparison, distinct from chart Compare)
- `/equity/notes`
- `/equity/brain` (Second Brain and Brain Log)
- `/equity/journal`
- `/equity/screener`
- `/equity/portfolio?view=manager`
