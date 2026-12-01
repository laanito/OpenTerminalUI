import React from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { fetchRecentInsiderTrades, fetchTopInsiderBuyers, fetchTopInsiderSellers, fetchInsiderClusterBuys } from "../api/client";
import { InsiderActivityPage } from "../pages/InsiderActivityPage";

vi.mock("../api/client", () => ({
  fetchRecentInsiderTrades: vi.fn(async () => ({
    trades: [
      {
        date: "2026-04-02",
        symbol: "RELIANCE",
        name: "Reliance Industries",
        insider_name: "Mukesh D Ambani",
        designation: "Chairman",
        type: "buy",
        quantity: 2500,
        price: 2800,
        value: 7_000_000,
        post_holding_pct: null,
      },
    ],
  })),
  fetchTopInsiderBuyers: vi.fn(async () => ({
    buyers: [
      {
        symbol: "RELIANCE",
        name: "Reliance Industries",
        total_value: 15_000_000,
        trade_count: 3,
        avg_price: 2825,
        latest_date: "2026-04-02",
      },
    ],
  })),
  fetchTopInsiderSellers: vi.fn(async () => ({
    sellers: [
      {
        symbol: "TCS",
        name: "Tata Consultancy Services",
        total_value: 9_000_000,
        trade_count: 2,
        avg_price: 4100,
        latest_date: "2026-04-01",
      },
    ],
  })),
  fetchInsiderClusterBuys: vi.fn(async () => ({
    clusters: [
      {
        symbol: "RELIANCE",
        name: "Reliance Industries",
        insider_count: 3,
        total_value: 18_000_000,
        insiders: [
          { name: "Mukesh D Ambani", designation: "Chairman", value: 7_000_000, date: "2026-04-02" },
          { name: "Sandeep Batra", designation: "Executive Director", value: 6_000_000, date: "2026-04-01" },
          { name: "Keki M Mistry", designation: "Independent Director", value: 5_000_000, date: "2026-03-30" },
        ],
      },
    ],
  })),
}));

