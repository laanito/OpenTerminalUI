import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { FuturesPanel } from "../../components/market/FuturesPanel";
import { ActiveIndicatorsPanel } from "../../components/analysis/ActiveIndicatorsPanel";
import { TerminalModal } from "../../components/terminal/TerminalModal";
import { useStockHistory } from "../../hooks/useStocks";
import { ChartEngine } from "../../shared/chart/ChartEngine";
import { SharedChartToolbar } from "../../shared/chart/ChartToolbar";
import { IndicatorPanel } from "../../shared/chart/IndicatorPanel";
import { chartPointsToBars } from "../../shared/chart/chartUtils";
import type { ChartEngineProps, ChartKind, ChartTimeframe, IndicatorConfig } from "../../shared/chart/types";
import { useSettingsStore } from "../../store/settingsStore";
import { useFnoContext } from "../FnoLayout";
import { fetchChainSummary } from "../api/fnoApi";
import { fnoControl, fnoNumber, isFiniteValue, priceUnit } from "../components/FnoUI";
import { FnoPanel, FnoReadState, FnoRefresh, fnoScopeMatches } from "../components/FnoReadUI";

const TF_TO_INTERVAL_RANGE: Record<ChartTimeframe, { interval: string; range: string }> = {
  "1m": { interval: "1m", range: "5d" },
  "2m": { interval: "1m", range: "5d" },
  "5m": { interval: "5m", range: "1mo" },
  "15m": { interval: "15m", range: "1mo" },
  "30m": { interval: "1m", range: "1mo" },
  "1h": { interval: "1h", range: "3mo" },
  "4h": { interval: "1h", range: "6mo" },
  "1D": { interval: "1d", range: "1y" },
  "1W": { interval: "1wk", range: "5y" },
  "1M": { interval: "1mo", range: "max" },
};

