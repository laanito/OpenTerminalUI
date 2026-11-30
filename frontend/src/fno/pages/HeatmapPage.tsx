import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { fetchHeatmapIV, fetchHeatmapOI } from "../api/fnoApi";
import { fnoControl, fnoNumber, isFiniteValue } from "../components/FnoUI";
import { FnoRefresh } from "../components/FnoReadUI";
type Mode = "oi" | "iv" | "volume" | "pcr";
type Row = Partial<Awaited<ReturnType<typeof fetchHeatmapOI>>[number] & Awaited<ReturnType<typeof fetchHeatmapIV>>[number]> & { symbol: string };
function band(value: unknown, iv: boolean) {
  if (!isFiniteValue(value)) return { label: "Color band not supplied", color: "#657186" };
  const edges = iv ? [25, 50, 75] : [.7, 1, 1.5];
  const labels = [`below ${edges[0]}`, `${edges[0]} to below ${edges[1]}`, `${edges[1]} to below ${edges[2]}`, `${edges[2]} or above`];
  const colors = iv ? ["#00e676", "#00c176", "#ff8a80", "#ff1744"] : ["#ff1744", "#ff8a80", "#00c176", "#00e676"];
  const index = value < edges[0] ? 0 : value < edges[1] ? 1 : value < edges[2] ? 2 : 3;
  return { label: `${iv ? "Rank" : "Ratio"} band: ${labels[index]}`, color: colors[index] };
}
function total(row: Row) { if (!isFiniteValue(row.ce_oi_total) || !isFiniteValue(row.pe_oi_total)) return null; const sum = row.ce_oi_total + row.pe_oi_total; return isFiniteValue(sum) ? sum : null; }
export function HeatmapPage() {
  const [mode, setMode] = useState<Mode>("oi");
  const oiQuery = useQuery({ queryKey: ["fno-heatmap-oi"], queryFn: fetchHeatmapOI, enabled: mode === "oi" || mode === "pcr", staleTime: 60_000, refetchInterval: 60_000, retry: false });
  const ivQuery = useQuery({ queryKey: ["fno-heatmap-iv"], queryFn: fetchHeatmapIV, enabled: mode === "iv", staleTime: 60_000, refetchInterval: 60_000, retry: false });
  const active = mode === "iv" ? ivQuery : oiQuery;
  const raw: unknown[] = !active.isError && Array.isArray(active.data) ? active.data : [];
  const rows = raw.filter((row): row is Row => Boolean(row && typeof row === "object" && "symbol" in row && typeof row.symbol === "string" && row.symbol.trim()));
  const malformed = active.isSuccess && !Array.isArray(active.data);
  return <main aria-label="F&O Heatmap workspace" className="min-w-0 space-y-4 text-sm [overflow-wrap:anywhere]"><header className="space-y-2"><h1 className="text-xl font-semibold text-terminal-accent">Derivatives Heatmap</h1><p className="text-terminal-muted">Provider basket · the workspace symbol and expiry do not filter this view. Open a card to inspect that symbol’s chain.</p></header><section aria-label="Heatmap controls" className="flex min-w-0 flex-wrap items-end gap-3 rounded border border-terminal-border bg-terminal-panel p-3"><label className="min-w-0 space-y-1"><span className="block text-terminal-muted">Heatmap measure</span><select className={`${fnoControl} max-w-full`} value={mode} onChange={event => setMode(event.target.value as Mode)}><option value="oi">Open interest</option><option value="pcr">Put/call ratio</option><option value="iv">Implied volatility</option><option value="volume">Volume (unavailable)</option></select></label><FnoRefresh title="heatmap" pending={mode !== "volume" && active.isFetching} disabled={mode === "volume"} onClick={() => void active.refetch()} /></section>
    <section aria-label="Heatmap results" className="min-w-0 space-y-3">{mode === "volume" ? <p role="status" className="rounded border border-terminal-border p-3 text-terminal-muted">Volume is not supplied by the current heatmap source. Open interest is not substituted for volume.</p> : active.isPending ? <p role="status">Loading {mode === "iv" ? "implied-volatility" : "open-interest"} basket…</p> : active.isError || malformed ? <p role="alert" className="rounded border border-terminal-neg p-3 text-terminal-neg">Heatmap retrieval failed or returned unreadable data. Refresh to retry; no previous cards are shown.</p> : !raw.length ? <p role="status">No heatmap rows returned for this basket.</p> : <>{rows.length !== raw.length && <p role="alert" className="text-terminal-warn">Some basket rows have unreadable symbols and are not displayed.</p>}<p className="text-terminal-muted">{rows.length} returned symbols · equal-size cards preserve label readability; card area does not encode size. {mode === "oi" ? "Totals require both call and put open interest." : "Color bands are display bins, not trade signals."}</p><div className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-3">{rows.map((row, index) => {
      const iv = mode === "iv", color = band(iv ? row.iv_rank : row.pcr_oi, iv);
      const values: [string, unknown][] = iv ? [["ATM implied volatility · %", row.atm_iv], ["IV rank · 0–100", row.iv_rank]] : mode === "pcr" ? [["Put/call OI ratio", row.pcr_oi], ["Call open interest", row.ce_oi_total], ["Put open interest", row.pe_oi_total]] : [["Total open interest", total(row)], ["Call open interest", row.ce_oi_total], ["Put open interest", row.pe_oi_total], ["Put/call OI ratio", row.pcr_oi]];
      return <Link key={`${row.symbol}:${index}`} aria-label={`Open chain for ${row.symbol}`} to={`/fno?symbol=${encodeURIComponent(row.symbol)}`} className="block min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-4 focus-visible:outline focus-visible:outline-terminal-accent" style={mode !== "oi" ? { borderTop: `4px solid ${color.color}` } : undefined}><h2 className="text-base font-semibold text-terminal-accent">{row.symbol}</h2><dl className="space-y-3">{values.map(([label, value]) => <div key={label} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1 text-base tabular-nums">{fnoNumber(value)}</dd></div>)}</dl>{mode !== "oi" && <p className="text-terminal-muted">{color.label}</p>}<span className="inline-block py-1 text-terminal-accent">Open option chain →</span></Link>;
    })}</div></>}</section>
    <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Basket coverage and color bands</summary><p className="mt-3 leading-6 text-terminal-muted">This is a returned provider basket, not the full derivatives market. Rows have no observation timestamp or expiry metadata; upstream failures can also appear as zero. PCR color bins use 0.7, 1 and 1.5; IV rank bins use 25, 50 and 75. Open-interest cards stay neutral. Only the active measure’s source is refreshed; a 60-second interval does not establish live coverage.</p></details>
  </main>;
}
