import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, expect, it, vi } from "vitest";
import { GreeksPage } from "../fno/pages/GreeksPage";
import { OIAnalysisPage } from "../fno/pages/OIAnalysisPage";
import { fetchGreeks, fetchOIAnalysis, fetchOptionChain } from "../fno/api/fnoApi";
import type { FnoContextValue } from "../fno/types/fno";
const ctx = vi.hoisted(() => ({ value: {} as FnoContextValue }));
vi.mock("../fno/FnoLayout", () => ({ useFnoContext: () => ctx.value }));
vi.mock("../fno/api/fnoApi", () => ({ fetchGreeks: vi.fn(), fetchOIAnalysis: vi.fn(), fetchOptionChain: vi.fn() }));
vi.mock("recharts", () => ({ ResponsiveContainer: ({ children }: any) => children, BarChart: ({ children }: any) => <div>{children}</div>, Bar: () => null, CartesianGrid: () => null, Legend: () => null, Tooltip: () => null, XAxis: () => null, YAxis: () => null }));
const expiry = "2026-12-18";
const leg = { oi: 200, oi_change: -12, volume: 0, iv: 24.125, ltp: 12.3456, bid: 12, ask: 13, greeks: { delta: .5, gamma: .002, theta: -.125678, vega: 4.5, rho: .1 } };
const greeks = { symbol: "SPY", expiry_date: expiry, spot_price: 100, atm_strike: 100.5, strikes: [{ strike_price: 100.5, ce: leg, pe: { ...leg, greeks: { ...leg.greeks, delta: -.4, gamma: .003 } } }, { strike_price: 105.25, ce: { ...leg, oi: 0, greeks: { delta: 0 } }, pe: null }] };
const analysis = { symbol: "SPY", expiry_date: expiry, spot_price: 100, max_pain: 0, support_resistance: { support: [95.125, 0], resistance: [] }, buildup: [{ strike_price: 100.5, ce_pattern: "Long_Buildup_with_a_detailed_returned_pattern", pe_pattern: "", ce_oi_change: 0, pe_oi_change: -1234567, ce_price_change: .123456, pe_price_change: 0 }], pcr: { pcr_oi: 0, pcr_volume: 0, pcr_oi_change: 0, signal: "Neutral" } };
function mount(node: React.ReactNode) { const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } }); return render(<QueryClientProvider client={client}>{node}</QueryClientProvider>); }
const click = (name: string) => fireEvent.click(screen.getByText(name, { exact: true, selector: "summary" }));
beforeEach(() => {
 ctx.value = { symbol: "SPY", expiry, expiries: [expiry], expiryStatus: "ready", setSymbol: vi.fn(), setExpiry: vi.fn() };
 vi.mocked(fetchGreeks).mockReset().mockResolvedValue(greeks as any); vi.mocked(fetchOIAnalysis).mockReset().mockResolvedValue(analysis); vi.mocked(fetchOptionChain).mockReset().mockResolvedValue({ ...greeks, timestamp: "2026-11-30T10:00:00Z", market: "US" } as any);
});
it("preserves Greeks request scope/range and full returned precision", async () => {
 mount(<GreeksPage />); await screen.findByText("-0.125678"); expect(fetchGreeks).toHaveBeenCalledWith("SPY", expiry, 30); const observations = within(screen.getByRole("region", { name: "Greek observations" })); expect(observations.getByRole("rowheader", { name: "105.25" })).toBeInTheDocument(); const row = observations.getByRole("rowheader", { name: "105.25" }).closest("tr")!; expect(within(row).getByText("0", { exact: true })).toBeInTheDocument(); expect(within(row).getAllByText("Not supplied")).toHaveLength(4);
});
it("switches call/put values without a new provider request", async () => {
 mount(<GreeksPage />); await screen.findByText("-0.125678"); fireEvent.change(screen.getByRole("combobox", { name: "Option side" }), { target: { value: "PE" } }); expect(screen.getByRole("heading", { name: "Put Greek observations" })).toBeInTheDocument(); expect(screen.getByText("-0.4", { exact: true })).toBeInTheDocument(); expect(fetchGreeks).toHaveBeenCalledTimes(1);
});
it("retains exposure formulas while withholding incomplete inputs", async () => {
 mount(<GreeksPage />); await screen.findByText("-0.125678"); click("Exposure proxies and exact calculations"); const panel = screen.getByRole("region", { name: "Exact exposure proxies" }); const row = within(panel).getByRole("rowheader", { name: "100.5" }).closest("tr")!; expect(within(row).getByText("100", { exact: true })).toBeInTheDocument(); expect(within(row).getByText("40", { exact: true })).toBeInTheDocument(); const partial = within(panel).getByRole("rowheader", { name: "105.25" }).closest("tr")!; expect(within(partial).getAllByText("0", { exact: true })).toHaveLength(2); expect(within(partial).getByText("Not supplied")).toBeInTheDocument();
});
it("does not infer exposure when underlying spot is missing", async () => {
 vi.mocked(fetchGreeks).mockResolvedValue({ ...greeks, spot_price: undefined } as any); mount(<GreeksPage />); await screen.findByText("-0.125678"); click("Exposure proxies and exact calculations"); expect(screen.getAllByText("No numeric observations returned for plotting.")).toHaveLength(2);
});
it("clears failed cached Greeks and preserves the selected side for retry", async () => {
 mount(<GreeksPage />); await screen.findByText("-0.125678"); fireEvent.change(screen.getByRole("combobox", { name: "Option side" }), { target: { value: "PE" } }); vi.mocked(fetchGreeks).mockRejectedValue(new Error("PRIVATE_CONTEXT")); fireEvent.click(screen.getByRole("button", { name: "Refresh Greeks" })); expect(await screen.findByRole("alert")).toHaveTextContent("no previous values"); expect(screen.queryByText("-0.125678")).not.toBeInTheDocument(); expect(screen.getByRole("combobox", { name: "Option side" })).toHaveValue("PE"); expect(screen.queryByText("PRIVATE_CONTEXT")).not.toBeInTheDocument();
});
it("rejects a different Greek expiry instead of rendering stale evidence", async () => {
 vi.mocked(fetchGreeks).mockResolvedValue({ ...greeks, expiry_date: "wrong" } as any); mount(<GreeksPage />); await screen.findByRole("alert"); expect(screen.queryByRole("region", { name: "Greek observations" })).not.toBeInTheDocument();
});
it("shows empty Greeks as empty, without fabricating a zero heatmap", async () => {
 vi.mocked(fetchGreeks).mockResolvedValue({ ...greeks, strikes: [] }); mount(<GreeksPage />); await screen.findByText("No Greek rows returned."); click("Exposure proxies and exact calculations"); expect(screen.getAllByText("No numeric observations returned for plotting.")).toHaveLength(2);
});
it("waits for a listed expiry on both analytics routes", () => {
 ctx.value = { ...ctx.value, expiry: "", expiryStatus: "pending" }; mount(<><GreeksPage /><OIAnalysisPage /></>); expect(fetchGreeks).not.toHaveBeenCalled(); expect(fetchOIAnalysis).not.toHaveBeenCalled(); expect(fetchOptionChain).not.toHaveBeenCalled(); expect(screen.getByRole("button", { name: "Refresh Greeks" })).toBeDisabled();
});
it("preserves separate OI request contracts and full pattern/strike values", async () => {
 mount(<OIAnalysisPage />); await screen.findByText("Long Buildup with a detailed returned pattern"); expect(fetchOIAnalysis).toHaveBeenCalledWith("SPY", expiry, 25); expect(fetchOptionChain).toHaveBeenCalledWith("SPY", expiry, 25); const levels = screen.getByRole("region", { name: "Returned strike levels" }); expect(within(levels).getByText("Max-pain strike").nextElementSibling).toHaveTextContent("0"); expect(within(levels).getByText("95.125, 0")).toBeInTheDocument(); expect(within(levels).getByText("No levels returned")).toBeInTheDocument(); click("Exact buildup changes"); expect(screen.getByText("-1,234,567", { exact: true })).toBeInTheDocument(); expect(screen.getByText("0.123456", { exact: true })).toBeInTheDocument();
});
it("keeps distribution available when OI analysis fails", async () => {
 vi.mocked(fetchOIAnalysis).mockRejectedValue(new Error("private")); mount(<OIAnalysisPage />); await screen.findByRole("alert"); click("Open-interest distribution"); expect(within(await screen.findByRole("region", { name: "Exact open-interest observations" })).getAllByText("200", { exact: true })).toHaveLength(2); expect(screen.queryByRole("region", { name: "Returned strike levels" })).not.toBeInTheDocument();
});
it("keeps OI analysis when the separate distribution read fails", async () => {
 vi.mocked(fetchOptionChain).mockRejectedValue(new Error("private")); mount(<OIAnalysisPage />); await screen.findByText("Long Buildup with a detailed returned pattern"); click("Open-interest distribution"); expect(screen.getByRole("alert")).toHaveTextContent("OI distribution is unavailable"); expect(screen.getByRole("region", { name: "Returned strike levels" })).toBeInTheDocument();
});
it("refreshes OI analysis and distribution independently", async () => {
 mount(<OIAnalysisPage />); await screen.findByText("Long Buildup with a detailed returned pattern"); fireEvent.click(screen.getByRole("button", { name: "Refresh OI analysis" })); await waitFor(() => expect(fetchOIAnalysis).toHaveBeenCalledTimes(2)); expect(fetchOptionChain).toHaveBeenCalledTimes(1); click("Open-interest distribution"); fireEvent.click(screen.getByRole("button", { name: "Refresh OI distribution" })); await waitFor(() => expect(fetchOptionChain).toHaveBeenCalledTimes(2)); expect(fetchOIAnalysis).toHaveBeenCalledTimes(2);
});
it("withholds degraded distribution and exposes stale cache qualifiers", async () => {
 vi.mocked(fetchOptionChain).mockResolvedValue({ ...greeks, degraded: { source: "fallback" } } as any); mount(<OIAnalysisPage />); await screen.findByText("Long Buildup with a detailed returned pattern"); click("Open-interest distribution"); expect(screen.getByText(/No substitute values/)).toBeInTheDocument(); expect(screen.queryByRole("region", { name: "Exact open-interest observations" })).not.toBeInTheDocument(); vi.mocked(fetchOptionChain).mockResolvedValue({ ...greeks, degraded: { source: "stale_cache" } } as any); fireEvent.click(screen.getByRole("button", { name: "Refresh OI distribution" })); expect(await screen.findByText("Stale cached open-interest chain.")).toBeInTheDocument();
});
it("rejects a mismatched analysis without hiding valid distribution", async () => {
 vi.mocked(fetchOIAnalysis).mockResolvedValue({ ...analysis, symbol: "WRONG" }); mount(<OIAnalysisPage />); await screen.findByRole("alert"); click("Open-interest distribution"); expect(screen.getByRole("region", { name: "Exact open-interest observations" })).toBeInTheDocument();
});
it("distinguishes missing OI fields from empty lists and returned zeros", async () => {
 vi.mocked(fetchOIAnalysis).mockResolvedValue({ ...analysis, max_pain: undefined, support_resistance: {} } as any); mount(<OIAnalysisPage />); await screen.findByText("Long Buildup with a detailed returned pattern"); const panel = screen.getByRole("region", { name: "Returned strike levels" }); expect(within(panel).getAllByText("Not supplied")).toHaveLength(3); click("Open-interest distribution"); expect(within(screen.getByRole("region", { name: "Exact open-interest observations" })).getAllByText("Not supplied")).toHaveLength(1);
});
it("ignores late Greek responses from a previous symbol", async () => {
 let resolve!: (v: any) => void; vi.mocked(fetchGreeks).mockImplementationOnce(() => new Promise(r => { resolve = r; })); const view = mount(<GreeksPage />); await waitFor(() => expect(fetchGreeks).toHaveBeenCalled()); ctx.value = { ...ctx.value, symbol: "AAPL" }; vi.mocked(fetchGreeks).mockResolvedValue({ ...greeks, symbol: "AAPL", strikes: [] }); view.rerender(<QueryClientProvider client={new QueryClient()}><GreeksPage /></QueryClientProvider>); await screen.findByText("No Greek rows returned."); resolve(greeks); await waitFor(() => expect(screen.queryByText("-0.125678")).not.toBeInTheDocument());
});
