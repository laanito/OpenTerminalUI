import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getModelExperiment, getModelRunStatus, runModelExperiment, runModelParamSweep, runModelWalkForward, type ExperimentDetail } from "../api/client";
import { InstallationWideLabNotice } from "../components/labs/InstallationWideLabNotice";
import { LabField, labControl, labNumber, labPanel, labText, refreshLabRegistry } from "../components/labs/LabAuthoring";
import { LabReportTable, LabTearSheet, labComplete, labObject, labPending, type LabRow } from "../components/labs/PortfolioLabReportUI";

type Action = "run" | "walk-forward" | "sweep";
type Feedback = { action: Action; failed: boolean; message: string; runId?: string };
const actionName = { run: "Run", "walk-forward": "Walk-Forward", sweep: "Parameter Sweep" };
const nativeValue = (value: unknown) => value === null || value === undefined ? "Not supplied" : typeof value === "number" ? labNumber(value) : typeof value === "string" ? labText(value) : JSON.stringify(value);
const fieldNames: Record<string, string> = { fold: "Fold", start_index: "Start observation index", end_index: "End observation index", in_sample_sharpe: "In-sample Sharpe", out_sample_sharpe: "Out-of-sample Sharpe", in_sample_return: "In-sample return · fraction", out_sample_return: "Out-of-sample return · fraction", params: "Parameters", status: "Reported status", total_return: "Total return · fraction", sharpe: "Sharpe", max_drawdown: "Maximum drawdown · fraction", calmar: "Calmar", avg_in_sample_sharpe: "Average in-sample Sharpe", avg_out_sample_sharpe: "Average out-of-sample Sharpe", degradation: "Sharpe degradation" };
function NativeRecords({ name, rows }: { name: string; rows: LabRow[] }) {
  const keys = [...new Set(rows.flatMap(row => Object.keys(row)))];
  return rows.length && keys.length ? <LabReportTable name={name} headers={keys.map(key => fieldNames[key] || key)} rows={rows.map(row => keys.map(key => nativeValue(row[key])))} /> : <p>No records returned for this section.</p>;
}
function validGrid(text: string, bound: string) {
  const max = Number(bound);
  if (!bound.trim() || !Number.isInteger(max) || max < 1 || max > 96) throw new Error("Maximum combinations must be a whole number from 1 to 96.");
  let parsed: unknown;
  try { parsed = JSON.parse(text); } catch { throw new Error("Parameter grid must contain valid JSON."); }
  if (!labObject(parsed) || !Object.keys(parsed).length) throw new Error("Parameter grid must be a non-empty JSON object of parameter arrays.");
  let combinations = 1;
  for (const [key, values] of Object.entries(parsed)) {
    if (!key.trim() || !Array.isArray(values) || !values.length || values.some(value => !["string", "number", "boolean"].includes(typeof value) || (typeof value === "number" && !Number.isFinite(value)))) throw new Error("Each parameter needs a non-empty array of finite numbers, strings or booleans.");
    combinations *= values.length;
    if (combinations > max) throw new Error("The parameter grid exceeds the selected maximum combinations. Reduce the grid or raise the bound (up to 96).");
  }
  return { grid: parsed as Record<string, Array<number | string | boolean>>, max_combinations: max };
}
function ModelRunRecord({ experimentId, run }: { experimentId: string; run: ExperimentDetail["runs"][number] }) {
  const status = useQuery({ queryKey: ["model-lab", "run-status", experimentId, run.id], queryFn: async () => {
    const result = await getModelRunStatus(run.id);
    if (!result || result.run_id !== run.id || result.experiment_id !== experimentId || typeof result.status !== "string" || !result.status.trim()) throw new Error("Unreadable run status");
    return result;
  }, enabled: labPending(run.status), retry: false, refetchOnWindowFocus: false, refetchInterval: query => query.state.status !== "error" && labPending(query.state.data?.status) ? 2500 : false });
  // Initial completed records need no status fetch; a refreshed history is authoritative.
  const record = labPending(run.status) ? status.isError ? null : status.data ?? run : run;
  return <li className="min-w-0 space-y-3 rounded border border-terminal-border p-3"><div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><h3 className="min-w-0 flex-1 basis-64">Run: {run.id}</h3><span>Status: {record ? labText(record.status) : "Unavailable"}</span></div>
    {record && <p className="text-terminal-muted">Started: {labText(record.started_at)} · finished: {labText(record.finished_at)}</p>}
    {record?.error && <p className="text-terminal-neg">The service reported a run error. Check host logs for diagnostic details.</p>}
    {status.isError && labPending(run.status) && <p role="alert" className="text-terminal-neg">Run status could not be retrieved or matched. Automatic checks stopped; refresh manually.</p>}
    <div className="flex min-w-0 flex-wrap items-start gap-3"><Link className={`${labControl} inline-flex items-center`} to={`/backtesting/model-lab/runs/${encodeURIComponent(run.id)}`}>Report · {run.id}</Link>{labPending(run.status) && <button className={labControl} disabled={status.isFetching} onClick={() => void status.refetch()}>{status.isFetching ? "Checking run status…" : `Refresh status · ${run.id}`}</button>}{record && labComplete(record.status) && <LabTearSheet lab="model-lab" runId={run.id} />}</div>
  </li>;
}
export function ModelLabExperimentDetailPage() { const { id = "" } = useParams(); return <ModelExperimentView key={id} id={id} />; }
function ModelExperimentView({ id }: { id: string }) {
  const client = useQueryClient(), [train, setTrain] = useState("252"), [test, setTest] = useState("63"), [grid, setGrid] = useState('{"short_window":[10,20],"long_window":[50,100]}'), [max, setMax] = useState("16");
  const [active, setActive] = useState<Action | null>(null), [feedback, setFeedback] = useState<Feedback | null>(null);
  const [walkResult, setWalkResult] = useState<LabRow | null>(null), [sweepResult, setSweepResult] = useState<LabRow | null>(null);
  const locked = useRef(false), mounted = useRef(true), feedbackRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  useEffect(() => { if (feedback) feedbackRef.current?.focus({ preventScroll: true }); }, [feedback]);
  const experiment = useQuery({ queryKey: ["model-lab", "experiment", id], queryFn: async () => {
    const data = await getModelExperiment(id);
    if (!data || data.id !== id || !Array.isArray(data.runs) || data.runs.some(run => !run || typeof run.id !== "string" || !run.id.trim() || typeof run.status !== "string" || !run.status.trim())) throw new Error("Unreadable experiment");
    return data;
  }, enabled: Boolean(id), retry: false, refetchOnWindowFocus: false });
  const data = experiment.isError ? undefined : experiment.data;
  const submit = async (action: Action) => {
    if (locked.current || !data) return;
    if (action === "walk-forward") setWalkResult(null);
    if (action === "sweep") setSweepResult(null);
    let payload: ReturnType<typeof validGrid> | undefined;
    try {
      if (action === "walk-forward" && (!train.trim() || !test.trim() || !Number.isInteger(Number(train)) || Number(train) < 30 || Number(train) > 2520 || !Number.isInteger(Number(test)) || Number(test) < 10 || Number(test) > 504)) throw new Error("Use whole train days from 30 to 2520 and test days from 10 to 504. Your draft is kept.");
      if (action === "sweep") payload = validGrid(grid, max);
    } catch (error) { setFeedback({ action, failed: true, message: error instanceof Error ? error.message : "Check the input fields." }); return; }
    locked.current = true; setActive(action); setFeedback(null);
    try {
      const result: unknown = action === "run" ? await runModelExperiment(id) : action === "walk-forward" ? await runModelWalkForward(id, { train_window_days: Number(train), test_window_days: Number(test) }) : await runModelParamSweep(id, payload!);
      if (!labObject(result)) throw new Error("Unconfirmed result");
      if (action === "run" && (typeof result.run_id !== "string" || !result.run_id.trim() || typeof result.status !== "string" || !result.status.trim())) throw new Error("Unconfirmed run");
      if (action === "walk-forward" && (result.experiment_id !== id || typeof result.run_id !== "string" || !result.run_id.trim() || !labObject(result.validation) || !Array.isArray(result.validation.folds) || result.validation.folds.some(row => !labObject(row)) || !labObject(result.validation.summary))) throw new Error("Unreadable validation");
      if (action === "sweep" && (result.experiment_id !== id || !Array.isArray(result.results) || result.results.some(row => !labObject(row)))) throw new Error("Unreadable sweep");
      if (!mounted.current) return;
      if (action === "walk-forward") setWalkResult(result);
      if (action === "sweep") setSweepResult(result);
      setFeedback({ action, failed: false, message: action === "run" ? `Run recorded · status: ${labText(result.status)}. Open its report or inspect run history for progress.` : `${actionName[action]} response received. Inspect the reported observations below; this does not establish model validity.`, runId: typeof result.run_id === "string" ? result.run_id : undefined });
    } catch { if (mounted.current) setFeedback({ action, failed: true, message: `${actionName[action]} request failed or could not be confirmed. Processing may continue on the host. Your inputs are kept; inspect run history before manually retrying. No request is automatically repeated.` }); }
    finally { locked.current = false; if (mounted.current) { setActive(null); refreshLabRegistry(client, ["model-lab", "experiment", id]); } }
  };
  const walkValidation = walkResult?.validation as LabRow | undefined;
  return <main aria-label="Model Lab experiment workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <header className="space-y-3"><div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><div className="min-w-0 flex-1 basis-64 space-y-2"><h1 className="text-xl font-semibold text-terminal-accent">Model Lab / Experiment</h1><p className="text-terminal-muted">Identifier: {id || "Not supplied"}</p></div><Link className={`${labControl} inline-flex items-center`} to="/backtesting/model-lab">All experiments</Link></div><div className="[&>div]:!text-sm"><InstallationWideLabNotice name="Model Lab" /></div></header>
    <div className="flex min-w-0 flex-wrap items-center gap-3"><button className={labControl} disabled={experiment.isFetching || !id} onClick={() => void experiment.refetch()}>{experiment.isFetching ? "Refreshing experiment…" : "Refresh experiment and runs"}</button><p className="text-terminal-muted">Pending run statuses check every 2.5 seconds; errors and completed statuses stop automatic checks.</p></div>
    {!id ? <p role="alert">No experiment identifier was supplied.</p> : experiment.isPending ? <p role="status">Loading experiment…</p> : experiment.isError ? <p role="alert" className="text-terminal-neg">Experiment retrieval failed or returned mismatched/unreadable data. Refresh to retry; no previous experiment, run history or results are shown.</p> : data && <>
      <section aria-label="Saved model experiment" className={labPanel}><div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><h2 className="min-w-0 flex-1 basis-64 text-base text-terminal-accent">{labText(data.name)}</h2><button className={labControl} disabled={Boolean(active)} onClick={() => void submit("run")}>{active === "run" ? "Submitting run…" : "Run"}</button></div><p className="whitespace-pre-wrap">{labText(data.description)}</p><dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-4">{[["Model key", data.model_key], ["Benchmark", data.benchmark_symbol], ["Start date", data.start_date], ["End date", data.end_date], ["Tags", Array.isArray(data.tags) ? data.tags.join(", ") : null], ["Created · reported", data.created_at]].map(([label, value]) => <div key={label!} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1 whitespace-pre-wrap">{labText(value)}</dd></div>)}</dl><p className="text-terminal-muted">Run submits a lab simulation using the saved configuration; it does not place a broker order. Model support and data coverage require host verification.</p><details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Saved universe, parameters and costs</summary><pre className="min-w-0 whitespace-pre-wrap text-sm [overflow-wrap:anywhere]">{JSON.stringify({ universe: data.universe_json ?? null, parameters: data.params_json ?? null, costs: data.cost_model_json ?? null }, null, 2)}</pre></details></section>
      <div className="grid min-w-0 items-start gap-4 xl:grid-cols-2">
        <section aria-label="Walk-Forward controls" className={labPanel}><h2 className="text-base">Walk-Forward</h2><p className="text-terminal-muted">Submit train/test settings for the host's validation. The response is research evidence, not proof of future performance.</p><form noValidate className="space-y-3" onSubmit={event => { event.preventDefault(); void submit("walk-forward"); }}><fieldset disabled={Boolean(active)} className="grid min-w-0 gap-3 sm:grid-cols-2"><LabField label="Train days · whole number"><input className={`${labControl} w-full`} type="number" min="30" max="2520" step="1" value={train} onChange={event => setTrain(event.target.value)} /></LabField><LabField label="Test days · whole number"><input className={`${labControl} w-full`} type="number" min="10" max="504" step="1" value={test} onChange={event => setTest(event.target.value)} /></LabField></fieldset><button className={labControl} disabled={Boolean(active)}>{active === "walk-forward" ? "Waiting for Walk-Forward…" : "Run Walk-Forward"}</button></form></section>
        <section aria-label="Parameter Sweep controls" className={labPanel}><h2 className="text-base">Parameter Sweep</h2><form noValidate className="space-y-3" onSubmit={event => { event.preventDefault(); void submit("sweep"); }}><fieldset disabled={Boolean(active)} className="grid min-w-0 gap-3"><LabField label="Parameter grid JSON"><textarea spellCheck={false} className={`${labControl} min-h-32 w-full font-mono`} value={grid} onChange={event => setGrid(event.target.value)} /></LabField><LabField label="Maximum combinations · whole number"><input className={`${labControl} w-full`} type="number" min="1" max="96" step="1" value={max} onChange={event => setMax(event.target.value)} /></LabField></fieldset><p className="text-terminal-muted">Each parameter is a non-empty array of numbers, strings or booleans. Every combination submits a simulation; the grid must fit the selected bound (1–96). Model and cost assumptions require host verification.</p><button className={labControl} disabled={Boolean(active)}>{active === "sweep" ? "Waiting for Parameter Sweep…" : "Run Sweep"}</button></form></section>
      </div>
    </>}
    {active && <p role="status">{actionName[active]} request in progress. Processing can continue after a network timeout; controls wait for this request to finish.</p>}
    {feedback && <section aria-label="Model request feedback" className={labPanel}><p ref={feedbackRef} tabIndex={-1} role={feedback.failed ? "alert" : "status"} className={feedback.failed ? "text-terminal-neg" : "text-terminal-text"}>{actionName[feedback.action]} · {feedback.message}</p>{feedback.runId && <Link className={`${labControl} inline-flex items-center`} to={`/backtesting/model-lab/runs/${encodeURIComponent(feedback.runId)}`}>Open submitted run report</Link>}</section>}
    {data && <>
      {walkResult && walkValidation && <section aria-label="Walk-Forward response" className={labPanel}><h2 className="text-base">Walk-Forward response</h2><p>Run: {labText(walkResult.run_id)} · train days: {nativeValue(walkResult.train_window_days)} · test days: {nativeValue(walkResult.test_window_days)}</p><p className="text-terminal-muted">Native reported values; return fields are fractions, not percentages. No independent re-training or validation is established here.</p><LabReportTable name="Walk-Forward summary" headers={["Reported field", "Native value"]} rows={Object.entries(walkValidation.summary as LabRow).map(([key, value]) => [fieldNames[key] || key, nativeValue(value)])} /><NativeRecords name="Walk-Forward folds" rows={walkValidation.folds as LabRow[]} /><details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Complete Walk-Forward response</summary><pre className="whitespace-pre-wrap text-sm [overflow-wrap:anywhere]">{JSON.stringify(walkResult, null, 2)}</pre></details></section>}
      {sweepResult && <section aria-label="Parameter Sweep response" className={labPanel}><h2 className="text-base">Parameter Sweep response</h2><p>Reported combinations: {nativeValue(sweepResult.total_combinations)}</p><p className="text-terminal-muted">Native reported values; return and drawdown fields are fractions. Ranking and any reported best result come from the host, not independent validation.</p><NativeRecords name="Sweep observations" rows={sweepResult.results as LabRow[]} /><details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Complete Parameter Sweep response</summary><pre className="whitespace-pre-wrap text-sm [overflow-wrap:anywhere]">{JSON.stringify(sweepResult, null, 2)}</pre></details></section>}
      <section aria-label="Model run history" className={labPanel}><h2 className="text-base">Runs</h2><p className="text-terminal-muted">Service-returned order. Status and timestamps are reported metadata, not model approval. Sweep sub-jobs may not be listed in this history.</p>{!data.runs.length ? <p role="status">No runs recorded for this experiment.</p> : <ul className="space-y-3">{data.runs.map((run, index) => <ModelRunRecord key={`${run.id}-${index}`} experimentId={id} run={run} />)}</ul>}</section>
    </>}
  </main>;
}
