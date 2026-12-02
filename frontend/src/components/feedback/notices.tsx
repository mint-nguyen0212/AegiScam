import { FlaskConical, Info } from "lucide-react";
import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

export const DISCLAIMER_TEXT = "AI hỗ trợ nhận diện, không thay thế xác minh của bạn.";
export const STUB_TEXT = "Kết quả mô phỏng, chưa phải AI thật.";

/** Lời nhắc giới hạn của AI (kiro.md §4 mục 8). */
export function Disclaimer({ className, children }: { className?: string; children?: ReactNode }) {
  return (
    <p className={cn("flex items-start gap-2 text-caption text-subtle", className)}>
      <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
      <span>{children ?? DISCLAIMER_TEXT}</span>
    </p>
  );
}

/**
 * Banner khi kết quả đến từ StubPipeline (`model_info.is_stub=true`). Không hiển thị gì khi
 * kết quả là thật (kiro.md §4 mục 13).
 */
export function StubBanner({ isStub, className }: { isStub: boolean | null | undefined; className?: string }) {
  if (isStub !== true) return null;
  return (
    <div
      role="status"
      className={cn(
        "flex items-start gap-3 rounded-control border border-risk-medium/60 bg-risk-medium/10 px-4 py-3",
        "text-body-sm text-fg",
        className,
      )}
    >
      <FlaskConical aria-hidden className="mt-0.5 size-5 shrink-0 text-risk-medium" />
      <p>
        <strong className="font-semibold">{STUB_TEXT}</strong> Hệ thống đang chạy ở chế độ thử nghiệm, kết quả
        dưới đây là dữ liệu mẫu.
      </p>
    </div>
  );
}
