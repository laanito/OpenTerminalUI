import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, test, vi } from "vitest";
import { OAuthConsentPage } from "../pages/OAuthConsentPage";
const api = vi.hoisted(() => ({ reviewConnection: vi.fn(), decideConnection: vi.fn() }));
vi.mock("../api/oauth", () => api);
vi.mock("../contexts/AuthContext", () => ({ useAuth: () => ({ user: { id: "owner", email: "owner@example.test" } }) }));
const id = "11111111-1111-4111-8111-111111111111";
const view = { client_name: "Hermes", scopes: ["connection:read"], available_scopes: ["connection:read", "market:read"], csrf_token: "review-csrf", expires_at: 1999999999, redirect_uri: "http://localhost:49199/callback" };
function page() { render(<MemoryRouter initialEntries={[`/oauth/consent?request=${id}`]}><OAuthConsentPage /></MemoryRouter>); }
beforeEach(() => { vi.clearAllMocks(); api.reviewConnection.mockResolvedValue(view); api.decideConnection.mockRejectedValue(new Error("unconfirmed")); });

test("zero-opening base settings need separate account consent without granting metadata or unit repair", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes:["connection:read","portfolio:read","portfolio:base:write","portfolio:accounts:write","portfolio:currency:write"],portfolio_options:[{id,name:"Core"}] });
  page();const base=await screen.findByRole("checkbox",{name:/Allow Portfolio base-currency settings/});
  expect(base).toBeDisabled();
  const accounts=screen.getByRole("checkbox",{name:/Allow Portfolio account reading/});
  fireEvent.click(accounts);fireEvent.click(base);
  expect(screen.getByRole("checkbox",{name:/Allow Portfolio account editing/})).not.toBeChecked();
  expect(screen.getByRole("checkbox",{name:/Allow Portfolio currency repair/})).not.toBeChecked();
  expect(screen.getByRole("list",{name:"Requested permissions"})).toHaveTextContent("finite zero");
  fireEvent.click(accounts);expect(base).not.toBeChecked();expect(base).toBeDisabled();
  fireEvent.click(accounts);fireEvent.click(screen.getByRole("checkbox",{name:/^Core/}));fireEvent.click(base);
  fireEvent.click(screen.getByRole("button",{name:"Approve connection"}));
  await waitFor(()=>expect(api.decideConnection).toHaveBeenCalledWith(id,"review-csrf","Hermes","approve",["connection:read","portfolio:read","portfolio:base:write"],{portfolio_ids:[id],all_portfolios:false}));
});

test("public market access requires an explicit owner selection", async () => {
  page(); const box = await screen.findByRole("checkbox", { name: /Allow public market research/ });
  expect(box).not.toBeChecked(); fireEvent.click(box);
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("Search the public instrument catalogue");
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "market:read"]));
  expect(await screen.findByRole("alert")).toHaveTextContent("Approval was not confirmed");
  expect(screen.queryByRole("button", { name: "Approve connection" })).not.toBeInTheDocument();
});

test("owner can reduce requested market permission to connection only", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, scopes: ["connection:read", "market:read"] });
  page(); const box = await screen.findByRole("checkbox", { name: /Allow public market research/ });
  expect(box).toBeChecked(); fireEvent.click(box); fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read"]));
});

test("unknown permissions cannot be approved but can be denied", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:write"] });
  page(); expect(await screen.findByRole("alert")).toHaveTextContent("cannot describe all requested permissions");
  expect(screen.getByRole("button", { name: "Approve connection" })).toBeDisabled();
  fireEvent.click(screen.getByRole("button", { name: "Deny connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "deny", ["connection:read"]));
});

test("history permission is independently optional and does not imply quotes", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "market:read", "market:history"] });
  page(); const history = await screen.findByRole("checkbox", { name: /Allow public price history/ });
  expect(history).not.toBeChecked(); fireEvent.click(history);
  expect(screen.getByRole("checkbox", { name: /Allow public market research/ })).not.toBeChecked();
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "market:history"]));
});

