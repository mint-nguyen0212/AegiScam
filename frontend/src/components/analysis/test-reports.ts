/** Dữ liệu dựng sẵn cho test kết quả phân tích, lấy từ ví dụ contract (`docs/contracts/examples`). */
import { http, HttpResponse } from "msw";

import insufficient from "@examples/analysis_insufficient_evidence.json";
import knownVariant from "@examples/analysis_known_variant.json";
import legitimate from "@examples/analysis_legitimate.json";
import novelCandidate from "@examples/analysis_novel_candidate.json";
import reportAccepted from "@examples/report_accepted.json";
import reportCompleted from "@examples/report_completed_known_campaign.json";
import reportFailed from "@examples/report_failed_timeout.json";
import reportProcessing from "@examples/report_processing.json";

import type { Schemas } from "@/services/api";

export type ReportResponse = Schemas["ReportResponse"];
export type AnalysisResult = Schemas["AnalysisResult"];

export const examples = {
  insufficient: insufficient as AnalysisResult,
  knownVariant: knownVariant as AnalysisResult,
  legitimate: legitimate as AnalysisResult,
  novelCandidate: novelCandidate as AnalysisResult,
  accepted: reportAccepted,
  completed: reportCompleted as ReportResponse,
  failed: reportFailed as ReportResponse,
  processing: reportProcessing as ReportResponse,
};

/** Bản sao sâu để test sửa thoải mái mà không làm bẩn ví dụ dùng chung. */
export function clone<T>(value: T): T {
  return structuredClone(value);
}

/** Bọc một `AnalysisResult` thành `ReportResponse` completed, evidence chữ lấy từ `evidence_summaries`. */
export function completedReport(result: AnalysisResult): ReportResponse {
  return {
    report_id: result.report_id,
    status: "completed",
    created_at: "2026-12-01T09:00:00Z",
    evidences: (result.evidence_summaries ?? []).map((summary, order) => ({
      evidence_id: summary.evidence_id,
      kind: "text" as const,
      order,
      signed_url: null,
      text_preview_masked: summary.extracted_text_masked,
    })),
    result,
    error: null,
  };
}

/** `GET /api/reports/:id` luôn trả `report` này (bất kể id). */
export function reportHandler(report: ReportResponse) {
  return http.get("*/api/reports/:reportId", () => HttpResponse.json(report));
}
