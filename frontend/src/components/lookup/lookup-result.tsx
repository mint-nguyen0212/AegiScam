import { Info } from "lucide-react";
import { Disclaimer } from "@/components/feedback/notices";
import { SampleDataBadge } from "@/components/feedback/badges";
import { ButtonLink } from "@/components/ui/button";
import { Card } from "@/components/ui/layout";
import { cn } from "@/lib/cn";
import type { BlocklistLookupResponse } from "@/services/queries";
import { getLookupConfig, type LookupType } from "./lookup-config";
import { StatusBadge, type BlocklistStatus } from "./status-badge";

const HEADLINES: Record<BlocklistStatus, string> = {
  reported: "Đã có báo cáo về mục này",
  pending_verification: "Đang chờ xác minh",
  no_report_found: "Hiện chưa ghi nhận báo cáo nào. Điều này không có nghĩa là an toàn.",
};

const dateFormat = new Intl.DateTimeFormat("vi-VN", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  timeZone: "Asia/Ho_Chi_Minh",
});

function formatDate(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? null : dateFormat.format(date);
}

/** Câu số liệu theo kiro.md §4 mục 12: nêu khoảng thời gian và nói "hệ thống ghi nhận lượt báo cáo". */
function describeReportCount(data: BlocklistLookupResponse): string | null {
  if (data.report_count === null || data.report_count === undefined) return null;
  const first = formatDate(data.first_reported_at);
  const last = formatDate(data.last_reported_at);
  const count = `Hệ thống ghi nhận ${data.report_count} lượt báo cáo`;
  if (first && last) {
    return first === last ? `${count} trong ngày ${first}.` : `${count} từ ${first} đến ${last}.`;
  }
  return `${count} trong dữ liệu hiện có.`;
}

/**
 * Giá trị người dùng tra cứu chỉ hiển thị dạng chữ (`<code>`), không bao giờ là `<a>` và không tự mở
 * (kiro.md §4 mục 9).
 */
function ValueLine({ type, data }: { type: LookupType; data: BlocklistLookupResponse }) {
  const config = getLookupConfig(type);
  return (
    <div>
      <p className="text-caption font-semibold text-muted">{config.resultLabel}</p>
      <p className="mt-1">
        <code className="font-mono text-card font-semibold break-all text-fg">{data.display_value}</code>
      </p>
      {data.normalized_value !== data.display_value ? (
        <p className="mt-1 text-caption text-subtle">
          Giá trị đã chuẩn hóa để so khớp: <code className="font-mono break-all">{data.normalized_value}</code>
        </p>
      ) : null}
    </div>
  );
}

export function LookupResult({ data }: { data: BlocklistLookupResponse }) {
  const noReport = data.status === "no_report_found";
  const countText = describeReportCount(data);
  const relatedCount = data.related_campaign_ids?.length ?? 0;
  const recommendations = data.recommendations ?? [];
  return (
    <Card data-testid="lookup-result" data-status={data.status} className="space-y-6">
      <div className="flex flex-wrap items-center gap-2">
        <StatusBadge status={data.status} />
        {data.is_sample ? <SampleDataBadge /> : null}
      </div>

      <ValueLine type={data.type} data={data} />

      <div className="space-y-3">
        <h2 className={cn("font-bold", noReport ? "text-section" : "text-card")}>{HEADLINES[data.status]}</h2>
        {countText ? <p className="text-body text-muted">{countText}</p> : null}
        {relatedCount > 0 ? (
          <p className="text-body-sm text-muted">Có liên quan tới {relatedCount} chiến dịch đã ghi nhận.</p>
        ) : null}
      </div>

      <div
        className={cn(
          "flex items-start gap-3 rounded-control border px-4 py-3 text-body-sm text-fg",
          noReport ? "border-line-strong bg-white/[0.06]" : "border-line bg-white/[0.03]",
        )}
      >
        <Info aria-hidden className="mt-0.5 size-5 shrink-0 text-muted" />
        <p>{data.disclaimer}</p>
      </div>

      {recommendations.length > 0 ? (
        <div>
          <h3 className="text-body font-semibold">Nên làm gì</h3>
          <ul className="mt-2 list-disc space-y-1.5 pl-5 text-body-sm text-muted">
            {recommendations.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      ) : null}

      <div className="flex flex-wrap items-center gap-3">
        <ButtonLink to="/phan-tich" variant="secondary">
          Phân tích nội dung liên quan
        </ButtonLink>
      </div>

      <Disclaimer>Kết quả chỉ phản ánh các báo cáo đã ghi nhận, không thay thế việc xác minh của bạn.</Disclaimer>
    </Card>
  );
}
