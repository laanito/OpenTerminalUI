import type { ReactNode } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fnoControl, fnoNumber, isFiniteValue } from "./FnoUI";
export const fnoTable = "w-full text-sm [&_th]:whitespace-nowrap [&_th]:px-3 [&_th]:py-3 [&_th]:text-left [&_th]:font-normal [&_td]:px-3 [&_td]:py-3 [&_td]:tabular-nums [&_tbody_tr]:border-t [&_tbody_tr]:border-terminal-border";
export function fnoScopeMatches(value: { symbol?: unknown; expiry_date?: unknown } | undefined, symbol: string, expiry: string) { return Boolean(value && typeof value === "object" && value.symbol === symbol && value.expiry_date === expiry); }
export function FnoPanel({ title, children }: { title: string; children: ReactNode }) { return <section aria-label={title} className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3"><h2 className="text-base">{title}</h2>{children}</section>; }
export function FnoReadState({ enabled, pending, error, matches, name, children }: { enabled: boolean; pending: boolean; error: boolean; matches: boolean; name: string; children: ReactNode }) {
  if (!enabled) return <p role="status" className="text-terminal-muted">{name} waits for a listed expiry. Check the workspace scope above.</p>;
  if (pending) return <p role="status" className="text-terminal-muted">Loading {name.toLowerCase()}…</p>;
  if (error || !matches) return <p role="alert" className="text-terminal-neg">{name} is unavailable or does not match this symbol/expiry. Refresh to retry; no previous values are shown.</p>;
  return children;
}
export function FnoRefresh({ title, pending, disabled, onClick }: { title: string; pending: boolean; disabled: boolean; onClick: () => void }) { return <button className={fnoControl} disabled={disabled || pending} onClick={onClick}>{pending ? `Refreshing ${title.toLowerCase()}…` : `Refresh ${title}`}</button>; }
export function FnoPlot({ data, series }: { data: { strike: number; [key: string]: number | null }[]; series: { key: string; label: string; color: string }[] }) {
  if (!data.some(row => series.some(item => isFiniteValue(row[item.key])))) return <p className="text-terminal-muted">No numeric observations returned for plotting.</p>;
  return <div className="h-64 min-w-0 w-full"><ResponsiveContainer width="100%" height="100%"><BarChart data={data}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#2a2f3a" /><XAxis dataKey="strike" tick={{ fill: "#aab4c2", fontSize: 12 }} /><YAxis domain={[(min: number) => Math.min(0, min), (max: number) => Math.max(0, max)]} tick={{ fill: "#aab4c2", fontSize: 12 }} /><Tooltip contentStyle={{ background: "#0c0f14", borderColor: "#657186", color: "#e2e8f0" }} itemStyle={{ color: "#e2e8f0" }} formatter={(v: unknown) => fnoNumber(v)} /><Legend wrapperStyle={{ fontSize: 14 }} />{series.map(item => <Bar isAnimationActive={false} key={item.key} dataKey={item.key} name={item.label} fill={item.color} />)}</BarChart></ResponsiveContainer></div>;
}
