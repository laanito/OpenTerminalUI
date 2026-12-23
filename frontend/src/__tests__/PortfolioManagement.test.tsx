import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { PortfolioCreateDialog } from "../components/portfolio/PortfolioCreateDialog";
import { PortfolioSettingsDialog } from "../components/portfolio/PortfolioSettingsDialog";
import { PortfolioCurrencyRepair } from "../components/portfolio/PortfolioCurrencyRepair";
const api = vi.hoisted(() => ({ create: vi.fn(), update: vi.fn(), remove: vi.fn(), holdings: vi.fn(), add: vi.fn(), holdingCurrency: vi.fn(), transactionCurrency: vi.fn() }));
vi.mock("../api/client", () => ({ createPortfolio: api.create, updatePortfolioById: api.update, deletePortfolioById: api.remove, fetchPortfolioHoldings: api.holdings, addPortfolioHolding: api.add, updatePortfolioHoldingCurrency: api.holdingCurrency, updatePortfolioTransactionCurrencies: api.transactionCurrency }));
vi.mock("../components/common/ExportButton", () => ({ ExportButton: () => <button>Export holdings</button> }));
beforeEach(() => { vi.resetAllMocks(); api.holdings.mockResolvedValue([]); api.create.mockResolvedValue({ id: "new", name: "Macro" }); });

it("creates an account with zero cash and a separate mandate through the header dialog", async () => {
  const created = vi.fn(), close = vi.fn();
  render(<PortfolioCreateDialog onCreated={created} onClose={close} />);
  expect(screen.getByLabelText("Starting cash")).toHaveValue(0);
  fireEvent.change(screen.getByLabelText("Portfolio name"), { target: { value: " Macro " } });
  fireEvent.change(screen.getByLabelText("Portfolio thesis"), { target: { value: " Diversify inflation regimes. " } });
  fireEvent.submit(screen.getByRole("button", { name: "Create portfolio", exact: true }).closest("form")!);
  await waitFor(() => expect(api.create).toHaveBeenCalledWith(expect.objectContaining({ name: "Macro", description: "Diversify inflation regimes.", starting_cash: 0 })));
  expect(created).toHaveBeenCalledWith("Macro"); expect(close).toHaveBeenCalled();
});

it("keeps creation fields when a save is not confirmed", async () => {
  api.create.mockRejectedValue(new Error("network"));
  render(<PortfolioCreateDialog onCreated={vi.fn()} onClose={vi.fn()} />);
  fireEvent.change(screen.getByLabelText("Portfolio name"), { target: { value: "Draft" } });
  fireEvent.submit(screen.getByRole("button", { name: "Create portfolio", exact: true }).closest("form")!);
  await screen.findByRole("alert"); expect(screen.getByLabelText("Portfolio name")).toHaveValue("Draft");
});

it("edits the captured account mandate without changing viewing scope or making a transaction", async () => {
  const changed = vi.fn();
  render(<PortfolioSettingsDialog portfolio={{ id: "p2", name: "Europe", currency: "EUR", description: "Existing thesis", benchmark_symbol: "MSCIWI" }} onClose={vi.fn()} onChanged={changed} onDeleted={vi.fn()} />);
  expect(screen.getByLabelText("Portfolio thesis")).toHaveValue("Existing thesis");
  fireEvent.change(screen.getByLabelText("Portfolio thesis"), { target: { value: " Updated mandate. " } });
  fireEvent.submit(screen.getByRole("button", { name: "Save portfolio settings" }).closest("form")!);
  await waitFor(() => expect(api.update).toHaveBeenCalledWith("p2", { name: "Europe", description: "Updated mandate.", benchmark_symbol: "MSCIWI", currency: "EUR" }));
  expect(changed).toHaveBeenCalled(); expect(api.add).not.toHaveBeenCalled();
});

