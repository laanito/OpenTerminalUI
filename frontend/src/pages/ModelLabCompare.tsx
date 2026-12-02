import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { compareModelRuns } from "../api/client";
import { InstallationWideLabNotice } from "../components/labs/InstallationWideLabNotice";
import { LabField, labControl, labNumber, labPanel, labPercent, labText } from "../components/labs/LabAuthoring";
import { LabReportTable, LabSeriesPanel, labComplete, labObject, type LabRow } from "../components/labs/PortfolioLabReportUI";
import { ModelComparisonPlot, comparisonPareto } from "../components/labs/ModelLabComparisonPlot";

type Comparison = { ids: string[]; runs: LabRow[]; summary: LabRow[]; raw: LabRow };
const splitIds = (text: string) => text.split(",").map(item => item.trim()).filter(Boolean);
const fields = [
  { key: "total_return", label: "Total return · %", percent: true }, { key: "sharpe", label: "Sharpe ratio" }, { key: "sortino", label: "Sortino ratio" },
  { key: "max_drawdown", label: "Maximum drawdown · %", percent: true }, { key: "calmar", label: "Calmar ratio" }, { key: "vol_annual", label: "Annualized volatility · %", percent: true }, { key: "turnover", label: "Turnover · reported" },
];
function readComparison(value: unknown, ids: string[]): Comparison {
  if (!labObject(value) || !Array.isArray(value.runs) || !Array.isArray(value.summary)) throw new Error("Unreadable comparison");
  if (!value.runs.length && !value.summary.length) return { ids, runs: [], summary: [], raw: value };
  for (const rows of [value.runs, value.summary]) {
    if (rows.length !== ids.length || rows.some(row => !labObject(row) || typeof row.run_id !== "string" || !ids.includes(row.run_id) || typeof row.status !== "string" || !row.status.trim()) || new Set(rows.map(row => row.run_id)).size !== ids.length) throw new Error("Mismatched comparison");
  }
  const runs = value.runs as LabRow[], summary = value.summary as LabRow[];
  for (const run of runs) {
    const row = summary.find(item => item.run_id === run.run_id)!;
    if (row.status !== run.status || !labObject(run.series)) throw new Error("Mismatched status or series");
    for (const key of ["equity_curve", "drawdown"]) if (run.series[key] != null && (!Array.isArray(run.series[key]) || run.series[key].some(point => !labObject(point)))) throw new Error("Unreadable observations");
  }
  return { ids, runs: ids.map(id => runs.find(run => run.run_id === id)!), summary: ids.map(id => summary.find(row => row.run_id === id)!), raw: value };
}
export function ModelLabComparePage() {
  const [search, setSearch] = useSearchParams(), urlRuns = search.get("runs") || "";
  const [input, setInput] = useState(urlRuns), [waiting, setWaiting] = useState(false), [result, setResult] = useState<Comparison | null>(null);
  const [feedback, setFeedback] = useState<{ failed: boolean; message: string } | null>(null);
  const lastUrl = useRef(urlRuns), serial = useRef(0), locked = useRef(false), mounted = useRef(true), feedbackRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  useEffect(() => { if (urlRuns !== lastUrl.current) { lastUrl.current = urlRuns; serial.current++; locked.current = false; setInput(urlRuns); setResult(null); setFeedback(null); setWaiting(false); } }, [urlRuns]);
  useEffect(() => { if (feedback) feedbackRef.current?.focus({ preventScroll: true }); }, [feedback]);
  const compare = async () => {
    if (locked.current) return;
    const ids = splitIds(input); setResult(null);
    if (ids.length < 2 || ids.length > 6 || new Set(ids).size !== ids.length) { setFeedback({ failed: true, message: "Enter two to six distinct run IDs, separated by commas. No IDs are silently discarded; your draft is kept." }); return; }
    const request = ++serial.current; locked.current = true; setWaiting(true); setFeedback(null);
    const next = new URLSearchParams(search); next.set("runs", ids.join(",")); lastUrl.current = ids.join(","); if (urlRuns !== ids.join(",")) setSearch(next);
    try {
      const response = readComparison(await compareModelRuns(ids), ids);
      if (!mounted.current || request !== serial.current) return;
      setResult(response); setFeedback({ failed: false, message: response.runs.length ? `Comparison received for ${ids.length} submitted runs. Results remain tied to these IDs until you compare again.` : "No comparison records were returned for these submitted runs. No previous results are shown." });
    } catch { if (mounted.current && request === serial.current) setFeedback({ failed: true, message: "Comparison failed or returned mismatched/unreadable data. Your draft is kept; no previous metrics or plots are shown. Retry manually when ready." }); }
    finally { if (mounted.current && request === serial.current) { locked.current = false; setWaiting(false); } }
  };
  const completed = result?.summary.filter(row => labComplete(row.status)) ?? [];
  const completedRuns = result?.runs.filter(run => labComplete(run.status)) ?? [];
  const curve = (key: string) => completedRuns.map(run => ({ name: labText(run.run_id), rows: Array.isArray((run.series as LabRow)[key]) ? (run.series as LabRow)[key] as LabRow[] : [] }));
  const draftChanged = result && splitIds(input).join(",") !== result.ids.join(",");
  return <main aria-label="Model Lab comparison workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <header className="space-y-3"><div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><h1 className="text-xl font-semibold text-terminal-accent">Model Lab / Compare</h1><Link className={`${labControl} inline-flex items-center`} to="/backtesting/model-lab">Back to Model Lab</Link></div><div className="[&>div]:!text-sm"><InstallationWideLabNotice name="Model Lab" /></div></header>
    <section aria-label="Comparison request" className={labPanel}><h2 className="text-base">Compare saved runs</h2><form noValidate onSubmit={event => { event.preventDefault(); void compare(); }} className="space-y-3"><div className="flex min-w-0 flex-wrap items-end gap-3"><div className="min-w-0 flex-1 basis-80"><LabField label="Run IDs · comma-separated"><input className={`${labControl} w-full`} placeholder="run_id_1,run_id_2,run_id_3" value={input} disabled={waiting} onChange={event => setInput(event.target.value)} /></LabField></div><button className={labControl} disabled={waiting}>{waiting ? "Comparing…" : "Compare"}</button></div><p className="text-terminal-muted">Compare two to six distinct saved runs. Opening a bookmark fills the draft; only Compare requests results. No strategy or Monte Carlo simulation is submitted here.</p></form>
      {waiting && <p role="status">Retrieving the submitted runs. A failed request will not automatically repeat.</p>}
      {feedback && <p ref={feedbackRef} tabIndex={-1} role={feedback.failed ? "alert" : "status"} className={feedback.failed ? "text-terminal-neg" : ""}>{feedback.message}</p>}
      {draftChanged && <p role="status">Draft changed. Compare again to update the results; the submitted run list below still identifies this response.</p>}
    </section>
    {result && result.runs.length > 0 && <div key={result.ids.join(",")} className="min-w-0 space-y-4">
      <div className="grid min-w-0 items-start gap-4 xl:grid-cols-[minmax(0,1.6fr)_minmax(20rem,1fr)]">
        <LabSeriesPanel title="Equity Curves" showPoints defaultPlot series={curve("equity_curve")}><p className="text-terminal-muted">Completed runs only. Native equity values align only on exact dates; starting capital, periods, currency and cost assumptions may differ. No rebasing or forward fill.</p></LabSeriesPanel>
        <section aria-label="Submitted comparison runs" className={labPanel}><h2 className="text-base">Submitted runs</h2><p className="text-terminal-muted">{completed.length} of {result.ids.length} reported completed. Pending/failed/unknown runs retain their status but have analytics withheld. Use Compare again to retrieve updated status.</p><ul className="space-y-3">{result.summary.map(row => <li key={String(row.run_id)} className="min-w-0 space-y-2 rounded border border-terminal-border p-3"><Link className="text-terminal-accent underline" to={`/backtesting/model-lab/runs/${encodeURIComponent(String(row.run_id))}`}>{labText(row.run_id)}</Link><p>Status: {labText(row.status)}</p><p>Total return: {labComplete(row.status) ? labPercent(row.total_return) : "Withheld · run not completed"}</p></li>)}</ul></section>
      </div>
      <section aria-label="Metric Comparison" className={labPanel}><h2 className="text-base">Metric Comparison</h2><p className="text-terminal-muted">Finite reported values only; missing fields are not zero. Pareto membership is reported by the host across the requested runs, not independent approval or a recommendation. Differing periods and assumptions are not normalized here.</p><LabReportTable name="Compared metric records" headers={["Run", "Reported status", ...fields.map(field => field.label), "Pareto membership"]} rows={result.summary.map(row => [<Link className="text-terminal-accent underline" to={`/backtesting/model-lab/runs/${encodeURIComponent(String(row.run_id))}`}>{labText(row.run_id)}</Link>, labText(row.status), ...fields.map(field => !labComplete(row.status) ? "Withheld · run not completed" : field.percent ? labPercent(row[field.key]) : labNumber(row[field.key])), labComplete(row.status) ? comparisonPareto(row.pareto) : "Withheld · run not completed"])} /></section>
      <LabSeriesPanel title="Drawdown Curves" showPoints series={curve("drawdown")}><p className="text-terminal-muted">Completed runs only; native drawdown fractions, not percentages. Missing observations remain gaps.</p></LabSeriesPanel>
      <div className="grid min-w-0 items-start gap-4 xl:grid-cols-2"><ModelComparisonPlot title="Return vs Maximum Drawdown" rows={completed} xKey="total_return" yKey="max_drawdown" xLabel="Total return · fraction" yLabel="Maximum drawdown · fraction" /><ModelComparisonPlot title="Sharpe vs Turnover" rows={completed} xKey="sharpe" yKey="turnover" xLabel="Sharpe ratio" yLabel="Turnover · reported" /></div>
      <details className={labPanel}><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Complete comparison response</summary><p className="text-terminal-muted">Reported fields are preserved; diagnostic error details are withheld. Check host logs for diagnostics.</p><pre className="whitespace-pre-wrap text-sm [overflow-wrap:anywhere]">{JSON.stringify(result.raw, (key, value) => key === "error" && value ? "Diagnostic details withheld; check host logs." : value, 2)}</pre></details>
    </div>}
  </main>;
}