test("technical permission independently describes source history and no AI synthesis", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "market:history", "market:technical"] });
  page(); const technical = await screen.findByRole("checkbox", { name: /Allow technical observations/ });
  expect(technical).not.toBeChecked(); fireEvent.click(technical);
  expect(screen.getByRole("checkbox", { name: /Allow public price history/ })).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("No AI synthesis or trading actions");
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "market:technical"]));
});

test("private note search needs explicit consent and describes excluded domains", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "research:notes"] });
  page(); const box = await screen.findByRole("checkbox", { name: /Allow private note research/ });
  expect(box).not.toBeChecked(); expect(screen.getByText(/Private Notes search is not enabled/)).toBeVisible();
  fireEvent.click(box);
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("configured query embeddings");
  expect(screen.getByText(/Journal reading is not enabled/)).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "research:notes"]));
});

test("Journal read consent is independent from private Notes and includes narratives", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "research:notes", "journal:read"] });
  page(); const box = await screen.findByRole("checkbox", { name: /Allow Journal reading/ });
  expect(box).not.toBeChecked(); fireEvent.click(box);
  expect(screen.getByRole("checkbox", { name: /Allow private note research/ })).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("recorded trade details and narratives");
  expect(screen.getByText(/Private Notes search is not enabled/)).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "journal:read"]));
});


test("Note ingestion is an independent write permission with clear exclusions", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "research:notes", "notes:write"] });
  page(); const box = await screen.findByRole("checkbox", { name: /Allow Note ingestion/ });
  expect(box).not.toBeChecked(); fireEvent.click(box);
  expect(screen.getByRole("checkbox", { name: /Allow private note research/ })).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("No deletion");
  expect(screen.getByText(/This connection can create or replace/)).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "notes:write"]));
});


test.each([
  ["journal:write", /Allow Journal editing/],
  ["journal:delete", /Allow Journal deletion/],
] as const)("%s requires reading and does not imply the other authority", async (scope, label) => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "journal:read", "journal:write", "journal:delete"] });
  page(); const action = await screen.findByRole("checkbox", { name: label });
  expect(action).toBeDisabled();
  fireEvent.click(screen.getByRole("checkbox", { name: /Allow Journal reading/ }));
  expect(action).not.toBeDisabled(); fireEvent.click(action);
  expect(screen.getByRole("checkbox", { name: scope === "journal:write" ? /Allow Journal deletion/ : /Allow Journal editing/ })).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("Requires Journal reading");
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "journal:read", scope]));
});

test("removing Journal reading also removes selected edit and delete authority", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, scopes: ["connection:read", "journal:read", "journal:write", "journal:delete"], available_scopes: ["connection:read", "journal:read", "journal:write", "journal:delete"] });
  page(); fireEvent.click(await screen.findByRole("checkbox", { name: /Allow Journal reading/ }));
  for (const label of [/Allow Journal editing/, /Allow Journal deletion/]) {
    expect(screen.getByRole("checkbox", { name: label })).not.toBeChecked();
    expect(screen.getByRole("checkbox", { name: label })).toBeDisabled();
  }
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read"]));
});

const portfolioOptions = [{ id, name: "Core" }, { id: "22222222-2222-4222-8222-222222222222", name: "Europe" }];
test("Portfolio reading needs an explicit account selection without implying other private scopes", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "journal:read"], portfolio_options: portfolioOptions });
  page(); const box = await screen.findByRole("checkbox", { name: /Allow Portfolio account reading/ });
  expect(box).not.toBeChecked(); fireEvent.click(box);
  expect(screen.getByRole("radio", { name: "Only selected portfolios" })).toBeChecked();
  expect(screen.getByRole("radio", { name: "All current and future owned portfolios" })).not.toBeChecked();
  expect(screen.getByRole("button", { name: "Approve connection" })).toBeDisabled();
  fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ }));
  expect(screen.getByRole("checkbox", { name: /Allow Journal reading/ })).not.toBeChecked();
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read"], { portfolio_ids: [id], all_portfolios: false }));
});

