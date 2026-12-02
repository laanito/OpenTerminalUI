import { useEffect, useRef, useState } from "react";
import { createOmsOrder, fetchAuditEvents, fetchOmsOrders } from "../api/client";
import { useAuth } from "../contexts/AuthContext";
import { useAnalyticsRead } from "../components/terminal/AnalyticsRead";
import { LabField, labControl, labFinite, labNumber, labPanel, labText } from "../components/labs/LabAuthoring";
import { LabReportTable, labObject, type LabRow } from "../components/labs/PortfolioLabReportUI";

export function OmsCompliancePage() {
  const { user } = useAuth();
  if (!user) return <main aria-label="OMS simulator workspace" className="space-y-3 p-3 text-sm"><h1 className="text-xl">Simulated OMS Compatibility Tool</h1><p role="status">Sign in to inspect your simulated orders.</p></main>;
  return <OmsSimulator key={JSON.stringify([user.id, user.role])} admin={user.role === "admin"} />;
}
function OmsSimulator({ admin }: { admin: boolean }) {
  const [symbol, setSymbol] = useState("AAPL"), [side, setSide] = useState<"buy" | "sell" | "long" | "short">("buy"), [quantity, setQuantity] = useState("10");
  const [saving, setSaving] = useState(false), [feedback, setFeedback] = useState<{ failed: boolean; message: string } | null>(null);
  const [result, setResult] = useState<{ order: LabRow; fill: LabRow | null } | null>(null);
  const locked = useRef(false), mounted = useRef(true), feedbackRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  useEffect(() => { if (feedback) feedbackRef.current?.focus({ preventScroll: true }); }, [feedback]);
  const orders = useAnalyticsRead("oms-orders", async () => {
    const rows = await fetchOmsOrders();
    if (!Array.isArray(rows) || rows.some(row => !labObject(row) || typeof row.id !== "string" || !row.id.trim())) throw new Error("Unreadable orders");
    return rows;
  });
  const audit = useAnalyticsRead("oms-audit", async () => {
    const rows = await fetchAuditEvents();
    if (!Array.isArray(rows) || rows.some(row => !labObject(row) || typeof row.id !== "string" || !row.id.trim())) throw new Error("Unreadable audit events");
    return rows;
  });
  const submit = async () => {
    if (locked.current) return;
    setResult(null);
    const units = Number(quantity), normalizedSymbol = symbol.trim().toUpperCase();
    if (!normalizedSymbol || !quantity.trim() || !Number.isFinite(units) || units <= 0 || !["buy", "sell", "long", "short"].includes(side)) { setFeedback({ failed: true, message: "Enter a symbol and a finite quantity greater than zero in asset units. Decimal quantities are allowed. Your draft is kept." }); return; }
    locked.current = true; setSaving(true); setFeedback(null);
    try {
      const response: unknown = await createOmsOrder({ symbol: normalizedSymbol, side, quantity: units, simulate_fill: true });
      if (!labObject(response) || !labObject(response.order)) throw new Error("Unconfirmed order");
      const order = response.order, fill = response.fill;
      if (typeof order.id !== "string" || !order.id.trim() || typeof order.status !== "string" || !order.status.trim() || order.symbol !== normalizedSymbol || order.side !== side || order.quantity !== units || (fill != null && (!labObject(fill) || typeof fill.id !== "string" || !fill.id.trim() || fill.quantity !== units || !labFinite(fill.fill_price) || fill.fill_price <= 0))) throw new Error("Unconfirmed simulation");
      if (mounted.current) { setResult({ order, fill: labObject(fill) ? fill : null }); setFeedback({ failed: false, message: `Simulation response recorded · status: ${order.status} · order: ${order.id}. List retrieval is separate from this response.` }); }
    } catch { if (mounted.current) setFeedback({ failed: true, message: "Simulation submission failed or could not be confirmed. A simulated record may already exist. Your draft is kept; refresh Orders and Audit Log before manually retrying. This page does not resubmit automatically." }); }
    finally { locked.current = false; if (mounted.current) { setSaving(false); orders.reload(); audit.reload(); } }
  };
  return <main aria-label="OMS simulator workspace" className="min-w-0 space-y-4 p-3 text-sm [overflow-wrap:anywhere]">
    <header className={labPanel}><h1 className="text-xl font-semibold text-terminal-accent">Simulated OMS Compatibility Tool</h1><p className="text-terminal-warn">Hidden compatibility page · records an internal simulated order/fill using a resolved quote. It never sends an order to a broker or updates the Paper portfolio.</p><p className="text-terminal-muted">Global restrictions and stops remain administrator-managed. A recorded or filled simulation does not establish approval for live execution.</p></header>
    <section aria-label="Simulated order draft" className={labPanel}><h2 className="text-base">Simulate an order</h2><form noValidate className="space-y-3" onSubmit={event => { event.preventDefault(); void submit(); }}><fieldset disabled={saving} className="grid min-w-0 items-end gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <LabField label="Symbol · native listing"><input className={`${labControl} w-full`} value={symbol} onChange={event => setSymbol(event.target.value)} /></LabField>
      <LabField label="Side"><select className={`${labControl} w-full`} value={side} onChange={event => setSide(event.target.value as typeof side)}>{(["buy", "sell", "long", "short"] as const).map(value => <option key={value} value={value}>{value.toUpperCase()}</option>)}</select></LabField>
      <LabField label="Quantity · asset units"><input type="number" step="any" className={`${labControl} w-full`} value={quantity} onChange={event => setQuantity(event.target.value)} /></LabField>
      <button className={labControl} disabled={saving}>{saving ? "Submitting simulation…" : "Simulate Order"}</button>
    </fieldset><p className="text-terminal-muted">Quantity is shares, coins or other asset units, not a cash amount. Price is resolved by the host; quote currency is not supplied by this interface.</p></form>
      {feedback && <p ref={feedbackRef} tabIndex={-1} role={feedback.failed ? "alert" : "status"} className={feedback.failed ? "text-terminal-neg" : ""}>{feedback.message}</p>}
      {result && <section aria-label="Returned simulation response" className="min-w-0 space-y-3 rounded border border-terminal-border p-3"><h3 className="text-base">Returned simulation response</h3><dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-4">{[["Order ID", labText(result.order.id)], ["Symbol", labText(result.order.symbol)], ["Side", labText(result.order.side)], ["Quantity · asset units", labNumber(result.order.quantity)], ["Reported status", labText(result.order.status)], ["Created · reported", labText(result.order.created_at)]].map(([label, value]) => <div key={label} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1">{value}</dd></div>)}</dl>{Boolean(result.order.rejection_reason) && <p className="whitespace-pre-wrap">Rejection reason: {labText(result.order.rejection_reason)}</p>}
        {!result.fill ? <p>No fill details returned with this response.</p> : <dl className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-4">{[["Fill ID", labText(result.fill.id)], ["Fill quantity · asset units", labNumber(result.fill.quantity)], ["Fill price · currency not supplied", labNumber(result.fill.fill_price)], ["Reported cost · currency not supplied", labNumber(result.fill.cost)]].map(([label, value]) => <div key={label} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd className="mt-1 tabular-nums">{value}</dd></div>)}</dl>}
      </section>}
    </section>
    <section aria-label="Simulated orders" className={labPanel}><div className="flex min-w-0 flex-wrap items-center justify-between gap-3"><h2 className="text-base">Orders</h2><button className={labControl} disabled={orders.loading} onClick={orders.reload}>{orders.loading ? "Refreshing orders…" : "Refresh orders"}</button></div><p className="text-terminal-muted">Signed-in user's simulated orders, in returned order. Latest returned page only; the service defaults to up to 100 rows. Older pages are not loaded here.</p>
      {orders.loading ? <p role="status">Loading simulated orders…</p> : orders.failed ? <p role="alert" className="text-terminal-neg">Orders could not be retrieved or contained unreadable rows. Refresh to retry; no previous orders are shown.</p> : !orders.data?.length ? <p role="status">No simulated orders returned.</p> : <div className="min-w-0 [&_td:first-child]:min-w-72 [&_td:nth-child(2)]:min-w-64 [&_td:nth-child(8)]:min-w-96"><LabReportTable name="Simulated order records" headers={["Order ID", "Symbol", "Side", "Quantity · asset units", "Order type", "Limit price · native value", "Reported status", "Rejection reason", "Created · reported"]} rows={orders.data.map(row => [labText(row.id), labText(row.symbol), labText(row.side), labNumber(row.quantity), labText(row.order_type), labNumber(row.limit_price), labText(row.status), labText(row.rejection_reason), labText(row.created_at)])} /></div>}
    </section>
    <section aria-label="Returned audit events" className={labPanel}><div className="flex min-w-0 flex-wrap items-center justify-between gap-3"><h2 className="text-base">Audit Log</h2><button className={labControl} disabled={audit.loading} onClick={audit.reload}>{audit.loading ? "Refreshing audit…" : "Refresh audit log"}</button></div><p className="text-terminal-muted">{admin ? "Administrator view · the service can return events across users in this installation." : "The service returns events scoped to the signed-in user."} These are not limited to OMS events. Latest returned page only; the service defaults to up to 100 rows.</p>
      {audit.loading ? <p role="status">Loading audit events…</p> : audit.failed ? <p role="alert" className="text-terminal-neg">Audit events could not be retrieved or contained unreadable rows. Refresh to retry; no previous audit events are shown.</p> : !audit.data?.length ? <p role="status">No audit events returned.</p> : <LabReportTable name="Audit event records" headers={["Event ID", "Created · reported", "Event type", "Entity type", "Entity ID", "Actor ID", "Reported payload"]} rows={audit.data.map(row => [labText(row.id), labText(row.created_at), labText(row.event_type), labText(row.entity_type), labText(row.entity_id), labText(row.user_id), row.payload == null ? "Not supplied" : JSON.stringify(row.payload, null, 2)])} />}
    </section>
  </main>;
}
