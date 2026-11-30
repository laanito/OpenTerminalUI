import { beforeEach, expect, it, vi } from "vitest";
const client = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), interceptors: { request: { use: vi.fn() } } }));
vi.mock("axios", () => ({ default: { create: () => client } }));
import { fetchStrategyPresets, fetchStrategyFromPreset, fetchStrategyPayoff } from "../fno/api/fnoApi";
import { readPendingLegs, submitLegs, toDraft } from "../fno/components/strategyDraft";
const leg = { type: "CE" as const, action: "buy" as const, strike: 450.125678, premium: 0, lots: 1, lot_size: 50, expiry: "2026-12-18" };
beforeEach(() => { client.get.mockReset(); client.post.mockReset(); });
it("preserves strategy endpoint payloads without introducing execution/market fields", async () => {
 client.post.mockResolvedValue({ data: { legs: [leg] } }); const payload = { preset: "bull_call_spread", symbol: "SPY", expiry: leg.expiry }; await fetchStrategyFromPreset(payload); expect(client.post).toHaveBeenLastCalledWith("/fno/strategy/from-preset", payload); await fetchStrategyPayoff([leg]); expect(client.post).toHaveBeenLastCalledWith("/fno/strategy/payoff", { legs: [leg], spot_range: undefined }); await fetchStrategyPayoff([leg], [400, 500]); expect(client.post).toHaveBeenLastCalledWith("/fno/strategy/payoff", { legs: [leg], spot_range: [400, 500] });
});
it("keeps valid empty presets distinct from unreadable collections", async () => {
 client.get.mockResolvedValue({ data: { presets: {} } }); expect(await fetchStrategyPresets()).toEqual({}); expect(client.get).toHaveBeenCalledWith("/fno/strategy/presets"); for (const data of [null, {}, { presets: null }, { presets: [] }, { presets: 0 }]) { client.get.mockResolvedValue({ data }); await expect(fetchStrategyPresets()).rejects.toThrow(); }
});
it("accepts fractional price/zero premium while rejecting blanks and fractional or unsafe multipliers", () => {
 const draft = toDraft(leg); expect(submitLegs([draft], leg.expiry)).toEqual([leg]); for (const patch of [{ premium: "" }, { premium: "-1" }, { strike: "0" }, { lots: "1.5" }, { lot_size: "0" }, { lot_size: "9007199254740992" }, { expiry: "2027-01-15" }]) expect(submitLegs([{ ...draft, ...patch }], leg.expiry)).toBeNull();
});
it("rejects malformed or coerced legacy queues instead of inventing side/price/quantity", () => {
 const row = { side: "CE", strike: 450.125678, ltp: 0 }; expect(readPendingLegs(JSON.stringify([row]))).toEqual([row]); expect(readPendingLegs("[]")).toEqual([]); for (const data of [{}, [null], [{ ...row, strike: "450" }], [{ ...row, ltp: null }], [{ ...row, side: "UNKNOWN" }]]) expect(() => readPendingLegs(JSON.stringify(data))).toThrow();
});
