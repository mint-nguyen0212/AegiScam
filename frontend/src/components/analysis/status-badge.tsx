import { CircleHelp, Fingerprint, GitBranch, Search } from "lucide-react";

import { cn } from "@/lib/cn";

import { ANALYSIS_STATUS_LABEL, type AnalysisStatus } from "./labels";

const STYLE: Record<AnalysisStatus, { Icon: typeof Search; className: string }> = {
  known_campaign: { Icon: Fingerprint, className: "border-brand-pink bg-brand-pink/15" },
  known_campaign_variant: { Icon: GitBranch, className: "border-brand-pink/70 bg-brand-pink/10" },
  novel_candidate: { Icon: Search, className: "border-brand-purple bg-brand-purple/40" },
  insufficient_evidence: { Icon: CircleHelp, className: "border-line-strong bg-white/[0.06]" },
};

/**
 * Nhãn trạng thái phân tích (4 giá trị). Màu hồng và tím chỉ là điểm nhấn: mỗi trạng thái có biểu tượng
 * và chữ riêng, và không dùng màu rủi ro (xanh, vàng, đỏ) vốn dành cho `RiskBadge`.
 */
export function AnalysisStatusBadge({ status, className }: { status: AnalysisStatus; className?: string }) {
  const { Icon, className: tone } = STYLE[status];
  return (
    <span
      data-status={status}
      className={cn(
        "inline-flex items-start gap-2 rounded-control border px-3 py-1.5 text-body-sm font-semibold text-fg",
        tone,
        className,
      )}
    >
      <Icon aria-hidden className="mt-0.5 size-4 shrink-0" strokeWidth={2.5} />
      <span>{ANALYSIS_STATUS_LABEL[status]}</span>
    </span>
  );
}
