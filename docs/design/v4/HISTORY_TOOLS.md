# Bounded daily history through MCP

After merged #374, the maintainer's Hermes report confirms authenticated discovery,
listing resolution and exact-ID quotes. Apple returned a reported Yahoo timestamp;
Bitcoin correctly remained partial without established adapter provider/market time.
SAP.DE coverage and the separately diagnosed catalogue index issue remain open;
that successful test does not establish a database repair.

After merged #375, the maintainer's 2026-12-06 Hermes report accepts history for
the tested Apple/BTC and related listings. Equity observations end at the last
reported market date and crypto retains its own daily window. The same two
catalogue IDs still return not_found, consistent with the earlier index finding;
its repair remains unconfirmed. Repeated UNIBTC values are a later source-quality
review item, not something this tool validates or fills.

## Contract

`instrument_history(canonical_id, lookback_calendar_days=90)` reads one exact
persisted catalogue listing's daily closing-price history. The lookback accepts
strict integers from **2 to 181 UTC calendar dates**, including the retrieval date.
The interval is always `1d`; callers cannot request intraday, arbitrary dates,
URLs or unbounded output. Use `instrument_resolve` for an ID rather than guessing.

The result includes catalogue identity, requested lookback, retrieval time, status,
issues and a bounded `history` evidence object. That object preserves:

- Requested versus actually observed date bounds, observation count and at most
  181 own-date points, each with `provider_close` and `adjusted_close`.
- Actual source/feed, reported symbol, native quote unit and exchange timezone.
- The existing `yahoo_reported_adjclose` basis and deterministic `input_id`.
- Explicit adjustment, session and bar-completion verification limitations.

These are **closing prices, not OHLCV bars**, broker fills or total-return
performance. Provider closes are not relabelled as verified unadjusted prices.
Units such as GBp are preserved without conversion. A difference from the catalogue
unit produces `partial` with an issue. Stale input likewise remains labelled and
partial; the existing seven-day freshness heuristic is not an audited exchange
calendar or a live-feed guarantee. Daily UTC dates do not imply simultaneous closes.

## Existing evidence service, no new interpretation

The tool reuses the standalone technical snapshot collector and its strict
original-source daily-history validation. Only its validated input history is
projected into the tool result; calculated indicators and synthesis are not exposed.
No model/embedding call, private research read, indexing or saved capture occurs.
A short valid history can be available even when it cannot warm up technical measures.

The shared fetcher is called with `3mo` for requests up to 90 days and `6mo` above
that. The selected requested window is enforced by the evidence parser. Catalogue
sessions close before provider IO; the entire provider/factory operation has a
15-second deadline. Cancellation propagates and live grant checks suppress results
if permission is revoked during collection.

As with quotes, only supported equity/ETF/crypto catalogue listings with explicit
provider mappings are accepted initially; NSE/BSE and other instrument types are
unsupported. The reused history contract additionally bounds provider symbols to
40 characters. Bare symbols do not trigger classification or live search.

Only feeds satisfying the existing Yahoo original-source/adjusted-close contract
supply usable history in this slice. Unknown feeds and FMP fallback history remain
explicitly unavailable, rather than inventing adjusted values or provenance.
Malformed/duplicate/missing selected-source closes, symbol/interval/unit/timezone
mismatches and missing crypto dates withhold the input window; no interpolation,
zero filling, raw-close substitution or shortened valid subwindow is attempted.
Equity exchange-session completeness is not independently established.

`available`, `partial`, `not_found`, `unsupported` and `unavailable` are distinct.
Unavailable source history retains a typed reason and empty points; identity or
collection-setup failures can have no history object. Fixed issue codes and safe
catalogue exception-class logs avoid raw provider/database details. No previous
curve is silently substituted on failure.

History is explicitly `current_source_history_not_point_in_time`. Source revisions
can change a later response; an input ID is a content identity, not durable storage
or proof that investors knew those values in the past. No durable-capture or full
technical/thesis-validation capability is added here.

## Permissions and Hermes setup

History requires **`connection:read` + `market:history`**. Existing `market:read`
grants retain resolution/quote authority only. History does not itself grant quote,
private-source or write access. Tool discovery and invocation enforce these scopes.

After deploying the merged image, update the registered client's ceiling on the
trusted host, preserving the existing scopes you want to keep:

```sh
docker compose exec backend python -m scripts.register_oauth_client \
  --client-id hermes --update-scopes \
  --scope connection:read --scope market:read --scope market:history
hermes mcp login otui
```

On fresh browser consent, select public market research and **Allow public price
history** as desired. The new checkbox appears only when the host permits the scope;
it defaults off for a connection-only request. Client configuration alone does not
substitute for consent. Existing grants are never expanded by a ceiling change or
refresh. No `.env` change or schema migration is required. No host configuration,
deployment or database maintenance was performed while implementing this slice.

Suggested installed-client acceptance prompt:

```text
Test the OTUI MCP without modifying anything. Call connection_status. Resolve
Apple with NASDAQ and BTC-USD with CRYPTO, then call instrument_history for each
matching listing using only its exact returned canonical_id and a 90-calendar-day
lookback. Report status/issues, requested and observed bounds, observation count,
source/feed, quote unit, freshness, and the first/last provider and adjusted closes.
Do not treat retrieval time as market time, available as live/PIT evidence, or
missing/unsupported history as zero. Report failures and continue independent
checks. Do not invent IDs, fill gaps or substitute listings.
```

## Validation and remaining work

Offline temporary-catalogue tests exercise bounds, exact identity, native units,
staleness, source defects, provider failures/timeouts and cancellation. The shared
snapshot service's existing tests cover original-source defects and date semantics.
Actual SDK HTTP OAuth cases cover connection-only, quote-only and fresh history
permission, hidden-tool rejection, schema bounds, refresh and in-flight revocation.
Consent cases cover independent opt-in and client-ceiling isolation; desktop/mobile
Chrome journeys exercise the new checkbox and readable permission review.

Initial installed Hermes/history acceptance is maintainer-confirmed for the tested
listings. The next [technical observations tool](TECHNICAL_TOOLS.md) has its own
consent and acceptance gate. Protected research remains later work; full Journal and
Portfolio lifecycle/mutation work remains required for v4. Broader exposed-service
foundation gates remain open as recorded in CONNECTION.md.
