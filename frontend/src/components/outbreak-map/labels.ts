/**
 * Nhãn và câu chữ của bản đồ Ổ dịch (D10, T-13F). Dùng "người báo cáo khác nhau (ước tính theo thiết bị)"
 * cho số chính và "lượt báo cáo hệ thống ghi nhận" cho số phụ. Không dùng "ca" hay "vụ".
 */
import { periodPhrase } from "@/components/outbreaks/labels";
import type { OutbreakMapPeriod } from "@/services/queries";

export const MAP_PERIOD_DEFAULT: OutbreakMapPeriod = "30d";

/** Nhãn ngắn cho nhóm nút chọn kỳ. */
export const MAP_PERIOD_OPTIONS: readonly { value: OutbreakMapPeriod; label: string }[] = [
  { value: "7d", label: "7 ngày" },
  { value: "30d", label: "30 ngày" },
  { value: "90d", label: "90 ngày" },
  { value: "all", label: "Tất cả" },
];

export function isMapPeriod(value: string | null | undefined): value is OutbreakMapPeriod {
  return MAP_PERIOD_OPTIONS.some((option) => option.value === value);
}

/** Giá trị trên URL không hợp lệ thì dùng mặc định 30 ngày. */
export function parseMapPeriod(value: string | null | undefined): OutbreakMapPeriod {
  return isMapPeriod(value) ? value : MAP_PERIOD_DEFAULT;
}

/** Diễn đạt kỳ thành chữ để đặt trong câu, ví dụ "30 ngày gần nhất" hoặc "toàn bộ thời gian có dữ liệu". */
export function describePeriod(period: OutbreakMapPeriod): string {
  return periodPhrase(period);
}

export const REPORTERS_LABEL = "Người báo cáo khác nhau (ước tính theo thiết bị)";
export const REPORT_TOTAL_LABEL = "Lượt báo cáo hệ thống ghi nhận";
export const LAST_REPORTED_LABEL = "Thời điểm ghi nhận gần nhất";
export const PERIOD_LABEL = "Khoảng thời gian";

export const HIDDEN_HEADLINE = "Chưa đủ dữ liệu để công bố số lượng.";
export const HIDDEN_EXPLANATION =
  "Số liệu của một tỉnh/thành chỉ hiện khi có ít nhất 5 người báo cáo khác nhau, để không thể suy ra thông tin cá nhân.";

/** Ghi chú giới hạn luôn hiện cạnh bản đồ (kiro.md §4 mục 8, 10, 12). */
export const MAP_LIMITATION =
  "Số liệu chỉ phản ánh các đóng góp có đồng ý của người dùng trên hệ thống, không phải toàn bộ các trường hợp " +
  "thực tế. AI và thống kê chỉ hỗ trợ, không thay thế xác minh.";

export const MAP_BOUNDARY_NOTE = "Đường biên đã được đơn giản hóa, chỉ mang tính minh họa.";
