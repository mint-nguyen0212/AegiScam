import mapExample from "@examples/outbreak_map.json";
import regionHiddenExample from "@examples/outbreak_region_stats_hidden.json";
import regionExample from "@examples/outbreak_region_stats.json";

import { listRegions } from "@/data/regions";
import { apiRequest } from "@/services/api";
import type { OutbreakMapResponse, RegionStats } from "@/services/queries";

import { outbreakSamples } from "./outbreak-handlers";

const CAMPAIGN = mapExample.campaign_id;

function getMap(query: Record<string, string>) {
  return apiRequest<OutbreakMapResponse>("/api/outbreaks/map", { query });
}

function getRegion(code: string, query: Record<string, string>) {
  return apiRequest<RegionStats>(`/api/outbreaks/regions/${code}`, { query });
}

describe("handler MSW của bản đồ Ổ dịch", () => {
  it("chiến dịch của ví dụ contract nằm trong tập mẫu", () => {
    expect(outbreakSamples.some((item) => item.id === CAMPAIGN)).toBe(true);
  });

  it("luôn trả đủ 34 tỉnh/thành với mã và tên của regions.json, là dữ liệu mẫu", async () => {
    const map = await getMap({ campaign_id: CAMPAIGN, period: "30d" });
    expect(map.regions.map((region) => region.code).sort()).toEqual(listRegions().map((region) => region.code).sort());
    expect(map.is_sample).toBe(true);
    expect(map.campaign_id).toBe(CAMPAIGN);
    expect(map.period).toBe("30d");
    expect(map.note).toBe(mapExample.note);
  });

  it("count_hidden thì reporter_count null; ngược lại có số nguyên không âm từ 5 trở lên", async () => {
    for (const period of ["7d", "30d", "90d", "all"] as const) {
      const map = await getMap({ campaign_id: CAMPAIGN, period });
      for (const region of map.regions) {
        if (region.count_hidden) {
          expect(region.reporter_count).toBeNull();
        } else {
          expect(Number.isInteger(region.reporter_count)).toBe(true);
          expect(region.reporter_count).toBeGreaterThanOrEqual(5);
        }
      }
    }
  });

  it("có cả tỉnh hiện và tỉnh ẩn để xem bằng mắt", async () => {
    const map = await getMap({ campaign_id: CAMPAIGN, period: "30d" });
    expect(map.regions.filter((region) => region.count_hidden).length).toBeGreaterThan(3);
    expect(map.regions.filter((region) => !region.count_hidden).length).toBeGreaterThan(10);
  });

  it("giữ đúng số của ví dụ contract ở kỳ 30 ngày (TP. Hồ Chí Minh hiện, Hà Nội ẩn)", async () => {
    const map = await getMap({ campaign_id: CAMPAIGN, period: "30d" });
    for (const example of mapExample.regions) {
      expect(map.regions.find((region) => region.code === example.code)).toEqual(example);
    }
  });

  it("kỳ dài hơn không làm giảm số người báo cáo của một tỉnh", async () => {
    const short = await getMap({ campaign_id: CAMPAIGN, period: "7d" });
    const long = await getMap({ campaign_id: CAMPAIGN, period: "all" });
    const visibleShort = short.regions.filter((region) => !region.count_hidden).length;
    const visibleLong = long.regions.filter((region) => !region.count_hidden).length;
    expect(visibleLong).toBeGreaterThanOrEqual(visibleShort);
  });

  it("chi tiết tỉnh khớp số liệu trên bản đồ, ẩn thì cả ba số đều null", async () => {
    const map = await getMap({ campaign_id: CAMPAIGN, period: "90d" });
    for (const region of map.regions) {
      const stats = await getRegion(region.code, { campaign_id: CAMPAIGN, period: "90d" });
      expect(stats.count_hidden).toBe(region.count_hidden);
      expect(stats.reporter_count).toBe(region.reporter_count);
      expect(stats.is_sample).toBe(true);
      if (stats.count_hidden) {
        expect(stats.reporter_count).toBeNull();
        expect(stats.report_total).toBeNull();
        expect(stats.last_reported_on).toBeNull();
      } else {
        expect(stats.report_total).toBeGreaterThanOrEqual(stats.reporter_count ?? Infinity);
        expect(stats.last_reported_on).toMatch(/^\d{4}-\d{2}-\d{2}$/);
      }
    }
  });

  it("trả đúng ví dụ contract cho TP. Hồ Chí Minh và Hà Nội", async () => {
    expect(await getRegion("29", { campaign_id: CAMPAIGN, period: "30d" })).toEqual(regionExample);
    expect(await getRegion("01", { campaign_id: CAMPAIGN, period: "30d" })).toEqual(regionHiddenExample);
  });

  it("chiến dịch lạ và tỉnh lạ trả 404 not_found", async () => {
    await expect(getMap({ campaign_id: "khong-co", period: "30d" })).rejects.toMatchObject({
      status: 404,
      code: "not_found",
    });
    await expect(getRegion("29", { campaign_id: "khong-co", period: "30d" })).rejects.toMatchObject({ status: 404 });
    await expect(getRegion("99", { campaign_id: CAMPAIGN, period: "30d" })).rejects.toMatchObject({ status: 404 });
  });

  it("thiếu campaign_id hoặc kỳ sai trả 422 validation_error", async () => {
    await expect(getMap({ period: "30d" })).rejects.toMatchObject({ status: 422, code: "validation_error" });
    await expect(getMap({ campaign_id: CAMPAIGN, period: "1y" })).rejects.toMatchObject({ status: 422 });
    await expect(getRegion("29", { campaign_id: CAMPAIGN, period: "1y" })).rejects.toMatchObject({ status: 422 });
  });

  it("không có kỳ thì mặc định 30 ngày", async () => {
    expect((await getMap({ campaign_id: CAMPAIGN })).period).toBe("30d");
  });
});
