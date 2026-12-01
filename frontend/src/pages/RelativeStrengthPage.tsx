import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/base";
import { DegradedBanner } from "../components/common/DegradedBanner";
import type { DegradedInfo } from "../api/types";

type View = "rankings" | "sector" | "chart" | "highs";
type Row = Record<string, unknown>;
type Payload = { rows: Row[]; omitted: number; benchmark?: unknown; degraded?: DegradedInfo };
const views: { id: View; label: string; title: string }[] = [
  { id: "rankings", label: "RS Rankings", title: "Relative Strength Rankings" },
  { id: "sector", label: "Sector RS", title: "Sector Relative Strength" },
  { id: "chart", label: "RS Chart", title: "Relative Strength Line vs Price" },
  { id: "highs", label: "New Highs", title: "Relative Strength Leaders at New Highs" },
];
const control = "min-h-11 min-w-0 rounded border border-terminal-border bg-terminal-bg px-3 py-2 text-sm disabled:opacity-50";
const tableClass = "w-full text-sm [&_th]:whitespace-nowrap [&_th]:px-3 [&_th]:py-3 [&_th]:text-left [&_th]:font-normal [&_td]:px-3 [&_td]:py-3 [&_td]:tabular-nums [&_tbody_tr]:border-t [&_tbody_tr]:border-terminal-border";
const finite = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
const text = (value: unknown) => typeof value === "string" && value.trim() ? value : "Not supplied";
const number = (value: unknown) => finite(value) ? value.toLocaleString("en-US", { maximumFractionDigits: 8 }) : "Not supplied";
async function readView(view: View, universe: string, symbol: string): Promise<Payload> {
  const response = view === "rankings" ? await api.get("/rs/rankings", { params: { universe } }) : view === "sector" ? await api.get("/rs/sector-rs") : view === "chart" ? await api.get(`/rs/chart/${encodeURIComponent(symbol)}`) : await api.get("/rs/new-highs");
  const value = response.data;
  const key = view === "sector" ? "sectors" : view === "chart" ? "series" : "items";
  if (!value || typeof value !== "object" || Array.isArray(value) || !Array.isArray(value[key]) || (view === "rankings" && value.universe !== universe) || (view === "chart" && value.symbol !== symbol)) throw new Error("Unreadable relative-strength scope");
  const marker = value.degraded;
  if (marker != null && (typeof marker !== "object" || Array.isArray(marker) || typeof marker.reason !== "string" || typeof marker.source !== "string" || (marker.detail != null && typeof marker.detail !== "string"))) throw new Error("Unreadable availability marker");
  const identity = view === "sector" ? "sector" : view === "chart" ? "date" : "symbol";
  const rows = value[key].filter((row: unknown): row is Row => Boolean(row && typeof row === "object" && !Array.isArray(row) && typeof (row as Row)[identity] === "string" && String((row as Row)[identity]).trim()));
  return { rows, omitted: value[key].length - rows.length, benchmark: value.benchmark, degraded: value.degraded };
}
export function RelativeStrengthPage() {
  const [view, setView] = useState<View>("rankings");
  const [universeDraft, setUniverseDraft] = useState("S&P 500"), [universe, setUniverse] = useState("S&P 500");
  const [symbolDraft, setSymbolDraft] = useState("AAPL"), [symbol, setSymbol] = useState("AAPL");
  const scope = view === "rankings" ? universe : view === "chart" ? symbol : "service default";
  const query = useQuery({ queryKey: ["relative-strength-view", view, scope], queryFn: () => readView(view, universe, symbol), retry: false });
  const data = !query.isError ? query.data : undefined;
  const blocked = Boolean(data?.degraded && data.degraded.source !== "stale_cache");
  const rows = blocked ? [] : data?.rows ?? [];
  const title = views.find(item => item.id === view)!.title;
  const hasInput = view === "rankings" || view === "chart";
  const draft = view === "rankings" ? universeDraft : symbolDraft;
  const normalized = view === "chart" ? draft.trim().toUpperCase() : draft.trim();
  const valid = Boolean(normalized);
  const columns = view === "rankings" ? [["rank", "Rank · returned"], ["symbol", "Symbol"], ["rs_score", "RS score · returned"], ["prev_rank", "Previous rank · returned"]] : view === "sector" ? [["sector", "Sector"], ["rs_score", "RS score · returned"]] : view === "chart" ? [["date", "Source date"], ["price", "Price · native units"], ["rs_line", "Relative Strength line · returned"]] : [["symbol", "Symbol"], ["price", "Price · native units"], ["rs_score", "RS score · returned"], ["high_52w", "52-week high · returned"]];
  return <main aria-label="Relative Strength compatibility workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <header className="space-y-2"><h1 className="text-xl font-semibold text-terminal-accent">Relative Strength</h1><p role="status" className="rounded border border-terminal-warn/60 bg-terminal-warn/10 p-3 text-terminal-warn">Compatibility page · hidden from general navigation. No live Relative Strength engine is connected. This route remains available for existing bookmarks.</p></header>
    <nav aria-label="Relative Strength views" className="flex min-w-0 flex-wrap gap-2">{views.map(item => <button key={item.id} className={`${control} ${view === item.id ? "border-terminal-accent text-terminal-accent" : "text-terminal-muted"}`} aria-pressed={view === item.id} onClick={() => setView(item.id)}>{item.label}</button>)}</nav>
    <section aria-label="Relative Strength scope" className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3"><h2 className="text-base">Applied scope · {scope}</h2><p className="text-terminal-muted">View: {title}. Other workspace symbol/market selections do not change this request.</p>
      {hasInput && <form className="flex min-w-0 flex-wrap items-end gap-3" onSubmit={event => { event.preventDefault(); if (!valid) return; if (view === "rankings") setUniverse(normalized); else setSymbol(normalized); }}><label className="min-w-0 flex-1 space-y-1"><span className="block text-terminal-muted">{view === "rankings" ? "Ranking universe" : "RS chart symbol"}</span><input className={`${control} w-full`} value={draft} onChange={event => view === "rankings" ? setUniverseDraft(event.target.value) : setSymbolDraft(event.target.value)} /></label><button className={control} disabled={!valid} type="submit">Apply scope</button></form>}
      {hasInput && (!valid ? <p role="alert">Enter a nonblank {view === "rankings" ? "universe" : "symbol"}. The applied scope is unchanged.</p> : normalized !== scope && <p role="status">Unapplied edits. Results still belong to {scope}.</p>)}
      <button className={control} disabled={query.isFetching} onClick={() => void query.refetch()}>{query.isFetching ? "Refreshing Relative Strength…" : "Refresh current view"}</button>
    </section>
    <section aria-label={title} className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3"><h2 className="text-base">{title}</h2>
      {query.isPending ? <p role="status">Loading Relative Strength observations…</p> : query.isError ? <p role="alert" className="text-terminal-neg">Relative Strength retrieval failed or returned unreadable/mismatched scope. Refresh to retry; no previous observations or plot are shown.</p> : data && <><DegradedBanner info={data.degraded} className="!text-sm" />{data.degraded?.source === "stale_cache" && <p role="status" className="text-terminal-warn">Stale cached observations · verify source dates before use.</p>}{view === "chart" && <p className="text-terminal-muted">Returned symbol: {symbol} · benchmark: {text(data.benchmark)}. Prices are native units; no currency conversion. Source dates do not establish quote freshness.</p>}{data.omitted > 0 && <p role="alert">{data.omitted} observation(s) lack readable identities and are not displayed.</p>}{blocked && data.rows.length ? <p role="status">Non-live fallback observations are withheld. No substitute values or plot are shown.</p> : !rows.length ? <p role="status">No Relative Strength observations returned for this view and applied scope. No sample values or placeholder plot are shown.</p> : <>
        <p className="text-terminal-muted">{rows.length} readable observations in returned order. Scores/ranks are service outputs; no leadership threshold or investment signal is inferred.</p>
        <div role="region" aria-label="Exact Relative Strength observations" tabIndex={0} className="max-h-[480px] overflow-auto"><table className={tableClass}><caption className="sr-only">Exact observations for {title} · {scope}</caption><thead className="sticky top-0 bg-terminal-panel text-terminal-muted"><tr>{view === "sector" && <th scope="col">Observation</th>}{columns.map(([key, label]) => <th scope="col" key={key}>{label}</th>)}</tr></thead><tbody>{rows.map((row, i) => <tr key={i}>{view === "sector" && <th scope="row">{i + 1}</th>}{columns.map(([key], index) => { const value = ["symbol", "sector", "date"].includes(key) ? text(row[key]) : number(row[key]); return index === 0 && view !== "sector" ? <th scope="row" className="min-w-32" key={key}>{value}</th> : <td className={key === "sector" ? "min-w-64" : undefined} key={key}>{value}</td>; })}</tr>)}</tbody></table></div>
        {(view === "chart" || view === "sector") && <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Plot returned observations</summary><div className="mt-3 min-w-0"><RelativePlot view={view} rows={rows} /></div></details>}
      </>}</>}
    </section>
    <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Relative Strength coverage</summary><p className="mt-3 leading-6 text-terminal-muted">These compatibility endpoints currently return empty, non-live data until a real engine/provider is connected. Rankings, sector scores, price/benchmark lines and new-high scans require separate model/data verification. Returned numbers are shown without assumed currency, rounded-score bands or a new interpretation. Missing fields are not zero. Browser fixtures only verify the retained presentation; they do not establish working market coverage.</p></details>
  </main>;
}
function RelativePlot({ view, rows }: { view: "chart" | "sector"; rows: Row[] }) {
  if (view === "chart") {
    const points = rows.map(row => ({ date: text(row.date), price: finite(row.price) ? row.price : null, rs_line: finite(row.rs_line) ? row.rs_line : null }));
    if (!points.some(row => row.price !== null || row.rs_line !== null)) return <p>No numeric observations returned for plotting.</p>;
    return <div aria-label="Relative Strength price and line plot" className="h-72 min-w-0"><ResponsiveContainer width="100%" height="100%"><LineChart data={points}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#2a2f3a" /><XAxis dataKey="date" tickFormatter={value => String(value).slice(0, 10)} tick={{ fill: "#aab4c2", fontSize: 12 }} /><YAxis yAxisId="price" tick={{ fill: "#aab4c2", fontSize: 12 }} /><YAxis yAxisId="rs" orientation="right" tick={{ fill: "#aab4c2", fontSize: 12 }} /><Tooltip formatter={(value: unknown) => number(value)} contentStyle={{ background: "#0c0f14", borderColor: "#657186" }} /><Legend wrapperStyle={{ fontSize: 14 }} /><Line isAnimationActive={false} type="linear" dataKey="price" name="Price · native units" yAxisId="price" stroke="#00c176" dot={false} /><Line isAnimationActive={false} type="linear" dataKey="rs_line" name="Relative Strength line · returned" yAxisId="rs" stroke="#ff9f1a" dot={false} /></LineChart></ResponsiveContainer></div>;
  }
  const points = rows.map((row, i) => ({ observation: String(i + 1), score: finite(row.rs_score) ? row.rs_score : null }));
  if (!points.some(row => row.score !== null)) return <p>No numeric sector scores returned for plotting.</p>;
  return <><p className="mb-3 text-terminal-muted">Observation numbers match the table above, where full sector names remain readable.</p><div aria-label="Sector Relative Strength plot" className="max-h-[480px] overflow-auto"><div className="min-w-0" style={{ height: Math.max(240, rows.length * 36) }}><ResponsiveContainer width="100%" height="100%"><BarChart data={points} layout="vertical"><CartesianGrid strokeDasharray="3 3" stroke="#2a2f3a" /><XAxis type="number" domain={[(min: number) => Math.min(0, min), (max: number) => Math.max(0, max)]} tick={{ fill: "#aab4c2", fontSize: 12 }} /><YAxis type="category" dataKey="observation" width={40} tick={{ fill: "#aab4c2", fontSize: 12 }} /><Tooltip formatter={(value: unknown) => number(value)} contentStyle={{ background: "#0c0f14", borderColor: "#657186" }} /><Bar isAnimationActive={false} dataKey="score" name="Returned sector score" fill="#ff9f1a" /></BarChart></ResponsiveContainer></div></div></>;
}
