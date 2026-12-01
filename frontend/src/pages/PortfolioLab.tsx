import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createPortfolioDefinition, listPortfolioDefinitions, type RebalanceFrequency, type WeightingMethod } from "../api/client";
import { api } from "../api/base";
import { LabAuthoringHeader, LabField, labControl, labDate, labFinite, labNumber, labPanel, labPercent, labText, refreshLabRegistry, useLabCreate } from "../components/labs/LabAuthoring";
import { useSettingsStore } from "../store/settingsStore";
import { benchmarkForMarket, DEFAULT_EQUITY_MARKET, equityRegionForMarket } from "../types/markets";

type LeaderRow = Record<string, unknown>;
const metrics = [
  { key: "sharpe", label: "Sharpe", direction: -1 }, { key: "cagr", label: "CAGR · %", direction: -1, percent: true },
  { key: "max_drawdown", label: "Maximum drawdown · %", direction: 1, percent: true }, { key: "turnover", label: "Turnover", direction: 1 },
  { key: "stability", label: "Stability", direction: -1 }, { key: "recency", label: "Run recency · reported", direction: -1, text: true },
  { key: "governance_state", label: "Service state", direction: 1, text: true },
];
export function PortfolioLabPage() {
  const client = useQueryClient(), selectedMarket = useSettingsStore(state => state.selectedMarket);
  const [boardMarket, setBoardMarket] = useState<"US" | "India">(equityRegionForMarket(selectedMarket) === "IN" ? "India" : "US");
  const [sortKey, setSortKey] = useState("sharpe");
  const [draft, setDraft] = useState({ name: "Core Multi-Asset", description: "Portfolio lab baseline", tags: "core,multi-asset", tickers: "AAPL,MSFT,GOOGL,AMZN", start: "2025-01-01", end: "2025-12-31", benchmark: benchmarkForMarket(selectedMarket) as string, frequency: "WEEKLY" as RebalanceFrequency, weighting: "RISK_PARITY" as WeightingMethod, max: "0.25", cash: "0" });
  const definitionMarket = ["NSE", "BSE", "NYSE", "NASDAQ"].includes(selectedMarket) ? selectedMarket : DEFAULT_EQUITY_MARKET;
  useEffect(() => {
    setBoardMarket(equityRegionForMarket(selectedMarket) === "IN" ? "India" : "US");
    setDraft(current => ({ ...current, benchmark: ["SPY", "^NSEI"].includes(current.benchmark) ? benchmarkForMarket(selectedMarket) : current.benchmark }));
  }, [selectedMarket]);
  const registry = useQuery({ queryKey: ["portfolio-lab", "portfolios"], queryFn: async () => {
    const rows = await listPortfolioDefinitions();
    if (!Array.isArray(rows) || rows.some(row => !row || typeof row.id !== "string" || !row.id.trim())) throw new Error("Unreadable registry");
    return rows;
  }, retry: false });
  const leaderboard = useQuery({ queryKey: ["portfolio-lab", "leaderboard", boardMarket], queryFn: async () => {
    const { data } = await api.get("/portfolio-lab/leaderboard", { params: { market: boardMarket } });
    const rows = Array.isArray(data) ? data : data?.items ?? data?.rows;
    if (!Array.isArray(rows) || rows.some(row => !row || typeof row !== "object" || Array.isArray(row))) throw new Error("Unreadable leaderboard");
    return rows as LeaderRow[];
  }, retry: false });
  const create = useLabCreate(createPortfolioDefinition, () => refreshLabRegistry(client, ["portfolio-lab", "portfolios"]));
  const list = registry.isError ? [] : registry.data ?? [];
  const sort = metrics.find(item => item.key === sortKey)!;
  const sortValue = (row: LeaderRow): number | string | null => {
    if (sort.key === "recency") { const value = typeof row.recency === "string" ? Date.parse(row.recency) : NaN; return Number.isFinite(value) ? value : null; }
    if (sort.text) return typeof row[sort.key] === "string" && String(row[sort.key]).trim() ? String(row[sort.key]) : null;
    return labFinite(row[sort.key]) ? row[sort.key] as number : null;
  };
  const leaders = [...(leaderboard.isError ? [] : leaderboard.data ?? [])].sort((a, b) => {
    const left = sortValue(a), right = sortValue(b);
    if (left === null || right === null) return left === right ? 0 : left === null ? 1 : -1;
    return sort.direction * (typeof left === "number" && typeof right === "number" ? left - right : String(left).localeCompare(String(right)));
  });
  const update = (key: keyof typeof draft, value: string) => setDraft(current => ({ ...current, [key]: value }));
  return <main aria-label="Portfolio Lab definitions workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <LabAuthoringHeader page="Definitions" />
    <section aria-label="Saved portfolio definitions" className={labPanel}>
      <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Portfolio Definitions</h2><button className={labControl} disabled={registry.isFetching} onClick={() => void registry.refetch()}>{registry.isFetching ? "Refreshing definitions…" : "Refresh definitions"}</button></div>
      {registry.isPending ? <p role="status">Loading portfolio definitions…</p> : registry.isError ? <p role="alert" className="text-terminal-neg">Definition retrieval failed or returned unreadable rows. Refresh to retry; no previous definitions are shown.</p> : !list.length ? <p role="status">No portfolio definitions saved in this installation.</p> : <div className="grid min-w-0 grid-cols-[repeat(auto-fit,minmax(min(100%,28rem),1fr))] gap-3">{list.map((row, index) => <article key={`${row.id}-${index}`} className="min-w-0 space-y-2 rounded border border-terminal-border p-3">
        <div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><h3 className="min-w-0 flex-1 basis-64 text-base text-terminal-accent">{labText(row.name)}</h3><Link className={`${labControl} inline-flex items-center`} to={`/equity/portfolio/lab/portfolios/${encodeURIComponent(row.id)}`}>Open definition</Link></div>
        <p>Weighting: {labText(row.weighting_method)} · rebalance: {labText(row.rebalance_frequency)}</p>
        <p className="whitespace-pre-wrap text-terminal-muted">{labText(row.description)}</p>
        <details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Saved definition details · {row.id}</summary><dl className="grid min-w-0 gap-3 py-2 sm:grid-cols-2">{[["Definition ID", row.id], ["Benchmark", row.benchmark_symbol], ["Start date", row.start_date], ["End date", row.end_date], ["Tags", Array.isArray(row.tags) ? row.tags.join(", ") : null], ["Created · reported", row.created_at]].map(([label, value]) => <div key={label!} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1 whitespace-pre-wrap">{labText(value)}</dd></div>)}</dl></details>
      </article>)}</div>}
    </section>
    <details className={labPanel}>
      <summary className="min-h-11 cursor-pointer py-3 text-base text-terminal-accent">New portfolio definition</summary>
      <form noValidate className="space-y-3" onSubmit={event => {
        event.preventDefault(); const tickers = draft.tickers.split(",").map(item => item.trim().toUpperCase()).filter(Boolean), max = Number(draft.max), cash = Number(draft.cash);
        if (!draft.name.trim() || draft.name.trim().length > 160 || !tickers.length || !labDate(draft.start) || !labDate(draft.end) || draft.start > draft.end || !draft.max.trim() || !draft.cash.trim() || !Number.isFinite(max) || max < 0.05 || max > 1 || !Number.isFinite(cash) || cash < 0 || cash > 0.9) { create.invalid("Enter a name (1–160 characters), at least one ticker, an ordered valid date range, maximum weight 0.05–1 and cash buffer 0–0.9. Your draft is kept."); return; }
        void create.save({ name: draft.name.trim(), description: draft.description, tags: draft.tags.split(",").map(item => item.trim()).filter(Boolean), universe_json: { tickers, market: definitionMarket }, benchmark_symbol: draft.benchmark.trim().toUpperCase() || undefined, start_date: draft.start, end_date: draft.end, rebalance_frequency: draft.frequency, weighting_method: draft.weighting, constraints_json: { max_weight: max, cash_buffer: cash } });
      }}>
        <p className="text-terminal-muted">Definition market: {definitionMarket} · workspace selector: {selectedMarket}. {definitionMarket !== selectedMarket && `The legacy form maps this context to ${definitionMarket}; it does not establish support for the selected market. `}Weights are fractions, not percentages.</p>
        <fieldset disabled={create.saving} className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-3">
          <LabField label="Definition name"><input className={`${labControl} w-full`} maxLength={160} value={draft.name} onChange={event => update("name", event.target.value)} /></LabField>
          <LabField label="Benchmark symbol"><input className={`${labControl} w-full`} value={draft.benchmark} onChange={event => update("benchmark", event.target.value)} /></LabField>
          <LabField label="Tags · comma-separated"><input className={`${labControl} w-full`} value={draft.tags} onChange={event => update("tags", event.target.value)} /></LabField>
          <LabField label="Start date"><input className={`${labControl} w-full`} type="date" value={draft.start} onChange={event => update("start", event.target.value)} /></LabField>
          <LabField label="End date"><input className={`${labControl} w-full`} type="date" value={draft.end} onChange={event => update("end", event.target.value)} /></LabField>
          <LabField label="Rebalance frequency"><select className={`${labControl} w-full`} value={draft.frequency} onChange={event => update("frequency", event.target.value)}>{["DAILY", "WEEKLY", "MONTHLY"].map(value => <option key={value}>{value}</option>)}</select></LabField>
          <LabField label="Weighting method"><select className={`${labControl} w-full`} value={draft.weighting} onChange={event => update("weighting", event.target.value)}>{["EQUAL", "VOL_TARGET", "RISK_PARITY"].map(value => <option key={value}>{value}</option>)}</select></LabField>
          <LabField label="Maximum asset weight · fraction"><input className={`${labControl} w-full`} type="number" min="0.05" max="1" step="0.01" value={draft.max} onChange={event => update("max", event.target.value)} /></LabField>
          <LabField label="Cash buffer · fraction"><input className={`${labControl} w-full`} type="number" min="0" max="0.9" step="0.01" value={draft.cash} onChange={event => update("cash", event.target.value)} /></LabField>
          <div className="col-span-full grid min-w-0 gap-3 sm:grid-cols-2">
          <LabField label="Description"><textarea className={`${labControl} min-h-24 w-full`} value={draft.description} onChange={event => update("description", event.target.value)} /></LabField>
          <LabField label="Universe tickers · comma-separated"><textarea className={`${labControl} min-h-24 w-full`} value={draft.tickers} onChange={event => update("tickers", event.target.value)} /></LabField>
          </div>
          <p className="col-span-full text-terminal-muted">0.25 means 25%. Saved constraints are not a guarantee of feasible weights or model correctness.</p>
        </fieldset>
        <button className={labControl} disabled={create.saving}>{create.saving ? "Saving definition…" : "Create Portfolio"}</button>
        {create.status && <p ref={create.feedbackRef} tabIndex={-1} role={create.status.failed ? "alert" : "status"} className={create.status.failed ? "text-terminal-neg" : "text-terminal-text"}>{create.status.message}</p>}
        {create.status?.id && <Link className={`${labControl} inline-flex items-center`} to={`/equity/portfolio/lab/portfolios/${encodeURIComponent(create.status.id)}`}>Open created definition</Link>}
      </form>
    </details>
    <section aria-label="Portfolio Lab leaderboard" className={labPanel}>
      <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Portfolio Leaderboard</h2><button className={labControl} disabled={leaderboard.isFetching} onClick={() => void leaderboard.refetch()}>{leaderboard.isFetching ? "Refreshing leaderboard…" : "Refresh leaderboard"}</button></div>
      <div className="flex min-w-0 flex-wrap items-end gap-3"><label className="min-w-0 space-y-1"><span className="block">Leaderboard request market</span><select className={`${labControl} block`} value={boardMarket} onChange={event => setBoardMarket(event.target.value as "US" | "India")}><option>US</option><option>India</option></select></label><label className="min-w-0 space-y-1"><span className="block">Sort returned rows by</span><select className={`${labControl} block w-full`} value={sortKey} onChange={event => setSortKey(event.target.value)}>{metrics.map(metric => <option key={metric.key} value={metric.key}>{metric.label} · {metric.direction === 1 ? "ascending" : "descending"}</option>)}</select></label></div>
      <p className="text-terminal-muted">Requested market: {boardMarket}. Local sort covers returned rows only; the service defaults to at most 50 preselected runs. Recency is a reported date. Service state is inferred from run status, not independent governance approval.</p>
      {leaderboard.isPending ? <p role="status">Loading leaderboard…</p> : leaderboard.isError ? <p role="alert" className="text-terminal-neg">Leaderboard retrieval failed or returned unreadable rows. Refresh to retry; no previous scores are shown.</p> : !leaders.length ? <p role="status">No leaderboard rows returned for this request market.</p> : <div role="region" aria-label="Portfolio leaderboard records" tabIndex={0} className="min-w-0 overflow-auto rounded border border-terminal-border">
        <table className="w-full text-left text-sm"><caption className="sr-only">Returned portfolio run scores</caption><thead><tr>{["Run", "Portfolio definition", "Reported market", ...metrics.map(metric => metric.label)].map(label => <th key={label} scope="col" className="whitespace-nowrap px-3 py-3 font-medium">{label}</th>)}</tr></thead><tbody>{leaders.map((row, index) => <tr key={index} className="border-t border-terminal-border">
          <td className="min-w-[14rem] px-3 py-3 align-top">{typeof row.run_id === "string" && row.run_id.trim() ? <Link className="text-terminal-accent underline" to={`/equity/portfolio/lab/runs/${encodeURIComponent(row.run_id)}`}>{row.run_id}</Link> : "Not supplied"}</td>
          <td className="min-w-[20rem] whitespace-pre-wrap px-3 py-3 align-top">{labText(row.name || row.portfolio_id)}</td><td className="min-w-[10rem] px-3 py-3 align-top">{labText(row.market)}</td>
          {metrics.map(metric => <td key={metric.key} className={`px-3 py-3 align-top ${metric.text ? "min-w-[12rem] whitespace-pre-wrap" : "whitespace-nowrap text-right tabular-nums"}`}>{metric.text ? labText(row[metric.key]) : metric.percent ? labPercent(row[metric.key]) : labNumber(row[metric.key])}</td>)}
        </tr>)}</tbody></table>
      </div>}
    </section>
  </main>;
}
