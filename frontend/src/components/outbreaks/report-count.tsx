import { COUNT_HIDDEN_TEXT, formatNumber } from "./labels";

interface ReportCountProps {
  reportCount: number | null | undefined;
  countHidden: boolean;
  /** Phần nêu khoảng thời gian, ví dụ "trong 30 ngày gần nhất" hoặc "từ 10/11/2026 đến 27/11/2026". */
  span: string;
  className?: string;
}

/**
 * Số lượt báo cáo theo kiro.md §4 mục 10 và 12: dưới ngưỡng 5 người báo cáo thì chỉ hiển thị thông báo
 * "chưa đủ dữ liệu", không bao giờ hiển thị số (kể cả 0). Có số thì luôn nêu khoảng thời gian và dùng
 * cách nói "hệ thống ghi nhận lượt báo cáo".
 */
export function ReportCount({ reportCount, countHidden, span, className }: ReportCountProps) {
  if (countHidden || reportCount === null || reportCount === undefined) {
    return (
      <p className={className} data-count-hidden="true">
        {COUNT_HIDDEN_TEXT}
      </p>
    );
  }
  return (
    <p className={className} data-count-hidden="false">
      {`Hệ thống ghi nhận ${formatNumber(reportCount)} lượt báo cáo ${span}`}
    </p>
  );
}
