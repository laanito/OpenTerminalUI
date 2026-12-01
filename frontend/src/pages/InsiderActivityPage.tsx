import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchInsiderClusterBuys, fetchRecentInsiderTrades, fetchTopInsiderBuyers, fetchTopInsiderSellers } from "../api/client";
import { DenseTable, type DenseTableColumn } from "../components/terminal/DenseTable";
import { DegradedBanner } from "../components/common/DegradedBanner";
import type { DegradedInfo } from "../api/types";
import type { InsiderClusterRow, InsiderTopActivityRow, InsiderTrade } from "../types";

type Tab = "recent" | "buyers" | "sellers" | "clusters";
type Row = Partial<InsiderTrade & InsiderTopActivityRow & InsiderClusterRow> & { symbol: string };
const tabs: { id: Tab; label: string }[] = [{ id: "recent", label: "Recent Trades" }, { id: "buyers", label: "Top Buyers" }, { id: "sellers", label: "Top Sellers" }, { id: "clusters", label: "Cluster Buys" }];
const control = "min-h-11 min-w-0 max-w-full rounded border border-terminal-border bg-terminal-bg px-3 py-2 text-sm disabled:opacity-50";
const finite = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
const number = (value: unknown) => finite(value) ? value.toLocaleString("en-US", { maximumFractionDigits: 12 }) : "Not supplied";
const text = (value: unknown) => typeof value === "string" && value.trim() ? value : "Not supplied";
const fields: Record<string, string> = { date: "Trade date", symbol: "Symbol", name: "Company", insider_name: "Insider name", designation: "Designation", type: "Type", quantity: "Quantity · units", price: "Price · native", value: "Value · native", post_holding_pct: "Post-holding · %", total_value: "Total value · native", trade_count: "Trades", avg_price: "Average price · native", latest_date: "Latest trade date" };
const numeric = new Set(["quantity", "price", "value", "post_holding_pct", "total_value", "trade_count", "avg_price"]);
const display = (row: Row, key: string) => numeric.has(key) ? number(row[key as keyof Row]) : text(row[key as keyof Row]);

