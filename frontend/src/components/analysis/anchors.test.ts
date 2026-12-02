import {
  imageEvidenceAnchorId,
  RESULT_SUMMARY_ID,
  resolveEvidenceAnchor,
  textEvidenceAnchorId,
} from "./anchors";
import { clone, examples, type ReportResponse } from "./test-reports";

function reportWithImage(): ReportResponse {
  const report = clone(examples.completed);
  report.evidences = [
    ...report.evidences!,
    { evidence_id: "ev_img_01", kind: "image", order: 1, signed_url: null, text_preview_masked: null },
    { evidence_id: "ev_text_02", kind: "text", order: 2, signed_url: null, text_preview_masked: "Văn bản thứ hai" },
  ];
  return report;
}

describe("resolveEvidenceAnchor", () => {
  it("bằng chứng văn bản có đoạn được tô sáng: tới khối văn bản", () => {
    expect(resolveEvidenceAnchor(reportWithImage(), "ev_text_01")).toBe(textEvidenceAnchorId("ev_text_01"));
  });

  it("bằng chứng ảnh không có đoạn tô sáng: tới ảnh trong mục Ảnh đã gửi", () => {
    expect(resolveEvidenceAnchor(reportWithImage(), "ev_img_01")).toBe(imageEvidenceAnchorId("ev_img_01"));
  });

  it("ảnh có đoạn được tô sáng trong chữ trích ra: tới khối văn bản", () => {
    const report = reportWithImage();
    report.result!.evidence_summaries = [
      ...report.result!.evidence_summaries!,
      { evidence_id: "ev_img_01", extracted_text_masked: "Chuyển khoản ngay hôm nay", quality: "good" },
    ];
    report.result!.suspicious_spans = [{ evidence_id: "ev_img_01", text: "Chuyển khoản ngay", reason: "r" }];
    expect(resolveEvidenceAnchor(report, "ev_img_01")).toBe(textEvidenceAnchorId("ev_img_01"));
  });

  it("văn bản không có khối riêng, ref là report_id hoặc ref lạ: về phần tóm tắt kết quả", () => {
    const report = reportWithImage();
    expect(resolveEvidenceAnchor(report, "ev_text_02")).toBe(RESULT_SUMMARY_ID);
    expect(resolveEvidenceAnchor(report, report.report_id)).toBe(RESULT_SUMMARY_ID);
    expect(resolveEvidenceAnchor(report, "khong-co")).toBe(RESULT_SUMMARY_ID);
  });
});
