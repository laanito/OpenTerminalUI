import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { searchMutualFunds } from "../../api/client";
import type { MutualFund } from "../../types";
import { categories, cell, FundPanel, FundTable, fundButton, fundInput, num, pct } from "./FundUI";
export function MutualFundSearch({ onSelect }: { onSelect: (fund: MutualFund) => void }) {
  const [draft, setDraft] = useState(""); const [query, setQuery] = useState(""); const [category, setCategory] = useState("");
  useEffect(() => { const timer = setTimeout(() => setQuery(draft.trim()), 280); return () => clearTimeout(timer); }, [draft]);
  const ready = draft.trim().length >= 2 && query === draft.trim();
  const search = useQuery({ queryKey: ["mf-search", query, category], queryFn: () => searchMutualFunds(query, category || undefined), enabled: ready, gcTime: 0 });
  const rows = ready && !search.isError ? search.data || [] : [];
  return <FundPanel title="Mutual Fund Search"><label className="block space-y-1"><span>Scheme name or code</span><input className={fundInput} value={draft} onChange={e => setDraft(e.target.value)} /></label><label className="block space-y-1"><span>Search category</span><select className={fundInput} value={category} onChange={e => setCategory(e.target.value)}>{["", ...categories, "Debt"].map(c => <option key={c} value={c}>{c || "All categories"}</option>)}</select></label>
    {draft.trim().length < 2 ? <p className="text-terminal-muted">Type at least 2 characters to search.</p> : !ready || search.isPending ? <p role="status">Searching funds…</p> : search.isError ? <><p role="alert" className="text-terminal-neg">Search unavailable. Your query is kept; retry manually.</p><button className={fundButton} onClick={() => void search.refetch()}>Retry search</button></> : !rows.length ? <p>No matching funds returned.</p> : <><p className="text-terminal-muted">Showing {Math.min(50, rows.length)} of {rows.length} returned funds. Select a scheme to inspect it and add it to comparison.</p><FundTable title="Fund search results" headers={["Scheme", "Fund house", "NAV · INR", "1Y return"]}>{rows.slice(0, 50).map(row => <tr key={row.scheme_code}><th scope="row" className={`${cell} min-w-64 text-left font-normal`}><button className={`${fundButton} w-full text-left text-terminal-accent`} onClick={() => onSelect(row)}>{row.scheme_name}</button><p className="mt-1 text-terminal-muted">Code {row.scheme_code}</p></th><td className={`${cell} min-w-48`}>{row.fund_house || "Not supplied"}</td><td className={`${cell} whitespace-nowrap`}>{num(row.nav)}</td><td className={`${cell} whitespace-nowrap`}>{pct(row.returns_1y)}</td></tr>)}</FundTable></>}
  </FundPanel>;
}
