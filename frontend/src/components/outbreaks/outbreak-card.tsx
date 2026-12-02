import { Link } from "react-router";

import { SampleDataBadge } from "@/components/feedback/badges";
import type { OutbreakPage } from "@/services/queries";

import { AUDIENCE_LABEL, formatDate, periodPhrase, SCENARIO_LABEL, type OutbreakPeriod } from "./labels";
import { ReportCount } from "./report-count";
import { Tag } from "./tag";

type OutbreakItem = OutbreakPage["items"][number];

interface OutbreakCardProps {
  item: OutbreakItem;
  period: OutbreakPeriod;
  /** Chuỗi query của danh sách (`?period=...`), đưa sang trang chi tiết để nút Quay lại giữ bộ lọc. */
  listSearch: string;
}

/** Thẻ một chiến dịch. Cả thẻ bấm được qua liên kết ở tiêu đề (lớp phủ `after:`), nên chỉ có một điểm dừng bàn phím. */
export function OutbreakCard({ item, period, listSearch }: OutbreakCardProps) {
  const audiences = item.audience_groups ?? [];
  return (
    <article
      data-testid="outbreak-card"
      className="relative flex h-full flex-col gap-4 rounded-card border border-line bg-surface/80 p-5 transition-colors hover:border-line-strong has-[a:focus-visible]:border-brand-pink"
    >
      <div className="flex flex-wrap items-center gap-2">
        <Tag>{SCENARIO_LABEL[item.scenario_family]}</Tag>
        {item.is_sample ? <SampleDataBadge /> : null}
      </div>

      <h2 className="text-card font-semibold">
        <Link
          to={`/o-dich/${encodeURIComponent(item.id)}`}
          state={{ listSearch }}
          className="rounded-control outline-offset-4 after:absolute after:inset-0 after:content-['']"
        >
          {item.title}
        </Link>
      </h2>

      {audiences.length > 0 ? (
        <p className="text-body-sm text-muted">
          <span className="font-semibold text-fg">Nhóm đối tượng: </span>
          {audiences.map((group) => AUDIENCE_LABEL[group]).join(", ")}
        </p>
      ) : null}

      <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-body-sm">
        <div>
          <dt className="text-caption text-subtle">Lần đầu ghi nhận</dt>
          <dd className="font-semibold">
            <time dateTime={item.first_seen}>{formatDate(item.first_seen)}</time>
          </dd>
        </div>
        <div>
          <dt className="text-caption text-subtle">Lần gần nhất</dt>
          <dd className="font-semibold">
            <time dateTime={item.last_seen}>{formatDate(item.last_seen)}</time>
          </dd>
        </div>
      </dl>

      <ReportCount
        reportCount={item.report_count}
        countHidden={item.count_hidden}
        span={`trong ${periodPhrase(period)}`}
        className="mt-auto border-t border-line pt-4 text-body-sm text-muted"
      />
    </article>
  );
}
