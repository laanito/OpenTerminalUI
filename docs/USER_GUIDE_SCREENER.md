# Using the Screener

This guide describes the **unreleased v3 interface on main**. The latest tagged
release remains v2.8.0. For the wider workflow, see the
[terminal manual](wiki/User-Manual.md). The screenshot uses synthetic review data.

## Run and inspect a screen

1. Open **Menu → Screener**.
2. Choose a screen source: **Screens Library**, **Custom Query**, **Custom Formula**,
   **Saved Screens** or **Public Screens**. Narrow screens use **Screen source**.
3. Expand **Preset library · browse and run a screen** to browse/search presets.
   Selecting a preset runs it. **Run Active** reruns the selected preset or saved
   screen; **Run** submits the displayed query. Read the active source label.
4. Review the main **Screen results** section. Table/visualization choices share
   the result scope. Long names and columns remain inspectable with local scrolling.
5. Select a company, then use **Inspect selected company** to reach its section.
   Close that inspection to return focus to results; it is not a cramped permanent
   right-hand panel.
6. Expand **Active query filters** to inspect filters. Custom Query also exposes
   **Query construction** and disclosed additional filters/arithmetic.
7. Use **Multi-market scan · separate filters and results** for the independent
   scan. Its output does not silently replace the main query's result identity.

![Readable main Screener results](../assets/screenshots/screener.png)

## Save and interpret

Saved/Public screen controls and the page's saved-view controls have different
roles: a screen stores its query, while a saved view restores supported page
setup. Saving a view does not preserve a dated market result or AI answer.

A running query has explicit progress. Failed refreshes label any retained prior
results; they are not fresh observations. Company inspection and AI analysis are
separate actions. The on-demand AI analysis uses the displayed top results within
its stated limit; it does not validate the screen as an investment strategy.

This page's controls do not establish technical-detector coverage, live provider
availability or scanner-alert semantics. Those require the specific backend/data
contract. The old instructions for an always-visible left preset panel, Today's
Setups, a permanent right panel and a Create Scanner Alert slider do not describe
this interface. See [Limitations](wiki/Limitations.md) for current provider bounds.
