import { FlaskConical, OctagonExclamationPoint, ShieldCheck, TriangleExclamationPoint } from "lucide-react";

import { cn } from "@/lib/cn";

/** Nhãn bắt buộc cho mọi dữ liệu có `is_sample=true` (kiro.md §4 mục 7, D9). */
export function SampleDataBadge({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border border-brand-purple bg-brand-purple/40",
        "px-2.5 py-0.5 text-caption font-semibold text-fg",
        className,
      )}
    >
      <FlaskConical aria-hidden className="size-3.5" />
      Dữ liệu mẫu
    </span>
  );
}

export type RiskLevel = "low" | "medium" | "high";

const risk: Record<RiskLevel, { label: string; className: string; Icon: typeof ShieldCheck }> = {
  low: { label: "Rủi ro thấp", className: "bg-risk-low", Icon: ShieldCheck },
  medium: { label: "Cần thận trọng", className: "bg-risk-medium", Icon: TriangleExclamationPoint },
  high: { label: "Rủi ro cao", className: "bg-risk-high", Icon: OctagonExclamationPoint },
};

/**
 * Nhãn mức rủi ro. Chữ đen trên nền màu, luôn có chữ và biểu tượng riêng cho từng mức để
 * không phân biệt chỉ bằng màu.
 */
export function RiskBadge({ level, className }: { level: RiskLevel; className?: string }) {
  const { label, className: color, Icon } = risk[level];
  return (
    <span
      data-risk={level}
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-caption font-bold text-brand-black",
        color,
        className,
      )}
    >
      <Icon aria-hidden className="size-4" strokeWidth={2.5} />
      {label}
    </span>
  );
}
