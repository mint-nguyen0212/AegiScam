/**
 * Nhãn tiếng Việt và định dạng ngày cho màn hình Ổ dịch (D10). Giá trị enum giữ nguyên tiếng Anh
 * snake_case, chỉ nhãn hiển thị là tiếng Việt. Nhãn kịch bản dùng chung với màn hình Phân tích.
 */
import { SCENARIO_LABEL, type ScenarioFamily } from "@/components/analysis/labels";
import type { Schemas } from "@/services/api";

export type AudienceGroup = Schemas["AudienceGroup"];
export type OutbreakPeriod = "7d" | "30d" | "90d" | "all";

export { SCENARIO_LABEL };
export type { ScenarioFamily };

export const AUDIENCE_LABEL: Record<AudienceGroup, string> = {
  student: "Học sinh, sinh viên",
  office_worker: "Nhân viên văn phòng",
  elderly: "Người lớn tuổi",
  jobseeker: "Người tìm việc",
  small_business: "Tiểu thương, hộ kinh doanh",
  other: "Nhóm khác",
};

/** Thứ tự hiển thị trong ô chọn. */
export const AUDIENCE_OPTIONS: readonly AudienceGroup[] = [
  "student",
  "office_worker",
  "elderly",
  "jobseeker",
  "small_business",
  "other",
];

/** `none_detected` là nhãn "không phải lừa đảo", không bao giờ là kịch bản của một campaign, nên không có trong bộ lọc. */
export const SCENARIO_OPTIONS: readonly ScenarioFamily[] = [
  "fake_recruitment",
  "bank_or_authority_impersonation",
  "investment_scam",
  "loan_scam",
  "advance_fee",
  "phishing_link",
  "other_scam",
];

export const DEFAULT_PERIOD: OutbreakPeriod = "30d";

export const PERIOD_OPTIONS: readonly { value: OutbreakPeriod; label: string; phrase: string }[] = [
  { value: "7d", label: "7 ngày gần nhất", phrase: "7 ngày gần nhất" },
  { value: "30d", label: "30 ngày gần nhất", phrase: "30 ngày gần nhất" },
  { value: "90d", label: "90 ngày gần nhất", phrase: "90 ngày gần nhất" },
  { value: "all", label: "Tất cả thời gian", phrase: "toàn bộ thời gian có dữ liệu" },
];

export function periodPhrase(period: OutbreakPeriod): string {
  return PERIOD_OPTIONS.find((item) => item.value === period)?.phrase ?? "khoảng thời gian đã chọn";
}

const dateFormat = new Intl.DateTimeFormat("vi-VN", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  timeZone: "Asia/Ho_Chi_Minh",
});

/** Ngày theo giờ Việt Nam. Chuỗi không đọc được thì trả lại nguyên văn để không mất thông tin. */
export function formatDate(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? iso : dateFormat.format(date);
}

const numberFormat = new Intl.NumberFormat("vi-VN");

export function formatNumber(value: number): string {
  return numberFormat.format(value);
}

export const COUNT_HIDDEN_TEXT = "Chưa đủ dữ liệu để công bố số lượng";

/** Ghi chú đầu danh sách (kiro.md §4 mục 10 và 12). */
export const OUTBREAK_NOTE =
  "Bộ lọc thời gian chọn các chiến dịch có ghi nhận gần nhất trong khoảng đó. Số liệu là các lượt báo cáo hệ thống " +
  "ghi nhận cho từng chiến dịch trong khoảng ngày ghi trên thẻ, không phải toàn bộ vụ lừa đảo ngoài thực tế. " +
  "Số lượng chỉ được công bố khi có từ 5 người báo cáo độc lập trở lên.";

/** Ghi chú ở trang chi tiết chiến dịch. */
export const CAMPAIGN_NOTE =
  "Chiến dịch này chỉ gồm các lượt báo cáo hệ thống ghi nhận, không phản ánh toàn bộ các vụ lừa đảo cùng kiểu " +
  "ngoài thực tế. AI và dữ liệu cộng đồng hỗ trợ nhận diện, không thay thế việc xác minh của bạn.";
