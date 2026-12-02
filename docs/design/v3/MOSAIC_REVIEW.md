# Optional Mosaic workspace frontend review

The existing Backtesting Pro Workspace now shows every configured panel in
readable tiles. Narrow screens stack them; wide screens retain two resizable
columns. The catalog no longer adds invisible fifth and subsequent panels.
Commands can reveal a removed chart without requiring a reset.

This completes dedicated presentation review of the remaining conditional UI
branch alongside all **80 baseline render entries (63 non-hidden + 17 hidden)**.
The existing `VITE_BACKTEST_PRO_WORKSPACE` build flag remains **off by default**.
No route classification changes. Broader cross-surface/maintainer/host acceptance
and PR CI remain open before a release decision.

## Behavior and preserved contracts

- All eleven existing panel types remain available. Full titles and labelled
  removal controls replace tiny overlays; content has natural height and local
  horizontal scrolling where needed. A single responsive tree avoids mounting
  hidden duplicate renderers. The wide splitter retains keyboard adjustment,
  bounds and `backtesting:mosaic:split:vertical` persistence.
- `backtesting.mosaic.layout` still stores a JSON array of panel IDs. Known IDs
  are deduplicated; unsupported/prototype IDs cannot reach a renderer. Malformed,
  non-array or empty layouts show defaults and a recovery notice. Reading an
  older layout never rewrites storage. Explicit add/remove/reset actions persist;
  storage failures leave the current session usable with a notice. Removing the
  final panel retains the existing default-restoration behavior.
- The five existing command strings are unchanged. `/chart equity`,
  `/chart drawdown`, `/chart monthly` and `/risk summary` reveal/focus their
  existing panel and forward the original command once. `/bt run` forwards to the
  existing parent submit handler. No execution or analysis algorithm changes.
- Workspace commands have an explicit button and Cmd/Ctrl+K, labelled search,
  readable matches, an empty state and shared modal keyboard/focus behavior.
  Panel focus callbacks respect open dialogs. The shared modal's delayed initial
  focus now preserves focus already inside it, preventing a keyboard selection
  from moving to Close immediately before Enter.
- The regular Backtesting console, result renderers, endpoint payloads,
  permissions, dependencies and production flag defaults remain unchanged.
  Actual Backtesting/provider/model correctness remains separate v5 work.

## Validation

- All **1,341 frontend tests across 195 files** pass. Nine Mosaic tests cover
  layout recovery/persistence, visible additions, final removal, storage failure,
  commands and reset. The modal regression covers selection before initial focus.
- Production TypeScript/Vite builds are exercised for both flagged and default
  branches. Six installed-Chrome flagged journeys cover 1440/1024/390px, wide
  keyboard splitter bounds, catalog additions, command keyboard activation,
  invalid/malformed storage recovery and native 200% zoom. The existing 1440px
  default-console journey is checked separately with the flag disabled.
- `npm run test:e2e:mosaic --prefix frontend -- --workers=1` builds the optional
  branch. CI runs it once after smoke shard 3, reusing installed dependencies and
  the browser. The normal smoke selection remains **408 tests / 83 files** across
  its existing three shards; these six flagged checks are separate.
- API reference (87 families / 497 operations), surface, production-mock and source
  inventory guards pass. No API artifact change is required. Documentation links,
  changed JSON and whitespace are checked before commit.

Every API/WebSocket is intercepted. Browser fixtures permit only synthetic
Backtest submit and its existing automatic walk-forward/optimization calculations;
unknown writes fail. Layout and chart commands do not submit an additional run.
No actual job, provider, model, order or production DB action is invoked. One
browser job runs at a time with application source/tests frozen during execution.
No dependency/browser install, timeout increase or broad browser rerun is added.

## Captured states

Synthetic captures show actual scroll positions; local tables/charts may require
scrolling. They do not establish provider support or investment validity.

| State | Capture |
| --- | --- |
| Default panels | [1440px](evidence/mosaic-panels-1440.png), [1024px](evidence/mosaic-panels-1024.png), [390px](evidence/mosaic-panels-390.png) |
| Visible fifth panel and catalog | [1440px](evidence/mosaic-added-1440.png), [1024px](evidence/mosaic-added-1024.png), [390px](evidence/mosaic-added-390.png) |
| Command restores removed panel | [1440px](evidence/mosaic-command-panel-1440.png), [1024px](evidence/mosaic-command-panel-1024.png), [390px](evidence/mosaic-command-panel-390.png) |
| Empty command search | [Capture](evidence/mosaic-command-empty.png) |
| Native 200% Chrome zoom | [Panels](evidence/mosaic-zoom.png), [Commands](evidence/mosaic-command-zoom.png) |
