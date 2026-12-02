/**
 * Trích mục lục từ Markdown của bài kiến thức. Chỉ nhận tiêu đề ATX (`## Tiêu đề`) ở cấp 1 đến 3,
 * bỏ qua dòng nằm trong khối code. Cấp 1 được hạ xuống cấp 2 vì trang đã có một `h1` là tên bài.
 *
 * Kết quả gắn với số dòng (đếm từ 1) của tiêu đề trong chuỗi Markdown. Bộ render dùng số dòng do
 * react-markdown báo (`node.position.start.line`) để tìm đúng `id`, nên mục lục và tiêu đề trong bài
 * luôn dùng chung một nguồn, không tính `id` hai lần theo hai cách.
 */
export interface TocHeading {
  id: string;
  text: string;
  /** Cấp hiển thị sau khi hạ cấp: 2 hoặc 3. */
  level: 2 | 3;
  /** Số dòng của tiêu đề trong Markdown, đếm từ 1. */
  line: number;
}

const ATX_HEADING = /^ {0,3}(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$/;
const FENCE = /^ {0,3}(`{3,}|~{3,})/;

/** Bỏ ký hiệu Markdown nội dòng, giữ chữ hiển thị. */
function toPlainText(source: string): string {
  return source
    .replace(/!\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/[`*~]/g, "")
    .replace(/(^|\s)_+|_+(?=\s|$)/g, "$1")
    .replace(/\s+/g, " ")
    .trim();
}

/** Tạo phần đuôi `id` không dấu: "Dấu hiệu nhận biết" thành "dau-hieu-nhan-biet". */
export function slugifyHeading(text: string): string {
  return text
    .normalize("NFD")
    .replace(/\p{M}+/gu, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

export const HEADING_ID_PREFIX = "muc-";

export function extractHeadings(markdown: string): TocHeading[] {
  const headings: TocHeading[] = [];
  const used = new Set<string>();
  let fence: string | null = null;

  markdown.replace(/\r\n?/g, "\n").split("\n").forEach((line, index) => {
    const fenceMatch = FENCE.exec(line);
    if (fenceMatch) {
      const marker = fenceMatch[1] ?? "";
      if (fence === null) fence = marker.charAt(0);
      else if (marker.charAt(0) === fence) fence = null;
      return;
    }
    if (fence !== null) return;

    const match = ATX_HEADING.exec(line);
    if (!match) return;
    const depth = (match[1] ?? "").length;
    if (depth > 3) return;
    const text = toPlainText(match[2] ?? "");
    if (!text) return;

    const base = HEADING_ID_PREFIX + (slugifyHeading(text) || String(headings.length + 1));
    let id = base;
    for (let n = 2; used.has(id); n += 1) id = `${base}-${n}`;
    used.add(id);
    headings.push({ id, text, level: depth === 3 ? 3 : 2, line: index + 1 });
  });

  return headings;
}
