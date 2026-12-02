/**
 * Phân loại đích của liên kết trong bài Markdown. Nội dung bài là dữ liệu không tin cậy, nên chỉ
 * ba loại đích được phép trở thành thẻ `<a>`:
 * - nội bộ: đường dẫn bắt đầu bằng một dấu `/` (không phải `//` hay `/\`, vì trình duyệt hiểu là host khác);
 * - mục trên cùng trang: `#...`;
 * - ngoài: URL tuyệt đối `http:` hoặc `https:`.
 * Mọi thứ khác (`javascript:`, `data:`, `vbscript:`, `mailto:`, đường dẫn tương đối, rỗng, có ký tự
 * điều khiển hoặc khoảng trắng) bị chặn và chỉ hiện chữ.
 */
export type LinkTarget =
  | { kind: "internal"; to: string }
  | { kind: "anchor"; targetId: string }
  | { kind: "external"; href: string }
  | { kind: "blocked" };

const BLOCKED: LinkTarget = { kind: "blocked" };
// Ký tự điều khiển và khoảng trắng (trình duyệt bỏ tab, xuống dòng trong scheme: "java\tscript:").
// eslint-disable-next-line no-control-regex
const UNSAFE_CHARS = /[\u0000-\u0020\u007f-\u009f\u2028\u2029]/;

export function classifyHref(raw: string | undefined | null): LinkTarget {
  if (!raw || UNSAFE_CHARS.test(raw)) return BLOCKED;

  if (/^\/(?![/\\])/.test(raw)) return { kind: "internal", to: raw };

  if (raw.startsWith("#")) {
    if (raw.length < 2) return BLOCKED;
    try {
      return { kind: "anchor", targetId: decodeURIComponent(raw.slice(1)) };
    } catch {
      return BLOCKED;
    }
  }

  try {
    const url = new URL(raw);
    if (url.protocol === "http:" || url.protocol === "https:") return { kind: "external", href: raw };
  } catch {
    // Không phải URL tuyệt đối hợp lệ: rơi xuống bị chặn.
  }
  return BLOCKED;
}
