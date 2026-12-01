import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../../api/base";
import type { DegradedInfo } from "../../../api/types";
import { DegradedBanner } from "../../../components/common/DegradedBanner";

type Section = "screener" | "credit-spreads" | "migrations";
type Row = Record<string, unknown>;
const views: { id: Section; label: string; path: string; collection: string }[] = [
  { id: "screener", label: "Bond Screener", path: "/bonds/screener", collection: "bonds" },
  { id: "credit-spreads", label: "Credit Spreads", path: "/bonds/credit-spreads", collection: "history" },
  { id: "migrations", label: "Rating Migrations", path: "/bonds/ratings-migration", collection: "migrations" },
];
const fields: Record<Section, { key: string; label: string; numeric?: boolean }[]> = {
  screener: [
    { key: "isin", label: "ISIN" }, { key: "issuer", label: "Issuer" },
    { key: "coupon", label: "Coupon · reported %", numeric: true },
    { key: "maturity_date", label: "Maturity date" }, { key: "rating", label: "Rating" },
    { key: "yield", label: "Yield · reported %", numeric: true },
    { key: "price", label: "Price · native", numeric: true }, { key: "type", label: "Issuer type" },
  ],
  "credit-spreads": [
    { key: "date", label: "Observation date" },
    { key: "ig_yield", label: "IG yield · reported %", numeric: true },
    { key: "hy_yield", label: "HY yield · reported %", numeric: true },
    { key: "spread", label: "Spread · reported bps", numeric: true },
  ],
  migrations: [
    { key: "issuer", label: "Issuer" }, { key: "old_rating", label: "Previous rating" },
    { key: "new_rating", label: "New rating" }, { key: "action", label: "Reported action" },
    { key: "date", label: "Action date" },
  ],
};
const control = "min-h-11 min-w-0 max-w-full rounded border border-terminal-border bg-terminal-bg px-3 py-2 text-sm disabled:opacity-50";
const finite = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
const number = (value: unknown) => finite(value) ? value.toLocaleString("en-US", { maximumFractionDigits: 12 }) : "Not supplied";
const text = (value: unknown) => typeof value === "string" && value.trim() ? value : "Not supplied";
function date(value: unknown): string | null {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
  const parsed = new Date(value);
  return Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value ? value : null;
}

