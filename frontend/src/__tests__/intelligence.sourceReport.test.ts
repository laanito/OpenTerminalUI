import { beforeEach, expect, it, vi } from "vitest";
import { api } from "../api/base";
import { fetchIntelligenceTimeline, fetchIntelligenceTimelineReport } from "../api/intelligence";
vi.mock("../api/base", () => ({ api: { get: vi.fn() } }));
beforeEach(() => vi.mocked(api.get).mockReset());
it("preserves successful source rows, reports only failed buckets and passes cancellation", async () => {
  const controller = new AbortController(); vi.mocked(api.get).mockImplementation(async path => { if (String(path).includes("/events/")) throw new Error("PRIVATE_CONTEXT"); return { data: String(path).includes("/news/") ? { items: [{ id: "n1", title: "Returned news", published_at: "2026-11-29T10:00:00Z" }] } : { items: [] } } as any; });
  const report = await fetchIntelligenceTimelineReport({ symbol: "aapl", market: "NASDAQ", limit: 40, signal: controller.signal }); expect(report.failedSources).toEqual(["Events"]); expect(report.items[0]).toMatchObject({ title: "Returned news", symbol: "AAPL", kind: "news" }); expect(api.get).toHaveBeenCalledTimes(6); for (const [, config] of vi.mocked(api.get).mock.calls) expect(config?.signal).toBe(controller.signal); expect(JSON.stringify(report)).not.toContain("PRIVATE_CONTEXT");
  expect(await fetchIntelligenceTimeline({ symbol: "AAPL", market: "NASDAQ", limit: 40 })).toEqual(report.items);
});
it("keeps all-source failure separate from an empty successful response", async () => {
  vi.mocked(api.get).mockRejectedValue(new Error("private")); expect((await fetchIntelligenceTimelineReport({ symbol: "AAPL" })).failedSources).toHaveLength(6); vi.mocked(api.get).mockResolvedValue({ data: { items: [] } }); expect(await fetchIntelligenceTimelineReport({ symbol: "AAPL" })).toEqual({ items: [], failedSources: [] });
});
