/**
 * Cuộn tới phần tử có `id` trên cùng trang mà không đi qua React Router.
 *
 * Vì sao cần: liên kết `<a href="#id">` thường làm trình duyệt phát `popstate` với
 * `history.state = null`. React Router coi đó là điều hướng "quay lại" và khôi phục một vị trí cuộn
 * đã lưu từ trước (thường của trang trước đó), nên lần bấm đầu bị giật sang sai chỗ.
 *
 * Hàm này tự cuộn, rồi đổi hash bằng `replaceState` và giữ nguyên `history.state` (khóa của router),
 * nên không có `popstate` và router không can thiệp. Trả `false` nếu không tìm thấy phần tử.
 */
export function scrollToAnchor(id: string): boolean {
  const target = document.getElementById(id);
  if (!target) return false;

  const reduceMotion =
    typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  target.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });

  window.history.replaceState(window.history.state, "", `#${encodeURIComponent(id)}`);

  // Chuyển focus tới mục đích để người dùng bàn phím và trình đọc màn hình đi tiếp từ đó.
  if (!target.hasAttribute("tabindex")) target.setAttribute("tabindex", "-1");
  target.focus({ preventScroll: true });
  return true;
}
