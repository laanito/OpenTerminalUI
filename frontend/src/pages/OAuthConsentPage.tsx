import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AuthFrame, AUTH_BUTTON_CLASS, AUTH_INPUT_CLASS } from "../components/auth/AuthFrame";
import { useAuth } from "../contexts/AuthContext";
import { decideConnection, reviewConnection, type ConsentReview } from "../api/oauth";

export function OAuthConsentPage() {
  const { user } = useAuth();
  const [params] = useSearchParams();
  const id = params.get("request") || "";
  const [review, setReview] = useState<ConsentReview | null>(null);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const writing = useRef(false);
  useEffect(() => {
    let live = true;
    setReview(null); setError("");
    if (!/^[a-f0-9-]{36}$/i.test(id)) { setError("This connection request is missing or invalid. Start again from your agent."); return; }
    void reviewConnection(id).then(value => {
      if (live) { setReview(value); setName(value.client_name); }
    }).catch(() => { if (live) setError("This connection request is unavailable or expired. Start again from your agent."); });
    return () => { live = false; };
  }, [id, user?.id]);
  async function decide(decision: "approve" | "deny") {
    if (!review || writing.current || (decision === "approve" && !name.trim())) return;
    writing.current = true; setBusy(true); setError("");
    try {
      const result = await decideConnection(id, review.csrf_token, name.trim() || review.client_name, decision);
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
        <p className="text-sm">Can check its connection to this terminal. This connection cannot read private notes, Journal entries or portfolios, and cannot make changes.</p>
        <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer text-sm">Connection details</summary><dl className="mt-3 space-y-2 break-all text-sm"><dt>Registered callback</dt><dd>{review.redirect_uri}</dd><dt>Requested scope</dt><dd>{review.scopes.join(", ")}</dd><dt>Request expires</dt><dd>{new Date(review.expires_at * 1000).toLocaleString()}</dd></dl></details>
        <label className="block space-y-1"><span className="text-sm">Connection name</span><input className={AUTH_INPUT_CLASS} value={name} onChange={event => setName(event.target.value)} maxLength={128} disabled={busy} /></label>
        <p className="text-sm text-terminal-muted">Once connected, the agent can run permitted tasks without asking again. Revoke access from Settings → Agents.</p>
        <div className="flex flex-wrap gap-3"><button className={AUTH_BUTTON_CLASS} disabled={busy || !name.trim()} onClick={() => void decide("approve")}>Approve connection</button><button className={AUTH_BUTTON_CLASS} disabled={busy} onClick={() => void decide("deny")}>Deny connection</button></div>
      </>}
      {error && <p role="alert" className="rounded border border-terminal-neg p-3 text-sm">{error}</p>}
      <Link to="/equity/settings" className="inline-block text-sm text-terminal-accent underline">Return to Settings</Link>
    </section>
  </AuthFrame>;
}