export function InsiderActivityPage() {
  const [tab, setTab] = useState<Tab>("recent");
  const [draft, setDraft] = useState({ days: "30", min: "1000000", type: "", from: "", to: "", search: "" });
  const [applied, setApplied] = useState(draft);
  const [error, setError] = useState("");
  const [selection, setSelection] = useState<{ row: Row; scope: string; snapshot: string } | null>(null);
  const selectedRef = useRef<HTMLElement>(null), originRef = useRef<HTMLButtonElement | null>(null), gridRef = useRef<HTMLDivElement>(null);
  const scope = JSON.stringify([tab, tab === "recent" ? applied : null]);
  const query = useQuery({ queryKey: ["insider-readable", scope], queryFn: async () => {
    let rows: unknown, degraded: DegradedInfo | undefined;
    if (tab === "recent") { const data = await fetchRecentInsiderTrades({ days: Number(applied.days), min_value: Number(applied.min), type: applied.type as "" | "buy" | "sell", limit: 100 }); rows = data?.trades; degraded = data?.degraded; }
    else if (tab === "buyers") { const data = await fetchTopInsiderBuyers(90, 20); rows = data?.buyers; degraded = data?.degraded; }
    else if (tab === "sellers") { const data = await fetchTopInsiderSellers(90, 20); rows = data?.sellers; degraded = data?.degraded; }
    else { const data = await fetchInsiderClusterBuys(30, 3); rows = data?.clusters; degraded = data?.degraded; }
    if (!Array.isArray(rows) || rows.some(row => !row || typeof row.symbol !== "string" || !row.symbol.trim() || (tab === "clusters" && (!Array.isArray(row.insiders) || row.insiders.some((i: unknown) => !i || typeof i !== "object"))))) throw new Error("Unreadable insider response");
    return { rows: rows as Row[], degraded };
  }, staleTime: 60_000, retry: false });
  const data = query.isError ? undefined : query.data;
  const withheld = Boolean(data?.degraded && data.degraded.source !== "stale_cache");
  const rows = !data || withheld ? [] : data.rows.filter(row => {
    if (tab !== "recent") return true;
    const day = typeof row.date === "string" ? row.date.slice(0, 10) : "";
    if ((applied.from || applied.to) && (!/^\d{4}-\d{2}-\d{2}$/.test(day) || !Number.isFinite(Date.parse(day)))) return false;
    return (!applied.from || day >= applied.from) && (!applied.to || day <= applied.to)
      && (!applied.search.trim() || `${row.symbol} ${row.name ?? ""}`.toUpperCase().includes(applied.search.trim().toUpperCase()));
  });
  const keys = tab === "recent" ? Object.keys(fields).slice(0, 10) : ["symbol", "name", "total_value", "trade_count", "avg_price", "latest_date"];
  const snapshot = JSON.stringify(rows), selected = selection?.scope === scope && selection.snapshot === snapshot && data && !withheld ? selection.row : null;
  useEffect(() => { if (selected) selectedRef.current?.focus(); }, [selection]); // Only an explicit inspection moves focus.
  useEffect(() => { if (selection && !selected) setSelection(null); }, [scope, snapshot, query.isError, withheld]);
  const inspect = (row: Row, origin?: HTMLButtonElement) => { originRef.current = origin ?? null; setSelection({ row, scope, snapshot }); };
  const columns: DenseTableColumn<Row>[] = keys.map(key => ({ key, title: fields[key], sortable: true, width: Math.max(numeric.has(key) ? 250 : 220, ...rows.map(row => display(row, key).length * 9 + 90)), align: numeric.has(key) ? "right" : "left", getValue: row => numeric.has(key) ? (finite(row[key as keyof Row]) ? row[key as keyof Row] : null) : row[key as keyof Row] ?? null, render: row => key === "name" ? <button className="min-h-11 text-left text-terminal-accent underline" aria-label={`Inspect record ${row.symbol}`} onClick={event => inspect(row, event.currentTarget)}>{display(row, key)}</button> : display(row, key) }));
  const label = tabs.find(item => item.id === tab)!.label;
  return <main aria-label="Insider Activity compatibility workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <header className="space-y-2"><h1 className="text-xl font-semibold text-terminal-accent">Insider Activity</h1><p className="rounded border border-terminal-warn/60 bg-terminal-warn/10 p-3 text-terminal-warn">Compatibility page · hidden from general navigation. Production filing ingestion is not wired; an empty response does not establish that no insider activity occurred.</p></header>
    <section aria-label="Insider scope" className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3">
      <nav aria-label="Insider views" className="flex flex-wrap gap-2">{tabs.map(item => <button className={`${control} ${tab === item.id ? "text-terminal-accent border-terminal-accent" : ""}`} aria-pressed={tab === item.id} key={item.id} onClick={() => setTab(item.id)}>{item.label}</button>)}</nav>
      {tab === "recent" && <form className="space-y-3" onSubmit={event => { event.preventDefault(); if (!draft.min.trim() || !Number.isFinite(Number(draft.min)) || Number(draft.min) < 0 || (draft.from && draft.to && draft.from > draft.to)) { setError("Enter a non-negative minimum value and an ordered date range."); return; } setError(""); setApplied({ ...draft }); }}>
        <div className="grid min-w-0 items-end gap-3 sm:grid-cols-2 xl:grid-cols-6">
          <label className="min-w-0 space-y-1"><span className="block">Recent insider date range</span><select className={`${control} w-full`} value={draft.days} onChange={event => setDraft({ ...draft, days: event.target.value })}>{[7, 30, 90, 365].map(day => <option key={day} value={day}>Last {day} days</option>)}</select></label>
          <label className="min-w-0 space-y-1"><span className="block">Recent insider minimum value · native</span><input className={`${control} w-full`} type="number" min="0" step="any" value={draft.min} onChange={event => setDraft({ ...draft, min: event.target.value })} /></label>
          <label className="min-w-0 space-y-1"><span className="block">Recent insider type</span><select className={`${control} w-full`} value={draft.type} onChange={event => setDraft({ ...draft, type: event.target.value })}><option value="">All</option><option value="buy">Buy</option><option value="sell">Sell</option></select></label>
          {([['from', 'Recent insider from date'], ['to', 'Recent insider to date'], ['search', 'Recent insider symbol or company']] as const).map(([key, title]) => <label key={key} className="min-w-0 space-y-1"><span className="block">{title}</span><input className={`${control} w-full`} type={key === 'search' ? 'search' : 'date'} value={draft[key]} onChange={event => setDraft({ ...draft, [key]: event.target.value })} /></label>)}
        </div><button className={control}>Apply recent filters</button>{JSON.stringify(draft) !== JSON.stringify(applied) && <p role="status">Unapplied filter changes · results retain the applied scope.</p>}{error && <p role="alert">{error}</p>}
      </form>}
      <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Applied scope · {label}</h2><button className={control} disabled={query.isFetching} onClick={() => void query.refetch()}>{query.isFetching ? "Refreshing insider records…" : "Refresh insider records"}</button></div>
      <p className="text-terminal-muted">{tab === "recent" ? `Last ${applied.days} days · minimum ${number(Number(applied.min))} native · ${applied.type || "all types"} · at most 100 records. Local filters: ${applied.from || "any start"} to ${applied.to || "any end"} (inclusive); ${applied.search || "all symbols/companies"}. Date and search filters narrow only the returned records.` : tab === "clusters" ? "Last 30 days · at least 3 distinct insiders per company · service-reported clusters." : "Last 90 days · at most 20 companies · service-reported value ordering; not a currency-normalized ranking."}</p>
      <p className="text-terminal-muted">Native monetary values · currency not supplied.</p><details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Currency and coverage limits</summary><p className="py-2 text-terminal-muted">Currency, conversion and filing-source links are not supplied. Monetary values remain unconverted native numbers. The former market-wide totals and value chart are withheld because the response is capped and currencies cannot be compared reliably.</p></details>
    </section>
    {query.isPending ? <p role="status">Loading insider records…</p> : query.isError ? <p role="alert" className="rounded border border-terminal-neg p-3 text-terminal-neg">Insider retrieval failed or returned unreadable records. Refresh to retry; no previous rows or inspection are shown.</p> : data && <>
      <DegradedBanner info={data.degraded} className="!text-sm" />{data.degraded?.source === "stale_cache" && <p role="status" className="text-terminal-warn">Stale cached insider records · verify against original filings.</p>}
      {withheld ? <p role="status">Non-live fallback records are withheld.</p> : !rows.length ? <p role="status">No insider records returned for this scope. Broaden filters or check ingestion coverage.</p> : <>
        <p>{rows.length} {tab === "clusters" ? "clusters" : "records"} shown · response coverage only, not the whole market.</p>
        {tab === "clusters" ? <section aria-label="Cluster buy records" className="grid min-w-0 gap-3 lg:grid-cols-2">{rows.map((row, index) => <article data-testid="cluster-buy-card" className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3" key={`${row.symbol}-${index}`}><h2 className="text-base"><Link className="text-terminal-accent underline" to={`/equity/security/${encodeURIComponent(row.symbol)}`}>{row.symbol}</Link> · {text(row.name)}</h2><p>{number(row.insider_count)} insiders · total value {number(row.total_value)} native</p><details className="min-w-0"><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Insider list · {row.symbol}</summary><ul className="space-y-3">{row.insiders?.map((insider, i) => <li key={i} className="space-y-1 rounded border border-terminal-border p-3"><p>{text(insider.name)}</p><p className="text-terminal-muted">{text(insider.designation)}</p><p>Value · native: {number(insider.value)}</p><p>Latest trade date: {text(insider.date)}</p></li>)}</ul></details></article>)}</section> : <div ref={gridRef} className="min-w-0 [&_[role=gridcell]]:!text-sm [&_.ot-type-table-header]:!text-sm [&_.ot-type-label]:!text-sm [&_button]:!text-sm [&_button]:whitespace-nowrap [&_button:not([role=separator])]:min-h-8 [&_[role=gridcell]_button]:!min-h-11"><DenseTable key={tab} id={tab === "recent" ? "insider-recent-trades" : `insider-${tab}`} rows={rows} columns={columns} rowKey={(row, i) => `${row.symbol}-${i}`} ariaLabel="Insider records grid" height={440} rowHeight={48} headerHeight={48} contextMenuReadable onRowClick={row => inspect(row)} onViewDetails={row => inspect(row)} /></div>}
        {selected && <section ref={selectedRef} tabIndex={-1} aria-label="Selected insider record" className="min-w-0 space-y-3 rounded border border-terminal-accent bg-terminal-panel p-3"><div className="flex flex-wrap justify-between gap-3"><h2 className="text-base">{text(selected.name)} · {selected.symbol}</h2><button className={control} onClick={() => { setSelection(null); if (originRef.current?.isConnected) originRef.current.focus(); else gridRef.current?.querySelector<HTMLElement>('[role="grid"]')?.focus(); }}>Close record</button></div><dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-3">{keys.map(key => <div key={key} className="min-w-0"><dt className="text-terminal-muted">{fields[key]}</dt><dd className="mt-1 whitespace-pre-wrap">{display(selected, key)}</dd></div>)}</dl><Link className="inline-flex min-h-11 items-center text-terminal-accent underline" to={`/equity/security/${encodeURIComponent(selected.symbol)}`}>Open Security Hub</Link></section>}
      </>}
    </>}
  </main>;
}
