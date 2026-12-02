import {
  filtersToQuery,
  filtersToSearch,
  hasActiveFilters,
  PAGE_SIZE,
  parseFilters,
  sanitizeSearch,
} from "./filters";

const parse = (search: string) => parseFilters(new URLSearchParams(search));

describe("bộ lọc Ổ dịch trên URL", () => {
  it("URL trống dùng mặc định: 30 ngày, không lọc, trang 1", () => {
    expect(parse("")).toEqual({ period: "30d", scenario: null, group: null, page: 1 });
  });

  it("đọc đủ bốn tham số hợp lệ", () => {
    expect(parse("period=all&scenario=loan_scam&group=elderly&page=3")).toEqual({
      period: "all",
      scenario: "loan_scam",
      group: "elderly",
      page: 3,
    });
  });

  it.each([
    "period=1y",
    "period=",
    "scenario=khong-co",
    "scenario=none_detected",
    "group=alien",
    "page=0",
    "page=-2",
    "page=abc",
    "page=1.5",
    "page=99999999999",
  ])("giá trị sai (%s) bị bỏ qua, về mặc định", (search) => {
    expect(parse(search)).toEqual({ period: "30d", scenario: null, group: null, page: 1 });
  });

  it("một tham số sai không làm mất các tham số đúng", () => {
    expect(parse("period=bad&scenario=advance_fee&page=2")).toEqual({
      period: "30d",
      scenario: "advance_fee",
      group: null,
      page: 2,
    });
  });

  it("dựng query gọn, bỏ giá trị mặc định", () => {
    expect(filtersToSearch({ period: "30d", scenario: null, group: null, page: 1 })).toBe("");
    expect(filtersToSearch({ period: "7d", scenario: "phishing_link", group: "student", page: 2 })).toBe(
      "?period=7d&scenario=phishing_link&group=student&page=2",
    );
  });

  it("tham số gửi API luôn có period và page_size, bỏ qua lọc rỗng", () => {
    expect(filtersToQuery({ period: "30d", scenario: null, group: "other", page: 2 })).toEqual({
      period: "30d",
      scenario: null,
      group: "other",
      page: 2,
      page_size: PAGE_SIZE,
    });
  });

  it("nhận biết bộ lọc đang bật (trang không tính)", () => {
    expect(hasActiveFilters(parse("page=4"))).toBe(false);
    expect(hasActiveFilters(parse("period=90d"))).toBe(true);
    expect(hasActiveFilters(parse("scenario=loan_scam"))).toBe(true);
  });

  it("sanitizeSearch chỉ giữ giá trị hợp lệ và bỏ mọi thứ khác", () => {
    expect(sanitizeSearch("?period=7d&evil=<script>&scenario=x")).toBe("?period=7d");
    expect(sanitizeSearch(undefined)).toBe("");
    expect(sanitizeSearch(42)).toBe("");
  });
});
