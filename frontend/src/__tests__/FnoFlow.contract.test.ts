import { beforeEach, expect, it, vi } from "vitest";
const client = vi.hoisted(() => ({ get: vi.fn(), interceptors: { request: { use: vi.fn() } } }));
vi.mock("axios", () => ({ default: { create: () => client } }));
import { fetchOptionsFlow, fetchOptionsFlowSummary } from "../fno/api/fnoApi";
beforeEach(() => client.get.mockReset());
it("preserves source scope, local filter omission, default limit and genuine empty/zero responses", async () => {
 client.get.mockResolvedValue({ data: { flows: [], count: 0 } }); expect(await fetchOptionsFlow({ symbol: "SPY", minPremium: .125678, limit: 100 })).toEqual({ flows: [], count: 0 }); expect(client.get).toHaveBeenLastCalledWith("/fno/flow/unusual", { params: { symbol: "SPY", min_premium: .125678, option_type: undefined, expiry: undefined, limit: 100 } }); await fetchOptionsFlow({ minPremium: 0 }); expect(client.get.mock.lastCall?.[1].params.min_premium).toBe(0);
});
it("rejects malformed tape containers without fabricating empty results or a missing count", async () => {
 for (const data of [null, {}, { flows: null }]) { client.get.mockResolvedValue({ data }); await expect(fetchOptionsFlow({})).rejects.toThrow(); } client.get.mockResolvedValue({ data: { flows: [] } }); expect((await fetchOptionsFlow({})).count).toBeUndefined();
});
it("preserves summary period and partial/empty fields, rejecting malformed collection shapes", async () => {
 client.get.mockResolvedValue({ data: { total_premium: 0 } }); expect(await fetchOptionsFlowSummary("5d")).toEqual({ total_premium: 0 }); expect(client.get).toHaveBeenLastCalledWith("/fno/flow/summary", { params: { period: "5d" } }); for (const data of [null, [], { top_symbols: null }, { premium_by_hour: {} }]) { client.get.mockResolvedValue({ data }); await expect(fetchOptionsFlowSummary()).rejects.toThrow(); } client.get.mockResolvedValue({ data: { premium_by_hour: [], top_symbols: [] } }); expect(await fetchOptionsFlowSummary()).toEqual({ premium_by_hour: [], top_symbols: [] });
});
