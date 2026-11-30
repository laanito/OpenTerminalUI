import type { ChainSummary } from "../types/fno";
import { fnoNumber, priceUnit } from "./FnoUI";
type Props = { symbol: string; expiry: string; spotPrice?: number; market?: string; summary?: ChainSummary };
export function StrikeSummaryBar({ symbol, expiry, spotPrice, market, summary }: Props) {
  const values: [string, unknown][] = [["Underlying spot", spotPrice], ["At-the-money IV · %", summary?.atm_iv], ["IV rank · returned scale", summary?.iv_rank], ["IV percentile · returned scale", summary?.iv_percentile], ["Put/call open-interest ratio", summary?.pcr?.pcr_oi], ["Max-pain strike", summary?.max_pain]];
  return <section aria-label="Contract summary" className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3 text-sm"><h2 className="text-base">Contract summary</h2><p className="text-terminal-muted">{symbol} · {expiry || "No expiry selected"} · prices/strikes in {priceUnit(market)}. Summary metrics are separate returned calculations.</p><dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-3">{values.map(([label, value]) => <div key={label} className="min-w-0 rounded border border-terminal-border p-3"><dt className="text-terminal-muted">{label}</dt><dd className="mt-2 text-base tabular-nums">{fnoNumber(value)}</dd></div>)}</dl></section>;
}
