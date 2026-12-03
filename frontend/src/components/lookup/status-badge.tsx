import { Clock, OctagonExclamationPoint, SearchX } from "lucide-react";
import { cn } from "@/lib/cn";
import type { BlocklistLookupResponse } from "@/services/queries";

export type BlocklistStatus = BlocklistLookupResponse["status"];

const statuses: Record<BlocklistStatus, { label: string; className: string; Icon: typeof Clock }> = {
  reported: { label: "Đã có báo cáo", className: "bg-risk-high", Icon: OctagonExclamationPoint },
  pending_verification: { label: "Đang chờ xác minh", className: "bg-risk-medium", Icon: Clock },
  // Màu trung tính, không dùng xanh và không dùng biểu tượng dấu tích: chưa có báo cáo không có nghĩa là an toàn.
  no_report_found: { label: "Chưa ghi nhận báo cáo", className: "bg-muted", Icon: SearchX },
};

/**
 * Nhãn trạng thái Blocklist. Chữ đen trên nền màu theo design system, mỗi trạng thái có biểu tượng
 * và chữ riêng nên không phân biệt chỉ bằng màu.
 */
export function StatusBadge({ status, className }: { status: BlocklistStatus; className?: string }) {
  const { label, className: color, Icon } = statuses[status];
  return (
    <span
      data-status={status}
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
