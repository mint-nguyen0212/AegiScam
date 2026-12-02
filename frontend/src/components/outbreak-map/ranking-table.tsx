import { formatNumber } from "@/components/outbreaks/labels";
import { cn } from "@/lib/cn";

import type { RankedRegions } from "./scale";

interface RankingTableProps {
  ranking: RankedRegions;
  selectedCode: string | null;
  onToggle: (code: string, trigger: HTMLElement) => void;
}

function RowButton({
  code,
  name,
  selected,
  onToggle,
}: {
  code: string;
  name: string;
  selected: boolean;
  onToggle: RankingTableProps["onToggle"];
}) {
  return (
    <button
      type="button"
      aria-pressed={selected}
      data-region-code={code}
      onClick={(event) => onToggle(code, event.currentTarget)}
      className={cn(
        "rounded-control px-2 py-1 text-left font-semibold underline-offset-4 transition-colors hover:bg-white/[0.08] hover:underline",
        selected && "bg-brand-pink/20 text-fg",
      )}
    >
      {name}
    </button>
  );
}

/**
 * Bảng xếp hạng thay thế cho bản đồ (bàn phím, trình đọc màn hình, không dựa vào màu). Chỉ các tỉnh đang
 * hiện có số. Tỉnh chưa đủ dữ liệu chỉ có TÊN, không có số, kể cả khi API lỡ gửi kèm.
 */
export function RankingTable({ ranking, selectedCode, onToggle }: RankingTableProps) {
  const { visible, hidden } = ranking;
  return (
    <div className="space-y-6">
      {visible.length > 0 ? (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-body-sm">
            <caption className="sr-only">
              Số người báo cáo khác nhau (ước tính theo thiết bị) theo tỉnh/thành, xếp từ nhiều đến ít
            </caption>
            <thead>
              <tr className="border-b border-line text-left text-caption text-subtle">
                <th scope="col" className="w-12 py-2 pr-2 font-semibold">
                  Hạng
                </th>
                <th scope="col" className="py-2 pr-2 font-semibold">
                  Tỉnh/thành
                </th>
                <th scope="col" className="py-2 text-right font-semibold">
                  Người báo cáo
                </th>
              </tr>
            </thead>
            <tbody>
              {visible.map((item) => (
                <tr key={item.code} className="border-b border-line/60">
                  <td className="py-1 pr-2 text-subtle tabular-nums">{item.rank}</td>
                  <th scope="row" className="py-1 pr-2 text-left font-normal">
                    <RowButton code={item.code} name={item.name} selected={item.code === selectedCode} onToggle={onToggle} />
                  </th>
                  <td className="py-1 text-right font-semibold tabular-nums">{formatNumber(item.reporterCount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="rounded-control border border-line bg-white/[0.03] px-4 py-3 text-body-sm text-muted">
          Chưa có tỉnh/thành nào đủ dữ liệu để công bố số lượng trong khoảng thời gian này.
        </p>
      )}

      {hidden.length > 0 ? (
        <section aria-labelledby="ranking-hidden-title" className="space-y-2">
          <h3 id="ranking-hidden-title" className="text-body-sm font-bold">
            Chưa đủ dữ liệu
          </h3>
          <p className="text-caption text-subtle">
            Các tỉnh/thành này chưa có đủ người báo cáo khác nhau để công bố số lượng, nên không hiển thị số.
          </p>
          <ul className="flex flex-wrap gap-1.5" data-testid="ranking-hidden-list">
            {hidden.map((item) => (
              <li key={item.code}>
                <RowButton
                  code={item.code}
                  name={item.name}
                  selected={item.code === selectedCode}
                  onToggle={onToggle}
                />
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}
