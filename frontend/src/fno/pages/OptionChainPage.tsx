import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fetchChainSummary, fetchOptionChain } from "../api/fnoApi";
import { OptionChainTable } from "../components/OptionChainTable";
import { StrikeSummaryBar } from "../components/StrikeSummaryBar";
import { fnoControl, fnoNumber, isFiniteValue } from "../components/FnoUI";
import { useFnoContext } from "../FnoLayout";
import type { StrikeData } from "../types/fno";

export function OptionChainPage() {
  const { symbol, expiry, expiryStatus } = useFnoContext();
  const [rangeFilter, setRangeFilter] = useState<10 | 15 | 20 | 0>(20);
  const backendRange = rangeFilter === 0 ? 100 : rangeFilter;
  const enabled = Boolean(expiry) && (!expiryStatus || expiryStatus === "ready");
  const chainQuery = useQuery({ queryKey: ["fno-chain", symbol, expiry, backendRange], queryFn: () => fetchOptionChain(symbol, expiry, backendRange), enabled, staleTime: 30_000, refetchInterval: 60_000, retry: false });
  const summaryQuery = useQuery({ queryKey: ["fno-summary", symbol, expiry], queryFn: () => fetchChainSummary(symbol, expiry), enabled, staleTime: 30_000, refetchInterval: 60_000, retry: false });
  const candidate = chainQuery.data;
  const chainMatches = candidate && candidate.symbol === symbol && candidate.expiry_date === expiry && Array.isArray(candidate.strikes);
  const blocked = candidate?.degraded && candidate.degraded.source !== "stale_cache";
  const chain = enabled && !chainQuery.isError && chainMatches && !blocked ? candidate : undefined;
  const summaryCandidate = summaryQuery.data;
  const summaryMatches = summaryCandidate?.symbol === symbol && summaryCandidate?.expiry_date === expiry && (!chain?.market || !summaryCandidate?.market || chain.market === summaryCandidate.market);
  const summary = !summaryQuery.isError && summaryMatches ? summaryCandidate : undefined;
  const rows = useMemo(() => {
    const list = (chain?.strikes ?? []).filter((row): row is StrikeData => Boolean(row && typeof row === "object" && isFiniteValue(row.strike_price)));
    if (!list.length || rangeFilter === 0) return list;
    const idx = list.findIndex(row => row.strike_price === chain?.atm_strike);
    // Without a returned ATM match, do not silently center the slice on row zero.
    if (idx < 0) return list;
    return list.slice(Math.max(0, idx - rangeFilter), Math.min(list.length, idx + rangeFilter + 1));
  }, [chain, rangeFilter]);
  const chartData = rows.map(row => ({ strike: row.strike_price, calls: isFiniteValue(row.ce?.oi) ? row.ce.oi : null, puts: isFiniteValue(row.pe?.oi) ? row.pe.oi : null }));
  const refreshing = chainQuery.isFetching || summaryQuery.isFetching;
  return <main aria-label="Option chain workspace" className="min-w-0 space-y-4 text-sm [overflow-wrap:anywhere]">
    <header className="flex min-w-0 flex-wrap items-end justify-between gap-3"><div className="min-w-0 space-y-2"><h1 className="text-xl font-semibold text-terminal-accent">Option Chain</h1><p className="max-w-5xl leading-6 text-terminal-muted">Calls and puts for one symbol and expiry. Returned values may be delayed.</p></div>
    <section aria-label="Chain display controls" className="flex min-w-0 flex-wrap items-end gap-3 rounded border border-terminal-border bg-terminal-panel p-3"><label className="min-w-0 space-y-1"><span className="block text-terminal-muted">Strike range around ATM</span><select className={`${fnoControl} max-w-full`} value={rangeFilter} onChange={event => setRangeFilter(Number(event.target.value) as typeof rangeFilter)}>{[10, 15, 20, 0].map(value => <option key={value} value={value}>{value ? `${value} strikes each side` : "Up to 100 strikes each side"}</option>)}</select></label><button className={fnoControl} disabled={!enabled || refreshing} onClick={() => { void chainQuery.refetch(); void summaryQuery.refetch(); }}>{refreshing && enabled ? "Refreshing chain…" : "Refresh chain and summary"}</button></section></header>
    {!enabled ? <p role="status" className="rounded border border-terminal-border p-3 text-terminal-muted">{expiryStatus === "failed" ? "Option chain waits for expiry retrieval to recover." : expiryStatus === "empty" ? "No listed expiry is available for this symbol." : "Waiting for a listed expiry…"}</p> : chainQuery.isPending ? <p role="status">Loading option chain for {symbol} · {expiry}…</p> : chainQuery.isError ? <p role="alert" className="rounded border border-terminal-neg p-3 text-terminal-neg">Could not load the option chain. Refresh to retry; no previous chain is shown.</p> : !chainMatches ? <p role="alert" className="text-terminal-neg">Returned chain does not match the requested symbol/expiry, or is unreadable. No chain is shown.</p> : blocked ? <p role="status" className="rounded border border-terminal-border p-3 text-terminal-muted">Option-chain provider data is unavailable for this scope. No substitute values are shown.</p> : chain && <>
      <div className="space-y-2 text-terminal-muted"><p>Returned contract: {chain.symbol} · {chain.expiry_date} · market: {chain.market || "Not supplied"}</p><p>Returned timestamp: {typeof chain.timestamp === "string" && chain.timestamp ? chain.timestamp : "Not supplied"}. Retrieval is not an execution quote.</p>{chain.degraded?.source === "stale_cache" && <p role="status" className="text-terminal-warn">Stale cached chain · inspect the returned timestamp before use.</p>}</div>
      <OptionChainTable key={`${symbol}:${expiry}:${backendRange}`} scopeKey={`${symbol}:${expiry}`} market={chain.market} rows={rows} atmStrike={chain.atm_strike} />
      <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Contract summary and model coverage</summary><div className="mt-3 space-y-3">{summaryQuery.isPending ? <p role="status">Loading separate summary…</p> : !summary ? <p role="alert" className="text-terminal-neg">Contract summary is unavailable or does not match this scope. The chain can still be inspected.</p> : null}<StrikeSummaryBar symbol={symbol} expiry={expiry} spotPrice={chain.spot_price} market={chain.market} summary={summary} /><p className="leading-6 text-terminal-muted">ATM identifies the returned at-the-money strike. Open interest, IV rank/percentile, max pain and Greek models require independent provider/model verification. Missing fields are not inferred as zero.</p></div></details>
      <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Open-interest distribution and exact observations</summary><section aria-label="Chain open-interest distribution" className="mt-3 min-w-0 space-y-3"><h2 className="text-base">Open interest by returned strike</h2>{chartData.some(row => row.calls !== null || row.puts !== null) ? <div className="h-64 min-w-0 w-full"><ResponsiveContainer width="100%" height="100%"><BarChart data={chartData}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#2a2f3a" /><XAxis dataKey="strike" tick={{ fill: "#aab4c2", fontSize: 12 }} /><YAxis tick={{ fill: "#aab4c2", fontSize: 12 }} /><Tooltip contentStyle={{ background: "#0c0f14", borderColor: "#657186", color: "#e2e8f0" }} itemStyle={{ color: "#e2e8f0" }} formatter={(value: unknown) => fnoNumber(value)} /><Legend wrapperStyle={{ fontSize: 14 }} /><Bar dataKey="calls" name="Call open interest" fill="#ff9f1a" /><Bar dataKey="puts" name="Put open interest" fill="#00c176" /></BarChart></ResponsiveContainer></div> : <p>No open-interest values returned for plotting.</p>}<p className="text-terminal-muted">Exact values are in the option chain table above; missing observations produce gaps rather than zero bars.</p></section></details>
    </>}
  </main>;
}
