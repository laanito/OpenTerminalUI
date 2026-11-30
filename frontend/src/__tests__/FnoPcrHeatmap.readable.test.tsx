import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { PCRPage } from "../fno/pages/PCRPage";
import { HeatmapPage } from "../fno/pages/HeatmapPage";
import { fetchPCR, fetchPCRHistory, fetchPCRByStrike, fetchHeatmapIV, fetchHeatmapOI } from "../fno/api/fnoApi";
import type { FnoContextValue } from "../fno/types/fno";
const ctx = vi.hoisted(() => ({ value: {} as FnoContextValue }));
vi.mock("../fno/FnoLayout", () => ({ useFnoContext: () => ctx.value }));
vi.mock("../fno/api/fnoApi", () => ({ fetchPCR: vi.fn(), fetchPCRHistory: vi.fn(), fetchPCRByStrike: vi.fn(), fetchHeatmapIV: vi.fn(), fetchHeatmapOI: vi.fn() }));
vi.mock("recharts", () => ({ ResponsiveContainer: ({ children }: any) => children, BarChart: ({ children }: any) => <div>{children}</div>, LineChart: ({ children }: any) => <div>{children}</div>, Bar: () => null, Line: () => null, CartesianGrid: () => null, Legend: () => null, Tooltip: () => null, XAxis: () => null, YAxis: () => null }));
const expiry = "2026-12-18";
const current = { symbol: "SPY", expiry_date: expiry, timestamp: "2026-11-30T10:00:00Z", pcr_oi: 3.125678, pcr_vol: 0, signal: "A detailed returned service label", pcr_oi_change: 0, total_ce_oi: 100, total_pe_oi: 312 };
const strike = { strike: 100.5, ce_oi: 100, pe_oi: 312, pcr_oi: 3.125678, ce_vol: 0, pe_vol: 0, pcr_vol: 0 };
function mount(node: React.ReactNode) { return render(<MemoryRouter><QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })}>{node}</QueryClientProvider></MemoryRouter>); }
const open = (label: string) => fireEvent.click(screen.getByText(label, { exact: true, selector: "summary" }));
beforeEach(() => {
 ctx.value = { symbol: "SPY", expiry, expiries: [expiry], expiryStatus: "ready", setSymbol: vi.fn(), setExpiry: vi.fn() };
 vi.mocked(fetchPCR).mockReset().mockResolvedValue(current); vi.mocked(fetchPCRHistory).mockReset().mockResolvedValue([{ date: "2026-11-29", pcr_oi: 0, pcr_vol: .123456, signal: "Neutral" }]); vi.mocked(fetchPCRByStrike).mockReset().mockResolvedValue([strike]);
 vi.mocked(fetchHeatmapOI).mockReset().mockResolvedValue([{ symbol: "SPY", ce_oi_total: 0, pe_oi_total: 1234567, pcr_oi: 3.125678 }, { symbol: "VERYLONG_SYMBOL", pe_oi_total: 0 } as any]); vi.mocked(fetchHeatmapIV).mockReset().mockResolvedValue([{ symbol: "SPY", atm_iv: 24.125678, iv_rank: 0 }]);
});
it("preserves PCR requests and shows uncapped precision and supplied zero", async () => {
 mount(<PCRPage />); const panel = await screen.findByRole("region", { name: "Current PCR" }); await within(panel).findByText("3.125678"); expect(within(panel).getByText("0", { exact: true })).toBeInTheDocument(); expect(within(panel).getByText(current.signal)).toBeInTheDocument(); expect(fetchPCR).toHaveBeenCalledWith("SPY", expiry); expect(fetchPCRHistory).toHaveBeenCalledWith("SPY", 30); expect(fetchPCRByStrike).toHaveBeenCalledWith("SPY", expiry);
});
it("does not replace missing current fields with neutral or zero", async () => {
 vi.mocked(fetchPCR).mockResolvedValue({ ...current, pcr_oi: undefined, pcr_vol: null, signal: "" } as any); mount(<PCRPage />); const p = screen.getByRole("region", { name: "Current PCR" }); await waitFor(() => expect(within(p).getAllByText("Not supplied")).toHaveLength(3)); expect(within(p).queryByText("Neutral")).not.toBeInTheDocument();
});
it("clears failed current ratios without clearing independent history/strikes", async () => {
 mount(<PCRPage />); const p = screen.getByRole("region", { name: "Current PCR" }); await within(p).findByText("3.125678"); vi.mocked(fetchPCR).mockRejectedValue(new Error("PRIVATE_CONTEXT")); fireEvent.click(screen.getByRole("button", { name: "Refresh current PCR" })); expect(await within(p).findByRole("alert")).toHaveTextContent("no previous values"); expect(within(p).queryByText("3.125678")).not.toBeInTheDocument(); expect(screen.getByText("1 dated observation · 2026-11-29 to 2026-11-29.")).toBeInTheDocument(); expect(within(screen.getByRole("region", { name: "Strike PCR observations" })).getByText("3.125678")).toBeInTheDocument(); expect(screen.queryByText("PRIVATE_CONTEXT")).not.toBeInTheDocument();
});
it("refreshes history independently and hides failed cached snapshots", async () => {
 mount(<PCRPage />); await screen.findByText("1 dated observation · 2026-11-29 to 2026-11-29."); open("History chart and exact snapshots"); vi.mocked(fetchPCRHistory).mockRejectedValue(new Error("private")); fireEvent.click(screen.getByRole("button", { name: "Refresh PCR history" })); expect(await screen.findByRole("alert")).toHaveTextContent("PCR history is unavailable"); expect(screen.queryByRole("region", { name: "Exact PCR history" })).not.toBeInTheDocument(); expect(fetchPCR).toHaveBeenCalledTimes(1); expect(fetchPCRByStrike).toHaveBeenCalledTimes(1);
});
it("retains every returned strike instead of thinning at fifty", async () => {
 vi.mocked(fetchPCRByStrike).mockResolvedValue(Array.from({ length: 101 }, (_, i) => ({ ...strike, strike: 100.5 + i }))); mount(<PCRPage />); const p = await screen.findByRole("region", { name: "Strike PCR observations" }); expect(within(p).getAllByRole("rowheader")).toHaveLength(101); expect(within(p).getByRole("rowheader", { name: "200.5" })).toBeInTheDocument();
});
it("keeps one-date history inspectable without drawing a fake trend", async () => {
 mount(<PCRPage />); await screen.findByText("1 dated observation · 2026-11-29 to 2026-11-29."); open("History chart and exact snapshots"); expect(screen.getByText("At least two dated ratio observations are needed for a trend.")).toBeInTheDocument(); expect(within(screen.getByRole("region", { name: "Exact PCR history" })).getByText("0.123456")).toBeInTheDocument();
});
it("rejects mismatched current expiry while history remains symbol-wide", async () => {
 vi.mocked(fetchPCR).mockResolvedValue({ ...current, expiry_date: "" }); mount(<PCRPage />); await screen.findByRole("alert"); expect(within(screen.getByRole("region", { name: "Current PCR" })).queryByText("3.125678")).not.toBeInTheDocument(); expect(screen.getByText(/1 dated observation/)).toBeInTheDocument();
});
it("waits for expiry for scoped reads but still retrieves symbol history", async () => {
 ctx.value = { ...ctx.value, expiry: "", expiryStatus: "pending" }; mount(<PCRPage />); await screen.findByText(/1 dated observation/); expect(fetchPCR).not.toHaveBeenCalled(); expect(fetchPCRByStrike).not.toHaveBeenCalled(); expect(fetchPCRHistory).toHaveBeenCalledWith("SPY", 30);
});
it("reports unreadable dates without inventing replacement observations", async () => {
 vi.mocked(fetchPCRHistory).mockResolvedValue([{ date: "2026-02-31", pcr_oi: 7, pcr_vol: 8, signal: "Wrong date" }]); mount(<PCRPage />); await screen.findByText("0 dated observations."); expect(screen.getByText(/unreadable dates/)).toBeInTheDocument(); expect(screen.queryByText("Wrong date")).not.toBeInTheDocument();
});
it("shows readable full basket values and requires both sides for a total", async () => {
 mount(<HeatmapPage />); const p = await screen.findByRole("link", { name: "Open chain for VERYLONG_SYMBOL" }); expect(within(p).getAllByText("Not supplied")).toHaveLength(3); expect(within(p).getByText("0", { exact: true })).toBeInTheDocument(); expect(screen.getByRole("link", { name: "Open chain for SPY" })).toHaveAttribute("href", "/fno?symbol=SPY"); expect(fetchHeatmapIV).not.toHaveBeenCalled();
});
it("uses returned PCR without another OI fetch or capped gauge", async () => {
 mount(<HeatmapPage />); await screen.findByRole("link", { name: "Open chain for SPY" }); fireEvent.change(screen.getByRole("combobox", { name: "Heatmap measure" }), { target: { value: "pcr" } }); const p = screen.getByRole("link", { name: "Open chain for SPY" }); expect(within(p).getByText("3.125678")).toBeInTheDocument(); expect(within(p).getByText("Ratio band: 1.5 or above")).toBeInTheDocument(); expect(fetchHeatmapOI).toHaveBeenCalledTimes(1);
});
it("retrieves IV only on demand and keeps zero rank distinct from missing", async () => {
 mount(<HeatmapPage />); await screen.findByRole("link", { name: "Open chain for SPY" }); fireEvent.change(screen.getByRole("combobox", { name: "Heatmap measure" }), { target: { value: "iv" } }); const p = await screen.findByRole("link", { name: "Open chain for SPY" }); await within(p).findByText("24.125678"); expect(within(p).getByText("0", { exact: true })).toBeInTheDocument(); expect(fetchHeatmapIV).toHaveBeenCalledTimes(1);
});
it("never relabels OI as volume and does not fetch a substitute", async () => {
 mount(<HeatmapPage />); await screen.findByRole("link", { name: "Open chain for SPY" }); fireEvent.change(screen.getByRole("combobox", { name: "Heatmap measure" }), { target: { value: "volume" } }); expect(screen.getByRole("status")).toHaveTextContent("Open interest is not substituted"); expect(screen.queryByRole("link", { name: /Open chain for/ })).not.toBeInTheDocument(); expect(screen.getByRole("button", { name: "Refresh heatmap" })).toBeDisabled(); expect(fetchHeatmapOI).toHaveBeenCalledTimes(1); expect(fetchHeatmapIV).not.toHaveBeenCalled();
});
it("hides failed cached basket cards while preserving mode for retry", async () => {
 mount(<HeatmapPage />); await screen.findByRole("link", { name: "Open chain for SPY" }); vi.mocked(fetchHeatmapOI).mockRejectedValue(new Error("PRIVATE_CONTEXT")); fireEvent.click(screen.getByRole("button", { name: "Refresh heatmap" })); await screen.findByRole("alert"); expect(screen.queryByRole("link", { name: /Open chain for/ })).not.toBeInTheDocument(); expect(screen.getByRole("combobox", { name: "Heatmap measure" })).toHaveValue("oi"); expect(screen.queryByText("PRIVATE_CONTEXT")).not.toBeInTheDocument();
});
it("retains all basket rows without a fixed-height clipping grid", async () => {
 vi.mocked(fetchHeatmapOI).mockResolvedValue(Array.from({ length: 24 }, (_, i) => ({ symbol: `SYMBOL_${i}`, ce_oi_total: 0, pe_oi_total: i, pcr_oi: 0 }))); mount(<HeatmapPage />); await screen.findByRole("link", { name: "Open chain for SYMBOL_23" }); expect(screen.getAllByRole("link", { name: /Open chain for/ })).toHaveLength(24);
});
it("distinguishes an empty basket from malformed rows", async () => {
 vi.mocked(fetchHeatmapOI).mockResolvedValue([]); mount(<HeatmapPage />); await screen.findByText("No heatmap rows returned for this basket."); vi.mocked(fetchHeatmapOI).mockResolvedValue([null, { symbol: "", pcr_oi: 0 }] as any); fireEvent.click(screen.getByRole("button", { name: "Refresh heatmap" })); expect(await screen.findByRole("alert")).toHaveTextContent("unreadable symbols"); expect(screen.queryByText("No heatmap rows returned for this basket.")).not.toBeInTheDocument();
});
