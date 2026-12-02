export type WorkspaceLayoutKey =
  | "backtest-research"
  | "risk-monitor"
  | "trade-analysis"
  | "full-report";

const STORAGE_KEY = "backtesting.mosaic.layout";

export function saveLayout(layout: string): boolean {
  try {
    localStorage.setItem(STORAGE_KEY, layout);
    return true;
  } catch {
    return false;
  }
}

export function loadLayout(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}
