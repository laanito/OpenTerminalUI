import { useEffect, useState } from "react";
import { TerminalModal } from "../../terminal/TerminalModal";
import { labControl } from "../../labs/LabAuthoring";
const COMMANDS = ["/bt run", "/chart equity", "/chart drawdown", "/chart monthly", "/risk summary"];
export function CommandBar({ onSelectCommand }: { onSelectCommand: (command: string) => void }) {
  const [open, setOpen] = useState(false), [query, setQuery] = useState("");
  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        if (document.querySelector('[data-terminal-modal]') && !open) return;
        event.preventDefault(); event.stopImmediatePropagation(); setOpen(value => !value);
      }
    };
    window.addEventListener("keydown", key, true); return () => window.removeEventListener("keydown", key, true);
  }, [open]);
  const items = COMMANDS.filter(item => item.toLowerCase().includes(query.toLowerCase()));
  return <><button className={labControl} onClick={() => { setQuery(""); setOpen(true); }}>Workspace commands</button><TerminalModal open={open} onClose={() => setOpen(false)} title="Workspace commands" subtitle="Cmd/Ctrl+K · chart commands reveal a panel; /bt run submits using the current backtest setup.">
    <label className="block min-w-0 space-y-1"><span className="block text-sm">Find a workspace command</span><input className={`${labControl} w-full`} value={query} onChange={event => setQuery(event.target.value)} placeholder="/bt, /chart, /risk" /></label>
    <div className="mt-3 max-h-80 space-y-2 overflow-auto">{items.map(item => <button key={item} className={`${labControl} block w-full text-left`} onClick={() => { setOpen(false); onSelectCommand(item); }}>{item}</button>)}{!items.length && <p role="status" className="text-sm">No matching workspace commands.</p>}</div>
  </TerminalModal></>;
}
