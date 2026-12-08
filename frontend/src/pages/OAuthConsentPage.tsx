import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AuthFrame, AUTH_BUTTON_CLASS, AUTH_INPUT_CLASS } from "../components/auth/AuthFrame";
import { useAuth } from "../contexts/AuthContext";
import { decideConnection, reviewConnection, type ConsentReview } from "../api/oauth";

const scopeDescriptions: Record<string, string> = {
  "connection:read": "Check this agent’s connection and approved capabilities.",
  "market:read": "Search the public instrument catalogue and retrieve quotes from configured market-data providers.",
  "market:history": "Read bounded daily closing-price history from configured market-data providers.",
  "market:technical": "Read existing technical observations and their bounded daily source history. No AI synthesis or trading actions.",
  "research:notes": "Search your general, security, watchlist and news notes using configured query embeddings. Excludes financial and promoted-Brain contexts. No answer generation.",
  "notes:write": "Create or replace external general, security, watchlist and news Notes using revision checks. May request configured embeddings for that Note. No deletion, financial/promoted-Brain Notes, Journal or portfolio writes.",
  "journal:write": "Create, import, edit, close and reopen your Journal records. Imports are bounded, atomic batches with retry recovery. Requires Journal reading. No deletion, Portfolio transactions or broker actions. Changed Journal index chunks are invalidated; embeddings are not requested.",
  "journal:delete": "Delete Journal records and their indexed chunks. Requires Journal reading and is separate from ordinary Journal editing. Original operation receipts remain available. No Portfolio or broker actions.",
  "journal:read": "Read your Journal entries, recorded trade details and narratives, plus bounded statistics, calendar, P&L curves and missing-field checks. Monetary results stay separate by recorded unit. No portfolio access, changes or answer generation.",
};
const optionalPermissions: Array<{ scope: string; label: string; requires?: string }> = [
  { scope: "notes:write", label: "Allow Note ingestion: create or replace supported external Notes and optionally index them." },
  { scope: "market:read", label: "Allow public market research: search listings and read quotes." },
  { scope: "market:history", label: "Allow public price history: read bounded daily closing prices." },
  { scope: "market:technical", label: "Allow technical observations: read existing measures and their daily source history." },
  { scope: "research:notes", label: "Allow private note research: search supported notes using embeddings." },
  { scope: "journal:read", label: "Allow Journal reading: list and inspect your entries and narratives." },
  { scope: "journal:write", requires: "journal:read", label: "Allow Journal editing: create, import, edit, close and reopen records. Requires Journal reading." },
  { scope: "journal:delete", requires: "journal:read", label: "Allow Journal deletion: remove records and their indexed chunks. Requires Journal reading." },
];

