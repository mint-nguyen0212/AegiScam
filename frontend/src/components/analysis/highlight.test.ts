import type { Schemas } from "@/services/api";

import { buildSegments, collectEvidenceTexts, findRange, locateSpans, type EvidenceText } from "./highlight";

const source = (id: string, text: string): EvidenceText => ({ id, kind: "text", imageNumber: null, text, quality: "good" });

describe("findRange", () => {
  it("tìm đúng vị trí chuỗi con", () => {
    expect(findRange("Nạp 500.000 đ để kích hoạt", "500.000 đ")).toEqual({ start: 4, end: 13 });
  });

  it("bỏ qua hoa thường và khác biệt khoảng trắng, xuống dòng", () => {
    const text = "Xin chào.\nTài khoản   của bạn bị khóa";
    const hit = findRange(text, "tài khoản của bạn");
    expect(hit && text.slice(hit.start, hit.end)).toBe("Tài khoản   của bạn");
  });

  it("không bị lừa bởi ký tự đặc biệt của regex", () => {
    expect(findRange("giá (50.000đ) [mới]", "(50.000đ) [mới]")).toEqual({ start: 4, end: 19 });
    expect(findRange("abc", ".*")).toBeNull();
  });

  it("trả null khi rỗng hoặc không có", () => {
    expect(findRange("abc", "  ")).toBeNull();
    expect(findRange("abc", "xyz")).toBeNull();
  });
});

describe("locateSpans", () => {
  it("khớp theo evidence_id và đánh số span từ 1", () => {
    const sources = [source("a", "Một hai ba"), source("b", "Bốn năm sáu")];
    const { ranges, unmatched } = locateSpans(sources, [{ evidence_id: "b", text: "năm", reason: "r" }]);
    expect(unmatched).toEqual([]);
    expect(ranges.get("b")).toEqual([{ start: 4, end: 7, spans: [1] }]);
    expect(ranges.has("a")).toBe(false);
  });

  it("thử các bằng chứng khác khi evidence_id sai hoặc null", () => {
    const sources = [source("a", "Một hai ba"), source("b", "Bốn năm sáu")];
    const { ranges } = locateSpans(sources, [
      { evidence_id: "a", text: "sáu", reason: "gán nhầm id" },
      { evidence_id: null, text: "hai", reason: "không có id" },
    ]);
    expect(ranges.get("b")).toEqual([{ start: 8, end: 11, spans: [1] }]);
    expect(ranges.get("a")).toEqual([{ start: 4, end: 7, spans: [2] }]);
  });

  it("đưa span không tìm thấy vào unmatched", () => {
    const { ranges, unmatched } = locateSpans([source("a", "Một hai ba")], [
      { evidence_id: "a", text: "không có trong văn bản", reason: "r" },
      { evidence_id: "a", text: "ba", reason: "r" },
    ]);
    expect(unmatched).toEqual([1]);
    expect(ranges.get("a")).toEqual([{ start: 8, end: 10, spans: [2] }]);
  });

  it("gộp các span chồng lấn thành một khoảng và giữ cả hai số thứ tự", () => {
    const { ranges } = locateSpans([source("a", "abcdefghij")], [
      { evidence_id: "a", text: "cdefg", reason: "r" },
      { evidence_id: "a", text: "efghi", reason: "r" },
    ]);
    expect(ranges.get("a")).toEqual([{ start: 2, end: 9, spans: [1, 2] }]);
  });
});

describe("buildSegments", () => {
  it("cắt văn bản thành đoạn thường và đoạn tô sáng, ghép lại đúng nguyên văn", () => {
    const text = "Nạp tiền ngay để nhận việc";
    const segments = buildSegments(text, [{ start: 0, end: 8, spans: [1] }, { start: 17, end: 26, spans: [2] }]);
    expect(segments).toEqual([
      { text: "Nạp tiền", spans: [1] },
      { text: " ngay để ", spans: [] },
      { text: "nhận việc", spans: [2] },
    ]);
    expect(segments.map((segment) => segment.text).join("")).toBe(text);
  });

  it("không có khoảng nào thì trả một đoạn thường", () => {
    expect(buildSegments("abc")).toEqual([{ text: "abc", spans: [] }]);
  });
});

describe("collectEvidenceTexts", () => {
  const base = {
    report_id: "r",
    status: "completed" as const,
    created_at: "2026-12-01T00:00:00Z",
  };

  it("ưu tiên extracted_text_masked, dự phòng text_preview_masked, đánh số ảnh theo thứ tự", () => {
    const report: Schemas["ReportResponse"] = {
      ...base,
      evidences: [
        { evidence_id: "img2", kind: "image", order: 2, signed_url: null, text_preview_masked: null },
        { evidence_id: "txt", kind: "text", order: 0, signed_url: null, text_preview_masked: "bản xem trước" },
        { evidence_id: "img1", kind: "image", order: 1, signed_url: null, text_preview_masked: null },
      ],
      result: {
        evidence_summaries: [
          { evidence_id: "img1", extracted_text_masked: "chữ trong ảnh 1", quality: "good" },
          { evidence_id: "img2", extracted_text_masked: null, quality: "unreadable" },
        ],
      } as Schemas["AnalysisResult"],
    };
    const texts = collectEvidenceTexts(report);
    expect(texts.map((item) => [item.id, item.imageNumber, item.text, item.quality])).toEqual([
      ["txt", null, "bản xem trước", null],
      ["img1", 1, "chữ trong ảnh 1", "good"],
      ["img2", 2, "", "unreadable"],
    ]);
  });

  it("bỏ bằng chứng không có chữ và không có cảnh báo chất lượng", () => {
    const report: Schemas["ReportResponse"] = {
      ...base,
      evidences: [{ evidence_id: "img", kind: "image", order: 0, signed_url: null, text_preview_masked: null }],
      result: null,
    };
    expect(collectEvidenceTexts(report)).toEqual([]);
  });
});
