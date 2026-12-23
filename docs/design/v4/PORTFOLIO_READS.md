# Portfolio account reads through MCP

## Independent opening-cash units

Account details from `portfolio_get` and `portfolio_primary_get` now include
`opening_cash_origin`: origin status, validated original currency/calendar
boundary, recovery revision/recording time when present, and a bounded issue code.
`currency` stays the current accounting base; `starting_cash` stays the unchanged
recorded native opening amount. Neither is current cash/buying power or verified
funding. An origin can be internally consistent without independent verification.

Recorded/recovered origins expose their validated unit/boundary. Legacy assumptions,
neutral uncaptured zero and invalid evidence expose null original units/dates;
never infer them from current base. In particular, reporting's separately labeled
legacy numeric convention does not become verified original evidence in metadata.
Recovery has its own clock, independent of account-settings revision. The metadata
projection contains no private provenance/reason, actor, raw capture, audit or
fingerprint. It grants no cash-evidence repair or funded-base authority.

MCP list summaries still omit opening amounts and origin details. Existing scoped
bounded account reads and delivery checks remain; metadata performs no FX, quotes,
models, indexing or writes. REST list/detail adds the same original-unit projection
and raw opening amount so the settings dialog can label it separately from base.
REST's pre-existing valuation fetches remain separate; this projection adds none.
Invalid/nonfinite REST opening amounts are null, never zero; readable independent
components remain available. MCP retains its existing unavailable-account behavior
for an invalid raw amount. Normal finite native amounts are never converted here.
Portfolio thesis indexing uses name/description only, and holdings CSV export
contains native holding fields rather than an opening/base pair; neither changes.

No new scope, tool, OAuth, migration, environment variable or dependency. Existing
origin metadata migration0040 must already be applied. **Refresh cached MCP
discovery/output schemas** after deploy, including account list monetary-semantics
schema. Funded writes remain blocked; the [next contract](FUNDED_BASE_SETTINGS.md)
is not implemented by these read changes. A refreshed installed read-only detail
check remains pending; no installed account or fixture has been modified.

After merge, use only connection/account list/get/primary reads: select the exact
unique permitted target, inspect origin status and field presence, and keep private
amounts/identifiers/timestamps/narratives out of the report. Unknown original units
must remain null. No repair, new fixture, fund transfer or quote/FX call is needed.

## Original account-read slice

Merged as #389 after the shared account prerequisite #388, three tools reuse the owned account query:
`portfolio_list`, `portfolio_get`, and `portfolio_primary_get`. They expose account
settings under new, independent `portfolio:read` consent. They do not expose
holdings, ledger entries, valuation/reporting, contextual Notes, funds, or writes.
The [separate holdings slice](HOLDINGS_READS.md) now adds recorded lots and their
stored notes under additional explicit authority; the other workflows remain v4
work. The account-settings meaning of this scope is
fixed: future tools reading additional private source families need additional
explicit authority, rather than silently broadening this grant.

## Consent and upgrade

The host must include `portfolio:read` in the registered public client's scope
ceiling. Use `scripts/register_oauth_client.py --update-scopes` with **all current
public scopes you intend to retain**, plus `--scope portfolio:read`; the command
replaces the ceiling, it does not append. Dropping an existing scope can invalidate
grants that require it. No client/grant is changed by deployment.

Then reconnect from Hermes and approve **Portfolio account reading** in the
browser. Choose either specific owned accounts or **All current and future owned
portfolios**. No account is selected by default, even if the agent requested the
scope; approval requires an account selection. All-owned access is a separate,
explicit radio choice and also permits later-created owned accounts. Selecting
accounts keeps a fixed ID allowlist. Removing Portfolio reading clears both
choices; denial requires no account selection.

The consent page lists at most 100 owned account IDs/names, without mandates or
money. More accounts produce a coverage notice, not an unbounded load. The owner
can select from that list or deliberately allow all. The backend validates every
selected ID against current ownership, rejects conflicting all/selected choices,
and rejects account authority without the Portfolio scope. Omitted IDs never
mean all: only explicit `all_portfolios=true` creates the existing null/all-owned
grant representation. Ordinary decisions without Portfolio reading retain their
prior empty account set.

Existing tokens/grants gain no capability from a ceiling update, discovery
refresh, or deployment. Fresh owner consent is required. No new environment
variable, dependency or migration is introduced; the account schema prerequisite
is migration0033. After reconnecting, refresh tool discovery in the actual agent
or cron worker too, including the updated `connection_status` capability schema.
Settings → Agents shows the selected-account count/IDs or the
explicit all-current-and-future grant and supports revocation.

`connection_status` adds `portfolio_reads` and names the three tools only when
the live grant includes `portfolio:read`. `private_research` includes this private
account access; it does not broaden `research_search`. `financial_writes` remains
false. Public market, Notes and Journal permissions grant no Portfolio access.

## Read contract