test("all-owned Portfolio consent is explicit, includes future accounts, and sends no conflicting IDs", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, scopes: ["connection:read", "portfolio:read"], available_scopes: ["connection:read", "portfolio:read"], portfolio_options: portfolioOptions, portfolio_has_more: true });
  page(); expect(await screen.findByRole("button", { name: "Approve connection" })).toBeDisabled();
  fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ }));
  fireEvent.click(screen.getByRole("radio", { name: "All current and future owned portfolios" }));
  expect(screen.getByText(/The first 100 accounts/)).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read"], { portfolio_ids: [], all_portfolios: true }));
});

test("removing and readding Portfolio reading resets account authority; denial needs no account", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, scopes: ["connection:read", "portfolio:read"], available_scopes: ["connection:read", "portfolio:read"], portfolio_options: portfolioOptions });
  page(); fireEvent.click(await screen.findByRole("radio", { name: "All current and future owned portfolios" }));
  const box = screen.getByRole("checkbox", { name: /Allow Portfolio account reading/ });
  fireEvent.click(box); fireEvent.click(box);
  expect(screen.getByRole("radio", { name: "Only selected portfolios" })).toBeChecked();
  expect(screen.getByRole("button", { name: "Approve connection" })).toBeDisabled();
  fireEvent.click(screen.getByRole("button", { name: "Deny connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "deny", ["connection:read", "portfolio:read"]));
});

test("holdings reading needs separate consent and is cleared with account reading", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:holdings"], portfolio_options: portfolioOptions });
  page(); const holdings = await screen.findByRole("checkbox", { name: /Allow Portfolio holdings reading/ });
  expect(holdings).not.toBeChecked(); expect(holdings).toBeDisabled();
  const accounts = screen.getByRole("checkbox", { name: /Allow Portfolio account reading/ });
  fireEvent.click(accounts); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ }));
  expect(holdings).not.toBeChecked(); fireEvent.click(holdings);
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("not verified ledger cost");
  fireEvent.click(accounts); expect(holdings).not.toBeChecked(); expect(holdings).toBeDisabled();
  fireEvent.click(accounts); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(holdings);
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:holdings"], { portfolio_ids: [id], all_portfolios: false }));
});

test("ledger reading is independent of holdings and both depend on account reading", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:holdings", "portfolio:ledger"], portfolio_options: portfolioOptions });
  page(); const ledger = await screen.findByRole("checkbox", { name: /Allow Portfolio ledger reading/ });
  const holdings = screen.getByRole("checkbox", { name: /Allow Portfolio holdings reading/ });
  const accounts = screen.getByRole("checkbox", { name: /Allow Portfolio account reading/ });
  expect(ledger).toBeDisabled(); expect(holdings).toBeDisabled();
  fireEvent.click(accounts); fireEvent.click(ledger); fireEvent.click(holdings);
  fireEvent.click(accounts);
  for (const child of [ledger, holdings]) { expect(child).not.toBeChecked(); expect(child).toBeDisabled(); }
  fireEvent.click(accounts); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(ledger);
  expect(holdings).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("cash amount or opening cost");
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:ledger"], { portfolio_ids: [id], all_portfolios: false }));
});

test("reporting is independent of raw holdings/ledger and cleared with account authority", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:holdings", "portfolio:ledger", "portfolio:report"], portfolio_options: portfolioOptions });
  page(); const report = await screen.findByRole("checkbox", { name: /Allow Portfolio reporting/ });
  const accounts = screen.getByRole("checkbox", { name: /Allow Portfolio account reading/ });
  expect(report).toBeDisabled(); fireEvent.click(accounts); fireEvent.click(report);
  expect(screen.getByRole("checkbox", { name: /Allow Portfolio holdings reading/ })).not.toBeChecked();
  expect(screen.getByRole("checkbox", { name: /Allow Portfolio ledger reading/ })).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("May fetch market snapshots and FX");
  fireEvent.click(accounts); expect(report).not.toBeChecked(); expect(report).toBeDisabled();
  fireEvent.click(accounts); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(report);
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:report"], { portfolio_ids: [id], all_portfolios: false }));
});

