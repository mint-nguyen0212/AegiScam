import { useCallback, useEffect, useRef } from "react";
import { useBlocker } from "react-router";

/**
 * Cảnh báo khi người dùng rời trang lúc `active` (đang tải ảnh lên hoặc đang chờ kết quả).
 * - `beforeunload` cho đóng tab, tải lại, gõ địa chỉ khác. Trình duyệt tự hiện hộp thoại riêng.
 * - `useBlocker` cho điều hướng trong ứng dụng: logo, mục điều hướng, nút quay lại.
 * Chỉ đăng ký khi `active`, nên trang rảnh không bị cản. Đổi đường dẫn mới bị chặn, đổi query thì không.
 */
export function useLeaveGuard(active: boolean) {
  const allowNextRef = useRef(false);

  useEffect(() => {
    if (!active) return;
    const onBeforeUnload = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      // Một số trình duyệt cũ chỉ hiện hộp thoại khi `returnValue` được gán.
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => window.removeEventListener("beforeunload", onBeforeUnload);
  }, [active]);

  const shouldBlock = useCallback(
    ({ currentLocation, nextLocation }: { currentLocation: { pathname: string }; nextLocation: { pathname: string } }) =>
      active && !allowNextRef.current && currentLocation.pathname !== nextLocation.pathname,
    [active],
  );
  const blocker = useBlocker(shouldBlock);

  // Kết quả về trong lúc hộp thoại đang mở: không còn lý do cản, giữ người dùng ở lại để thấy kết quả.
  const { state, reset } = blocker;
  useEffect(() => {
    if (state === "blocked" && !active) reset?.();
  }, [state, active, reset]);

  /** Gọi ngay trước một lần điều hướng do chính trang này chủ động thực hiện (ví dụ sang trang kết quả). */
  const allowNextNavigation = useCallback(() => {
    allowNextRef.current = true;
  }, []);

  return { blocker, allowNextNavigation };
}
