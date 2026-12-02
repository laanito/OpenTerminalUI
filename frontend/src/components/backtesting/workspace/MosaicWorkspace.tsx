import { Suspense, useEffect, useRef, useState } from "react";
import { CommandBar } from "./CommandBar";
import { loadLayout, saveLayout } from "./layoutStore";
import { PANEL_LABELS, type PanelId, type PanelRendererMap } from "./PanelRegistry";
import { SplitPane } from "../../layout/SplitPane";
import { labControl, labPanel } from "../../labs/LabAuthoring";
const DEFAULT_PANELS: PanelId[] = ["equity", "monthly", "drawdown", "trades"];
const allPanels = Object.keys(PANEL_LABELS) as PanelId[];
const recognized = (value: unknown): value is PanelId => typeof value === "string" && Object.prototype.hasOwnProperty.call(PANEL_LABELS, value);
function initialLayout() {
  const saved = loadLayout();
  if (saved == null) return { panels: DEFAULT_PANELS, notice: "" };
  try {
    const parsed: unknown = JSON.parse(saved);
    if (!Array.isArray(parsed)) throw new Error("Unreadable layout");
    const panels = [...new Set(parsed.filter(recognized))];
    if (!panels.length) throw new Error("Empty layout");
    return { panels, notice: panels.length !== parsed.length ? "Unsupported or duplicate saved panels were ignored for this view. Storage changes only after a layout action." : "" };
  } catch { return { panels: DEFAULT_PANELS, notice: "Saved layout could not be read. Showing the default panels; storage changes only after a layout action." }; }
}
export function MosaicWorkspace({ renderers, onCommand }: { renderers: PanelRendererMap; onCommand: (command: string) => void }) {
  const [initial] = useState(initialLayout), [layout, setLayout] = useState<PanelId[]>(initial.panels), [notice, setNotice] = useState(initial.notice), [catalog, setCatalog] = useState(false);
  const refs = useRef(new Map<PanelId, HTMLElement>()), catalogRef = useRef<HTMLButtonElement>(null);
  const [wide, setWide] = useState(() => typeof window.matchMedia === "function" && window.matchMedia("(min-width: 1280px)").matches);
  useEffect(() => { if (typeof window.matchMedia !== "function") return; const media = window.matchMedia("(min-width: 1280px)"); const change = () => { const active = document.activeElement?.closest<HTMLElement>("[data-mosaic-panel]")?.dataset.mosaicPanel; setWide(media.matches); if (recognized(active)) requestAnimationFrame(() => { if (!document.querySelector("[data-terminal-modal]")) refs.current.get(active)?.focus(); }); }; media.addEventListener("change", change); return () => media.removeEventListener("change", change); }, []);
  const persist = (panels: PanelId[], message: string) => { setLayout(panels); const saved = saveLayout(JSON.stringify(panels)); setNotice(saved ? message : `${message} Browser storage is unavailable; this layout is kept for the current session only.`); };
  const focus = (panel?: PanelId) => requestAnimationFrame(() => { if (document.querySelector("[data-terminal-modal]")) return; if (panel) refs.current.get(panel)?.focus(); else catalogRef.current?.focus(); });
  const add = (panel: PanelId) => { if (!layout.includes(panel)) persist([...layout, panel], `Panel shown: ${PANEL_LABELS[panel]}.`); focus(panel); };
  const remove = (panel: PanelId) => { const next = layout.filter(item => item !== panel), restored = next.length ? next : DEFAULT_PANELS; persist(restored, next.length ? `Panel removed: ${PANEL_LABELS[panel]}.` : "Last panel removed; default panels restored."); focus(restored[0]); };
  const command = (value: string) => {
    const target: PanelId | undefined = value === "/chart equity" ? "equity" : value === "/chart drawdown" || value === "/risk summary" ? "drawdown" : value === "/chart monthly" ? "monthly" : undefined;
    if (target) add(target);
    onCommand(value);
  };
  const tile = (panel: PanelId) => <section key={panel} ref={element => { if (element) refs.current.set(panel, element); else refs.current.delete(panel); }} data-mosaic-panel={panel} aria-label={`${PANEL_LABELS[panel]} workspace panel`} tabIndex={-1} className={`${labPanel} focus-visible:outline focus-visible:outline-terminal-accent`}>
    <div className="flex min-w-0 flex-wrap items-start justify-between gap-3"><h3 className="min-w-0 text-base">{PANEL_LABELS[panel]}</h3><button className={labControl} aria-label={`Remove ${PANEL_LABELS[panel]} panel`} onClick={() => remove(panel)}>Remove panel</button></div>
    <div className="min-w-0 overflow-x-auto [&_button]:min-h-11 [&_button]:text-sm [&_select]:min-h-11 [&_select]:text-sm [&_input]:min-h-11 [&_input]:text-sm [&_th]:text-sm [&_td]:text-sm"><Suspense fallback={<p role="status">Loading {PANEL_LABELS[panel]}…</p>}>{renderers[panel]()}</Suspense></div>
  </section>;
  const split = Math.ceil(layout.length / 2);
  return <section aria-label="Mosaic backtest workspace" className="min-w-0 space-y-4 text-sm [overflow-wrap:anywhere]">
    <div className={labPanel}><div className="flex min-w-0 flex-wrap items-center justify-between gap-3"><h2 className="text-base">Backtest Pro Workspace panels</h2><div className="flex min-w-0 flex-wrap gap-3"><CommandBar onSelectCommand={command} /><button className={labControl} onClick={() => { persist(DEFAULT_PANELS, "Default panels restored."); focus("equity"); }}>Reset Layout</button><button ref={catalogRef} className={labControl} aria-expanded={catalog} aria-controls="mosaic-panel-catalog" onClick={() => setCatalog(value => !value)}>{catalog ? "Hide Catalog" : "Panel Catalog"}</button></div></div><p className="text-terminal-muted">{layout.length} configured panels, all shown. Narrow screens stack panels; wide screens retain the saved column split. Layout uses this browser’s storage when available.</p>{notice && <p role="status">{notice}</p>}</div>
    {catalog && <section id="mosaic-panel-catalog" aria-label="Mosaic panel catalog" className={labPanel}><h3 className="text-base">Panel catalog</h3><div className="flex min-w-0 flex-wrap gap-3">{allPanels.map(panel => <button key={panel} className={`${labControl} whitespace-normal text-left`} disabled={layout.includes(panel)} onClick={() => add(panel)}>{layout.includes(panel) ? "Shown" : "Add"} · {PANEL_LABELS[panel]}</button>)}</div></section>}
    {!wide ? <div className="space-y-4">{layout.map(tile)}</div> : <div className="min-w-0">{layout.length === 1 ? tile(layout[0]) : <SplitPane className="!grid-cols-[minmax(0,calc(var(--split-a)_-_22px))_44px_minmax(0,calc(var(--split-b)_-_22px))]" paneClassName="!overflow-visible" handleClassName="min-h-11" orientation="vertical" initialRatio={50} minPrimaryPct={30} minSecondaryPct={30} storageKey="backtesting:mosaic:split:vertical" primary={<div className="space-y-4 pr-2">{layout.slice(0, split).map(tile)}</div>} secondary={<div className="space-y-4 pl-2">{layout.slice(split).map(tile)}</div>} />}</div>}
  </section>;
}
