/**
 * Handler MSW dựa trên ví dụ contract trong `docs/contracts/examples/` (import qua alias `@examples`).
 * Chỉ dùng trong dev và test. Không sửa nội dung ví dụ ở đây: mọi dữ liệu mẫu phải khớp contract.
 */
import { http, HttpResponse } from "msw";

import { analysisHandlers } from "./analysis-handlers";

import blocklistNoReport from "@examples/blocklist_no_report_found.json";
import blocklistPending from "@examples/blocklist_pending_verification.json";
import blocklistReported from "@examples/blocklist_reported.json";
import chatResponse from "@examples/assistant_chat_response.json";
import contributeReceived from "@examples/contribute_response_received.json";
import errorReportNotFound from "@examples/error_report_not_found.json";
import knowledgeTopic from "@examples/knowledge_topic.json";
import knowledgeTopics from "@examples/knowledge_topics.json";
import outbreakDetail from "@examples/outbreak_campaign_detail.json";
import outbreakList from "@examples/outbreak_list.json";
import outbreakMap from "@examples/outbreak_map.json";
import reportAccepted from "@examples/report_accepted.json";
import reportCompleted from "@examples/report_completed_known_campaign.json";

const api = (path: string) => `*${path}`;

const blocklistByStatus: Record<string, typeof blocklistReported | typeof blocklistPending> = {
  reported: blocklistReported,
  pending: blocklistPending,
};

export const handlers = [
  // Luồng Phân tích có trạng thái (processing → completed), đứng trước để ghi đè handler tĩnh bên dưới.
  ...analysisHandlers,

  http.get(api("/health"), () => HttpResponse.json({ status: "ok", ai_mode: "stub", db: "ok" })),

  http.post(api("/api/reports/analyze"), () => HttpResponse.json(reportAccepted, { status: 202 })),

  http.get(api("/api/reports/:reportId"), ({ params }) => {
    if (params.reportId === reportCompleted.report_id || params.reportId === reportAccepted.report_id) {
      return HttpResponse.json(reportCompleted);
    }
    return HttpResponse.json(errorReportNotFound, { status: 404 });
  }),

  // Giá trị có chữ "reported" hoặc "pending" trả hai trạng thái tương ứng, còn lại trả "chưa ghi nhận".
  http.get(api("/api/blocklist/lookup"), ({ request }) => {
    const value = new URL(request.url).searchParams.get("value") ?? "";
    const key = Object.keys(blocklistByStatus).find((status) => value.includes(status));
    return HttpResponse.json(key ? blocklistByStatus[key] : blocklistNoReport);
  }),

  http.get(api("/api/outbreaks"), () => HttpResponse.json(outbreakList)),
  http.get(api("/api/outbreaks/map"), () => HttpResponse.json(outbreakMap)),
  http.get(api("/api/outbreaks/campaigns/:campaignId"), () => HttpResponse.json(outbreakDetail)),
  http.get(api("/api/knowledge/topics"), () => HttpResponse.json(knowledgeTopics)),
  http.get(api("/api/knowledge/topics/:slug"), () => HttpResponse.json(knowledgeTopic)),
  http.post(api("/api/assistant/chat"), () => HttpResponse.json(chatResponse)),
  http.post(api("/api/reports/:reportId/contribute"), () => HttpResponse.json(contributeReceived)),
];
