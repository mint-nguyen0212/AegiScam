import { Info } from "lucide-react";
import { useSearchParams } from "react-router";

import { EmptyState, ErrorState } from "@/components/feedback/states";
import {
  filtersToQuery,
  filtersToSearch,
  hasActiveFilters,
  PAGE_SIZE,
  parseFilters,
  type OutbreakFilters,
} from "@/components/outbreaks/filters";
import { OutbreakAreaTabs } from "@/components/outbreaks/area-tabs";
import { OutbreakCard } from "@/components/outbreaks/outbreak-card";
import { OutbreakFiltersBar } from "@/components/outbreaks/outbreak-filters";
import { OutbreakListSkeleton } from "@/components/outbreaks/outbreak-skeleton";
import { Pagination } from "@/components/outbreaks/pagination";
import { DEFAULT_PERIOD, OUTBREAK_NOTE, periodPhrase } from "@/components/outbreaks/labels";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/ui/layout";
import { useOutbreaks } from "@/services/queries";

export function OutbreaksPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const filters = parseFilters(searchParams);
  const active = hasActiveFilters(filters);
  const listSearch = filtersToSearch(filters);
  const outbreaks = useOutbreaks(filtersToQuery(filters));

  function go(next: OutbreakFilters) {
    setSearchParams(new URLSearchParams(filtersToSearch(next)));
  }

  /** Đổi bộ lọc thì về trang 1. */
  function changeFilter(patch: Partial<Pick<OutbreakFilters, "period" | "scenario" | "group">>) {
    go({ ...filters, ...patch, page: 1 });
  }

  const resetFilters = () => go({ period: DEFAULT_PERIOD, scenario: null, group: null, page: 1 });

  let content;
  if (outbreaks.isPending) {
    content = <OutbreakListSkeleton count={Math.min(PAGE_SIZE, 6)} />;
  } else if (outbreaks.isError) {
    content = (
      <ErrorState
        title="Không tải được danh sách Ổ dịch"
        description={outbreaks.error.message}
        onRetry={() => void outbreaks.refetch()}
      />
    );
  } else {
    const { items, total, page, page_size: pageSize } = outbreaks.data;
    const totalPages = Math.max(1, Math.ceil(total / pageSize));
    if (total === 0) {
      content = (
        <EmptyState
          title="Không có chiến dịch khớp bộ lọc"
          description={
            active
              ? "Thử đổi hoặc bỏ bớt bộ lọc để xem thêm chiến dịch."
              : `Chưa có chiến dịch nào được công bố trong ${periodPhrase(filters.period)}.`
          }
          action={
            active ? (
              <Button variant="secondary" onClick={resetFilters}>
                Xóa bộ lọc
              </Button>
            ) : (
              <Button variant="secondary" onClick={() => changeFilter({ period: "all" })}>
                Xem toàn bộ thời gian
              </Button>
            )
          }
        />
      );
    } else if (items.length === 0) {
      content = (
        <EmptyState
          title="Trang này không có dữ liệu"
          description={`Danh sách hiện chỉ có ${totalPages} trang.`}
          action={
            <Button variant="secondary" onClick={() => go({ ...filters, page: 1 })}>
              Về trang 1
            </Button>
          }
        />
      );
    } else {
      content = (
        <div className="space-y-6">
          <p className="text-body-sm text-muted">
            {total} chiến dịch khớp bộ lọc, hiển thị {(page - 1) * pageSize + 1} đến{" "}
            {(page - 1) * pageSize + items.length}.
          </p>
          <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {items.map((item) => (
              <li key={item.id}>
                <OutbreakCard item={item} listSearch={listSearch} />
              </li>
            ))}
          </ul>
          <Pagination page={page} totalPages={totalPages} onChange={(next) => go({ ...filters, page: next })} />
        </div>
      );
    }
  }

  return (
    <div className="space-y-8">
      <OutbreakAreaTabs />
      <PageHeader
        eyebrow="Ổ dịch"
        title="Ổ dịch lừa đảo"
        description="Các chiến dịch lừa đảo đã được duyệt và công khai: kịch bản, dấu hiệu nhận biết và diễn biến theo thời gian."
      />

      <div className="flex items-start gap-3 rounded-control border border-line bg-white/[0.03] px-4 py-3 text-body-sm text-muted">
        <Info aria-hidden className="mt-0.5 size-5 shrink-0" />
        <p>{OUTBREAK_NOTE}</p>
      </div>

      <OutbreakFiltersBar filters={filters} active={active} onChange={changeFilter} onReset={resetFilters} />

      <div aria-live="polite">
        {content}
      </div>
    </div>
  );
}
