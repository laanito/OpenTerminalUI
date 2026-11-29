import { render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { DashboardPage } from "../pages/Dashboard";
const mock = vi.hoisted(() => ({ market: {} as any, deals: {} as any, earnings: {} as any, events: {} as any }));
vi.mock("../hooks/useStocks", () => ({ useMarketStatus: () => mock.market, useBulkDeals: () => mock.deals, useEarningsCalendar: () => mock.earnings, useEvents: () => mock.events }));
vi.mock("../hooks/useDisplayCurrency", () => ({ useDisplayCurrency: () => ({ formatMoney: (n: number, c: string) => `${n} ${c}` }) }));
const ready = (data: unknown) => ({ data, isPending: false, isFetching: false, isError: false, dataUpdatedAt: 1700000000000, refetch: vi.fn() });
beforeEach(() => { mock.market = ready({ marketState: [], sp500: 6001.25, sp500Pct: -1.25, nasdaq: null, dowjones: 43000 }); mock.deals = ready({ data: [] }); mock.earnings = ready([]); mock.events = ready([]); });
it("renders actual index values and missing coverage without inferring a live feed", () => {
  render(<DashboardPage />); expect(screen.getByText("6,001.25")).toBeInTheDocument(); expect(screen.getByText("Change: -1.25%")).toBeInTheDocument(); expect(screen.getAllByText("Not supplied").length).toBeGreaterThan(0); expect(screen.queryByText("LIVE", { exact: true })).not.toBeInTheDocument(); expect(screen.queryByText("Feed Connected")).not.toBeInTheDocument(); expect(screen.getByText(/no connected live source/i)).toBeInTheDocument();
});
it("clears failed cached output independently and suppresses raw provider errors", () => {
  mock.market.isError = true; mock.deals = { ...ready({ error: "PRIVATE_PROVIDER_CONTEXT", data: [{ symbol: "STALE", clientName: "Hidden stale client", buySell: "BUY", quantity: 1, tradePrice: 100 }] }) }; mock.earnings = { ...ready([{ symbol: "OLD", earnings_date: "2026-11-29", fiscal_quarter: "Q3" }]), isError: true };
  render(<DashboardPage />); expect(screen.getAllByRole("alert")).toHaveLength(3); expect(screen.queryByText("6,001.25")).not.toBeInTheDocument(); expect(screen.queryByText("Hidden stale client")).not.toBeInTheDocument(); expect(screen.queryByText("OLD")).not.toBeInTheDocument(); expect(screen.queryByText("PRIVATE_PROVIDER_CONTEXT")).not.toBeInTheDocument(); expect(screen.getByText(/No events returned/)).toBeInTheDocument();
});
it("keeps long deal clients, fractional units and supplied calendar dates readable", () => {
  mock.deals = ready({ data: [{ symbol: "LONG", clientName: "Long international institutional client with an untruncated research desk name", buySell: "SELL", quantity: 1.123456789, tradePrice: 1200 }, { symbol: "INVALID", clientName: "Not a valid side", quantity: 1, tradePrice: 2 }] }); mock.events = ready([{ ticker: "LONG", date: "2026-12-01", event: "A long corporate event description spanning the report panel" }]);
  render(<DashboardPage />); expect(screen.getByText(/Long international institutional client/)).toBeInTheDocument(); expect(screen.getByText("1.123456789")).toBeInTheDocument(); expect(screen.getByText("1200 INR")).toBeInTheDocument(); expect(screen.queryByText("INVALID")).not.toBeInTheDocument(); expect(screen.getByText("2026-12-01 · returned calendar entry")).toBeInTheDocument(); expect(screen.getByRole("region", { name: "Bulk deal values" })).toHaveAttribute("tabindex", "0");
});
it("gives each pending report a named loading state rather than empty results", () => {
  for (const key of ["market", "deals", "earnings", "events"] as const) mock[key] = { ...ready(undefined), isPending: true, isFetching: true };
  render(<DashboardPage />); expect(screen.getAllByRole("status")).toHaveLength(4); expect(screen.queryByText(/No earnings events returned/)).not.toBeInTheDocument(); expect(screen.getByRole("button", { name: "Checking indices…" })).toBeDisabled();
});
