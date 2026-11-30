import { useEffect, useMemo, useState } from "react";
import { NavLink, Outlet, useLocation, useOutletContext, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";

import { ErrorBoundary } from "../components/common/ErrorBoundary";
import { TerminalShell } from "../components/layout/TerminalShell";
import { useSettingsStore } from "../store/settingsStore";
import { fetchExpiries } from "./api/fnoApi";
import type { FnoContextValue } from "./types/fno";
import { DEFAULT_FNO_SYMBOLS } from "./types/fno";
import { fnoControl } from "./components/FnoUI";

const LINKS = [
  { to: "/fno", label: "Option Chain", key: "F1" },
  { to: "/fno/greeks", label: "Greeks", key: "F2" },
  { to: "/fno/futures", label: "Futures", key: "F3" },
  { to: "/fno/oi", label: "OI Analysis", key: "F4" },
  { to: "/fno/strategy", label: "Strategy", key: "F5" },
  { to: "/fno/pcr", label: "PCR", key: "F6" },
  { to: "/fno/flow", label: "Flow", key: "F7" },
  { to: "/fno/expiry", label: "Expiry", key: "F8" },
  { to: "/fno/heatmap", label: "Heatmap", key: "" },
  { to: "/fno/about", label: "About", key: "F9" },
] as const;

const POPULAR_FNO_INDICES = ["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50"] as const;
const FNO_SYMBOL_KEY = "fno:selectedSymbol";
function routeSymbol(raw: string) {
  const value = raw.trim().toUpperCase();
  if (!value) return "";
  return (DEFAULT_FNO_SYMBOLS as readonly string[]).includes(value) || /^[A-Z0-9_-]{2,20}$/.test(value) ? value : "NIFTY";
}

function FnoRightRail({ symbol, expiry, market }: { symbol: string; expiry: string; market: "NSE" | "US" }) {
  return <aside aria-label="F&O routing context" className="hidden h-full w-72 shrink-0 space-y-4 overflow-auto border-l border-terminal-border bg-terminal-panel p-4 text-sm [overflow-wrap:anywhere] xl:block"><h2 className="text-base">F&O routing context</h2><dl className="space-y-3"><div><dt className="text-terminal-muted">Symbol</dt><dd>{symbol}</dd></div><div><dt className="text-terminal-muted">Selected expiry</dt><dd>{expiry || "Not selected"}</dd></div><div><dt className="text-terminal-muted">Routing market</dt><dd>{market}</dd></div></dl><p className="leading-6 text-terminal-muted">Routing context does not establish provider coverage. Inspect the returned contract and timestamp in each module.</p><NavLink className="block min-h-11 rounded border border-terminal-border p-3" to={`/equity/stocks?ticker=${encodeURIComponent(symbol)}`}>Open underlying in Equity</NavLink></aside>;
}

export function useFnoContext(): FnoContextValue {
  return useOutletContext<FnoContextValue>();
}

export function FnoLayout() {
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const incoming = routeSymbol(searchParams.get("symbol") || searchParams.get("ticker") || "");
  const [symbol, setSymbol] = useState<string>(() => {
    if (incoming) return incoming;
    try {
      const raw = localStorage.getItem(FNO_SYMBOL_KEY);
      const value = (raw || "NIFTY").trim().toUpperCase();
      return value || "NIFTY";
    } catch {
      return "NIFTY";
    }
  });
  const [expiryChoice, setExpiryChoice] = useState({ symbol: "", value: "" });
  const [market, setMarket] = useState<"NSE" | "US">("NSE");
  const symbolUniverse = useMemo(() => new Set((DEFAULT_FNO_SYMBOLS as readonly string[]).map((s) => s.toUpperCase())), []);
  const setSelectedCountry = useSettingsStore((s) => s.setSelectedCountry);

  useEffect(() => {
    if (symbol.endsWith(".NS") || symbolUniverse.has(symbol)) {
      setMarket("NSE");
      setSelectedCountry("IN");
    } else if (/^[A-Z]{1,5}$/.test(symbol)) {
      setMarket("US");
      setSelectedCountry("US");
    }
  }, [symbol, symbolUniverse, setSelectedCountry]);

  useEffect(() => {
    try {
      localStorage.setItem(FNO_SYMBOL_KEY, symbol.toUpperCase());
    } catch {
      // ignore local storage failures
    }
  }, [symbol]);

  useEffect(() => { if (incoming) setSymbol(incoming); }, [incoming]);

  const expiryQuery = useQuery({
    queryKey: ["fno-expiries", symbol],
    queryFn: () => fetchExpiries(symbol),
    staleTime: 60_000,
    refetchInterval: 60_000,
    retry: false,
  });

  const expiries = useMemo(() => expiryQuery.isError ? [] : [...new Set((expiryQuery.data ?? []).filter(item => typeof item === "string" && item.trim()))], [expiryQuery.data, expiryQuery.isError]);
  const expiry = expiryChoice.symbol === symbol && expiries.includes(expiryChoice.value) ? expiryChoice.value : expiries[0] || "";
  const setExpiry = (value: string) => setExpiryChoice({ symbol, value });
  const expiryStatus = expiryQuery.isError ? "failed" : expiryQuery.isPending ? "pending" : expiries.length ? "ready" : "empty";
  const ctx: FnoContextValue = { symbol, setSymbol, expiry, setExpiry, expiries, expiryStatus };

  const scopeFields = <div className="grid min-w-0 items-start gap-3 grid-cols-2 xl:grid-cols-4">
            <label className="min-w-0 space-y-1"><span className="block text-terminal-muted">F&O symbol</span><select className={`${fnoControl} w-full`} value={symbol} onChange={e => setSymbol(e.target.value.toUpperCase())}>{[...new Set([...(DEFAULT_FNO_SYMBOLS as readonly string[]), symbol])].map(item => <option key={item} value={item}>{item}</option>)}</select></label>
            <label className="min-w-0 space-y-1"><span className="block text-terminal-muted">F&O expiry</span><select className={`${fnoControl} w-full`} value={expiry} disabled={!expiries.length} onChange={e => setExpiry(e.target.value)}>{expiries.map(item => <option key={item} value={item}>{item}</option>)}{!expiries.length && <option value="">{expiryStatus === "pending" ? "Loading expiries…" : expiryStatus === "failed" ? "Expiries unavailable" : "No expiry dates returned"}</option>}</select></label>
            <div><p className="mb-1 text-terminal-muted">Expiry retrieval</p><button className={`${fnoControl} w-full text-left`} disabled={expiryQuery.isFetching} onClick={() => void expiryQuery.refetch()}>{expiryQuery.isFetching ? "Checking expiries…" : "Refresh expiries"}</button></div>
            <div><p className="mb-1 text-terminal-muted">Routing market</p><p className="py-3">{market} · provider coverage varies</p></div>
          </div>;
  const modules = <nav aria-label="F&O modules" className="flex flex-wrap gap-2">{LINKS.map(link => <NavLink key={link.to} to={`${link.to}?symbol=${encodeURIComponent(symbol)}`} end={link.to === "/fno"} className={({ isActive }) => `${fnoControl} inline-flex items-center ${isActive ? "border-terminal-accent text-terminal-accent" : "text-terminal-muted"}`}>{link.label}</NavLink>)}</nav>;
  const currentModule = LINKS.find(link => link.to === location.pathname)?.label || "Option Chain";
  return (
    <TerminalShell
      contentClassName="pb-16 md:pb-0"
      showInstallPrompt
      showMobileBottomNav
      workspacePresetStorageKey="ot:shell:fno:preset"
      rightRailStorageKey="ot:shell:fno:right-rail"
      rightRailContent={<FnoRightRail symbol={symbol} expiry={expiry} market={market} />}
      statusBarTickerOverride={symbol}
    >
      <section aria-label="F&O workspace scope" className="min-w-0 space-y-3 border-b border-terminal-border bg-terminal-panel p-3 text-sm [overflow-wrap:anywhere]">
        <div className="hidden sm:block">{modules}</div>
        <details className="rounded border border-terminal-border p-3 sm:hidden"><summary className="cursor-pointer">F&O modules · {currentModule}</summary><div className="mt-3">{modules}</div></details>
        {!location.pathname.endsWith("/about") && <>
          <div className="hidden sm:block">{scopeFields}</div>
          <details className="rounded border border-terminal-border p-3 sm:hidden"><summary className="cursor-pointer">Contract scope · {symbol} · {expiry || "No expiry"}</summary><div className="mt-3">{scopeFields}</div></details>
          {expiryStatus === "failed" && <p role="alert" className="text-terminal-neg">Could not load expiry dates for {symbol}. Refresh expiries to retry; previous selections are not used.</p>}
          {expiryStatus === "empty" && <p role="status" className="text-terminal-muted">No expiry dates returned for {symbol}. No option-chain values are inferred.</p>}
          <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">NSE index shortcuts</summary><div className="mt-3 flex flex-wrap gap-2">{POPULAR_FNO_INDICES.map(index => <button key={index} className={fnoControl} aria-pressed={symbol === index} onClick={() => setSymbol(index)}>{index}</button>)}</div></details>
        </>}
      </section>

      <div className="min-h-0 min-w-0 flex-1 overflow-auto p-3">
        <ErrorBoundary>
          <Outlet context={ctx} />
        </ErrorBoundary>
      </div>
    </TerminalShell>
  );
}
