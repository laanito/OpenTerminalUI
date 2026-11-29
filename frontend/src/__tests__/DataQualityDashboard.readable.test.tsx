import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { DataQualityDashboard } from "../pages/DataQualityDashboard";
vi.mock("../api/client", () => ({ api: { get: vi.fn() } }));
const health = { status: "warning", timestamp: "2026-11-29T10:00:00Z", metrics: { stale_symbols: 12, missing_bars_24h: 450, outliers_detected: 3 }, issues: [{ level: "critical", type: "A long retained reference issue type", message: "A long diagnostic message that must remain readable without ellipsis" }] };
const tasks = [{ task: "LONG_INTERNATIONAL_REFERENCE_BACKFILL_TASK", status: "running", progress: 85 }];
let healthFailed: number, backfillFailed: number;
beforeEach(() => { healthFailed = 0; backfillFailed = 0; vi.mocked(api.get).mockReset().mockImplementation(async (path) => { const failed = String(path).endsWith("/health") ? healthFailed : backfillFailed; if (failed) throw { response: { status: failed }, message: "PRIVATE_PROVIDER_CONTEXT" }; return { data: String(path).endsWith("/health") ? health : tasks } as any; }); });
function mount() { const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } }); return render(<QueryClientProvider client={client}><DataQualityDashboard /></QueryClientProvider>); }
it("labels fixed responses as examples and exposes exact progress without health claims", async () => {
  mount(); expect(screen.getByRole("complementary", { name: "Reference data notice" })).toHaveTextContent("not measured system health"); expect(await screen.findByText(health.issues[0].message)).toBeInTheDocument(); expect(await screen.findByRole("progressbar")).toHaveAttribute("value", "85"); expect(screen.getByText(/running · 85%/)).toBeInTheDocument(); expect(screen.queryByText("System Status")).not.toBeInTheDocument(); expect(screen.queryByText("Active Issues")).not.toBeInTheDocument();
});
it("shows independent failures and retries an authorized read without hiding the other error", async () => {
  healthFailed = 403; backfillFailed = 503; mount(); expect(await screen.findByText(/Administrator access required/)).toBeInTheDocument(); await waitFor(() => expect(screen.getAllByRole("alert")).toHaveLength(2)); healthFailed = 0; fireEvent.click(screen.getByRole("button", { name: "Refresh health example" })); expect(await screen.findByText(health.issues[0].message)).toBeInTheDocument(); expect(within(screen.getByRole("region", { name: "Reference backfill response" })).getByRole("alert")).toHaveTextContent("unavailable"); expect(screen.queryByText("PRIVATE_PROVIDER_CONTEXT")).not.toBeInTheDocument();
});
it("removes stale health on a failed refresh while preserving independent backfill", async () => {
  mount(); await screen.findByText(health.issues[0].message); await screen.findByRole("progressbar"); healthFailed = 503; fireEvent.click(screen.getByRole("button", { name: "Refresh health example" })); await screen.findByRole("alert"); expect(screen.queryByText(health.issues[0].message)).not.toBeInTheDocument(); expect(screen.queryByText("450")).not.toBeInTheDocument(); expect(screen.getByRole("progressbar")).toHaveAttribute("value", "85");
});
it("treats malformed responses as unavailable rather than zero or healthy", async () => {
  vi.mocked(api.get).mockResolvedValue({ data: { status: "healthy", metrics: {} } }); mount(); await waitFor(() => expect(screen.getAllByRole("alert")).toHaveLength(2)); expect(screen.queryByText("healthy")).not.toBeInTheDocument(); expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
});
it("allows empty examples without inventing operational coverage", async () => {
  vi.mocked(api.get).mockImplementation(async path => ({ data: String(path).endsWith("/health") ? { ...health, issues: [] } : [] }) as any); mount(); expect(await screen.findByText(/No example issues returned/)).toBeInTheDocument(); expect(await screen.findByText(/No example tasks returned/)).toBeInTheDocument();
});
