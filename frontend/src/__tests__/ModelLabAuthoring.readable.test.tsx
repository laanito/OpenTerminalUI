import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { ModelLabPage } from "../pages/ModelLab";
import { createModelExperiment, listModelExperiments } from "../api/client";
import { api } from "../api/base";
import { useSettingsStore } from "../store/settingsStore";
vi.mock("../api/client", () => ({ createModelExperiment: vi.fn(), listModelExperiments: vi.fn() }));
vi.mock("../api/base", () => ({ api: { get: vi.fn() } }));
const experiment = { id: "exp/one", name: "A complete research configuration with a full saved name", description: "Saved description", tags: ["long-term", "research"], model_key: "custom_model", benchmark_symbol: "SPY", start_date: "2025-01-01", end_date: "2025-12-31", created_at: "2026-12-01T10:00:00Z" };
const clients: QueryClient[] = [];
function mount() { const client = new QueryClient({ defaultOptions: { queries: { retry: false } } }); clients.push(client); render(<QueryClientProvider client={client}><MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}><ModelLabPage /></MemoryRouter></QueryClientProvider>); return client; }
const fill = (name: string, value: string) => fireEvent.change(screen.getByLabelText(name, { exact: true }), { target: { value } });
function open() { fireEvent.click(screen.getByText("New experiment", { selector: "summary" })); }
const submit = () => fireEvent.click(screen.getByRole("button", { name: "Create Experiment", exact: true }));
beforeEach(() => { vi.resetAllMocks(); useSettingsStore.setState({ selectedMarket: "NASDAQ" }); vi.mocked(listModelExperiments).mockResolvedValue([experiment]); vi.mocked(createModelExperiment).mockResolvedValue({ ...experiment, id: "new-id" }); vi.mocked(api.get).mockResolvedValue({ data: { items: [
  { run_id: "old-zero", name: "Old zero", model_key: "custom", market: "NASDAQ", sharpe: 0, cagr: 0, recency: "2026-01-01T00:00:00Z", governance_state: "approved" },
  { run_id: "missing", name: "Missing", sharpe: null, cagr: null, recency: null, governance_state: null },
  { run_id: "newest", name: "Newest", sharpe: 2, cagr: 0.123456, recency: "2026-12-01T00:00:00Z", governance_state: "pending" },
] } }); });
afterEach(() => { cleanup(); clients.splice(0).forEach(client => client.clear()); });
it("preserves full saved identity, metadata and encoded detail links", async () => {
  mount(); expect(await screen.findByRole("heading", { name: experiment.name })).toBeVisible(); expect(screen.getByRole("link", { name: "Open experiment" })).toHaveAttribute("href", "/backtesting/model-lab/experiments/exp%2Fone"); fireEvent.click(screen.getByText("Saved experiment details · exp/one", { selector: "summary" })); const region = screen.getByRole("region", { name: "Saved model experiments" }); expect(region).toHaveTextContent(experiment.created_at); expect(region).toHaveTextContent("long-term, research"); expect(screen.getByText(/Definitions and runs are shared/)).toBeVisible();
});
it("creates the retained JSON payload with custom keys, market override and draft preserved", async () => {
  mount(); open(); fill("Experiment name", " New model "); fill("Model key", " plugin_model "); fill("Tags · comma-separated", "alpha, beta"); fill("Universe JSON", '{"tickers":["SAP.DE"],"market":"XETRA","custom":true}'); fill("Parameters JSON", '{"window":12,"enabled":false}'); fill("Cost model JSON", '{"commission_bps":0,"nested":{"cash":10}}'); submit();
  await waitFor(() => expect(createModelExperiment).toHaveBeenCalledWith({ name: "New model", description: "Baseline trend model", tags: ["alpha", "beta"], model_key: "plugin_model", benchmark_symbol: "SPY", start_date: "2025-01-01", end_date: "2025-12-31", universe_json: { tickers: ["SAP.DE"], market: "XETRA", custom: true }, params_json: { window: 12, enabled: false }, cost_model_json: { commission_bps: 0, nested: { cash: 10 } } }));
  expect(await screen.findByText(/Configuration saved/)).toHaveFocus(); expect(screen.getByLabelText("Experiment name")).toHaveValue(" New model "); expect(screen.getByRole("link", { name: "Open created experiment" })).toHaveAttribute("href", "/backtesting/model-lab/experiments/new-id");
});
it("validates name, model, ordered dates and object JSON without sending or losing the draft", () => {
  mount(); open(); fill("Experiment name", " "); submit(); expect(screen.getByRole("alert")).toHaveTextContent("ordered valid date"); fill("Experiment name", "Kept"); fill("Model key", " "); submit(); fill("Model key", "custom"); fill("Start date", "2026-01-01"); submit(); fill("Start date", "2025-01-01");
  for (const label of ["Universe JSON", "Parameters JSON", "Cost model JSON"]) {
    for (const json of ["{", "[]", "null", "12", '{"nested":{"infinite":1e309}}']) { fill(label, json); submit(); expect(screen.getByRole("alert")).toHaveTextContent(label); expect(screen.getByLabelText(label)).toHaveValue(json); }
    fill(label, "{}");
  } expect(createModelExperiment).not.toHaveBeenCalled();
});
it("shows the legacy market fallback explicitly while preserving user benchmark", async () => {
  useSettingsStore.setState({ selectedMarket: "CRYPTO" }); mount(); open(); expect(screen.getByText(/legacy form maps/)).toHaveTextContent("NASDAQ"); fill("Benchmark symbol", "MY-BENCH"); act(() => useSettingsStore.setState({ selectedMarket: "NSE" })); expect(screen.getByLabelText("Benchmark symbol")).toHaveValue("MY-BENCH"); submit(); await waitFor(() => expect(createModelExperiment).toHaveBeenCalledWith(expect.objectContaining({ universe_json: { market: "NSE", tickers: ["AAPL"] }, benchmark_symbol: "MY-BENCH" })));
});
it("filters the experiment registry without filtering the leaderboard", async () => {
  mount(); await screen.findByRole("heading", { name: experiment.name }); fill("Filter experiments by tag", "long-term"); fill("Filter experiments by model", "custom_model"); await waitFor(() => expect(listModelExperiments).toHaveBeenLastCalledWith({ tag: "long-term", model: "custom_model" })); expect(api.get).toHaveBeenCalledTimes(1); open(); fireEvent.click(await screen.findByRole("button", { name: "long-term", exact: true })); fireEvent.click(screen.getByRole("button", { name: "long-term", exact: true })); expect(screen.getByLabelText("Tags · comma-separated")).toHaveValue("baseline,trend,long-term");
});
it("sorts reported dates and service states without treating missing metrics as zero", async () => {
  mount(); const table = await screen.findByRole("table"); expect(within(table).getByRole("row", { name: /old-zero/ })).toHaveTextContent("0%"); expect(within(table).getByRole("row", { name: /missing/ })).toHaveTextContent("Not supplied"); fill("Sort returned rows by", "recency"); expect(within(table).getAllByRole("row")[1]).toHaveTextContent("newest"); expect(table).toHaveTextContent("2026-12-01T00:00:00Z"); fill("Sort returned rows by", "governance_state"); expect(within(table).getAllByRole("row")[1]).toHaveTextContent("approved"); expect(table).toHaveTextContent("12.3456%"); expect(screen.getByText(/Local sort covers returned/)).toHaveTextContent("not independent governance approval");
});
it("clears cached registries and scores independently on failed refreshes", async () => {
  mount(); await screen.findByRole("heading", { name: experiment.name }); await screen.findByRole("table"); open(); fill("Experiment name", "Kept draft"); vi.mocked(listModelExperiments).mockRejectedValue(new Error("PRIVATE_LIST")); fireEvent.click(screen.getByRole("button", { name: "Refresh experiments" })); expect(await within(screen.getByRole("region", { name: "Saved model experiments" })).findByRole("alert")).toHaveTextContent("no previous experiments"); expect(screen.queryByRole("heading", { name: experiment.name })).not.toBeInTheDocument(); expect(screen.getByRole("table")).toBeVisible(); vi.mocked(api.get).mockRejectedValue(new Error("PRIVATE_BOARD")); fireEvent.click(screen.getByRole("button", { name: "Refresh leaderboard" })); await within(screen.getByRole("region", { name: "Model Lab leaderboard" })).findByRole("alert"); expect(screen.queryByRole("table")).not.toBeInTheDocument(); expect(screen.getByLabelText("Experiment name")).toHaveValue("Kept draft"); expect(screen.queryByText(/PRIVATE_/)).not.toBeInTheDocument();
});
it("bounds duplicates and separates a saved create from failed follow-up retrieval", async () => {
  let release!: (value: any) => void; vi.mocked(createModelExperiment).mockImplementationOnce(() => new Promise(resolve => { release = resolve; })); mount(); open(); submit(); fireEvent.submit(screen.getByRole("button", { name: "Saving experiment…" }).closest("form")!); expect(createModelExperiment).toHaveBeenCalledTimes(1); expect(screen.getByLabelText("Parameters JSON")).toBeDisabled(); vi.mocked(listModelExperiments).mockRejectedValue(new Error("PRIVATE_LIST")); await act(async () => release({ id: "saved" })); expect(await screen.findByText(/Configuration saved/)).toHaveFocus(); await within(screen.getByRole("region", { name: "Saved model experiments" })).findByRole("alert"); expect(createModelExperiment).toHaveBeenCalledTimes(1);
});
it("retains unconfirmed creates without raw errors or automatic POST replay", async () => {
  vi.mocked(createModelExperiment).mockRejectedValueOnce(new Error("PRIVATE_SAVE")); mount(); open(); fill("Experiment name", "Uncertain"); submit(); expect(await screen.findByRole("alert")).toHaveTextContent("could not be confirmed"); expect(screen.getByLabelText("Experiment name")).toHaveValue("Uncertain"); expect(screen.queryByText("PRIVATE_SAVE")).not.toBeInTheDocument(); expect(createModelExperiment).toHaveBeenCalledTimes(1);
});
it("distinguishes empty and malformed registries/leaderboards", async () => {
  vi.mocked(listModelExperiments).mockResolvedValueOnce([]); vi.mocked(api.get).mockResolvedValueOnce({ data: { items: [] } }); mount(); await screen.findByText("No experiments returned for these filters."); await screen.findByText(/No leaderboard rows returned/); vi.mocked(listModelExperiments).mockResolvedValueOnce([null] as any); vi.mocked(api.get).mockResolvedValueOnce({ data: { items: [null] } }); fireEvent.click(screen.getByRole("button", { name: "Refresh experiments" })); fireEvent.click(screen.getByRole("button", { name: "Refresh leaderboard" })); await waitFor(() => expect(screen.getAllByRole("alert")).toHaveLength(2)); expect(screen.queryByText("No experiments returned for these filters.")).not.toBeInTheDocument();
});
it("keeps late filter and market responses bound to their original query", async () => {
  let releaseList!: (value: any) => void, releaseBoard!: (value: any) => void; vi.mocked(listModelExperiments).mockImplementationOnce(() => new Promise(resolve => { releaseList = resolve; })).mockResolvedValue([{ ...experiment, name: "Filtered model" }]); vi.mocked(api.get).mockImplementationOnce(() => new Promise(resolve => { releaseBoard = resolve; })).mockResolvedValue({ data: { items: [{ name: "India result", market: "NSE" }] } }); mount(); fill("Filter experiments by tag", "filtered"); fill("Leaderboard request market", "India"); await screen.findByRole("heading", { name: "Filtered model" }); await screen.findByText("India result"); await act(async () => { releaseList([{ ...experiment, name: "LATE_REGISTRY" }]); releaseBoard({ data: { items: [{ name: "LATE_US" }] } }); }); expect(screen.queryByText(/LATE_/)).not.toBeInTheDocument(); expect(api.get).toHaveBeenLastCalledWith("/model-lab/leaderboard", { params: { market: "India" } });
});
