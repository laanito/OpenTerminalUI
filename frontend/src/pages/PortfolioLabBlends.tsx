import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createStrategyBlend, listStrategyBlends } from "../api/client";
import { LabAuthoringHeader, LabField, labControl, labFinite, labPanel, labPercent, labText, refreshLabRegistry, useLabCreate } from "../components/labs/LabAuthoring";

const options = ["sma_crossover", "ema_crossover", "mean_reversion", "breakout_20", "macd_crossover", "pure_jump_markov_vol"];
export function PortfolioLabBlendsPage() {
  const client = useQueryClient();
  const [name, setName] = useState("Balanced Blend");
  const [method, setMethod] = useState<"WEIGHTED_SUM_RETURNS" | "WEIGHTED_SUM_SIGNALS">("WEIGHTED_SUM_RETURNS");
  const [rows, setRows] = useState([{ key: 1, model_key: "sma_crossover", weight: "0.5", params: "{}" }, { key: 2, model_key: "mean_reversion", weight: "0.5", params: "{}" }]);
  const nextKey = useRef(3), focusNext = useRef<number | "add" | null>(null), modelRefs = useRef<Record<number, HTMLSelectElement | null>>({}), addRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (focusNext.current === "add") addRef.current?.focus({ preventScroll: true });
    else if (focusNext.current !== null) modelRefs.current[focusNext.current]?.focus({ preventScroll: true });
    focusNext.current = null;
  }, [rows]);
  const registry = useQuery({ queryKey: ["portfolio-lab", "blends"], queryFn: async () => {
    const data = await listStrategyBlends();
    if (!Array.isArray(data) || data.some(blend => !blend || typeof blend.id !== "string" || !blend.id.trim() || !Array.isArray(blend.strategies_json) || blend.strategies_json.some(row => !row || typeof row.model_key !== "string"))) throw new Error("Unreadable blends");
    return data;
  }, retry: false });
  const create = useLabCreate(createStrategyBlend, () => refreshLabRegistry(client, ["portfolio-lab", "blends"]));
  const normalized = useMemo(() => {
    const weights = rows.map(row => row.weight.trim() ? Number(row.weight) : NaN), total = weights.reduce((sum, weight) => sum + weight, 0);
    return weights.every(weight => Number.isFinite(weight) && weight >= 0) && Number.isFinite(total) && total > 0 ? weights.map(weight => weight / total) : null;
  }, [rows]);
  const list = registry.isError ? [] : registry.data ?? [];
  const update = (key: number, field: "model_key" | "weight" | "params", value: string) => setRows(current => current.map(row => row.key === key ? { ...row, [field]: value } : row));
  return <main aria-label="Portfolio Lab blends workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <LabAuthoringHeader page="Blends" />
    <section aria-label="Saved strategy blends" className={labPanel}>
      <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Saved Blends</h2><button className={labControl} disabled={registry.isFetching} onClick={() => void registry.refetch()}>{registry.isFetching ? "Refreshing blends…" : "Refresh blends"}</button></div>
      {registry.isPending ? <p role="status">Loading saved blends…</p> : registry.isError ? <p role="alert" className="text-terminal-neg">Blend retrieval failed or returned unreadable rows. Refresh to retry; no previous blends are shown.</p> : !list.length ? <p role="status">No blends defined in this installation.</p> : <div className="grid min-w-0 grid-cols-[repeat(auto-fit,minmax(min(100%,28rem),1fr))] gap-3">{list.map((blend, index) => <article key={`${blend.id}-${index}`} className="min-w-0 space-y-3 rounded border border-terminal-border p-3">
        <h3 className="text-base text-terminal-accent">{labText(blend.name)}</h3><p className="text-terminal-muted">Method: {labText(blend.blend_method)} · {blend.strategies_json.length} saved strategies.</p>
        <ul className="space-y-2">{blend.strategies_json.map((row, i) => <li key={i} className="flex min-w-0 flex-wrap justify-between gap-2"><span>{labText(row.model_key)}</span><span>Saved weight: {labPercent(row.weight)}</span></li>)}</ul>
        {!blend.strategies_json.length && <p>No saved strategies returned.</p>}
        <details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Saved blend details · {blend.id}</summary><p className="py-2">Blend ID: {blend.id} · created: {labText(blend.created_at)}</p>{blend.strategies_json.map((row, i) => <div key={i} className="min-w-0 space-y-2 py-2"><h4>Parameters · {labText(row.model_key)}</h4><pre className="min-w-0 whitespace-pre-wrap text-sm [overflow-wrap:anywhere]">{row.params_json === undefined ? "Not supplied" : JSON.stringify(row.params_json, null, 2)}</pre></div>)}</details>
      </article>)}</div>}
    </section>
    <details className={labPanel}>
      <summary className="min-h-11 cursor-pointer py-3 text-base text-terminal-accent">Blend Builder</summary>
      <form noValidate className="space-y-3" onSubmit={event => {
        event.preventDefault();
        if (!name.trim() || name.trim().length > 160 || !rows.length || !normalized) { create.invalid("Enter a name (1–160 characters) and at least one strategy. Weights must be finite and non-negative with a positive total. Your draft is kept."); return; }
        try {
          const strategies = rows.map((row, i) => {
            const params = JSON.parse(row.params, (_key, value) => { if (typeof value === "number" && !Number.isFinite(value)) throw new Error("Non-finite JSON number"); return value; });
            if (!params || typeof params !== "object" || Array.isArray(params)) throw new Error("Parameters must be an object");
            return { model_key: row.model_key, weight: normalized[i], params_json: params };
          });
          void create.save({ name: name.trim(), blend_method: method, strategies_json: strategies });
        } catch { create.invalid("Each strategy needs a valid JSON object with finite numbers in its parameters. Your draft is kept."); }
      }}>
        <p className="text-terminal-muted">Relative input weights are normalized to sum to 1 before saving (1 and 3 become 25% and 75%). Default mode: weighted sum of returns. Saving does not execute the blend or validate its investment model.</p>
        <fieldset disabled={create.saving} className="min-w-0 space-y-3">
          <div className="grid min-w-0 gap-3 sm:grid-cols-2"><LabField label="Blend name"><input className={`${labControl} w-full`} maxLength={160} value={name} onChange={event => setName(event.target.value)} /></LabField>
            <LabField label="Blend method"><select className={`${labControl} w-full`} value={method} onChange={event => setMethod(event.target.value as typeof method)}><option value="WEIGHTED_SUM_RETURNS">Weighted sum of returns</option><option value="WEIGHTED_SUM_SIGNALS">Weighted sum of signals</option></select></LabField></div>
          {rows.map((row, index) => <fieldset key={row.key} className="min-w-0 space-y-3 rounded border border-terminal-border p-3"><legend className="px-2">Strategy {index + 1}</legend>
            <div className="grid min-w-0 items-end gap-3 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto]">
              <LabField label={`Strategy ${index + 1} model`}><select ref={node => { modelRefs.current[row.key] = node; }} className={`${labControl} w-full`} value={row.model_key} onChange={event => update(row.key, "model_key", event.target.value)}>{options.map(value => <option key={value}>{value}</option>)}</select></LabField>
              <LabField label={`Strategy ${index + 1} relative weight`}><input className={`${labControl} w-full`} type="number" min="0" step="any" value={row.weight} onChange={event => update(row.key, "weight", event.target.value)} /></LabField>
              <button type="button" className={labControl} aria-label={`Remove strategy ${index + 1}`} onClick={() => { focusNext.current = "add"; setRows(current => current.filter(item => item.key !== row.key)); }}>Remove strategy</button>
            </div>
            <p className="text-terminal-muted">Selected model: {row.model_key} · normalized preview: {normalized ? labPercent(normalized[index]) : "Not supplied"}.</p>
            <LabField label={`Strategy ${index + 1} parameters JSON`}><textarea className={`${labControl} min-h-28 w-full font-mono`} value={row.params} onChange={event => update(row.key, "params", event.target.value)} /></LabField>
          </fieldset>)}
          <button ref={addRef} type="button" className={labControl} onClick={() => { const key = nextKey.current++; focusNext.current = key; setRows(current => [...current, { key, model_key: "sma_crossover", weight: "0.2", params: "{}" }]); }}>Add Strategy</button>
        </fieldset>
        <button className={labControl} disabled={create.saving}>{create.saving ? "Saving blend…" : "Save Blend"}</button>
        {create.status && <p ref={create.feedbackRef} tabIndex={-1} role={create.status.failed ? "alert" : "status"} className={create.status.failed ? "text-terminal-neg" : "text-terminal-text"}>{create.status.message}</p>}
        {create.status?.id && <p>Saved blend ID: {create.status.id}</p>}
      </form>
    </details>
  </main>;
}
