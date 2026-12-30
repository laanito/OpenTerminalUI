import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AuthFrame, AUTH_BUTTON_CLASS, AUTH_INPUT_CLASS } from "../components/auth/AuthFrame";
import { useAuth } from "../contexts/AuthContext";
import { decideConnection, reviewConnection, type ConsentReview } from "../api/oauth";

const scopeDescriptions: Record<string, string> = {
  "portfolio:operations:correct": "Review and void captured recorded mistakes at the reversible frontier in approved accounts. Requires account and ledger reading. Can remove the active transaction and restore exact holdings; amendment additionally requires operation recording. No dependent-history replay, opposite execution, broker cancellation or automatic Journal synchronization. Original receipts and independent research remain; no embeddings.",
  "portfolio:cash:evidence:write": "Record or correct documented original units and boundary evidence for legacy opening cash in approved accounts. Requires opening-cash evidence reading. Changes valuation/history interpretation with guarded original receipts; no amount conversion, base edit, cash event, trades, providers or models. Derived research is invalidated without embeddings.",
  "portfolio:cash:evidence": "Read legacy opening-cash eligibility, recorded amount, review guards and current recovered provenance/reason in approved accounts. Requires account reading. Separate from non-cash opening evidence; no history, repairs, current balance, FX, providers, models or indexing.",
  "portfolio:operations:write": "Record supplied buys/sells, cash deposits/withdrawals/dividends and non-cash openings in approved accounts, with durable original-outcome recovery. Requires Portfolio account reading. Financial records and holdings change; no broker execution, verified buying power, FX/provider/model calls, reversal or account deletion. Changed derived research is invalidated; no embeddings.",
  "portfolio:accounts:delete": "Destructively delete approved accounts and their holdings/ledger after a short-lived source-content review. Requires Portfolio account reading, separately from editing. Financial records can be removed; no cash transfer or broker execution. Contextual Notes, Journal, saved evidence and receipts remain. No automatic reindex.",
  "portfolio:accounts:funded:create": "Create new accounts with an explicitly supplied positive recorded opening balance and original-unit capture. Requires account reading and all-owned consent for creation. This changes recorded financial baselines, not real cash: no verified funding, deposits, trades, FX/providers or models. Separate from zero-cash creation, editing and funded-base changes.",
  "portfolio:accounts:write": "Create zero-opening-cash accounts only with all-owned account consent; edit name, mandate and benchmark of approved accounts using settings revisions and durable receipts. Requires Portfolio account reading. No funding, currency edits, trades or deletion. Changed mandate/name invalidates derived portfolio research; no embeddings.",
  "portfolio:report": "Read current accounting totals, coverage issues, quote inputs and dated FX evidence for approved accounts. Requires Portfolio account reading. May fetch market snapshots and FX. No narratives, historical returns, AI generation, repairs or financial changes.",
  "portfolio:currency:write": "Review and repair recorded holding cost units or independent transaction amount/fee units in approved accounts. Requires account reading. Financial interpretation may change; no FX conversion, paired ledger/lot correction, amount or quantity changes, providers or models. Review is bounded and excludes narratives; repairs retain original unit changes and a reason, with retry recovery.",
  "portfolio:base:funded:write": "Review and change only the reporting base of approved positive-opening accounts with valid independent original money evidence. Requires account reading and original settings/source guards. Preserves native amounts, original units, holdings and ledger; no FX conversion, funding, recovery narratives, repairs, providers or models. Separate from zero-opening base permission.",
  "portfolio:base:write": "Review and change the accounting base of approved accounts only when recorded opening cash is finite zero. Requires account reading, reviewed settings revision and reason, with original receipt recovery. Changes financial reporting interpretation; no funding, FX conversion, native holding/ledger/fee relabel, providers or models. Review excludes narratives.",
  "portfolio:evidence:write": "Repair documented non-cash opening basis, acquisition evidence, provenance and contribution metadata in approved accounts using evidence revisions and durable receipts. Requires opening-evidence reading. Can change existing lot cost and reported P&L; no quantity changes, cash events, broker actions, FX or general transaction correction. Derived research is invalidated without embeddings.",
  "portfolio:evidence": "Read recorded non-cash opening evidence, provenance and bounded prior repair states in approved accounts. Requires Portfolio account reading. No raw operation JSON, hashes, repairs, providers, AI or financial changes.",
  "portfolio:ledger": "Read recorded transaction rows and their stored rationale in approved accounts. Requires Portfolio account reading. Price may be a unit price, cash amount or opening cost. No balances, returns, FX, operation JSON, holdings, contextual Notes or changes.",
  "portfolio:holdings": "Read recorded open lots and notes stored on those lot rows in approved accounts. Requires Portfolio account reading. Stored cost/date fields are not verified ledger cost or acquisition dates. No current valuations, ledger, contextual Notes, models or changes.",
  "portfolio:read": "Read selected Portfolio account settings, mandates and recorded opening cash. Opening cash is not current cash or valuation. This permission does not include holdings, ledger, reports, changes, embeddings or answer generation.",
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
  { scope: "portfolio:operations:correct", requires: "portfolio:ledger", label: "Allow Portfolio recorded-operation correction: review and void captured mistakes, restoring exact holdings. Requires account and ledger reading; amendment also needs operation recording. Separate destructive financial permission." },
  { scope: "portfolio:accounts:funded:create", requires: "portfolio:read", label: "Allow positive-opening Portfolio creation: record explicit opening balances in new accounts. Requires account reading and all-owned consent; separate financial permission." },
  { scope: "portfolio:base:funded:write", requires: "portfolio:read", label: "Allow funded Portfolio base settings: change reporting base while preserving original opening money. Requires account reading; separate financial permission." },
  { scope: "portfolio:cash:evidence:write", requires: "portfolio:cash:evidence", label: "Allow opening-cash evidence recovery: change documented origin and valuation interpretation. Requires opening-cash evidence reading; separate financial permission." },
  { scope: "portfolio:cash:evidence", requires: "portfolio:read", label: "Allow opening-cash evidence reading: review legacy eligibility and recovered provenance. Requires Portfolio account reading; no repairs." },
  { scope: "portfolio:operations:write", requires: "portfolio:read", label: "Allow Portfolio operation recording: change recorded cash/holdings with buys, sells, cash events and openings. Requires Portfolio account reading." },
  { scope: "portfolio:accounts:delete", requires: "portfolio:read", label: "Allow Portfolio account deletion: remove reviewed accounts, holdings and ledger. Requires Portfolio account reading; separate destructive permission." },
  { scope: "portfolio:accounts:write", requires: "portfolio:read", label: "Allow Portfolio account editing: zero-cash creation and name, mandate or benchmark edits. Requires Portfolio account reading." },
  { scope: "portfolio:report", requires: "portfolio:read", label: "Allow Portfolio reporting: current valuation, accounting coverage and FX evidence. Requires Portfolio account reading." },
  { scope: "portfolio:currency:write", requires: "portfolio:read", label: "Allow Portfolio currency repair: review and relabel recorded cost, amount or fee units. Requires Portfolio account reading; financial interpretations may change." },
  { scope: "portfolio:base:write", requires: "portfolio:read", label: "Allow Portfolio base-currency settings: only with zero recorded opening cash. Requires Portfolio account reading; no cash or asset conversion." },
  { scope: "portfolio:evidence:write", requires: "portfolio:evidence", label: "Allow Portfolio opening-evidence repair: change documented basis and provenance with revision checks. Requires opening-evidence reading; financial interpretations may change." },
  { scope: "portfolio:evidence", requires: "portfolio:read", label: "Allow Portfolio opening-evidence reading: inspect recorded basis, provenance and repair history. Requires Portfolio account reading." },
  { scope: "portfolio:ledger", requires: "portfolio:read", label: "Allow Portfolio ledger reading: inspect recorded transactions and their stored rationale. Requires Portfolio account reading." },
  { scope: "portfolio:holdings", requires: "portfolio:read", label: "Allow Portfolio holdings reading: inspect recorded lots and their stored notes. Requires Portfolio account reading." },
  { scope: "portfolio:read", label: "Allow Portfolio account reading: inspect settings for accounts you select below." },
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
  const [portfolioIds, setPortfolioIds] = useState<string[]>([]);
  const [allPortfolios, setAllPortfolios] = useState(false);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const writing = useRef(false);
  useEffect(() => {
    let live = true;
    setReview(null); setError(""); setPortfolioIds([]); setAllPortfolios(false);
    if (!/^[a-f0-9-]{36}$/i.test(id)) { setError("This connection request is missing or invalid. Start again from your agent."); return; }
    void reviewConnection(id).then(value => {
      if (live) { setReview(value); setName(value.client_name); setSelectedScopes(value.scopes); }
    }).catch(() => { if (live) setError("This connection request is unavailable or expired. Start again from your agent."); });
    return () => { live = false; };
  }, [id, user?.id]);
  const understood = review && [...review.scopes, ...(review.available_scopes || [])].every(scope => Object.prototype.hasOwnProperty.call(scopeDescriptions, scope));
  function selectScope(scope: string, checked: boolean) {
    if (scope === "portfolio:read" && !checked) { setPortfolioIds([]); setAllPortfolios(false); }
    setSelectedScopes(current => checked ? [...new Set([...current, scope])] : current.filter(value => value !== scope && !(scope === "portfolio:ledger" && value === "portfolio:operations:correct") && !(scope === "portfolio:cash:evidence" && value === "portfolio:cash:evidence:write") && !(scope === "portfolio:evidence" && value === "portfolio:evidence:write") && !((scope === "journal:read" && ["journal:write", "journal:delete"].includes(value)) || (scope === "portfolio:read" && ["portfolio:holdings", "portfolio:ledger", "portfolio:evidence", "portfolio:evidence:write", "portfolio:currency:write", "portfolio:base:write", "portfolio:base:funded:write", "portfolio:cash:evidence", "portfolio:cash:evidence:write", "portfolio:report", "portfolio:accounts:write", "portfolio:accounts:funded:create", "portfolio:accounts:delete", "portfolio:operations:write", "portfolio:operations:correct"].includes(value)))));
  }
  async function decide(decision: "approve" | "deny") {
    if (!review || writing.current || (decision === "approve" && (!name.trim() || !understood || (selectedScopes.includes("portfolio:read") && !allPortfolios && !portfolioIds.length)))) return;
    writing.current = true; setBusy(true); setError("");
    try {
      const base = [id, review.csrf_token, name.trim() || review.client_name, decision, selectedScopes] as const;
      const result = selectedScopes.includes("portfolio:read") && decision === "approve"
        ? await decideConnection(...base, { portfolio_ids: allPortfolios ? [] : portfolioIds, all_portfolios: allPortfolios })
        : await decideConnection(...base);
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
        {selectedScopes.includes("portfolio:read") && <fieldset disabled={busy} className="min-w-0 space-y-3 rounded border border-terminal-border p-3 text-sm">
          <legend className="px-1">Portfolio account access</legend>
          <label className="flex items-start gap-3"><input type="radio" name="portfolio-access" checked={!allPortfolios} onChange={() => setAllPortfolios(false)} /><span>Only selected portfolios</span></label>
          <label className="flex items-start gap-3"><input type="radio" name="portfolio-access" checked={allPortfolios} onChange={() => setAllPortfolios(true)} /><span>All current and future owned portfolios</span></label>
          {!allPortfolios && <div className="max-h-64 space-y-2 overflow-y-auto" role="group" aria-label="Select portfolios">{(review.portfolio_options || []).map(account => <label key={account.id} className="flex min-w-0 items-start gap-3"><input className="mt-1" type="checkbox" checked={portfolioIds.includes(account.id)} onChange={event => setPortfolioIds(current => event.target.checked ? [...current, account.id] : current.filter(value => value !== account.id))} /><span className="min-w-0 break-words">{account.name}<span className="block break-all text-xs text-terminal-muted">{account.id}</span></span></label>)}{!review.portfolio_options?.length && <p>No portfolios available for selection.</p>}</div>}
          {review.portfolio_has_more && <p>The first 100 accounts are listed. You can select from these or explicitly allow all current and future owned portfolios.</p>}
          {!allPortfolios && !portfolioIds.length && <p role="status">Select at least one portfolio to approve Portfolio reading.</p>}
          <p>Selected accounts stay fixed. All-owned access also includes accounts you create later. This account selection applies to all Portfolio permissions approved above. Holdings, ledger reading, evidence access or repair, currency repair, base settings, reporting, account editing, deletion, operation recording and correction each need their separate permission. Creation requires all-owned consent; other approved actions remain limited to your account selection.</p>
        </fieldset>}
        <p className="text-sm">{selectedScopes.includes("notes:write") ? "This connection can create or replace the supported external Notes described above. " : "Note ingestion is not enabled. "}{selectedScopes.includes("research:notes") ? "Private Notes search is enabled. " : "Private Notes search is not enabled. "}{selectedScopes.includes("journal:read") ? "Journal reading is enabled. " : "Journal reading is not enabled. "}{selectedScopes.includes("journal:write") ? "Journal editing is enabled. " : "Journal editing is not enabled. "}{selectedScopes.includes("journal:delete") ? "Journal deletion is enabled. " : "Journal deletion is not enabled. "}{selectedScopes.includes("portfolio:read") ? "Portfolio account reading is enabled for your selection. " : "Portfolio access is not enabled. "}{selectedScopes.includes("portfolio:holdings") ? "Recorded holdings and their stored lot notes can be read. " : "Holdings reading is not enabled. "}{selectedScopes.includes("portfolio:ledger") ? "Recorded transactions and their stored rationale can be read. " : "Ledger reading is not enabled. "}{selectedScopes.includes("portfolio:base:write") ? "Zero-opening-cash base-currency changes are enabled. " : "Zero-opening-cash base-currency changes are not enabled. "}{selectedScopes.includes("portfolio:base:funded:write") ? "Funded reporting-base changes are enabled; original opening money is preserved. " : "Funded reporting-base changes are not enabled. "}{selectedScopes.includes("portfolio:currency:write") ? "Reviewed recorded-currency repair is enabled. " : "Recorded-currency repair is not enabled. "}{selectedScopes.includes("portfolio:report") ? "Current reporting may fetch market snapshots and dated FX. " : "Portfolio reporting is not enabled. "}{selectedScopes.includes("portfolio:accounts:funded:create") ? "Positive-opening account creation is enabled; new creation requires all-owned consent and does not transfer cash. " : "Positive-opening account creation is not enabled. "}{selectedScopes.includes("portfolio:accounts:write") ? "Portfolio account editing is enabled; creation requires all-owned consent. " : "Portfolio account editing is not enabled. "}{selectedScopes.includes("portfolio:accounts:delete") ? "Destructive account deletion is enabled and can remove holdings/ledger after review. " : "Account deletion is not enabled. "}{selectedScopes.includes("portfolio:operations:write") ? "Financial operation recording is enabled and changes stored cash/holdings. " : "Financial operation recording is not enabled. "}{selectedScopes.includes("portfolio:operations:correct") ? "Recorded-operation correction is enabled; amendment also needs operation recording. " : "Recorded-operation correction is not enabled. "}It cannot execute broker trades, transfer real cash or read financial/promoted-Brain Notes.</p>
        {!understood && <p role="alert" className="text-sm">This browser cannot describe all requested permissions. Approval is unavailable; deny or update the terminal first.</p>}
        <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer text-sm">Connection details</summary><dl className="mt-3 space-y-2 break-all text-sm"><dt>Registered callback</dt><dd>{review.redirect_uri}</dd><dt>Requested scope</dt><dd>{review.scopes.join(", ")}</dd><dt>Request expires</dt><dd>{new Date(review.expires_at * 1000).toLocaleString()}</dd></dl></details>
        <label className="block space-y-1"><span className="text-sm">Connection name</span><input className={AUTH_INPUT_CLASS} value={name} onChange={event => setName(event.target.value)} maxLength={128} disabled={busy} /></label>
        <p className="text-sm text-terminal-muted">Once connected, the agent can run permitted tasks without asking again. Revoke access from Settings → Agents.</p>
        <div className="flex flex-wrap gap-3"><button className={AUTH_BUTTON_CLASS} disabled={busy || !name.trim() || !understood || (selectedScopes.includes("portfolio:read") && !allPortfolios && !portfolioIds.length)} onClick={() => void decide("approve")}>Approve connection</button><button className={AUTH_BUTTON_CLASS} disabled={busy} onClick={() => void decide("deny")}>Deny connection</button></div>
      </>}
      {error && <p role="alert" className="rounded border border-terminal-neg p-3 text-sm">{error}</p>}
      <Link to="/equity/settings" className="inline-block text-sm text-terminal-accent underline">Return to Settings</Link>
    </section>
  </AuthFrame>;
}