// Key the price workspace by symbol and routing market so hover/indicator state
// cannot be presented as belonging to a newly selected underlying.
export function FuturesPage() {
  const { symbol, expiry, expiryStatus } = useFnoContext();
  const market = useSettingsStore(s => s.selectedMarket);
  const [showContracts, setShowContracts] = useState(false);
  const enabled = Boolean(expiry) && (!expiryStatus || expiryStatus === "ready");
  const summary = useQuery({ queryKey: ["fno-summary-futures", symbol, expiry], queryFn: () => fetchChainSummary(symbol, expiry), enabled, staleTime: 30_000, refetchInterval: 60_000, retry: false });
  const matches = fnoScopeMatches(summary.data, symbol, expiry);
  const data = enabled && !summary.isError && matches ? summary.data : undefined;
  const levels = (value: unknown) => Array.isArray(value) ? value.length ? value.map(fnoNumber).join(", ") : "No levels returned" : "Not supplied";
  return <main aria-label="F&O Futures workspace" className="min-w-0 space-y-4 text-sm [overflow-wrap:anywhere]">
    <header><h1 className="text-xl font-semibold text-terminal-accent">Futures research</h1></header>
    <UnderlyingHistory key={`${symbol}:${market}`} symbol={symbol} market={market} />
    <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Option-chain markers · {symbol} · {expiry || "No listed expiry"}</summary><div className="mt-3 space-y-3">
      <p className="text-terminal-muted">These are option-chain service calculations, not futures prices or forecasts. Strike values use {priceUnit(data?.market)}; no currency conversion.</p>
      <FnoRefresh title="option markers" pending={summary.isFetching} disabled={!enabled} onClick={() => void summary.refetch()} />
      <FnoReadState enabled={enabled} pending={summary.isPending} error={summary.isError} matches={matches} name="Option markers">{data && <dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-3">{[["ATM strike", fnoNumber(data.atm_strike)], ["Put/call open-interest ratio", fnoNumber(data.pcr?.pcr_oi)], ["Max-pain strike", fnoNumber(data.max_pain)], ["Support strikes", levels(data.support_resistance?.support)], ["Resistance strikes", levels(data.support_resistance?.resistance)]].map(([label, value]) => <div key={label} className="min-w-0 rounded border border-terminal-border p-3"><dt className="text-terminal-muted">{label}</dt><dd className="mt-2 tabular-nums">{value}</dd></div>)}</dl>}</FnoReadState>
    </div></details>
    <section aria-label="Independent NFO contract lookup" className="min-w-0 space-y-3"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Independent NFO contract lookup</h2><button className={fnoControl} aria-expanded={showContracts} aria-controls="futures-contract-lookup" onClick={() => setShowContracts(v => !v)}>{showContracts ? "Close contract lookup" : "Open contract lookup"}</button></div><p className="text-terminal-muted">Legacy India/NFO source with its own underlying search. Workspace symbol and expiry do not filter it; US/EU futures coverage is not established.</p><div id="futures-contract-lookup">{showContracts && <FuturesPanel />}</div></section>
    <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Futures coverage and interpretation</summary><p className="mt-3 leading-6 text-terminal-muted">The chart uses the existing underlying-history service and its routing market; workspace expiry is not sent to that service. Historical bars refresh independently of NFO contract quotes. No contract-history source is connected here. Option markers do not supply observation-time/degraded provenance, and upstream missing values can appear as zeros. NFO lookup provenance and provider/model coverage require separate verification.</p></details>
  </main>;
}
function UnderlyingHistory({ symbol, market }: { symbol: string; market: string }) {
  const [timeframe, setTimeframe] = useState<ChartTimeframe>("1D");
  const [chartType, setChartType] = useState<ChartKind>("candle");
  const [showIndicators, setShowIndicators] = useState(false);
  const [showVolume, setShowVolume] = useState(true);
  const [extended, setExtended] = useState(false);
  const [activeIndicators, setActiveIndicators] = useState<IndicatorConfig[]>([]);
  const [hover, setHover] = useState<{ timeframe: ChartTimeframe; value: Parameters<NonNullable<ChartEngineProps["onCrosshairOHLC"]>>[0] } | null>(null);
  const config = TF_TO_INTERVAL_RANGE[timeframe];
  const history = useStockHistory(symbol, config.range, config.interval, extended);
  const valid = !history.isError && history.data?.ticker === symbol && Array.isArray(history.data.data);
  const points = useMemo(() => valid ? history.data!.data.filter(p => p && [p.t, p.o, p.h, p.l, p.c].every(isFiniteValue)) : [], [valid, history.data]);
  const bars = useMemo(() => chartPointsToBars(points), [points]);
  const latestPoint = points[points.length - 1];
  const latest = latestPoint ? { open: latestPoint.o, high: latestPoint.h, low: latestPoint.l, close: latestPoint.c, volume: latestPoint.v } : undefined;
  const observedTime = hover?.timeframe === timeframe && hover.value && latest ? hover.value.time : latestPoint?.t;
  const observedDate = isFiniteValue(observedTime) ? new Date(observedTime * 1000) : null;
  const observedLabel = observedDate && Number.isFinite(observedDate.getTime()) ? observedDate.toISOString() : "Time not supplied";
  const candle = hover?.timeframe === timeframe && hover.value && latest && !history.isError ? hover.value : latest;
  return <><div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(260px,320px)]">
    <section aria-label={`Underlying history · ${symbol}`} className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Underlying history · {symbol}</h2><FnoRefresh title="underlying history" pending={history.isFetching} disabled={false} onClick={() => void history.refetch()} /></div><p className="text-terminal-muted">{market} routing · {config.range} request · {config.interval} source interval · {history.data?.currency || "currency not supplied"}. Workspace expiry does not select a contract.</p>
      <div className="[&_button]:min-h-10 [&_button]:text-sm [&_select]:min-h-10 [&_select]:max-w-full [&_select]:text-sm [&_input]:text-sm [&_span]:text-sm"><SharedChartToolbar symbol={symbol} ltp={null} changePct={null} ohlc={null} showMarketData={false} showCandleValues={false} timeframe={timeframe} onTimeframeChange={value => { setHover(null); setTimeframe(value); }} chartType={chartType} onChartTypeChange={setChartType} extended={extended} onExtendedChange={value => { setHover(null); setExtended(value); }} showIndicators={showIndicators} onToggleIndicators={() => setShowIndicators(v => !v)} /></div>
      {history.isPending ? <p role="status">Loading underlying history…</p> : history.isError || !valid ? <p role="alert" className="text-terminal-neg">Underlying history is unavailable or unreadable. Refresh to retry; no previous chart is shown.</p> : !points.length ? <p role="status">No usable underlying candles returned for this request.</p> : <div aria-label="Underlying price chart" className="h-[440px] min-w-0"><ChartEngine key={timeframe} symbol={symbol} timeframe={timeframe} historicalData={bars} chartType={chartType} showVolume={showVolume} enableRealtime={false} market={market} activeIndicators={activeIndicators} onCrosshairOHLC={value => setHover({ timeframe, value })} height={440} /></div>}
    </section>
    <aside aria-label="Underlying observations" className="min-w-0 space-y-4"><FnoPanel title="Historical candle"><p className="text-terminal-muted">{hover?.timeframe === timeframe && hover.value && latest ? "Inspected candle" : "Latest returned candle"} · {history.data?.currency || "native units"}. No live-futures claim.</p><p className="text-terminal-muted">{observedLabel}</p><dl className="grid grid-cols-2 gap-3">{[["Open", candle?.open], ["High", candle?.high], ["Low", candle?.low], ["Close", candle?.close], ["Volume · returned", candle?.volume]].map(([label, value]) => <div className="min-w-0" key={String(label)}><dt className="text-terminal-muted">{label}</dt><dd className="mt-1 tabular-nums">{fnoNumber(value)}</dd></div>)}</dl><button className={`${fnoControl} w-full text-left`} aria-pressed={showVolume} onClick={() => setShowVolume(v => !v)}>Volume overlay · {showVolume ? "shown" : "hidden"}</button></FnoPanel><ActiveIndicatorsPanel indicators={activeIndicators} onChange={setActiveIndicators} onManage={() => setShowIndicators(true)} /></aside>
  </div>{showIndicators && <TerminalModal open placement="right" size="lg" title="Manage indicators" subtitle={`${symbol} · underlying history studies`} onClose={() => setShowIndicators(false)}><IndicatorPanel symbol={symbol} activeIndicators={activeIndicators} onChange={setActiveIndicators} templateScope="fno" initialCategory={activeIndicators.length ? "active" : "all"} layout="manager" /></TerminalModal>}</>;
}
