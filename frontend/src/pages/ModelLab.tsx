import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createModelExperiment, listModelExperiments } from "../api/client";
import { api } from "../api/base";
import { InstallationWideLabNotice } from "../components/labs/InstallationWideLabNotice";
import { LabField, labControl, labDate, labFinite, labNumber, labPanel, labPercent, labText, refreshLabRegistry, useLabCreate } from "../components/labs/LabAuthoring";
import { useSettingsStore } from "../store/settingsStore";
import { benchmarkForMarket, DEFAULT_EQUITY_MARKET, equityRegionForMarket } from "../types/markets";

type LeaderRow = Record<string, unknown>;
const metrics = [
  { key: "sharpe", label: "Sharpe", direction: -1 }, { key: "cagr", label: "CAGR · %", direction: -1, percent: true },
  { key: "max_drawdown", label: "Maximum drawdown · %", direction: 1, percent: true }, { key: "turnover", label: "Turnover", direction: 1 },
  { key: "stability", label: "Stability", direction: -1 }, { key: "recency", label: "Run recency · reported", direction: -1, text: true },
  { key: "governance_state", label: "Service state", direction: 1, text: true },
];
function jsonObject(text: string, label: string): Record<string, unknown> {
  let value: unknown;
  try { value = JSON.parse(text, (_key, item) => { if (typeof item === "number" && !Number.isFinite(item)) throw new Error("Non-finite number"); return item; }); } catch { throw new Error(`${label} must contain valid JSON.`); }
  if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error(`${label} must be a JSON object, not an array or scalar.`);
  return value as Record<string, unknown>;
}
export function ModelLabPage() {
  const client = useQueryClient(), selectedMarket = useSettingsStore(state => state.selectedMarket);
  const [tag, setTag] = useState(""), [model, setModel] = useState("");
  const [boardMarket, setBoardMarket] = useState<"US" | "India">(equityRegionForMarket(selectedMarket) === "IN" ? "India" : "US");
  const [sortKey, setSortKey] = useState("sharpe");
  const [draft, setDraft] = useState({ name: "SMA Baseline", description: "Baseline trend model", tags: "baseline,trend", modelKey: "sma_crossover", benchmark: benchmarkForMarket(selectedMarket) as string, start: "2025-01-01", end: "2025-12-31", universe: '{"tickers":["AAPL"]}', params: '{"short_window":20,"long_window":50}', cost: '{"commission_bps":1,"slippage_bps":2,"initial_cash":100000}' });
  const definitionMarket = ["NSE", "BSE", "NYSE", "NASDAQ"].includes(selectedMarket) ? selectedMarket : DEFAULT_EQUITY_MARKET;
  useEffect(() => {
    setBoardMarket(equityRegionForMarket(selectedMarket) === "IN" ? "India" : "US");
    setDraft(current => ({ ...current, benchmark: ["SPY", "^NSEI"].includes(current.benchmark) ? benchmarkForMarket(selectedMarket) : current.benchmark }));
  }, [selectedMarket]);
  const registry = useQuery({ queryKey: ["model-lab", "experiments", tag, model], queryFn: async () => {
    const rows = await listModelExperiments({ tag: tag || undefined, model: model || undefined });
    if (!Array.isArray(rows) || rows.some(row => !row || typeof row.id !== "string" || !row.id.trim())) throw new Error("Unreadable registry");
    return rows;
  }, retry: false });
  const leaderboard = useQuery({ queryKey: ["model-lab", "leaderboard", boardMarket], queryFn: async () => {
    const { data } = await api.get("/model-lab/leaderboard", { params: { market: boardMarket } });
    const rows = Array.isArray(data) ? data : data?.items ?? data?.rows;
    if (!Array.isArray(rows) || rows.some(row => !row || typeof row !== "object" || Array.isArray(row))) throw new Error("Unreadable leaderboard");
    return rows as LeaderRow[];
  }, retry: false });
  const create = useLabCreate(createModelExperiment, () => refreshLabRegistry(client, ["model-lab", "experiments"]));
  const list = registry.isError ? [] : registry.data ?? [];
  const availableTags = [...new Set(list.flatMap(row => Array.isArray(row.tags) ? row.tags.filter((item): item is string => typeof item === "string" && Boolean(item.trim())) : []))].sort();
  const availableModels = [...new Set(list.map(row => row.model_key).filter(value => typeof value === "string" && Boolean(value.trim())))].sort();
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
  return <main aria-label="Model Lab authoring workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <header className="space-y-3"><div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><h1 className="text-xl font-semibold text-terminal-accent">Model Lab</h1><nav aria-label="Research suites" className="flex min-w-0 flex-wrap gap-2"><Link className={`${labControl} inline-flex items-center`} to="/backtesting">Backtesting Console</Link><Link className={`${labControl} inline-flex items-center`} aria-current="page" to="/backtesting/model-lab">Open Model Lab</Link></nav></div>
      <div className="[&>div]:!text-sm"><InstallationWideLabNotice name="Model Lab" /></div>
      <p className="text-terminal-muted">Save research configurations here; creating an experiment does not run a model or place a trade.</p>
    </header>
    <section aria-label="Saved model experiments" className={labPanel}>
      <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Experiments</h2><button className={labControl} disabled={registry.isFetching} onClick={() => void registry.refetch()}>{registry.isFetching ? "Refreshing experiments…" : "Refresh experiments"}</button></div>
      <div className="grid min-w-0 items-end gap-3 sm:grid-cols-2"><LabField label="Filter experiments by tag"><input className={`${labControl} w-full`} value={tag} onChange={event => setTag(event.target.value)} list="model-lab-tag-suggestions" /></LabField><LabField label="Filter experiments by model"><input className={`${labControl} w-full`} value={model} onChange={event => setModel(event.target.value)} list="model-lab-model-suggestions" /></LabField></div>
      <p className="text-terminal-muted">Filters apply to experiments only. Suggestions come from the currently returned registry; they are not a complete model catalog.</p>
      <datalist id="model-lab-tag-suggestions">{availableTags.map(value => <option key={value} value={value} />)}</datalist><datalist id="model-lab-model-suggestions">{availableModels.map(value => <option key={value} value={value} />)}</datalist>
      {registry.isPending ? <p role="status">Loading experiments…</p> : registry.isError ? <p role="alert" className="text-terminal-neg">Experiment retrieval failed or returned unreadable rows. Refresh to retry; no previous experiments are shown.</p> : !list.length ? <p role="status">No experiments returned for these filters.</p> : <div className="grid min-w-0 grid-cols-[repeat(auto-fit,minmax(min(100%,28rem),1fr))] gap-3">{list.map((row, index) => <article key={`${row.id}-${index}`} className="min-w-0 space-y-2 rounded border border-terminal-border p-3">
        <div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><h3 className="min-w-0 flex-1 basis-64 text-base text-terminal-accent">{labText(row.name)}</h3><Link className={`${labControl} inline-flex items-center`} to={`/backtesting/model-lab/experiments/${encodeURIComponent(row.id)}`}>Open experiment</Link></div>
        <p>Model: {labText(row.model_key)}</p><p className="whitespace-pre-wrap text-terminal-muted">{labText(row.description)}</p>
        <details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Saved experiment details · {row.id}</summary><dl className="grid min-w-0 gap-3 py-2 sm:grid-cols-2">{[["Experiment ID", row.id], ["Benchmark", row.benchmark_symbol], ["Start date", row.start_date], ["End date", row.end_date], ["Tags", Array.isArray(row.tags) ? row.tags.join(", ") : null], ["Created · reported", row.created_at]].map(([label, value]) => <div key={label!} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1 whitespace-pre-wrap">{labText(value)}</dd></div>)}</dl></details>
      </article>)}</div>}
    </section>
    <details className={labPanel}><summary className="min-h-11 cursor-pointer py-3 text-base text-terminal-accent">New experiment</summary>
      <form noValidate className="space-y-3" onSubmit={event => {
        event.preventDefault();
        if (!draft.name.trim() || draft.name.trim().length > 160 || !draft.modelKey.trim() || draft.modelKey.trim().length > 120 || !labDate(draft.start) || !labDate(draft.end) || draft.start > draft.end) { create.invalid("Enter an experiment name (1–160 characters), model key (1–120 characters) and an ordered valid date range. Your draft is kept."); return; }
        try {
          const universe = jsonObject(draft.universe, "Universe JSON"), params = jsonObject(draft.params, "Parameters JSON"), cost = jsonObject(draft.cost, "Cost model JSON");
          void create.save({ name: draft.name.trim(), description: draft.description, tags: draft.tags.split(",").map(item => item.trim()).filter(Boolean), model_key: draft.modelKey.trim(), benchmark_symbol: draft.benchmark || undefined, start_date: draft.start, end_date: draft.end, universe_json: { market: definitionMarket, ...universe }, params_json: params, cost_model_json: cost });
        } catch (error) { create.invalid(`${error instanceof Error ? error.message : "Check the JSON fields."} Your draft is kept.`); }
      }}>
        <p className="text-terminal-muted">Default universe market: {definitionMarket} · workspace selector: {selectedMarket}. Universe JSON may override this default. {definitionMarket !== selectedMarket && `The legacy form maps this context to ${definitionMarket}; it does not establish support for the selected market.`}</p>
        <fieldset disabled={create.saving} className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-3">
          <LabField label="Experiment name"><input className={`${labControl} w-full`} maxLength={160} value={draft.name} onChange={event => update("name", event.target.value)} /></LabField>
          <LabField label="Model key"><input className={`${labControl} w-full`} maxLength={120} list="model-lab-model-suggestions" value={draft.modelKey} onChange={event => update("modelKey", event.target.value)} /></LabField>
          <LabField label="Benchmark symbol"><input className={`${labControl} w-full`} value={draft.benchmark} onChange={event => update("benchmark", event.target.value)} /></LabField>
          <LabField label="Start date"><input className={`${labControl} w-full`} type="date" value={draft.start} onChange={event => update("start", event.target.value)} /></LabField>
          <LabField label="End date"><input className={`${labControl} w-full`} type="date" value={draft.end} onChange={event => update("end", event.target.value)} /></LabField>
          <LabField label="Tags · comma-separated"><input className={`${labControl} w-full`} value={draft.tags} onChange={event => update("tags", event.target.value)} /></LabField>
          {availableTags.length > 0 && <div className="col-span-full flex min-w-0 flex-wrap items-center gap-2"><span>Append a returned tag:</span>{availableTags.map(value => <button key={value} type="button" className={`${labControl} whitespace-normal text-left [overflow-wrap:anywhere]`} onClick={() => { const current = draft.tags.split(",").map(item => item.trim()).filter(Boolean); if (!current.includes(value)) update("tags", [...current, value].join(",")); }}>{value}</button>)}</div>}
          <div className="col-span-full"><LabField label="Description"><textarea className={`${labControl} min-h-24 w-full`} value={draft.description} onChange={event => update("description", event.target.value)} /></LabField></div>
          <LabField label="Universe JSON"><textarea spellCheck={false} className={`${labControl} min-h-40 w-full font-mono`} value={draft.universe} onChange={event => update("universe", event.target.value)} /></LabField>
          <LabField label="Parameters JSON"><textarea spellCheck={false} className={`${labControl} min-h-40 w-full font-mono`} value={draft.params} onChange={event => update("params", event.target.value)} /></LabField>
          <LabField label="Cost model JSON"><textarea spellCheck={false} className={`${labControl} min-h-40 w-full font-mono`} value={draft.cost} onChange={event => update("cost", event.target.value)} /></LabField>
          <p className="col-span-full text-terminal-muted">All three JSON fields must be objects. Model keys and parameter meanings are defined by the host; saving is not model validation. Costs use the host's schema; the default commission_bps and slippage_bps are basis points (1 bp = 0.01%).</p>
        </fieldset>
        <button className={labControl} disabled={create.saving}>{create.saving ? "Saving experiment…" : "Create Experiment"}</button>
        {create.status && <p ref={create.feedbackRef} tabIndex={-1} role={create.status.failed ? "alert" : "status"} className={create.status.failed ? "text-terminal-neg" : "text-terminal-text"}>{create.status.message}</p>}
        {create.status?.id && <Link className={`${labControl} inline-flex items-center`} to={`/backtesting/model-lab/experiments/${encodeURIComponent(create.status.id)}`}>Open created experiment</Link>}
      </form>
    </details>
    <section aria-label="Model Lab leaderboard" className={labPanel}>
      <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Model Leaderboard</h2><button className={labControl} disabled={leaderboard.isFetching} onClick={() => void leaderboard.refetch()}>{leaderboard.isFetching ? "Refreshing leaderboard…" : "Refresh leaderboard"}</button></div>
      <div className="flex min-w-0 flex-wrap items-end gap-3"><LabField label="Leaderboard request market"><select className={`${labControl} block`} value={boardMarket} onChange={event => setBoardMarket(event.target.value as "US" | "India")}><option>US</option><option>India</option></select></LabField><LabField label="Sort returned rows by"><select className={`${labControl} block w-full`} value={sortKey} onChange={event => setSortKey(event.target.value)}>{metrics.map(metric => <option key={metric.key} value={metric.key}>{metric.label} · {metric.direction === 1 ? "ascending" : "descending"}</option>)}</select></LabField></div>
      <p className="text-terminal-muted">Requested market: {boardMarket}. Local sort covers returned rows only; the service defaults to at most 50 preselected runs. Recency is a reported date. Service state is inferred from run status, not independent governance approval.</p>
      {leaderboard.isPending ? <p role="status">Loading leaderboard…</p> : leaderboard.isError ? <p role="alert" className="text-terminal-neg">Leaderboard retrieval failed or returned unreadable rows. Refresh to retry; no previous scores are shown.</p> : !leaders.length ? <p role="status">No leaderboard rows returned for this request market.</p> : <div role="region" aria-label="Model leaderboard records" tabIndex={0} className="min-w-0 overflow-auto rounded border border-terminal-border">
        <table className="w-full text-left text-sm"><caption className="sr-only">Returned model run scores</caption><thead><tr>{["Run", "Experiment", "Model", "Reported market", ...metrics.map(metric => metric.label)].map(label => <th key={label} scope="col" className="whitespace-nowrap px-3 py-3 font-medium">{label}</th>)}</tr></thead><tbody>{leaders.map((row, index) => <tr key={index} className="border-t border-terminal-border">
          <td className="min-w-[14rem] px-3 py-3 align-top">{typeof row.run_id === "string" && row.run_id.trim() ? <Link className="text-terminal-accent underline" to={`/backtesting/model-lab/runs/${encodeURIComponent(row.run_id)}`}>{row.run_id}</Link> : "Not supplied"}</td>
          <td className="min-w-[20rem] whitespace-pre-wrap px-3 py-3 align-top">{labText(row.name || row.experiment_id)}</td><td className="min-w-[14rem] px-3 py-3 align-top">{labText(row.model_key)}</td><td className="min-w-[10rem] px-3 py-3 align-top">{labText(row.market)}</td>
          {metrics.map(metric => <td key={metric.key} className={`px-3 py-3 align-top ${metric.text ? "min-w-[12rem] whitespace-pre-wrap" : "whitespace-nowrap text-right tabular-nums"}`}>{metric.text ? labText(row[metric.key]) : metric.percent ? labPercent(row[metric.key]) : labNumber(row[metric.key])}</td>)}
        </tr>)}</tbody></table>
      </div>}
    </section>
  </main>;
}
