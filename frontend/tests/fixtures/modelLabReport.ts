export function modelReportFixture(runId = "run-1") {
  const points = (values: unknown[]) => values.map((value, i) => ({ date: `2025-01-0${i + 1}`, value }));
  return { run_id: runId, experiment_id: "experiment-1", status: "succeeded", metrics: { cagr: null, sharpe: 0, sortino: 1.12345678, max_drawdown: 0.05, vol_annual: 0.2, calmar: null, win_rate: 0, turnover: 0, total_return: null, extra_metric: 9.12345678 }, series: {
    equity_curve: points([100000.12345678, null, 102000.12345678]), benchmark_curve: [{ date: "2025-01-02", value: 100500 }, { date: "2025-01-04", value: 101500 }],
    drawdown: points([0, -0.01, -0.02]), underwater: points([0, -0.03, -0.04]), rolling_sharpe_30: [0, null, 1.23456789], rolling_sharpe_90: [null, 0.5],
    monthly_returns: [{ year: 2025, month: 1, return_pct: 0 }, { year: 2025, month: 2, return_pct: 1.23 }, { year: 2025, month: 2, return_pct: 1.45 }, { year: 2025, month: 13, return_pct: 5 }], returns_histogram: { bins: [-0.01, 0, 0.01], counts: [0, 2] },
    trades: [{ date: "2025-01-02", action: "BUY", quantity: 0.00012345678, price: 67123.12345678, fee: 0, symbol: "A full instrument identity with a retained native listing and research description" }, { date: "2025-01-03", action: "SELL", quantity: null, price: null, extra_metadata: { source: "Synthetic execution" } }],
    extra_series: [{ field: "Synthetic complete record" }],
  } };
}
export function monteCarloFixture(jobId = "mc-1", runId = "run-1") { return { job_id: jobId, run_id: runId, status: "succeeded", created_at: "2026-12-01T10:00:00Z", finished_at: "2026-12-01T10:01:00Z", error: null, result: {
  paths: 1000, method: "bootstrap", block_size: 20, source: "equity_returns", probability_of_profit: 0,
  confidence_cones: [{ step: 0, p5: 90000, p25: null, p50: 100000, p75: 105000, p95: 110000 }, { step: 1, p5: 91000, p25: 95000, p50: 100500, p75: 106000, p95: 112000, extra_percentile: 0 }],
  terminal_wealth: { p5: 91000.12345678, p25: null, p50: 100500, p75: 106000, p95: 112000, mean: 0, min: 90000, max: 115000 }, worst_case_drawdown: { p5: 0, p50: null, max: 0.12345678 }, metadata: "Synthetic Monte Carlo evidence",
} }; }
