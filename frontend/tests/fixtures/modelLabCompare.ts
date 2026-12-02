export const comparisonIdA = "research.run/alpha-with-a-complete-retained-experiment-identity";
export const comparisonIdB = "research-run-beta-with-a-second-full-independent-experiment-identity";
export function modelCompareFixture(ids = [comparisonIdA, comparisonIdB]) {
  return { runs: ids.map((run_id, i) => ({ run_id, status: "succeeded", experiment_id: `experiment-${i}`, metrics: { extra_metric: 123.12345678 }, series: { equity_curve: i === 0 ? [{ date: "2025-01-03", value: 102000.12345678 }, { date: "2025-01-01", value: 100000.12345678 }, { date: "2025-01-02", value: null }] : [{ date: "2025-01-02", value: 200000 }, { date: "2025-01-04", value: 202000 }], drawdown: [{ date: "2025-01-01", value: 0 }, { date: "2025-01-03", value: i === 0 ? -0.02 : -0.03 }], extra_series: [{ source: "Synthetic complete observation" }] } })),
    summary: ids.map((run_id, i) => ({ run_id, status: "succeeded", total_return: i === 0 ? 0 : null, sharpe: i === 0 ? 1.23456789 : null, sortino: i === 0 ? null : 0, max_drawdown: i === 0 ? 0.02 : 0.03, calmar: 1.12345678, vol_annual: i === 0 ? 0.2 : null, turnover: 0, pareto: i === 0 ? false : null, extra_score: i === 0 ? "A late reported score label" : null })), metadata: "Synthetic comparison evidence",
  };
}
