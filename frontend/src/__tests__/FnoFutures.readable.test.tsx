import { fireEvent, render, screen, within, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, expect, it, vi } from "vitest";
import { FuturesPage } from "../fno/pages/FuturesPage";
import { FuturesPanel } from "../components/market/FuturesPanel";
import { fetchChainSummary } from "../fno/api/fnoApi";
import { fetchFuturesChain, fetchFuturesUnderlyings } from "../api/client";
import type { FnoContextValue } from "../fno/types/fno";
const state = vi.hoisted(() => ({ ctx: {} as FnoContextValue, history: {} as any, ticks: {} as any, subscribe: vi.fn(), unsubscribe: vi.fn(), chart: vi.fn() }));
vi.mock("../fno/FnoLayout", () => ({ useFnoContext: () => state.ctx }));
vi.mock("../fno/api/fnoApi", () => ({ fetchChainSummary: vi.fn() }));
vi.mock("../api/client", () => ({ fetchFuturesUnderlyings: vi.fn(), fetchFuturesChain: vi.fn() }));
vi.mock("../hooks/useStocks", () => ({ useStockHistory: () => state.history }));
vi.mock("../store/settingsStore", () => ({ useSettingsStore: (s: any) => s({ selectedMarket: "NASDAQ" }) }));
vi.mock("../realtime/useQuotesStream", () => ({ useQuotesStore: (s: any) => s({ ticksByToken: state.ticks }), useQuotesStream: () => ({ subscribe: state.subscribe, unsubscribe: state.unsubscribe, isConnected: false }) }));
vi.mock("../shared/chart/ChartEngine", () => ({ ChartEngine: (props: any) => { state.chart(props); return <button onClick={() => props.onCrosshairOHLC?.({ open: 5, high: 6, low: 4, close: 5, volume: 0, time: 100 })}>Inspect chart candle</button>; } }));
vi.mock("../shared/chart/ChartToolbar", () => ({ SharedChartToolbar: (props: any) => <><button onClick={() => props.onTimeframeChange("1h")}>Hourly history</button><button onClick={() => props.onToggleIndicators()}>Indicators</button></> }));
vi.mock("../shared/chart/IndicatorPanel", () => ({ IndicatorPanel: () => <p>Wide indicator manager</p> }));
vi.mock("../components/analysis/ActiveIndicatorsPanel", () => ({ ActiveIndicatorsPanel: ({ onManage }: any) => <button onClick={onManage}>Manage indicators</button> }));
const summary = { symbol: "SPY", market: "US", expiry_date: "2026-12-18", atm_strike: 0, max_pain: 95.125678, pcr: { pcr_oi: 0 }, support_resistance: { support: [0, 95.125678, 96], resistance: [] } };
const row = { tradingsymbol: "NIFTY26DEC25000FUT_LONG_CONTRACT_LABEL", exchange: "NFO", expiry_date: "2026-12-18", instrument_token: 1, ws_symbol: "NFO:NIFTY26DEC25000FUT_LONG_CONTRACT_LABEL", lot_size: 75, tick_size: .05, ltp: null, oi: 0, volume: null, change_pct: 0 };
function mount(component = <FuturesPage />) { const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } }); return render(component, { wrapper: ({ children }) => <QueryClientProvider client={client}>{children}</QueryClientProvider> }); }
function markers() { fireEvent.click(screen.getByText(/Option-chain markers/, { selector: "summary" })); }
async function selectUnderlying() { fireEvent.change(screen.getByRole("textbox", { name: "Find an NFO underlying" }), { target: { value: "NIF" } }); fireEvent.click(await screen.findByRole("button", { name: "NIFTY", exact: true })); }
beforeEach(() => {
 vi.clearAllMocks(); state.ticks = {}; state.ctx = { symbol: "SPY", expiry: "2026-12-18", expiries: ["2026-12-18"], expiryStatus: "ready", setSymbol: vi.fn(), setExpiry: vi.fn() };
 state.history = { data: { ticker: "SPY", currency: "USD", data: [{ t: 100, o: 100, h: 102, l: 99, c: 101.12345678, v: 0 }] }, isPending: false, isError: false, isFetching: false, refetch: vi.fn() };
 vi.mocked(fetchChainSummary).mockReset().mockResolvedValue(summary as any); vi.mocked(fetchFuturesUnderlyings).mockReset().mockResolvedValue(["NIFTY"]); vi.mocked(fetchFuturesChain).mockReset().mockResolvedValue({ underlying: "NIFTY", contracts: [row] } as any);
});
it("labels underlying scope, uses native precision and does not open contract subscriptions by default", async () => {
 mount(); await waitFor(() => expect(fetchChainSummary).toHaveBeenCalled()); expect(screen.getByText(/Workspace expiry does not select a contract/)).toHaveTextContent("USD"); const candle = screen.getByRole("region", { name: "Historical candle" }); expect(within(candle).getByText("101.12345678")).toBeInTheDocument(); expect(state.chart.mock.lastCall?.[0]).toMatchObject({ symbol: "SPY", enableRealtime: false, market: "NASDAQ" }); expect(state.chart.mock.lastCall?.[0].symbolIsFnO).toBeUndefined(); expect(fetchFuturesChain).not.toHaveBeenCalled(); expect(state.subscribe).not.toHaveBeenCalled();
});
it("preserves marker zeros and every returned support level without INR conversion", async () => {
 mount(); markers(); await screen.findByText("95.125678"); expect(screen.getByText("Put/call open-interest ratio").nextElementSibling).toHaveTextContent("0"); expect(screen.getByText("ATM strike").nextElementSibling).toHaveTextContent("0"); expect(screen.getByText("Support strikes").nextElementSibling).toHaveTextContent("0, 95.125678, 96"); expect(screen.getByText("Resistance strikes").nextElementSibling).toHaveTextContent("No levels returned"); expect(screen.queryByText(/₹/)).not.toBeInTheDocument();
});
it("clears hover values when history timeframe or symbol changes and opens the shared wide manager", async () => {
 const view = mount(); fireEvent.click(screen.getByText("Inspect chart candle")); expect(screen.getByText("Close").nextElementSibling).toHaveTextContent("5"); fireEvent.click(screen.getByText("Hourly history")); expect(screen.getByText("Close").nextElementSibling).toHaveTextContent("101.12345678"); fireEvent.click(screen.getByText("Manage indicators", { exact: true })); expect(screen.getByRole("dialog", { name: "Manage indicators" })).toHaveTextContent("Wide indicator manager"); fireEvent.click(screen.getByRole("button", { name: "Close modal" })); state.ctx = { ...state.ctx, symbol: "QQQ" }; state.history = { ...state.history, data: { ...state.history.data, ticker: "QQQ", data: [] } }; view.rerender(<FuturesPage />); expect(screen.getByText("Close").nextElementSibling).toHaveTextContent("Not supplied");
});
it("hides chart and observations after a failed cached history refresh", () => {
 const view = mount(); fireEvent.click(screen.getByText("Inspect chart candle")); state.history = { ...state.history, isError: true }; view.rerender(<FuturesPage />); expect(screen.getByRole("alert")).toHaveTextContent("no previous chart"); expect(screen.queryByText("Inspect chart candle")).not.toBeInTheDocument(); expect(screen.getByText("Close").nextElementSibling).toHaveTextContent("Not supplied");
});
it("distinguishes empty or malformed history from pending and preserves missing volume", () => {
 state.history.data.data = [{ t: 100, o: 0, h: 0, l: 0, c: 0, v: null }, { t: 101, o: null, h: 0, l: 0, c: 0, v: 0 }]; const view = mount(); expect(screen.getByText("Volume · returned").nextElementSibling).toHaveTextContent("Not supplied"); expect(state.chart.mock.lastCall?.[0].historicalData).toHaveLength(1); state.history = { ...state.history, data: { ...state.history.data, data: [] } }; view.rerender(<FuturesPage />); expect(screen.getByText("No usable underlying candles returned for this request.")).toBeInTheDocument();
});
it("withholds markers when expiry unavailable or returned scope differs", async () => {
 state.ctx = { ...state.ctx, expiry: "", expiryStatus: "failed" }; const view = mount(); markers(); expect(screen.getByText(/Option markers waits for a listed expiry/)).toBeInTheDocument(); expect(fetchChainSummary).not.toHaveBeenCalled(); state.ctx = { ...state.ctx, expiry: "2027-01-15", expiryStatus: "ready" }; view.rerender(<FuturesPage />); expect(await screen.findByRole("alert")).toHaveTextContent("does not match"); expect(screen.queryByText("Max-pain strike")).not.toBeInTheDocument();
});
it("hides failed cached option markers independently of the chart and supports retry", async () => {
 mount(); markers(); await screen.findByText("Max-pain strike"); vi.mocked(fetchChainSummary).mockRejectedValue(new Error("PRIVATE_DETAILS")); fireEvent.click(screen.getByRole("button", { name: "Refresh option markers" })); expect(await screen.findByRole("alert")).toHaveTextContent("no previous values"); expect(screen.queryByText("Max-pain strike")).not.toBeInTheDocument(); expect(screen.getByText("Inspect chart candle")).toBeInTheDocument(); vi.mocked(fetchChainSummary).mockResolvedValue(summary as any); fireEvent.click(screen.getByRole("button", { name: "Refresh option markers" })); expect(await screen.findByText("Max-pain strike")).toBeInTheDocument();
});
it("shows lookup null/zero fields separately, full contract identity and bounded NFO subscriptions", async () => {
 mount(<FuturesPanel />); await selectUnderlying(); const records = await screen.findByRole("region", { name: "NFO contract records" }); const cells = within(records).getAllByRole("cell"); expect(cells[2]).toHaveTextContent("Not supplied"); expect(cells[3]).toHaveTextContent("0"); expect(cells[4]).toHaveTextContent("0"); expect(cells[5]).toHaveTextContent("Not supplied"); expect(within(records).getByText(row.tradingsymbol)).toBeInTheDocument(); expect(state.subscribe).toHaveBeenCalledWith([row.tradingsymbol]); expect(screen.getByText(/Quote connection:/)).toHaveTextContent("disconnected"); expect(state.chart).not.toHaveBeenCalled();
});
it("discloses cached stream fields and timestamp without relabelling them live", async () => {
 state.ticks[row.ws_symbol] = { ltp: 0, oi: null, volume: 12, ts: "2026-12-01T10:00:00Z" }; mount(<FuturesPanel />); await selectUnderlying(); const region = await screen.findByRole("region", { name: "NFO contract records" }); expect(within(region).getByText(/Cached stream record/)).toHaveTextContent("2026-12-01T10:00:00Z"); expect(within(region).getAllByRole("cell")[2]).toHaveTextContent("0"); expect(screen.queryByText("LIVE", { exact: true })).not.toBeInTheDocument();
});
it("failed cached contracts clear table/subscriptions and retry without exposing provider errors", async () => {
 mount(<FuturesPanel />); await selectUnderlying(); await screen.findByRole("region", { name: "NFO contract records" }); vi.mocked(fetchFuturesChain).mockRejectedValue(new Error("PRIVATE_DETAILS")); fireEvent.click(screen.getByRole("button", { name: "Refresh NFO contracts" })); expect(await screen.findByRole("alert")).toHaveTextContent("no previous contracts"); expect(screen.queryByRole("region", { name: "NFO contract records" })).not.toBeInTheDocument(); expect(screen.queryByText("PRIVATE_DETAILS")).not.toBeInTheDocument(); expect(state.unsubscribe).toHaveBeenCalled(); vi.mocked(fetchFuturesChain).mockResolvedValue({ underlying: "NIFTY", contracts: [] } as any); fireEvent.click(screen.getByRole("button", { name: "Refresh NFO contracts" })); expect(await screen.findByText("No contracts returned for NIFTY.")).toBeInTheDocument();
});
it("distinguishes failed and empty underlying searches", async () => {
 vi.mocked(fetchFuturesUnderlyings).mockRejectedValue(new Error("PRIVATE_DETAILS")); mount(<FuturesPanel />); fireEvent.change(screen.getByRole("textbox", { name: "Find an NFO underlying" }), { target: { value: "NIF" } }); expect(await screen.findByRole("alert")).toHaveTextContent("Underlying search failed"); vi.mocked(fetchFuturesUnderlyings).mockResolvedValue([]); fireEvent.click(screen.getByRole("button", { name: "Refresh underlying search" })); expect(await screen.findByText("No NFO underlyings returned for this search.")).toBeInTheDocument();
});
it("hides lookup requests and cleans up subscriptions when the independent panel closes", async () => {
 mount(); fireEvent.click(screen.getByRole("button", { name: "Open contract lookup" })); await selectUnderlying(); await screen.findByRole("region", { name: "NFO contract records" }); fireEvent.click(screen.getByRole("button", { name: "Close contract lookup" })); expect(screen.queryByRole("region", { name: "NFO contract records" })).not.toBeInTheDocument(); expect(state.unsubscribe).toHaveBeenCalledWith([row.tradingsymbol]);
});
it("keeps late lookup results bound to their selected underlying", async () => {
 let resolve!: (v: any) => void; vi.mocked(fetchFuturesChain).mockImplementationOnce(() => new Promise(r => { resolve = r; })); mount(<FuturesPanel />); await selectUnderlying(); expect(screen.getByRole("button", { name: "Refreshing nfo contracts…" })).toBeDisabled(); vi.mocked(fetchFuturesUnderlyings).mockResolvedValue(["BANKNIFTY"]); vi.mocked(fetchFuturesChain).mockResolvedValue({ underlying: "BANKNIFTY", contracts: [] } as any); fireEvent.change(screen.getByRole("textbox", { name: "Find an NFO underlying" }), { target: { value: "BANK" } }); fireEvent.click(await screen.findByRole("button", { name: "BANKNIFTY", exact: true })); expect(await screen.findByText("No contracts returned for BANKNIFTY.")).toBeInTheDocument(); resolve({ underlying: "NIFTY", contracts: [row] }); await waitFor(() => expect(screen.queryByText(row.tradingsymbol)).not.toBeInTheDocument()); expect(state.subscribe).not.toHaveBeenCalled();
});
it("does not subscribe unsupported returned exchanges as NFO or fabricate missing marker metrics", async () => {
 vi.mocked(fetchChainSummary).mockResolvedValue({ ...summary, atm_strike: null, pcr: null, support_resistance: null } as any); const view = mount(); markers(); await screen.findByText("ATM strike"); expect(screen.getByText("ATM strike").nextElementSibling).toHaveTextContent("Not supplied"); expect(screen.getByText("Support strikes").nextElementSibling).toHaveTextContent("Not supplied"); view.unmount(); vi.mocked(fetchFuturesChain).mockResolvedValue({ underlying: "NIFTY", contracts: [{ ...row, exchange: "OTHER", ws_symbol: "OTHER:X" }, null] } as any); mount(<FuturesPanel />); await selectUnderlying(); await screen.findByRole("region", { name: "NFO contract records" }); expect(screen.getByRole("alert")).toHaveTextContent("lack readable identities"); expect(state.subscribe).not.toHaveBeenCalled();
});
