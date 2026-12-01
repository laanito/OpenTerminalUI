import { useEffect, useRef, useState, type ReactNode } from "react";
import type { QueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { InstallationWideLabNotice } from "./InstallationWideLabNotice";

export const labControl = "min-h-11 min-w-0 max-w-full rounded border border-terminal-border bg-terminal-bg px-3 py-2 text-sm disabled:opacity-50";
export const labPanel = "min-w-0 space-y-3 rounded border border-terminal-border bg-terminal-panel p-3";
export const labFinite = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
export const labNumber = (value: unknown) => labFinite(value) ? value.toLocaleString("en-US", { maximumFractionDigits: 12 }) : "Not supplied";
export const labPercent = (value: unknown) => labFinite(value) && Number.isFinite(value * 100) ? `${labNumber(value * 100)}%` : "Not supplied";
export const labText = (value: unknown) => typeof value === "string" && value.trim() ? value : "Not supplied";
export function labDate(value: string) {
  const parsed = new Date(value);
  return /^\d{4}-\d{2}-\d{2}$/.test(value) && Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value;
}
export function LabAuthoringHeader({ page }: { page: "Definitions" | "Blends" }) {
  return <header className="space-y-3">
    <h1 className="text-xl font-semibold text-terminal-accent">Portfolio Lab · {page}</h1>
    <div className="[&>div]:!text-sm"><InstallationWideLabNotice name="Portfolio Lab" /></div>
    <p className="text-terminal-muted">Mode: Portfolio Lab</p>
    <nav aria-label="Portfolio Lab pages" className="flex min-w-0 flex-wrap gap-2">
      {[["Definitions", "/equity/portfolio/lab"], ["Blends", "/equity/portfolio/lab/blends"], ["Portfolio", "/equity/portfolio"], ["Mutual Funds", "/equity/mutual-funds"]].map(([label, path]) => <Link key={path} className={`${labControl} inline-flex items-center`} aria-current={page === label ? "page" : undefined} to={path}>{label}</Link>)}
    </nav>
    <p className="text-terminal-muted">Saved lab configurations are separate from holdings and transactions. Creating a definition or blend does not run a strategy or place a trade.</p>
  </header>;
}
export function LabField({ label, children }: { label: string; children: ReactNode }) {
  return <label className="min-w-0 space-y-1"><span className="block text-terminal-muted">{label}</span>{children}</label>;
}
/** An explicit create request with a synchronous duplicate guard and retained draft. */
export function useLabCreate<P>(create: (payload: P) => Promise<{ id: string }>, onSaved: () => void) {
  const [saving, setSaving] = useState(false);
  const [status, setStatus] = useState<{ failed: boolean; message: string; id?: string } | null>(null);
  const busy = useRef(false), mounted = useRef(true), feedbackRef = useRef<HTMLParagraphElement>(null);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  useEffect(() => { if (status) feedbackRef.current?.focus({ preventScroll: true }); }, [status]);
  const save = async (payload: P) => {
    if (busy.current) return;
    busy.current = true; setSaving(true); setStatus(null);
    try {
      const created = await create(payload);
      if (!created || typeof created.id !== "string" || !created.id.trim()) throw new Error("Unconfirmed create");
      if (!mounted.current) return;
      setStatus({ failed: false, message: "Configuration saved. The registry is being retrieved separately; your draft is kept.", id: created.id });
      onSaved();
    } catch {
      if (mounted.current) setStatus({ failed: true, message: "Save failed or could not be confirmed. Your draft is kept. Inspect the registry before retrying; the form will not automatically resubmit." });
    } finally { busy.current = false; if (mounted.current) setSaving(false); }
  };
  return { saving, status, feedbackRef, save, invalid: (message: string) => setStatus({ failed: true, message }) };
}

export function refreshLabRegistry(client: QueryClient, queryKey: string[]) {
  // Invalidate only after cancelling a possibly older initial read.
  void client.cancelQueries({ queryKey }).then(() => client.invalidateQueries({ queryKey }));
}
