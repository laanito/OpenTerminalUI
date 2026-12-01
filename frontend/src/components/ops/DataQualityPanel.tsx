import { useMemo, useState } from "react";
import type { OpsDataQualityReport, OpsDataQualitySymbolRow } from "../../api/client";
import { finiteMetric, metricNumber, metricText, metricTime, opsControl } from "./readout";

type SortKey = "symbol" | "health_status" | "average_latency_ms" | "ticks_per_minute" | "bars_received_today" | "bars_expected_today";
const columns: { key: SortKey; label: string; numeric?: boolean }[] = [
  { key: "symbol", label: "Symbol" }, { key: "health_status", label: "Reported status" },
  { key: "ticks_per_minute", label: "Ticks per minute", numeric: true },
  { key: "average_latency_ms", label: "Average latency · ms", numeric: true },
  { key: "bars_received_today", label: "Bars received today", numeric: true },
  { key: "bars_expected_today", label: "Bars expected today", numeric: true },
];
export function DataQualityPanel({ report, loading = false, failed = false, onRefresh }: {
  report: OpsDataQualityReport | null; loading?: boolean; failed?: boolean; onRefresh?: () => void;
}) {
  const [sortKey, setSortKey] = useState<SortKey>("health_status"), [direction, setDirection] = useState<"asc" | "desc">("asc");
  const rows = useMemo(() => {
    if (loading || failed || !report) return [];
    return [...report.symbols].sort((a, b) => {
      const left = a[sortKey], right = b[sortKey], numeric = columns.find(column => column.key === sortKey)?.numeric;
      const missing = (value: unknown) => numeric ? !finiteMetric(value) : metricText(value) === "Not supplied";
      if (missing(left) !== missing(right)) return missing(left) ? 1 : -1;
      if (missing(left)) return 0;
      const comparison = finiteMetric(left) && finiteMetric(right) ? left - right : String(left).localeCompare(String(right));
      return direction === "asc" ? comparison : -comparison;
    });
  }, [report, loading, failed, sortKey, direction]);
  const sort = (key: SortKey) => { if (key === sortKey) setDirection(value => value === "asc" ? "desc" : "asc"); else { setSortKey(key); setDirection(key === "symbol" ? "asc" : "desc"); } };
  const header = (label: string, value: string) => <div className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1">{value}</dd></div>;
  return <section aria-label="Operational data quality" className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3 text-sm [overflow-wrap:anywhere]">
    <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Data quality monitor</h2>{onRefresh && <button className={opsControl} disabled={loading} onClick={onRefresh}>{loading ? "Refreshing data quality…" : "Refresh data quality"}</button>}</div>
    {loading ? <p role="status">Loading data quality metrics…</p> : failed ? <p role="alert" className="text-terminal-neg">Data quality retrieval failed or returned unreadable records. Refresh to retry; no previous metrics or tick-rate plots are shown.</p> : report && <>
      <dl className="grid min-w-0 gap-3 sm:grid-cols-3">{header("Reported symbols", String(rows.length))}{header("Response timestamp · UTC", metricTime(report.timestamp))}{header("Reported primary provider", metricText(report.us_stream?.primary_provider))}</dl>
      <p className="text-terminal-muted">Independent runtime report · timestamps and reported status do not certify every feed as live. Click a column heading to sort; missing values stay last.</p>
      {!rows.length ? <p role="status">No monitored symbols returned. This does not establish that all feeds are healthy.</p> : <div role="region" aria-label="Operational symbol records" tabIndex={0} className="max-h-[36rem] min-w-0 overflow-auto rounded border border-terminal-border focus-visible:outline focus-visible:outline-terminal-accent">
        <table className="w-full text-left text-sm"><caption className="sr-only">Returned operational symbol metrics</caption><thead className="sticky top-0 bg-terminal-panel"><tr>
          {columns.map(column => <th key={column.key} scope="col" aria-sort={sortKey === column.key ? direction === "asc" ? "ascending" : "descending" : "none"} className="whitespace-nowrap px-3 py-2"><button className={`${opsControl} border-transparent px-0 text-left`} onClick={() => sort(column.key)}>{column.label}{sortKey === column.key ? direction === "asc" ? " ↑" : " ↓" : ""}</button></th>)}
          <th scope="col" className="whitespace-nowrap px-3 py-3">Last tick · UTC</th><th scope="col" className="whitespace-nowrap px-3 py-3">Provider source</th><th scope="col" className="whitespace-nowrap px-3 py-3">Tick-rate samples</th>
        </tr></thead><tbody>{rows.map((row: OpsDataQualitySymbolRow, index) => {
          const samples = row.tick_rate_history;
          const validSamples = Array.isArray(samples) && samples.length > 0 && samples.every(finiteMetric);
          const values = validSamples ? samples.slice(-30) : [];
          const min = Math.min(...values), max = Math.max(...values);
          return <tr key={`${row.symbol}-${index}`} className="border-t border-terminal-border">
            {columns.map(column => <td key={column.key} className={`px-3 py-3 align-top ${column.numeric ? "whitespace-nowrap text-right tabular-nums" : "min-w-[12rem] whitespace-pre-wrap"}`}>{column.numeric ? metricNumber(row[column.key]) : metricText(row[column.key])}</td>)}
            <td className="whitespace-nowrap px-3 py-3 align-top">{metricTime(row.last_tick_time)}</td><td className="min-w-[16rem] whitespace-pre-wrap px-3 py-3 align-top">{metricText(row.provider_source)}</td>
            <td className="min-w-[16rem] px-3 py-3 align-top">{validSamples ? <details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Inspect tick-rate samples · {row.symbol}</summary><p className="py-2">Last {values.length} returned samples: {values.map(metricNumber).join(", ")}</p>{values.length >= 2 && <svg role="img" aria-label={`Tick-rate shape for ${row.symbol}`} viewBox="0 0 160 48" className="h-12 w-40"><polyline fill="none" stroke="currentColor" strokeWidth="2" points={values.map((value, i) => `${i / (values.length - 1) * 156 + 2},${max === min ? 24 : 46 - (value - min) / (max - min) * 44}`).join(" ")} /></svg>}<p className="text-terminal-muted">Relative shape; sample interval/timestamps are not supplied.</p></details> : "Not supplied"}</td>
          </tr>;
        })}</tbody></table>
      </div>}
    </>}
  </section>;
}
