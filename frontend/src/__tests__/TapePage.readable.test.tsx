import { act, fireEvent, render, screen, within, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { TimeAndSalesPage } from "../pages/TimeAndSalesPage";
import { fetchChart, fetchStock, fetchTapeRecent, fetchTapeSummary } from "../api/client";
import { useStockStore } from "../store/stockStore";
import { useSettingsStore } from "../store/settingsStore";
vi.mock("../api/client", () => ({ fetchChart: vi.fn(), fetchStock: vi.fn(), fetchTapeRecent: vi.fn(), fetchTapeSummary: vi.fn() }));
const clients: QueryClient[] = [];
const chart = (ticker = "AAPL") => ({ ticker, interval: "5m", currency: "USD", data: Array.from({ length: 65 }, (_, i) => ({ t: Date.UTC(2026, 11, 1, 10, i * 5) / 1000, c: i === 63 ? null : i === 64 ? 0 : 100.12345678 + i, o: 1, h: 2, l: 0, v: 10 })) });
function mount() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } }); clients.push(client);
  return render(<QueryClientProvider client={client}><TimeAndSalesPage /></QueryClientProvider>);
}
beforeEach(() => {
  vi.mocked(fetchChart).mockReset().mockImplementation(async symbol => chart(symbol) as any);
  vi.mocked(fetchStock).mockReset().mockImplementation(async symbol => ({ ticker: symbol, symbol, current_price: 0, change_pct: null } as any));
  vi.mocked(fetchTapeRecent).mockReset().mockResolvedValue({ trades: [{ timestamp: "2026-12-01T10:00:00Z", price: 100, quantity: 1, value: 100, side: "buy" }] });
  vi.mocked(fetchTapeSummary).mockReset().mockResolvedValue({ total_volume: 1, buy_volume: 1, sell_volume: 0, buy_pct: 100, large_trade_count: 0, avg_trade_size: 1, trades_per_min: 1 });
  useStockStore.setState({ ticker: "AAPL", stock: { ticker: "WRONG", symbol: "WRONG", current_price: 99999 } });
  useSettingsStore.setState({ selectedMarket: "NASDAQ" });
});
afterEach(() => clients.splice(0).forEach(client => client.clear()));
it("loads normalized symbols only on Apply, scopes quote/history by market and rejects empty drafts", async () => {
  mount(); await screen.findByRole("table", { name: "Time and sales values" });
  expect(fetchStock).toHaveBeenCalledWith("AAPL", "NASDAQ"); expect(fetchChart).toHaveBeenCalledWith("AAPL", "5m", "1mo", "NASDAQ");
  fireEvent.change(screen.getByLabelText("Tape symbol"), { target: { value: " sap.de " } }); expect(fetchStock).toHaveBeenCalledTimes(1);
  fireEvent.click(screen.getByRole("button", { name: "Load symbol", exact: true })); await waitFor(() => expect(fetchStock).toHaveBeenCalledWith("SAP.DE", "NASDAQ"));
  expect(useStockStore.getState().ticker).toBe("SAP.DE"); fireEvent.change(screen.getByLabelText("Tape symbol"), { target: { value: " " } }); fireEvent.click(screen.getByRole("button", { name: "Load symbol", exact: true }));
  expect(screen.getByRole("alert")).toHaveTextContent("Enter a symbol"); expect(useStockStore.getState().ticker).toBe("SAP.DE");
});
it("does not consume stale global quotes or invent price/change from historical closes", async () => {
  mount(); const quote = screen.getByRole("region", { name: "Tape quote context" }); await waitFor(() => expect(within(quote).getByText("Quoted price · native").nextElementSibling).toHaveTextContent("0"));
  expect(within(quote).getByText("Quoted change · %").nextElementSibling).toHaveTextContent("Not supplied"); expect(quote).not.toHaveTextContent("99,999");
  vi.mocked(fetchStock).mockResolvedValueOnce({ ticker: "AAPL", symbol: "AAPL" }); fireEvent.click(within(quote).getByRole("button", { name: "Refresh quote" }));
  await waitFor(() => expect(within(quote).getByText("Quoted price · native").nextElementSibling).toHaveTextContent("Not supplied"));
});
it("exposes full UTC closes and caps context at the last 60 response rows without filling missing closes", async () => {
  mount(); const history = screen.getByRole("region", { name: "Tape historical context" }); await within(history).findByText(/60 returned rows shown/);
  fireEvent.click(within(history).getByText("Exact historical closes", { selector: "summary" })); const table = within(history).getByRole("table"); expect(within(table).getAllByRole("row")).toHaveLength(61);
  expect(table).toHaveTextContent("2026-12-01T10:25:00.000Z"); expect(table).not.toHaveTextContent("2026-12-01T10:00:00.000Z"); expect(table).toHaveTextContent("105.12345678");
  expect(within(table).getByRole("cell", { name: "0", exact: true })).toBeVisible(); expect(within(table).getByRole("cell", { name: "Not supplied", exact: true })).toBeVisible();
});
it("clears failed cached history and its plot while keeping independent tape and quote", async () => {
  mount(); await screen.findByText(/60 returned rows shown/); vi.mocked(fetchChart).mockRejectedValueOnce(new Error("PRIVATE_HISTORY")); fireEvent.click(screen.getByRole("button", { name: "Refresh history" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("no previous closes or plot"); expect(screen.queryByRole("region", { name: "Historical close plot" })).not.toBeInTheDocument();
  expect(screen.getByRole("table", { name: "Time and sales values" })).toBeVisible(); expect(screen.queryByText("PRIVATE_HISTORY")).not.toBeInTheDocument();
});
it("clears failed cached quotes without hiding tape/history and retries manually", async () => {
  mount(); const quote = screen.getByRole("region", { name: "Tape quote context" }); await within(quote).findByText("Quoted price · native");
  vi.mocked(fetchStock).mockRejectedValueOnce(new Error("PRIVATE_QUOTE")); fireEvent.click(within(quote).getByRole("button", { name: "Refresh quote" }));
  expect(await within(quote).findByRole("alert")).toHaveTextContent("no previous quote"); expect(within(quote).queryByText("Quoted price · native")).not.toBeInTheDocument();
  expect(screen.getByRole("table", { name: "Time and sales values" })).toBeVisible(); expect(screen.queryByText("PRIVATE_QUOTE")).not.toBeInTheDocument();
  fireEvent.click(within(quote).getByRole("button", { name: "Refresh quote" })); await within(quote).findByText("Quoted price · native");
});
it("withholds context fallback values and qualifies explicit stale data", async () => {
  vi.mocked(fetchStock).mockResolvedValueOnce({ ticker: "AAPL", current_price: 123, degraded: { reason: "provider_error", source: "fallback" } } as any);
  vi.mocked(fetchChart).mockResolvedValueOnce({ ...chart(), degraded: { reason: "provider_error", source: "stale_cache" } } as any);
  mount(); await screen.findByText("Non-live fallback quote values are withheld."); await screen.findByText("Stale cached historical context.");
  expect(screen.queryByText("Quoted price · native")).not.toBeInTheDocument();
  vi.mocked(fetchChart).mockResolvedValueOnce({ ...chart(), degraded: { reason: "no_live_source", source: "fallback" } } as any);
  fireEvent.click(screen.getByRole("button", { name: "Refresh history" })); await screen.findByText("Non-live fallback history is withheld."); expect(screen.queryByRole("region", { name: "Historical close plot" })).not.toBeInTheDocument();
});
it("distinguishes empty history and malformed or mismatched context", async () => {
  vi.mocked(fetchChart).mockResolvedValueOnce({ ...chart(), data: [] } as any); mount(); await screen.findByText("No historical bars returned for this scope.");
  for (const data of [{ ...chart(), ticker: "OTHER" }, { ...chart(), data: [null] }, { ...chart(), degraded: { reason: {} } }, { ...chart(), meta: { warnings: [{ message: {} }] } }]) {
    vi.mocked(fetchChart).mockResolvedValueOnce(data as any); fireEvent.click(screen.getByRole("button", { name: "Refresh history" })); await within(screen.getByRole("region", { name: "Tape historical context" })).findByRole("alert");
    await waitFor(() => expect(screen.getByRole("button", { name: "Refresh history" })).toBeEnabled());
  }
  vi.mocked(fetchStock).mockResolvedValueOnce({ ticker: "OTHER", symbol: "OTHER", current_price: 999 }); fireEvent.click(screen.getByRole("button", { name: "Refresh quote" })); await within(screen.getByRole("region", { name: "Tape quote context" })).findByRole("alert");
});
it("withholds plots with invalid/duplicate times and keeps uncoerced native close fields missing", async () => {
  vi.mocked(fetchChart).mockResolvedValueOnce({ ...chart(), data: [{ t: null, c: "0" }, { t: 1, c: 2 }] } as any); mount(); await screen.findByText(/Plot unavailable/);
  fireEvent.click(screen.getByText("Exact historical closes", { selector: "summary" })); expect(within(screen.getByRole("region", { name: "Historical close records" })).getAllByText("Not supplied")).toHaveLength(2);
  expect(screen.queryByRole("region", { name: "Historical close plot" })).not.toBeInTheDocument();
});
it("ignores late old-symbol reads and never runs the shared stock loader", async () => {
  let release!: (value: any) => void; vi.mocked(fetchStock).mockImplementationOnce(() => new Promise(resolve => { release = resolve; }));
  const load = vi.spyOn(useStockStore.getState(), "load"); mount(); await waitFor(() => expect(fetchStock).toHaveBeenCalled());
  fireEvent.change(screen.getByLabelText("Tape symbol"), { target: { value: "NVDA" } }); fireEvent.click(screen.getByRole("button", { name: "Load symbol", exact: true })); await waitFor(() => expect(screen.getByText("Quote context · NVDA")).toBeVisible());
  await act(async () => release({ ticker: "AAPL", current_price: 9999 })); expect(screen.queryByText("9,999", { exact: true })).not.toBeInTheDocument(); expect(load).not.toHaveBeenCalled(); load.mockRestore();
});
it("keeps context usable when the separately polled tape is unavailable", async () => {
  vi.mocked(fetchTapeRecent).mockResolvedValueOnce({ trades: [], degraded: { reason: "no_provider_data", source: "fallback" } });
  mount(); await screen.findByText("No tape available for this symbol."); await screen.findByText(/60 returned rows shown/); expect(screen.queryByRole("table", { name: "Time and sales values" })).not.toBeInTheDocument(); expect(screen.getByText("Quoted price · native")).toBeVisible();
});
