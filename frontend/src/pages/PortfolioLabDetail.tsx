import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getPortfolioDefinition, listStrategyBlends, runPortfolioDefinition } from "../api/client";
import { labControl, labPanel, labText, refreshLabRegistry } from "../components/labs/LabAuthoring";
import { LabReportHeader, LabTearSheet, labComplete, labObject, labPending } from "../components/labs/PortfolioLabReportUI";

export function PortfolioLabDetailPage() { const { id = "" } = useParams(); return <PortfolioDefinitionView key={id} id={id} />; }
function PortfolioDefinitionView({ id }: { id: string }) {
  const client = useQueryClient(), [blendId, setBlendId] = useState("");
  const [submitting, setSubmitting] = useState(false), [feedback, setFeedback] = useState<{ failed: boolean; message: string; runId?: string } | null>(null);
  const locked = useRef(false), mounted = useRef(true), feedbackRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  useEffect(() => { if (feedback) feedbackRef.current?.focus({ preventScroll: true }); }, [feedback]);
  const definition = useQuery({ queryKey: ["portfolio-lab", "portfolio", id], queryFn: async () => {
    const data = await getPortfolioDefinition(id);
    if (!data || data.id !== id || !Array.isArray(data.runs) || data.runs.some(run => !run || typeof run.run_id !== "string" || !run.run_id.trim() || typeof run.status !== "string")) throw new Error("Unreadable definition");
    return data;
  }, enabled: Boolean(id), retry: false, refetchInterval: query => query.state.status !== "error" && query.state.data?.runs.some(run => labPending(run.status)) ? 2500 : false });
  const blends = useQuery({ queryKey: ["portfolio-lab", "blends"], queryFn: async () => {
    const rows = await listStrategyBlends();
    if (!Array.isArray(rows) || rows.some(row => !row || typeof row.id !== "string" || !row.id.trim())) throw new Error("Unreadable blends");
    return rows;
  }, retry: false });
  const data = definition.isError ? undefined : definition.data, available = blends.isError ? [] : blends.data ?? [];
  const unavailableSelection = Boolean(blendId && !available.some(row => row.id === blendId));
  const submit = async () => {
    if (locked.current || !data || unavailableSelection) return;
    locked.current = true; setSubmitting(true); setFeedback(null);
    try {
      const result = await runPortfolioDefinition(id, blendId ? { blend_id: blendId } : {});
      if (!result || typeof result.run_id !== "string" || !result.run_id.trim() || result.portfolio_id !== id || typeof result.status !== "string") throw new Error("Unconfirmed run");
      if (mounted.current) { setFeedback({ failed: false, message: `Run recorded · status: ${result.status}. This is a lab simulation, not a holding or broker order.`, runId: result.run_id }); refreshLabRegistry(client, ["portfolio-lab", "portfolio", id]); }
    } catch { if (mounted.current) { setFeedback({ failed: true, message: "Run submission failed or could not be confirmed. Processing may continue on the host. Refresh run history before manually retrying; this page does not resubmit automatically." }); refreshLabRegistry(client, ["portfolio-lab", "portfolio", id]); } }
    finally { locked.current = false; if (mounted.current) setSubmitting(false); }
  };
  return <main aria-label="Portfolio Lab definition workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <LabReportHeader title="Portfolio Lab / Portfolio" identifier={id} />
    <div className="flex flex-wrap items-center gap-3"><button className={labControl} disabled={definition.isFetching || !id} onClick={() => void definition.refetch()}>{definition.isFetching ? "Refreshing definition…" : "Refresh definition and runs"}</button><p className="text-terminal-muted">Checks every 2.5 seconds only while returned runs are queued/running; errors stop automatic checks.</p></div>
    {!id ? <p role="alert">No definition identifier was supplied.</p> : definition.isPending ? <p role="status">Loading portfolio definition…</p> : definition.isError ? <p role="alert" className="text-terminal-neg">Definition retrieval failed or returned mismatched/unreadable data. Refresh to retry; no previous definition or run history is shown.</p> : data && <>
      <section aria-label="Reported portfolio definition" className={labPanel}><h2 className="text-base text-terminal-accent">{labText(data.name)}</h2><p className="whitespace-pre-wrap">{labText(data.description)}</p><dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-4">{[["Weighting method", data.weighting_method], ["Rebalance frequency", data.rebalance_frequency], ["Start date", data.start_date], ["End date", data.end_date], ["Benchmark", data.benchmark_symbol]].map(([label, value]) => <div key={label!} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1">{labText(value)}</dd></div>)}</dl><details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Saved universe and constraints</summary><pre className="min-w-0 whitespace-pre-wrap text-sm [overflow-wrap:anywhere]">{JSON.stringify({ universe: labObject(data.universe_json) ? data.universe_json : null, constraints: labObject(data.constraints_json) ? data.constraints_json : null }, null, 2)}</pre></details></section>
      <section aria-label="Portfolio run submission" className={labPanel}><h2 className="text-base">Run saved definition</h2><p className="text-terminal-muted">Submit one explicit simulation using this definition and the selected saved blend. No broker or Portfolio/Paper holding is changed. The host may keep processing after a request timeout; limits and model correctness are not established by this form.</p>
        <div className="flex min-w-0 flex-wrap items-end gap-3"><label className="min-w-0 flex-1 basis-64 space-y-1"><span className="block">Strategy blend</span><select className={`${labControl} w-full`} disabled={submitting} value={blendId} onChange={event => setBlendId(event.target.value)}><option value="">No blend (single strategy baseline)</option>{unavailableSelection && <option value={blendId}>Unavailable selection · {blendId}</option>}{available.map(row => <option key={row.id} value={row.id}>{labText(row.name)}</option>)}</select></label><button className={labControl} disabled={submitting || unavailableSelection} onClick={() => void submit()}>{submitting ? "Submitting run…" : "Run Portfolio"}</button><button className={labControl} disabled={blends.isFetching || submitting} onClick={() => void blends.refetch()}>{blends.isFetching ? "Refreshing blend choices…" : "Refresh blend choices"}</button></div>
        <p>Selected blend: {blendId ? `${labText(available.find(row => row.id === blendId)?.name)} · ${blendId}` : "Single strategy baseline"}</p>{blends.isError && <p role="alert" className="text-terminal-neg">Blend choices could not be retrieved. No previous choices are shown; the baseline remains available.</p>}{unavailableSelection && <p role="status">The selected blend is unavailable in the current read. Choose the baseline or refresh before submitting.</p>}
      </section>
      <section aria-label="Portfolio run history" className={labPanel}><h2 className="text-base">Run History</h2><p className="text-terminal-muted">Service-returned order. Status and timestamps are reported metadata, not independent model approval.</p>{!data.runs.length ? <p role="status">No runs yet.</p> : <ul className="space-y-3">{data.runs.map((run, index) => <li key={`${run.run_id}-${index}`} className="min-w-0 space-y-3 rounded border border-terminal-border p-3"><div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><h3 className="min-w-0 flex-1 basis-64">Run: {run.run_id}</h3><span>Status: {labText(run.status)}</span></div><p className="text-terminal-muted">Started: {labText(run.started_at)} · finished: {labText(run.finished_at)}</p>{run.error && <p className="text-terminal-neg">The service reported a run error. Check host logs for diagnostic details.</p>}<div className="flex flex-wrap items-start gap-3"><Link className={`${labControl} inline-flex items-center`} to={`/equity/portfolio/lab/runs/${encodeURIComponent(run.run_id)}`}>Report · {run.run_id}</Link>{labComplete(run.status) && <LabTearSheet runId={run.run_id} />}</div></li>)}</ul>}</section>
    </>}
    {feedback && <section aria-label="Run request feedback" className={labPanel}><p ref={feedbackRef} tabIndex={-1} role={feedback.failed ? "alert" : "status"} className={feedback.failed ? "text-terminal-neg" : "text-terminal-text"}>{feedback.message}</p>{feedback.runId && <Link className={`${labControl} inline-flex items-center`} to={`/equity/portfolio/lab/runs/${encodeURIComponent(feedback.runId)}`}>Open submitted run report</Link>}</section>}
  </main>;
}
