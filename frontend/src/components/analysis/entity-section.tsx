import { Hourglass, OctagonExclamationPoint, ShieldQuestion } from "lucide-react";

import { Card } from "@/components/ui/layout";
import { cn } from "@/lib/cn";
import type { Schemas } from "@/services/api";

import { BLOCKLIST_LABEL, ENTITY_TYPE_LABEL, NO_REPORT_NOTE, type BlocklistStatus } from "./labels";

type ResolvedEntity = Schemas["ResolvedEntity"];

const BLOCKLIST_STYLE: Record<BlocklistStatus, { Icon: typeof Hourglass; className: string }> = {
  reported: { Icon: OctagonExclamationPoint, className: "border-risk-high/70 bg-risk-high/15" },
  pending_verification: { Icon: Hourglass, className: "border-risk-medium/70 bg-risk-medium/15" },
  no_report_found: { Icon: ShieldQuestion, className: "border-line-strong bg-white/[0.06]" },
};

export function BlocklistStatusLabel({ status }: { status: BlocklistStatus }) {
  const { Icon, className } = BLOCKLIST_STYLE[status];
  return (
    <span
      data-blocklist={status}
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-caption font-semibold text-fg",
        className,
      )}
    >
      <Icon aria-hidden className="size-3.5" />
      {BLOCKLIST_LABEL[status]}
    </span>
  );
}

/**
 * Giá trị luôn hiển thị dạng chữ, không bao giờ thành liên kết: hệ thống không tự mở URL và người
 * dùng không nên bấm vào đường dẫn của kẻ lừa đảo (kiro.md §4 mục 9, §13).
 */
function SuspectEntity({ entity }: { entity: ResolvedEntity }) {
  return (
    <li className="space-y-2 rounded-control border border-line-strong bg-surface-raised/60 p-4">
      <p className="text-caption font-semibold text-subtle">{ENTITY_TYPE_LABEL[entity.type]}</p>
      <p className="text-body font-semibold break-all">{entity.normalized_value}</p>
      <div className="flex flex-wrap items-center gap-2">
        <BlocklistStatusLabel status={entity.blocklist_status} />
        {!entity.valid ? <span className="text-caption text-subtle">Định dạng chưa hợp lệ</span> : null}
      </div>
      {entity.blocklist_status === "no_report_found" ? (
        <p className="text-caption text-muted">{NO_REPORT_NOTE}</p>
      ) : null}
    </li>
  );
}

/**
 * `suspect`: đối tượng của kẻ lừa đảo, được nhấn mạnh và hiện nhãn Blocklist.
 * `other`: thông tin khác được nhắc tới (ví dụ số hotline chính thức), chỉ hiện nhẹ. Nhãn Blocklist
 * của `other` chỉ hiện khi đã có báo cáo hoặc đang chờ xác minh, để không gây hiểu nhầm "chưa ghi
 * nhận" là dấu hiệu gì với những thông tin không bị nghi ngờ.
 */
export function EntitySection({ entities }: { entities: readonly ResolvedEntity[] }) {
  const suspects = entities.filter((entity) => entity.role === "suspect");
  const others = entities.filter((entity) => entity.role !== "suspect");
  if (entities.length === 0) return null;

  return (
    <Card className="space-y-4">
      <div>
        <h2 className="text-card font-semibold">Số điện thoại, tài khoản và đường dẫn đáng chú ý</h2>
        <p className="mt-1 text-body-sm text-muted">
          Đối chiếu với Blocklist, chỉ so khớp trong cơ sở dữ liệu. Hệ thống không mở đường dẫn nào trong nội dung bạn gửi.
        </p>
      </div>

      {suspects.length > 0 ? (
        <ul aria-label="Thông tin đáng ngờ" className="grid gap-3 sm:grid-cols-2">
          {suspects.map((entity) => (
            <SuspectEntity key={`${entity.type}:${entity.normalized_value}`} entity={entity} />
          ))}
        </ul>
      ) : null}

      {others.length > 0 ? (
        <div className="space-y-2 border-t border-line pt-4">
          <h3 className="text-caption font-semibold text-subtle">Thông tin khác được nhắc tới</h3>
          <ul className="space-y-1.5 text-body-sm text-muted">
            {others.map((entity) => (
              <li key={`${entity.type}:${entity.normalized_value}`} className="flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="text-caption text-subtle">{ENTITY_TYPE_LABEL[entity.type]}</span>
                <span className="break-all">{entity.normalized_value}</span>
                {entity.blocklist_status !== "no_report_found" ? (
                  <BlocklistStatusLabel status={entity.blocklist_status} />
                ) : null}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </Card>
  );
}
