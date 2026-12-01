import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fetchChart, fetchStock } from "../api/client";
import type { DegradedInfo } from "../api/types";
import { TimeAndSales } from "../components/market/TimeAndSales";
import { DegradedBanner } from "../components/common/DegradedBanner";
import { useStockStore } from "../store/stockStore";
import { useSettingsStore } from "../store/settingsStore";
import { normalizeTicker } from "../utils/ticker";

const control = "min-h-11 min-w-0 max-w-full rounded border border-terminal-border bg-terminal-bg px-3 py-2 text-sm disabled:opacity-50";
const finite = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
const number = (value: unknown) => finite(value) ? value.toLocaleString("en-US", { maximumFractionDigits: 12 }) : "Not supplied";
const text = (value: unknown) => typeof value === "string" && value.trim() ? value : "Not supplied";
function time(value: unknown): string | null {
  if (!finite(value)) return null;
  const parsed = new Date(value * 1000);
  return Number.isFinite(parsed.getTime()) ? parsed.toISOString() : null;
}
function verifySymbol(data: { ticker?: unknown; symbol?: unknown } | null | undefined, symbol: string) {
  const identity = data?.ticker ?? data?.symbol;
  if (typeof identity !== "string" || normalizeTicker(identity) !== symbol) throw new Error("Unmatched instrument");
}
function verifyAvailability(info: unknown) {
  if (info == null) return;
  if (typeof info !== "object" || typeof (info as DegradedInfo).reason !== "string"
    || ((info as DegradedInfo).source != null && typeof (info as DegradedInfo).source !== "string")) throw new Error("Unreadable availability");
}
function blocked(info?: DegradedInfo) { return Boolean(info && info.source !== "stale_cache"); }

