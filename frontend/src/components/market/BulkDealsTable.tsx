import { useBulkDeals } from "../../hooks/useStocks";
import { useDisplayCurrency } from "../../hooks/useDisplayCurrency";

export function BulkDealsTable() {
  const { formatMoney } = useDisplayCurrency();
  const query = useBulkDeals();
  const failed = query.isError || Boolean(query.data?.error);
  const supplied = Array.isArray(query.data?.data) ? query.data.data : [];
  const rows = supplied.filter(row => row && typeof row.symbol === "string" && typeof row.clientName === "string" && ["BUY", "SELL"].includes(String(row.buySell)) && [row.quantity, row.tradePrice].every(value => value !== null && value !== "" && Number.isFinite(Number(value))));
  return <section aria-label="Bulk deals" className="min-w-0 rounded border border-terminal-border bg-terminal-panel p-3">
    <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-base">Bulk Deals</h2><button className="min-h-11 rounded border border-terminal-border px-3 text-sm disabled:opacity-50" disabled={query.isFetching} onClick={() => void query.refetch()}>{query.isFetching ? "Checking deals…" : "Refresh deals"}</button></div>
    <p className="my-3 text-sm text-terminal-muted">NSE report · native trade prices in INR, converted for display when FX is available. This report is not a live feed.</p>
    {failed ? <p role="alert" className="text-sm text-terminal-neg">Bulk deals unavailable. Refresh to retry; no previous deals are shown.</p> : query.isPending ? <p role="status">Loading bulk deals…</p> : !rows.length ? <p className="text-sm text-terminal-muted">No usable bulk deals returned.</p> : <>
      <div role="region" aria-label="Bulk deal values" tabIndex={0} className="max-h-[32rem] overflow-auto rounded border border-terminal-border focus-visible:outline focus-visible:outline-terminal-accent">
        <table className="w-full min-w-[44rem] text-sm"><caption className="sr-only">Returned NSE bulk deals</caption><thead><tr>{["Symbol", "Client", "Side", "Quantity · units", "Trade price"].map(label => <th scope="col" key={label} className="whitespace-nowrap border-b border-terminal-border p-3 text-left font-normal text-terminal-muted">{label}</th>)}</tr></thead><tbody>{rows.slice(0, 10).map((row, i) => <tr key={i} className="border-b border-terminal-border last:border-0"><th scope="row" className="whitespace-nowrap p-3 text-left align-top font-normal text-terminal-accent">{String(row.symbol)}</th><td className="min-w-64 max-w-sm whitespace-normal p-3 align-top">{String(row.clientName)}</td><td className="whitespace-nowrap p-3 align-top">{String(row.buySell)}</td><td className="whitespace-nowrap p-3 align-top tabular-nums">{Number(row.quantity).toLocaleString(undefined, { maximumFractionDigits: 9 })}</td><td className="whitespace-nowrap p-3 align-top tabular-nums">{formatMoney(Number(row.tradePrice), "INR")}</td></tr>)}</tbody></table>
      </div><p className="mt-3 text-sm text-terminal-muted">Showing {Math.min(10, rows.length)} of {rows.length} usable returned deals.{rows.length !== supplied.length ? " Rows with incomplete trade fields were omitted." : ""}</p>
    </>}
  </section>;
}