function renderPage() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <InsiderActivityPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("InsiderActivityPage", () => {
  beforeEach(() => { vi.clearAllMocks(); localStorage.clear(); });
  it("keeps independent views, native values and coverage explicit", async () => {
    renderPage();
    const grid = await screen.findByRole("grid", { name: "Insider records grid" });
    expect(grid).toHaveTextContent("7,000,000"); expect(grid).not.toHaveTextContent("$");
    expect(screen.getByText(/hidden from general navigation/)).toBeVisible();
    expect(fetchTopInsiderBuyers).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Cluster Buys", exact: true }));
    await screen.findByTestId("cluster-buy-card");
    fireEvent.click(screen.getByText("Insider list · RELIANCE"));
    expect(screen.getByText("Independent Director")).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Top Buyers", exact: true }));
    expect(await screen.findByRole("grid")).toHaveTextContent("2,825");
    expect(fetchTopInsiderBuyers).toHaveBeenCalledWith(90, 20);
    expect(screen.getByText(/not a currency-normalized ranking/)).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Top Sellers", exact: true }));
    expect(await screen.findByRole("grid")).toHaveTextContent("TCS");
    expect(fetchTopInsiderSellers).toHaveBeenCalledWith(90, 20);
  });
  it("applies validated drafts explicitly and filters inclusive end dates locally", async () => {
    renderPage(); await screen.findByRole("grid");
    fireEvent.change(screen.getByLabelText("Recent insider minimum value · native"), { target: { value: "0.125" } });
    fireEvent.change(screen.getByLabelText("Recent insider from date"), { target: { value: "2026-04-02" } });
    fireEvent.change(screen.getByLabelText("Recent insider to date"), { target: { value: "2026-04-02" } });
    expect(fetchRecentInsiderTrades).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole("button", { name: "Apply recent filters" }));
    await waitFor(() => expect(fetchRecentInsiderTrades).toHaveBeenLastCalledWith({ days: 30, min_value: 0.125, type: "", limit: 100 }));
    expect(await screen.findByRole("grid")).toHaveTextContent("RELIANCE");
    fireEvent.change(screen.getByLabelText("Recent insider from date"), { target: { value: "2026-04-03" } });
    fireEvent.click(screen.getByRole("button", { name: "Apply recent filters" }));
    expect(screen.getByRole("alert")).toHaveTextContent("ordered date range");
    expect(screen.getByRole("grid")).toHaveTextContent("RELIANCE");
  });
  it("does not assign undated records to a local date interval", async () => {
    const row = { symbol: "AAPL", name: "Apple", date: null, insider_name: "A", type: "buy", quantity: 1 };
    vi.mocked(fetchRecentInsiderTrades).mockResolvedValueOnce({ trades: [row] } as never).mockResolvedValueOnce({ trades: [row] } as never);
    renderPage(); await screen.findByRole("grid");
    fireEvent.change(screen.getByLabelText("Recent insider from date"), { target: { value: "2026-04-02" } });
    fireEvent.click(screen.getByRole("button", { name: "Apply recent filters" }));
    expect(await screen.findByText(/No insider records returned/)).toBeVisible();
    expect(screen.queryByRole("grid")).not.toBeInTheDocument();
  });
  it("keeps saved recent and ranked column preferences independent", async () => {
    localStorage.setItem("dense-table:insider-recent-trades:columns:v1", JSON.stringify({ widths: { name: 400 } }));
    localStorage.setItem("dense-table:insider-buyers:columns:v1", JSON.stringify({ widths: { name: 700 } }));
    renderPage(); await screen.findByRole("grid");
    expect(screen.getByRole("separator", { name: "Resize column Company" })).toHaveAttribute("aria-valuenow", "400");
    fireEvent.click(screen.getByRole("button", { name: "Top Buyers", exact: true })); await screen.findByRole("grid");
    expect(screen.getByRole("separator", { name: "Resize column Company" })).toHaveAttribute("aria-valuenow", "700");
    fireEvent.click(screen.getByRole("button", { name: "Recent Trades", exact: true })); await screen.findByRole("grid");
    expect(screen.getByRole("separator", { name: "Resize column Company" })).toHaveAttribute("aria-valuenow", "400");
  });
  it("inspects complete records and returns focus", async () => {
    renderPage(); const button = await screen.findByRole("button", { name: "Inspect record RELIANCE" });
    fireEvent.click(button); const selected = screen.getByRole("region", { name: "Selected insider record" });
    expect(selected).toHaveFocus(); expect(within(selected).getByText("Post-holding · %").parentElement).toHaveTextContent("Not supplied");
    expect(within(selected).getByRole("link", { name: "Open Security Hub" })).toHaveAttribute("href", "/equity/security/RELIANCE");
    fireEvent.click(within(selected).getByRole("button", { name: "Close record" })); expect(button).toHaveFocus();
  });
  it("does not turn absent numbers into zero and preserves native precision", async () => {
    vi.mocked(fetchRecentInsiderTrades).mockResolvedValueOnce({ trades: [{ symbol: "BTC-USD", name: "Bitcoin", date: "2026-04-02", insider_name: "A", type: "unknown", quantity: 0, price: 0.12345678, value: null }] });
    renderPage(); const grid = await screen.findByRole("grid"); expect(grid).toHaveTextContent("0.12345678");
    expect(within(grid).getAllByText("Not supplied")).toHaveLength(3);
    expect(within(grid).getByRole("gridcell", { name: "0", exact: true })).toBeVisible();
  });
  it("hides cached rows and inspection after a failed refresh", async () => {
    renderPage(); fireEvent.click(await screen.findByRole("button", { name: "Inspect record RELIANCE" }));
    vi.mocked(fetchRecentInsiderTrades).mockRejectedValueOnce(new Error("PRIVATE_DETAIL"));
    fireEvent.click(screen.getByRole("button", { name: "Refresh insider records" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("no previous rows or inspection");
    expect(screen.queryByRole("grid")).not.toBeInTheDocument(); expect(screen.queryByRole("region", { name: "Selected insider record" })).not.toBeInTheDocument();
    expect(screen.queryByText("PRIVATE_DETAIL")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Refresh insider records" }));
    await screen.findByRole("grid"); expect(screen.queryByRole("region", { name: "Selected insider record" })).not.toBeInTheDocument();
  });
  it("distinguishes empty coverage from market-wide inactivity", async () => {
    vi.mocked(fetchRecentInsiderTrades).mockResolvedValueOnce({ trades: [] }); renderPage();
    expect(await screen.findByText(/No insider records returned/)).toBeVisible(); expect(screen.queryByRole("grid")).not.toBeInTheDocument();
  });
  it("rejects malformed rows without leaking provider details", async () => {
    vi.mocked(fetchRecentInsiderTrades).mockResolvedValueOnce({ trades: [null] } as never); renderPage();
    expect(await screen.findByRole("alert")).toHaveTextContent("unreadable records"); expect(screen.queryByRole("grid")).not.toBeInTheDocument();
  });
  it("withholds fallback records but qualifies stale cache", async () => {
    vi.mocked(fetchTopInsiderBuyers).mockResolvedValueOnce({ buyers: [{ symbol: "AAPL", name: "Apple", total_value: 123, trade_count: 2, avg_price: 1 }], degraded: { reason: "provider_error", source: "fallback" } });
    vi.mocked(fetchTopInsiderSellers).mockResolvedValueOnce({ sellers: [{ symbol: "AAPL", name: "Apple", total_value: 123, trade_count: 2, avg_price: 1 }], degraded: { reason: "provider_error", source: "stale_cache" } });
    renderPage(); await screen.findByRole("grid"); fireEvent.click(screen.getByRole("button", { name: "Top Buyers", exact: true }));
    await screen.findByText("Non-live fallback records are withheld."); expect(screen.queryByRole("grid")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Top Sellers", exact: true })); await screen.findByRole("grid"); expect(screen.getByText(/Stale cached insider/)).toBeVisible();
  });
  it("rejects malformed cluster members", async () => {
    vi.mocked(fetchInsiderClusterBuys).mockResolvedValueOnce({ clusters: [{ symbol: "AAPL", insiders: [null] }] } as never);
    renderPage(); await screen.findByRole("grid"); fireEvent.click(screen.getByRole("button", { name: "Cluster Buys", exact: true })); expect(await screen.findByRole("alert")).toHaveTextContent("unreadable records");
  });
});
