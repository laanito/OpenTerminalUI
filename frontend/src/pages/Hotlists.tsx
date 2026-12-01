import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/base";
import type { DegradedInfo } from "../api/types";
import { DegradedBanner } from "../components/common/DegradedBanner";
import { DenseTable, type DenseTableColumn } from "../components/terminal/DenseTable";

type HotlistType = "gainers" | "losers" | "most_active" | "52w_high" | "52w_low" | "gap_up" | "gap_down" | "unusual_volume";
type HotlistMarket = "IN" | "US";
type HotlistRow = { rank: number; symbol: string; name: string; price: number | null; change: number | null; change_pct: number | null; volume: number | null; sparkline: number[] | null };
type HotlistResponse = { list_type: string; market: string; items: unknown[]; updated_at?: string; degraded?: DegradedInfo };
const tabs: { id: HotlistType; label: string }[] = [
  { id: "gainers", label: "Gainers" }, { id: "losers", label: "Losers" }, { id: "most_active", label: "Most Active" }, { id: "52w_high", label: "52W High" }, { id: "52w_low", label: "52W Low" }, { id: "gap_up", label: "Gap Up" }, { id: "gap_down", label: "Gap Down" }, { id: "unusual_volume", label: "Unusual Volume" },
];
const control = "min-h-11 min-w-0 rounded border border-terminal-border bg-terminal-bg px-3 py-2 text-sm disabled:opacity-50";
const finite = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);
const numeric = (v: unknown) => finite(v) ? v : null;
const number = (v: unknown) => finite(v) ? v.toLocaleString("en-US", { maximumFractionDigits: 8 }) : "Not supplied";
function text(v: unknown) { return typeof v === "string" && v.trim() ? v : "Not supplied"; }
function timestamp(v: unknown) { const date = typeof v === "string" && v.trim() ? new Date(v) : null; return date && Number.isFinite(date.getTime()) ? date.toISOString() : "Not supplied"; }
function isMarketHours(market: HotlistMarket): boolean {
  const locale = market === "IN" ? "en-IN" : "en-US";
  const tz = market === "IN" ? "Asia/Kolkata" : "America/New_York";
  const parts = new Intl.DateTimeFormat(locale, {
    timeZone: tz,
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(new Date());
  const weekday = parts.find((part) => part.type === "weekday")?.value ?? "";
  if (weekday === "Sat" || weekday === "Sun") return false;
  const hour = Number(parts.find((part) => part.type === "hour")?.value ?? "0");
  const minute = Number(parts.find((part) => part.type === "minute")?.value ?? "0");
  const mins = hour * 60 + minute;
  if (market === "IN") return mins >= 555 && mins <= 930;
  return mins >= 570 && mins <= 960;
}


export function HotlistsPage() {
  const navigate = useNavigate();
  const [market, setMarket] = useState<HotlistMarket>("US");
  const [listType, setListType] = useState<HotlistType>("gainers");
  const [selection, setSelection] = useState<{ row: HotlistRow; snapshot: string; scope: string } | null>(null);
  const selectedRef = useRef<HTMLElement>(null), buttonRef = useRef<HTMLButtonElement | null>(null), gridContainer = useRef<HTMLDivElement>(null);
  const scope = `${market}:${listType}`;
  const query = useQuery({ queryKey: ["hotlists-compatibility", market, listType], queryFn: async () => {
    const { data } = await api.get<HotlistResponse>("/hotlists", { params: { list_type: listType, market, limit: 25 } });
    if (!data || data.market !== market || data.list_type !== listType || !Array.isArray(data.items)) throw new Error("Unreadable hotlist scope");
    const marker = data.degraded;
    if (marker != null && (typeof marker !== "object" || typeof marker.reason !== "string" || typeof marker.source !== "string" || (marker.detail != null && typeof marker.detail !== "string"))) throw new Error("Unreadable hotlist availability");
    return data;
  }, refetchInterval: isMarketHours(market) ? 5_000 : 60_000, retry: false });
  const data = !query.isError ? query.data : undefined;
  const blocked = Boolean(data?.degraded && data.degraded.source !== "stale_cache");
  const rows = useMemo<HotlistRow[]>(() => blocked ? [] : (data?.items ?? []).flatMap((item, index) => {
    if (!item || typeof item !== "object" || !("symbol" in item) || typeof item.symbol !== "string" || !item.symbol.trim()) return [];
    const v = item as Record<string, unknown>;
    // Do not turn unavailable prices, changes, volumes or sparkline gaps into zero.
    const sparkline = Array.isArray(v.sparkline) && v.sparkline.every(finite) ? v.sparkline : null;
    return [{ rank: index + 1, symbol: item.symbol.trim().toUpperCase(), name: text(v.name), price: numeric(v.price), change: numeric(v.change), change_pct: numeric(v.change_pct), volume: numeric(v.volume), sparkline }];
  }), [data, blocked]);
  const snapshot = JSON.stringify(rows);
  const selected = selection && selection.snapshot === snapshot && selection.scope === scope && !blocked ? selection.row : null;
  useEffect(() => { if (selected) selectedRef.current?.focus(); }, [selected]);
  const columns = useMemo<DenseTableColumn<HotlistRow>[]>(() => {
    const numberColumn = (key: "price" | "change" | "change_pct" | "volume", title: string): DenseTableColumn<HotlistRow> => ({ key, title, width: Math.max(title.length * 11 + 80, ...rows.map(row => number(row[key]).length * 9 + 32)), type: "number", align: "right", sortable: true, getValue: row => row[key], render: row => <span className={finite(row[key]) && (key === "change" || key === "change_pct") ? row[key]! < 0 ? "text-terminal-neg" : "text-terminal-pos" : undefined}>{number(row[key])}{key === "change_pct" && finite(row[key]) ? "%" : ""}</span> });
    return [
      { key: "rank", title: "Rank", width: 128, frozen: true, sortable: true, type: "number", align: "right", getValue: row => row.rank },
      { key: "symbol", title: "Symbol", width: 160, frozen: true, sortable: true, type: "text", getValue: row => row.symbol },
      { key: "name", title: "Company", width: Math.max(320, ...rows.map(row => row.name.length * 10 + 48)), type: "text", sortable: true, getValue: row => row.name, render: row => <button className="min-h-11 whitespace-nowrap text-left text-sm text-terminal-accent underline decoration-dotted underline-offset-4" aria-label={`Inspect company ${row.symbol}`} onClick={event => { event.stopPropagation(); buttonRef.current = event.currentTarget; setSelection({ row, snapshot, scope }); }}>{row.name}</button> },
      numberColumn("price", "Price · native"), numberColumn("change", "Change · native"), numberColumn("change_pct", "Change · %"), numberColumn("volume", "Volume · returned"),
      { key: "sparkline", title: "Sparkline", width: 160, type: "sparkline", getValue: row => row.sparkline, render: row => !row.sparkline?.length ? <span>Not supplied</span> : <svg role="img" aria-label={`Returned sparkline for ${row.symbol}; inspect company for exact samples`} width="120" height="32" viewBox="0 0 120 32"><polyline fill="none" stroke="currentColor" strokeWidth="1.5" points={row.sparkline.map((v, i, values) => `${i / Math.max(1, values.length - 1) * 120},${30 - (v - Math.min(...values)) / Math.max(Number.EPSILON, Math.max(...values) - Math.min(...values)) * 28}`).join(" ")} /></svg> },
    ];
  }, [rows, snapshot, scope]);
  const paths = (row: HotlistRow) => [
    ["Open in Market", `/equity/stocks?ticker=${encodeURIComponent(row.symbol)}`],
    ["Load in Chart", `/equity/chart-workstation?ticker=${encodeURIComponent(row.symbol)}&symbol=${encodeURIComponent(row.symbol)}`],
    ["Open Watchlist", `/equity/watchlist?symbol=${encodeURIComponent(row.symbol)}`],
    ["Open Portfolio", `/equity/portfolio?symbol=${encodeURIComponent(row.symbol)}`],
    ["Security details", `/equity/security/${encodeURIComponent(row.symbol)}?tab=overview`],
  ];
  return <main aria-label="Hotlists compatibility workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <header className="space-y-2"><h1 className="text-xl font-semibold text-terminal-accent">Hotlists</h1><p role="status" className="rounded border border-terminal-warn/60 bg-terminal-warn/10 p-3 text-terminal-warn">Compatibility page · hidden from general navigation. No live screener feed is connected; existing bookmarks remain available.</p></header>
    <section aria-label="Hotlist scope" className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3"><h2 className="text-base">Applied scope · {market} · {tabs.find(tab => tab.id === listType)?.label}</h2><nav aria-label="Hotlist categories" className="flex min-w-0 flex-wrap gap-2">{tabs.map(tab => <button key={tab.id} className={`${control} ${listType === tab.id ? "border-terminal-accent text-terminal-accent" : "text-terminal-muted"}`} aria-pressed={listType === tab.id} onClick={() => setListType(tab.id)}>{tab.label}</button>)}</nav><div className="flex min-w-0 flex-wrap items-end gap-3"><label className="min-w-0 space-y-1"><span className="block text-terminal-muted">Hotlist market</span><select className={`${control} max-w-full`} value={market} onChange={event => setMarket(event.target.value as HotlistMarket)}><option value="US">United States · US</option><option value="IN">India · IN</option></select></label><button className={control} disabled={query.isFetching} onClick={() => void query.refetch()}>{query.isFetching ? "Refreshing hotlist…" : "Refresh hotlist"}</button></div><p className="text-terminal-muted">Request limit 25 · independent of other workspace markets. Scheduled refresh is not a live-data guarantee.</p></section>
    {query.isPending ? <p role="status">Loading hotlist observations…</p> : query.isError ? <p role="alert" className="rounded border border-terminal-neg p-3 text-terminal-neg">Hotlist retrieval failed or returned unreadable/mismatched scope. Refresh to retry; no previous rows, timestamp or selection are shown.</p> : data && <>
      <DegradedBanner info={data.degraded} className="!text-sm" />{data.degraded?.source === "stale_cache" && <p role="status" className="text-terminal-warn">Stale cached hotlist · verify source observations before use.</p>}
      <p className="text-terminal-muted">Response timestamp: {timestamp(data.updated_at)}. This timestamp can be generated during retrieval; it does not establish a market observation time. Prices/changes remain native, with no supplied per-row currency or conversion.</p>
      {blocked && data.items.length ? <p role="status">Non-live fallback observations are withheld. No substitute prices or sparklines are shown.</p> : !rows.length ? <p role="status">No hotlist observations returned for this scope. No sample rankings or placeholder prices are shown.</p> : <>
        {rows.length !== data.items.length && <p role="alert">Some observations lack readable symbols and are omitted. Source rank positions are preserved.</p>}
        {selected && <section ref={selectedRef} tabIndex={-1} aria-label="Selected hotlist company" className="min-w-0 space-y-3 rounded border border-terminal-accent bg-terminal-panel p-3"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="min-w-0 text-base">{selected.name} · {selected.symbol}</h2><button className={control} onClick={() => { setSelection(null); if (buttonRef.current?.isConnected) buttonRef.current.focus(); else gridContainer.current?.querySelector<HTMLElement>('[role="grid"]')?.focus(); }}>Close company</button></div><dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-4">{[["Source rank", selected.rank], ["Price · native", selected.price], ["Change · native", selected.change], ["Change · %", selected.change_pct], ["Volume · returned", selected.volume]].map(([label, value]) => <div key={String(label)} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1 tabular-nums">{number(value)}</dd></div>)}</dl><p className="text-terminal-muted">Exact returned sparkline samples: {selected.sparkline?.length ? selected.sparkline.map(number).join(", ") : "Not supplied"}. No sample timestamps are supplied.</p><div className="flex flex-wrap gap-3">{paths(selected).map(([label, path]) => <Link className={`${control} inline-flex items-center text-terminal-accent`} key={label} to={path}>{label}</Link>)}</div><p className="text-terminal-muted">These links open the existing symbol workflow; they do not add a holding or execute a trade.</p></section>}
        <section aria-label="Returned hotlist observations" className="min-w-0 space-y-3"><h2 className="text-base">Returned observations · {rows.length} readable</h2><p className="text-terminal-muted">Select a company name for full values and links. Sorting, CSV, column menus/resizing and symbol context actions remain available. Saved widths stay intact; resize a narrow column or inspect its company to read the full value.</p><div ref={gridContainer} className="min-w-0 max-md:[&_[role=row]>.sticky]:!static [&_[role=gridcell]]:!text-sm [&_.ot-type-table-header]:!text-sm [&_.ot-type-label]:!text-sm [&_button]:!text-sm [&_button]:whitespace-nowrap [&_button:not([role=separator])]:min-h-8 [&_[role=gridcell]_button]:!min-h-11">
          <DenseTable<HotlistRow> key={scope} id="hotlists-main" rows={rows} columns={columns} rowKey={row => `${scope}:${row.symbol}:${row.rank}`} height={480} rowHeight={48} headerHeight={48} ariaLabel="Hotlist observations grid" contextMenuReadable onRowClick={row => navigate(paths(row)[0][1])} onRowOpenInChart={row => navigate(paths(row)[1][1])} onAddToWatchlist={row => navigate(paths(row)[2][1])} onAddToPortfolio={row => navigate(paths(row)[3][1])} onViewDetails={row => navigate(paths(row)[4][1])} />
        </div></section>
      </>}
    </>}
    <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Hotlist coverage and table behavior</summary><p className="mt-3 leading-6 text-terminal-muted">All eight current categories intentionally return empty/degraded data until a screener source is wired. US/India choices retain their existing contract, not verified market coverage. Ranks are returned row positions; names and native metrics are not recomputed. Missing metrics and incomplete sparkline samples are withheld rather than filled with zeros. Table sorting/CSV reflect the current columns and returned rows, not a market-wide scan. Provider/model functionality remains separate from this presentation review.</p></details>
  </main>;
}
export default HotlistsPage;