test("account editing requires separate parent consent and discloses zero-cash/all-owned creation", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:report", "portfolio:accounts:write"], portfolio_options: portfolioOptions });
  page(); const edit = await screen.findByRole("checkbox", { name: /Allow Portfolio account editing/ });
  const accounts = screen.getByRole("checkbox", { name: /Allow Portfolio account reading/ });
  expect(edit).toBeDisabled(); fireEvent.click(accounts); fireEvent.click(edit);
  expect(screen.getByRole("checkbox", { name: /Allow Portfolio reporting/ })).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("No funding, currency edits, trades or deletion");
  expect(screen.getByText(/Creation requires all-owned consent; other approved actions remain limited to your account selection/)).toBeVisible();
  fireEvent.click(accounts); expect(edit).not.toBeChecked(); expect(edit).toBeDisabled();
  fireEvent.click(accounts); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(edit);
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:accounts:write"], { portfolio_ids: [id], all_portfolios: false }));
});

test("deletion is separately destructive, independent of editing, and cleared with account reading", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:accounts:write", "portfolio:accounts:delete"], portfolio_options: portfolioOptions });
  page(); const remove = await screen.findByRole("checkbox", { name: /Allow Portfolio account deletion/ });
  const accounts = screen.getByRole("checkbox", { name: /Allow Portfolio account reading/ });
  expect(remove).toBeDisabled(); fireEvent.click(accounts); fireEvent.click(remove);
  expect(screen.getByRole("checkbox", { name: /Allow Portfolio account editing/ })).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("Financial records can be removed");
  expect(screen.getByText(/Destructive account deletion is enabled/)).toBeVisible();
  fireEvent.click(accounts); expect(remove).not.toBeChecked(); expect(remove).toBeDisabled();
  fireEvent.click(accounts); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(remove);
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:accounts:delete"], { portfolio_ids: [id], all_portfolios: false }));
});

test("operation recording is independently financial and requires account reading", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:accounts:write", "portfolio:accounts:delete", "portfolio:operations:write"], portfolio_options: portfolioOptions });
  page(); const operations = await screen.findByRole("checkbox", { name: /Allow Portfolio operation recording/ });
  const accounts = screen.getByRole("checkbox", { name: /Allow Portfolio account reading/ });
  expect(operations).toBeDisabled(); fireEvent.click(accounts); fireEvent.click(operations);
  expect(screen.getByRole("checkbox", { name: /Allow Portfolio account editing/ })).not.toBeChecked();
  expect(screen.getByRole("checkbox", { name: /Allow Portfolio account deletion/ })).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("no broker execution, verified buying power");
  fireEvent.click(accounts); expect(operations).not.toBeChecked(); expect(operations).toBeDisabled();
  fireEvent.click(accounts); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(operations);
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:operations:write"], { portfolio_ids: [id], all_portfolios: false }));
});


test("opening evidence reading has separate consent and clears with account reading", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:ledger", "portfolio:evidence"], portfolio_options: portfolioOptions });
  page(); const evidence = await screen.findByRole("checkbox", { name: /Allow Portfolio opening-evidence reading/ });
  const accounts = screen.getByRole("checkbox", { name: /Allow Portfolio account reading/ });
  expect(evidence).toBeDisabled(); fireEvent.click(accounts); fireEvent.click(evidence);
  expect(screen.getByRole("checkbox", { name: /Allow Portfolio ledger reading/ })).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("provenance");
  fireEvent.click(accounts); expect(evidence).not.toBeChecked(); expect(evidence).toBeDisabled();
  fireEvent.click(accounts); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(evidence);
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:evidence"], { portfolio_ids: [id], all_portfolios: false }));
});


