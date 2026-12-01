import { fireEvent, render, screen, within, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, expect, it, vi } from "vitest";
import { BondsPage } from "../pages/equity/bonds/Bonds";
import { api } from "../api/base";
vi.mock("../api/base", () => ({ api: { get: vi.fn() } }));
const issuer = "A complete issuer name spanning several words and multiple jurisdictions";
const bond = { isin: "EXAMPLE00001", issuer, coupon: 0, maturity_date: "2036-12-01", rating: "AA+", yield: null, price: 99.12345678, type: "Corporate" };
const history = [
  { date: "2026-12-01", ig_yield: 4.12345678, hy_yield: null, spread: 0 },
  { date: "2026-11-01", ig_yield: 3, hy_yield: 5, spread: -12.125678 },
];
function mount() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } });
  return render(<QueryClientProvider client={client}><BondsPage /></QueryClientProvider>);
}
beforeEach(() => {
  vi.mocked(api.get).mockReset().mockImplementation(async path => ({ data: String(path).endsWith("screener") ? { bonds: [bond] } : String(path).endsWith("credit-spreads") ? { history } : { migrations: [{ issuer, old_rating: null, new_rating: "AA", action: "Withdrawn", date: "2026-12-01" }] } }));
});
it("uses bounded authenticated client reads and explicit applied filters", async () => {
  mount(); await screen.findByRole("table"); expect(api.get).toHaveBeenCalledTimes(1);
  expect(api.get).toHaveBeenCalledWith("/bonds/screener", { params: { rating: undefined, issuer_type: undefined } });
  fireEvent.change(screen.getByLabelText("Rating filter"), { target: { value: "AA+" } });
  fireEvent.change(screen.getByLabelText("Issuer type filter"), { target: { value: "Corporate" } });
  expect(api.get).toHaveBeenCalledTimes(1); expect(screen.getByText(/Unapplied changes/)).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Apply bond filters" }));
  await waitFor(() => expect(api.get).toHaveBeenLastCalledWith("/bonds/screener", { params: { rating: "AA+", issuer_type: "Corporate" } }));
  expect(await screen.findByRole("table")).toHaveTextContent(issuer);
  expect(screen.getByText(/Rating: AA\+/)).toHaveTextContent("issuer type: Corporate");
});
it("keeps full issuer text, finite precision and zero distinct from absent fields", async () => {
  mount(); const table = await screen.findByRole("table"); expect(table).toHaveTextContent(issuer);
  expect(within(table).getByRole("cell", { name: "0", exact: true })).toBeVisible();
  expect(within(table).getByRole("cell", { name: "Not supplied", exact: true })).toBeVisible();
  expect(table).toHaveTextContent("99.12345678"); expect(table).not.toHaveTextContent("$");
});
it("uses chronological latest spread, all returned range and no invented 30/90-day window", async () => {
  mount(); await screen.findByRole("table"); fireEvent.click(screen.getByRole("button", { name: "Credit Spreads", exact: true }));
  const context = await screen.findByRole("region", { name: "Returned spread context" });
  expect(context).toHaveTextContent("-12.125678 to 0");
  expect(within(context).getByText("Latest returned date").nextElementSibling).toHaveTextContent("2026-12-01");
  expect(within(context).getByText("HY yield · reported %").nextElementSibling).toHaveTextContent("Not supplied");
  expect(screen.getByRole("button", { name: "Show spread plot" })).toBeVisible();
  expect(context).toHaveTextContent("not a fixed 30-day range");
});
it("retains migration action text without inventing a downgrade for unknown actions", async () => {
  mount(); await screen.findByRole("table"); fireEvent.click(screen.getByRole("button", { name: "Rating Migrations" }));
  const table = await screen.findByRole("table"); expect(table).toHaveTextContent("Withdrawn"); expect(table).not.toHaveTextContent("↓"); expect(table).toHaveTextContent("Not supplied");
});
it("clears failed cached records and retries without showing private errors", async () => {
  mount(); await screen.findByRole("table"); vi.mocked(api.get).mockRejectedValueOnce(new Error("PRIVATE_DETAIL"));
  fireEvent.click(screen.getByRole("button", { name: "Refresh bond view" })); expect(await screen.findByRole("alert")).toHaveTextContent("no previous records, summary or plot");
  expect(screen.queryByRole("table")).not.toBeInTheDocument(); expect(screen.queryByText("PRIVATE_DETAIL")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Refresh bond view" })); await screen.findByRole("table");
});
it("keeps each view's degraded status independent and withholds fallback data", async () => {
  vi.mocked(api.get).mockResolvedValueOnce({ data: { bonds: [], degraded: { reason: "no_live_source", source: "fallback" } } });
  mount(); await screen.findByText(/No bond records returned/); fireEvent.click(screen.getByRole("button", { name: "Credit Spreads", exact: true }));
  await screen.findByRole("table"); expect(screen.queryByText("non-live data")).not.toBeInTheDocument();
  vi.mocked(api.get).mockResolvedValueOnce({ data: { history, degraded: { reason: "provider_error", source: "fallback" } } });
  fireEvent.click(screen.getByRole("button", { name: "Refresh bond view" })); await screen.findByText("Non-live fallback bond records are withheld."); expect(screen.queryByRole("table")).not.toBeInTheDocument();
});
it("qualifies stale cache without fabricating source time", async () => {
  vi.mocked(api.get).mockResolvedValueOnce({ data: { bonds: [bond], degraded: { reason: "provider_error", source: "stale_cache" } } });
  mount(); await screen.findByRole("table"); expect(screen.getByText(/Stale cached bond/)).toBeVisible();
  expect(screen.queryByText(/checked at/i)).not.toBeInTheDocument();
});
it("rejects malformed envelopes, rows and availability markers", async () => {
  vi.mocked(api.get).mockResolvedValueOnce({ data: { bonds: null } }); mount(); await screen.findByRole("alert");
  for (const data of [{ bonds: [null] }, { bonds: [bond], degraded: { reason: {} } }]) {
    vi.mocked(api.get).mockResolvedValueOnce({ data }); fireEvent.click(screen.getByRole("button", { name: "Refresh bond view" }));
    await waitFor(() => expect(screen.getByRole("button", { name: "Refresh bond view" })).toBeEnabled()); expect(screen.queryByRole("table")).not.toBeInTheDocument();
  }
});
it("does not plot invalid/duplicate dates or turn string numeric fields into numbers", async () => {
  vi.mocked(api.get).mockResolvedValueOnce({ data: { bonds: [{ ...bond, coupon: "0" }] } }); mount();
  expect(within(await screen.findByRole("table")).getAllByText("Not supplied")).toHaveLength(2);
  vi.mocked(api.get).mockResolvedValueOnce({ data: { history: [{ ...history[0], date: "2026-02-31" }, history[1]] } });
  fireEvent.click(screen.getByRole("button", { name: "Credit Spreads", exact: true })); await screen.findByText(/Latest observation unavailable/);
  expect(screen.queryByRole("button", { name: "Show spread plot" })).not.toBeInTheDocument(); expect(await screen.findByRole("table")).toHaveTextContent("2026-02-31");
  vi.mocked(api.get).mockResolvedValueOnce({ data: { history: [history[0], history[0]] } }); fireEvent.click(screen.getByRole("button", { name: "Refresh bond view" }));
  await waitFor(() => expect(screen.getByRole("button", { name: "Refresh bond view" })).toBeEnabled()); expect(screen.queryByRole("button", { name: "Show spread plot" })).not.toBeInTheDocument();
});
it("binds late responses to their original scope and preserves unapplied filters", async () => {
  let release!: (value: any) => void; vi.mocked(api.get).mockImplementationOnce(() => new Promise(resolve => { release = resolve; })); mount();
  expect(screen.getByRole("button", { name: "Refreshing bond view…" })).toBeDisabled();
  fireEvent.change(screen.getByLabelText("Rating filter"), { target: { value: "AA" } });
  fireEvent.click(screen.getByRole("button", { name: "Rating Migrations" })); await screen.findByRole("table");
  release({ data: { bonds: [{ ...bond, issuer: "LATE_ISSUER" }] } }); await waitFor(() => expect(screen.queryByText("LATE_ISSUER")).not.toBeInTheDocument());
  fireEvent.click(screen.getByRole("button", { name: "Bond Screener", exact: true })); expect(screen.getByLabelText("Rating filter")).toHaveValue("AA"); expect(screen.getByText(/Rating: all/)).toBeVisible();
});
