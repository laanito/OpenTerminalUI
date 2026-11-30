# PCR: US/EU provider and measurement rebuild

Status: **v5 planned; provider selection uncommitted**, 2026-11-30.
Maintainer feedback after merged #341 confirms that the frontend review does
not complete the underlying migration from India-centric derivatives to usable
US/EU PCR. This is a retained-functionality/provider repair, not a v3 frontend
gate or v4 MCP implementation. No runtime/provider/schema changes in this note.

## What is actually present

Source inspection, without account credentials or live provider requests:

- `backend/fno/services/pcr_tracker.py` already has a US-optionable default
  snapshot basket. Current PCR fetches one selected/default expiry with a
  20-strike-each-side window; per-strike PCR uses a 50-strike window. Neither
  should silently stand for a whole-market/all-expiry ratio.
- `backend/adapters/us_options_adapter.py` attempts FMP, then yfinance chains;
  expiries come from yfinance. This is code presence, not verified working
  coverage. FMP's current [official FAQ](https://site.financialmodelingprep.com/faqs)
  says its API does not support options data. Do not recommend an FMP upgrade
  or count the attempted `/stable/options-chain` request as an available source.
  Audit/remove or replace that unsupported path during the rebuild.
- `backend/fno/services/option_chain_fetcher.py` branches on country US versus
  everything else; the latter enters NSE retrieval and marks the result NSE.
  Classification already recognizes European equity suffixes, but that does not
  provide a European options route. EU/unsupported instruments must not fall
  through to India. Expiry discovery needs the same explicit dispatch.
- `frontend/src/fno/FnoLayout.tsx` and `types/fno.ts` retain India-first defaults,
  presets and market hints. Its URL-symbol validation rejects a normal European
  suffix such as `SAP.DE` (unless preset) and falls back to NIFTY. European
  underlying-to-option contract identity and availability need an end-to-end
  capability model, not just a stock suffix accepted by the quote classifier.
- Snapshot storage is keyed by day/symbol, without expiry/window/provider/venue
  identity. NSE bhavcopy history seeding remains. Error/zero-denominator paths
  can become zero, history GET can seed/store, and latest/zero fallbacks can be
  labelled with today's date. Existing UI warnings do not repair these facts.

## Provider evidence and open questions

Public primary documentation checked 2026-11-30. No data plan, account eligibility,
subscription, API field delivery, licensing rights or live chain was verified.
A ready-made PCR endpoint is optional: matching put/call OI or traded-contract
volume can support our calculation once scope/completeness are explicit.

