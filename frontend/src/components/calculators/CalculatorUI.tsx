import { useEffect, useRef, useState, type ReactNode } from "react";
export const calcButton = "min-h-11 rounded border border-terminal-border px-3 py-2 text-sm disabled:opacity-50";
export const calcInput = "min-h-11 w-full rounded border border-terminal-border bg-terminal-bg px-3 text-sm";
export const finite = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);
export const parsed = (v: string) => v.trim() && Number.isFinite(Number(v)) ? Number(v) : null;
export const percent = (v: unknown) => finite(v) ? v * 100 : undefined;
export function display(v: unknown) { return finite(v) ? v.toLocaleString(undefined, { maximumFractionDigits: 8 }) : "Not supplied"; }
export function CalcPanel({ title, children }: { title: string; children: ReactNode }) { return <section aria-label={title} className="min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3"><h2 className="text-base">{title}</h2>{children}</section>; }
export function CalcField({ label, value, onChange }: { label: string; value: string; onChange: (v: string) => void }) { return <label className="min-w-0 space-y-1"><span className="block text-terminal-muted">{label}</span><input className={calcInput} type="number" step="any" value={value} onChange={e => onChange(e.target.value)} /></label>; }
export function Metrics({ values }: { values: [string, unknown][] }) { return <dl className="grid min-w-0 gap-3 sm:grid-cols-2 2xl:grid-cols-3">{values.map(([label, value]) => <div key={label} className="min-w-0 rounded border border-terminal-border p-3"><dt className="text-terminal-muted">{label}</dt><dd className="mt-2 text-lg tabular-nums">{display(value)}</dd></div>)}</dl>; }
export function Assumptions({ values }: { values: [string, string | number][] }) { return <details className="rounded border border-terminal-border p-3"><summary className="cursor-pointer">Submitted assumptions</summary><dl className="mt-3 grid min-w-0 gap-3 sm:grid-cols-2">{values.map(([label, value]) => <div key={label} className="min-w-0"><dt className="text-terminal-muted">{label}</dt><dd>{value}</dd></div>)}</dl></details>; }
export function readableResult<T>(data: T, keys: (keyof T)[]): T {
  if (!data || typeof data !== "object" || Array.isArray(data) || !keys.some(key => finite(data[key]))) throw new Error("No usable calculator output");
  return data;
}
export function useCalculatorRun<I, O>(scope: string) {
  const generation = useRef(0), busy = useRef<string | null>(null);
  const [state, setState] = useState<{ scope: string; input?: I; data?: O; pending?: boolean; error?: boolean }>({ scope });
  useEffect(() => { generation.current++; return () => { generation.current++; busy.current = null; }; }, [scope]);
  const run = async (input: I, work: (input: I) => Promise<O>) => {
    if (busy.current === scope) return;
    const id = ++generation.current; busy.current = scope; setState({ scope, input, pending: true });
    try { const data = await work(input); if (id === generation.current) setState({ scope, input, data }); }
    catch { if (id === generation.current) setState({ scope, input, error: true }); }
    finally { if (id === generation.current) busy.current = null; }
  };
  return { ...(state.scope === scope ? state : { scope }), run };
}
