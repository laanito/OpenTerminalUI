import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, expect, it, vi } from "vitest";
import { OptionChainPage } from "../fno/pages/OptionChainPage";
import { OptionChainTable } from "../fno/components/OptionChainTable";
import { fetchChainSummary, fetchOptionChain } from "../fno/api/fnoApi";
import type { FnoContextValue, OptionChainResponse, StrikeData } from "../fno/types/fno";
const ctx = vi.hoisted(() => ({ value: {} as FnoContextValue }));
vi.mock("../fno/FnoLayout", () => ({ useFnoContext: () => ctx.value }));
vi.mock("../fno/api/fnoApi", () => ({ fetchOptionChain: vi.fn(), fetchChainSummary: vi.fn() }));
vi.mock("recharts", () => ({ ResponsiveContainer: ({ children }: any) => children, BarChart: ({ children }: any) => <div>{children}</div>, Bar: () => null, CartesianGrid: () => null, Legend: () => null, Tooltip: () => null, XAxis: () => null, YAxis: () => null }));
const expiry = "2026-12-18";
const leg = { oi: 1234567, oi_change: -12, volume: 0, iv: 24.125, ltp: 12.3456, bid: 12, ask: 13, greeks: { delta: .512345, gamma: .003, theta: -.125, vega: 4.5, rho: .1 } };
const rows: StrikeData[] = [{ strike_price: 450.5, ce: { ...leg }, pe: null }, { strike_price: 455.25, ce: { ...leg, oi: 0, ltp: 0 }, pe: { ...leg, ltp: 8.1234 } }];
const chain: OptionChainResponse = { symbol: "SPY", market: "US", spot_price: 451.125, timestamp: "2026-11-30T10:15:00Z", expiry_date: expiry, available_expiries: [expiry], atm_strike: 450.5, strikes: rows, totals: { ce_oi_total: 1234567, pe_oi_total: 1234567, ce_volume_total: 0, pe_volume_total: 0, pcr_oi: 1, pcr_volume: 0 } };
function mount() { const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } }); return render(<QueryClientProvider client={client}><OptionChainPage /></QueryClientProvider>); }
const table = () => screen.getByRole("region", { name: "Option chain strikes", exact: true });
const summary = async () => { fireEvent.click(screen.getByText("Contract summary and model coverage", { exact: true })); return screen.getByRole("region", { name: "Contract summary", exact: true }); };
beforeEach(() => {
  localStorage.clear(); vi.restoreAllMocks();
  ctx.value = { symbol: "SPY", expiry, expiries: [expiry], expiryStatus: "ready", setSymbol: vi.fn(), setExpiry: vi.fn() };
  vi.mocked(fetchOptionChain).mockReset().mockResolvedValue(chain);
  vi.mocked(fetchChainSummary).mockReset().mockResolvedValue({ symbol: "SPY", market: "US", expiry_date: expiry, spot_price: 451.125, atm_strike: 450.5, atm_iv: 24.125, iv_rank: 0, max_pain: 455.25, pcr: { pcr_oi: 0, pcr_volume: 0, pcr_oi_change: 0, signal: "neutral" }, support_resistance: { support: [], resistance: [] } });
});
it("keeps existing scoped request contracts and shows native prices without conversion", async () => {
  mount(); await screen.findByRole("button", { name: "Inspect call at strike 450.5" });
  expect(fetchOptionChain).toHaveBeenCalledWith("SPY", expiry, 20); expect(fetchChainSummary).toHaveBeenCalledWith("SPY", expiry);
  expect(within(table()).getByRole("columnheader", { name: "Call last price · USD" })).toBeInTheDocument(); expect(within(table()).getByText("12.3456")).toBeInTheDocument(); expect(within(table()).getAllByText("1,234,567")).toHaveLength(2); expect(screen.queryByText(/₹/)).not.toBeInTheDocument();
  const panel = await summary(); expect(within(panel).getByText("IV rank · returned scale").nextElementSibling).toHaveTextContent("0"); expect(within(panel).getByText("IV percentile · returned scale").nextElementSibling).toHaveTextContent("Not supplied");
});
it("labels the old all-range request as a bounded 100-strike request", async () => {
  mount(); await screen.findByRole("region", { name: "Option chain strikes", exact: true }); fireEvent.change(screen.getByRole("combobox", { name: "Strike range around ATM" }), { target: { value: "0" } }); await waitFor(() => expect(fetchOptionChain).toHaveBeenLastCalledWith("SPY", expiry, 100)); expect(screen.queryByRole("option", { name: "All", exact: true })).not.toBeInTheDocument();
});
it("keeps absent legs distinct from supplied zero and preserves fractional strikes", () => {
  render(<OptionChainTable rows={rows} atmStrike={450.5} />); expect(screen.getAllByText("Not supplied").length).toBeGreaterThan(0); expect(screen.getByRole("button", { name: "Inspect call at strike 455.25" })).toHaveTextContent("0"); expect(screen.queryByRole("button", { name: "Inspect put at strike 450.5" })).not.toBeInTheDocument(); expect(screen.getByRole("rowheader", { name: /455.25/ })).toBeInTheDocument(); expect(screen.getByRole("columnheader", { name: "Put last price · native units" })).toBeInTheDocument();
});
it("sorts via real buttons and exposes sort direction", () => {
  render(<OptionChainTable rows={rows} atmStrike={450.5} market="NSE" />); fireEvent.click(screen.getByRole("button", { name: "Call open interest", exact: true })); expect(screen.getByRole("columnheader", { name: /Call open interest/ })).toHaveAttribute("aria-sort", "ascending"); expect(screen.getAllByRole("rowheader")[0]).toHaveTextContent("455.25"); fireEvent.click(screen.getByRole("button", { name: /Call open interest/ })); expect(screen.getAllByRole("rowheader")[0]).toHaveTextContent("450.5"); expect(screen.getByRole("columnheader", { name: "Call last price · INR" })).toBeInTheDocument();
});
it("adds one explicitly reviewed leg using the existing browser draft contract", () => {
  const event = vi.fn(); window.addEventListener("fno:add-leg", event);
  render(<OptionChainTable rows={rows} atmStrike={450.5} />); fireEvent.click(screen.getByRole("button", { name: "Inspect call at strike 450.5" })); fireEvent.click(screen.getByRole("button", { name: "Add to strategy draft" })); expect(JSON.parse(localStorage.getItem("fno_strategy_pending_legs")!)).toEqual([{ side: "CE", strike: 450.5, ltp: 12.3456 }]); expect(event).toHaveBeenCalledTimes(1); expect(screen.getByRole("status")).toHaveTextContent("browser strategy draft"); expect(screen.queryByRole("region", { name: "Selected option leg" })).not.toBeInTheDocument(); window.removeEventListener("fno:add-leg", event);
});
it("retains selection and corrupt existing drafts on storage failure", () => {
  localStorage.setItem("fno_strategy_pending_legs", "{}"); render(<OptionChainTable rows={rows} atmStrike={450.5} />); fireEvent.click(screen.getByRole("button", { name: "Inspect call at strike 450.5" })); fireEvent.click(screen.getByRole("button", { name: "Add to strategy draft" })); expect(screen.getByRole("alert")).toHaveTextContent("selection is kept"); expect(localStorage.getItem("fno_strategy_pending_legs")).toBe("{}"); localStorage.setItem("fno_strategy_pending_legs", "[]"); fireEvent.click(screen.getByRole("button", { name: "Add to strategy draft" })); expect(screen.getByRole("status")).toBeInTheDocument();
});
it("clears a selected leg on contract or returned-row changes", () => {
  const view = render(<OptionChainTable rows={rows} atmStrike={450.5} scopeKey="first" />); fireEvent.click(screen.getByRole("button", { name: "Inspect call at strike 450.5" })); view.rerender(<OptionChainTable rows={rows} atmStrike={450.5} scopeKey="second" />); expect(screen.queryByRole("region", { name: "Selected option leg" })).not.toBeInTheDocument(); fireEvent.click(screen.getByRole("button", { name: "Inspect call at strike 450.5" })); view.rerender(<OptionChainTable rows={[...rows]} atmStrike={450.5} scopeKey="second" />); expect(screen.queryByRole("region", { name: "Selected option leg" })).not.toBeInTheDocument();
});
it("does not invent missing Greeks when expanding the table", () => {
  render(<OptionChainTable rows={rows} atmStrike={450.5} />); expect(screen.queryByRole("columnheader", { name: "Call IV · %" })).not.toBeInTheDocument(); fireEvent.click(screen.getByRole("button", { name: "Show activity columns" })); expect(screen.getByRole("columnheader", { name: "Call IV · %" })).toBeInTheDocument(); fireEvent.click(screen.getByRole("button", { name: "Show Greeks" })); expect(screen.getAllByText("-0.125")).toHaveLength(3); expect(screen.getByRole("columnheader", { name: "Put theta" })).toBeInTheDocument(); expect(screen.getByRole("button", { name: "Hide Greeks" })).toHaveAttribute("aria-expanded", "true");
});
it("clears cached chain values after a failed refresh", async () => {
  mount(); await screen.findByText("12.3456"); vi.mocked(fetchOptionChain).mockRejectedValue(new Error("PRIVATE_PROVIDER_CONTEXT")); fireEvent.click(screen.getByRole("button", { name: "Refresh chain and summary" })); expect(await screen.findByRole("alert")).toHaveTextContent("no previous chain"); expect(screen.queryByText("12.3456")).not.toBeInTheDocument(); expect(screen.queryByText("PRIVATE_PROVIDER_CONTEXT")).not.toBeInTheDocument();
});
it("keeps the chain when separate summary retrieval fails", async () => {
  vi.mocked(fetchChainSummary).mockRejectedValue(new Error("private")); mount(); await screen.findByText("12.3456"); const panel = await summary(); expect(screen.getByRole("alert")).toHaveTextContent("summary is unavailable"); expect(within(panel).getByText("Max-pain strike").nextElementSibling).toHaveTextContent("Not supplied"); expect(screen.getByText("12.3456")).toBeInTheDocument();
});
it("rejects mismatched or malformed chain payloads", async () => {
  vi.mocked(fetchOptionChain).mockResolvedValue({ ...chain, expiry_date: "wrong" }); mount(); expect(await screen.findByRole("alert")).toHaveTextContent("does not match"); expect(screen.queryByRole("region", { name: "Option chain strikes" })).not.toBeInTheDocument();
});
it("withholds degraded provider values, including numeric fallback zeros", async () => {
  vi.mocked(fetchOptionChain).mockResolvedValue({ ...chain, degraded: { source: "fallback", reason: "no_provider_data" } }); mount(); expect(await screen.findByText(/No substitute values/)).toBeInTheDocument(); expect(screen.queryByText("12.3456")).not.toBeInTheDocument();
});
it("labels stale cache explicitly while preserving returned exact values", async () => {
  vi.mocked(fetchOptionChain).mockResolvedValue({ ...chain, degraded: { source: "stale_cache" } }); mount(); expect(await screen.findByText(/Stale cached chain/)).toBeInTheDocument(); expect(screen.getByText("12.3456")).toBeInTheDocument();
});
it("shows empty chains without fabricated plots or zeros", async () => {
  vi.mocked(fetchOptionChain).mockResolvedValue({ ...chain, strikes: [] }); mount(); await screen.findByText("No strikes returned."); fireEvent.click(screen.getByText("Open-interest distribution and exact observations")); expect(screen.getByText("No open-interest values returned for plotting.")).toBeInTheDocument();
});
it("waits for the current symbol's expiry instead of sending an old expiry", async () => {
  ctx.value = { ...ctx.value, expiry: "", expiryStatus: "pending" }; mount(); expect(screen.getByRole("status")).toHaveTextContent("Waiting"); expect(fetchOptionChain).not.toHaveBeenCalled(); expect(fetchChainSummary).not.toHaveBeenCalled(); expect(screen.getByRole("button", { name: "Refresh chain and summary" })).toBeDisabled();
});
it("does not render a previous scope's late chain", async () => {
  let resolve!: (value: OptionChainResponse) => void; vi.mocked(fetchOptionChain).mockImplementationOnce(() => new Promise(r => { resolve = r; })); const view = mount(); await waitFor(() => expect(fetchOptionChain).toHaveBeenCalled()); ctx.value = { ...ctx.value, symbol: "AAPL" }; vi.mocked(fetchOptionChain).mockResolvedValue({ ...chain, symbol: "AAPL", strikes: [] }); view.rerender(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><OptionChainPage /></QueryClientProvider>); await screen.findByText("No strikes returned."); resolve(chain); await waitFor(() => expect(screen.queryByText("12.3456")).not.toBeInTheDocument());
});
