import outbreakList from "@examples/outbreak_list.json";

import { apiRequest } from "@/services/api";
import type { CampaignDetail, OutbreakPage } from "@/services/queries";

import { outbreakSamples, SAMPLE_COUNT } from "./outbreak-handlers";

const list = (query: Record<string, string | number>) => apiRequest<OutbreakPage>("/api/outbreaks", { query });

describe("handler MSW Ổ dịch", () => {
  it("tập mẫu có hai mục đầu từ ví dụ contract, mọi mục là dữ liệu mẫu đã duyệt, sắp theo last_seen giảm dần", () => {
    expect(outbreakSamples).toHaveLength(SAMPLE_COUNT);
    expect(outbreakSamples.slice(0, 2).map((item) => item.id)).toEqual(outbreakList.items.map((item) => item.id));
    expect(outbreakSamples.every((item) => item.is_sample && item.status === "approved")).toBe(true);
    const times = outbreakSamples.map((item) => new Date(item.last_seen).getTime());
    expect(times).toEqual([...times].sort((a, b) => b - a));
  });

  it("có cả mục count_hidden=true (report_count null) lẫn mục hiện số từ 5 trở lên", () => {
    const hidden = outbreakSamples.filter((item) => item.count_hidden);
    expect(hidden.length).toBeGreaterThan(0);
    expect(hidden.every((item) => item.report_count === null)).toBe(true);
    const visible = outbreakSamples.filter((item) => !item.count_hidden);
    expect(visible.every((item) => (item.report_count ?? 0) >= 5)).toBe(true);
  });

  it("mặc định period=30d, page=1, page_size=20", async () => {
    const page = await list({});
    expect(page.page).toBe(1);
    expect(page.page_size).toBe(20);
    expect(page.total).toBe(12);
  });

  it.each([
    ["7d", 3],
    ["30d", 12],
    ["90d", 36],
    ["all", SAMPLE_COUNT],
  ])("period=%s trả %i chiến dịch", async (period, total) => {
    expect((await list({ period })).total).toBe(total);
  });

  it("phân trang theo page và page_size, mục cuối trang cuối đủ số dư", async () => {
    const last = await list({ period: "all", page: 4, page_size: 12 });
    expect(last.items).toHaveLength(SAMPLE_COUNT - 36);
    expect(last.total).toBe(SAMPLE_COUNT);
    expect((await list({ period: "all", page: 9, page_size: 12 })).items).toEqual([]);
  });

  it("lọc theo scenario và group", async () => {
    const byScenario = await list({ period: "all", scenario: "loan_scam", page_size: 100 });
    expect(byScenario.items.length).toBeGreaterThan(0);
    expect(byScenario.items.every((item) => item.scenario_family === "loan_scam")).toBe(true);
    const byGroup = await list({ period: "all", group: "elderly", page_size: 100 });
    expect(byGroup.items.length).toBeGreaterThan(0);
    expect(byGroup.items.every((item) => item.audience_groups?.includes("elderly"))).toBe(true);
  });

  it.each([
    [{ period: "1y" }, "period"],
    [{ scenario: "none_detected" }, "scenario"],
    [{ group: "alien" }, "group"],
    [{ page: 0 }, "page"],
    [{ page_size: 101 }, "page_size"],
  ])("tham số sai %j trả 422 validation_error", async (query, field) => {
    await expect(list(query)).rejects.toMatchObject({ status: 422, code: "validation_error", details: { field } });
  });

  it("chi tiết khớp mục trong danh sách và có đủ phần nội dung", async () => {
    const [first] = outbreakSamples;
    const detail = await apiRequest<CampaignDetail>(`/api/outbreaks/campaigns/${first!.id}`);
    expect(detail).toMatchObject({ id: first!.id, title: first!.title, is_sample: true, status: "approved" });
    expect(detail.timeline?.length).toBeGreaterThan(0);
    expect(detail.related_entities?.length).toBeGreaterThan(0);
  });

  it("id lạ trả 404 not_found theo D11", async () => {
    await expect(apiRequest("/api/outbreaks/campaigns/khong-co")).rejects.toMatchObject({
      status: 404,
      code: "not_found",
    });
  });
});
