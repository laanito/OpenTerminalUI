import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { fetchIntelligenceTimelineReport } from "../api/intelligence";
import { useSettingsStore } from "../store/settingsStore";
import { useStockStore } from "../store/stockStore";
import { normalizeTicker } from "../utils/ticker";
const button = "min-h-11 rounded border border-terminal-border px-3 text-sm disabled:opacity-50";
function safeLink(url?: string | null) { try { const parsed = new URL(url || ""); return ["https:", "http:"].includes(parsed.protocol) ? parsed.href : null; } catch { return null; } }
export function IntelligenceTimelinePage() {
  const navigate = useNavigate();
  const selectedMarket = useSettingsStore(state => state.selectedMarket);
  const storeTicker = useStockStore(state => state.ticker);
  const [draft, setDraft] = useState(storeTicker || "AAPL");
  const [symbol, setSymbol] = useState(normalizeTicker(storeTicker || "AAPL"));
  const [validation, setValidation] = useState(false);
  const report = useQuery({ queryKey: ["direct-intelligence-timeline", selectedMarket, symbol], staleTime: 0, gcTime: 0, queryFn: ({ signal }) => fetchIntelligenceTimelineReport({ market: selectedMarket, symbol, symbols: [symbol], limit: 40, signal }) });
  const data = report.isError || report.isPending ? null : report.data;
  const failed = data?.failedSources || [];
  return <main aria-label="Intelligence timeline workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere] md:p-4">
    <header><h1 className="text-xl font-semibold text-terminal-accent">Unified Timeline</h1><p className="mt-2 max-w-4xl leading-6 text-terminal-muted">Returned news, alerts, events, earnings, insider activity and corporate actions. Source coverage varies; this view does not include model signals or validated runs.</p></header>
    <section aria-label="Timeline scope" className="rounded border border-terminal-border bg-terminal-panel p-3">
      <form className="flex min-w-0 flex-wrap items-end gap-3" onSubmit={event => { event.preventDefault(); const next = normalizeTicker(draft); if (!next) { setValidation(true); return; } setValidation(false); setSymbol(next); if (next === symbol) void report.refetch(); }}><label className="min-w-0 flex-1 space-y-1"><span className="block">Timeline symbol</span><input className="min-h-11 w-full rounded border border-terminal-border bg-terminal-bg px-3" value={draft} onChange={e => setDraft(e.target.value.toUpperCase())} autoCapitalize="characters" autoComplete="off" spellCheck={false} /></label><button type="submit" className={button}>Load timeline</button><button type="button" className={button} disabled={report.isFetching} onClick={() => void report.refetch()}>{report.isFetching ? "Retrieving timeline…" : "Refresh timeline"}</button></form>
      {validation && <p role="alert" className="mt-3 text-terminal-neg">Enter a symbol before loading the timeline.</p>}<p className="mt-3 text-terminal-muted">Applied scope: {symbol} · {selectedMarket}. The toolbar market applies; editing the symbol takes effect on Load timeline.</p>
      <details className="mt-3 rounded border border-terminal-border p-3"><summary className="cursor-pointer">Source scope and dates</summary><p className="mt-3 leading-6 text-terminal-muted">News and events request the selected symbol. Alert history is account-wide; some records may concern other symbols. Service endpoints retain their own date windows and market support. Missing or failed sources do not establish that no events occurred. Dates below retain the returned timestamp; future scheduled events can appear before past reports. Up to 40 combined entries are shown.</p></details>
      <nav aria-label="Timeline actions" className="mt-3 flex flex-wrap gap-3"><button className={button} onClick={() => navigate("/equity/alerts")}>Add Alert</button><button className={button} onClick={() => navigate("/equity/screener")}>Open Screener</button></nav>
    </section>
    <section aria-label="Timeline results" className="min-w-0 rounded border border-terminal-border bg-terminal-panel p-3"><h2 className="text-base">Returned entries · {symbol}</h2>
      {report.isError ? <p role="alert" className="mt-3 text-terminal-neg">Timeline unavailable. Refresh to retry; no previous entries are shown.</p> : report.isPending ? <p role="status" className="mt-3">Loading timeline for {symbol} · {selectedMarket}…</p> : <>
        {failed.length > 0 && <p role="alert" className="mt-3 text-terminal-warn">{failed.length === 6 ? "Timeline sources unavailable" : "Partial timeline"}: {failed.join(", ")}. Refresh to retry. {failed.length === 6 ? "No previous entries are shown." : "Only returned entries are shown."}</p>}
        <p className="my-3 text-terminal-muted">{data?.items.length || 0} returned entries · checked {report.dataUpdatedAt ? new Date(report.dataUpdatedAt).toLocaleTimeString() : "—"}. A retrieval check is not a publication time or proof of complete coverage.</p>
        {!data?.items.length ? <p className="text-terminal-muted">{failed.length ? "No usable entries from available responses." : "No entries returned for this scope. This is not an all-clear."}</p> : <ol className="space-y-3">{data.items.map(item => {
          const href = safeLink(item.url);
          return <li key={item.id} className="min-w-0 rounded border border-terminal-border bg-terminal-bg p-3"><div className="flex flex-wrap gap-x-3 gap-y-1 text-terminal-muted"><span>{item.kind.replace(/_/g, " ")}</span><span>{item.symbol || "Symbol not supplied"}</span><span>{item.source || "Source not supplied"}</span></div><h3 className="mt-2 text-base leading-6">{item.title}</h3><p className="mt-2 text-terminal-muted">Returned timestamp: {item.timestamp || "Not supplied"}</p>{item.sentiment && <p className="mt-2">Returned label: {item.sentiment}</p>}{href && <a className="mt-3 inline-flex min-h-11 items-center text-terminal-accent underline" href={href} target="_blank" rel="noreferrer" aria-label={`Open source: ${item.title}`}>Open source</a>}</li>;
        })}</ol>}
      </>}
    </section>
  </main>;
}
export default IntelligenceTimelinePage;
