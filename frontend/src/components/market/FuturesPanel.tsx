import { useMemo, useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchFuturesChain, fetchFuturesUnderlyings } from "../../api/client";
import { useQuotesStore, useQuotesStream } from "../../realtime/useQuotesStream";
import { useSettingsStore } from "../../store/settingsStore";
import { useStockHistory } from "../../hooks/useStocks";
import { ChartEngine } from "../../shared/chart/ChartEngine";
import { chartPointsToBars } from "../../shared/chart/chartUtils";
import { fnoControl, fnoNumber, isFiniteValue } from "../../fno/components/FnoUI";
import { FnoPanel, FnoRefresh, fnoTable } from "../../fno/components/FnoReadUI";

export function FuturesPanel() {
  const { subscribe, unsubscribe, isConnected } = useQuotesStream("NFO");
  const ticks = useQuotesStore(s => s.ticksByToken);
  const [query, setQuery] = useState("");
  const [term, setTerm] = useState("");
  const [searching, setSearching] = useState(false);
  const [underlying, setUnderlying] = useState("");
  useEffect(() => { const timer = setTimeout(() => setTerm(query.trim().toUpperCase()), 250); return () => clearTimeout(timer); }, [query]);
  const searchEnabled = searching && term.length >= 2 && term === query.trim().toUpperCase();
  const search = useQuery({ queryKey: ["futures-underlyings", term], queryFn: () => fetchFuturesUnderlyings(term, 12), enabled: searchEnabled, retry: false });
  const chain = useQuery({ queryKey: ["futures-contract-lookup", underlying], queryFn: () => fetchFuturesChain(underlying), enabled: Boolean(underlying), retry: false });
  const matches = chain.data?.underlying === underlying && Array.isArray(chain.data?.contracts);
  const contracts = useMemo(() => !chain.isError && matches ? chain.data!.contracts : [], [chain.data, chain.isError, matches]);
  const readable = contracts.filter(row => row && typeof row.tradingsymbol === "string" && row.tradingsymbol.trim() && typeof row.exchange === "string");
  const symbols = useMemo(() => [...new Set(contracts.filter(row => row && row.exchange === "NFO" && typeof row.tradingsymbol === "string" && row.tradingsymbol.trim()).map(row => row.tradingsymbol))], [contracts]);
  useEffect(() => { if (!symbols.length) return; subscribe(symbols); return () => unsubscribe(symbols); }, [subscribe, unsubscribe, symbols]);
  const [showHistory, setShowHistory] = useState(false);
  return <FnoPanel title="NFO contract source"><p className="text-terminal-muted">Independent lookup · returned contract prices in INR, without display-currency conversion. Workspace expiry does not filter these rows.</p>
    <p role="status" className="text-terminal-muted">Quote connection: {isConnected ? "connected" : "disconnected"}. Connection alone does not establish fresh contract quotes.</p>
    <label className="block space-y-1"><span className="block text-terminal-muted">Find an NFO underlying</span><input className={`${fnoControl} w-full`} autoComplete="off" placeholder="At least two characters" value={query} onChange={e => { setQuery(e.target.value.toUpperCase()); setSearching(true); }} /></label>
    {searching && query.trim().length < 2 && <p>Enter at least two characters to search.</p>}
    {searchEnabled && (search.isPending ? <p role="status">Searching NFO underlyings…</p> : search.isError ? <div role="alert"><p>Underlying search failed. Edit the query or retry.</p><FnoRefresh title="underlying search" pending={search.isFetching} disabled={false} onClick={() => void search.refetch()} /></div> : search.data?.length ? <ul aria-label="NFO underlying suggestions" className="max-h-64 space-y-2 overflow-auto">{search.data.map(item => <li key={item}><button className={`${fnoControl} w-full text-left`} onClick={() => { setUnderlying(item); setQuery(item); setSearching(false); setShowHistory(false); }}>{item}</button></li>)}</ul> : <p role="status">No NFO underlyings returned for this search.</p>)}
    {!underlying ? <p>Select a returned underlying to inspect its contracts.</p> : <><div className="flex flex-wrap items-center justify-between gap-3"><h3 className="text-base">Contracts for {underlying}</h3><FnoRefresh title="NFO contracts" pending={chain.isFetching} disabled={false} onClick={() => void chain.refetch()} /></div>
      {chain.isPending ? <p role="status">Loading NFO contracts…</p> : chain.isError || !matches ? <p role="alert" className="text-terminal-neg">Contract retrieval failed or returned unreadable scope. Refresh to retry; no previous contracts are shown.</p> : !contracts.length ? <p role="status">No contracts returned for {underlying}.</p> : <>{contracts.length !== readable.length && <p role="alert">Some contracts lack readable identities and are not displayed.</p>}<div role="region" aria-label="NFO contract records" tabIndex={0} className="max-h-[440px] overflow-auto"><table className={fnoTable}><caption className="text-left text-terminal-muted">All readable returned expiries · {underlying}</caption><thead className="sticky top-0 bg-terminal-panel text-terminal-muted"><tr>{["Contract", "Exchange", "Expiry", "Price · INR", "Change · %", "Open interest · returned", "Volume · returned", "Lot size", "Tick size", "Quote observation"].map(label => <th key={label} scope="col">{label}</th>)}</tr></thead><tbody>{readable.map((row, index) => {
        const token = `${row.exchange}:${row.tradingsymbol}`;
        const tick = row.exchange === "NFO" ? ticks[token] : undefined;
        const value = (key: "ltp" | "change_pct" | "oi" | "volume") => isFiniteValue(tick?.[key]) ? tick![key] : row[key];
        return <tr key={`${token}:${row.expiry_date}:${index}`}><th scope="row" className="min-w-48">{row.tradingsymbol}</th><td>{row.exchange}</td><td className="whitespace-nowrap">{row.expiry_date || "Not supplied"}</td><td>{fnoNumber(value("ltp"))}</td><td>{fnoNumber(value("change_pct"))}</td><td>{fnoNumber(value("oi"))}</td><td>{fnoNumber(value("volume"))}</td><td>{fnoNumber(row.lot_size)}</td><td>{fnoNumber(row.tick_size)}</td><td className="min-w-56">{tick ? `Cached stream record · ${tick.ts || "time not supplied"}; missing fields use lookup values` : "Lookup record · time not supplied"}</td></tr>;
      })}</tbody></table></div></>}
      <button className={fnoControl} aria-expanded={showHistory} onClick={() => setShowHistory(v => !v)}>{showHistory ? "Hide lookup underlying history" : "Show lookup underlying history"}</button>
      {showHistory && <LookupHistory key={underlying} underlying={underlying} />}
    </>}
    <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">NFO source coverage</summary><p className="mt-3 leading-6 text-terminal-muted">The legacy contract service uses an India/NFO catalogue and optional broker quotes. Its fallback/availability provenance is incomplete; a returned row or connected socket is not proof of live data. Quote observation text identifies cached stream fields versus lookup values. Lot size and tick size are shown as returned; this view calculates no exposure or orders. US/EU futures require separate provider work.</p></details>
  </FnoPanel>;
}
function LookupHistory({ underlying }: { underlying: string }) {
  const market = useSettingsStore(s => s.selectedMarket);
  const history = useStockHistory(underlying, "3mo", "1d");
  const marketNote = `${market} workspace routing · underlying history, not contract history · expiry is not sent.`;
  const data = !history.isError && history.data?.ticker === underlying && Array.isArray(history.data.data) ? history.data.data : [];
  const bars = useMemo(() => chartPointsToBars(data.filter(row => row && [row.t, row.o, row.h, row.l, row.c].every(isFiniteValue))), [data]);
  return <section aria-label="Lookup underlying history" className="min-w-0 space-y-3"><h3 className="text-base">Underlying history · {underlying}</h3><p className="text-terminal-muted">{marketNote}</p><FnoRefresh title="lookup history" pending={history.isFetching} disabled={false} onClick={() => void history.refetch()} />{history.isPending ? <p role="status">Loading lookup underlying history…</p> : history.isError || history.data?.ticker !== underlying ? <p role="alert">Lookup underlying history is unavailable. No previous chart is shown.</p> : !bars.length ? <p>No usable lookup underlying candles returned.</p> : <div className="h-72 min-w-0"><ChartEngine market={market} symbol={underlying} timeframe="1D" historicalData={bars} activeIndicators={[]} chartType="candle" showVolume enableRealtime={false} height={285} /></div>}</section>;
}
