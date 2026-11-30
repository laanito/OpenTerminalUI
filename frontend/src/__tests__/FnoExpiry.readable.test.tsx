import { fireEvent, render, screen, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, expect, it, vi } from "vitest";
import { ExpiryPage } from "../fno/pages/ExpiryPage";
import { fetchExpiryDashboard } from "../fno/api/fnoApi";
import type { FnoContextValue } from "../fno/types/fno";
const ctx = vi.hoisted(() => ({ value: {} as FnoContextValue }));
vi.mock("../fno/FnoLayout", () => ({ useFnoContext: () => ctx.value }));
vi.mock("../fno/api/fnoApi", () => ({ fetchExpiryDashboard: vi.fn() }));
const row = { symbol: "SPY", expiry_date: "2026-12-18", days_to_expiry: 0, atm_iv: 0, max_pain: 0, pcr: { pcr_oi: 0, pcr_volume: 0, pcr_oi_change: 0, signal: "A detailed returned service label" }, support_resistance: { support: [95.125678, 0], resistance: [] } };
const other = { ...row, symbol: "QQQ", max_pain: 450.125678 };
function mount() { const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } }); return render(<ExpiryPage />, { wrapper: ({ children }) => <QueryClientProvider client={client}>{children}</QueryClientProvider> }); }
const selected = (symbol = "SPY") => screen.getByRole("region", { name: `Returned expiry for ${symbol}`, exact: true });
beforeEach(() => { ctx.value = { symbol: "SPY", expiry: "2027-01-15", expiries: ["2026-12-18", "2027-01-15"], expiryStatus: "ready", setSymbol: vi.fn(), setExpiry: vi.fn() }; vi.mocked(fetchExpiryDashboard).mockReset().mockResolvedValue([row, other]); });
it("shows returned dates/native values and supplied zeros without inferred currency", async () => {
 mount(); await screen.findByText("Returned expiry: 2026-12-18 · native strike units; no currency conversion."); const panel = selected(); for (const label of ["Days to expiry · returned", "ATM implied volatility · %", "Max-pain strike", "Put/call open-interest ratio"]) expect(within(panel).getByText(label).nextElementSibling).toHaveTextContent("0"); expect(within(panel).getByText(row.pcr.signal)).toBeInTheDocument(); expect(screen.queryByText(/₹|INR/)).not.toBeInTheDocument(); expect(fetchExpiryDashboard).toHaveBeenCalledTimes(1);
});
it("keeps missing metrics and service labels distinct from zero", async () => {
 vi.mocked(fetchExpiryDashboard).mockResolvedValue([{ symbol: "SPY", expiry_date: "", pcr: {}, support_resistance: {} }] as any); mount(); await screen.findByRole("region", { name: "Returned expiry basket" }); for (const label of ["Days to expiry · returned", "ATM implied volatility · %", "Max-pain strike", "Put/call open-interest ratio", "Returned service label"]) expect(within(selected()).getByText(label).nextElementSibling).toHaveTextContent("Not supplied"); expect(within(selected()).queryByText("Neutral")).not.toBeInTheDocument(); fireEvent.click(screen.getByText("Returned support and resistance strikes", { selector: "summary" })); expect(within(selected()).getAllByText("Not supplied")).toHaveLength(7);
});
it("distinguishes absent selected symbols from loading and preserves other records", async () => {
 ctx.value = { ...ctx.value, symbol: "MISSING" }; mount(); expect(await screen.findByText(/No expiry record returned for MISSING/)).toBeInTheDocument(); expect(screen.getByRole("button", { name: "Inspect QQQ" })).toBeInTheDocument(); expect(screen.queryByText("Loading expiry basket…")).not.toBeInTheDocument();
});
it("shows a genuine empty basket without stale loading copy", async () => {
 vi.mocked(fetchExpiryDashboard).mockResolvedValue([]); mount(); expect(await screen.findByText("No expiry records returned for this basket.")).toBeInTheDocument(); expect(screen.queryByRole("region", { name: "Returned expiry basket" })).not.toBeInTheDocument();
});
it("hides failed cached records and retries without changing the selected scope", async () => {
 mount(); await screen.findByRole("button", { name: "Inspect QQQ" }); vi.mocked(fetchExpiryDashboard).mockRejectedValue(new Error("PRIVATE_CONTEXT")); fireEvent.click(screen.getByRole("button", { name: "Refresh expiry basket" })); expect(await screen.findByRole("alert")).toHaveTextContent("no previous records"); expect(screen.queryByRole("region", { name: "Returned expiry basket" })).not.toBeInTheDocument(); expect(screen.queryByText("PRIVATE_CONTEXT")).not.toBeInTheDocument(); vi.mocked(fetchExpiryDashboard).mockResolvedValue([row, other]); fireEvent.click(screen.getByRole("button", { name: "Refresh expiry basket" })); expect(await screen.findByRole("region", { name: "Returned expiry for SPY" })).toBeInTheDocument();
});
it("inspects returned symbols locally without an extra basket request", async () => {
 const view = mount(); await screen.findByRole("button", { name: "Inspect QQQ" }); fireEvent.click(screen.getByRole("button", { name: "Inspect QQQ" })); expect(ctx.value.setSymbol).toHaveBeenCalledWith("QQQ"); ctx.value = { ...ctx.value, symbol: "QQQ" }; view.rerender(<ExpiryPage />); expect(within(selected("QQQ")).getByText("450.125678")).toBeInTheDocument(); expect(screen.getByRole("button", { name: "Inspect QQQ" })).toHaveAttribute("aria-pressed", "true"); expect(fetchExpiryDashboard).toHaveBeenCalledTimes(1);
});
it("does not pretend workspace expiry filters the source-selected record", async () => {
 const view = mount(); await screen.findByRole("button", { name: "Inspect SPY" }); ctx.value = { ...ctx.value, expiry: "2028-03-17" }; view.rerender(<ExpiryPage />); expect(screen.getByText(/workspace expiry: 2028-03-17/)).toBeInTheDocument(); expect(within(selected()).getByText(/Returned expiry: 2026-12-18/)).toBeInTheDocument(); expect(fetchExpiryDashboard).toHaveBeenCalledTimes(1); expect(ctx.value.setExpiry).not.toHaveBeenCalled();
});
it("retains every returned symbol rather than limiting comparisons to ten", async () => {
 vi.mocked(fetchExpiryDashboard).mockResolvedValue(Array.from({ length: 15 }, (_, i) => ({ ...row, symbol: `SYMBOL_${i}` }))); mount(); await screen.findByRole("button", { name: "Inspect SYMBOL_14" }); expect(within(screen.getByRole("region", { name: "Scrollable expiry records" })).getAllByRole("button")).toHaveLength(15);
});
it("withholds an ambiguous selected summary while preserving both records", async () => {
 vi.mocked(fetchExpiryDashboard).mockResolvedValue([row, { ...row, expiry_date: "2027-01-15" }]); mount(); expect(await screen.findByRole("alert")).toHaveTextContent("Multiple records returned for SPY"); expect(within(selected()).queryByText("Max-pain strike")).not.toBeInTheDocument(); expect(screen.getAllByRole("button", { name: "Inspect SPY" })).toHaveLength(2);
});
it("reports malformed rows without losing valid records or crashing on missing PCR", async () => {
 vi.mocked(fetchExpiryDashboard).mockResolvedValue([null, { ...row, pcr: null }, { symbol: 7 }] as any); mount(); expect(await screen.findByRole("alert")).toHaveTextContent("unreadable symbols"); expect(within(selected()).getByText("Returned service label").nextElementSibling).toHaveTextContent("Not supplied"); expect(screen.getByRole("button", { name: "Inspect SPY" })).toBeInTheDocument();
});
it("disables refresh while a pending basket resolves for the latest selected symbol", async () => {
 let resolve!: (v: any) => void; vi.mocked(fetchExpiryDashboard).mockImplementationOnce(() => new Promise(r => { resolve = r; })); const view = mount(); expect(screen.getByRole("button", { name: "Refreshing expiry basket…" })).toBeDisabled(); ctx.value = { ...ctx.value, symbol: "QQQ" }; view.rerender(<ExpiryPage />); resolve([row, other]); expect(await screen.findByRole("region", { name: "Returned expiry for QQQ" })).toBeInTheDocument(); expect(screen.queryByRole("region", { name: "Returned expiry for SPY" })).not.toBeInTheDocument(); expect(fetchExpiryDashboard).toHaveBeenCalledTimes(1);
});
it("can retrieve the global basket while listed contract expiries are unavailable", async () => {
 ctx.value = { ...ctx.value, expiry: "", expiries: [], expiryStatus: "failed" }; mount(); await screen.findByRole("button", { name: "Inspect SPY" }); expect(fetchExpiryDashboard).toHaveBeenCalledTimes(1); expect(within(selected()).getByText(/Returned expiry: 2026-12-18/)).toBeInTheDocument();
});
