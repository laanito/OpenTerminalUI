import { fetchFeedHealth, fetchKillSwitches, fetchOpsDataQuality } from "../api/client";
import { useAnalyticsRead } from "../components/terminal/AnalyticsRead";
import { DataQualityPanel } from "../components/ops/DataQualityPanel";
import { metricNumber, metricText, metricTime, opsControl } from "../components/ops/readout";

export function OpsDashboardPage() {
  const feed = useAnalyticsRead("ops-feed", async () => {
    const data = await fetchFeedHealth();
    if (!data || typeof data !== "object" || Array.isArray(data)) throw new Error("Unreadable feed report");
    return data;
  });
  const stops = useAnalyticsRead("ops-stops", async () => {
    const data = await fetchKillSwitches();
    if (!Array.isArray(data) || data.some(row => !row || typeof row.id !== "string")) throw new Error("Unreadable stops");
    return data;
  });
  const quality = useAnalyticsRead("ops-quality", async () => {
    const data = await fetchOpsDataQuality();
    if (!data || !Array.isArray(data.symbols) || data.symbols.some(row => !row || typeof row.symbol !== "string")) throw new Error("Unreadable quality report");
    return data;
  });
  const loading = feed.loading || stops.loading || quality.loading;
  const panel = "min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3";
  return <main aria-label="System Monitor compatibility workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <header className={panel}>
      <div className="flex flex-wrap items-center justify-between gap-3"><h1 className="text-xl font-semibold text-terminal-accent">System Monitor</h1><button className={opsControl} disabled={loading} onClick={() => { feed.reload(); stops.reload(); quality.reload(); }}>{loading ? "Refreshing monitor…" : "Refresh all monitor reads"}</button></div>
      <p className="text-terminal-warn">Compatibility page · hidden from general navigation. Installation-wide measurements and configured global stops. No execution controls are exposed here.</p>
    </header>
    <div className="grid min-w-0 items-start gap-4 xl:grid-cols-2">
      <section aria-label="Feed health report" className={panel}>
        <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Feed health</h2><button className={opsControl} disabled={feed.loading} onClick={feed.reload}>{feed.loading ? "Refreshing feed health…" : "Refresh feed health"}</button></div>
        {feed.loading ? <p role="status">Loading feed measurements…</p> : feed.failed ? <p role="alert" className="text-terminal-neg">Feed health retrieval failed. Refresh to retry; no previous measurements are shown.</p> : feed.data && <dl className="grid min-w-0 gap-3 sm:grid-cols-2">
          {[["Kite stream status", metricText(feed.data.kite_stream_status)], ["US primary provider", metricText(feed.data.us_primary_provider)], ["WebSocket clients", metricNumber(feed.data.ws_connected_clients)], ["WebSocket subscriptions", metricNumber(feed.data.ws_subscriptions)], ["Response timestamp · UTC", metricTime(feed.data.timestamp)]].map(([label, value]) => <div key={label} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1">{value}</dd></div>)}
        </dl>}
        <p className="text-terminal-muted">Measured runtime response; zero clients/subscriptions and a returned timestamp do not establish live provider coverage.</p>
      </section>
      <section aria-label="Configured global stops" className={panel}>
        <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Global kill switches</h2><button className={opsControl} disabled={stops.loading} onClick={stops.reload}>{stops.loading ? "Refreshing global stops…" : "Refresh global stops"}</button></div>
        <p className="text-terminal-muted">Read-only · changes remain restricted to the administrator API. A disabled stop does not certify the system as operational.</p>
        {stops.loading ? <p role="status">Loading configured stops…</p> : stops.failed ? <p role="alert" className="text-terminal-neg">Global-stop retrieval failed. Refresh to retry; no previous stop states are shown.</p> : !stops.data?.length ? <p role="status">No global kill switches are configured.</p> : <ul className="space-y-3">{stops.data.map((item, index) => <li key={`${item.id}-${index}`} className="min-w-0 space-y-2 rounded border border-terminal-border p-3">
          <div className="flex flex-wrap justify-between gap-3"><h3>{metricText(item.scope)}</h3><span>{item.enabled === true ? "Stop enabled" : item.enabled === false ? "Stop disabled" : "State not supplied"}</span></div>
          <p>Reason: {metricText(item.reason)}</p><p className="text-terminal-muted">Updated · UTC: {metricTime(item.updated_at)}</p>
        </li>)}</ul>}
      </section>
    </div>
    <DataQualityPanel report={quality.data} loading={quality.loading} failed={quality.failed} onRefresh={quality.reload} />
  </main>;
}