test("opening repairs require evidence reading and clear through both parent dependencies", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:evidence", "portfolio:evidence:write"], portfolio_options: portfolioOptions });
  page(); const write = await screen.findByRole("checkbox", { name: /Allow Portfolio opening-evidence repair/ });
  const read = screen.getByRole("checkbox", { name: /Allow Portfolio opening-evidence reading/ });
  const account = screen.getByRole("checkbox", { name: /Allow Portfolio account reading/ });
  expect(write).toBeDisabled(); fireEvent.click(account); expect(write).toBeDisabled();
  fireEvent.click(read); fireEvent.click(write); expect(write).toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("reported P&L");
  fireEvent.click(read); expect(write).not.toBeChecked(); expect(write).toBeDisabled();
  fireEvent.click(read); fireEvent.click(write); fireEvent.click(account);
  expect(read).not.toBeChecked(); expect(write).not.toBeChecked();
  fireEvent.click(account); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(read); fireEvent.click(write);
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:evidence", "portfolio:evidence:write"], { portfolio_ids: [id], all_portfolios: false }));
});


test("currency repair is separate financial consent and clears with account reading", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:currency:write", "portfolio:evidence", "portfolio:evidence:write"], portfolio_options: portfolioOptions });
  page(); const write = await screen.findByRole("checkbox", { name: /Allow Portfolio currency repair/ });
  const account = screen.getByRole("checkbox", { name: /Allow Portfolio account reading/ });
  expect(write).toBeDisabled(); fireEvent.click(account); fireEvent.click(write);
  expect(screen.getByRole("checkbox", { name: /Allow Portfolio opening-evidence reading/ })).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("no FX conversion");
  fireEvent.click(account); expect(write).not.toBeChecked(); expect(write).toBeDisabled();
  fireEvent.click(account); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(write);
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:currency:write"], { portfolio_ids: [id], all_portfolios: false }));
});

test("keeps opening-cash evidence reading separate and dependent on account consent", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:cash:evidence"], portfolio_options: portfolioOptions });
  page();
  const read = await screen.findByRole("checkbox", { name: /^Allow opening-cash evidence reading/ });
  expect(read).toBeDisabled();
  const account = screen.getByRole("checkbox", { name: /^Allow Portfolio account reading/ });
  fireEvent.click(account); fireEvent.click(read);
  expect(read).toBeChecked();
  fireEvent.click(account); expect(read).not.toBeChecked(); expect(read).toBeDisabled();
  fireEvent.click(account); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(read);
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:cash:evidence"], { portfolio_ids: [id], all_portfolios: false }));
});

test("opening-cash recovery is separate financial consent and clears through both parents", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:cash:evidence", "portfolio:cash:evidence:write"], portfolio_options: [{ id, name: "Core" }] });
  page();
  const write = await screen.findByRole("checkbox", { name: /^Allow opening-cash evidence recovery/ });
  const read = screen.getByRole("checkbox", { name: /^Allow opening-cash evidence reading/ });
  const account = screen.getByRole("checkbox", { name: /^Allow Portfolio account reading/ });
  expect(write).toBeDisabled(); fireEvent.click(account); expect(write).toBeDisabled();
  fireEvent.click(read); expect(write).not.toBeChecked(); fireEvent.click(write);
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("Changes valuation/history interpretation");
  fireEvent.click(read); expect(write).not.toBeChecked(); expect(write).toBeDisabled();
  fireEvent.click(read); fireEvent.click(write); fireEvent.click(account);
  expect(read).not.toBeChecked(); expect(write).not.toBeChecked();
  fireEvent.click(account); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(read); fireEvent.click(write);
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:cash:evidence", "portfolio:cash:evidence:write"], { portfolio_ids: [id], all_portfolios: false }));
});


