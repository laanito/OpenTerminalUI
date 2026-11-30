import type { StrikeData } from "../types/fno";
import { fnoNumber, isFiniteValue } from "./FnoUI";
import { FnoPlot, fnoTable } from "./FnoReadUI";
export function OIChart({ rows, title = "Open interest by strike" }: { rows: StrikeData[]; title?: string }) {
  const data = rows.filter(row => row && isFiniteValue(row.strike_price)).map(row => ({ strike: row.strike_price, calls: isFiniteValue(row.ce?.oi) ? row.ce.oi : null, puts: isFiniteValue(row.pe?.oi) ? row.pe.oi : null }));
  return <section aria-label={title} className="min-w-0 space-y-3"><h2 className="text-base">{title}</h2><FnoPlot data={data} series={[{ key: "calls", label: "Call open interest", color: "#ff9f1a" }, { key: "puts", label: "Put open interest", color: "#00c176" }]} /><div role="region" aria-label="Exact open-interest observations" tabIndex={0} className="max-h-96 overflow-auto"><table className={fnoTable}><caption className="text-left">Exact returned open interest · native strike/returned OI units</caption><thead><tr><th scope="col">Strike</th><th scope="col">Call open interest</th><th scope="col">Put open interest</th></tr></thead><tbody>{data.map(row => <tr key={row.strike}><th scope="row">{fnoNumber(row.strike)}</th><td>{fnoNumber(row.calls)}</td><td>{fnoNumber(row.puts)}</td></tr>)}{!data.length && <tr><td colSpan={3}>No open-interest rows returned.</td></tr>}</tbody></table></div></section>;
}
