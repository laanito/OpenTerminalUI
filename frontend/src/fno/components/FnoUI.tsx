export const fnoControl = "min-h-11 min-w-0 rounded border border-terminal-border bg-terminal-bg px-3 py-2 text-sm disabled:opacity-50";
export const isFiniteValue = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
export function fnoNumber(value: unknown) { return isFiniteValue(value) ? value.toLocaleString("en-US", { maximumFractionDigits: 8 }) : "Not supplied"; }
export function priceUnit(market?: string) { return market === "US" ? "USD" : market === "NSE" ? "INR" : "native units"; }
