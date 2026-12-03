/**
 * Handler MSW cho Trợ lý hỏi đáp và Đóng góp ẩn danh (T-12), chỉ dùng trong dev và test.
 * Nối vào `handlers.ts` ngay sau `analysisHandlers`, nên đứng trước các handler tĩnh. Mỗi handler trả `undefined`
 * khi không thuộc phạm vi của nó để handler gốc xử lý.
 *
 * Báo cáo thật (không stub) để xem hai khối, mở thẳng `/phan-tich/<id>`:
 * - `DEMO_REAL_REPORT_ID`: báo cáo `completed`, `is_stub=false`, có một văn bản và một ảnh.
 * - `DEMO_CONTRIBUTED_REPORT_ID`: giống trên, nhưng đóng góp luôn trả 409 `already_contributed`.
 * - `DEMO_CONTRIBUTE_INVALID_REPORT_ID`: đóng góp đồng ý luôn trả 422 `validation_error` (`details.field=region_code`).
 * - `DEMO_CONTRIBUTE_FAILING_REPORT_ID`: đóng góp luôn trả 500 `internal_error`.
 * Báo cáo stub để kiểm chứng hai khối bị ẩn: dùng các id trong `analysis-handlers.ts` (ví dụ contract, `is_stub=true`).
 *
 * Kịch bản chat chọn theo nội dung tin nhắn (không phân biệt hoa thường):
 * - mặc định: trả lời có trích dẫn `evidence_span` (ev_text_01) và `campaign` (ví dụ `assistant_chat_response.json`)
 * - "image": trích dẫn `evidence_span` trỏ tới ảnh `ev_img_01`
 * - "reportref": trích dẫn `evidence_span` có `ref` là `report_id`
 * - "knowledge": thêm trích dẫn `knowledge` (không có liên kết)
 * - "ungrounded": `is_grounded=false`, không có trích dẫn
 * - "ratelimit": 429 `rate_limited` (kèm `retry_after_seconds`)
 * - "mismatch": 409 `session_scope_mismatch` nếu yêu cầu có `session_id` (gửi lại không kèm `session_id` thì thành công)
 * - "servererror": 500 `internal_error`
 * - "notfound": 404 `report_not_found`
 * Mọi nội dung trả lời lấy từ ví dụ contract, không do frontend tự bịa kết quả phân tích.
 */
import { http, HttpResponse } from "msw";

import chatResponse from "@examples/assistant_chat_response.json";
import knownCampaign from "@examples/analysis_known_campaign.json";
import errorAlreadyContributed from "@examples/error_already_contributed.json";
import errorInternal from "@examples/error_internal_error.json";
import errorRateLimited from "@examples/error_rate_limited.json";
import errorReportNotFound from "@examples/error_report_not_found.json";
import errorSessionScopeMismatch from "@examples/error_session_scope_mismatch.json";

const api = (path: string) => `*${path}`;

export const DEMO_REAL_REPORT_ID = "9d1f6a40-3b7c-4e25-8a90-5c2e7d1b0f01";
export const DEMO_CONTRIBUTED_REPORT_ID = "9d1f6a40-3b7c-4e25-8a90-5c2e7d1b0f02";
export const DEMO_CONTRIBUTE_INVALID_REPORT_ID = "9d1f6a40-3b7c-4e25-8a90-5c2e7d1b0f03";
export const DEMO_CONTRIBUTE_FAILING_REPORT_ID = "9d1f6a40-3b7c-4e25-8a90-5c2e7d1b0f04";

const DEMO_IMAGE_EVIDENCE_ID = "ev_img_01";
const IMAGE_PLACEHOLDER =
  "data:image/svg+xml;utf8," +
  encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240"><rect width="240" height="240" fill="#222"/>' +
      '<text x="120" y="125" fill="#ddd" font-size="16" text-anchor="middle">Ảnh mẫu</text></svg>',
  );

const realReportIds = new Set([
  DEMO_REAL_REPORT_ID,
  DEMO_CONTRIBUTED_REPORT_ID,
  DEMO_CONTRIBUTE_INVALID_REPORT_ID,
  DEMO_CONTRIBUTE_FAILING_REPORT_ID,
]);

function realReport(reportId: string) {
  const result = {
    ...knownCampaign,
    report_id: reportId,
    flags: [],
    evidence_summaries: [
      ...knownCampaign.evidence_summaries,
      {
        evidence_id: DEMO_IMAGE_EVIDENCE_ID,
        extracted_text_masked: "Ảnh chụp màn hình tin nhắn yêu cầu nạp tiền để nhận việc",
        quality: "good",
      },
    ],
    model_info: { provider: "openrouter", model_id: "google/gemini-3.1-flash-lite", mode: "real", is_stub: false },
  };
  return {
    report_id: reportId,
    status: "completed" as const,
    created_at: "2026-12-02T09:00:00Z",
    evidences: [
      {
        evidence_id: "ev_text_01",
        kind: "text" as const,
        order: 0,
        signed_url: null,
        text_preview_masked: knownCampaign.evidence_summaries[0]?.extracted_text_masked ?? null,
      },
      {
        evidence_id: DEMO_IMAGE_EVIDENCE_ID,
        kind: "image" as const,
        order: 1,
        signed_url: IMAGE_PLACEHOLDER,
        text_preview_masked: null,
      },
    ],
    result,
    error: null,
  };
}

