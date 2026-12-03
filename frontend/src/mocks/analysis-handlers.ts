/**
 * Handler MSW cho luồng Phân tích (T-08), chỉ dùng trong dev và test. Đứng trước các handler trong
 * `handlers.ts` nên chỉ xử lý những gì cần trạng thái; còn lại trả `undefined` để handler gốc xử lý.
 *
 * - `POST /api/reports/analyze`: kiểm tra rỗng như server, rồi tạo report mới. Report này trả
 *   `processing` ở hai lần GET đầu, sau đó `completed` (kết quả mẫu `analysis_known_campaign.json`).
 * - Các `report_id` cố định lấy từ `docs/contracts/examples/`, mở thẳng `/phan-tich/<id>` để xem từng trạng thái.
 *
 * Mọi dữ liệu kết quả vẫn là ví dụ contract (có `model_info.is_stub=true`), không có kết quả nào do frontend tự bịa.
 */
import { http, HttpResponse } from "msw";

import insufficient from "@examples/analysis_insufficient_evidence.json";
import knownCampaign from "@examples/analysis_known_campaign.json";
import knownVariant from "@examples/analysis_known_variant.json";
import legitimate from "@examples/analysis_legitimate.json";
import novelCandidate from "@examples/analysis_novel_candidate.json";
import errorEmptyInput from "@examples/error_empty_input.json";
import errorTooManyImages from "@examples/error_too_many_images.json";
import reportFailed from "@examples/report_failed_timeout.json";
import reportProcessing from "@examples/report_processing.json";

const api = (path: string) => `*${path}`;

type Result = typeof knownCampaign;

interface MockEvidence {
  evidence_id: string;
  kind: "text" | "image";
  order: number;
  signed_url: string | null;
  text_preview_masked: string | null;
}

interface PendingReport {
  polls: number;
  evidences: MockEvidence[];
}

/** Số lần GET đầu tiên của report mới còn ở trạng thái `processing`. */
const PROCESSING_POLLS = 2;
const pending = new Map<string, PendingReport>();

function completed(result: Result, evidences: MockEvidence[]) {
  return {
    report_id: result.report_id,
    status: "completed" as const,
    created_at: "2026-12-01T09:00:00Z",
    evidences,
    result,
    error: null,
  };
}

/** Evidence chữ lấy từ chính ví dụ (văn bản đã che do "server" trả), không phải văn bản người dùng vừa gõ. */
function textEvidences(result: Result): MockEvidence[] {
  return result.evidence_summaries.map((summary, index) => ({
    evidence_id: summary.evidence_id,
    kind: "text",
    order: index,
    signed_url: null,
    text_preview_masked: summary.extracted_text_masked,
  }));
}

const fixedReports = new Map<string, unknown>(
  [insufficient, knownVariant, legitimate, novelCandidate].map((result) => [
    result.report_id,
    completed(result as Result, textEvidences(result as Result)),
  ]),
);
fixedReports.set(reportProcessing.report_id, reportProcessing);
fixedReports.set(reportFailed.report_id, reportFailed);

export const analysisHandlers = [
  http.post(api("/api/reports/analyze"), async ({ request }) => {
    let text: string;
    let images: File[];
    try {
      const form = await request.formData();
      text = String(form.get("text") ?? "").trim();
      images = form.getAll("images").filter((value): value is File => typeof value !== "string");
    } catch {
      // Không đọc được body (môi trường test cũ): coi như hợp lệ để không chặn luồng.
      text = "x";
      images = [];
    }
    if (!text && images.length === 0) return HttpResponse.json(errorEmptyInput, { status: 422 });
    if (images.length > 6) return HttpResponse.json(errorTooManyImages, { status: 413 });

    const reportId = crypto.randomUUID();
    const evidences = textEvidences(knownCampaign);
    images.forEach((file, index) => {
      evidences.push({
        evidence_id: `ev_img_${index + 1}`,
        kind: "image",
        order: evidences.length,
        signed_url: typeof URL.createObjectURL === "function" ? URL.createObjectURL(file) : null,
        text_preview_masked: null,
      });
    });
    pending.set(reportId, { polls: 0, evidences });
    return HttpResponse.json({ report_id: reportId, status: "processing" }, { status: 202 });
  }),

  http.get(api("/api/reports/:reportId"), ({ params }) => {
    const reportId = String(params.reportId);
    const fixed = fixedReports.get(reportId);
    if (fixed) return HttpResponse.json(fixed as Record<string, unknown>);

    const report = pending.get(reportId);
    if (!report) return undefined;
    report.polls += 1;
    if (report.polls <= PROCESSING_POLLS) {
      return HttpResponse.json({
        report_id: reportId,
        status: "processing",
        created_at: "2026-12-01T09:00:00Z",
        evidences: report.evidences,
        result: null,
        error: null,
      });
    }
    return HttpResponse.json(completed({ ...knownCampaign, report_id: reportId }, report.evidences));
  }),
];
