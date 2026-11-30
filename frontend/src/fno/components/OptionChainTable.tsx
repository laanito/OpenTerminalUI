import { useEffect, useMemo, useRef, useState } from "react";
import type { StrikeData } from "../types/fno";
import { fnoControl, fnoNumber, isFiniteValue, priceUnit } from "./FnoUI";

type SortKey = "strike" | "ce_oi" | "ce_oi_change" | "pe_oi" | "pe_oi_change";
type Leg = { side: "CE" | "PE"; strike: number; ltp: number };
type Props = { rows: StrikeData[]; atmStrike: number; market?: string; scopeKey?: string };
function sortValue(row: StrikeData, key: SortKey) {
  const value = key === "strike" ? row.strike_price : key === "ce_oi" ? row.ce?.oi : key === "ce_oi_change" ? row.ce?.oi_change : key === "pe_oi" ? row.pe?.oi : row.pe?.oi_change;
  return isFiniteValue(value) ? value : null;
}
export function OptionChainTable({ rows, atmStrike, market, scopeKey = "" }: Props) {
  const [sortKey, setSortKey] = useState<SortKey>("strike");
  const [asc, setAsc] = useState(true);
  const [showGreeks, setShowGreeks] = useState(false);
  const [showActivity, setShowActivity] = useState(false);
  const [selectedLeg, setSelectedLeg] = useState<Leg | null>(null);
  const [notice, setNotice] = useState(""), [failed, setFailed] = useState(false);
  const saved = useRef(false);
  useEffect(() => { setSelectedLeg(null); setNotice(""); setFailed(false); saved.current = false; }, [scopeKey, rows]);
  const sorted = useMemo(() => [...rows].sort((a, b) => {
    const av = sortValue(a, sortKey), bv = sortValue(b, sortKey);
    if (av === null) return bv === null ? 0 : 1;
    if (bv === null) return -1;
    return (asc ? 1 : -1) * (av - bv);
  }), [rows, sortKey, asc]);
  const choose = (leg: Leg) => { saved.current = false; setSelectedLeg(leg); setNotice(""); setFailed(false); };
  const persistLeg = () => {
    if (!selectedLeg || saved.current) return;
    saved.current = true;
    try {
      const key = "fno_strategy_pending_legs", raw = localStorage.getItem(key), current = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(current)) throw new Error("Unreadable draft");
      localStorage.setItem(key, JSON.stringify([...current, selectedLeg]));
      window.dispatchEvent(new Event("fno:add-leg"));
      setNotice(`${selectedLeg.side === "CE" ? "Call" : "Put"} ${fnoNumber(selectedLeg.strike)} added to the browser strategy draft.`);
      setFailed(false); setSelectedLeg(null);
    } catch { saved.current = false; setFailed(true); setNotice("Could not update the browser strategy draft. Your selection is kept; retry manually."); }
  };
  const heading = (label: string, key?: SortKey) => <th scope="col" className="whitespace-nowrap px-3 py-2 text-right font-normal" aria-sort={key ? sortKey === key ? asc ? "ascending" : "descending" : "none" : undefined}>{key ? <button className={fnoControl} onClick={() => { if (key === sortKey) setAsc(v => !v); else { setSortKey(key); setAsc(true); } }}>{label}{key === sortKey ? asc ? " ↑" : " ↓" : ""}</button> : label}</th>;
  const premium = (row: StrikeData, side: "CE" | "PE") => {
    const value = (side === "CE" ? row.ce : row.pe)?.ltp;
    return <td className="px-3 py-2 text-right tabular-nums">{isFiniteValue(value) && value >= 0 ? <button className={`${fnoControl} text-terminal-accent`} aria-label={`Inspect ${side === "CE" ? "call" : "put"} at strike ${row.strike_price}`} onClick={() => choose({ side, strike: row.strike_price, ltp: value })}>{fnoNumber(value)}</button> : "Not supplied"}</td>;
  };
  const valueCell = (value: unknown) => <td className="whitespace-nowrap px-3 py-2 text-right tabular-nums">{fnoNumber(value)}</td>;
  return <section aria-label="Option chain strikes" className="min-w-0 rounded border border-terminal-border bg-terminal-panel text-sm">
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-terminal-border p-3"><h2 className="text-base">Option chain strikes</h2><div className="flex flex-wrap gap-2"><button className={fnoControl} aria-expanded={showActivity} onClick={() => setShowActivity(v => !v)}>{showActivity ? "Hide activity columns" : "Show activity columns"}</button><button className={fnoControl} aria-expanded={showGreeks} onClick={() => setShowGreeks(v => !v)}>{showGreeks ? "Hide Greeks" : "Show Greeks"}</button></div></div>
    <p className="p-3 text-terminal-muted">Native prices/strikes: {priceUnit(market)}. Open interest/volume: returned units.</p>
    <div role="region" aria-label="Scrollable option chain table" tabIndex={0} className="max-h-[540px] overflow-auto focus-visible:outline focus-visible:outline-terminal-accent">
      <table className="w-full text-sm"><caption className="sr-only">Calls, strike prices and puts. ATM marks the returned at-the-money strike.</caption><thead className="sticky top-0 z-10 bg-terminal-panel text-terminal-muted"><tr>{showGreeks && <>{heading("Call theta")}{heading("Call delta")}</>}{heading("Call open interest", "ce_oi")}{showActivity && <>{heading("Call OI change", "ce_oi_change")}{heading("Call volume")}{heading("Call IV · %")}</>}{heading(`Call last price · ${priceUnit(market)}`)}{heading("Strike", "strike")}{heading(`Put last price · ${priceUnit(market)}`)}{showActivity && <>{heading("Put IV · %")}{heading("Put volume")}{heading("Put OI change", "pe_oi_change")}</>}{heading("Put open interest", "pe_oi")}{showGreeks && <>{heading("Put delta")}{heading("Put theta")}</>}</tr></thead>
        <tbody>{sorted.map(row => <tr key={row.strike_price} className={`border-t border-terminal-border ${row.strike_price === atmStrike ? "bg-terminal-accent/10" : ""}`}>
          {showGreeks && <>{valueCell(row.ce?.greeks?.theta)}{valueCell(row.ce?.greeks?.delta)}</>}{valueCell(row.ce?.oi)}{showActivity && <>{valueCell(row.ce?.oi_change)}{valueCell(row.ce?.volume)}{valueCell(row.ce?.iv)}</>}{premium(row, "CE")}<th scope="row" className="whitespace-nowrap px-3 py-2 text-right font-semibold tabular-nums">{fnoNumber(row.strike_price)}{row.strike_price === atmStrike && <span className="ml-2 text-terminal-accent">ATM</span>}</th>{premium(row, "PE")}{showActivity && <>{valueCell(row.pe?.iv)}{valueCell(row.pe?.volume)}{valueCell(row.pe?.oi_change)}</>}{valueCell(row.pe?.oi)}{showGreeks && <>{valueCell(row.pe?.greeks?.delta)}{valueCell(row.pe?.greeks?.theta)}</>}
        </tr>)}{!sorted.length && <tr><td colSpan={5 + (showActivity ? 6 : 0) + (showGreeks ? 4 : 0)} className="p-3 text-terminal-muted">No strikes returned.</td></tr>}</tbody>
      </table>
    </div>
    {showGreeks && <p className="p-3 text-terminal-muted">Greek values are shown as returned. This chain service has separate model and unit conventions from the standalone calculator.</p>}
    {selectedLeg && <div role="region" aria-label="Selected option leg" className="space-y-3 border-t border-terminal-border p-3"><p>{selectedLeg.side === "CE" ? "Call" : "Put"} · strike {fnoNumber(selectedLeg.strike)} · last price {fnoNumber(selectedLeg.ltp)} {priceUnit(market)}</p><p className="text-terminal-muted">Add this leg to the browser strategy draft, then review the symbol and expiry in Strategy. This does not place an order.</p><div className="flex flex-wrap gap-3"><button className={fnoControl} onClick={persistLeg}>Add to strategy draft</button><button className={fnoControl} onClick={() => { setSelectedLeg(null); setNotice(""); }}>Close leg</button></div></div>}
    {notice && <p role={failed ? "alert" : "status"} className={`p-3 ${failed ? "text-terminal-neg" : "text-terminal-muted"}`}>{notice}</p>}
  </section>;
}