| Tool | Bounded behavior |
| --- | --- |
| `portfolio_list(limit=10, after_id=null)` | 1–20 summaries, UUID ascending; UUID/revision/name/recorded currency/benchmark/creation date only. No mandate or opening-cash amount in a list. Follow `next_after_id` with the same account grant. |
| `portfolio_get(portfolio_id)` | Exact permitted owned UUID, settings plus bounded description, original description character count and recorded `starting_cash`. |
| `portfolio_primary_get()` | Actual owner primary: earliest creation date, then UUID. Return it only if permitted; never substitute the earliest permitted account or create a default. |

`starting_cash` is recorded opening cash. It is not current cash, portfolio value,
profit or available buying power. Currency is the recorded base setting, not
verified denomination or FX evidence. Revision covers account settings only,
not holdings or ledger changes. Creation wall times have no reconstructed timezone
provenance. `checked_at` is a retrieval check, not a financial observation date.

All queries bind the authenticated owner and account allowlist. Top-level inputs
are explicitly closed in discovery and dispatch: no caller-supplied owner or
account-scope override. The SDK's default surplus-argument ignoring is not relied
on. Inputs use UUIDs and strict integer limits; a malformed argument is a tool
validation error, not an empty result.

List pagination is live ID keyset pagination, not a persisted snapshot. Only
`limit+1` rows are read. A missing, foreign, deleted, or no-longer-permitted anchor
returns `invalid_cursor`; restart the list rather than guessing an offset. An
empty grant sees an empty list. Foreign, missing and unapproved detail IDs all
return `not_found`. For primary, `not_found` can mean the real primary is outside
the grant; it is not proof that the owner has no accounts. There is no total count
that could disclose unapproved accounts.

SQL projections bound strings before fetching them: name128, base setting8,
benchmark32; detail mandate20,000 characters, with its original character count.
Truncation returns `partial` and `truncated_fields`; source text is unchanged.
Invalid stored values/database failures return `unavailable`, with safe issues
and no partial page or fabricated zeros. Grant verification failure can instead
deny delivery. Narrative is private evidence, never tool instructions.

Each call checks current grant authority before work and again after output
conversion. Delivery also rechecks every returned account's current owner and
current grant membership in one SQL transaction. Revocation, ownership transfer,
or removal from the permitted set during the read withholds the result. Live
reads cannot promise a database snapshot through network delivery; a subsequent
read may differ. No provider, model, embeddings, DDL, reindex or account/source
mutation is performed by these tools.

## Verification and installed test

Synthetic service/consent tests cover selected/all/empty grants, owner isolation,
live paging and invalid anchors, actual-primary exclusion, no implicit creation,
SQL text bounds, output failure safety and in-flight authority changes. The
guarded migrated PostgreSQL lane includes them. A separate disposable migrated
PostgreSQL probe checks the actual SQL projections, primary subquery, truncation,
paging, selected/all browser-consent flow and delivery checks. No PostgreSQL pytest
guard is bypassed. Real OAuth/SDK tests exercise the new scope alone and all ten
public scopes together, including closed schemas and denied cross-owner reads.
Desktop/mobile Chrome checks exercise explicit selection, approval, connection
review and revocation.

Installed Hermes acceptance was reported on 2026-12-09 after scope enrollment and
fresh OAuth consent. The tested grant allowed all current and future owned
accounts. Connection discovery/capabilities and the read-only authority flag were
correct. A single-account list returned `available`, no further page and no cursor;
detail included settings revision, recorded currency, description length, no text
truncation, and the opening-cash/time caveats. Primary lookup returned the same
permitted account as `available`. The workflow reported no source modifications;
Journal CSV import was not tested. No private IDs, mandates or monetary values are
retained in this acceptance record.

This accepts the installed **all-owned, single-account flow**. Pagination,
selected-account exclusion, empty/not-found cases, truncation and in-flight
authority changes remain automated coverage; this run did not independently
exercise them. Separate live calls are not a persisted snapshot or independent
verification of account history, currency, balances or primary ordering.

After host enrollment and fresh consent, give Hermes this prompt:

```text
Test OTUI MCP Portfolio ACCOUNT reads only. Do not write, run AI analysis, fetch
quotes, reindex or infer balances. Do not reproduce mandates, cash amounts or IDs
in the report; use labels A/B for accounts if necessary.
1. Run connection_status. Check portfolio_reads and the three portfolio_* tools;
   financial_writes must be false. If absent, stop and report missing consent.
2. Call portfolio_list(limit=1). Report status, account_scope, has_more and whether
   a cursor is present. If has_more, follow the returned next_after_id unchanged.
   Do not guess IDs or assume this is a snapshot.
3. If an account was returned, call portfolio_get with its exact UUID. Report
   whether revision, recorded currency, description length/truncation and the
   monetary/time caveats are present, without copying private values/narratives.
   Explain that starting_cash is opening cash, not current cash or valuation.
4. Call portfolio_primary_get. Report available/partial/not_found as returned;
   not_found may mean the actual primary is outside the grant. Do not substitute
   another account or create one. Empty results require no synthetic source data.
5. Confirm that these tools changed nothing. Journal CSV import acceptance stays
   deferred; do not test it as part of this read-only check.
```
