import { useEvents } from "../../hooks/useStocks";

export function EventCalendar() {
  const query = useEvents();
  const rows = Array.isArray(query.data) ? query.data.filter(row => row && typeof row.date === "string" && typeof row.ticker === "string" && typeof row.event === "string") : [];
  return <section aria-label="Legacy event calendar" className="min-w-0 rounded border border-terminal-border bg-terminal-panel p-3">
    <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Upcoming Events</h2><button className="min-h-11 rounded border border-terminal-border px-3 text-sm disabled:opacity-50" disabled={query.isFetching} onClick={() => void query.refetch()}>{query.isFetching ? "Checking events…" : "Refresh events"}</button></div>
    <p className="my-3 text-sm text-terminal-muted">The retained calendar endpoint has no connected live source. Use the separate earnings panel for returned earnings dates.</p>
    {query.isError ? <p role="alert" className="text-terminal-neg">Legacy calendar unavailable. Refresh to retry; no previous events are shown.</p> : query.isPending ? <p role="status">Loading calendar response…</p> : !rows.length ? <p className="text-terminal-muted">No events returned. This does not establish that no events are scheduled.</p> : <ul className="max-h-[32rem] space-y-2 overflow-auto">{rows.map((row, i) => <li key={i} className="min-w-0 rounded border border-terminal-border p-3"><h3>{row.ticker}</h3><p className="mt-1">{row.event}</p><p className="mt-1 text-terminal-muted">{row.date} · returned calendar entry</p></li>)}</ul>}
  </section>;
}
