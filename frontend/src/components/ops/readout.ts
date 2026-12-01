export const opsControl = "min-h-11 min-w-0 max-w-full rounded border border-terminal-border bg-terminal-bg px-3 py-2 text-sm disabled:opacity-50";
export const finiteMetric = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
export const metricNumber = (value: unknown) => finiteMetric(value) ? value.toLocaleString("en-US", { maximumFractionDigits: 12 }) : "Not supplied";
export const metricText = (value: unknown) => typeof value === "string" && value.trim() ? value : "Not supplied";
export function metricTime(value: unknown) {
  if (typeof value !== "string" || !/T.*(?:Z|[+-]\d{2}:\d{2})$/i.test(value)) return "Not supplied";
  const parsed = new Date(value);
  return Number.isFinite(parsed.getTime()) ? parsed.toISOString() : "Not supplied";
}
