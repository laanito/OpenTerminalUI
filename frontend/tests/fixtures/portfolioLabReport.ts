export const labAssetA = "An asset with a complete international listing identity and long research name";
export const labAssetB = "Another full asset name with a distinct native listing identity";
export function portfolioReportFixture(runId = "run-1", portfolioId = "definition-1") {
  const points = (values: unknown[], key = "value") => values.map((value, i) => ({ date: `2025-01-0${i + 1}`, [key]: value }));
  const first: Record<string, unknown> = { date: "2025-01-01" }, second: Record<string, unknown> = { date: "2025-01-03" };
  for (let i = 1; i <= 12; i++) { first[`asset-${i}`] = i === 3 ? null : i / 1000; second[`asset-${i}`] = i / 2000; }
  second["late-only-asset"] = 0;
  return {
    run_id: runId, portfolio_id: portfolioId, blend_id: "blend-1", status: "succeeded",
    metrics: { cagr: null, sharpe: 0, sortino: 1.12345678, max_drawdown: 0.05, vol_annual: 0.2, calmar: null, turnover: 0, beta: null, extra_score: 9.12345678 },
    series: {
      portfolio_equity: points([100000.12345678, null, 102000.12345678]), benchmark_equity: points([100000, 100500, 101000]),
      drawdown: points([0, -0.01, 0]), underwater: points([0, -0.02, -0.01]), rolling_sharpe_30: points([1.2, null, 1.4]), rolling_sharpe_90: points([0.8, 1, 1.1]), rolling_volatility: points([0.2, 0.15, 0.1]),
      contribution_series: [first, second], turnover_series: points([0, 0.2, 0.1], "turnover"),
      monthly_returns: [{ year: 2025, month: 1, return_pct: 0 }, { year: 2025, month: 2, return_pct: 1.23 }, { year: 2025, month: 2, return_pct: 1.45 }, { year: 2025, month: 13, return_pct: 5 }, { year: 2026, month: 1, return_pct: null }],
      exposure: points([0, 0.5, 1]), leverage: points([1, 1.2, 1]), returns: points([0, 0.01, -0.01], "return"),
      weights_over_time: [{ date: "2025-01-01", weights: { "asset-1": 0.5, "asset-2": 0.5 } }],
    },
    tables: { latest_weights: [{ asset: labAssetA, weight: 0 }, { asset: labAssetB, weight: null }, { asset: "asset-3", weight: 0.4 }], top_contributors: [{ asset: labAssetA, contribution: 0.03 }], top_detractors: [{ asset: labAssetB, contribution: -0.01 }], worst_drawdowns: [{ date: "2025-01-02", drawdown: -0.1 }], rebalance_log: [{ date: "2025-01-01", turnover: 0, filled_weight_delta: 0.1 }] },
    matrices: { correlation: { labels: [labAssetA, labAssetB], values: [[1, null], [0, 1.2]] }, labels: ["Not used as correlation labels"], cluster_order: [1, 0] },
  };
}
