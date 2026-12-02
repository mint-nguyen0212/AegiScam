/**
 * `id` ổn định của các khối trên trang kết quả, để trích dẫn của Trợ lý (T-12) cuộn tới đúng chỗ.
 * `evidence_id` do server cấp (không chứa dữ liệu cá nhân) nên dùng thẳng làm hậu tố.
 */
import type { Schemas } from "@/services/api";

import { collectEvidenceTexts, locateSpans } from "./highlight";

type ReportResponse = Schemas["ReportResponse"];

/** Thẻ tóm tắt kết quả. Đích dự phòng khi trích dẫn không trỏ được tới một bằng chứng cụ thể. */
export const RESULT_SUMMARY_ID = "ket-qua-tom-tat";

/** Khối văn bản (đã che) của một bằng chứng trong mục "Đoạn đáng ngờ". */
export function textEvidenceAnchorId(evidenceId: string): string {
  return `bang-chung-chu-${evidenceId}`;
}

/** Ảnh thu nhỏ của một bằng chứng trong mục "Ảnh đã gửi". */
export function imageEvidenceAnchorId(evidenceId: string): string {
  return `bang-chung-anh-${evidenceId}`;
}

/**
 * Chọn khối trên trang để một trích dẫn `evidence_span` có `ref` trỏ tới:
 * 1. khối văn bản đang được tô sáng của bằng chứng đó;
 * 2. ảnh thu nhỏ của bằng chứng đó (khi là ảnh);
 * 3. nếu `ref` không khớp bằng chứng nào (ví dụ là `report_id`), hoặc bằng chứng không có khối riêng
 *    trên trang, thì phần tóm tắt kết quả.
 */
export function resolveEvidenceAnchor(report: ReportResponse, ref: string): string {
  const evidence = (report.evidences ?? []).find((item) => item.evidence_id === ref);
  if (!evidence) return RESULT_SUMMARY_ID;

  const spans = report.result?.suspicious_spans ?? [];
  if (spans.length > 0) {
    const { ranges } = locateSpans(collectEvidenceTexts(report), spans);
    if (ranges.has(ref)) return textEvidenceAnchorId(ref);
  }
  return evidence.kind === "image" ? imageEvidenceAnchorId(ref) : RESULT_SUMMARY_ID;
}
