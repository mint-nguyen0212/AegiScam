import type { RegionStats } from "@/services/queries";

/**
 * Ô chỉ hiện số khi không bị ẩn VÀ có số. Backend đã bảo đảm, client kiểm lại để không bao giờ hiện số của
 * ô đang `count_hidden`, kể cả khi API lỡ gửi kèm.
 */
export function isStatsVisible(stats: RegionStats): boolean {
  return !stats.count_hidden && typeof stats.reporter_count === "number";
}