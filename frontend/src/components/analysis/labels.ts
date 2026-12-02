/**
 * Nhãn tiếng Việt cho các enum của kết quả phân tích (kiro.md §7, D10).
 * Giá trị enum giữ nguyên tiếng Anh snake_case, chỉ nhãn hiển thị là tiếng Việt.
 */
import type { Schemas } from "@/services/api";

export type AnalysisStatus = Schemas["AnalysisStatus"];
export type ScenarioFamily = Schemas["ScenarioFamily"];
export type EntityType = Schemas["EntityType"];
export type BlocklistStatus = Schemas["BlocklistStatus"];

/** Chữ nhãn trạng thái do đặc tả T-08 chốt, không diễn đạt lại. */
export const ANALYSIS_STATUS_LABEL: Record<AnalysisStatus, string> = {
  known_campaign: "Khớp với chiến dịch đã ghi nhận",
  known_campaign_variant: "Giống chiến dịch đã biết nhưng có điểm khác",
  novel_candidate: "Có dấu hiệu đáng ngờ, chưa khớp chiến dịch nào (cần xem xét)",
  insufficient_evidence: "Chưa đủ thông tin để kết luận",
};

export const SCENARIO_LABEL: Record<ScenarioFamily, string> = {
  fake_recruitment: "Tuyển dụng giả mạo",
  bank_or_authority_impersonation: "Mạo danh ngân hàng hoặc cơ quan chức năng",
  investment_scam: "Lừa đảo đầu tư",
  loan_scam: "Lừa đảo cho vay",
  advance_fee: "Lừa đảo thu phí trước",
  phishing_link: "Liên kết giả mạo",
  other_scam: "Kịch bản lừa đảo khác",
  none_detected: "Không phát hiện kịch bản lừa đảo",
};

export const ENTITY_TYPE_LABEL: Record<EntityType, string> = {
  url: "Đường dẫn",
  domain: "Tên miền",
  phone: "Số điện thoại",
  bank_account: "Tài khoản ngân hàng",
};

export const BLOCKLIST_LABEL: Record<BlocklistStatus, string> = {
  reported: "Đã có báo cáo trong Blocklist",
  pending_verification: "Đang chờ xác minh",
  no_report_found: "Chưa ghi nhận báo cáo",
};

/** Câu bắt buộc đi kèm `no_report_found` (kiro.md §4 mục 4). */
export const NO_REPORT_NOTE = "Chưa ghi nhận không có nghĩa là an toàn.";

/** Thông điệp cho báo cáo `failed`, theo `error.code` (docs/contracts/examples/error_*.json). */
export const FAILED_REPORT_MESSAGE: Record<string, string> = {
  analysis_timeout: "Phân tích mất quá 90 giây nên đã dừng. Bạn có thể thử lại.",
  provider_unavailable: "Dịch vụ phân tích tạm thời không khả dụng. Vui lòng thử lại sau ít phút.",
  rate_limited: "Bạn gửi quá nhiều yêu cầu trong thời gian ngắn. Hãy đợi ít phút rồi thử lại.",
  service_not_configured: "Dịch vụ phân tích chưa được cấu hình trên máy chủ. Vui lòng thử lại sau.",
  internal_error: "Máy chủ gặp lỗi khi phân tích. Vui lòng thử lại sau.",
};

export const FAILED_REPORT_FALLBACK = "Không phân tích được nội dung này. Bạn có thể chỉnh lại bằng chứng và thử lại.";

/** D1: nội dung không có dấu hiệu lừa đảo được trả `insufficient_evidence`, rủi ro thấp, `none_detected`. */
export function isNoScamDetected(result: Schemas["AnalysisResult"]): boolean {
  return (
    result.analysis_status === "insufficient_evidence" &&
    result.risk_level === "low" &&
    result.scenario_family === "none_detected"
  );
}
