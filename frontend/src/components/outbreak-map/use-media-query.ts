import { useSyncExternalStore } from "react";

/** Điểm ngắt mobile của bản đồ: dưới 768px dùng panel dưới thay cho thẻ nổi (T-13F mục 8). */
export const MOBILE_QUERY = "(max-width: 767px)";

function subscribe(query: string, callback: () => void): () => void {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") return () => {};
  const list = window.matchMedia(query);
  list.addEventListener("change", callback);
  return () => list.removeEventListener("change", callback);
}

function snapshot(query: string): boolean {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") return false;
  return window.matchMedia(query).matches;
}

/** `true` khi `query` đang khớp. Môi trường không có `matchMedia` (jsdom) coi như không khớp (màn hình rộng). */
export function useMediaQuery(query: string): boolean {
  return useSyncExternalStore(
    (callback) => subscribe(query, callback),
    () => snapshot(query),
    () => false,
  );
}
