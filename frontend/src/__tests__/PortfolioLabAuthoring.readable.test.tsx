import { act, fireEvent, render, screen, within, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { PortfolioLabPage } from "../pages/PortfolioLab";
import { PortfolioLabBlendsPage } from "../pages/PortfolioLabBlends";
import { createPortfolioDefinition, listPortfolioDefinitions, createStrategyBlend, listStrategyBlends } from "../api/client";
import { api } from "../api/base";
import { useSettingsStore } from "../store/settingsStore";
vi.mock("../api/client", () => ({ createPortfolioDefinition: vi.fn(), listPortfolioDefinitions: vi.fn(), createStrategyBlend: vi.fn(), listStrategyBlends: vi.fn() }));
vi.mock("../api/base", () => ({ api: { get: vi.fn() } }));
const name = "A complete installation-wide portfolio definition with a long research name";
const definition = { id: "definition-1", name, description: "Full saved research description", tags: ["research"], benchmark_symbol: "SPY", start_date: "2025-01-01", end_date: "2025-12-31", rebalance_frequency: "WEEKLY", weighting_method: "RISK_PARITY", created_at: "2026-12-01" };
const blend = { id: "blend-1", name: "A complete saved multi-model blend name with several words", blend_method: "WEIGHTED_SUM_RETURNS", strategies_json: [{ model_key: "sma_crossover", weight: 0, params_json: { window: 12 } }, { model_key: "mean_reversion", weight: null }] };
const leaders = [
  { run_id: "old-zero", name: "Zero score", sharpe: 0, cagr: 0, recency: "2026-11-01T10:00:00Z", governance_state: "approved", market: "NASDAQ" },
  { run_id: "missing", name: "Missing score", sharpe: null, cagr: null, recency: null, governance_state: null },
  { run_id: "latest", name, sharpe: 2, cagr: 0.123456, recency: "2026-12-01T10:00:00Z", governance_state: "pending", market: "NASDAQ" },
];
const clients: QueryClient[] = [];
function mount(blends = false) { const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } }); clients.push(client); return render(<MemoryRouter><QueryClientProvider client={client}>{blends ? <PortfolioLabBlendsPage /> : <PortfolioLabPage />}</QueryClientProvider></MemoryRouter>); }
const openCreate = () => fireEvent.click(screen.getByText("New portfolio definition", { selector: "summary" }));
const openBlend = () => fireEvent.click(screen.getByText("Blend Builder", { selector: "summary" }));
const fill = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
beforeEach(() => {
  vi.mocked(listPortfolioDefinitions).mockReset().mockResolvedValue([definition] as any);
  vi.mocked(listStrategyBlends).mockReset().mockResolvedValue([blend] as any);
  vi.mocked(createPortfolioDefinition).mockReset().mockResolvedValue({ ...definition, id: "created/id" } as any);
  vi.mocked(createStrategyBlend).mockReset().mockResolvedValue({ ...blend, id: "created-blend" } as any);
  vi.mocked(api.get).mockReset().mockResolvedValue({ data: { items: leaders } });
  useSettingsStore.setState({ selectedMarket: "NASDAQ" });
});
afterEach(() => clients.splice(0).forEach(client => client.clear()));
it("retains installation-wide boundaries, full records and internal navigation without exposing run actions", async () => {
  mount(); const registry = screen.getByRole("region", { name: "Saved portfolio definitions" }); await within(registry).findByRole("heading", { name });
  expect(screen.getByText(/Definitions and runs are shared/)).toBeVisible(); expect(screen.getByRole("link", { name: "Blends", exact: true })).toHaveAttribute("href", "/equity/portfolio/lab/blends");
  expect(within(registry).getByRole("link", { name: "Open definition" })).toHaveAttribute("href", "/equity/portfolio/lab/portfolios/definition-1");
  fireEvent.click(within(registry).getByText("Saved definition details · definition-1", { selector: "summary" })); expect(registry).toHaveTextContent("2025-01-01"); expect(screen.queryByRole("button", { name: "Run Portfolio" })).not.toBeInTheDocument();
});
it("preserves definition payload contracts, normalizes symbols/tags and labels fraction inputs", async () => {
  mount(); openCreate(); fill("Definition name", " A named definition "); fill("Universe tickers · comma-separated", "aapl, sap.de"); fill("Tags · comma-separated", " test, research "); fill("Maximum asset weight · fraction", "0.4"); fill("Cash buffer · fraction", "0.1"); fill("Benchmark symbol", " spy "); fireEvent.click(screen.getByRole("button", { name: "Create Portfolio" }));
  await waitFor(() => expect(createPortfolioDefinition).toHaveBeenCalledWith({ name: "A named definition", description: "Portfolio lab baseline", tags: ["test", "research"], universe_json: { tickers: ["AAPL", "SAP.DE"], market: "NASDAQ" }, benchmark_symbol: "SPY", start_date: "2025-01-01", end_date: "2025-12-31", rebalance_frequency: "WEEKLY", weighting_method: "RISK_PARITY", constraints_json: { max_weight: 0.4, cash_buffer: 0.1 } }));
  expect(await screen.findByText(/Configuration saved/)).toHaveFocus(); expect(screen.getByRole("link", { name: "Open created definition" })).toHaveAttribute("href", "/equity/portfolio/lab/portfolios/created%2Fid"); expect(screen.getByLabelText("Definition name")).toHaveValue(" A named definition ");
});
it("keeps invalid definition drafts and rejects empty, reversed and out-of-range values before writing", async () => {
  mount(); openCreate(); fill("Definition name", " "); fireEvent.click(screen.getByRole("button", { name: "Create Portfolio" })); expect(screen.getByRole("alert")).toHaveFocus(); fill("Definition name", "Research"); fill("Start date", "2026-12-31"); fireEvent.click(screen.getByRole("button", { name: "Create Portfolio" }));
  fill("Start date", "2025-01-01"); fill("Maximum asset weight · fraction", ""); fireEvent.click(screen.getByRole("button", { name: "Create Portfolio" })); expect(createPortfolioDefinition).not.toHaveBeenCalled(); expect(screen.getByLabelText("Maximum asset weight · fraction")).toHaveValue(null);
});
it("preserves legacy market fallback explicitly and retains a custom benchmark across selector changes", async () => {
  useSettingsStore.setState({ selectedMarket: "EU" }); mount(); openCreate(); expect(screen.getByText(/Definition market: NASDAQ/)).toBeVisible(); fill("Benchmark symbol", "CUSTOM"); await act(async () => useSettingsStore.setState({ selectedMarket: "BSE" })); expect(screen.getByLabelText("Benchmark symbol")).toHaveValue("CUSTOM");
  fireEvent.click(screen.getByRole("button", { name: "Create Portfolio" })); await waitFor(() => expect(createPortfolioDefinition).toHaveBeenCalledWith(expect.objectContaining({ universe_json: expect.objectContaining({ market: "BSE" }), benchmark_symbol: "CUSTOM" })));
});
it("shows dates/state as service fields, preserves zero/missing and sorts only returned rows", async () => {
  mount(); const table = await screen.findByRole("table"); expect(table).toHaveTextContent("2026-12-01T10:00:00Z"); expect(table).toHaveTextContent("approved"); expect(table).toHaveTextContent("0%"); expect(table).toHaveTextContent("Not supplied"); expect(table).not.toHaveTextContent("NaN");
  fill("Sort returned rows by", "recency"); expect(within(table).getAllByRole("row")[1]).toHaveTextContent("latest"); const count = vi.mocked(api.get).mock.calls.length; fill("Sort returned rows by", "turnover"); expect(api.get).toHaveBeenCalledTimes(count); expect(screen.getByText(/at most 50 preselected runs/)).toBeVisible();
});
it("separates definition and leaderboard failures from retained authoring drafts", async () => {
  mount(); await screen.findByRole("table"); openCreate(); fill("Definition name", "Kept draft"); vi.mocked(listPortfolioDefinitions).mockRejectedValueOnce(new Error("PRIVATE_REGISTRY")); fireEvent.click(screen.getByRole("button", { name: "Refresh definitions" })); expect(await within(screen.getByRole("region", { name: "Saved portfolio definitions" })).findByRole("alert")).toHaveTextContent("no previous definitions"); expect(screen.getByRole("table")).toBeVisible();
  vi.mocked(api.get).mockRejectedValueOnce(new Error("PRIVATE_LEADERS")); fireEvent.click(screen.getByRole("button", { name: "Refresh leaderboard" })); expect(await within(screen.getByRole("region", { name: "Portfolio Lab leaderboard" })).findByRole("alert")).toHaveTextContent("no previous scores"); expect(screen.queryByRole("table")).not.toBeInTheDocument(); expect(screen.getByLabelText("Definition name")).toHaveValue("Kept draft"); expect(screen.queryByText(/PRIVATE_/)).not.toBeInTheDocument();
});
it("bounds duplicate create requests, freezes the submitted draft and distinguishes post-save read failure", async () => {
  let release!: (value: any) => void; vi.mocked(createPortfolioDefinition).mockImplementationOnce(() => new Promise(resolve => { release = resolve; })); mount(); openCreate(); const button = screen.getByRole("button", { name: "Create Portfolio" }); fireEvent.click(button); fireEvent.submit(button.closest("form")!); expect(createPortfolioDefinition).toHaveBeenCalledTimes(1); expect(screen.getByLabelText("Definition name")).toBeDisabled();
  vi.mocked(listPortfolioDefinitions).mockRejectedValueOnce(new Error("PRIVATE_LIST")); await act(async () => release({ id: "saved" })); expect(await screen.findByText(/Configuration saved/)).toBeVisible(); await within(screen.getByRole("region", { name: "Saved portfolio definitions" })).findByRole("alert"); expect(createPortfolioDefinition).toHaveBeenCalledTimes(1);
});
it("keeps failed create drafts without leaking provider details or automatically repeating POST", async () => {
  vi.mocked(createPortfolioDefinition).mockRejectedValueOnce(new Error("PRIVATE_SAVE")); mount(); openCreate(); fill("Definition name", "Uncertain draft"); fireEvent.click(screen.getByRole("button", { name: "Create Portfolio" })); expect(await screen.findByRole("alert")).toHaveTextContent("could not be confirmed"); expect(screen.getByLabelText("Definition name")).toHaveValue("Uncertain draft"); expect(screen.queryByText("PRIVATE_SAVE")).not.toBeInTheDocument(); expect(createPortfolioDefinition).toHaveBeenCalledTimes(1);
});
it("binds late leaderboard responses to their original request market", async () => {
  let release!: (value: any) => void; vi.mocked(api.get).mockImplementationOnce(() => new Promise(resolve => { release = resolve; })).mockResolvedValue({ data: { items: [{ run_id: "india", name: "India result", market: "NSE" }] } }); mount(); fill("Leaderboard request market", "India"); await screen.findByText("India result"); await act(async () => release({ data: { items: [{ name: "LATE_US" }] } })); expect(screen.queryByText("LATE_US")).not.toBeInTheDocument(); expect(api.get).toHaveBeenLastCalledWith("/portfolio-lab/leaderboard", { params: { market: "India" } });
});
it("retains full saved blend data, zero/missing weights and parameter inspection", async () => {
  mount(true); await screen.findByRole("heading", { name: blend.name }); const registry = screen.getByRole("region", { name: "Saved strategy blends" }); expect(registry).toHaveTextContent("Saved weight: 0%"); expect(registry).toHaveTextContent("Saved weight: Not supplied"); fireEvent.click(within(registry).getByText("Saved blend details · blend-1", { selector: "summary" })); expect(registry).toHaveTextContent('"window": 12');
});
it("normalizes blend weights while preserving model keys, mode and JSON objects", async () => {
  mount(true); openBlend(); fill("Strategy 1 relative weight", "1"); fill("Strategy 2 relative weight", "3"); fill("Strategy 1 parameters JSON", '{"fast":12}'); fill("Blend method", "WEIGHTED_SUM_SIGNALS"); fireEvent.click(screen.getByRole("button", { name: "Save Blend" }));
  await waitFor(() => expect(createStrategyBlend).toHaveBeenCalledWith({ name: "Balanced Blend", blend_method: "WEIGHTED_SUM_SIGNALS", strategies_json: [{ model_key: "sma_crossover", weight: 0.25, params_json: { fast: 12 } }, { model_key: "mean_reversion", weight: 0.75, params_json: {} }] })); expect(await screen.findByText(/Configuration saved/)).toHaveFocus();
});
it("rejects zero/negative/empty weights and invalid/non-object/non-finite JSON without changing drafts", async () => {
  mount(true); openBlend(); fill("Strategy 1 relative weight", "0"); fill("Strategy 2 relative weight", "0"); fireEvent.click(screen.getByRole("button", { name: "Save Blend" })); expect(screen.getByRole("alert")).toHaveTextContent("positive total"); fill("Strategy 1 relative weight", "-1"); fireEvent.click(screen.getByRole("button", { name: "Save Blend" })); fill("Strategy 1 relative weight", ""); fireEvent.click(screen.getByRole("button", { name: "Save Blend" })); fill("Strategy 1 relative weight", "1");
  for (const json of ["{", "[]", "null", '{"x":1e309}']) { fill("Strategy 1 parameters JSON", json); fireEvent.click(screen.getByRole("button", { name: "Save Blend" })); expect(screen.getByRole("alert")).toHaveTextContent("valid JSON object"); expect(screen.getByLabelText("Strategy 1 parameters JSON")).toHaveValue(json); } expect(createStrategyBlend).not.toHaveBeenCalled();
});
it("keeps dynamic blend rows stable and manages keyboard focus when adding/removing", async () => {
  mount(true); openBlend(); fill("Strategy 2 parameters JSON", '{"keep":true}'); fireEvent.click(screen.getByRole("button", { name: "Add Strategy" })); expect(screen.getByLabelText("Strategy 3 model")).toHaveFocus(); fireEvent.click(screen.getByRole("button", { name: "Remove strategy 1" })); expect(screen.getByRole("button", { name: "Add Strategy" })).toHaveFocus(); expect(screen.getByLabelText("Strategy 1 parameters JSON")).toHaveValue('{"keep":true}');
});
it("separates empty, unreadable and failed blend registries from the builder", async () => {
  vi.mocked(listStrategyBlends).mockResolvedValueOnce([]); mount(true); await screen.findByText("No blends defined in this installation."); openBlend(); fill("Blend name", "Kept blend"); vi.mocked(listStrategyBlends).mockResolvedValueOnce([null] as any); fireEvent.click(screen.getByRole("button", { name: "Refresh blends" })); await within(screen.getByRole("region", { name: "Saved strategy blends" })).findByRole("alert"); expect(screen.getByLabelText("Blend name")).toHaveValue("Kept blend");
  vi.mocked(createStrategyBlend).mockRejectedValueOnce(new Error("PRIVATE_BLEND")); fireEvent.click(screen.getByRole("button", { name: "Save Blend" })); await waitFor(() => expect(screen.getAllByRole("alert")).toHaveLength(2)); expect(screen.getByLabelText("Blend name")).toHaveValue("Kept blend"); expect(screen.queryByText("PRIVATE_BLEND")).not.toBeInTheDocument(); expect(createStrategyBlend).toHaveBeenCalledTimes(1);
});
