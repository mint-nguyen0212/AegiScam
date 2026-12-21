/** Chữ cố định của Trợ lý hỏi đáp (T-12). */

export const ASSISTANT_HEADING = "Hỏi trợ lý về kết quả này";

export const SUGGESTED_QUESTIONS = [
  "Tôi có nên chuyển tiền không?",
  "Tại sao kết quả này đáng ngờ?",
  "Tôi nên làm gì tiếp theo?",
] as const;

/**
 * Backend giữ nhãn trích dẫn nội bộ như `[E3]`, `[C1]` hoặc `[E1, C2]` trong câu trả lời. Người dùng không cần
 * thấy các nhãn này (căn cứ nằm ở danh sách trích dẫn bên dưới), nên bỏ chúng khi hiển thị.
 */
const REFERENCE_MARKER = /[ \t]*\[(?:[ECK]\d{1,3})(?:\s*,\s*[ECK]\d{1,3})*\]/g;
export function stripReferenceMarkers(text: string): string {
  return text.replace(REFERENCE_MARKER, "");
}
/** Số căn cứ hiện sẵn dưới mỗi câu trả lời; phần còn lại nằm sau nút "Xem thêm". */
export const VISIBLE_CITATIONS = 3;
export const NOT_GROUNDED_WARNING =
  "Câu trả lời này chưa dựa được vào bằng chứng của báo cáo. Hãy kiểm tra lại với kênh chính thức.";
