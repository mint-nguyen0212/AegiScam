/**
 * Tô sáng `suspicious_spans`. Schema không có offset: mỗi span chỉ có `{evidence_id, text, reason}`,
 * với `text` là chuỗi con của văn bản ĐÃ CHE PII. Vì vậy ta tìm `span.text` trong văn bản đã che của
 * từng bằng chứng. Không tìm thấy thì span được hiển thị dạng trích dẫn (xem `locateSpans`).
 * Mọi hàm ở đây là hàm thuần, không đụng tới DOM và không bao giờ nhận văn bản gốc chưa che.
 */
import type { Schemas } from "@/services/api";

type ReportResponse = Schemas["ReportResponse"];
export type SuspiciousSpan = Schemas["SuspiciousSpan"];

export type EvidenceQuality = "good" | "low" | "unreadable";

/** Văn bản đã che của một bằng chứng, nơi ta tìm các span. */
export interface EvidenceText {
  id: string;
  kind: "text" | "image";
  /** Số thứ tự ảnh (bắt đầu từ 1) với bằng chứng ảnh, `null` với văn bản. */
  imageNumber: number | null;
  text: string;
  quality: EvidenceQuality | null;
}

export interface HighlightRange {
  start: number;
  end: number;
  /** Số thứ tự các span (bắt đầu từ 1) rơi vào khoảng này. */
  spans: number[];
}

export interface Segment {
  text: string;
  /** Rỗng với đoạn chữ thường, có phần tử với đoạn được tô sáng. */
  spans: number[];
}

/** Gom văn bản đã che từ `evidence_summaries` (đầy đủ) và `evidences[].text_preview_masked` (dự phòng). */
export function collectEvidenceTexts(report: ReportResponse): EvidenceText[] {
  const evidences = [...(report.evidences ?? [])].sort((a, b) => a.order - b.order);
  const summaries = new Map((report.result?.evidence_summaries ?? []).map((item) => [item.evidence_id, item]));
  const result: EvidenceText[] = [];
  let imageCount = 0;

  for (const evidence of evidences) {
    const imageNumber = evidence.kind === "image" ? ++imageCount : null;
    const summary = summaries.get(evidence.evidence_id);
    const text = summary?.extracted_text_masked ?? evidence.text_preview_masked ?? "";
    if (text.trim() === "" && summary?.quality !== "unreadable" && summary?.quality !== "low") continue;
    result.push({
      id: evidence.evidence_id,
      kind: evidence.kind,
      imageNumber,
      text,
      quality: summary?.quality ?? null,
    });
    summaries.delete(evidence.evidence_id);
  }
  // Summary của bằng chứng không có trong `evidences` vẫn đáng hiển thị.
  for (const summary of summaries.values()) {
    if (!summary.extracted_text_masked) continue;
    result.push({
      id: summary.evidence_id,
      kind: "text",
      imageNumber: null,
      text: summary.extracted_text_masked,
      quality: summary.quality,
    });
  }
  return result;
}

const escapeRegExp = (value: string) => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Tìm `needle` trong `haystack`: khớp đúng trước, sau đó bỏ qua hoa thường và khác biệt khoảng trắng. */
export function findRange(haystack: string, needle: string): { start: number; end: number } | null {
  const trimmed = needle.trim();
  if (trimmed === "") return null;
  const exact = haystack.indexOf(trimmed);
  if (exact >= 0) return { start: exact, end: exact + trimmed.length };
  const pattern = trimmed.split(/\s+/).map(escapeRegExp).join("\\s+");
  const match = new RegExp(pattern, "iu").exec(haystack);
  return match ? { start: match.index, end: match.index + match[0].length } : null;
}

export interface SpanLocation {
  /** Khoảng cần tô sáng theo `EvidenceText.id`. */
  ranges: Map<string, HighlightRange[]>;
  /** Số thứ tự các span không tìm thấy ở đâu, hiển thị dạng trích dẫn. */
  unmatched: number[];
}

function mergeRanges(ranges: HighlightRange[]): HighlightRange[] {
  const sorted = [...ranges].sort((a, b) => a.start - b.start || a.end - b.end);
  const merged: HighlightRange[] = [];
  for (const range of sorted) {
    const last = merged[merged.length - 1];
    if (last && range.start < last.end) {
      last.end = Math.max(last.end, range.end);
      last.spans = [...new Set([...last.spans, ...range.spans])];
    } else {
      merged.push({ ...range, spans: [...range.spans] });
    }
  }
  return merged;
}

/**
 * Xác định mỗi span nằm ở đâu. Thử bằng chứng mà span khai báo trước, rồi tới các bằng chứng còn lại
 * (mô hình đôi khi gán nhầm `evidence_id`). Span được đánh số từ 1 theo thứ tự trong kết quả.
 */
export function locateSpans(sources: readonly EvidenceText[], spans: readonly SuspiciousSpan[]): SpanLocation {
  const found = new Map<string, HighlightRange[]>();
  const unmatched: number[] = [];

  spans.forEach((span, index) => {
    const number = index + 1;
    const ordered = [
      ...sources.filter((source) => source.id === span.evidence_id),
      ...sources.filter((source) => source.id !== span.evidence_id),
    ];
    for (const source of ordered) {
      const hit = findRange(source.text, span.text);
      if (hit) {
        found.set(source.id, [...(found.get(source.id) ?? []), { ...hit, spans: [number] }]);
        return;
      }
    }
    unmatched.push(number);
  });

  const ranges = new Map<string, HighlightRange[]>();
  for (const [id, list] of found) ranges.set(id, mergeRanges(list));
  return { ranges, unmatched };
}

/** Cắt `text` thành các đoạn thường và đoạn tô sáng theo `ranges` đã gộp, không chồng lấn. */
export function buildSegments(text: string, ranges: readonly HighlightRange[] = []): Segment[] {
  const segments: Segment[] = [];
  let cursor = 0;
  for (const range of ranges) {
    if (range.start > cursor) segments.push({ text: text.slice(cursor, range.start), spans: [] });
    segments.push({ text: text.slice(range.start, range.end), spans: range.spans });
    cursor = range.end;
  }
  if (cursor < text.length) segments.push({ text: text.slice(cursor), spans: [] });
  return segments;
}
