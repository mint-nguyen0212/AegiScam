import type { AnchorHTMLAttributes, MouseEvent } from "react";

import { scrollToAnchor } from "@/lib/scroll-to-anchor";

export interface AnchorLinkProps extends Omit<AnchorHTMLAttributes<HTMLAnchorElement>, "href"> {
  /** `id` của phần tử đích trên cùng trang, không có dấu `#`. */
  targetId: string;
}

/**
 * Liên kết tới một mục trên cùng trang (mục lục, "Bỏ qua đến nội dung"). Bấm một lần là tới đúng mục.
 * Ctrl, Shift, Alt, Cmd hoặc chuột giữa vẫn theo hành vi mặc định của trình duyệt.
 */
export function AnchorLink({ targetId, onClick, ...props }: AnchorLinkProps) {
  function handleClick(event: MouseEvent<HTMLAnchorElement>) {
    onClick?.(event);
    if (event.defaultPrevented || event.button !== 0) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    if (scrollToAnchor(targetId)) event.preventDefault();
  }

  return <a {...props} href={`#${targetId}`} onClick={handleClick} />;
}
