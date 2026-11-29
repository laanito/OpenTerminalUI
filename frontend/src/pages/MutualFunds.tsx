import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { addMutualFundHolding } from "../api/client";
import { CategoryRankings } from "../components/mutualFunds/CategoryRankings";
import { FundOverlap } from "../components/mutualFunds/FundOverlap";
import { MutualFundCompare } from "../components/mutualFunds/MutualFundCompare";
import { MutualFundDetail } from "../components/mutualFunds/MutualFundDetail";
import { MutualFundPortfolioSection } from "../components/mutualFunds/MutualFundPortfolioSection";
import { MutualFundSearch } from "../components/mutualFunds/MutualFundSearch";
import { RollingReturns } from "../components/mutualFunds/RollingReturns";
import { SIPCalculator } from "../components/mutualFunds/SIPCalculator";
import { TopFundsPanel } from "../components/mutualFunds/TopFundsPanel";
import { finite, fundButton, fundInput } from "../components/mutualFunds/FundUI";
import type { MutualFund } from "../types";
const sections = [{ id: "search", label: "Search" }, { id: "top", label: "Top Funds" }, { id: "compare", label: "Compare" }, { id: "holdings", label: "Stored holdings" }, { id: "rankings", label: "Category Rankings" }, { id: "rolling", label: "Rolling Returns" }, { id: "sip", label: "SIP Calculator" }, { id: "overlap", label: "Fund Overlap" }];
export function MutualFundsPage() {
  const location = useLocation(), navigate = useNavigate();
  const [section, setSection] = useState("search"), [selectedFund, setSelectedFund] = useState<MutualFund | null>(null), [compareFunds, setCompareFunds] = useState<MutualFund[]>([]), [refreshToken, setRefreshToken] = useState(0);
  const [units, setUnits] = useState("10"), [avgNav, setAvgNav] = useState(""), [amount, setAmount] = useState(""), [mode, setMode] = useState("units");
  const [error, setError] = useState<string | null>(null), [message, setMessage] = useState<string | null>(null), [pending, setPending] = useState(false);
  const busy = useRef(false), mounted = useRef(true), entry = useRef<HTMLDetailsElement>(null);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  useEffect(() => { const hash = location.hash.slice(1).toLowerCase(); if (sections.some(s => s.id === hash)) setSection(hash); }, [location.hash]);
  const chooseSection = (id: string) => { setSection(id); navigate({ hash: id }, { replace: true }); };
  const select = (fund: MutualFund, compare = true) => { if (busy.current) return; setSelectedFund(fund); setAvgNav(finite(fund.nav) && fund.nav > 0 ? String(fund.nav) : ""); setAmount(""); setError(null); setMessage(null); if (compare && !compareFunds.some(f => f.scheme_code === fund.scheme_code)) { if (compareFunds.length < 5) setCompareFunds(prev => prev.some(row => row.scheme_code === fund.scheme_code) || prev.length >= 5 ? prev : [...prev, fund]); else setMessage("Comparison basket is full. Remove a fund in Compare to add another; selected details are still available."); } };
  const save = async (event: React.FormEvent) => {
    event.preventDefault(); if (busy.current) return; setError(null); setMessage(null);
    const nav = Number(avgNav), quantity = mode === "cash" ? Number(amount) / nav : Number(units);
    if (!selectedFund || !finite(nav) || nav <= 0 || !finite(quantity) || quantity <= 0) { setError("Select a fund and enter a positive trade size and average NAV."); return; }
    const fund = selectedFund; busy.current = true; setPending(true);
    try { await addMutualFundHolding({ scheme_code: fund.scheme_code, scheme_name: fund.scheme_name, fund_house: fund.fund_house, category: fund.scheme_sub_category || fund.scheme_category, units: quantity, avg_nav: nav, sip_transactions: [] }); if (mounted.current) { setMessage(`Holding saved: ${fund.scheme_name} · ${quantity} units at INR ${nav} average NAV.`); setRefreshToken(n => n + 1); chooseSection("holdings"); if (entry.current) entry.current.open = false; } }
    catch { if (mounted.current) setError("Save was not confirmed. Your draft is kept; check Stored holdings before retrying."); }
    finally { busy.current = false; if (mounted.current) setPending(false); }
  };
  return <main aria-label="Mutual Funds workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere] md:p-4"><header><h1 className="text-xl font-semibold text-terminal-accent">Mutual Funds</h1><p className="mt-2 text-terminal-muted">Indian fund research · NAV and cash inputs in INR. This page is independent of the toolbar market. Stored holdings are scoped to your account and remain separate from the main portfolio ledger.</p></header>
    <nav aria-label="Mutual fund sections" className="flex flex-wrap gap-2">{sections.map(s => <button key={s.id} className={fundButton} aria-pressed={section === s.id} disabled={pending} onClick={() => chooseSection(s.id)}>{s.label}</button>)}</nav>
    {message && <p role="status" className="rounded border border-terminal-border p-3">{message}</p>}
    {error && <p role="alert" className="rounded border border-terminal-neg p-3 text-terminal-neg">{error}</p>}
    <details ref={entry} className="rounded border border-terminal-border bg-terminal-panel p-3"><summary className="cursor-pointer">Record fund holding · {selectedFund?.scheme_name || "select a fund first"}</summary><form onSubmit={event => void save(event)} aria-busy={pending} className="mt-3 space-y-3"><p className="text-terminal-muted">Record a balance in your account-scoped fund store; this does not record a main-portfolio cash transaction.</p><label className="block space-y-1"><span>Selected scheme code</span><input className={fundInput} value={selectedFund?.scheme_code || ""} readOnly /></label><div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3"><label className="space-y-1"><span>Trade size entry</span><select className={fundInput} value={mode} disabled={pending} onChange={e => setMode(e.target.value)}><option value="units">Fund units</option><option value="cash">Cash amount · INR</option></select></label><label className="space-y-1"><span>{mode === "units" ? "Fund units" : "Cash amount · INR"}</span><input className={fundInput} type="number" step="any" disabled={pending} value={mode === "units" ? units : amount} onChange={e => mode === "units" ? setUnits(e.target.value) : setAmount(e.target.value)} /></label><label className="space-y-1"><span>Average NAV · INR per unit</span><input className={fundInput} type="number" step="any" disabled={pending} value={avgNav} onChange={e => setAvgNav(e.target.value)} /></label></div>{mode === "cash" && <p className="text-terminal-muted">Cash is converted to units using your entered average NAV.</p>}<button className={fundButton} disabled={pending} type="submit">{pending ? "Saving holding…" : "Add fund holding"}</button></form></details>
    {section === "search" && <div className="grid min-w-0 items-start gap-4 xl:grid-cols-2"><MutualFundSearch onSelect={fund => select(fund)} /><MutualFundDetail fund={selectedFund} onAdd={() => { if (entry.current) { entry.current.open = true; entry.current.scrollIntoView({ block: "start" }); entry.current.querySelector<HTMLInputElement>('input[type="number"]')?.focus(); } }} /></div>}
    {section === "top" && <TopFundsPanel onSelectFund={fund => { select(fund, false); chooseSection("search"); }} />}
    {section === "compare" && <div className="space-y-3"><section aria-label="Comparison basket" className="rounded border border-terminal-border p-3"><h2 className="text-base">Comparison basket · {compareFunds.length}/5</h2><ul className="mt-3 space-y-2">{compareFunds.map(f => <li key={f.scheme_code} className="flex flex-wrap items-center justify-between gap-3 rounded border border-terminal-border p-3"><span className="min-w-0 flex-1">{f.scheme_name} · {f.scheme_code}</span><button className={fundButton} onClick={() => setCompareFunds(prev => prev.filter(row => row.scheme_code !== f.scheme_code))}>Remove {f.scheme_code}</button></li>)}</ul></section><MutualFundCompare selected={compareFunds} /></div>}
    {section === "holdings" && <MutualFundPortfolioSection refreshToken={refreshToken} />}{section === "rankings" && <CategoryRankings />}{section === "rolling" && <RollingReturns />}{section === "sip" && <SIPCalculator />}{section === "overlap" && <FundOverlap />}
  </main>;
}
