import { beforeEach, expect, it, vi } from "vitest";
const client = vi.hoisted(() => ({ get: vi.fn(), interceptors: { request: { use: vi.fn() } } }));
vi.mock("axios", () => ({ default: { create: () => client } }));
import { fetchExpiryDashboard } from "../fno/api/fnoApi";
beforeEach(() => client.get.mockReset());
it("preserves the unfiltered expiry request and distinguishes malformed payloads from empty lists", async () => {
 client.get.mockResolvedValue({ data: { items: [] } }); expect(await fetchExpiryDashboard()).toEqual([]); expect(client.get).toHaveBeenCalledWith("/fno/expiry/dashboard"); client.get.mockResolvedValue({ data: { items: null } }); await expect(fetchExpiryDashboard()).rejects.toThrow("Unreadable expiry basket"); client.get.mockResolvedValue({ data: null }); await expect(fetchExpiryDashboard()).rejects.toThrow();
});
