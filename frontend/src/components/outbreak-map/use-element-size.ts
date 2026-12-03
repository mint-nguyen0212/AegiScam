import { useCallback, useLayoutEffect, useState, type RefObject } from "react";

import type { Size } from "./placement";

/**
 * Theo dõi kích thước một phần tử bằng ResizeObserver. Môi trường không có ResizeObserver (jsdom) thì đo
 * một lần khi gắn; kích thước 0 được thay bằng `fallback` để bố cục vẫn tính được.
 */
export function useElementSize(ref: RefObject<HTMLElement | null>, fallback: Size): Size {
  const [size, setSize] = useState<Size>(fallback);
  const { width: fallbackWidth, height: fallbackHeight } = fallback;

  const measure = useCallback(() => {
    const element = ref.current;
    if (!element) return;
    const rect = element.getBoundingClientRect();
    const next: Size = {
      width: rect.width > 0 ? rect.width : fallbackWidth,
      height: rect.height > 0 ? rect.height : fallbackHeight,
    };
    setSize((current) => (current.width === next.width && current.height === next.height ? current : next));
  }, [ref, fallbackWidth, fallbackHeight]);

  useLayoutEffect(() => {
    measure();
    const element = ref.current;
    if (!element || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, [ref, measure]);

  return size;
}
