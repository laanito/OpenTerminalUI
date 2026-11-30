import type { StrategyLeg } from "../types/fno";
import { isFiniteValue } from "./FnoUI";
export const pendingStrategyKey = "fno_strategy_pending_legs";
export type DraftLeg = Omit<StrategyLeg, "strike" | "premium" | "lots" | "lot_size"> & { strike: string; premium: string; lots: string; lot_size: string };
export type PendingLeg = { side: "CE" | "PE"; strike: number; ltp: number };
export function readPendingLegs(raw: string): PendingLeg[] {
  const values: unknown = JSON.parse(raw);
  if (!Array.isArray(values) || values.some(row => !row || !["CE", "PE"].includes(row.side) || !isFiniteValue(row.strike) || row.strike <= 0 || !isFiniteValue(row.ltp) || row.ltp < 0)) throw new Error("Unreadable queued legs");
  return values;
}
export function readStrategyLegs(value: unknown, expiry: string): StrategyLeg[] {
  if (!Array.isArray(value) || !value.length || value.some(row => !row || !["CE", "PE"].includes(row.type) || !["buy", "sell"].includes(row.action) || !isFiniteValue(row.strike) || row.strike <= 0 || !isFiniteValue(row.premium) || row.premium < 0 || !Number.isSafeInteger(row.lots) || row.lots < 1 || !Number.isSafeInteger(row.lot_size) || row.lot_size < 1 || row.expiry !== expiry)) throw new Error("Unreadable strategy legs");
  return value;
}
export function toDraft(leg: StrategyLeg): DraftLeg {
  return { ...leg, strike: String(leg.strike), premium: String(leg.premium), lots: String(leg.lots), lot_size: String(leg.lot_size) };
}
export function submitLegs(legs: DraftLeg[], expiry: string): StrategyLeg[] | null {
  if (legs.some(row => [row.strike, row.premium, row.lots, row.lot_size].some(value => !value.trim()))) return null;
  try { return readStrategyLegs(legs.map(row => ({ ...row, strike: Number(row.strike), premium: Number(row.premium), lots: Number(row.lots), lot_size: Number(row.lot_size) })), expiry); } catch { return null; }
}
export function sameStrategyLegs(a: StrategyLeg[], b: StrategyLeg[]) {
  return a.length === b.length && a.every((row, i) => (["type", "strike", "action", "premium", "lots", "lot_size", "expiry"] as const).every(key => row[key] === b[i]?.[key]));
}