it("repairs a lot denomination in its owning account", async () => {
  render(<PortfolioCurrencyRepair target={{ kind: "holding", portfolioId: "p2", portfolioName: "Europe", id: "h2", symbol: "SAP.DE" }} onClose={vi.fn()} onSaved={vi.fn()} />);
  fireEvent.change(screen.getByLabelText("Cost currency"), { target: { value: "EUR" } });
  fireEvent.submit(screen.getByRole("button", { name: "Save currency" }).closest("form")!);
  await waitFor(() => expect(api.holdingCurrency).toHaveBeenCalledWith("p2", "h2", "EUR"));
});

it("repairs amount and fee currencies independently in a movement’s owning account", async () => {
  render(<PortfolioCurrencyRepair target={{ kind: "transaction", portfolioId: "p2", portfolioName: "Europe", id: "tx", symbol: "SAP.DE", currency: null, fees: 2, fees_currency: null }} onClose={vi.fn()} onSaved={vi.fn()} />);
  const dialog = within(screen.getByRole("dialog"));
  fireEvent.change(dialog.getByLabelText("Amount currency"), { target: { value: "EUR" } });
  fireEvent.change(dialog.getByLabelText("Fee currency"), { target: { value: "GBP" } });
  fireEvent.submit(dialog.getByRole("button", { name: "Save currency" }).closest("form")!);
  await waitFor(() => expect(api.transactionCurrency).toHaveBeenCalledWith("p2", "tx", { currency: "EUR", fees_currency: "GBP" }));
});

it("shows a persisted custom benchmark without replacing it with the first suggested benchmark", async () => {
  render(<PortfolioSettingsDialog portfolio={{ id: "p1", name: "Core", currency: "USD", benchmark_symbol: "SPY" }} onClose={vi.fn()} onChanged={vi.fn()} onDeleted={vi.fn()} />);
  expect(screen.getByLabelText("Benchmark")).toHaveValue("SPY");
});

it("keeps the opened settings revision and draft after a conflicting save despite a background refresh", async () => {
  api.update.mockRejectedValue({ response: { status: 409 } });
  const changed = vi.fn(), close = vi.fn(), deleted = vi.fn();
  const account = { id: "p1", name: "Core", currency: "USD", benchmark_symbol: "SPY", revision: 3 };
  const view = render(<PortfolioSettingsDialog portfolio={account} onClose={close} onChanged={changed} onDeleted={deleted} />);
  fireEvent.change(screen.getByLabelText("Portfolio thesis"), { target: { value: "My draft" } });
  view.rerender(<PortfolioSettingsDialog portfolio={{ ...account, revision: 4, description: "Another writer" }} onClose={close} onChanged={changed} onDeleted={deleted} />);
  fireEvent.submit(screen.getByRole("button", { name: "Save portfolio settings" }).closest("form")!);
  await expect(screen.findByRole("alert")).resolves.toHaveTextContent("Portfolio settings changed");
  expect(api.update).toHaveBeenCalledWith("p1", expect.objectContaining({ expected_revision: 3, description: "My draft" }));
  expect(screen.getByLabelText("Portfolio thesis")).toHaveValue("My draft");
  expect(changed).not.toHaveBeenCalled(); expect(close).not.toHaveBeenCalled();
});

