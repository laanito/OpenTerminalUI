import { fireEvent, render, screen, within, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { OpsDashboardPage } from "../pages/OpsDashboard";
import { fetchFeedHealth, fetchKillSwitches, fetchOpsDataQuality } from "../api/client";
vi.mock("../api/client", () => ({ fetchFeedHealth: vi.fn(), fetchKillSwitches: vi.fn(), fetchOpsDataQuality: vi.fn() }));
const provider = "A complete international runtime provider name with retained source identity";
const report = { timestamp: "2026-12-01T10:00:00Z", us_stream: { primary_provider: provider }, symbols: [
  { symbol: "AAPL", health_status: "healthy", ticks_per_minute: 0, average_latency_ms: null, bars_received_today: 0, bars_expected_today: 25, last_tick_time: "2026-12-01T09:59:00Z", provider_source: provider, tick_rate_history: [1.12345678, 0, 3] },
  { symbol: "MSFT", health_status: "stale", ticks_per_minute: null, average_latency_ms: 12.12345678, bars_received_today: null, bars_expected_today: null, last_tick_time: null, provider_source: null, tick_rate_history: [1, null, 2] },
] };
beforeEach(() => {
  vi.mocked(fetchFeedHealth).mockReset().mockResolvedValue({ kite_stream_status: "uninitialized", us_primary_provider: provider, ws_connected_clients: 0, ws_subscriptions: null, timestamp: "2026-12-01T10:00:00Z" });
  vi.mocked(fetchKillSwitches).mockReset().mockResolvedValue([{ id: "stop", scope: "A complete installation-wide simulated-order stop scope", enabled: false, reason: "Full reason retained across narrow screens", updated_at: "2026-12-01T09:00:00Z" }]);
  vi.mocked(fetchOpsDataQuality).mockReset().mockResolvedValue(report as any);
});
it("keeps full measured names, UTC timestamps, zero/missing and stop state distinct from operational health", async () => {
  render(<OpsDashboardPage />); const feed = screen.getByRole("region", { name: "Feed health report" }); await within(feed).findByText(provider);
  expect(within(feed).getByText("WebSocket clients").nextElementSibling).toHaveTextContent("0"); expect(within(feed).getByText("WebSocket subscriptions").nextElementSibling).toHaveTextContent("Not supplied");
  expect(feed).toHaveTextContent("2026-12-01T10:00:00.000Z"); await screen.findByText("Stop disabled"); expect(screen.queryByText("OPERATIONAL", { exact: true })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /halt|enable.*stop|disable.*stop/i })).not.toBeInTheDocument();
  vi.mocked(fetchFeedHealth).mockResolvedValueOnce({ timestamp: "2026-12-01T10:00:00" }); fireEvent.click(within(feed).getByRole("button", { name: "Refresh feed health" }));
  await waitFor(() => expect(within(feed).getByText("Response timestamp · UTC").nextElementSibling).toHaveTextContent("Not supplied"));
});
it("fails each read independently and clears previous data without exposing raw errors", async () => {
  render(<OpsDashboardPage />); await screen.findByRole("table");
  vi.mocked(fetchFeedHealth).mockRejectedValueOnce(new Error("PRIVATE_FEED")); fireEvent.click(screen.getByRole("button", { name: "Refresh feed health" }));
  const feed = screen.getByRole("region", { name: "Feed health report" }); expect(await within(feed).findByRole("alert")).toHaveTextContent("no previous measurements"); expect(within(feed).queryByText(provider)).not.toBeInTheDocument(); expect(screen.getByRole("table")).toBeVisible(); expect(screen.getByText("Stop disabled")).toBeVisible();
  vi.mocked(fetchOpsDataQuality).mockRejectedValueOnce(new Error("PRIVATE_QUALITY")); fireEvent.click(screen.getByRole("button", { name: "Refresh data quality" })); expect(await within(screen.getByRole("region", { name: "Operational data quality" })).findByRole("alert")).toHaveTextContent("no previous metrics"); expect(screen.queryByRole("table")).not.toBeInTheDocument(); expect(screen.queryByText(/PRIVATE_/)).not.toBeInTheDocument();
});
it("preserves sorting through refresh and keeps missing numeric values last in both directions", async () => {
  render(<OpsDashboardPage />); const table = await screen.findByRole("table"); const rows = () => within(table).getAllByRole("row").slice(1);
  fireEvent.click(within(table).getByRole("button", { name: "Ticks per minute", exact: true })); expect(rows()[0]).toHaveTextContent("AAPL");
  fireEvent.click(within(table).getByRole("button", { name: /^Ticks per minute/ })); expect(rows()[0]).toHaveTextContent("AAPL");
  expect(within(table).getByRole("columnheader", { name: /^Ticks per minute/ })).toHaveAttribute("aria-sort", "ascending");
  fireEvent.click(screen.getByRole("button", { name: "Refresh data quality" })); await screen.findByRole("table"); expect(screen.getByRole("columnheader", { name: /^Ticks per minute/ })).toHaveAttribute("aria-sort", "ascending");
});
it("shows exact tick-rate samples and withholds incomplete sparklines", async () => {
  render(<OpsDashboardPage />); const table = await screen.findByRole("table"); fireEvent.click(within(table).getByText("Inspect tick-rate samples · AAPL", { selector: "summary" }));
  expect(table).toHaveTextContent("1.12345678, 0, 3"); expect(within(table).getByRole("img", { name: "Tick-rate shape for AAPL" })).toBeVisible();
  expect(within(table).queryByRole("img", { name: "Tick-rate shape for MSFT" })).not.toBeInTheDocument(); expect(table).toHaveTextContent("2026-12-01T09:59:00.000Z");
});
it("refreshes all monitor reads and separates empty coverage from failures", async () => {
  vi.mocked(fetchKillSwitches).mockResolvedValue([]); vi.mocked(fetchOpsDataQuality).mockResolvedValue({ ...report, symbols: [] }); render(<OpsDashboardPage />);
  await screen.findByText("No global kill switches are configured."); await screen.findByText(/No monitored symbols returned/); fireEvent.click(screen.getByRole("button", { name: "Refresh all monitor reads" }));
  await waitFor(() => expect(fetchFeedHealth).toHaveBeenCalledTimes(2)); expect(fetchKillSwitches).toHaveBeenCalledTimes(2); expect(fetchOpsDataQuality).toHaveBeenCalledTimes(2);
});
it("rejects malformed read shapes without presenting an empty healthy monitor", async () => {
  vi.mocked(fetchFeedHealth).mockResolvedValueOnce([] as any); vi.mocked(fetchKillSwitches).mockResolvedValueOnce([null] as any); vi.mocked(fetchOpsDataQuality).mockResolvedValueOnce({ symbols: [null] } as any);
  render(<OpsDashboardPage />); await waitFor(() => expect(screen.getAllByRole("alert")).toHaveLength(3)); expect(screen.queryByText("No global kill switches are configured.")).not.toBeInTheDocument(); expect(screen.queryByRole("table")).not.toBeInTheDocument();
});
