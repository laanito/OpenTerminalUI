import { beforeEach, expect, it, vi } from "vitest";
const client = vi.hoisted(() => ({ get: vi.fn() }));
vi.mock("../api/base", () => ({ api: client }));
import { fetchFuturesChain, fetchFuturesUnderlyings } from "../api/fno";
beforeEach(() => client.get.mockReset());
it("preserves lookup endpoints/arguments and empty collections", async () => {
 client.get.mockResolvedValue({ data: { items: [] } }); expect(await fetchFuturesUnderlyings("NIF", 12)).toEqual([]); expect(client.get).toHaveBeenCalledWith("/futures/underlyings", { params: { q: "NIF", limit: 12 } }); client.get.mockResolvedValue({ data: { underlying: "NIFTY", contracts: [] } }); expect(await fetchFuturesChain("NIFTY")).toEqual({ underlying: "NIFTY", contracts: [] }); expect(client.get).toHaveBeenLastCalledWith("/futures/chain/NIFTY");
});
it("rejects malformed search collections without reporting a genuine empty result", async () => {
 for (const data of [null, {}, { items: null }, { items: [null] }, { items: [" "] }]) { client.get.mockResolvedValue({ data }); await expect(fetchFuturesUnderlyings("NIF")).rejects.toThrow(); }
});
it("rejects malformed/mismatched contract scopes while preserving valid null/zero values", async () => {
 for (const data of [null, { underlying: "OTHER", contracts: [] }, { underlying: "NIFTY", contracts: null }]) { client.get.mockResolvedValue({ data }); await expect(fetchFuturesChain("NIFTY")).rejects.toThrow(); }
 const data = { underlying: "NIFTY", contracts: [{ ltp: null, oi: 0 }] }; client.get.mockResolvedValue({ data }); expect(await fetchFuturesChain("NIFTY")).toBe(data);
});
