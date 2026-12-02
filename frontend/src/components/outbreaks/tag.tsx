import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

/** Nhãn trung tính cho kịch bản và nhóm đối tượng. Không dùng màu rủi ro để không gợi mức độ nguy hiểm. */
export function Tag({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-control border border-line-strong bg-white/[0.04] px-2.5 py-0.5",
        "text-caption font-semibold text-fg",
        className,
      )}
    >
      {children}
    </span>
  );
}
