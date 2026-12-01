import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { getModelRunReport } from "../api/client";
import { api } from "../api/base";
import { InstallationWideLabNotice } from "../components/labs/InstallationWideLabNotice";
import { labControl, labFinite, labNumber, labPanel, labPercent, labText } from "../components/labs/LabAuthoring";
import { LabReportTable, LabSeriesPanel, LabTearSheet, labComplete, labObject, labPending, type LabRow } from "../components/labs/PortfolioLabReportUI";
import { ModelMonthlyReturns, ModelObservationPanel, ModelRecords, ModelRiskReturn, modelNative } from "../components/labs/ModelLabReportUI";
const metrics = [
  { key: "cagr", name: "Compound annual growth rate", percent: true }, { key: "sharpe", name: "Sharpe ratio" }, { key: "sortino", name: "Sortino ratio" },
  { key: "max_drawdown", name: "Maximum drawdown", percent: true }, { key: "vol_annual", name: "Annualized volatility", percent: true }, { key: "calmar", name: "Calmar ratio" }, { key: "win_rate", name: "Win rate · reported", percent: true }, { key: "turnover", name: "Turnover · reported" },
];
const rowSeries = ["equity_curve", "benchmark_curve", "drawdown", "underwater", "monthly_returns", "trades"];
function ModelMonteCarlo({ runId, available }: { runId: string; available: boolean }) {
  const [jobId, setJobId] = useState(""), [starting, setStarting] = useState(false), [feedback, setFeedback] = useState<{ failed: boolean; message: string } | null>(null);
  const locked = useRef(false), mounted = useRef(true), feedbackRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  useEffect(() => { if (feedback) feedbackRef.current?.focus({ preventScroll: true }); }, [feedback]);
  const job = useQuery({ queryKey: ["model-lab", "monte-carlo", jobId, runId], queryFn: async () => {
    const { data } = await api.get(`/model-lab/monte-carlo/${encodeURIComponent(jobId)}`);
    if (!labObject(data) || data.job_id !== jobId || data.run_id !== runId || typeof data.status !== "string" || !data.status.trim()) throw new Error("Unreadable job");
    if (labComplete(data.status)) {
      if (!labObject(data.result)) throw new Error("Unreadable result");
      if (data.result.confidence_cones != null && (!Array.isArray(data.result.confidence_cones) || data.result.confidence_cones.some(row => !labObject(row)))) throw new Error("Unreadable cone");
      for (const key of ["terminal_wealth", "worst_case_drawdown"]) if (data.result[key] != null && !labObject(data.result[key])) throw new Error("Unreadable result fields");
    }
    return data;
  }, enabled: Boolean(jobId) && available, retry: false, refetchOnWindowFocus: false, refetchInterval: query => available && query.state.status !== "error" && labPending(query.state.data?.status) ? 2500 : false });
  const data = job.isError ? undefined : job.data, result = data && labComplete(data.status) ? data.result as LabRow : undefined;
  const unresolved = Boolean(jobId && (!data || labPending(data.status) || !["succeeded", "completed", "done", "failed"].includes(String(data.status))));
  const start = async () => {
    if (locked.current || unresolved || !available) return;
    locked.current = true; setStarting(true); setJobId(""); setFeedback(null);
    try {
      const { data } = await api.post(`/model-lab/runs/${encodeURIComponent(runId)}/monte-carlo`, { paths: 1000, method: "bootstrap", block_size: 20 });
      if (!labObject(data) || typeof data.job_id !== "string" || !data.job_id.trim() || data.run_id !== runId || typeof data.status !== "string" || !data.status.trim()) throw new Error("Unconfirmed job");
      if (mounted.current) { setJobId(data.job_id); setFeedback({ failed: false, message: `Monte Carlo job recorded · ${data.job_id}. Checks do not submit another simulation.` }); }
    } catch { if (mounted.current) setFeedback({ failed: true, message: "Monte Carlo submission failed or could not be confirmed. Processing may continue on the host. Check host job state before manually retrying. No previous result is shown; the request will not automatically repeat." }); }
    finally { locked.current = false; if (mounted.current) setStarting(false); }
  };
  const cones = Array.isArray(result?.confidence_cones) ? result.confidence_cones as LabRow[] : [];
  const sourceMissing = result?.source === "none" || result?.paths === 0;
  const probability = result?.probability_of_profit;
  const probabilityValid = labFinite(probability) && probability >= 0 && probability <= 1;
  return <section aria-label="Monte Carlo Robustness" className={labPanel}><div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><h2 className="text-base">Monte Carlo Robustness</h2><div className="flex min-w-0 flex-wrap gap-3"><button className={labControl} disabled={starting || unresolved || !available} onClick={() => void start()}>{starting ? "Submitting Monte Carlo…" : "Run MC"}</button>{jobId && <button className={labControl} disabled={job.isFetching} onClick={() => void job.refetch()}>{job.isFetching ? "Checking Monte Carlo…" : "Refresh Monte Carlo status"}</button>}</div></div>
    <p className="text-terminal-muted">Requests 1,000 bootstrap paths. The host derives path length from the source observations; no fixed future date or 252-session horizon is assumed. Status is reported by the host; progress percentages are not supplied.</p>
    {feedback && <p ref={feedbackRef} tabIndex={-1} role={feedback.failed ? "alert" : "status"} className={feedback.failed ? "text-terminal-neg" : ""}>{feedback.message}</p>}
    {jobId && <p>Job: {jobId} · status: {data ? labText(data.status) : job.isPending ? "Loading" : "Unavailable"}</p>}
    {job.isError && <p role="alert" className="text-terminal-neg">Monte Carlo retrieval failed or returned mismatched/unreadable data. Automatic checks stopped. Refresh this job before starting another; no previous result is shown.</p>}
    {data && labPending(data.status) && <p role="status">Simulation queued or processing. Checks continue without repeating the submission; no completed result is shown.</p>}
    {data?.status === "failed" && <p role="status" className="text-terminal-neg">This simulation failed. No completed result is shown. Check host logs for diagnostics before manually retrying.</p>}
    {data && !labPending(data.status) && !labComplete(data.status) && data.status !== "failed" && <p role="status">No completed simulation is available for this reported status. Refresh manually to check again.</p>}
    {result && <>
      <dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-4">{[["Reported paths", modelNative(result.paths)], ["Method", labText(result.method)], ["Source", labText(result.source)], ["Probability of profit · reported", sourceMissing ? "Unavailable · no usable source" : probabilityValid ? labPercent(probability) : labFinite(probability) ? `${labNumber(probability)} · out of range (expected 0–1)` : "Not supplied"]].map(([label, value]) => <div key={label} className="min-w-0 rounded border border-terminal-border p-3"><dt className="text-terminal-muted">{label}</dt><dd className="mt-2 tabular-nums">{value}</dd></div>)}</dl>
      {!sourceMissing && <ModelObservationPanel title="Monte Carlo Confidence Cone" rows={cones} xKey="step" xLabel="Reported simulation step" lines={[{ key: "p5", name: "5th percentile" }, { key: "p25", name: "25th percentile" }, { key: "p50", name: "Median" }, { key: "p75", name: "75th percentile" }, { key: "p95", name: "95th percentile" }]}><p className="text-terminal-muted">Reported percentile lines, not stacked areas or a calibrated market forecast. Wealth currency is not supplied. Exact records preserve every returned field.</p></ModelObservationPanel>}
      {[{ key: "terminal_wealth", title: "Terminal Wealth", description: "Reported percentile and summary values; the service supplies no histogram buckets or currency." }, { key: "worst_case_drawdown", title: "Simulated Worst-case Drawdown", description: "Native reported drawdown fractions, not percentages or guarantees." }].map(group => <section key={group.key} aria-label={group.title} className={labPanel}><h3 className="text-base">{group.title}</h3><p className="text-terminal-muted">{group.description}</p>{sourceMissing ? <p>No usable simulation source was reported.</p> : !labObject(result[group.key]) || !Object.keys(result[group.key] as LabRow).length ? <p>No observations returned for this section.</p> : <LabReportTable name={`${group.title} records`} headers={["Reported field", "Native value"]} rows={Object.entries(result[group.key] as LabRow).map(([key, value]) => [key, modelNative(value)])} />}</section>)}
      <details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Complete Monte Carlo response</summary><pre className="whitespace-pre-wrap text-sm [overflow-wrap:anywhere]">{JSON.stringify(data, null, 2)}</pre></details>
    </>}
  </section>;
}
export function ModelLabRunReportPage() { const { runId = "" } = useParams(); return <ModelRunView key={runId} runId={runId} />; }
function ModelRunView({ runId }: { runId: string }) {
  const [view, setView] = useState<"summary" | "robustness">("summary");
  const query = useQuery({ queryKey: ["model-lab", "report", runId], queryFn: async () => {
    const data: unknown = await getModelRunReport(runId);
    if (!labObject(data) || data.run_id !== runId || typeof data.status !== "string" || !data.status.trim() || !labObject(data.metrics) || !labObject(data.series)) throw new Error("Unreadable report");
    if (labComplete(data.status) && (typeof data.experiment_id !== "string" || !data.experiment_id.trim())) throw new Error("Missing experiment");
    for (const key of rowSeries) if (data.series[key] != null && (!Array.isArray(data.series[key]) || data.series[key].some(row => !labObject(row)))) throw new Error("Unreadable series");
    for (const key of ["rolling_sharpe_30", "rolling_sharpe_90"]) if (data.series[key] != null && (!Array.isArray(data.series[key]) || data.series[key].some(value => value !== null && typeof value !== "number"))) throw new Error("Unreadable rolling values");
    const histogram = data.series.returns_histogram;
    if (histogram != null && (!labObject(histogram) || !Array.isArray(histogram.bins) || !Array.isArray(histogram.counts))) throw new Error("Unreadable histogram");
    return data as LabRow & { status: string; metrics: LabRow; series: LabRow };
  }, enabled: Boolean(runId), retry: false, refetchOnWindowFocus: false, refetchInterval: value => value.state.status !== "error" && labPending(value.state.data?.status) ? 2500 : false });
  const report = query.isError ? undefined : query.data, completed = Boolean(report && labComplete(report.status));
  const rows = (key: string) => Array.isArray(report?.series[key]) ? report.series[key] as LabRow[] : [];
  const rolling30 = report?.series.rolling_sharpe_30 as unknown[] | undefined ?? [], rolling90 = report?.series.rolling_sharpe_90 as unknown[] | undefined ?? [];
  const rolling = Array.from({ length: Math.max(rolling30.length, rolling90.length) }, (_, index) => ({ index, sharpe30: rolling30[index], sharpe90: rolling90[index] }));
  const histogram = report?.series.returns_histogram as { bins: unknown[]; counts: unknown[] } | undefined;
  const histRows = Array.from({ length: Math.max(histogram?.bins.length ?? 0, histogram?.counts.length ?? 0) }, (_, i) => ({ bin: histogram?.bins[i], count: histogram?.counts[i] }));
  const drawdowns = rows("drawdown"), worst = drawdowns.filter(row => labFinite(row.value)).sort((a, b) => (a.value as number) - (b.value as number)).slice(0, 8);
  return <main aria-label="Model Lab run report workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <header className="space-y-3"><div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><div className="min-w-0 flex-1 basis-64 space-y-2"><h1 className="text-xl font-semibold text-terminal-accent">Model Lab / Report</h1><p className="text-terminal-muted">Identifier: {runId || "Not supplied"}</p></div><Link className={`${labControl} inline-flex items-center`} to="/backtesting/model-lab">All experiments</Link></div><div className="[&>div]:!text-sm"><InstallationWideLabNotice name="Model Lab" /></div></header>
    <section aria-label="Model report retrieval" className={labPanel}><div className="flex min-w-0 flex-wrap items-center justify-between gap-3"><h2 className="text-base">Reported status: {report ? labText(report.status) : runId && query.isPending ? "Loading" : "Unavailable"}</h2><div className="flex min-w-0 flex-wrap items-start gap-3"><button className={labControl} disabled={query.isFetching || !runId} onClick={() => void query.refetch()}>{query.isFetching ? "Refreshing report…" : "Refresh report"}</button>{report && <>{typeof report.experiment_id === "string" && report.experiment_id.trim() && <Link className={`${labControl} inline-flex items-center`} to={`/backtesting/model-lab/experiments/${encodeURIComponent(report.experiment_id)}`}>Experiment</Link>}<Link className={`${labControl} inline-flex items-center`} to={`/backtesting/model-lab/compare?runs=${encodeURIComponent(runId)}`}>Compare</Link>{completed && <LabTearSheet lab="model-lab" runId={runId} />}</>}</div></div><div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><details className="min-w-0 flex-1 basis-80"><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Report coverage and refresh behavior</summary><p className="text-terminal-muted">Checks every 2.5 seconds only for queued/running reports; errors stop automatic checks. Report caching, metric definitions, model/data provenance, costs and currency require functional verification.</p></details>{completed && <nav aria-label="Model report sections" className="flex min-w-0 flex-wrap gap-3">{(["summary", "robustness"] as const).map(item => <button key={item} className={labControl} aria-pressed={view === item} onClick={() => setView(item)}>{item === "summary" ? "Summary" : "Robustness"}</button>)}</nav>}</div></section>
    {!runId ? <p role="alert">No run identifier was supplied.</p> : query.isPending ? <p role="status">Loading model report…</p> : query.isError ? <p role="alert" className="rounded border border-terminal-neg p-3 text-terminal-neg">Report retrieval failed or returned mismatched/unreadable data. Refresh to retry; no previous metrics, plots or simulation results are shown.</p> : report && !completed ? <p role="status" className={labPanel}>{labPending(report.status) ? "This run is queued or processing. Checks continue without resubmitting the run." : "This run has no completed report. Partial fields are not presented as completed analysis."}</p> : report && <>
      {view === "summary" && <>
        <div className="grid min-w-0 items-start gap-4 xl:grid-cols-[minmax(0,1.6fr)_minmax(20rem,1fr)]"><LabSeriesPanel showPoints title="Equity vs Benchmark" defaultPlot series={[{ name: "Model equity", rows: rows("equity_curve") }, { name: "Benchmark equity", rows: rows("benchmark_curve") }]}><p className="text-terminal-muted">Native reported equity values. Currency/normalization is not supplied; exact-date alignment does not forward-fill missing values.</p></LabSeriesPanel>
          <section aria-label="Reported model metrics" className={labPanel}><h2 className="text-base">Reported metrics</h2>{!Object.keys(report.metrics).length ? <p>No metrics returned for this run.</p> : <dl className="grid min-w-0 gap-3 sm:grid-cols-2">{metrics.map(field => <div key={field.key} className="min-w-0 rounded border border-terminal-border p-3"><dt className="text-terminal-muted">{field.name}</dt><dd className="mt-2 text-lg tabular-nums">{field.percent ? labPercent(report.metrics[field.key]) : labNumber(report.metrics[field.key])}</dd></div>)}</dl>}<p className="text-terminal-muted">Finite reported values only; missing fields are not zero. Labelled percentages convert reported fractions. Metric names do not establish independently verified definitions.</p><details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">All reported metric fields</summary><LabReportTable name="All reported metrics" headers={["Metric key", "Native reported value"]} rows={Object.entries(report.metrics).map(([key, value]) => [key, modelNative(value)])} /></details></section>
        </div>
        <LabSeriesPanel showPoints title="Drawdown and Underwater" series={[{ name: "Drawdown", rows: rows("drawdown") }, { name: "Underwater", rows: rows("underwater") }]} />
        <ModelObservationPanel title="Rolling Sharpe 30/90" rows={rolling} xKey="index" xLabel="Returned observation index (zero-based)" lines={[{ key: "sharpe30", name: "Sharpe 30" }, { key: "sharpe90", name: "Sharpe 90" }]}><p className="text-terminal-muted">The service returns undated arrays; shared indices do not establish date alignment between windows.</p></ModelObservationPanel>
        <ModelMonthlyReturns rows={rows("monthly_returns")} />
        <ModelObservationPanel title="Returns Histogram" rows={histRows} xKey="bin" xLabel="Reported return bin center · fraction" lines={[{ key: "count", name: "Observation count" }]} bars canPlot={histRows.every(row => row.count == null || labFinite(row.count) && row.count >= 0)}><p className="text-terminal-muted">Bins are reported centers, not lower/upper boundaries. Missing counts remain missing; unequal bin/count arrays remain inspectable.</p></ModelObservationPanel>
        <section aria-label="Worst Drawdowns" className={labPanel}><h2 className="text-base">Worst Drawdowns</h2><p className="text-terminal-muted">Lowest eight finite reported drawdown observations, not independent episodes. Equal values retain source order; full observations remain above.</p>{!worst.length ? <p>No numeric drawdown observations returned.</p> : <LabReportTable name="Worst drawdown records" headers={["Date · reported", "Drawdown · %"]} rows={worst.map(row => [labText(row.date), labPercent(row.value)])} />}</section>
        <section aria-label="Trades" className={labPanel}><h2 className="text-base">Trades</h2><p className="text-terminal-muted">Complete returned execution fields, including fractional quantity and extra metadata. Currency is not inferred.</p><ModelRecords name="Trade records" rows={rows("trades")} /></section>
        <ModelRiskReturn metrics={report.metrics} />
        <details className={labPanel}><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Complete reported data</summary><pre className="whitespace-pre-wrap text-sm [overflow-wrap:anywhere]">{JSON.stringify(report, null, 2)}</pre></details>
      </>}
    </>}
    <div hidden={!completed || view !== "robustness"}><ModelMonteCarlo runId={runId} available={completed} /></div>
  </main>;
}
