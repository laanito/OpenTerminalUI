import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { BondAnalyticsCalculator } from "../pages/fixed-income/BondAnalyticsCalculator";
import { OptionGreeksCalculator } from "../pages/fixed-income/OptionGreeksCalculator";
import { postBondAnalytics, postGreeks, postImpliedVol } from "../api/quantAnalytics";
vi.mock("../api/quantAnalytics", () => ({ postBondAnalytics: vi.fn(), postGreeks: vi.fn(), postImpliedVol: vi.fn() }));
const bond = { face_value: 1000, coupon_rate: .05, years_to_maturity: 10, frequency: 2, ytm: .06, price: 925.612625, macaulay_duration: 7.985, modified_duration: 7.752, convexity: 74.88, dv01: .0715, current_yield: .05 };
const greeks = { price: 10.450584, delta: .636831, gamma: .018762, vega: 37.524035, theta: -6.414028, rho: 53.232482, d1: .35, d2: .15 };
beforeEach(() => { vi.mocked(postBondAnalytics).mockReset().mockResolvedValue(bond); vi.mocked(postGreeks).mockReset().mockResolvedValue(greeks); vi.mocked(postImpliedVol).mockReset().mockResolvedValue({ implied_volatility: .273456 }); });
function fill(label: string, value: string) { fireEvent.change(screen.getByLabelText(label), { target: { value } }); }
it("preserves bond percent conversions and mutually exclusive solve inputs", async () => {
  render(<BondAnalyticsCalculator />); fireEvent.click(screen.getByRole("button", { name: "Calculate analytics" })); await screen.findByText("925.612625"); expect(postBondAnalytics).toHaveBeenCalledWith({ coupon_rate: .05, years_to_maturity: 10, frequency: 2, face_value: 1000, ytm: .06, price: null }); expect(screen.getByText("Coupon-rate proxy · %")).toBeInTheDocument(); fireEvent.change(screen.getByLabelText("Solve for"), { target: { value: "ytm" } }); fill("Market price · money units", "932.125"); fireEvent.click(screen.getByRole("button", { name: "Calculate analytics" })); await waitFor(() => expect(postBondAnalytics).toHaveBeenLastCalledWith(expect.objectContaining({ ytm: null, price: 932.125 })));
});
it("keeps completed bond output attached to captured inputs after draft edits", async () => {
  render(<BondAnalyticsCalculator />); fireEvent.click(screen.getByRole("button", { name: "Calculate analytics" })); await screen.findByText("925.612625"); fill("Annual coupon rate · %", "9"); fireEvent.click(screen.getByText("Submitted assumptions", { exact: true })); const results = screen.getByRole("region", { name: "Bond results" }); expect(within(results).getByText("Annual coupon rate · %").nextElementSibling).toHaveTextContent("5"); expect(postBondAnalytics).toHaveBeenCalledTimes(1);
});
it("rejects blank and invalid bond inputs without sending partial parse values", () => {
  render(<BondAnalyticsCalculator />); fill("Annual coupon rate · %", ""); fireEvent.click(screen.getByRole("button", { name: "Calculate analytics" })); expect(screen.getByRole("alert")).toBeInTheDocument(); expect(postBondAnalytics).not.toHaveBeenCalled(); fill("Annual coupon rate · %", "5"); fill("Yield to maturity · %", "-200"); fireEvent.click(screen.getByRole("button", { name: "Calculate analytics" })); expect(postBondAnalytics).not.toHaveBeenCalled();
});
it("ignores a pending calculation after changing bond solve mode", async () => {
  let finish!: (data: any) => void; vi.mocked(postBondAnalytics).mockImplementation(() => new Promise(resolve => { finish = resolve; })); render(<BondAnalyticsCalculator />); fireEvent.click(screen.getByRole("button", { name: "Calculate analytics" })); expect(screen.getByRole("button", { name: "Calculating bond…" })).toBeDisabled(); fireEvent.change(screen.getByLabelText("Solve for"), { target: { value: "ytm" } }); await act(async () => finish(bond)); expect(screen.queryByText("925.612625")).not.toBeInTheDocument();
});
it("clears failed output and suppresses provider diagnostics while retaining drafts", async () => {
  render(<BondAnalyticsCalculator />); fireEvent.click(screen.getByRole("button", { name: "Calculate analytics" })); await screen.findByText("925.612625"); vi.mocked(postBondAnalytics).mockRejectedValue(new Error("PRIVATE_PROVIDER_CONTEXT")); fireEvent.click(screen.getByRole("button", { name: "Calculate analytics" })); await screen.findByRole("alert"); expect(screen.queryByText("925.612625")).not.toBeInTheDocument(); expect(screen.queryByText("PRIVATE_PROVIDER_CONTEXT")).not.toBeInTheDocument(); expect(screen.getByLabelText("Years to maturity")).toHaveValue(10);
});
it("renders missing bond fields separately from supplied zero", async () => {
  vi.mocked(postBondAnalytics).mockResolvedValue({ price: 0 } as any); render(<BondAnalyticsCalculator />); fireEvent.click(screen.getByRole("button", { name: "Calculate analytics" })); await screen.findByText("Some output fields were not supplied; no zero values are inferred."); expect(screen.getByText("0", { exact: true })).toBeInTheDocument(); expect(screen.getAllByText("Not supplied")).toHaveLength(6);
});
it("preserves option request units and corrects the returned Greek scale labels", async () => {
  render(<OptionGreeksCalculator />); fireEvent.click(screen.getByRole("button", { name: "Calculate Greeks" })); await screen.findByText("10.450584"); expect(postGreeks).toHaveBeenCalledWith({ spot: 100, strike: 100, time_to_expiry: 1, rate: .05, dividend_yield: 0, volatility: .2, option_type: "call" }); expect(screen.getByText("Theta · per year")).toBeInTheDocument(); expect(screen.getByText("Vega · per 1.00 volatility")).toBeInTheDocument(); expect(screen.queryByText(/Theta.*Daily/)).not.toBeInTheDocument();
});
it("estimates IV independently and applies its result only through explicit review", async () => {
  render(<OptionGreeksCalculator />); fill("Market premium · price units", "12.125"); fireEvent.click(screen.getByRole("button", { name: "Estimate IV" })); await screen.findByText("27.3456"); expect(postImpliedVol).toHaveBeenCalledWith({ spot: 100, strike: 100, time_to_expiry: 1, rate: .05, dividend_yield: 0, option_type: "call", market_price: 12.125 }); expect(screen.getByLabelText("Volatility · %")).toHaveValue(20); expect(postGreeks).not.toHaveBeenCalled(); fireEvent.click(screen.getByRole("button", { name: "Use estimated IV" })); expect(screen.getByLabelText("Volatility · %")).toHaveValue(27.35); expect(postGreeks).not.toHaveBeenCalled();
});
it("prevents a captured IV from overwriting changed pricing context", async () => {
  let finish!: (value: any) => void; vi.mocked(postImpliedVol).mockImplementation(() => new Promise(resolve => { finish = resolve; })); render(<OptionGreeksCalculator />); fill("Market premium · price units", "12"); fireEvent.click(screen.getByRole("button", { name: "Estimate IV" })); fill("Spot price · price units", "125"); await act(async () => finish({ implied_volatility: .3 })); expect(screen.getByRole("button", { name: "Use estimated IV" })).toBeDisabled(); expect(screen.getByLabelText("Volatility · %")).toHaveValue(20);
});
it("separates Greek and IV failures without losing confirmed Greeks", async () => {
  render(<OptionGreeksCalculator />); fireEvent.click(screen.getByRole("button", { name: "Calculate Greeks" })); await screen.findByText("10.450584"); vi.mocked(postImpliedVol).mockRejectedValue(new Error("private")); fill("Market premium · price units", "12"); fireEvent.click(screen.getByRole("button", { name: "Estimate IV" })); await screen.findByRole("alert"); expect(screen.getByText("10.450584")).toBeInTheDocument();
});
it("invalidates late call results when put is selected and validates required prices", async () => {
  let finish!: (value: any) => void; vi.mocked(postGreeks).mockImplementation(() => new Promise(resolve => { finish = resolve; })); render(<OptionGreeksCalculator />); fireEvent.click(screen.getByRole("button", { name: "Calculate Greeks" })); fireEvent.change(screen.getByLabelText("Option type"), { target: { value: "put" } }); await act(async () => finish(greeks)); expect(screen.queryByText("10.450584")).not.toBeInTheDocument(); fill("Spot price · price units", "0"); fireEvent.click(screen.getByRole("button", { name: "Calculate Greeks" })); expect(screen.getByRole("alert")).toHaveTextContent("positive spot"); expect(postGreeks).toHaveBeenCalledTimes(1);
});
it("treats unusable responses and nonpositive IV as failed rather than fabricated results", async () => {
  vi.mocked(postImpliedVol).mockResolvedValue({ implied_volatility: 0 }); vi.mocked(postGreeks).mockResolvedValue({} as any); render(<OptionGreeksCalculator />); fireEvent.click(screen.getByRole("button", { name: "Calculate Greeks" })); await screen.findByRole("alert"); fill("Market premium · price units", "1"); fireEvent.click(screen.getByRole("button", { name: "Estimate IV" })); await waitFor(() => expect(screen.getAllByRole("alert")).toHaveLength(2)); expect(screen.queryByRole("button", { name: "Use estimated IV" })).not.toBeInTheDocument();
});
