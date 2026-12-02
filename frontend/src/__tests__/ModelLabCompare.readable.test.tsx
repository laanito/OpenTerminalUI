import { act, cleanup, fireEvent, render, screen, within, waitFor } from "@testing-library/react";
import { MemoryRouter, Link, useNavigate } from "react-router-dom";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ModelLabComparePage } from "../pages/ModelLabCompare";
import { compareModelRuns } from "../api/client";
import { comparisonIdA, comparisonIdB, modelCompareFixture } from "../../tests/fixtures/modelLabCompare";
vi.mock("../api/client", () => ({ compareModelRuns: vi.fn() }));
vi.mock("recharts", () => { const Stub = ({ children }: any) => <div>{children}</div>; return { ResponsiveContainer: Stub, LineChart: Stub, Line: () => null, CartesianGrid: () => null, XAxis: () => null, YAxis: () => null, Tooltip: () => null, ScatterChart: Stub, Scatter: () => null }; });
const ids = [comparisonIdA, comparisonIdB];
function Back() { const navigate = useNavigate(); return <button onClick={() => navigate(-1)}>Browser back</button>; }
function mount(initial = ids.join(",")) { render(<MemoryRouter initialEntries={[`/backtesting/model-lab/compare?runs=${encodeURIComponent(initial)}&keep=yes`]} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}><Link to="/backtesting/model-lab/compare?runs=next-a,next-b">Next comparison</Link><Back /><ModelLabComparePage /></MemoryRouter>); }
const submit = () => fireEvent.click(screen.getByRole("button", { name: "Compare", exact: true }));
const fill = (value: string) => fireEvent.change(screen.getByLabelText("Run IDs · comma-separated"), { target: { value } });
const open = (value: string) => fireEvent.click(screen.getAllByText(value, { selector: "summary", exact: true })[0]);
async function loaded() { mount(); submit(); return screen.findByRole("region", { name: "Metric Comparison" }); }
beforeEach(() => { vi.resetAllMocks(); vi.mocked(compareModelRuns).mockImplementation(async ids => modelCompareFixture(ids) as any); });
afterEach(() => { cleanup(); vi.restoreAllMocks(); });
it("restores a labelled bookmark draft without making an automatic comparison request", () => {
  mount(); expect(screen.getByLabelText("Run IDs · comma-separated")).toHaveValue(ids.join(",")); expect(screen.getByText(/Definitions and runs are shared/)).toBeVisible(); expect(compareModelRuns).not.toHaveBeenCalled(); expect(screen.getByRole("link", { name: "Back to Model Lab" })).toHaveAttribute("href", "/backtesting/model-lab");
});
it("validates two to six distinct IDs without silently discarding extras or draft text", () => {
  mount(); for (const value of ["", "only-one", "repeat,repeat", "1,2,3,4,5,6,7"]) { fill(value); submit(); expect(screen.getByRole("alert")).toHaveTextContent("two to six distinct"); expect(screen.getByLabelText("Run IDs · comma-separated")).toHaveValue(value); } expect(compareModelRuns).not.toHaveBeenCalled();
});
it("submits trimmed identifiers, keeps zero/missing metrics distinct and encodes report links", async () => {
  mount(); fill(` ${comparisonIdA} , ${comparisonIdB} `); submit(); const table = await screen.findByRole("region", { name: "Compared metric records" }); expect(compareModelRuns).toHaveBeenCalledWith(ids); expect(within(table).getAllByRole("cell", { name: "0%", exact: true })).toHaveLength(1); expect(table).toHaveTextContent("Not supplied"); expect(table).toHaveTextContent("1.23456789"); expect(table).toHaveTextContent("Excluded · reported"); expect(table).toHaveTextContent("1.12345678"); expect(within(table).getByRole("link", { name: comparisonIdA })).toHaveAttribute("href", `/backtesting/model-lab/runs/${encodeURIComponent(comparisonIdA)}`); expect(await screen.findByText(/Comparison received/)).toHaveFocus();
});
it("binds curves, labels and response scope to submitted IDs while the draft changes", async () => {
  await loaded(); fill("new-a,new-b"); expect(screen.getByText(/Draft changed/)).toBeVisible(); const scope = screen.getByRole("region", { name: "Submitted comparison runs" }); expect(scope).toHaveTextContent(comparisonIdA); expect(scope).not.toHaveTextContent("new-a"); expect(compareModelRuns).toHaveBeenCalledTimes(1); open(`Exact records · ${comparisonIdA}`); expect(screen.getAllByRole("region", { name: `${comparisonIdA} records` })[0]).toHaveTextContent("102,000.12345678");
});
it("bounds duplicate submits and freezes the submitted draft until the request finishes", async () => {
  let release!: (value: any) => void; vi.mocked(compareModelRuns).mockImplementationOnce(() => new Promise(resolve => { release = resolve; })); mount(); submit(); fireEvent.submit(screen.getByRole("button", { name: "Comparing…" }).closest("form")!); expect(compareModelRuns).toHaveBeenCalledTimes(1); expect(screen.getByLabelText("Run IDs · comma-separated")).toBeDisabled(); await act(async () => release(modelCompareFixture())); expect(await screen.findByText(/Comparison received/)).toHaveFocus();
});
it("gates pending/failed analytics even when the host supplies fallback zero scores", async () => {
  const data = modelCompareFixture(); data.runs[1].status = "running"; data.summary[1].status = "running"; data.summary[1].total_return = 0; data.summary[1].pareto = true as any; vi.mocked(compareModelRuns).mockResolvedValueOnce(data as any); await loaded(); const table = screen.getByRole("region", { name: "Compared metric records" }); expect(table).toHaveTextContent("Withheld · run not completed"); const curve = screen.getByRole("region", { name: "Equity Curves" }); expect(within(curve).queryByText(`Exact records · ${comparisonIdB}`, { selector: "summary" })).not.toBeInTheDocument(); expect(screen.getByRole("region", { name: "Submitted comparison runs" })).toHaveTextContent("1 of 2 reported completed");
});
it("requires both numeric scatter coordinates and never infers Pareto membership from null", async () => {
  await loaded(); const scatter = screen.getByRole("region", { name: "Return vs Maximum Drawdown" }); expect(scatter).toHaveTextContent("1 of 2 completed runs have both finite metrics"); fireEvent.click(within(scatter).getByRole("button", { name: "Show plot · Return vs Maximum Drawdown" })); expect(within(scatter).getByRole("list", { name: "Return vs Maximum Drawdown plotted runs" })).toHaveTextContent(comparisonIdA); expect(within(scatter).getByRole("list")).not.toHaveTextContent(comparisonIdB); const table = screen.getByRole("region", { name: "Compared metric records" }); const row = within(table).getByRole("row", { name: new RegExp(comparisonIdB) }); expect(row).toHaveTextContent("Not supplied"); expect(row).not.toHaveTextContent("Included");
});
it("preserves source dates/order and complete data without smoothing, rebasing or losing extra fields", async () => {
  await loaded(); open(`Exact records · ${comparisonIdA}`); const records = screen.getAllByRole("region", { name: `${comparisonIdA} records` })[0]; expect(within(records).getAllByRole("row")[1]).toHaveTextContent("2025-01-03"); expect(records).toHaveTextContent("Not supplied"); open("Complete comparison response"); expect(screen.getByText(/"Synthetic complete observation"/)).toBeVisible(); expect(screen.getByText(/"A late reported score label"/)).toBeVisible();
});
it("clears old results for failed or invalid retries, retains drafts and never automatically replays POST", async () => {
  await loaded(); vi.mocked(compareModelRuns).mockRejectedValueOnce(new Error("PRIVATE_TRACE")); submit(); expect(await screen.findByRole("alert")).toHaveTextContent("no previous metrics or plots"); expect(screen.queryByRole("region", { name: "Metric Comparison" })).not.toBeInTheDocument(); expect(screen.getByLabelText("Run IDs · comma-separated")).toHaveValue(ids.join(",")); expect(screen.queryByText("PRIVATE_TRACE")).not.toBeInTheDocument(); expect(compareModelRuns).toHaveBeenCalledTimes(2); fill("one"); submit(); expect(compareModelRuns).toHaveBeenCalledTimes(2);
});
it("rejects foreign, duplicate, missing and contradictory response identities or unreadable records", async () => {
  mount(); const foreign = modelCompareFixture(); foreign.summary[1].run_id = "foreign"; const duplicate = modelCompareFixture(); duplicate.runs[1].run_id = duplicate.runs[0].run_id; const missing = modelCompareFixture(); missing.summary.pop(); const mismatch = modelCompareFixture(); mismatch.runs[1].status = "failed"; const malformed = modelCompareFixture(); malformed.runs[0].series.equity_curve = [null] as any;
  for (const data of [foreign, duplicate, missing, mismatch, malformed]) { vi.mocked(compareModelRuns).mockResolvedValueOnce(data as any); submit(); expect(await screen.findByRole("alert")).toHaveTextContent("unreadable data"); expect(screen.queryByRole("region", { name: "Metric Comparison" })).not.toBeInTheDocument(); await waitFor(() => expect(screen.getByRole("button", { name: "Compare" })).toBeEnabled()); }
});
it("shows empty records explicitly and retains failed-run diagnostics only as a redacted field", async () => {
  vi.mocked(compareModelRuns).mockResolvedValueOnce({ runs: [], summary: [] }); mount(); submit(); await screen.findByText(/No comparison records were returned/); expect(screen.queryByRole("region", { name: "Metric Comparison" })).not.toBeInTheDocument(); const data: any = modelCompareFixture(); data.runs[1].status = "failed"; data.runs[1].error = "PRIVATE_PROVIDER_TRACE"; data.summary[1].status = "failed"; vi.mocked(compareModelRuns).mockResolvedValueOnce(data); submit(); await screen.findByRole("region", { name: "Metric Comparison" }); open("Complete comparison response"); expect(screen.queryByText(/PRIVATE_PROVIDER_TRACE/)).not.toBeInTheDocument(); expect(screen.getByText(/"Diagnostic details withheld/)).toBeVisible();
});
it("resets scope on URL navigation and ignores late responses from the previous request", async () => {
  let release!: (value: any) => void; vi.mocked(compareModelRuns).mockImplementationOnce(() => new Promise(resolve => { release = resolve; })); mount(); submit(); fireEvent.click(screen.getByRole("link", { name: "Next comparison" })); await waitFor(() => expect(screen.getByLabelText("Run IDs · comma-separated")).toHaveValue("next-a,next-b")); submit(); await screen.findByRole("region", { name: "Metric Comparison" }); await act(async () => release(modelCompareFixture())); expect(screen.getByRole("region", { name: "Submitted comparison runs" })).toHaveTextContent("next-a"); expect(screen.getByRole("region", { name: "Submitted comparison runs" })).not.toHaveTextContent(comparisonIdA); fireEvent.click(screen.getByRole("button", { name: "Browser back" })); await waitFor(() => expect(screen.getByLabelText("Run IDs · comma-separated")).toHaveValue(ids.join(","))); expect(screen.queryByRole("region", { name: "Metric Comparison" })).not.toBeInTheDocument(); expect(compareModelRuns).toHaveBeenCalledTimes(2);
});

it("accepts six complete IDs and restores submitted order when the service returns reversed rows", async () => {
  const six = ["a", "b", "c", "d", "e", "f"], data = modelCompareFixture(six); data.runs.reverse(); data.summary.reverse(); vi.mocked(compareModelRuns).mockResolvedValueOnce(data as any); mount(six.join(",")); submit(); const table = await screen.findByRole("region", { name: "Compared metric records" }); const rows = within(table).getAllByRole("row").slice(1); expect(rows.map(row => within(row).getByRole("link").textContent)).toEqual(six); expect(compareModelRuns).toHaveBeenCalledWith(six);
});