export function TimeAndSalesPage() {
  const ticker = useStockStore(state => state.ticker), setTicker = useStockStore(state => state.setTicker);
  const market = useSettingsStore(state => state.selectedMarket);
  const activeTicker = normalizeTicker(ticker || "AAPL");
  const [draft, setDraft] = useState(activeTicker), [validation, setValidation] = useState("");
  useEffect(() => { setDraft(activeTicker); setValidation(""); }, [activeTicker]);
  const quoteQuery = useQuery({
    queryKey: ["tape-page", "quote", activeTicker, market],
    queryFn: async () => {
      const data = await fetchStock(activeTicker, market);
      verifySymbol(data, activeTicker);
      verifyAvailability((data as { degraded?: unknown }).degraded);
      return data as typeof data & { degraded?: DegradedInfo };
    }, staleTime: 30_000, retry: false,
  });
  const historyQuery = useQuery({
    queryKey: ["tape-page", "history", activeTicker, market],
    queryFn: async () => {
      const data = await fetchChart(activeTicker, "5m", "1mo", market);
      verifySymbol(data, activeTicker);
      verifyAvailability((data as { degraded?: unknown }).degraded);
      if (!Array.isArray(data.data) || data.data.some(row => !row || typeof row !== "object")) throw new Error("Unreadable history");
      if (data.meta?.warnings != null && (!Array.isArray(data.meta.warnings) || data.meta.warnings.some(warning => !warning || typeof warning.message !== "string"))) throw new Error("Unreadable history warning");
      return data as typeof data & { degraded?: DegradedInfo };
    }, staleTime: 30_000, retry: false,
  });
  const quote = quoteQuery.isError ? undefined : quoteQuery.data;
  const history = historyQuery.isError ? undefined : historyQuery.data;
  const rows = !history || blocked(history.degraded) ? [] : history.data.slice(-60).map(point => ({ timestamp: time(point.t), close: finite(point.c) ? point.c : null }));
  const validTimes = rows.every(row => row.timestamp) && new Set(rows.map(row => row.timestamp)).size === rows.length;
  const canPlot = rows.length >= 2 && validTimes && rows.filter(row => finite(row.close)).length >= 2;
  const plotRows = [...rows].sort((a, b) => String(a.timestamp).localeCompare(String(b.timestamp)));
  const panel = "min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3";
  return (
    <main aria-label="Trade tape compatibility workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
      <header className="space-y-2">
        <h1 className="text-xl font-semibold text-terminal-accent">Trade tape</h1>
        <p className="rounded border border-terminal-warn/60 bg-terminal-warn/10 p-3 text-terminal-warn">Compatibility page · hidden from general navigation. Executed-trade coverage depends on a configured tick/trade adapter; history bars are not a substitute for a tape.</p>
      </header>
      <section aria-label="Tape instrument scope" className={panel}>
        <div className="flex min-w-0 flex-wrap items-end justify-between gap-3">
          <h2 className="text-base">Applied symbol: {activeTicker}</h2>
          <form className="flex min-w-0 flex-wrap items-end gap-3" onSubmit={event => {
            event.preventDefault(); const next = normalizeTicker(draft);
            if (!next) { setValidation("Enter a symbol before loading. The applied symbol is unchanged."); return; }
            setValidation(""); setDraft(next); setTicker(next);
          }}>
            <label className="min-w-0 space-y-1"><span className="block">Tape symbol</span><input className={`${control} block w-full`} maxLength={80} value={draft} onChange={event => { setDraft(event.target.value); setValidation(""); }} /></label>
            <button className={control}>Load symbol</button>
          </form>
        </div>
        {validation && <p role="alert" className="text-terminal-neg">{validation}</p>}
        <p className="text-terminal-muted">Quote/history request context: {market}. Tape requests use the symbol independently of this selector. Loading a symbol updates the existing workspace symbol.</p>
      </section>
      <div className="grid min-w-0 items-start gap-4 xl:grid-cols-[minmax(0,1.65fr)_minmax(20rem,1fr)]">
        <div className="min-w-0 [&_label]:!text-sm [&_p]:!text-sm [&_thead]:!text-sm [&_dt]:!text-sm [&_button]:!text-sm [&_button]:min-h-11 [&_input]:!text-sm [&_select]:!text-sm [&_summary]:min-h-11 [&_summary]:py-3 [&_.ot-type-panel-title]:!text-base [&_.ot-type-panel-subtitle]:!text-sm">
          <TimeAndSales key={activeTicker} ticker={activeTicker} />
        </div>
        <div className="min-w-0 space-y-4">
          <section aria-label="Tape quote context" className={panel}>
            <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Quote context · {activeTicker}</h2><button className={control} disabled={quoteQuery.isFetching} onClick={() => void quoteQuery.refetch()}>{quoteQuery.isFetching ? "Refreshing quote…" : "Refresh quote"}</button></div>
            {quoteQuery.isPending ? <p role="status">Loading quote context…</p> : quoteQuery.isError ? <p role="alert" className="text-terminal-neg">Quote retrieval failed or returned a different symbol. Refresh to retry; no previous quote is shown.</p> : quote && <>
              <DegradedBanner info={quote.degraded} className="!text-sm" />
              {blocked(quote.degraded) ? <p role="status">Non-live fallback quote values are withheld.</p> : <>
                {quote.degraded?.source === "stale_cache" && <p role="status">Stale cached quote context.</p>}
                <dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-1 2xl:grid-cols-2">
                  <div className="min-w-0"><dt className="text-terminal-muted">Quoted price · native</dt><dd className="mt-1 text-lg tabular-nums">{number(quote.current_price)}</dd></div>
                  <div className="min-w-0"><dt className="text-terminal-muted">Quoted change · %</dt><dd className="mt-1 text-lg tabular-nums">{number(quote.change_pct)}</dd></div>
                </dl>
                <p className="text-terminal-muted">Company: {text(quote.company_name)} · reported classification currency: {text(quote.classification?.currency)}.</p>
              </>}
            </>}
            <p className="text-terminal-muted">Separate quote read; no historical-close fallback, inferred absolute change or live certification. Quote, bars and trades can have different observation times.</p>
          </section>
          <section aria-label="Tape historical context" className={panel}>
            <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Historical closes · {activeTicker}</h2><button className={control} disabled={historyQuery.isFetching} onClick={() => void historyQuery.refetch()}>{historyQuery.isFetching ? "Refreshing history…" : "Refresh history"}</button></div>
            <p className="text-terminal-muted">Requested 5-minute bars over 1 month · last 60 returned rows. This is historical context, not tick-level microstructure.</p>
            {historyQuery.isPending ? <p role="status">Loading historical context…</p> : historyQuery.isError ? <p role="alert" className="text-terminal-neg">History retrieval failed or returned unreadable/mismatched data. Refresh to retry; no previous closes or plot are shown.</p> : history && <>
              <DegradedBanner info={history.degraded} className="!text-sm" />
              {blocked(history.degraded) ? <p role="status">Non-live fallback history is withheld.</p> : !rows.length ? <p role="status">No historical bars returned for this scope.</p> : <>
                {history.degraded?.source === "stale_cache" && <p role="status">Stale cached historical context.</p>}
                <p className="text-terminal-muted">{rows.length} returned rows shown · response currency: {text(history.currency)} (may be inferred by the adapter). Source freshness is not supplied here.</p>
                {history.meta?.warnings?.map((warning, index) => <p key={index} role="status" className="text-terminal-warn">{warning.message}</p>)}
                {canPlot ? <div role="region" aria-label="Historical close plot" className="h-64 min-w-0">
                  <ResponsiveContainer width="100%" height="100%"><LineChart data={plotRows} margin={{ top: 16, right: 12, bottom: 20, left: 8 }}>
                    <CartesianGrid stroke="#334155" strokeDasharray="3 3" />
                    <XAxis dataKey="timestamp" tickFormatter={value => String(value).slice(11, 16)} tick={{ fill: "#94a3b8", fontSize: 14 }} minTickGap={45} />
                    <YAxis width={72} domain={["auto", "auto"]} tick={{ fill: "#94a3b8", fontSize: 14 }} />
                    <Tooltip formatter={value => [number(value), "Close · native"]} contentStyle={{ background: "#0f1720", border: "1px solid #334155" }} />
                    <Line type="linear" dataKey="close" stroke="#FF6B00" dot={false} connectNulls={false} isAnimationActive={false} />
                  </LineChart></ResponsiveContainer>
                </div> : <p>Plot unavailable · needs at least two numeric closes and distinct valid timestamps for every shown row.</p>}
                <p className="text-terminal-muted">Plot positions are equally spaced observations in chronological order; labels show UTC time. Missing closes remain gaps. Full UTC dates and exact returned closes are below.</p>
                <details>
                  <summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Exact historical closes</summary>
                  <div role="region" aria-label="Historical close records" tabIndex={0} className="min-w-0 overflow-auto rounded border border-terminal-border">
                    <table className="w-full text-sm"><caption className="sr-only">Historical closes in response order</caption><thead><tr><th scope="col" className="whitespace-nowrap px-3 py-3 text-left">Timestamp · UTC</th><th scope="col" className="whitespace-nowrap px-3 py-3 text-right">Close · native</th></tr></thead>
                      <tbody>{rows.map((row, index) => <tr key={index} className="border-t border-terminal-border"><td className="whitespace-nowrap px-3 py-3">{row.timestamp || "Not supplied"}</td><td className="whitespace-nowrap px-3 py-3 text-right tabular-nums">{number(row.close)}</td></tr>)}</tbody>
                    </table>
                  </div>
                </details>
              </>}
            </>}
          </section>
        </div>
      </div>
      <details className={panel}>
        <summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Tape coverage and interpretation</summary>
        <div className="space-y-2 text-terminal-muted"><p>The retained tape polls recent trades and summary separately every 5 seconds. Auto-follow controls scrolling, not polling. Inspecting the tape pauses scrolling; filters apply to this page’s buffered rows, not a market-wide execution record.</p>
          <p>Trade-side labels, whole-unit quantities and native values are reported by the service, with no supplied currency or verified aggressor-side provenance. Full trade timestamps are available through each time cell’s timestamp tooltip. “Large” means above twice this buffer’s average size; the summary uses its separate service window.</p>
          <p>Provider coverage, side inference, tick precision, fractional size, time normalization and currency/source provenance need the later functionality audit. These frontend checks do not certify a usable live feed.</p></div>
      </details>
    </main>
  );
}