| Candidate | Evidence | Before implementation |
|---|---|---|
| Existing yfinance path | Existing US adapter reads expiries, calls/puts, `openInterest` and `volume`. | Validate actual instruments, source timing, missing fields, expiry/strike completeness, normalization and reliability. Keep best-effort status explicit; no EU or historical guarantee inferred from a US success. |
| Tradier, US | Official [chain response](https://docs.tradier.com/brokerage-api/markets/get-options-chains) includes contract type, expiry, strike, volume, OI and contract size. [Market-data docs](https://docs.tradier.com/brokerage-api/market-data) describe US stocks/options and account-dependent real-time access. | Check account eligibility, entitlements, required instruments, full chain retrieval, timestamps, OI/session dates and historical needs. This is not an EU solution. |
| IBKR, shared candidate | Official [chain discovery](https://www.interactivebrokers.com/docs/tws-api/doc/contracts/option-chains) and [streaming fields](https://www.interactivebrokers.com/docs/tws-api/doc/md/streaming-data) document option contracts and OI/volume ticks. An IBKR adapter is already planned for equity depth. | Candidate for reuse, not a coverage commitment. Probe the exact US/EU contracts/exchanges, option rights, OI/volume fields, entitlement/pacing requirements and historical availability. IBKR's [option-activity FAQ](https://www.interactivebrokers.com/support/faq/content/54828261) warns of non-US availability limits; aggregate underlying activity must not be assumed equivalent to per-contract data. |
| Euronext, European EOD | Official [Volume & Open Interest product](https://www.euronext.com/en/products-services/volume-open-interest-market-concentration) describes financial derivatives across its named venues, with instrument characteristics and T+1 CSV delivery via Datashop SFTP. | Obtain/inspect an authorized sample schema: option right, underlying/product, expiry/strike, reference/publication dates, volumes/OI and granularity must support the chosen ratio. Check access/rights and parser stability. It is venue-specific EOD, not a universal EU live API. |
| Eurex, European statistics | Official [statistics](https://www.eurex.com/ex-en/data/statistics) describe daily traded contracts and open interest for Eurex products. | Investigate appropriate series/product-level files, call/put separation, dates, access/usage rights and history. Summary statistics alone do not prove support for our strike/expiry UI. No all-EU coverage inferred. |

Recommendation: audit the existing US path first; evaluate IBKR capabilities in
coordination with the already planned depth adapter, while keeping Tradier as a
US alternative and venue-specific European EOD sources as candidates. Do not
promise a single provider for both regions until contract-level probes pass.
Prefer an honest supported EOD scope over relabelled US/India proxy data.
This is an implementation order proposal, not authorization to buy subscriptions,
open accounts, contact providers, enable trading or migrate production data.

## Rebuild contract

1. **Identity and routing.** Use explicit instrument/venue/product/option-right,
   expiry, strike, currency and multiplier metadata. Separate US, supported
   European venues, optional NSE and unsupported instruments. No cross-region
   fallback, ADR substitution or underlying-stock coverage passed off as options
   coverage. Preserve existing NSE access as an explicitly selected capability,
   without India-first defaults leaking into US/EU workflows.
2. **Measurement.** Define OI PCR and traded-contract-volume PCR separately.
   Record underlying/venue universe, selected/all expiries, strike window/full
   chain, filters, expected/received coverage and methodology version. A bounded
   near-ATM ratio remains labelled bounded. Do not average strike ratios to
   produce aggregate PCR or use equity share volume/notional as option volume.
   Missing data, zero call denominator, partial chains and source failure must
   have distinct structured states rather than neutral zero.
3. **Time and evidence.** Preserve provider observation/reference dates,
   publication/retrieval times, market session, delay and OI versus volume
   as-of dates. Do not assume both represent the same intraday instant. Store
   inputs or a durable attributable source snapshot sufficient to reproduce the
   calculation, plus coverage/availability and source identity.
4. **History and compatibility.** Use additive SQLite/PostgreSQL-safe migrations.
   Preserve existing rows as legacy/provenance unknown; never retroactively label
   them verified US/EU observations or infer missing expiry/provider identity.
   Separate reliable scheduled capture/authorized historical ingest from GET
   reads. No today-dated surrogate observations or failure snapshots. Handle
   expiry rolls, revisions, duplicate captures, retention and provider switches
   without silently joining incompatible methodologies. No production mutation
   is authorized by this plan.
5. **Consumers.** Feed PCR/heatmap and related F&O views from the same explicit
   capabilities and normalized evidence. Remove unsupported volume substitution
   and invented signal certainty. Expose availability, scope and evidence to the
   future curated MCP without widening permissions or enabling execution.

## Acceptance before claiming US/EU support

- Fixture contracts for at least representative supported US and European
  instruments, and a separately authorized read-only entitlement probe per
  chosen venue/provider. Provider failure/unconfigured/unsupported states stay
  visible; no silent NSE path for EU symbols.
- Reconcile call/put inputs and ratios against a known dated source, including
  zero denominator, missing/partial contracts, expiry roll, stale OI/session
  volume, provider switch and numerical overflow. Test complete-chain claims.
- Validate existing-history quarantine/preservation and additive migrations in
  disposable SQLite and guarded PostgreSQL; no destructive backfill.
- Capture repeatable daily history with accurate scope/date/source identities;
  UI and future agent consumers inspect those identities instead of a generic
  “current” or 30-day promise. Host acceptance is separate from fixture checks.

Documentation-only validation: local links/source references, primary provider
references and whitespace. Runtime suites are not rerun for this planning note.