test("funded base permission is independent and clears with account reading", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:base:funded:write", "portfolio:base:write", "portfolio:cash:evidence"], portfolio_options: portfolioOptions });
  page(); const write = await screen.findByRole("checkbox", { name: /^Allow funded Portfolio base settings/ });
  const account = screen.getByRole("checkbox", { name: /^Allow Portfolio account reading/ });
  expect(write).toBeDisabled(); fireEvent.click(account); fireEvent.click(write);
  expect(screen.getByRole("checkbox", { name: /^Allow Portfolio base-currency settings/ })).not.toBeChecked();
  expect(screen.getByRole("checkbox", { name: /^Allow opening-cash evidence reading/ })).not.toBeChecked();
  fireEvent.click(account); expect(write).not.toBeChecked(); expect(write).toBeDisabled();
  fireEvent.click(account); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ })); fireEvent.click(write);
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:base:funded:write"], { portfolio_ids: [id], all_portfolios: false }));
});

test("positive-opening creation is separate, financial and clears with account reading", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:accounts:funded:create", "portfolio:accounts:write", "portfolio:base:funded:write"], portfolio_options: portfolioOptions });
  page(); const create = await screen.findByRole("checkbox", { name: /^Allow positive-opening Portfolio creation/ });
  const account = screen.getByRole("checkbox", { name: /^Allow Portfolio account reading/ });
  expect(create).toBeDisabled(); fireEvent.click(account); fireEvent.click(create);
  expect(screen.getByRole("checkbox", { name: /^Allow Portfolio account editing/ })).not.toBeChecked();
  expect(screen.getByRole("checkbox", { name: /^Allow funded Portfolio base settings/ })).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("all-owned consent");
  fireEvent.click(account); expect(create).not.toBeChecked(); expect(create).toBeDisabled();
  fireEvent.click(account); fireEvent.click(create);
  fireEvent.click(screen.getByRole("radio", { name: "All current and future owned portfolios" }));
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:accounts:funded:create"], { portfolio_ids: [], all_portfolios: true }));
});

test("correction needs ledger consent, clears with either read parent and does not grant recording", async () => {
  api.reviewConnection.mockResolvedValue({ ...view, available_scopes: ["connection:read", "portfolio:read", "portfolio:ledger", "portfolio:operations:correct", "portfolio:operations:write"], portfolio_options: portfolioOptions });
  page(); const correct = await screen.findByRole("checkbox", { name: /^Allow Portfolio recorded-operation correction/ });
  const account = screen.getByRole("checkbox", { name: /^Allow Portfolio account reading/ });
  const ledger = screen.getByRole("checkbox", { name: /^Allow Portfolio ledger reading/ });
  const record = screen.getByRole("checkbox", { name: /^Allow Portfolio operation recording/ });
  expect(correct).toBeDisabled(); fireEvent.click(account); expect(correct).toBeDisabled();
  fireEvent.click(ledger); fireEvent.click(correct); expect(record).not.toBeChecked();
  expect(screen.getByRole("list", { name: "Requested permissions" })).toHaveTextContent("amendment additionally requires operation recording");
  fireEvent.click(ledger); expect(correct).not.toBeChecked(); expect(correct).toBeDisabled();
  fireEvent.click(ledger); fireEvent.click(correct); fireEvent.click(account);
  expect(correct).not.toBeChecked(); expect(ledger).not.toBeChecked();
  fireEvent.click(account); fireEvent.click(ledger); fireEvent.click(correct); fireEvent.click(screen.getByRole("checkbox", { name: /^Core/ }));
  fireEvent.click(screen.getByRole("button", { name: "Approve connection" }));
  await waitFor(() => expect(api.decideConnection).toHaveBeenCalledWith(id, "review-csrf", "Hermes", "approve", ["connection:read", "portfolio:read", "portfolio:ledger", "portfolio:operations:correct"], { portfolio_ids: [id], all_portfolios: false }));
});
