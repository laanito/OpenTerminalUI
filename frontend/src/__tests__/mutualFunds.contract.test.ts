import { expect, it, vi } from "vitest";
import { api } from "../api/base";
import { searchMutualFunds, compareMutualFunds } from "../api/mutualFunds";
vi.mock("../api/base", () => ({ api: { get: vi.fn(async () => ({ data: { items: [] } })) } }));
it("uses the server's q and codes query names for the existing research reads", async () => {
  await searchMutualFunds("alpha", "Large Cap"); expect(api.get).toHaveBeenCalledWith("/mutual-funds/search", { params: { q: "alpha", category: "Large Cap", limit: undefined } }); await compareMutualFunds([101, 202], "1y"); expect(api.get).toHaveBeenCalledWith("/mutual-funds/compare", { params: { codes: "101,202", period: "1y" } });
});
