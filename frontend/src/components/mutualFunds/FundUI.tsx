import { useEffect, useRef, useState, type ReactNode } from "react";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
export const fundButton = "min-h-11 rounded border border-terminal-border px-3 py-2 text-sm disabled:opacity-50";
export const fundInput = "min-h-11 w-full rounded border border-terminal-border bg-terminal-bg px-3 text-sm";
export const periods = ["1m", "3m", "6m", "1y", "3y", "5y"] as const;
export const categories = ["Large Cap", "Mid Cap", "Small Cap", "ELSS", "Flexi Cap", "Index Fund"];
export const finite = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);
export const num = (v: unknown) => finite(v) ? String(v) : "Not supplied";
export const pct = (v: unknown) => finite(v) ? `${v.toFixed(2)}%` : "Not supplied";
export function FundPanel({ title, children }: { title: string; children: ReactNode }) { return <section aria-label={title} className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3"><h2 className="text-base">{title}</h2>{children}</section>; }
export function FundTable({ title, headers, children }: { title: string; headers: string[]; children: ReactNode }) { return <div role="region" aria-label={title} tabIndex={0} className="max-h-[34rem] overflow-auto rounded border border-terminal-border focus-visible:outline focus-visible:outline-terminal-accent"><table className="w-full min-w-[38rem] text-sm"><caption className="sr-only">{title}</caption><thead><tr>{headers.map(h => <th scope="col" key={h} className="whitespace-nowrap border-b border-terminal-border p-3 text-left font-normal text-terminal-muted">{h}</th>)}</tr></thead><tbody>{children}</tbody></table></div>; }
export const cell = "border-b border-terminal-border p-3 align-top last:border-0";
export function FundChart({ rows, series }: { rows: Record<string, unknown>[]; series: { key: string; name: string }[] }) { return rows.length ? <div className="h-72 min-w-0"><ResponsiveContainer width="100%" height="100%"><LineChart data={rows} margin={{ top: 12, right: 16, bottom: 8, left: 0 }}><XAxis dataKey="date" tick={{ fill: "var(--ot-color-text-muted)", fontSize: 12 }} minTickGap={45} /><YAxis domain={["auto", "auto"]} tick={{ fill: "var(--ot-color-text-muted)", fontSize: 12 }} width={65} /><Tooltip contentStyle={{ backgroundColor: "var(--ot-color-surface-1)", color: "var(--ot-color-text-primary)", borderColor: "var(--ot-color-border-default)", maxWidth: 280, whiteSpace: "normal", overflowWrap: "anywhere", fontSize: 14 }} itemStyle={{ color: "var(--ot-color-text-primary)" }} />{series.map((s, i) => <Line key={s.key} type="monotone" dataKey={s.key} name={s.name} stroke={["#ff9f1a", "#00c176", "#4f91ff", "#ffb74d", "#b89fff"][i % 5]} dot={false} isAnimationActive={false} connectNulls={false} />)}</LineChart></ResponsiveContainer></div> : <p className="text-terminal-muted">No usable history returned for this scope.</p>; }
export function useFundRun<T>(scope: string) {
  const generation = useRef(0), busy = useRef<string | null>(null);
  const [state, setState] = useState<{ scope: string; value?: T; pending?: boolean; error?: boolean }>({ scope });
  useEffect(() => { generation.current++; return () => { generation.current++; busy.current = null; }; }, [scope]);
  const run = async (work: () => Promise<T>) => { if (busy.current === scope) return; busy.current = scope; const id = ++generation.current; setState({ scope, pending: true }); try { const value = await work(); if (id === generation.current) setState({ scope, value }); } catch { if (id === generation.current) setState({ scope, error: true }); } finally { if (id === generation.current) busy.current = null; } };
  return { ...(state.scope === scope ? state : { scope }), run };
}
export function FundUnavailable({ title }: { title: string }) { return <FundPanel title={title}><p className="text-terminal-muted">This retained view is not connected to fund-specific results. No example rankings, returns or holdings overlap are shown.</p></FundPanel>; }
