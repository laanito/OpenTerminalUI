import { beforeEach, expect, it, vi } from "vitest";
const client = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), interceptors: { request: { use: vi.fn() } } }));
vi.mock("axios", () => ({ default: { create: () => client } }));
import { fetchPCR, fetchPCRByStrike, fetchPCRHistory, fetchHeatmapIV, fetchHeatmapOI } from "../fno/api/fnoApi";
beforeEach(() => client.get.mockReset());
it("retains current PCR identity and timestamp metadata", async () => {
 const data = { symbol: "SPY", expiry_date: "2026-12-18", timestamp: "2026-11-30T10:00:00Z", pcr_oi: 0 }; client.get.mockResolvedValue({ data }); expect(await fetchPCR(" spy ", "2026-12-18")).toEqual(data); expect(client.get).toHaveBeenCalledWith("/fno/pcr/SPY", { params: { expiry: "2026-12-18" } });
});
it("rejects wrong history symbols and unreadable collection envelopes", async () => {
 client.get.mockResolvedValue({ data: { symbol: "WRONG", items: [] } }); await expect(fetchPCRHistory("SPY", 30)).rejects.toThrow(); client.get.mockResolvedValue({ data: { symbol: "SPY", items: null } }); await expect(fetchPCRHistory("SPY", 30)).rejects.toThrow(); client.get.mockResolvedValue({ data: { symbol: "SPY", items: [] } }); expect(await fetchPCRHistory("SPY", 30)).toEqual([]); expect(client.get).toHaveBeenLastCalledWith("/fno/pcr/SPY/history", { params: { days: 30 } });
});
it("validates by-strike symbol/expiry without changing array consumers", async () => {
 client.get.mockResolvedValue({ data: { symbol: "SPY", expiry: "wrong", items: [] } }); await expect(fetchPCRByStrike("SPY", "2026-12-18")).rejects.toThrow(); client.get.mockResolvedValue({ data: { symbol: "SPY", expiry: "2026-12-18", items: [] } }); expect(await fetchPCRByStrike("SPY", "2026-12-18")).toEqual([]); expect(client.get).toHaveBeenLastCalledWith("/fno/pcr/SPY/by-strike", { params: { expiry: "2026-12-18" } });
});
it("distinguishes malformed basket envelopes from genuine empty baskets", async () => {
 for (const get of [fetchHeatmapOI, fetchHeatmapIV]) { client.get.mockResolvedValue({ data: { items: null } }); await expect(get()).rejects.toThrow(); client.get.mockResolvedValue({ data: { items: [] } }); expect(await get()).toEqual([]); }
});
