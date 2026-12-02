/** Đổi lỗi API của `POST /api/assistant/chat` thành thông báo tiếng Việt và hành động UI (T-12). */
import type { ApiError } from "@/services/api";

export type ChatErrorKind =
  | "rate_limited"
  | "session_reset"
  | "report_gone"
  | "retryable"
  | "rejected";

export interface ChatErrorView {
  kind: ChatErrorKind;
  message: string;
  /** Cho phép gửi lại đúng tin nhắn vừa gửi. */
  canRetry: boolean;
}

function retryAfterSeconds(error: ApiError): number | null {
  const value = error.details?.retry_after_seconds;
  return typeof value === "number" && Number.isFinite(value) && value > 0 ? Math.ceil(value) : null;
}

export function describeChatError(error: ApiError): ChatErrorView {
  if (error.status === 429 || error.code === "rate_limited") {
    const seconds = retryAfterSeconds(error);
    return {
      kind: "rate_limited",
      message: `Trợ lý đang quá tải, thử lại sau${seconds ? ` khoảng ${seconds} giây` : ""}.`,
      canRetry: true,
    };
  }
  if (error.status === 409 && error.code === "session_scope_mismatch") {
    return {
      kind: "session_reset",
      message: "Phiên trò chuyện cũ không còn dùng được nên đã bắt đầu một phiên mới. Bạn có thể gửi lại tin nhắn.",
      canRetry: true,
    };
  }
  if (error.status === 404) {
    return {
      kind: "report_gone",
      message: "Báo cáo này không còn nên trợ lý không trả lời được. Hãy phân tích lại nội dung nếu bạn cần hỏi tiếp.",
      canRetry: false,
    };
  }
  if (error.status === 0 || error.status >= 500 || error.code === "unexpected_response") {
    return { kind: "retryable", message: error.message, canRetry: true };
  }
  // 422 validation_error và các lỗi 4xx khác: hiển thị đúng thông điệp của máy chủ, gửi lại cũng không khác.
  return { kind: "rejected", message: error.message, canRetry: false };
}
