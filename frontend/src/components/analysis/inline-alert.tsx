import { OctagonExclamationPoint } from "lucide-react";
import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

/** Thông báo lỗi gọn đặt ngay trong form hoặc khối kết quả. Dùng `role="alert"` để trình đọc màn hình đọc ngay. */
export function InlineAlert({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div
      role="alert"
      className={cn(
        "flex items-start gap-3 rounded-control border border-risk-high/60 bg-risk-high/10 px-4 py-3 text-body-sm text-fg",
        className,
      )}
    >
      <OctagonExclamationPoint aria-hidden className="mt-0.5 size-5 shrink-0 text-risk-high" />
      <div>{children}</div>
    </div>
  );
}
