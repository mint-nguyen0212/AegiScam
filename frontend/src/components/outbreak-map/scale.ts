/**
 * Thang màu hồng 5 bậc chia theo phân vị (T-13F). Chỉ nhận số của các ô ĐANG HIỆN (backend đã cho phép
 * công bố). Ô bị ẩn hoặc không có dữ liệu không đi qua đây, nên số của chúng không ảnh hưởng thang màu.
 */
import type { MapRegion } from "@/services/queries";

export const BUCKET_COUNT = 5;
export type Bucket = 0 | 1 | 2 | 3 | 4;

/**
 * Bậc nhạt đến đậm, tăng dần độ sáng trên nền tối. Bậc 3 là hồng thương hiệu `#FB2576`.
 * Không dùng đỏ, cam hay xanh vì đó là màu "mức rủi ro" (docs/DESIGN.md §2).
 */
export const BUCKET_COLORS: readonly string[] = ["#5a1f3f", "#8c2559", "#c3286e", "#fb2576", "#ff8fb8"];

/** Màu "mặt bên" (khối) của bậc, tối hơn màu mặt trên để tạo cảm giác nổi. */
export const BUCKET_SIDE_COLORS: readonly string[] = ["#2e0f20", "#4a1230", "#6a1540", "#8f1049", "#b8456f"];

export interface ColorScale {
  /** Bậc của một giá trị. Giá trị không có trong tập đã dựng thang vẫn nhận bậc gần nhất. */
  bucketOf(value: number): Bucket;
  /** Khoảng giá trị thực tế của từng bậc, `null` nếu không có ô nào rơi vào bậc đó. */
  ranges: ReadonlyArray<{ min: number; max: number } | null>;
}

/**
 * Bậc theo thứ hạng phần trăm: giá trị đứng ở phân vị p (0 đến 1) thuộc bậc `floor(p * 5)`. Giá trị bằng
 * nhau luôn cùng bậc (lấy vị trí xuất hiện đầu tiên). Chỉ có một giá trị khác nhau thì dùng bậc giữa,
 * để một mình một ô không bị tô như "thấp nhất" hay "cao nhất".
 */
export function buildColorScale(values: readonly number[]): ColorScale {
  const sorted = values.filter((value) => Number.isFinite(value)).sort((a, b) => a - b);
  const distinct = new Set(sorted);
  const lookup = new Map<number, Bucket>();
  if (distinct.size === 1) {
    for (const value of distinct) lookup.set(value, 2);
  } else {
    sorted.forEach((value, index) => {
      if (lookup.has(value)) return;
      const percentile = sorted.length > 1 ? index / (sorted.length - 1) : 0;
      lookup.set(value, Math.min(BUCKET_COUNT - 1, Math.floor(percentile * BUCKET_COUNT)) as Bucket);
    });
  }

  const ranges: Array<{ min: number; max: number } | null> = Array.from({ length: BUCKET_COUNT }, () => null);
  for (const [value, bucket] of lookup) {
    const current = ranges[bucket];
    ranges[bucket] = current
      ? { min: Math.min(current.min, value), max: Math.max(current.max, value) }
      : { min: value, max: value };
  }

  const keys = [...lookup.keys()].sort((a, b) => a - b);
  return {
    ranges,
    bucketOf(value) {
      const known = lookup.get(value);
      if (known !== undefined) return known;
      // Giá trị ngoài tập: lấy bậc của giá trị gần nhất.
      let nearest = keys[0];
      for (const key of keys) {
        if (nearest === undefined || Math.abs(key - value) < Math.abs(nearest - value)) nearest = key;
      }
      return (nearest === undefined ? 2 : lookup.get(nearest)) ?? 2;
    },
  };
}

export interface RankedRegions {
  /** Các tỉnh đang hiện, xếp theo số người báo cáo giảm dần, hòa thì theo tên tiếng Việt. */
  visible: Array<{ code: string; name: string; reporterCount: number; rank: number }>;
  /** Các tỉnh bị ẩn hoặc không có số: chỉ giữ mã và tên, không có số. */
  hidden: Array<{ code: string; name: string }>;
}

/** Một ô chỉ "hiện" khi không bị ẩn VÀ có số. Số đi kèm ô bị ẩn bị bỏ, kể cả khi API lỡ trả về. */
export function rankRegions(regions: readonly MapRegion[]): RankedRegions {
  const visible: RankedRegions["visible"] = [];
  const hidden: RankedRegions["hidden"] = [];
  for (const region of regions) {
    if (!region.count_hidden && typeof region.reporter_count === "number") {
      visible.push({ code: region.code, name: region.name, reporterCount: region.reporter_count, rank: 0 });
    } else {
      hidden.push({ code: region.code, name: region.name });
    }
  }
  const byName = (a: { name: string }, b: { name: string }) => a.name.localeCompare(b.name, "vi");
  visible.sort((a, b) => b.reporterCount - a.reporterCount || byName(a, b));
  // Xếp hạng kiểu thi đấu: hòa cùng hạng, hạng kế tiếp nhảy cách (1, 2, 2, 4).
  visible.forEach((item, index) => {
    const previous = visible[index - 1];
    item.rank = previous && previous.reporterCount === item.reporterCount ? previous.rank : index + 1;
  });
  hidden.sort(byName);
  return { visible, hidden };
}