interface ChatBody {
  session_id?: string | null;
  report_id?: string | null;
  message?: string;
}

let sessionCounter = 0;

function chatReply(body: ChatBody): Response {
  const message = (body.message ?? "").toLowerCase();
  const has = (word: string) => message.includes(word);

  if (has("servererror")) return HttpResponse.json(errorInternal, { status: 500 });
  if (has("ratelimit")) return HttpResponse.json(errorRateLimited, { status: 429 });
  if (has("notfound")) return HttpResponse.json(errorReportNotFound, { status: 404 });
  if (has("mismatch") && body.session_id) return HttpResponse.json(errorSessionScopeMismatch, { status: 409 });

  sessionCounter += 1;
  const sessionId = body.session_id || `sess_mock_${sessionCounter}`;
  const [evidenceCitation, campaignCitation] = chatResponse.citations;

  if (has("ungrounded")) {
    return HttpResponse.json({
      session_id: sessionId,
      reply:
        "Chưa đủ căn cứ trong kết quả đang xem để trả lời chắc chắn. Hãy đối chiếu với nguồn chính thức hoặc báo cho cơ quan chức năng.",
      citations: [],
      is_grounded: false,
    });
  }

  let citations = [evidenceCitation, campaignCitation];
  if (has("image")) {
    citations = [{ kind: "evidence_span", ref: DEMO_IMAGE_EVIDENCE_ID, snippet: "Ảnh chụp màn hình tin nhắn yêu cầu nạp tiền" }];
  } else if (has("reportref")) {
    citations = [{ kind: "evidence_span", ref: body.report_id ?? "", snippet: "Tóm tắt kết quả phân tích của báo cáo" }];
  } else if (has("knowledge")) {
    citations = [
      ...citations,
      { kind: "knowledge", ref: "dau-hieu-tuyen-dung-gia", snippet: "Dấu hiệu nhận biết tuyển dụng giả (dữ liệu mẫu)" },
    ];
  }
  return HttpResponse.json({ ...chatResponse, session_id: sessionId, citations });
}

const declinedMessage = "Bạn đã chọn không đóng góp. Kết quả phân tích cá nhân vẫn được giữ nguyên.";
// Hai thông điệp máy chủ có thể trả (D12). Mock chỉ phân biệt theo `stats_consent`, không tự suy luận chiến dịch khớp.
const receivedMessage = "Đã tiếp nhận đóng góp. Dữ liệu chưa được xác minh và không được dùng cho thống kê công khai.";
const receivedStatsMessage =
  "Đã tiếp nhận đóng góp. Đóng góp này có thể được tính vào thống kê tổng hợp công khai theo chiến dịch và tỉnh/thành, chỉ hiển thị khi có ít nhất 5 người báo cáo khác nhau. Dữ liệu chưa được xác minh.";

export const assistantHandlers = [
  http.get(api("/api/reports/:reportId"), ({ params }) => {
    const reportId = String(params.reportId);
    return realReportIds.has(reportId) ? HttpResponse.json(realReport(reportId)) : undefined;
  }),

  http.post(api("/api/assistant/chat"), async ({ request }) => {
    let body: ChatBody;
    try {
      body = (await request.json()) as ChatBody;
    } catch {
      return undefined;
    }
    return chatReply(body);
  }),

  http.post(api("/api/reports/:reportId/contribute"), async ({ params, request }) => {
    const reportId = String(params.reportId);
    let body: { consent?: boolean; stats_consent?: boolean };
    try {
      body = (await request.json()) as { consent?: boolean; stats_consent?: boolean };
    } catch {
      return undefined;
    }

    if (reportId === DEMO_CONTRIBUTED_REPORT_ID && body.consent) {
      return HttpResponse.json(errorAlreadyContributed, { status: 409 });
    }
    if (reportId === DEMO_CONTRIBUTE_INVALID_REPORT_ID && body.consent) {
      return HttpResponse.json(
        {
          error: { code: "validation_error", message: "Mã tỉnh/thành không hợp lệ.", details: { field: "region_code" } },
        },
        { status: 422 },
      );
    }
    if (reportId === DEMO_CONTRIBUTE_FAILING_REPORT_ID) return HttpResponse.json(errorInternal, { status: 500 });

    if (!body.consent) return HttpResponse.json({ status: "declined", message: declinedMessage });
    return HttpResponse.json({
      status: "received",
      message: body.stats_consent ? receivedStatsMessage : receivedMessage,
    });
  }),
];
