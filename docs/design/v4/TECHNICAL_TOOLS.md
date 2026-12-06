# Existing technical observations through MCP

Merged #375 has maintainer Hermes acceptance on 2026-12-06. Eight tested listings
returned current-source history with explicit equity/crypto date windows and source
limitations. Two previously diagnosed catalogue IDs still returned not_found;
index maintenance is unconfirmed. Repeated UNIBTC values warrant a later provider
quality check, not an invented interpolation or a claim that liquidity was verified.

## Tool and evidence contract

`instrument_technical(canonical_id, lookback_calendar_days=90)` exposes the existing
standalone technical snapshot service for one exact catalogue listing. It accepts
the same strict 2–181-calendar-day lookback and fixed daily interval as history.
The supported equity/ETF/crypto identity, source validation, unit, timeout and
missing-data boundaries from [daily history](HISTORY_TOOLS.md) apply unchanged.
There is one bounded collection per call, no second fetch for indicators.

The result wraps catalogue identity, retrieval time, status/issues and an optional
`snapshot`. The snapshot contains the existing request, schema/version, snapshot
ID, validated source inputs, and exactly three deterministic observations:

| Observation | Existing meaning | Required adjusted closes |
| --- | --- | --- |
| `sma20_gap_pct` | Percent distance of the latest close from its trailing 20-close average | 20 |
| `return20_pct` | Percent change over 20 observed close-to-close intervals | 21 |
| `volatility20_pp` | Sample standard deviation of 20 simple returns, in percentage points; not annualized | 21 |

Each metric retains its formula, numeric unit, required/used closes, actual dates,
status/reason and content-derived observation ID. Input and snapshot IDs retain
the shared service's identity rules. The MCP wrapper does not change formulas,
rounding, lookbacks, dates or source selection. Equity observations are not assumed
to be audited consecutive trading sessions; crypto retains the existing contiguous
daily-source requirement. Results are descriptive observations, not signals or a
buy/sell recommendation.

The source input window is included for inspection (at most 181 daily points).
No raw provider metadata/URLs, model response or private source is included. Reported
native units such as GBp are preserved, with a partial-result issue if they differ
from catalogue units. Stale input likewise remains visible rather than being
made current by a successful calculation.

## Availability and limitations

- Missing/unsupported identity and catalogue/provider failures retain the existing
  typed result states. No ID or provider mapping is guessed.
- Invalid source history withholds inputs and metric values. Metric reasons and
  source gaps remain visible, rather than producing a plausible summary.
- Fewer than 20 valid closes makes all metrics unavailable. Exactly 20 makes only
  the SMA20 gap available and the overall result partial; 21 supports all three.
  A shorter history can remain available through `instrument_history`, since its
  availability does not depend on technical warmup.
- Envelope status includes source staleness and unit issues; snapshot status is
  the existing calculation-availability status. Valid calculations can therefore
  exist in an envelope marked partial. Inspect both issues and metric reasons.
- `current_source_history_not_point_in_time` and the existing adjustment/session/
  bar-completion verification limits remain explicit. Retrieval time is not a
  market timestamp, content identity is not persistence, and revised data can
  change a subsequent result. Repeated closes do not establish active trading,
  liquidity or market quality.

This is the existing initial technical surface, not full technical analysis.
RSI, MACD, Elliott waves, volume/accumulation analysis and private-thesis
validation are not added. No LLM/embedding, technical briefing, private research,
saved capture, indexing or mutation is performed by this tool.

## Permissions and Hermes setup

The new permission is **`connection:read` + `market:technical`**. Existing quote
and history grants never gain it automatically. Technical permission includes
reading the bounded source history embedded in the snapshot; it does not itself
enable the separate resolution, quote or history tools. Enable whichever public
workflows the agent needs. Live discovery/call authorization and suppression after
in-flight revocation use the same OAuth gates as the other tools.

After deploying the merged image, preserve the desired existing scopes while
updating the host client ceiling, then reconnect and opt into technical observations:

```sh
docker compose exec backend python -m scripts.register_oauth_client \
  --client-id hermes --update-scopes \
  --scope connection:read --scope market:read --scope market:history \
  --scope market:technical
hermes mcp login otui
```

The consent checkbox explicitly describes both observations and their source
history, with no AI synthesis/trading authority. It is offered only when the host
allows the scope and defaults off for a connection-only request. Client config or
refresh cannot replace owner consent. No environment variable or migration is
required. No deployment, host client change, provider call or production database
operation was performed while implementing this tool.

Suggested installed-client acceptance prompt:

```text
Test the OTUI MCP without modifying anything. Call connection_status. Resolve
Apple/NASDAQ and BTC-USD/CRYPTO; for the matching exact canonical IDs, call
instrument_technical with a 90-calendar-day lookback. Report status/issues,
source/feed, units, observed dates, freshness, snapshot/input IDs, and each metric's
value, unit, formula, dates, status/reason and observation ID. Also request a
5-calendar-day technical window for Apple and report insufficient warmup honestly.
Do not invent values, substitute listings, treat retrieval time as market time,
annualize volatility, or turn the observations into buy/sell signals. Do not
claim RSI/MACD/full technical analysis, private-source access or point-in-time
knowledge. Continue independent checks after a missing/unsupported result.
```

## Validation and remaining work

Offline service tests compare the returned snapshot exactly with the existing
service, confirm one collection, formula/ID preservation, unavailable/partial/full
warmup, source defects and stale/native-unit visibility. Existing history and
snapshot tests guard the shared collection refactor. Actual SDK HTTP OAuth profiles
cover older grants, technical-only and combined consent, hidden-tool rejection,
strict request bounds, refresh and in-flight revocation. Desktop/mobile Chrome and
frontend cases exercise explicit independent consent and readable scope review.

After merged #376, the maintainer's 2026-12-06 Hermes report accepts Apple/BTC
technical results and insufficient-warmup behaviour for the short Apple window.
The next [private Note search](NOTE_RESEARCH.md) exposes only eligible owner-scoped
excerpts without synthesis. Broader private research and full Journal/Portfolio
management remain future v4 work; broader
foundation gates remain open. Provider repair/expanded analysis retain their
separate roadmap scope.
