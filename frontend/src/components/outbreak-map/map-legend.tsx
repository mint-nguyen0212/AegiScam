import { formatNumber } from "@/components/outbreaks/labels";

import { REPORTERS_LABEL } from "./labels";
import { BUCKET_COLORS, type ColorScale } from "./scale";

function rangeText(range: { min: number; max: number } | null | undefined): string {
  if (!range) return "–";
  return range.min === range.max ? formatNumber(range.min) : `${formatNumber(range.min)}–${formatNumber(range.max)}`;
}

/** Hai chú giải luôn hiện: thang màu 5 bậc (kèm khoảng số thực tế) và ô gạch chéo cho tỉnh chưa công bố số. */
export function MapLegend({ scale, visibleCount }: { scale: ColorScale; visibleCount: number }) {
  return (
    <div role="group" aria-label="Chú giải bản đồ" className="space-y-3 text-caption text-muted">
      <div className="space-y-2">
        <p className="font-semibold text-fg">{REPORTERS_LABEL}</p>
        <ul className="flex flex-wrap gap-x-5 gap-y-2" data-testid="legend-scale">
          {BUCKET_COLORS.map((color, index) => (
            <li key={color} className="flex items-center gap-2">
              <span aria-hidden className="size-4 rounded-sm border border-white/20" style={{ backgroundColor: color }} />
              <span>{rangeText(scale.ranges[index])}</span>
            </li>
          ))}
        </ul>
        <p className="text-subtle">
          {visibleCount > 0
            ? "Màu càng sáng thì càng nhiều người báo cáo. Thang chia theo phân vị của các tỉnh/thành đang hiện số liệu."
            : "Chưa có tỉnh/thành nào đủ dữ liệu để tô màu."}
        </p>
      </div>
      <p className="flex items-center gap-2" data-testid="legend-hidden">
        <span
          aria-hidden
          className="size-4 shrink-0 rounded-sm border border-white/20"
          style={{
            backgroundColor: "#262632",
            backgroundImage: "repeating-linear-gradient(45deg, transparent 0 3px, #4a4a5e 3px 5px)",
          }}
        />
        <span>Chưa đủ dữ liệu để công bố số lượng, hoặc chưa có số liệu.</span>
      </p>
    </div>
  );
}
