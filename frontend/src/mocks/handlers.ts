/**
 * Handler MSW dựa trên ví dụ contract trong `docs/contracts/examples/` (import qua alias `@examples`).
 * Chỉ dùng trong dev và test. Không sửa nội dung ví dụ ở đây: mọi dữ liệu mẫu phải khớp contract.
 */
import { http, HttpResponse } from "msw";

import { analysisHandlers } from "./analysis-handlers";
import { assistantHandlers } from "./assistant-handlers";
import { outbreakHandlers } from "./outbreak-handlers";

import blocklistNoReport from "@examples/blocklist_no_report_found.json";
import blocklistPending from "@examples/blocklist_pending_verification.json";
import blocklistReported from "@examples/blocklist_reported.json";
import chatResponse from "@examples/assistant_chat_response.json";
import contributeReceived from "@examples/contribute_response_received.json";
import errorInternal from "@examples/error_internal_error.json";
import errorInvalidBankAccount from "@examples/error_invalid_bank_account.json";
import errorInvalidPhone from "@examples/error_invalid_phone.json";
import errorInvalidUrl from "@examples/error_invalid_url.json";
import errorRateLimited from "@examples/error_rate_limited.json";
import errorReportNotFound from "@examples/error_report_not_found.json";
import errorValidation from "@examples/error_validation_error.json";
import knowledgeTopic from "@examples/knowledge_topic.json";
import knowledgeTopics from "@examples/knowledge_topics.json";
import outbreakDetail from "@examples/outbreak_campaign_detail.json";
import outbreakList from "@examples/outbreak_list.json";
import outbreakMap from "@examples/outbreak_map.json";
import reportAccepted from "@examples/report_accepted.json";
import reportCompleted from "@examples/report_completed_known_campaign.json";

const api = (path: string) => `*${path}`;

type LookupKind = "url" | "phone" | "bank_account";

const lookupEntityType: Record<LookupKind, string> = {
  url: "domain",
  phone: "phone",
  bank_account: "bank_account",
};

const lookupInvalidErrors: Record<
  LookupKind,
  typeof errorInvalidUrl | typeof errorInvalidPhone | typeof errorInvalidBankAccount
> = {
  url: errorInvalidUrl,
  phone: errorInvalidPhone,
  bank_account: errorInvalidBankAccount,
};

/** Chuẩn hóa tối giản cho mock (backend thật dùng `normalizers.py`): đủ để phản hồi lặp lại đúng giá trị người dùng nhập. */
function mockNormalize(type: LookupKind, raw: string): string {
  const text = raw.trim().toLowerCase();
  if (type === "url") {
    const rest = text.replace(/^[a-z][a-z0-9+.-]*:\/\//, "").replace(/^www\./, "");
    return (rest.split(/[/?#]/, 1)[0] ?? "").replace(/:\d+$/, "").replace(/\.+$/, "");
  }
  const compact = text.replace(/[\s.\-()]/g, "");
  return type === "phone" && compact.startsWith("+84") ? `0${compact.slice(3)}` : compact;
}

/**
 * Kịch bản demo cho tra cứu Blocklist trong dev/test, chọn theo giá trị đã chuẩn hóa:
 * - chứa "reported" hoặc kết thúc bằng 0001: đã có báo cáo (ví dụ blocklist_reported.json)
 * - chứa "pending" hoặc kết thúc bằng 0002: chờ xác minh (ví dụ blocklist_pending_verification.json)
 * - chứa "invalid" hoặc kết thúc bằng 0422: 422 `invalid_*` theo loại
 * - chứa "ratelimit" hoặc kết thúc bằng 0429: 429 `rate_limited`
 * - chứa "servererror" hoặc kết thúc bằng 0500: 500 `internal_error`
 * - còn lại: chưa ghi nhận báo cáo (ví dụ blocklist_no_report_found.json)
 * Phần số liệu lấy từ ví dụ contract, chỉ thay `type`, `entity_type` và giá trị để khớp điều người dùng nhập.
 */
function lookupResponse(type: LookupKind, rawValue: string): Response {
  const value = mockNormalize(type, rawValue);
  const is = (word: string, suffix: string) => value.includes(word) || value.endsWith(suffix);
  if (is("invalid", "0422")) return HttpResponse.json(lookupInvalidErrors[type], { status: 422 });
  if (is("ratelimit", "0429")) return HttpResponse.json(errorRateLimited, { status: 429 });
  if (is("servererror", "0500")) return HttpResponse.json(errorInternal, { status: 500 });
  const base = is("reported", "0001")
    ? blocklistReported
    : is("pending", "0002")
      ? blocklistPending
      : blocklistNoReport;
  return HttpResponse.json({
    ...base,
    type,
    entity_type: lookupEntityType[type],
    normalized_value: value,
    display_value: value,
  });
}

export const handlers = [
  // Luồng Phân tích có trạng thái (processing → completed), đứng trước để ghi đè handler tĩnh bên dưới.
  ...analysisHandlers,
  // Trợ lý hỏi đáp, Đóng góp và các báo cáo thật để trình diễn hai khối này (T-12).
  ...assistantHandlers,
  // Ổ dịch có lọc, phân trang và 404 (T-11); đứng trước hai handler tĩnh `/api/outbreaks` bên dưới.
  ...outbreakHandlers,

  http.get(api("/health"), () => HttpResponse.json({ status: "ok", ai_mode: "stub", db: "ok" })),

  http.post(api("/api/reports/analyze"), () => HttpResponse.json(reportAccepted, { status: 202 })),

  http.get(api("/api/reports/:reportId"), ({ params }) => {
    if (params.reportId === reportCompleted.report_id || params.reportId === reportAccepted.report_id) {
      return HttpResponse.json(reportCompleted);
    }
    return HttpResponse.json(errorReportNotFound, { status: 404 });
  }),

  http.get(api("/api/blocklist/lookup"), ({ request }) => {
    const params = new URL(request.url).searchParams;
    const type = params.get("type");
    if (type !== "url" && type !== "phone" && type !== "bank_account") {
      return HttpResponse.json(errorValidation, { status: 422 });
    }
    return lookupResponse(type, params.get("value") ?? "");
  }),

  http.get(api("/api/outbreaks"), () => HttpResponse.json(outbreakList)),
  http.get(api("/api/outbreaks/map"), () => HttpResponse.json(outbreakMap)),
  http.get(api("/api/outbreaks/campaigns/:campaignId"), () => HttpResponse.json(outbreakDetail)),
  http.get(api("/api/knowledge/topics"), () => HttpResponse.json(knowledgeTopics)),
  http.get(api("/api/knowledge/topics/:slug"), () => HttpResponse.json(knowledgeTopic)),
  http.post(api("/api/assistant/chat"), () => HttpResponse.json(chatResponse)),
  http.post(api("/api/reports/:reportId/contribute"), () => HttpResponse.json(contributeReceived)),
];
