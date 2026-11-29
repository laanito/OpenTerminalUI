import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { FactorDashboardPage } from "../pages/FactorDashboard";
import { IntelligenceTimelinePage } from "../pages/IntelligenceTimelinePage";
import { fetchStockIdeas, fetchSymbolFactors } from "../api/client";
import { fetchIntelligenceTimelineReport } from "../api/intelligence";
vi.mock("../api/client", () => ({ fetchStockIdeas: vi.fn(), fetchSymbolFactors: vi.fn() }));
vi.mock("../api/intelligence", () => ({ fetchIntelligenceTimelineReport: vi.fn() }));
vi.mock("../store/settingsStore", () => ({ useSettingsStore: (fn: any) => fn({ selectedMarket: "NASDAQ" }) }));
vi.mock("../store/stockStore", () => ({ useStockStore: (fn: any) => fn({ ticker: "AAPL" }) }));
vi.mock("recharts", () => ({ ResponsiveContainer: ({ children }: any) => children, BarChart: ({ children }: any) => <div>{children}</div>, Bar: () => null, CartesianGrid: () => null, ReferenceLine: () => null, Tooltip: () => null, XAxis: () => null, YAxis: () => null }));
const idea = { symbol: "AAPL", as_of: "2026-11-29", company_name: "A long readable company name", sector: "Technology", scores: { rank: 4, composite: -.45 } };
const entry = { id: "news-1", kind: "news" as const, title: "A long returned evidence headline", symbol: "AAPL", timestamp: "2026-11-29T10:00:00Z", source: "A detailed source label", url: "javascript:alert(1)" };
function mount(node: React.ReactNode) { const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } }); return render(<MemoryRouter><QueryClientProvider client={client}>{node}</QueryClientProvider></MemoryRouter>); }
beforeEach(() => { vi.mocked(fetchStockIdeas).mockReset().mockResolvedValue([idea]); vi.mocked(fetchSymbolFactors).mockReset().mockResolvedValue({ symbol: "AAPL", scores: { value: -1.2345, momentum: 0, quality: .4, low_volatility: -.25, composite: -.45 } }); vi.mocked(fetchIntelligenceTimelineReport).mockReset().mockResolvedValue({ items: [entry], failedSources: [] }); });
it("shows supplied native fields, signed scores and zero without percentage conversion", async () => {
  mount(<FactorDashboardPage />); expect(await screen.findByRole("button", { name: "AAPL", exact: true })).toHaveAttribute("aria-pressed", "true"); const panel = screen.getByRole("region", { name: "Selected factor evidence" }); expect(await within(panel).findByText("-1.2345")).toBeInTheDocument(); expect(within(panel).getByText("0", { exact: true })).toBeInTheDocument(); expect(within(panel).getByText("As of: Not supplied")).toBeInTheDocument(); expect(within(panel).getByText("-0.25")).toBeInTheDocument(); expect(within(panel).getByText("No ranking explanation returned.")).toBeInTheDocument(); expect(screen.getAllByText(idea.company_name)).toHaveLength(2); expect(fetchStockIdeas).toHaveBeenCalledWith({ market: "US", sector: undefined, quintile: 5, limit: 75 });
});
it("keeps missing factor values distinct from zero", async () => {
  vi.mocked(fetchSymbolFactors).mockResolvedValue({ symbol: "AAPL", scores: {} }); mount(<FactorDashboardPage />); expect(await screen.findByText("No numeric factor scores returned.")).toBeInTheDocument(); expect(within(screen.getByRole("region", { name: "Selected factor evidence" })).getAllByText("Not supplied")).toHaveLength(5);
});
it("hides failed cached factor evidence while keeping the idea list", async () => {
  mount(<FactorDashboardPage />); await screen.findByText("-1.2345"); vi.mocked(fetchSymbolFactors).mockRejectedValue(new Error("PRIVATE_CONTEXT")); fireEvent.click(screen.getByRole("button", { name: "Refresh factors" })); await screen.findByRole("alert"); expect(screen.queryByText("-1.2345")).not.toBeInTheDocument(); expect(screen.getByRole("button", { name: "AAPL", exact: true })).toBeInTheDocument(); expect(screen.queryByText("PRIVATE_CONTEXT")).not.toBeInTheDocument();
});
it("does not use a different symbol's breakdown and resets selection on scope change", async () => {
  vi.mocked(fetchSymbolFactors).mockResolvedValue({ symbol: "WRONG", scores: { value: 99 } }); mount(<FactorDashboardPage />); await screen.findByRole("alert"); expect(screen.queryByText("99")).not.toBeInTheDocument(); fireEvent.change(screen.getByRole("combobox", { name: "Factor market" }), { target: { value: "India" } }); await waitFor(() => expect(fetchStockIdeas).toHaveBeenCalledWith({ market: "India", sector: undefined, quintile: 5, limit: 75 }));
});
it("distinguishes idea failures from empty results", async () => {
  vi.mocked(fetchStockIdeas).mockRejectedValue(new Error("private")); mount(<FactorDashboardPage />); await screen.findByRole("alert"); expect(screen.queryByText("No ideas returned for this scope.")).not.toBeInTheDocument(); vi.mocked(fetchStockIdeas).mockResolvedValue([]); fireEvent.click(screen.getByRole("button", { name: "Refresh ideas" })); expect(await screen.findByText("No ideas returned for this scope.")).toBeInTheDocument();
});
it("shows timeline source failures and exact timestamps without unsafe links", async () => {
  vi.mocked(fetchIntelligenceTimelineReport).mockResolvedValue({ items: [entry], failedSources: ["Events"] }); mount(<IntelligenceTimelinePage />); expect(await screen.findByText(entry.title)).toBeInTheDocument(); expect(screen.getByRole("alert")).toHaveTextContent("Partial timeline: Events"); expect(screen.getByText(`Returned timestamp: ${entry.timestamp}`)).toBeInTheDocument(); expect(screen.queryByRole("link")).not.toBeInTheDocument(); expect(screen.getByText(/does not include model signals/)).toBeInTheDocument();
});
it("retains the applied timeline until Load and rejects an empty draft", async () => {
  mount(<IntelligenceTimelinePage />); await screen.findByText(entry.title); fireEvent.change(screen.getByRole("textbox", { name: "Timeline symbol" }), { target: { value: "msft" } }); expect(fetchIntelligenceTimelineReport).toHaveBeenCalledTimes(1); fireEvent.click(screen.getByRole("button", { name: "Load timeline" })); await waitFor(() => expect(fetchIntelligenceTimelineReport).toHaveBeenLastCalledWith(expect.objectContaining({ symbol: "MSFT", market: "NASDAQ", limit: 40 }))); fireEvent.change(screen.getByRole("textbox", { name: "Timeline symbol" }), { target: { value: " " } }); fireEvent.click(screen.getByRole("button", { name: "Load timeline" })); expect(screen.getByRole("alert")).toHaveTextContent("Enter a symbol");
});
it("clears timeline entries on total source failure and distinguishes empty success", async () => {
  mount(<IntelligenceTimelinePage />); await screen.findByText(entry.title); vi.mocked(fetchIntelligenceTimelineReport).mockResolvedValue({ items: [], failedSources: ["News", "Alerts", "Events", "Earnings", "Insider activity", "Corporate actions"] }); fireEvent.click(screen.getByRole("button", { name: "Refresh timeline" })); expect(await screen.findByRole("alert")).toHaveTextContent("Timeline sources unavailable"); expect(screen.queryByText(entry.title)).not.toBeInTheDocument(); vi.mocked(fetchIntelligenceTimelineReport).mockResolvedValue({ items: [], failedSources: [] }); fireEvent.click(screen.getByRole("button", { name: "Refresh timeline" })); expect(await screen.findByText(/No entries returned for this scope/)).toBeInTheDocument(); expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});
