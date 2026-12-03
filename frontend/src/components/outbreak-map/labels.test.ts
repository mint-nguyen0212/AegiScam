import {
  HIDDEN_HEADLINE,
  MAP_LIMITATION,
  MAP_PERIOD_OPTIONS,
  REPORTERS_LABEL,
  REPORT_TOTAL_LABEL,
  describePeriod,
  isMapPeriod,
  parseMapPeriod,
} from "./labels";

describe("câu chữ và kỳ của bản đồ", () => {
  it("diễn đạt kỳ thành chữ", () => {
    expect(describePeriod("7d")).toBe("7 ngày gần nhất");
    expect(describePeriod("30d")).toBe("30 ngày gần nhất");
    expect(describePeriod("90d")).toBe("90 ngày gần nhất");
    expect(describePeriod("all")).toBe("toàn bộ thời gian có dữ liệu");
  });

  it("có bốn lựa chọn kỳ theo thứ tự 7, 30, 90 ngày và tất cả", () => {
    expect(MAP_PERIOD_OPTIONS.map((option) => option.value)).toEqual(["7d", "30d", "90d", "all"]);
    expect(MAP_PERIOD_OPTIONS.map((option) => option.label)).toEqual(["7 ngày", "30 ngày", "90 ngày", "Tất cả"]);
  });

  it("kỳ không hợp lệ trên URL quay về mặc định 30 ngày", () => {
    expect(parseMapPeriod("7d")).toBe("7d");
    expect(parseMapPeriod("all")).toBe("all");
    expect(parseMapPeriod("1y")).toBe("30d");
    expect(parseMapPeriod("")).toBe("30d");
    expect(parseMapPeriod(null)).toBe("30d");
    expect(isMapPeriod("90d")).toBe(true);
    expect(isMapPeriod("weekly")).toBe(false);
  });

  it("không dùng cách nói 'ca' hay 'vụ' và nêu rõ giới hạn", () => {
    const text = [HIDDEN_HEADLINE, MAP_LIMITATION, REPORTERS_LABEL, REPORT_TOTAL_LABEL].join(" ");
    expect(text).not.toMatch(/\b(ca|vụ)\b/i);
    expect(MAP_LIMITATION).toContain("không thay thế xác minh");
    expect(MAP_LIMITATION).toContain("có đồng ý");
    expect(REPORTERS_LABEL).toContain("ước tính theo thiết bị");
  });
});
