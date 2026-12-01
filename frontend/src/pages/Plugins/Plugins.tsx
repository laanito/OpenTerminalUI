import { useEffect, useRef, useState } from "react";
import { fetchPlugins, reloadPlugin, setPluginEnabled } from "../../api/client";
import type { PluginManifestItem } from "../../types";
import { useAnalyticsRead } from "../../components/terminal/AnalyticsRead";
import { metricText, opsControl } from "../../components/ops/readout";

type Verb = "enable" | "disable" | "reload";
export function PluginsPage() {
  const list = useAnalyticsRead("installed-plugins", async () => {
    const data = await fetchPlugins();
    if (!Array.isArray(data) || data.some(row => !row || typeof row.id !== "string" || !row.id.trim()
      || typeof row.enabled !== "boolean" || !Array.isArray(row.required_permissions) || row.required_permissions.some(value => typeof value !== "string"))
      || new Set(data.map(row => row.id)).size !== data.length) throw new Error("Unreadable plugin manifest");
    return data;
  });
  const [pending, setPending] = useState<{ id: string; verb: Verb } | null>(null);
  const [feedback, setFeedback] = useState<{ failed: boolean; name: string; verb: Verb } | null>(null);
  const [needsRefresh, setNeedsRefresh] = useState(false);
  const busyRef = useRef(false), uncertainRef = useRef(false), mounted = useRef(true), feedbackRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => { if (feedback) feedbackRef.current?.focus({ preventScroll: true }); }, [feedback]);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  const refresh = () => { if (busyRef.current) return; list.reload(); uncertainRef.current = false; setNeedsRefresh(false); };
  const perform = async (row: PluginManifestItem, verb: Verb) => {
    if (busyRef.current || uncertainRef.current || list.loading || list.failed) return;
    busyRef.current = true; setPending({ id: row.id, verb }); setFeedback(null);
    try {
      if (verb === "reload") await reloadPlugin(row.id); else await setPluginEnabled(row.id, verb === "enable");
      if (!mounted.current) return;
      setFeedback({ failed: false, name: metricText(row.name), verb });
      list.reload(); // Do not infer the new process state from a successful request.
    } catch {
      if (!mounted.current) return;
      uncertainRef.current = true; setNeedsRefresh(true);
      setFeedback({ failed: true, name: metricText(row.name), verb });
    } finally {
      busyRef.current = false;
      if (mounted.current) setPending(null);
    }
  };
  return <main aria-label="Installed Plugins compatibility workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <header className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3">
      <div className="flex flex-wrap items-center justify-between gap-3"><h1 className="text-xl font-semibold text-terminal-accent">Installed Plugins</h1><button className={opsControl} disabled={Boolean(pending) || list.loading} onClick={refresh}>{list.loading ? "Refreshing plugin list…" : "Refresh plugin list"}</button></div>
      <p className="text-terminal-warn">Compatibility page · hidden from general navigation. Local administrator surface. Enabling or reloading a plugin loads trusted Python code process-wide.</p>
      <p className="text-terminal-muted">No marketplace or remote installation is provided. Plugins must be installed on the host by its operator. Manifest permissions are declarations, not proof of isolation or granted authority.</p>
    </header>
    {feedback && <p ref={feedbackRef} tabIndex={-1} role={feedback.failed ? "alert" : "status"} className={`rounded border p-3 ${feedback.failed ? "border-terminal-neg text-terminal-neg" : "border-terminal-border"}`}>
      {feedback.failed ? `The ${feedback.verb} request failed for ${feedback.name}. ${needsRefresh ? "Current state is unverified; refresh the list before retrying. No rollback is assumed." : "The current list is a separate retrieval; no retry was sent."}`
        : `The ${feedback.verb} request completed for ${feedback.name}. Check the refreshed list for current state.`}
    </p>}
    {pending && <p role="status">{pending.verb} request in progress · {pending.id}. Other plugin actions and list refresh are paused until it completes.</p>}
    {list.loading ? <p role="status">Loading installed plugin manifests…</p> : list.failed ? <p role="alert" className="rounded border border-terminal-neg p-3 text-terminal-neg">Plugin list retrieval failed or returned unreadable manifests. Access requires a local administrator session. Refresh to retry; no previous plugin states or actions are shown.</p>
      : needsRefresh ? <p role="status">Previous plugin cards are withheld until their state is retrieved again.</p>
        : !list.data?.length ? <p role="status">No plugins discovered in this installation.</p>
          : <section aria-label="Installed plugin records" className="min-w-0 space-y-3">{list.data.map(row => <article key={row.id} aria-label={`Plugin ${row.id}`} className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3">
            <div className="flex min-w-0 flex-wrap items-start justify-between gap-3">
              <div className="min-w-0 flex-1 basis-64 space-y-2"><h2 className="text-base text-terminal-accent">{metricText(row.name)}</h2><p>Version: {metricText(row.version)} · reported state: {row.enabled ? "Enabled" : "Disabled"}</p></div>
              <div className="flex min-w-0 flex-wrap gap-2">
                {([row.enabled ? "disable" : "enable", "reload"] as Verb[]).map(verb => <button key={verb} className={opsControl} aria-label={`${verb === "enable" ? "Enable" : verb === "disable" ? "Disable" : "Reload"} plugin ${metricText(row.name)}`} disabled={Boolean(pending) || list.loading} onClick={() => void perform(row, verb)}>{pending?.id === row.id && pending.verb === verb ? "Working…" : verb === "enable" ? "Enable" : verb === "disable" ? "Disable" : "Reload"}</button>)}
              </div>
            </div>
            <p className="whitespace-pre-wrap">{metricText(row.description)}</p>
            <div className="min-w-0"><h3 className="text-terminal-muted">Declared permissions</h3>{row.required_permissions.length ? <ul className="mt-1 list-inside list-disc space-y-1">{row.required_permissions.map((permission, index) => <li key={index}>{permission || "Empty declaration"}</li>)}</ul> : <p className="mt-1">None declared</p>}</div>
            <details><summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Manifest details · {row.id}</summary><dl className="grid min-w-0 gap-3 py-2 sm:grid-cols-2">
              {[["Plugin ID", row.id], ["Author", row.author], ["Entry point", row.entry_point]].map(([label, value]) => <div key={label} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1 whitespace-pre-wrap">{metricText(value)}</dd></div>)}
            </dl></details>
          </article>)}</section>}
  </main>;
}
