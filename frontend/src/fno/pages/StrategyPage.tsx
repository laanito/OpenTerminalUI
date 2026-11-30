import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fetchOptionChain, fetchStrategyPayoff, fetchStrategyPresets, fetchStrategyFromPreset } from "../api/fnoApi";
import { useFnoContext } from "../FnoLayout";
import type { StrategyPayoffResponse } from "../types/fno";
import { fnoControl, fnoNumber, isFiniteValue, priceUnit } from "../components/FnoUI";
import { FnoPanel, FnoRefresh, fnoScopeMatches, fnoTable } from "../components/FnoReadUI";
import { pendingStrategyKey, readPendingLegs, readStrategyLegs, sameStrategyLegs, submitLegs, toDraft, type DraftLeg, type PendingLeg } from "../components/strategyDraft";

type Scope = { symbol: string; expiry: string; units: string; timestamp: string };
const scopeKey = (scope: { symbol: string; expiry: string }) => `${scope.symbol}:${scope.expiry}`;
const presetLabel = (name: string) => name.replace(/_/g, " ");
export function StrategyPage() {
  const { symbol, expiry, expiryStatus } = useFnoContext();
  const enabled = Boolean(expiry) && (!expiryStatus || expiryStatus === "ready");
  const [legs, setLegs] = useState<DraftLeg[]>([]);
  const [draftScope, setDraftScope] = useState<Scope | null>(null);
  const [preset, setPreset] = useState("");
  const [busy, setBusy] = useState<"preset" | "payoff" | null>(null);
  const [error, setError] = useState("");
  const [result, setResult] = useState<{ data: StrategyPayoffResponse; scope: Scope; inputs: string } | null>(null);
  const [queued, setQueued] = useState<{ raw: string; items: PendingLeg[]; error: boolean } | null>(null);
  const [reviewQueue, setReviewQueue] = useState(false);
  const requestId = useRef(0);
  const currentScope = useRef(""); currentScope.current = enabled ? `${symbol}:${expiry}` : "";
  const chainQuery = useQuery({ queryKey: ["fno-strategy-chain", symbol, expiry], queryFn: () => fetchOptionChain(symbol, expiry, 25), enabled, staleTime: 30_000, refetchInterval: 60_000, retry: false });
  const presets = useQuery({ queryKey: ["fno-strategy-presets"], queryFn: fetchStrategyPresets, staleTime: 5 * 60_000, retry: false });
  const candidate = chainQuery.data;
  const chain = enabled && !chainQuery.isError && fnoScopeMatches(candidate, symbol, expiry) && Array.isArray(candidate?.strikes) && (!candidate?.degraded || candidate.degraded.source === "stale_cache") ? candidate : undefined;
  const strikes = useMemo(() => [...new Set((chain?.strikes ?? []).filter(row => row && isFiniteValue(row.strike_price) && row.strike_price > 0).map(row => row.strike_price))], [chain]);
  const matches = !draftScope || scopeKey(draftScope) === currentScope.current;
  const submitted = submitLegs(legs, expiry);
  const inputKey = JSON.stringify(legs);
  const visibleResult = enabled && matches && result && scopeKey(result.scope) === currentScope.current && result.inputs === inputKey ? result : null;
  const presetNames = !presets.isError && presets.data ? Object.keys(presets.data) : [];
  const chosenPreset = presetNames.includes(preset) ? preset : presetNames[0] || "";
  function invalidate() { requestId.current++; setResult(null); setError(""); setBusy(null); }
  useEffect(() => { requestId.current++; setResult(null); setError(""); setBusy(null); }, [symbol, expiry, enabled]);
  function scope(): Scope { return { symbol, expiry, units: priceUnit(chain?.market), timestamp: typeof chain?.timestamp === "string" && chain.timestamp ? chain.timestamp : "Not supplied" }; }
  function edit(next: DraftLeg[]) { invalidate(); setLegs(next); }
  function readQueue() {
    try { const raw = localStorage.getItem(pendingStrategyKey); if (!raw) { setQueued(null); return; } try { setQueued({ raw, items: readPendingLegs(raw), error: false }); } catch { setQueued({ raw, items: [], error: true }); } }
    catch { setQueued({ raw: "", items: [], error: true }); }
  }
  useEffect(() => { readQueue(); const changed = (event: StorageEvent) => { if (!event.key || event.key === pendingStrategyKey) readQueue(); }; window.addEventListener("fno:add-leg", readQueue); window.addEventListener("storage", changed); return () => { window.removeEventListener("fno:add-leg", readQueue); window.removeEventListener("storage", changed); }; }, []);
  function addLeg() {
    if (!enabled || !matches) return;
    const strike = strikes.includes(chain?.atm_strike ?? NaN) ? chain!.atm_strike : strikes[Math.floor(strikes.length / 2)];
    const premium = chain?.strikes.find(row => row?.strike_price === strike)?.ce?.ltp;
    if (!draftScope) setDraftScope(scope());
    edit([...legs, { type: "CE", action: "buy", strike: strike === undefined ? "" : String(strike), premium: isFiniteValue(premium) && premium >= 0 ? String(premium) : "", lots: "1", lot_size: "50", expiry }]);
  }
  function importQueue() {
    if (!queued || queued.error || !queued.items.length || !enabled || !matches) return;
    try {
      if (localStorage.getItem(pendingStrategyKey) !== queued.raw) { readQueue(); setError("Queued legs changed. Review them again before importing."); return; }
      localStorage.removeItem(pendingStrategyKey);
      if (!draftScope) setDraftScope(scope());
      edit([...legs, ...queued.items.map(item => toDraft({ type: item.side, strike: item.strike, action: "buy", premium: item.ltp, lots: 1, lot_size: 50, expiry }))]);
      setQueued(null); setReviewQueue(false);
    } catch { setError("Could not read or consume queued legs. Nothing was imported; the browser draft is kept."); }
  }
  async function loadPreset() {
    if (!chosenPreset || !enabled || busy) return;
    invalidate(); const id = ++requestId.current, captured = scope(); setBusy("preset");
    try {
      const out = await fetchStrategyFromPreset({ preset: chosenPreset, symbol, expiry });
      const loaded = readStrategyLegs(out?.legs, expiry);
      if (id !== requestId.current || currentScope.current !== scopeKey(captured)) return;
      setDraftScope(captured); setLegs(loaded.map(toDraft));
    } catch { if (id === requestId.current && currentScope.current === scopeKey(captured)) setError("Could not load a usable preset for this scope. Your draft is kept; retry manually."); }
    finally { if (id === requestId.current) setBusy(null); }
  }
  async function calculate() {
    if (!enabled || !matches || !submitted || !draftScope || busy) return;
    invalidate(); const id = ++requestId.current, captured = { ...draftScope }; setBusy("payoff");
    try {
      const out = await fetchStrategyPayoff(submitted);
      const returned = readStrategyLegs(out?.legs, expiry);
      if (!sameStrategyLegs(submitted, returned) || !Array.isArray(out.payoff_at_expiry) || out.payoff_at_expiry.some(row => !row || !isFiniteValue(row.spot) || !isFiniteValue(row.pnl))) throw new Error("Unreadable payoff");
      if (id !== requestId.current || currentScope.current !== scopeKey(captured)) return;
      setResult({ data: out, scope: captured, inputs: inputKey });
    } catch { if (id === requestId.current && currentScope.current === scopeKey(captured)) setError("Could not calculate a usable payoff. No previous result is shown. Your draft is kept; retry manually."); }
    finally { if (id === requestId.current) setBusy(null); }
  }
  const updateLeg = (index: number, patch: Partial<DraftLeg>) => edit(legs.map((row, i) => i === index ? { ...row, ...patch } : row));
  return <main aria-label="F&O Strategy workspace" className="min-w-0 space-y-4 text-sm [overflow-wrap:anywhere]">
    <header className="space-y-2"><h1 className="text-xl font-semibold text-terminal-accent">Strategy Builder</h1><p className="text-terminal-muted">Review option legs, then calculate a hypothetical expiration payoff. No orders are placed.</p></header>
    {!enabled && <p role="status">Strategy calculations wait for a listed expiry. Your existing draft is kept.</p>}
    <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Presets and queued option-chain legs</summary><div className="mt-3 space-y-4">
      <section aria-label="Strategy presets" className="space-y-3"><h2 className="text-base">Replace draft from a preset</h2><p className="text-terminal-muted">Loading replaces the current draft. Review returned premiums and lot sizes before calculating.</p>{presets.isPending ? <p role="status">Loading strategy presets…</p> : presets.isError ? <p role="alert">Preset list is unavailable. Refresh to retry; your draft is kept.</p> : !presetNames.length ? <p>No strategy presets returned.</p> : <><label className="block min-w-0 space-y-1"><span className="block text-terminal-muted">Strategy preset</span><select className={`${fnoControl} w-full`} value={chosenPreset} onChange={e => { invalidate(); setPreset(e.target.value); }}>{presetNames.map(name => <option key={name} value={name}>{presetLabel(name)}</option>)}</select></label><p className="text-terminal-muted">Selected preset: {presetLabel(chosenPreset)}</p></>}<div className="flex flex-wrap gap-3"><button className={fnoControl} disabled={!enabled || !chosenPreset || Boolean(busy)} onClick={() => void loadPreset()}>{busy === "preset" ? "Loading preset…" : "Replace draft with preset"}</button><FnoRefresh title="presets" pending={presets.isFetching} disabled={false} onClick={() => void presets.refetch()} /></div></section>
      <section aria-label="Queued option legs" className="space-y-3"><h2 className="text-base">Queued option-chain legs</h2><p className="text-terminal-muted">Legacy queued legs have no symbol, expiry or market identity. Verify each leg against the current scope before importing. New legs use the editable legacy default of 50 units per lot.</p><div className="flex flex-wrap gap-3"><button className={fnoControl} onClick={() => { readQueue(); setReviewQueue(v => !v); }} aria-expanded={reviewQueue}>{reviewQueue ? "Close queued leg review" : "Review queued legs"}</button><button className={fnoControl} onClick={readQueue}>Check browser queue</button></div>{reviewQueue && (queued?.error ? <p role="alert">Queued legs are unreadable or browser storage is unavailable. Stored data is unchanged.</p> : !queued?.items.length ? <p>No queued legs to import.</p> : <><ul className="space-y-2">{queued.items.map((row, i) => <li key={i}>{row.side === "CE" ? "Call" : "Put"} · strike {fnoNumber(row.strike)} · premium {fnoNumber(row.ltp)} · original scope unknown</li>)}</ul><button className={fnoControl} disabled={!enabled || !matches || Boolean(busy)} onClick={importQueue}>Import reviewed legs into {symbol} · {expiry || "No expiry"}</button></>)}</section>
    </div></details>
    <FnoPanel title="Option legs"><p className="text-terminal-muted">Draft: {draftScope ? `${draftScope.symbol} · ${draftScope.expiry} · ${draftScope.units}` : `${symbol} · ${expiry || "No expiry"}`}. Premium is per asset unit. Lots × units per lot determines model quantity.</p>
      {!matches && <div role="status" className="space-y-3"><p>Workspace scope differs from this draft. Calculations are withheld; switching back restores this draft.</p><button className={fnoControl} disabled={!enabled || Boolean(busy)} onClick={() => { invalidate(); setLegs([]); setDraftScope(null); }}>Clear draft to use {symbol} · {expiry || "No expiry"}</button></div>}
      {!legs.length && <p>No legs yet. Add a leg, load a preset or review queued legs.</p>}
      <div className="grid min-w-0 gap-4 xl:grid-cols-2">{legs.map((leg, index) => <fieldset key={index} className="min-w-0 space-y-3 rounded border border-terminal-border p-3"><legend className="px-1 text-base">Leg {index + 1} · {leg.type === "CE" ? "Call" : "Put"} · {leg.action}</legend><div className="grid min-w-0 grid-cols-2 gap-3">
        <label className="min-w-0 space-y-1"><span className="block text-terminal-muted">Option type</span><select className={`${fnoControl} w-full`} value={leg.type} onChange={e => updateLeg(index, { type: e.target.value as DraftLeg["type"] })}><option value="CE">Call · CE</option><option value="PE">Put · PE</option></select></label>
        <label className="min-w-0 space-y-1"><span className="block text-terminal-muted">Action</span><select className={`${fnoControl} w-full`} value={leg.action} onChange={e => updateLeg(index, { action: e.target.value as DraftLeg["action"] })}><option value="buy">Buy</option><option value="sell">Sell</option></select></label>
        {([ ["strike", "Strike · native units"], ["premium", "Premium per unit"], ["lots", "Lots · whole number"], ["lot_size", "Units per lot · verify"] ] as const).map(([field, label]) => <label key={field} className="min-w-0 space-y-1"><span className="block text-terminal-muted">{label}</span><input className={`${fnoControl} w-full`} type="number" step={field === "lots" || field === "lot_size" ? "1" : "any"} value={leg[field]} onChange={e => updateLeg(index, { [field]: e.target.value })} /></label>)}
      </div><p className="text-terminal-muted">Expiry: {leg.expiry || "Not supplied"}. Strike/type edits do not refresh premium; verify your input.</p><button className={`${fnoControl} text-terminal-neg`} onClick={() => edit(legs.filter((_, i) => i !== index))}>Remove leg {index + 1}</button></fieldset>)}</div>
      <div className="flex flex-wrap gap-3"><button className={fnoControl} disabled={!enabled || !matches || Boolean(busy)} onClick={addLeg}>Add leg</button><button className={`${fnoControl} text-terminal-accent`} disabled={!enabled || !matches || !submitted || Boolean(busy)} onClick={() => void calculate()}>{busy === "payoff" ? "Calculating payoff…" : "Calculate payoff"}</button></div>
      {legs.length > 0 && !submitted && matches && <p role="status">Complete every leg: positive strike, nonnegative premium, positive whole lots and units per lot, and the selected expiry. Blank values are not zero.</p>}
      <p className="text-terminal-muted">Legacy manual/queued default: 50 units per lot. It is not a verified contract multiplier.</p>
    </FnoPanel>
    {error && <p role="alert" className="rounded border border-terminal-neg p-3 text-terminal-neg">{error}</p>}
    <section aria-label="Strategy payoff result" aria-live="polite" className="min-w-0">{busy === "payoff" ? <p role="status">Calculating the submitted draft…</p> : visibleResult ? <PayoffResult result={visibleResult.data} scope={visibleResult.scope} /> : <p className="text-terminal-muted">No current payoff result. Calculate after reviewing the draft; edits and scope changes clear the displayed result.</p>}</section>
    <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Chain inputs and calculation coverage</summary><div className="mt-3 space-y-3"><FnoRefresh title="strategy chain" pending={chainQuery.isFetching} disabled={!enabled} onClick={() => void chainQuery.refetch()} />{chainQuery.isPending && enabled ? <p role="status">Loading strategy chain inputs…</p> : !chain ? <p>Chain inputs are unavailable or do not match this scope. Enter and verify manual strikes/premiums; no replacement quotes are invented.</p> : <><p>Returned chain: {chain.symbol} · {chain.expiry_date} · {priceUnit(chain.market)} · {chain.timestamp || "Timestamp not supplied"}. {strikes.length} readable strikes.</p>{chain.degraded?.source === "stale_cache" && <p role="status">Stale cached chain · verify premiums before calculating.</p>}</>}<p className="leading-6 text-terminal-muted">Payoffs are service calculations at expiration, without fees, taxes or execution guarantees. Backend extrema and breakevens use a sampled spot grid; they are not certified risk limits. The service treats all legs at one hypothetical expiry and does not model calendar spreads. Presets retain a fixed 50-unit lot assumption and may normalize unavailable premiums to zero. Verify native units and contract sizes independently. Provider, multiplier and payoff-model repair remain separate work.</p></div></details>
  </main>;
}
function PayoffResult({ result, scope }: { result: StrategyPayoffResponse; scope: Scope }) {
  const bound = (value: unknown) => value === "unlimited" ? "Unlimited · service label" : fnoNumber(value);
  const rows = result.payoff_at_expiry;
  return <FnoPanel title="Captured expiration payoff"><p className="text-terminal-muted">{scope.symbol} · {scope.expiry} · draft quote units: {scope.units}. Chain timestamp when draft began: {scope.timestamp}.</p><p className="text-terminal-muted">Service strategy name: {typeof result.strategy_name === "string" && result.strategy_name.trim() ? result.strategy_name : "Not supplied"}</p>
    <dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-3">{[["Net premium · credit positive", fnoNumber(result.net_premium)], ["Service profit bound · sampled", bound(result.max_profit)], ["Service loss bound · sampled", bound(result.max_loss)], ["Service reward/risk ratio", fnoNumber(result.risk_reward_ratio)], ["Breakeven spots · sampled", Array.isArray(result.breakeven_points) ? result.breakeven_points.length ? result.breakeven_points.map(fnoNumber).join(", ") : "No crossings returned" : "Not supplied"]].map(([label, value]) => <div key={label} className="min-w-0 rounded border border-terminal-border p-3"><dt className="text-terminal-muted">{label}</dt><dd className="mt-2 text-base tabular-nums">{value}</dd></div>)}</dl>
    {rows.length ? <div aria-label="Expiration payoff plot" className="h-72 min-w-0"><ResponsiveContainer width="100%" height="100%"><LineChart data={rows}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#2a2f3a" /><XAxis type="number" domain={["dataMin", "dataMax"]} dataKey="spot" tick={{ fill: "#aab4c2", fontSize: 12 }} /><YAxis tick={{ fill: "#aab4c2", fontSize: 12 }} /><Tooltip formatter={(value: unknown) => fnoNumber(value)} contentStyle={{ background: "#0c0f14", borderColor: "#657186" }} /><ReferenceLine y={0} stroke="#8e98a8" /><Line isAnimationActive={false} type="linear" dataKey="pnl" name="Model payoff" stroke="#ff9f1a" dot={false} /></LineChart></ResponsiveContainer></div> : <p>No payoff samples returned. No curve is drawn.</p>}
    <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Exact payoff samples and submitted legs</summary><div className="mt-3 space-y-3"><div role="region" aria-label="Exact strategy payoff samples" tabIndex={0} className="max-h-80 overflow-auto"><table className={fnoTable}><thead><tr><th scope="col">Underlying spot · native</th><th scope="col">Model payoff · draft units</th></tr></thead><tbody>{rows.map((row, i) => <tr key={i}><th scope="row">{fnoNumber(row.spot)}</th><td>{fnoNumber(row.pnl)}</td></tr>)}</tbody></table></div><ul className="space-y-2">{result.legs.map((leg, i) => <li key={i}>Leg {i + 1}: {leg.action} {leg.type} · strike {fnoNumber(leg.strike)} · premium {fnoNumber(leg.premium)} · {fnoNumber(leg.lots)} lots × {fnoNumber(leg.lot_size)} units · {leg.expiry}</li>)}</ul></div></details>
  </FnoPanel>;
}
