import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fetchStockIdeas, fetchSymbolFactors, type FactorMarket, type FactorScores } from "../api/client";
import { useSettingsStore } from "../store/settingsStore";
import { equityRegionForMarket } from "../types/markets";

const SECTORS = ["All", "Technology", "Financials", "Consumer", "Industrials", "Healthcare", "Energy", "Materials"];
const button = "min-h-11 rounded border border-terminal-border px-3 text-sm disabled:opacity-50";
const value = (n: unknown) => typeof n === "number" && Number.isFinite(n) ? String(n) : "Not supplied";
const finite = (n: unknown): n is number => typeof n === "number" && Number.isFinite(n);
export function FactorDashboardPage() {
  const selectedMarket = useSettingsStore(state => state.selectedMarket);
  const [market, setMarket] = useState<FactorMarket>(equityRegionForMarket(selectedMarket) === "IN" ? "India" : "US");
  const [sector, setSector] = useState("All");
  const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null);
  const ideasQuery = useQuery({ queryKey: ["stock-picking", "ideas", market, sector], queryFn: () => fetchStockIdeas({ market, sector: sector === "All" ? undefined : sector, quintile: 5, limit: 75 }) });
  const ideas = ideasQuery.isError ? [] : ideasQuery.data || [];
  const active = ideas.find(row => row.symbol === selectedSymbol) || (selectedSymbol ? null : ideas[0]) || null;
  const factorQuery = useQuery({ queryKey: ["stock-picking", "factors", market, active?.symbol], enabled: Boolean(active), queryFn: async () => {
    const result = await fetchSymbolFactors(active!.symbol, market);
    if (result.symbol !== active!.symbol) throw new Error("Factor response does not match selected symbol");
    return result;
  } });
  const detail = factorQuery.isError ? null : factorQuery.data;
  const scores: FactorScores = detail?.scores || detail?.factors || {};
  const values = [{ factor: "Value", score: scores.value }, { factor: "Momentum", score: scores.momentum }, { factor: "Quality", score: scores.quality }, { factor: "Low volatility", score: scores.low_volatility ?? scores.low_vol }, { factor: "Composite", score: scores.composite }];
  const plot = values.filter(row => finite(row.score));
  return <main aria-label="Factor research workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere] md:p-4">
    <header><h1 className="text-xl font-semibold text-terminal-accent">Factor Dashboard</h1><p className="mt-2 text-terminal-muted">Returned stock-picking ranks and factor scores. This page supports US and India through its own market selector.</p></header>
    <section aria-label="Factor research scope" className="rounded border border-terminal-border bg-terminal-panel p-3">
      <div className="flex flex-wrap items-end gap-3"><label className="min-w-0 space-y-1"><span className="block">Factor market</span><select className="min-h-11 w-full rounded border border-terminal-border bg-terminal-bg px-3" value={market} onChange={e => { setMarket(e.target.value as FactorMarket); setSelectedSymbol(null); }}>{["US", "India"].map(item => <option key={item}>{item}</option>)}</select></label><label className="min-w-0 space-y-1"><span className="block">Factor sector</span><select className="min-h-11 w-full rounded border border-terminal-border bg-terminal-bg px-3" value={sector} onChange={e => { setSector(e.target.value); setSelectedSymbol(null); }}>{SECTORS.map(item => <option key={item}>{item}</option>)}</select></label><button className={button} disabled={ideasQuery.isFetching} onClick={() => void ideasQuery.refetch()}>{ideasQuery.isFetching ? "Loading ideas…" : "Refresh ideas"}</button></div>
      <p className="mt-3 text-terminal-muted">Applied scope: {market} · {sector}. Scores retain the service's native scale, including negative values; missing values are not zero.</p>
    </section>
    <div className="grid min-w-0 items-start gap-4 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
      <section aria-label="Factor ideas" className="min-w-0 rounded border border-terminal-border bg-terminal-panel p-3"><h2 className="mb-3 text-base">Ranked ideas · {market} / {sector}</h2>
        {ideasQuery.isError ? <p role="alert" className="text-terminal-neg">Ideas unavailable. Refresh to retry; no previous ideas are shown.</p> : ideasQuery.isPending ? <p role="status">Loading ideas for this scope…</p> : !ideas.length ? <p>No ideas returned for this scope.</p> : <><p className="mb-3 text-terminal-muted">Select a symbol to inspect its separate factor response. {ideas.length} returned ideas.</p><div role="region" aria-label="Factor idea values" tabIndex={0} className="max-h-[38rem] overflow-auto rounded border border-terminal-border focus-visible:outline focus-visible:outline-terminal-accent"><table className="w-full min-w-[38rem] text-sm"><caption className="sr-only">Returned factor ideas</caption><thead><tr>{["Rank", "Symbol", "Company", "Sector", "Composite"].map(label => <th scope="col" key={label} className="whitespace-nowrap border-b border-terminal-border p-3 text-left font-normal text-terminal-muted">{label}</th>)}</tr></thead><tbody>{ideas.map((row, i) => <tr key={`${row.symbol}-${i}`} className={`border-b border-terminal-border last:border-0 ${active?.symbol === row.symbol ? "bg-terminal-accent/10" : ""}`}><td className="p-3 align-top tabular-nums">{value(row.rank ?? row.scores?.rank)}</td><th scope="row" className="p-3 align-top font-normal"><button aria-pressed={active?.symbol === row.symbol} className={`${button} whitespace-nowrap text-terminal-accent`} onClick={() => setSelectedSymbol(row.symbol)}>{row.symbol}</button></th><td className="min-w-56 max-w-sm p-3 align-top">{row.company_name || row.name || "Not supplied"}</td><td className="min-w-32 p-3 align-top">{row.sector || "Not supplied"}</td><td className="whitespace-nowrap p-3 align-top tabular-nums">{value(row.composite_score ?? row.scores?.composite ?? row.factors?.composite)}</td></tr>)}</tbody></table></div></>}
      </section>
      <section aria-label="Selected factor evidence" className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">{active ? `${active.symbol} · factor evidence` : "Factor evidence"}</h2>{active && <button className={button} disabled={factorQuery.isFetching} onClick={() => void factorQuery.refetch()}>{factorQuery.isFetching ? "Loading factors…" : "Refresh factors"}</button>}</div>
        {!active ? <p className="text-terminal-muted">Select an available idea to inspect its scores.</p> : <><p>{active.company_name || active.name || active.symbol}</p><p className="text-terminal-muted">{market} · {active.sector || "Sector not supplied"}</p>{factorQuery.isError ? <p role="alert" className="text-terminal-neg">Factor evidence unavailable for {active.symbol}. Refresh to retry; no previous breakdown is shown.</p> : factorQuery.isPending ? <p role="status">Loading factor evidence for {active.symbol}…</p> : <>
          <p className="text-terminal-muted">As of: {detail?.as_of || "Not supplied"}</p>
          {plot.length ? <figure aria-label={`${active.symbol} returned factor scores`} className="min-w-0"><figcaption className="mb-2 text-terminal-muted">Returned scores · native service scale</figcaption><div className="h-72 min-w-0"><ResponsiveContainer width="100%" height="100%"><BarChart data={plot} layout="vertical" margin={{ left: 12, right: 24 }}><CartesianGrid stroke="var(--ot-color-border-default)" horizontal={false} /><XAxis type="number" domain={["auto", "auto"]} tick={{ fill: "var(--ot-color-text-muted)", fontSize: 12 }} /><YAxis type="category" dataKey="factor" width={108} tick={{ fill: "var(--ot-color-text-primary)", fontSize: 14 }} /><Tooltip contentStyle={{ backgroundColor: "var(--ot-color-surface-1)", borderColor: "var(--ot-color-border-default)", color: "var(--ot-color-text-primary)", fontSize: 14 }} itemStyle={{ color: "var(--ot-color-text-primary)" }} labelStyle={{ color: "var(--ot-color-text-primary)" }} /><ReferenceLine x={0} stroke="var(--ot-color-text-muted)" /><Bar dataKey="score" fill="var(--ot-color-accent-primary)" isAnimationActive={false} /></BarChart></ResponsiveContainer></div></figure> : <p className="text-terminal-muted">No numeric factor scores returned.</p>}
          <dl className="grid min-w-0 gap-2 sm:grid-cols-2">{values.map(row => <div key={row.factor} className="min-w-0 rounded border border-terminal-border p-3"><dt className="text-terminal-muted">{row.factor}</dt><dd className="mt-1 tabular-nums">{value(row.score)}</dd></div>)}</dl>
          <section aria-label="Returned ranking explanation"><h3 className="text-base">Why ranked</h3>{detail?.why_ranked?.length ? <ul className="mt-2 list-inside list-disc space-y-2">{detail.why_ranked.map((text, i) => <li key={i}>{text}</li>)}</ul> : <p className="mt-2 text-terminal-muted">No ranking explanation returned.</p>}{detail?.chips?.length ? <ul className="mt-3 flex flex-wrap gap-2" aria-label="Returned factor labels">{detail.chips.map((chip, i) => <li key={i} className="max-w-full rounded border border-terminal-border p-2">{chip}</li>)}</ul> : null}</section>
        </>}</>}
      </section>
    </div>
  </main>;
}
