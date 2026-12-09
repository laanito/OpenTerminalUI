import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { connectionStatus, listConnections, revokeConnection } from "../../api/oauth";
import { useAuth } from "../../contexts/AuthContext";
import { TerminalButton } from "../terminal/TerminalButton";

export function AgentConnections() {
  const { user } = useAuth();
  const cache = useQueryClient();
  const [offset, setOffset] = useState(0);
  const [busy, setBusy] = useState("");
  const [message, setMessage] = useState("");
  const status = useQuery({ queryKey: ["agent-connections-enabled", user?.id], queryFn: connectionStatus, retry: false });
  const key = ["agent-connections", user?.id, offset];
  const rows = useQuery({ queryKey: key, queryFn: () => listConnections(offset), enabled: status.data?.enabled === true, retry: false });
  async function revoke(id: string) {
    if (busy) return;
    setBusy(id); setMessage("");
    try { await revokeConnection(id); setMessage("Connection revoked."); await cache.invalidateQueries({ queryKey: ["agent-connections", user?.id] }); }
    catch { setMessage("Revocation was not confirmed. Refresh the list before retrying."); await cache.invalidateQueries({ queryKey: ["agent-connections", user?.id] }); }
    finally { setBusy(""); }
  }
  return <section aria-label="Agent connections" className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3">
    <h2 className="text-sm font-semibold">Agent connections</h2>
    <p className="text-sm text-terminal-muted">Manage agents connected through OAuth. Each connection can use only its approved permissions. Public market tools cannot access private research or change your records.</p>
    {status.isLoading && <p role="status">Checking host support…</p>}
    {status.isError && <p role="alert">Could not check agent connections. <button className="underline" onClick={() => void status.refetch()}>Retry</button></p>}
    {status.data?.enabled === false && <p className="text-sm">Agent connections are disabled on this host.</p>}
    {status.data?.enabled && <>
      <TerminalButton size="sm" disabled={!!busy || rows.isFetching} onClick={() => void rows.refetch()}>Refresh connections</TerminalButton>
      {rows.isError ? <p role="alert">Connections unavailable. Refresh before making changes.</p> : rows.isPending ? <p role="status">Loading connections…</p> : <>
        {rows.data?.length === 0 && <p className="text-sm">No agent connections on this page.</p>}
        <div className="grid min-w-0 gap-3 lg:grid-cols-2">{rows.data?.map(row => <article key={row.id} className="min-w-0 space-y-2 rounded border border-terminal-border p-3"><h3 className="break-words text-sm font-semibold">{row.name}</h3><p className="break-all text-sm">Client: {row.client_id}</p><p className="break-words text-sm">{row.scopes.join(", ")}</p>{row.scopes.includes("portfolio:read") && (row.portfolio_ids === null ? <p className="text-sm">Portfolio reading: all current and future owned portfolios.</p> : row.portfolio_ids ? <details className="text-sm"><summary>Portfolio reading: {row.portfolio_ids.length} selected account(s)</summary><ul className="mt-2 space-y-1 break-all">{row.portfolio_ids.map(id => <li key={id}>{id}</li>)}</ul></details> : <p className="text-sm">Portfolio selection unavailable. Reconnect to review.</p>)}<p className="text-sm">{row.revoked_at !== null ? "Revoked" : row.expires_at * 1000 <= Date.now() ? "Expired" : "Active"} · Expires {new Date(row.expires_at * 1000).toLocaleDateString()}</p>{row.revoked_at === null && <TerminalButton size="sm" disabled={!!busy || rows.isFetching} aria-label={`Revoke ${row.name}`} onClick={() => void revoke(row.id)}>Revoke connection</TerminalButton>}</article>)}</div>
        <div className="flex flex-wrap gap-3"><TerminalButton size="sm" disabled={!offset || !!busy} onClick={() => setOffset(Math.max(0, offset - 50))}>Previous connections</TerminalButton><TerminalButton size="sm" disabled={rows.data?.length !== 50 || !!busy} onClick={() => setOffset(offset + 50)}>Next connections</TerminalButton></div>
      </>}
    </>}
    {message && <p role="status" className="text-sm">{message}</p>}
  </section>;
}
