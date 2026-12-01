import { useEffect, useRef, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../api/base";
import { InstallationWideLabNotice } from "./InstallationWideLabNotice";
import { labControl, labDate, labFinite, labNumber, labPanel, labText } from "./LabAuthoring";
export const labComplete = (status: unknown) => status === "succeeded" || status === "completed" || status === "done";
export const labPending = (status: unknown) => status === "queued" || status === "running";
export type LabRow = Record<string, unknown>;
export function labObject(value: unknown): value is LabRow { return Boolean(value && typeof value === "object" && !Array.isArray(value)); }
export function LabReportHeader({ title, identifier }: { title: string; identifier: string }) {
  return <header className="space-y-3"><div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><div className="min-w-0 flex-1 basis-64 space-y-2"><h1 className="text-xl font-semibold text-terminal-accent">{title}</h1><p className="text-terminal-muted">Identifier: {identifier || "Not supplied"}</p></div><nav aria-label="Portfolio Lab navigation" className="flex min-w-0 flex-wrap gap-2"><Link className={`${labControl} inline-flex items-center`} to="/equity/portfolio/lab">All Portfolios</Link><Link className={`${labControl} inline-flex items-center`} to="/equity/portfolio/lab/blends">Blends</Link></nav></div><div className="[&>div]:!text-sm"><InstallationWideLabNotice name="Portfolio Lab" /></div></header>;
}
export function LabReportTable({ name, headers, rows }: { name: string; headers: string[]; rows: ReactNode[][] }) {
  return <div role="region" aria-label={name} tabIndex={0} className="max-h-[36rem] min-w-0 overflow-auto rounded border border-terminal-border focus-visible:outline focus-visible:outline-terminal-accent"><table className="w-full text-left text-sm"><caption className="sr-only">{name}</caption><thead className="sticky top-0 bg-terminal-panel"><tr>{headers.map((header, i) => <th key={i} scope="col" className="whitespace-nowrap px-3 py-3 font-medium">{header}</th>)}</tr></thead><tbody>{rows.map((row, i) => <tr key={i} className="border-t border-terminal-border">{row.map((cell, j) => <td key={j} className="min-w-[10rem] whitespace-pre-wrap px-3 py-3 align-top tabular-nums">{cell}</td>)}</tr>)}</tbody></table></div>;
}
/** Use series-specific date keys, preserve gaps, and expose every input in the table. */
export function LabSeriesPanel({ title, series, valueKey = "value", lines, children, defaultPlot = false, showPoints = false }: {
  title: string; series: { name: string; rows: LabRow[] }[]; valueKey?: string;
  lines?: { key: string; name: string }[]; children?: ReactNode; defaultPlot?: boolean; showPoints?: boolean;
}) {
  const [plot, setPlot] = useState(defaultPlot);
  const lineDefs = lines ?? series.map((item, index) => ({ key: `series-${index}`, name: item.name }));
  const badDates = series.some(item => item.rows.some(row => typeof row.date !== "string" || !labDate(row.date)) || new Set(item.rows.map(row => row.date)).size !== item.rows.length);
  const dates = Array.from(new Set(series.flatMap(item => item.rows.map(row => String(row.date))))).sort();
  const merged: LabRow[] = dates.map(date => {
    const row: LabRow = { date };
    if (lines) { const source = series[0].rows.find(item => item.date === date); for (const line of lines) row[line.key] = labFinite(source?.[line.key]) ? source![line.key] : null; }
    else series.forEach((item, i) => { const source = item.rows.find(point => point.date === date); row[`series-${i}`] = labFinite(source?.[valueKey]) ? source![valueKey] : null; });
    return row;
  });
  const canPlot = !badDates && dates.length >= 2 && lineDefs.some(line => merged.filter(row => labFinite(row[line.key])).length >= 2);
  const hasRows = series.some(item => item.rows.length);
  const colors = ["#fb923c", "#60a5fa", "#34d399", "#f472b6", "#a78bfa", "#facc15", "#38bdf8", "#f87171", "#2dd4bf", "#c084fc"];
  return <section aria-label={title} className={labPanel}><h2 className="text-base">{title}</h2>{children}
    {!hasRows ? <p role="status">No observations returned for this section.</p> : <>
      {canPlot ? <><button className={labControl} aria-expanded={plot} onClick={() => setPlot(!plot)}>{plot ? "Hide plot" : "Show plot"} · {title}</button>{plot && <><ul aria-label={`${title} series names`} className="flex min-w-0 flex-wrap gap-3">{lineDefs.map((line, i) => <li key={line.key} className="min-w-0" style={{ color: colors[i % colors.length] }}>{line.name}</li>)}</ul><div role="region" aria-label={`${title} plot`} className="h-72 min-w-0"><ResponsiveContainer width="100%" height="100%"><LineChart data={merged} margin={{ top: 16, right: 12, bottom: 12, left: 8 }}><CartesianGrid stroke="#334155" strokeDasharray="3 3" /><XAxis dataKey="date" minTickGap={55} tick={{ fill: "#94a3b8", fontSize: 14 }} /><YAxis width={80} domain={["auto", "auto"]} tick={{ fill: "#94a3b8", fontSize: 14 }} /><Tooltip formatter={value => labNumber(value)} contentStyle={{ background: "#0f1720", border: "1px solid #334155", maxWidth: 320, whiteSpace: "normal", overflowWrap: "anywhere" }} />{lineDefs.map((line, i) => <Line key={line.key} dataKey={line.key} name={line.name} stroke={colors[i % colors.length]} dot={showPoints ? { r: 2 } : false} connectNulls={false} isAnimationActive={false} />)}</LineChart></ResponsiveContainer></div></>}</> : <p>Plot unavailable · needs at least two numeric observations and distinct valid dates in each series. Exact returned records remain below.</p>}
      <p className="text-terminal-muted">Native reported values · equally spaced chronological observations when plotted. Missing values stay gaps; series are joined only on exact dates. No currency conversion or forward fill.</p>
      {series.map(item => {
        const keys = lines ? Array.from(new Set(item.rows.flatMap(row => Object.keys(row).filter(key => key !== "date")))) : [valueKey];
        return <details key={item.name} className="min-w-0"><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Exact records · {item.name}</summary>{!item.rows.length ? <p>No observations returned for this series.</p> : <LabReportTable name={`${item.name} records`} headers={["Date · reported", ...keys.map(key => lines ? key : item.name)]} rows={item.rows.map(row => [labText(row.date), ...keys.map(key => labNumber(row[key]))])} />}</details>;
      })}
    </>}
  </section>;
}
export function LabTearSheet({ runId, lab = "portfolio-lab" }: { runId: string; lab?: "portfolio-lab" | "model-lab" }) {
  const [busy, setBusy] = useState(false), [error, setError] = useState(false), [downloaded, setDownloaded] = useState(false);
  const locked = useRef(false), mounted = useRef(true);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  const download = async () => {
    if (locked.current) return;
    locked.current = true; setBusy(true); setError(false); setDownloaded(false);
    try {
      const { data } = await api.get<Blob>(`/reports/tearsheets/${lab}/${encodeURIComponent(runId)}`, { params: { download: true }, responseType: "blob" });
      if (!(data instanceof Blob) || !data.size || !data.type.toLowerCase().includes("text/html")) throw new Error("Unreadable tear-sheet");
      if (!mounted.current) return;
      const url = URL.createObjectURL(data), link = document.createElement("a");
      link.href = url; link.download = `${lab}-${runId.replace(/[^a-zA-Z0-9._-]/g, "_")}-tearsheet.html`; document.body.append(link); link.click(); link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000); setDownloaded(true);
    } catch { if (mounted.current) setError(true); }
    finally { locked.current = false; if (mounted.current) setBusy(false); }
  };
  return <div className="min-w-0 space-y-2"><button className={labControl} disabled={busy} aria-label={`Download HTML tear-sheet for ${runId}`} onClick={() => void download()}>{busy ? "Preparing tear-sheet…" : "Download HTML tear-sheet"}</button>{error && <p role="alert" className="text-terminal-neg">Could not download the HTML tear-sheet. Retry manually; no previous file is opened.</p>}{downloaded && <p role="status">HTML tear-sheet download started.</p>}</div>;
}
