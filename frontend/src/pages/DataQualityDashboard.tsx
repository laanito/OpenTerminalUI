import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";

type DataIssue = { level: string; type: string; message: string };
type Health = { status: string; timestamp: string; metrics: { stale_symbols: number; missing_bars_24h: number; outliers_detected: number }; issues: DataIssue[] };
type BackfillTask = { task: string; status: string; progress: number };
const object = (value: unknown): value is Record<string, unknown> => Boolean(value) && typeof value === "object" && !Array.isArray(value);
const finite = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
function healthResponse(value: unknown): Health {
  if (!object(value) || typeof value.status !== "string" || typeof value.timestamp !== "string" || !object(value.metrics) || ![value.metrics.stale_symbols, value.metrics.missing_bars_24h, value.metrics.outliers_detected].every(finite) || !Array.isArray(value.issues) || !value.issues.every(row => object(row) && [row.level, row.type, row.message].every(item => typeof item === "string"))) throw new Error("Invalid health response");
  return value as Health;
}
function backfillResponse(value: unknown): BackfillTask[] {
  if (!Array.isArray(value) || !value.every(row => object(row) && typeof row.task === "string" && typeof row.status === "string" && finite(row.progress) && row.progress >= 0 && row.progress <= 100)) throw new Error("Invalid backfill response");
  return value;
}
function failure(error: unknown) {
  return object(error) && object(error.response) && error.response.status === 403 ? "Administrator access required. No reference values are shown." : "Reference response unavailable. Refresh to retry; no previous values are shown.";
}
const button = "min-h-11 rounded border border-terminal-border px-3 text-sm disabled:opacity-50";
export function DataQualityDashboard() {
  const health = useQuery({ queryKey: ["admin-data-quality-health"], retry: false, staleTime: 0, gcTime: 0, queryFn: async ({ signal }) => healthResponse((await api.get("/admin/data-quality/health", { signal })).data) });
  const backfill = useQuery({ queryKey: ["admin-data-quality-backfill"], retry: false, staleTime: 0, gcTime: 0, queryFn: async ({ signal }) => backfillResponse((await api.get("/admin/data-quality/backfill-status", { signal })).data) });
  const report = health.isError ? null : health.data;
  const tasks = backfill.isError ? null : backfill.data;
  return <main aria-label="Data quality reference workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere] md:p-4">
    <header><h1 className="text-xl font-semibold text-terminal-accent">Data Quality</h1><p className="mt-2 text-terminal-muted">Administrator-only reference responses from the retained data-quality endpoints.</p></header>
    <aside aria-label="Reference data notice" className="rounded border border-terminal-warn p-3 leading-6"><h2 className="text-base text-terminal-warn">Example data · not measured system health</h2><p className="mt-2">These endpoints currently return fixed example metrics, issues and backfill tasks. Their timestamps and progress do not verify feed freshness, incidents or running jobs. Refresh only retrieves the reference response.</p></aside>
    <section aria-label="Reference health response" className="min-w-0 rounded border border-terminal-border bg-terminal-panel p-3">
      <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Reference health response</h2><button className={button} disabled={health.isFetching} onClick={() => void health.refetch()}>{health.isFetching ? "Retrieving health example…" : "Refresh health example"}</button></div>
      {health.isError ? <p role="alert" className="mt-3 text-terminal-neg">{failure(health.error)}</p> : health.isPending ? <p role="status" className="mt-3">Loading health example…</p> : report ? <>
        <p className="my-3 text-terminal-muted">Example status: {report.status}. Response timestamp: {report.timestamp}.</p>
        <dl className="grid min-w-0 gap-3 sm:grid-cols-3">{[["Stale symbols · example", report.metrics.stale_symbols], ["Missing bars (24h) · example", report.metrics.missing_bars_24h], ["Outliers · example", report.metrics.outliers_detected]].map(([label, value]) => <div key={label} className="min-w-0 rounded border border-terminal-border p-3"><dt className="text-terminal-muted">{label}</dt><dd className="mt-2 text-xl tabular-nums">{Number(value).toLocaleString()}</dd></div>)}</dl>
        <h3 className="mb-3 mt-4 text-base">Example issues</h3>
        {!report.issues.length ? <p className="text-terminal-muted">No example issues returned. This is not a system health check.</p> : <ul className="space-y-3">{report.issues.map((issue, i) => <li key={i} className="min-w-0 rounded border border-terminal-border p-3"><div className="flex flex-wrap gap-x-3 gap-y-1"><h4>{issue.type}</h4><span className="text-terminal-muted">Example severity: {issue.level}</span></div><p className="mt-2 leading-6">{issue.message}</p></li>)}</ul>}
      </> : null}
    </section>
    <section aria-label="Reference backfill response" className="min-w-0 rounded border border-terminal-border bg-terminal-panel p-3">
      <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Example backfill tasks</h2><button className={button} disabled={backfill.isFetching} onClick={() => void backfill.refetch()}>{backfill.isFetching ? "Retrieving backfill example…" : "Refresh backfill example"}</button></div>
      {backfill.isError ? <p role="alert" className="mt-3 text-terminal-neg">{failure(backfill.error)}</p> : backfill.isPending ? <p role="status" className="mt-3">Loading backfill example…</p> : !tasks?.length ? <p className="mt-3 text-terminal-muted">No example tasks returned. This does not establish whether jobs are running.</p> : <ul className="mt-3 grid min-w-0 gap-3 lg:grid-cols-2">{tasks.map((task, i) => <li key={i} className="min-w-0 rounded border border-terminal-border p-3"><h3>{task.task}</h3><p className="my-2 text-terminal-muted">Example status: {task.status} · {task.progress}%</p><progress aria-label={`${task.task} example progress`} className="h-3 w-full accent-terminal-accent" value={task.progress} max={100} /></li>)}</ul>}
    </section>
  </main>;
}
