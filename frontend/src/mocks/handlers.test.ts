import blocklistNoReport from "@examples/blocklist_no_report_found.json";
import outbreakList from "@examples/outbreak_list.json";
import reportCompleted from "@examples/report_completed_known_campaign.json";

import { apiRequest, buildAnalyzeForm } from "@/services/api";

describe("handler MSW dùng ví dụ contract", () => {
  it("POST /api/reports/analyze trả 202 và report_id", async () => {
    const accepted = await apiRequest<{ report_id: string; status: string }>("/api/reports/analyze", {
      method: "POST",
      body: buildAnalyzeForm({ text: "Tin nhắn mẫu" }),
    });
    expect(accepted.status).toBe("processing");
    expect(accepted.report_id).toEqual(expect.any(String));
  });

  it("GET report đã biết trả đúng ví dụ completed", async () => {
    const report = await apiRequest(`/api/reports/${reportCompleted.report_id}`);
    expect(report).toEqual(reportCompleted);
  });

  it("GET report lạ trả lỗi D11 report_not_found", async () => {
    await expect(apiRequest("/api/reports/00000000-0000-4000-8000-000000000000")).rejects.toMatchObject({
      code: "report_not_found",
      status: 404,
    });
  });

  it("tra cứu giá trị lạ trả no_report_found kèm disclaimer, lặp lại đúng giá trị đã nhập", async () => {
    const result = await apiRequest("/api/blocklist/lookup", { query: { type: "phone", value: "0900 000 999" } });
    expect(result).toEqual({
      ...blocklistNoReport,
      type: "phone",
      entity_type: "phone",
      normalized_value: "0900000999",
      display_value: "0900000999",
    });
    expect(blocklistNoReport.disclaimer.toLowerCase()).toContain("chưa có báo cáo không có nghĩa là an toàn");
  });

  it.each([
    ["url", "congtac-reported.example", "reported"],
    ["phone", "0900000002", "pending_verification"],
    ["bank_account", "123456780001", "reported"],
  ])("tra cứu %s %s trả trạng thái %s", async (type, value, status) => {
    const result = await apiRequest<{ status: string }>("/api/blocklist/lookup", { query: { type, value } });
    expect(result.status).toBe(status);
  });

  it.each([
    ["phone", "0900000422", 422, "invalid_phone"],
    ["url", "ten-invalid.example", 422, "invalid_url"],
    ["bank_account", "123456780429", 429, "rate_limited"],
    ["phone", "0900000500", 500, "internal_error"],
  ])("tra cứu %s %s trả lỗi %i %s theo D11", async (type, value, status, code) => {
    await expect(apiRequest("/api/blocklist/lookup", { query: { type, value } })).rejects.toMatchObject({
      status,
      code,
    });
  });

  it("tra cứu thiếu hoặc sai type trả 422 validation_error", async () => {
    await expect(apiRequest("/api/blocklist/lookup", { query: { type: "email", value: "a" } })).rejects.toMatchObject({
      status: 422,
      code: "validation_error",
    });
  });

  it("danh sách ổ dịch là dữ liệu mẫu", async () => {
    const page = await apiRequest<typeof outbreakList>("/api/outbreaks");
    expect(page.items.length).toBeGreaterThan(0);
    expect(page.items.every((item) => item.is_sample)).toBe(true);
  });
});