it("uses the captured account-settings revision for deletion and keeps a failed deletion open", async () => {
  api.remove.mockRejectedValue({ response: { status: 409 } });
  const close = vi.fn(), deleted = vi.fn();
  render(<PortfolioSettingsDialog portfolio={{ id: "p1", name: "Core", revision: 3 }} onClose={close} onChanged={vi.fn()} onDeleted={deleted} />);
  fireEvent.click(screen.getByText("Delete portfolio", { selector: "summary" }));
  fireEvent.click(screen.getByLabelText("Confirm deletion of Core"));
  fireEvent.click(screen.getByRole("button", { name: "Delete Core", exact: true }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Refresh the list");
  expect(api.remove).toHaveBeenCalledWith("p1", 3);
  expect(deleted).not.toHaveBeenCalled(); expect(close).not.toHaveBeenCalled();
});

it("explains opening-cash denomination conflicts, retains the draft and allows restoring the original base", async () => {
  api.update.mockRejectedValueOnce({ response: { status: 409, data: { detail: "Portfolio base currency cannot change while recorded opening cash is nonzero or invalid." } } }).mockResolvedValueOnce({ status: "updated" });
  const changed=vi.fn(),close=vi.fn();
  render(<PortfolioSettingsDialog portfolio={{ id:"p1",name:"Funded",currency:"USD",starting_cash:100,revision:3 }} onClose={close} onChanged={changed} onDeleted={vi.fn()} />);
  fireEvent.change(screen.getByLabelText("Portfolio thesis"),{target:{value:"Retained mandate draft"}});
  fireEvent.change(screen.getByLabelText("Accounting base currency"),{target:{value:"EUR"}});
  fireEvent.click(screen.getByRole("button",{name:"Save portfolio settings"}));
  expect(await screen.findByRole("alert")).toHaveTextContent("Restore the saved accounting base");
  expect(screen.getByRole("alert")).not.toHaveTextContent("settings changed");
  expect(screen.getByLabelText("Portfolio thesis")).toHaveValue("Retained mandate draft");
  expect(screen.getByLabelText("Accounting base currency")).toHaveValue("EUR");
  expect(changed).not.toHaveBeenCalled();expect(close).not.toHaveBeenCalled();expect(api.update).toHaveBeenCalledTimes(1);
  fireEvent.change(screen.getByLabelText("Accounting base currency"),{target:{value:"USD"}});
  fireEvent.click(screen.getByRole("button",{name:"Save portfolio settings"}));
  await waitFor(()=>expect(changed).toHaveBeenCalledTimes(1));
  expect(api.update).toHaveBeenLastCalledWith("p1",expect.objectContaining({currency:"USD",description:"Retained mandate draft",expected_revision:3}));
});

it("labels native opening cash independently of saved and draft accounting base", async () => {
  render(<PortfolioSettingsDialog portfolio={{ id:"p1",name:"Captured",currency:"EUR",starting_cash:100,revision:3,
    opening_cash_origin:{origin_status:"recorded",currency:"USD",boundary_date:"2026-01-01",evidence_revision:null,evidence_recorded_at:null,origin_issue:null} }} onClose={vi.fn()} onChanged={vi.fn()} onDeleted={vi.fn()} />);
  const opening=screen.getByRole("region",{name:"Recorded opening cash"});
  expect(opening).toHaveTextContent("100 USD");
  expect(opening).toHaveTextContent("Recorded at creation");
  fireEvent.change(screen.getByLabelText("Accounting base currency"),{target:{value:"GBP"}});
  expect(opening).toHaveTextContent("100 USD");
  expect(opening).not.toHaveTextContent("100 EUR"); expect(opening).not.toHaveTextContent("100 GBP");
  await waitFor(()=>expect(api.holdings).toHaveBeenCalled());
  expect(api.update).not.toHaveBeenCalled();
});

it.each(["legacy_assumed","zero","unavailable"] as const)("keeps %s original units unverified instead of borrowing current base", async (status) => {
  render(<PortfolioSettingsDialog portfolio={{ id:"p1",name:"Legacy",currency:"USD",starting_cash:status==="zero"?0:100,
    opening_cash_origin:{origin_status:status,currency:null,boundary_date:null,evidence_revision:null,evidence_recorded_at:null,origin_issue:null} }} onClose={vi.fn()} onChanged={vi.fn()} onDeleted={vi.fn()} />);
  const opening=screen.getByRole("region",{name:"Recorded opening cash"});
  expect(opening).not.toHaveTextContent("USD");
  expect(opening).toHaveTextContent(status==="zero"?"unit not recorded":status==="unavailable"?"unit unavailable":"unit unverified");
  await waitFor(()=>expect(api.holdings).toHaveBeenCalled());
});
