import { useState } from "react";
import { BulkDealsTable } from "../components/market/BulkDealsTable";
import { EventCalendar } from "../components/market/EventCalendar";
import { useEarningsCalendar, useMarketStatus } from "../hooks/useStocks";

const button = "min-h-11 rounded border border-terminal-border px-3 text-sm disabled:opacity-50";
const number = (value: unknown) => typeof value === "number" && Number.isFinite(value) ? value.toLocaleString(undefined, { maximumFractionDigits: 2 }) : "Not supplied";

export function DashboardPage() {
  const market = useMarketStatus();
  const [window] = useState(() => {
    const today = new Date();
    return { from_date: today.toISOString().slice(0, 10), to_date: new Date(today.getTime() + 7 * 86400000).toISOString().slice(0, 10) };
  });
  const earnings = useEarningsCalendar(window);
  const status = market.isError ? undefined : market.data;
  const rows = earnings.isError ? [] : earnings.data || [];
  return <main aria-label="Market dashboard workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere] md:p-4">
    <header><h1 className="text-xl font-semibold text-terminal-accent">Market Overview</h1><p className="mt-2 text-terminal-muted">Index snapshots and retained calendar reports. Coverage is specific to each source, independent of the toolbar market.</p></header>
    <section aria-label="Index snapshots" className="min-w-0 rounded border border-terminal-border bg-terminal-panel p-3">
      <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Index snapshots</h2><button className={button} disabled={market.isFetching} onClick={() => void market.refetch()}>{market.isFetching ? "Checking indices…" : "Refresh indices"}</button></div>
      {market.isError ? <p role="alert" className="mt-3 text-terminal-neg">Index snapshots unavailable. Refresh to retry; no previous quotes are shown.</p> : market.isPending ? <p role="status" className="mt-3">Loading index snapshots…</p> : <>
        <dl className="mt-3 grid min-w-0 gap-3 sm:grid-cols-3">{[["S&P 500", "sp500", "sp500Pct"], ["NASDAQ", "nasdaq", "nasdaqPct"], ["Dow Jones", "dowjones", "dowjonesPct"]].map(([label, key, change]) => <div key={key} className="min-w-0 rounded border border-terminal-border p-3"><dt className="text-terminal-muted">{label} · index points</dt><dd className="mt-2 text-xl tabular-nums">{number(status?.[key])}</dd><dd className="mt-1 text-terminal-muted">Change: {number(status?.[change])}{typeof status?.[change] === "number" && Number.isFinite(status[change]) ? "%" : ""}</dd></div>)}</dl>
        <p className="mt-3 text-terminal-muted">{status?.degraded ? "Some market quotes are unavailable. " : ""}Retrieved {market.dataUpdatedAt ? new Date(market.dataUpdatedAt).toLocaleTimeString() : "—"}. Retrieval time does not establish quote freshness or a live connection.</p>
      </>}
    </section>
    <div className="grid min-w-0 items-start gap-4 xl:grid-cols-2">
      <div className="min-w-0 space-y-4"><BulkDealsTable /><EventCalendar /></div>
      <div className="min-w-0 space-y-4">
      <section aria-label="Weekly earnings" className="min-w-0 rounded border border-terminal-border bg-terminal-panel p-3">
        <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Events This Week · earnings</h2><button className={button} disabled={earnings.isFetching} onClick={() => void earnings.refetch()}>{earnings.isFetching ? "Checking earnings…" : "Refresh earnings"}</button></div>
        <p className="my-3 text-terminal-muted">{window.from_date} to {window.to_date} · calendar results, not a complete market schedule.</p>
        {earnings.isError ? <p role="alert" className="text-terminal-neg">Earnings calendar unavailable. Refresh to retry; no previous events are shown.</p> : earnings.isPending ? <p role="status">Loading earnings calendar…</p> : !rows.length ? <p className="text-terminal-muted">No earnings events returned for this window.</p> : <><ul className="space-y-2">{rows.slice(0, 8).map((row, i) => <li key={`${row.symbol}-${row.earnings_date}-${i}`} className="min-w-0 rounded border border-terminal-border p-3"><h3>{row.symbol}</h3><p className="mt-1 text-terminal-muted">{row.earnings_date} · {row.fiscal_quarter || "Quarter not supplied"}</p></li>)}</ul><p className="mt-3 text-terminal-muted">Showing {Math.min(8, rows.length)} of {rows.length} returned events.</p></>}
      </section>
      <section aria-label="Market movers availability" className="rounded border border-terminal-border bg-terminal-panel p-3"><h2 className="text-base">Market Movers</h2><p className="mt-3 text-terminal-muted">Unavailable in this retained dashboard. No movers source is connected to this panel.</p></section>
      </div>
    </div>
  </main>;
}
