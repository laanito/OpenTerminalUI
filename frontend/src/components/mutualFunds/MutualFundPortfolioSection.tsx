import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { deleteMutualFundHolding, fetchMutualFundPortfolio } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useDisplayCurrency } from "../../hooks/useDisplayCurrency";
import { cell, finite, FundPanel, FundTable, fundButton, num, pct } from "./FundUI";
export function MutualFundPortfolioSection({ refreshToken = 0 }: { refreshToken?: number }) {
  const { formatMoney } = useDisplayCurrency(); const { user } = useAuth();
  const owner = useRef(user?.id); owner.current = user?.id;
  useEffect(() => { owner.current = user?.id; return () => { owner.current = undefined; }; }, [user?.id]);
  const [confirm, setConfirm] = useState<string | null>(null);
  const query = useQuery({ queryKey: ["mf-owned-holdings", user?.id, refreshToken], enabled: Boolean(user?.id), gcTime: 0, staleTime: 0, queryFn: fetchMutualFundPortfolio });
  const items = !user?.id || query.isError ? [] : query.data?.items || [];
  const deletion = useMutation({
    mutationFn: async (request: { id: string; owner: string }) => {
      if (request.owner !== owner.current) throw new Error("Account changed");
      await deleteMutualFundHolding(request.id);
    }, retry: false,
    onSuccess: (_, request) => { if (request.owner === owner.current) { setConfirm(null); void query.refetch(); } },
  });
  const resetDeletion = deletion.reset;
  useEffect(() => { setConfirm(null); resetDeletion(); }, [user?.id, resetDeletion]);
  const ownDeletion = deletion.variables?.owner === user?.id;
  const deleting = ownDeletion && deletion.isPending;
  const invested = items.every(r => finite(r.invested_amount)) ? items.reduce((s, r) => s + r.invested_amount, 0) : null;
  const current = items.every(r => finite(r.current_value)) ? items.reduce((s, r) => s + r.current_value, 0) : null;
  const pnl = invested !== null && current !== null ? current - invested : null;
  const categories = Object.entries(items.reduce<Record<string, number>>((m, r) => { if (finite(r.current_value) && r.current_value > 0) m[r.category || "Other"] = (m[r.category || "Other"] || 0) + r.current_value; return m; }, {})).map(([name, value]) => ({ name, value }));
  return <div className="min-w-0 space-y-4"><FundPanel title="Stored fund holdings"><p className="text-terminal-muted">Account-scoped fund store · separate from the main portfolio transaction ledger. Older unassigned holdings require host-administrator review; they are preserved but hidden until assigned.</p><button className={fundButton} disabled={query.isFetching} onClick={() => void query.refetch()}>Refresh holdings</button>{ownDeletion && deletion.isSuccess && <p role="status">Deletion confirmed. Holdings are refreshed separately.</p>}{ownDeletion && deletion.isError && <p role="alert" className="text-terminal-neg">Deletion was not confirmed. Refresh holdings to check before retrying.</p>}{!user?.id ? <p>Sign in to load your fund holdings.</p> : query.isError ? <p role="alert" className="text-terminal-neg">Holdings unavailable. No previous balances are shown.</p> : query.isPending ? <p role="status">Loading stored fund holdings…</p> : !items.length ? <p>No stored fund holdings returned.</p> : <><dl className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{[["Recorded cost", formatMoney(invested, "INR")], ["Current value", formatMoney(current, "INR")], ["Unrealized P&L", formatMoney(pnl, "INR")], ["Return on cost", invested && pnl !== null ? pct(pnl / invested * 100) : "Not supplied"]].map(([label, v]) => <div key={label} className="min-w-0 rounded border border-terminal-border p-3"><dt className="text-terminal-muted">{label}</dt><dd className="mt-2">{v}</dd></div>)}</dl><p className="text-terminal-muted">Money values use the display currency when FX is available; average/current NAV columns retain native INR per unit.</p><FundTable title="Stored mutual fund holdings" headers={["Scheme", "Units", "Average NAV · INR", "Current NAV · INR", "Recorded cost", "Current value", "P&L", "P&L %", "Action"]}>{items.map(r => <tr key={r.id}><th scope="row" className={`${cell} min-w-72 text-left font-normal`}>{r.scheme_name}</th>{[num(r.units), num(r.avg_nav), num(r.current_nav), formatMoney(r.invested_amount, "INR"), formatMoney(r.current_value, "INR"), formatMoney(r.pnl, "INR"), pct(r.pnl_pct)].map((v, i) => <td key={i} className={`${cell} whitespace-nowrap`}>{v}</td>)}<td className={`${cell} min-w-52`}>{confirm === r.id ? <div className="space-y-2"><p>Delete {r.scheme_name} from the shared fund store?</p><button disabled={deleting} className={fundButton} onClick={() => user?.id && deletion.mutate({ id: r.id, owner: user.id })}>Confirm deletion</button><button disabled={deleting} className={fundButton} onClick={() => setConfirm(null)}>Cancel deletion</button></div> : <button disabled={deleting} className={fundButton} aria-label={`Delete ${r.scheme_name}`} onClick={() => setConfirm(r.id)}>Delete holding</button>}</td></tr>)}</FundTable></>}</FundPanel>{items.length > 0 && !query.isError && !query.isPending && <FundPanel title="Allocation by Category"><div className="grid min-w-0 gap-3 md:grid-cols-2"><div className="h-72 min-w-0"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={categories} dataKey="value" nameKey="name" outerRadius={95} isAnimationActive={false}>{categories.map((r, i) => <Cell key={r.name} fill={["#ff9f1a", "#00c176", "#4f91ff", "#ffb74d"][i % 4]} />)}</Pie><Tooltip formatter={value => formatMoney(finite(value) ? value : undefined, "INR")} contentStyle={{ backgroundColor: "var(--ot-color-surface-1)", color: "var(--ot-color-text-primary)", whiteSpace: "normal", overflowWrap: "anywhere", maxWidth: 260 }} itemStyle={{ color: "var(--ot-color-text-primary)" }} /></PieChart></ResponsiveContainer></div><dl className="space-y-3">{categories.map(r => <div key={r.name} className="rounded border border-terminal-border p-3"><dt>{r.name}</dt><dd>{formatMoney(r.value, "INR")}</dd></div>)}</dl></div></FundPanel>}</div>;
}
