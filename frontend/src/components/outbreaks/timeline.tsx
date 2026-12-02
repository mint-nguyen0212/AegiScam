import type { CampaignDetail } from "@/services/queries";

import { formatDate } from "./labels";

type TimelineEvent = NonNullable<CampaignDetail["timeline"]>[number];

/** Sắp theo thời gian tăng dần. Ngày dạng ISO nên so chuỗi là đủ; sort ổn định nên mốc cùng ngày giữ thứ tự gốc. */
function sortTimeline(events: readonly TimelineEvent[]): TimelineEvent[] {
  return [...events].sort((a, b) => a.date.localeCompare(b.date));
}

/**
 * Danh sách mốc dọc theo thời gian. `TimelineEvent` chỉ có ngày và mô tả, không có số liệu, nên dùng danh sách
 * thay cho biểu đồ.
 */
export function Timeline({ events }: { events: readonly TimelineEvent[] }) {
  return (
    <ol aria-label="Các mốc theo thời gian" className="relative ml-2 space-y-6 border-l border-line-strong pl-6">
      {sortTimeline(events).map((event, index) => (
        <li key={`${event.date}:${index}`} className="relative">
          <span
            aria-hidden
            className="absolute top-1.5 -left-[1.9rem] size-3 rounded-full border-2 border-canvas bg-brand-pink"
          />
          <time dateTime={event.date} className="text-body-sm font-semibold text-brand-pink">
            {formatDate(event.date)}
          </time>
          <p className="mt-1 text-body">{event.event}</p>
        </li>
      ))}
    </ol>
  );
}