export function OAuthConsentPage() {
  const { user } = useAuth();
  const [params] = useSearchParams();
  const id = params.get("request") || "";
  const [review, setReview] = useState<ConsentReview | null>(null);
  const [selectedScopes, setSelectedScopes] = useState<string[]>([]);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const writing = useRef(false);
  useEffect(() => {
    let live = true;
    setReview(null); setError("");
    if (!/^[a-f0-9-]{36}$/i.test(id)) { setError("This connection request is missing or invalid. Start again from your agent."); return; }
    void reviewConnection(id).then(value => {
      if (live) { setReview(value); setName(value.client_name); setSelectedScopes(value.scopes); }
    }).catch(() => { if (live) setError("This connection request is unavailable or expired. Start again from your agent."); });
    return () => { live = false; };
  }, [id, user?.id]);
  const understood = review && [...review.scopes, ...(review.available_scopes || [])].every(scope => Object.prototype.hasOwnProperty.call(scopeDescriptions, scope));
  function selectScope(scope: string, checked: boolean) {
    setSelectedScopes(current => checked ? [...new Set([...current, scope])] : current.filter(value => value !== scope && !(scope === "journal:read" && ["journal:write", "journal:delete"].includes(value))));
  }
  async function decide(decision: "approve" | "deny") {
    if (!review || writing.current || (decision === "approve" && (!name.trim() || !understood))) return;
    writing.current = true; setBusy(true); setError("");
    try {
      const result = await decideConnection(id, review.csrf_token, name.trim() || review.client_name, decision, selectedScopes);
      // Destination comes only from the server-validated registered redirect,
      // never the browser query. No tokens are stored in this page.
      const target = new URL(result.redirect_url);
      if (target.protocol !== "https:" && !(target.protocol === "http:" && ["localhost", "127.0.0.1", "[::1]"].includes(target.hostname))) throw new Error("Invalid callback");
      window.location.assign(target.href);
    } catch { setReview(null); setError("Approval was not confirmed. Start a new connection request from your agent before retrying."); }
    finally { writing.current = false; setBusy(false); }
  }
  return <AuthFrame title="Connect an agent" description="Review this connection before granting access to your terminal.">
    <section aria-label="Agent connection approval" className="min-w-0 space-y-4" aria-busy={busy}>
      {!review && !error && <p role="status">Loading connection request…</p>}
      {review && <>
        <h2 className="break-words text-lg">{review.client_name}</h2>
        <p className="break-words text-sm">Signed in as {user?.email}</p>
        <ul aria-label="Requested permissions" className="list-disc space-y-2 pl-5 text-sm">{selectedScopes.map(scope => <li key={scope}>{Object.prototype.hasOwnProperty.call(scopeDescriptions, scope) ? scopeDescriptions[scope] : `Unrecognized permission: ${scope}`}</li>)}</ul>
        {optionalPermissions.filter(permission => review.available_scopes?.includes(permission.scope)).map(permission => <label key={permission.scope} className="flex items-start gap-3 text-sm"><input className="mt-1" type="checkbox" checked={selectedScopes.includes(permission.scope)} disabled={busy || Boolean(permission.requires && !selectedScopes.includes(permission.requires))} onChange={event => selectScope(permission.scope, event.target.checked)} /><span>{permission.label}</span></label>)}
        <p className="text-sm">{selectedScopes.includes("notes:write") ? "This connection can create or replace the supported external Notes described above. " : "Note ingestion is not enabled. "}{selectedScopes.includes("research:notes") ? "Private Notes search is enabled. " : "Private Notes search is not enabled. "}{selectedScopes.includes("journal:read") ? "Journal reading is enabled. " : "Journal reading is not enabled. "}{selectedScopes.includes("journal:write") ? "Journal editing is enabled. " : "Journal editing is not enabled. "}{selectedScopes.includes("journal:delete") ? "Journal deletion is enabled. " : "Journal deletion is not enabled. "}It cannot access portfolios or financial/promoted-Brain Notes, or place broker trades.</p>
        {!understood && <p role="alert" className="text-sm">This browser cannot describe all requested permissions. Approval is unavailable; deny or update the terminal first.</p>}
        <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer text-sm">Connection details</summary><dl className="mt-3 space-y-2 break-all text-sm"><dt>Registered callback</dt><dd>{review.redirect_uri}</dd><dt>Requested scope</dt><dd>{review.scopes.join(", ")}</dd><dt>Request expires</dt><dd>{new Date(review.expires_at * 1000).toLocaleString()}</dd></dl></details>
        <label className="block space-y-1"><span className="text-sm">Connection name</span><input className={AUTH_INPUT_CLASS} value={name} onChange={event => setName(event.target.value)} maxLength={128} disabled={busy} /></label>
        <p className="text-sm text-terminal-muted">Once connected, the agent can run permitted tasks without asking again. Revoke access from Settings → Agents.</p>
        <div className="flex flex-wrap gap-3"><button className={AUTH_BUTTON_CLASS} disabled={busy || !name.trim() || !understood} onClick={() => void decide("approve")}>Approve connection</button><button className={AUTH_BUTTON_CLASS} disabled={busy} onClick={() => void decide("deny")}>Deny connection</button></div>
      </>}
      {error && <p role="alert" className="rounded border border-terminal-neg p-3 text-sm">{error}</p>}
      <Link to="/equity/settings" className="inline-block text-sm text-terminal-accent underline">Return to Settings</Link>
    </section>
  </AuthFrame>;
}
