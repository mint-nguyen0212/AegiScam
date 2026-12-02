/**
 * Đổi `ApiError` của `GET /api/blocklist/lookup` thành nội dung tiếng Việt cho người dùng.
 * Mã lỗi theo D11. Backend thật trả 422 với `invalid_url`, `invalid_phone`, `invalid_bank_account`
 * khi giá trị sai định dạng (`backend/app/api/blocklist.py`), và `validation_error` khi tham số thiếu hoặc quá dài.
 */
import type { ApiError } from "@/services/api";
import type { LookupType } from "./lookup-config";
import { INVALID_MESSAGES } from "./validation";

export interface LookupErrorView {
  /** `field`: lỗi của giá trị nhập, hiển thị ngay dưới ô nhập. `retry`: lỗi hệ thống, hiển thị khối lỗi kèm nút Thử lại. */
  kind: "field" | "retry";
  title: string;
  description: string;
}

const INVALID_CODE_TO_TYPE: Record<string, LookupType> = {
  invalid_url: "url",
  invalid_phone: "phone",
  invalid_bank_account: "bank_account",
};

function retryAfterSeconds(error: ApiError): number | null {
  const value = error.details?.retry_after_seconds;
  return typeof value === "number" && Number.isFinite(value) && value > 0 ? Math.ceil(value) : null;
}

export function describeLookupError(error: ApiError): LookupErrorView {
  const invalidType = INVALID_CODE_TO_TYPE[error.code];
  if (invalidType) {
    return { kind: "field", title: "Giá trị chưa đúng định dạng", description: INVALID_MESSAGES[invalidType] };
  }
  if (error.status === 422) {
    return {
      kind: "field",
      title: "Giá trị chưa hợp lệ",
      description: "Kiểm tra lại loại đã chọn và giá trị nhập (tối đa 500 ký tự) rồi thử lại.",
    };
  }
  if (error.status === 429 || error.code === "rate_limited") {
    const seconds = retryAfterSeconds(error);
    return {
      kind: "retry",
      title: "Bạn tra cứu quá nhanh",
      description: seconds
        ? `Vui lòng đợi khoảng ${seconds} giây rồi thử lại.`
        : "Vui lòng đợi ít phút rồi thử lại.",
    };
  }
  if (error.code === "network_error") {
    return {
      kind: "retry",
      title: "Không kết nối được máy chủ",
      description: "Kiểm tra kết nối mạng của bạn rồi thử lại.",
    };
  }
  if (error.status === 503 || error.code === "service_not_configured") {
    return {
      kind: "retry",
      title: "Dịch vụ tra cứu chưa sẵn sàng",
      description: "Hệ thống đang bảo trì hoặc chưa kết nối được dữ liệu. Vui lòng thử lại sau ít phút.",
    };
  }
  if (error.status >= 500 || error.code === "unexpected_response") {
    return {
      kind: "retry",
      title: "Máy chủ đang gặp sự cố",
      description: "Chưa tra cứu được lúc này. Vui lòng thử lại sau ít phút.",
    };
  }
  return {
    kind: "retry",
    title: "Không tra cứu được",
    description: "Đã có lỗi khi tra cứu. Vui lòng thử lại.",
  };
}