export function BondsPage() {
  const [section, setSection] = useState<Section>("screener");
  const [draft, setDraft] = useState({ rating: "", type: "" });
  const [applied, setApplied] = useState(draft);
  const [showPlot, setShowPlot] = useState(false);
  const view = views.find(item => item.id === section)!;
  const query = useQuery({
    queryKey: ["bonds-readable", section, section === "screener" ? applied : null],
    queryFn: async () => {
      const { data } = await api.get(view.path, section === "screener" ? {
        params: { rating: applied.rating || undefined, issuer_type: applied.type || undefined },
      } : undefined);
      const rows = data?.[view.collection];
      const degraded = data?.degraded;
      if (!Array.isArray(rows) || rows.some(row => !row || typeof row !== "object" || Array.isArray(row))
        || (degraded != null && (typeof degraded !== "object" || typeof degraded.reason !== "string"
          || (degraded.source != null && typeof degraded.source !== "string")))) {
        throw new Error("Unreadable bond response");
      }
      return { rows: rows as Row[], degraded: degraded as DegradedInfo | undefined };
    },
    staleTime: 60_000,
    retry: false,
  });
  const data = query.isError ? undefined : query.data;
  const withheld = Boolean(data?.degraded && data.degraded.source !== "stale_cache");
  const rows = !data || withheld ? [] : data.rows;
  const datedRows = [...rows].sort((a, b) => String(a.date).localeCompare(String(b.date)));
  const validDates = rows.every(row => date(row.date)) && new Set(rows.map(row => row.date)).size === rows.length;
  const plotAvailable = section === "credit-spreads" && rows.length >= 2 && validDates
    && rows.filter(row => finite(row.spread)).length >= 2;
  const plotRows = datedRows.map(row => ({ date: row.date as string, spread: finite(row.spread) ? row.spread : null }));
  const latest = section === "credit-spreads" && validDates ? datedRows[datedRows.length - 1] : undefined;
  const spreads = rows.map(row => row.spread).filter(finite);

  return (
    <main aria-label="Bonds compatibility workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
      <header className="space-y-2">
        <h1 className="text-xl font-semibold text-terminal-accent">Bonds & Fixed Income</h1>
        <p className="rounded border border-terminal-warn/60 bg-terminal-warn/10 p-3 text-terminal-warn">
          Compatibility page · hidden from general navigation. No live fixed-income source is connected.
        </p>
      </header>
      <section aria-label="Bond query scope" className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3">
        <nav aria-label="Bond views" className="flex flex-wrap gap-2">
          {views.map(item => (
            <button key={item.id} className={`${control} ${section === item.id ? "border-terminal-accent text-terminal-accent" : ""}`}
              aria-pressed={section === item.id} onClick={() => setSection(item.id)}>{item.label}</button>
          ))}
        </nav>
        {section === "screener" && (
          <form className="flex min-w-0 flex-wrap items-end gap-3" onSubmit={event => { event.preventDefault(); setApplied({ ...draft }); }}>
            <label className="min-w-0 space-y-1"><span className="block">Rating filter</span>
              <select className={control} value={draft.rating} onChange={event => setDraft({ ...draft, rating: event.target.value })}>
                <option value="">All ratings</option>{["AAA", "AA+", "AA", "SOV"].map(value => <option key={value}>{value}</option>)}
              </select>
            </label>
            <label className="min-w-0 space-y-1"><span className="block">Issuer type filter</span>
              <select className={control} value={draft.type} onChange={event => setDraft({ ...draft, type: event.target.value })}>
                <option value="">All issuer types</option>{["Corporate", "G-Sec", "Banking", "PSU"].map(value => <option key={value}>{value}</option>)}
              </select>
            </label>
            <button className={control}>Apply bond filters</button>
            {JSON.stringify(draft) !== JSON.stringify(applied) && <p role="status">Unapplied changes · results retain the applied filters.</p>}
          </form>
        )}
        <div className="flex min-w-0 flex-wrap items-center justify-between gap-3">
          <h2 className="text-base">Applied scope · {view.label}</h2>
          <button className={control} disabled={query.isFetching} onClick={() => void query.refetch()}>
            {query.isFetching ? "Refreshing bond view…" : "Refresh bond view"}
          </button>
        </div>
        <p className="text-terminal-muted">{section === "screener"
          ? `Rating: ${applied.rating || "all"} · issuer type: ${applied.type || "all"}. Retained legacy filter taxonomy; independent of the workspace market.`
          : "All returned records · no date window or universe is supplied by this endpoint."}</p>
        <details>
          <summary className="min-h-11 cursor-pointer py-3 text-terminal-accent">Units and source coverage</summary>
          <p className="py-2 text-terminal-muted">Currency, price basis, yield convention, rating agency, universe and source observation timestamps are not supplied.
            Values retain the existing reported %/bps labels without conversion or independent verification. Dates are returned record dates, not a freshness guarantee.
            A provider and unit/provenance validation are required before these records establish usable market coverage.</p>
        </details>
      </section>
      {query.isPending ? <p role="status">Loading bond records…</p> : query.isError ? (
        <p role="alert" className="rounded border border-terminal-neg p-3 text-terminal-neg">Bond retrieval failed or returned unreadable records. Refresh to retry; no previous records, summary or plot are shown.</p>
      ) : data && <>
        <DegradedBanner info={data.degraded} className="!text-sm" />
        {data.degraded?.source === "stale_cache" && <p role="status" className="text-terminal-warn">Stale cached bond records · verify against the original source.</p>}
        {!data.rows.length ? <p role="status">No bond records returned for this view. This does not establish that the market has no matching instruments or actions.</p>
          : withheld ? <p role="status">Non-live fallback bond records are withheld.</p> : <>
            {section === "credit-spreads" && <section aria-label="Returned spread context" className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3">
              <h2 className="text-base">Returned spread observations</h2>
              {latest ? <dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-4">
                {[['Latest returned date', text(latest.date)], ['IG yield · reported %', number(latest.ig_yield)], ['HY yield · reported %', number(latest.hy_yield)], ['Spread · reported bps', number(latest.spread)]].map(([label, value]) => (
                  <div key={label} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1">{value}</dd></div>
                ))}
              </dl> : <p>Latest observation unavailable · some dates are missing, invalid or duplicated.</p>}
              <p>Returned spread range · reported bps: {spreads.length ? `${number(Math.min(...spreads))} to ${number(Math.max(...spreads))}` : "Not supplied"}. {spreads.length} of {rows.length} records supply a numeric spread; this is not a fixed 30-day range.</p>
              {plotAvailable ? <>
                <button className={control} aria-expanded={showPlot} onClick={() => setShowPlot(!showPlot)}>{showPlot ? "Hide spread plot" : "Show spread plot"}</button>
                {showPlot && <div role="region" aria-label="Returned credit spread plot" className="h-72 min-w-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={plotRows} margin={{ top: 16, right: 16, bottom: 24, left: 16 }}>
                      <CartesianGrid stroke="#334155" strokeDasharray="3 3" />
                      <XAxis dataKey="date" tick={{ fill: "#94a3b8", fontSize: 14 }} minTickGap={48} />
                      <YAxis width={72} tick={{ fill: "#94a3b8", fontSize: 14 }} />
                      <Tooltip formatter={value => [number(value), "Spread · reported bps"]} contentStyle={{ background: "#0f1720", border: "1px solid #334155" }} />
                      <Line type="linear" dataKey="spread" stroke="#FF6B00" dot connectNulls={false} isAnimationActive={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>}
                <p className="text-terminal-muted">Chronological record order, equally spaced observations; gaps in reported spread values remain gaps. Exact dates and numbers are in the table.</p>
              </> : <p>Plot unavailable · needs at least two numeric spreads with distinct valid dates for every returned record. No observations are fabricated.</p>}
            </section>}
            <section aria-label="Exact bond records" className="min-w-0 space-y-2">
              <h2 className="text-base">{view.label} · {rows.length} returned records</h2>
              <div role="region" aria-label="Scrollable bond records" tabIndex={0} className="min-w-0 overflow-auto rounded border border-terminal-border focus-visible:outline focus-visible:outline-terminal-accent">
                <table className="w-full text-sm">
                  <caption className="sr-only">{view.label} returned values</caption>
                  <thead><tr>{fields[section].map(field => <th key={field.key} scope="col" className={`whitespace-nowrap border-b border-terminal-border bg-terminal-panel px-3 py-3 font-medium ${field.numeric ? "text-right" : "text-left"}`}>{field.label}</th>)}</tr></thead>
                  <tbody>{rows.map((row, index) => <tr key={index} className="border-b border-terminal-border/40">
                    {fields[section].map(field => <td key={field.key} className={`px-3 py-3 align-top ${field.numeric ? "whitespace-nowrap text-right tabular-nums" : "min-w-[8rem] whitespace-pre-wrap"} ${field.key === "issuer" ? "min-w-[20rem]" : ""}`}>
                      {field.numeric ? number(row[field.key]) : text(row[field.key])}
                    </td>)}
                  </tr>)}</tbody>
                </table>
              </div>
            </section>
          </>}
      </>}
    </main>
  );
}
