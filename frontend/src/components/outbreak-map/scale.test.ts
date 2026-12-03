import type { MapRegion } from "@/services/queries";

import { BUCKET_COLORS, BUCKET_COUNT, buildColorScale, rankRegions } from "./scale";

describe("thang màu phân vị 5 bậc", () => {
  it("có đúng 5 màu hồng, không có đỏ/cam/xanh của mức rủi ro", () => {
    expect(BUCKET_COLORS).toHaveLength(BUCKET_COUNT);
    for (const color of BUCKET_COLORS) {
      const [r, g, b] = [1, 3, 5].map((index) => Number.parseInt(color.slice(index, index + 2), 16)) as [
        number,
        number,
        number,
      ];
      // Hồng/tím: kênh đỏ luôn lớn hơn kênh xanh lục, kênh xanh lam lớn hơn xanh lục. Đỏ rủi ro #EF4444 thì g ≈ b.
      expect(r).toBeGreaterThan(g);
      expect(b).toBeGreaterThanOrEqual(g);
    }
    expect(BUCKET_COLORS).not.toContain("#ef4444");
    expect(BUCKET_COLORS).not.toContain("#f59e0b");
    expect(BUCKET_COLORS).not.toContain("#22c55e");
  });

  it("chia đều các ô ra 5 bậc, số lớn hơn thì bậc không thấp hơn", () => {
    const values = Array.from({ length: 25 }, (_, index) => 5 + index * 3);
    const scale = buildColorScale(values);
    const counts = [0, 0, 0, 0, 0];
    let previous = 0;
    for (const value of values) {
      const bucket = scale.bucketOf(value);
      expect(bucket).toBeGreaterThanOrEqual(previous);
      previous = bucket;
      counts[bucket] = (counts[bucket] ?? 0) + 1;
    }
    expect(scale.bucketOf(5)).toBe(0);
    expect(scale.bucketOf(77)).toBe(4);
    for (const count of counts) expect(count).toBe(5);
  });

  it("giá trị bằng nhau luôn cùng bậc", () => {
    const scale = buildColorScale([5, 5, 5, 5, 40, 40, 90]);
    expect(scale.bucketOf(5)).toBe(0);
    expect(scale.bucketOf(40)).toBe(scale.bucketOf(40));
    expect(scale.bucketOf(90)).toBe(4);
  });

  it("chỉ có một giá trị khác nhau thì dùng bậc giữa", () => {
    const scale = buildColorScale([12, 12, 12]);
    expect(scale.bucketOf(12)).toBe(2);
  });

  it("một ô duy nhất dùng bậc giữa, không có ô nào thì không lỗi", () => {
    expect(buildColorScale([30]).bucketOf(30)).toBe(2);
    const empty = buildColorScale([]);
    expect(empty.ranges.every((range) => range === null)).toBe(true);
    expect(empty.bucketOf(10)).toBe(2);
  });

  it("hai giá trị: thấp nhất bậc 0, cao nhất bậc 4", () => {
    const scale = buildColorScale([7, 70]);
    expect(scale.bucketOf(7)).toBe(0);
    expect(scale.bucketOf(70)).toBe(4);
  });

  it("khoảng giá trị của mỗi bậc nằm trong dữ liệu thật và không chồng nhau", () => {
    const values = [5, 6, 9, 12, 20, 21, 33, 40, 41, 58, 80, 83];
    const scale = buildColorScale(values);
    let lastMax = -Infinity;
    for (const range of scale.ranges) {
      if (!range) continue;
      expect(values).toContain(range.min);
      expect(values).toContain(range.max);
      expect(range.min).toBeGreaterThan(lastMax);
      lastMax = range.max;
    }
  });

  it("bỏ qua giá trị không hữu hạn", () => {
    const scale = buildColorScale([Number.NaN, 10, 20]);
    expect(scale.bucketOf(10)).toBe(0);
    expect(scale.bucketOf(20)).toBe(4);
  });
});

function region(code: string, name: string, count: number | null, hidden = count === null): MapRegion {
  return { code, name, reporter_count: count, count_hidden: hidden };
}

describe("xếp hạng các tỉnh", () => {
  it("xếp giảm dần, hòa cùng hạng và hạng kế tiếp nhảy cách, hòa thì theo tên tiếng Việt", () => {
    const { visible } = rankRegions([
      region("1", "Bắc Ninh", 53),
      region("2", "An Giang", 53),
      region("3", "Khánh Hòa", 83),
      region("4", "Đà Nẵng", 44),
    ]);
    expect(visible.map((item) => [item.name, item.reporterCount, item.rank])).toEqual([
      ["Khánh Hòa", 83, 1],
      ["An Giang", 53, 2],
      ["Bắc Ninh", 53, 2],
      ["Đà Nẵng", 44, 4],
    ]);
  });

  it("ô bị ẩn chỉ giữ mã và tên, kể cả khi API lỡ gửi kèm số", () => {
    const { visible, hidden } = rankRegions([
      region("1", "Hà Nội", 7777, true),
      region("2", "Huế", null),
      region("3", "Cần Thơ", 12),
    ]);
    expect(visible.map((item) => item.name)).toEqual(["Cần Thơ"]);
    expect(hidden).toEqual([
      { code: "1", name: "Hà Nội" },
      { code: "2", name: "Huế" },
    ]);
    expect(JSON.stringify(hidden)).not.toContain("7777");
  });

  it("ô không bị ẩn nhưng thiếu số cũng không được xếp hạng", () => {
    const { visible, hidden } = rankRegions([{ code: "1", name: "Huế", count_hidden: false }]);
    expect(visible).toHaveLength(0);
    expect(hidden).toHaveLength(1);
  });
});
