import { LoaderCircle, RotateCcw, X } from "lucide-react";
import { useRef, type ReactNode } from "react";

import { SampleDataBadge } from "@/components/feedback/badges";
import { formatDate, formatNumber } from "@/components/outbreaks/labels";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/cn";
import type { OutbreakMapPeriod, RegionStats } from "@/services/queries";

import type { Point } from "./geometry";
import {
  HIDDEN_EXPLANATION,
  HIDDEN_HEADLINE,
  LAST_REPORTED_LABEL,
  PERIOD_LABEL,
  REPORT_TOTAL_LABEL,
  REPORTERS_LABEL,
  describePeriod,
} from "./labels";
import { placeCard, type Size } from "./placement";
import { useElementSize } from "./use-element-size";
import { isStatsVisible } from "./visibility";

export type RegionDetailState =
  | { kind: "loading" }
  | { kind: "error"; message: string; onRetry: () => void }
  | { kind: "ready"; stats: RegionStats };

function capitalize(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

interface RegionDetailProps {
  name: string;
  period: OutbreakMapPeriod;
  state: RegionDetailState;
  onClose: () => void;
}

/** Nội dung dùng chung cho thẻ nổi (màn hình rộng) và panel dưới (mobile). */
export function RegionDetail({ name, period, state, onClose }: RegionDetailProps) {
  return (
    <div className="space-y-3">
      <div className="flex items-start justify-between gap-3">
        <h3 className="text-card font-bold">
          {name}
        </h3>
        <button
          type="button"
          onClick={onClose}
          aria-label={`Đóng thông tin ${name}`}
          className="-mt-1 -mr-1 grid size-9 shrink-0 place-items-center rounded-control text-muted transition-colors hover:bg-white/[0.08] hover:text-fg"
        >
          <X aria-hidden className="size-5" />
        </button>
      </div>
      <RegionDetailContent period={period} state={state} />
    </div>
  );
}

function RegionDetailContent({ period, state }: { period: OutbreakMapPeriod; state: RegionDetailState }) {
  if (state.kind === "loading") {
    return (
      <p role="status" className="flex items-center gap-2 text-body-sm text-muted">
        <LoaderCircle aria-hidden className="size-4 animate-spin text-brand-pink" />
        Đang tải số liệu…
      </p>
    );
  }
  if (state.kind === "error") {
    return (
      <div role="alert" className="space-y-3">
        <p className="text-body-sm text-muted">{state.message}</p>
        <Button variant="secondary" onClick={state.onRetry}>
          <RotateCcw aria-hidden className="size-4" />
          Thử lại
        </Button>
      </div>
    );
  }
  const { stats } = state;
  if (!isStatsVisible(stats)) {
    // Ô bị ẩn: chỉ thông điệp và giải thích, không có bất kỳ số nào.
    return (
      <div className="space-y-3" data-count-hidden="true">
        <p className="text-body font-semibold">{HIDDEN_HEADLINE}</p>
        <p className="text-body-sm text-muted">{HIDDEN_EXPLANATION}</p>
        {stats.is_sample ? <SampleDataBadge /> : null}
      </div>
    );
  }
  return (
    <div className="space-y-3" data-count-hidden="false">
      <div>
        <p className="text-caption text-subtle">{REPORTERS_LABEL}</p>
        <p className="text-section leading-tight font-bold text-brand-pink">{formatNumber(stats.reporter_count ?? 0)}</p>
      </div>
      <dl className="grid grid-cols-2 gap-x-3 gap-y-2 text-body-sm">
        {typeof stats.report_total === "number" ? (
          <div>
            <dt className="text-caption text-subtle">{REPORT_TOTAL_LABEL}</dt>
            <dd className="font-semibold">{formatNumber(stats.report_total)}</dd>
          </div>
        ) : null}
        {stats.last_reported_on ? (
          <div>
            <dt className="text-caption text-subtle">{LAST_REPORTED_LABEL}</dt>
            <dd className="font-semibold">
              <time dateTime={stats.last_reported_on}>{formatDate(stats.last_reported_on)}</time>
            </dd>
          </div>
        ) : null}
        <div className="col-span-2">
          <dt className="text-caption text-subtle">{PERIOD_LABEL}</dt>
          <dd className="font-semibold">{capitalize(describePeriod(period))}</dd>
        </div>
      </dl>
      {stats.is_sample ? <SampleDataBadge /> : null}
    </div>
  );
}
const CARD_WIDTH = 288;
const CARD_FALLBACK: Size = { width: CARD_WIDTH, height: 300 };

interface FloatingCardProps {
  anchor: Point;
  container: Size;
  label: string;
  children: ReactNode;
}

/**
 * Thẻ nổi cạnh tỉnh kèm đường nối. Tự lật trái/phải, trên/dưới theo chỗ trống và kẹp trong khung bản đồ.
 * Đường nối và chấm neo chỉ để trang trí (`aria-hidden`).
 */
export function FloatingCard({ anchor, container, label, children }: FloatingCardProps) {
  const cardRef = useRef<HTMLElement>(null);
  const card = useElementSize(cardRef, CARD_FALLBACK);
  const placement = placeCard({ anchor, container, card, gap: 32 });
  const [x1, y1] = placement.line.from;
  const [x2, y2] = placement.line.to;
  return (
    <>
      <svg
        aria-hidden="true"
        data-testid="leader-line"
        data-side={placement.side}
        className="pointer-events-none absolute inset-0 z-10 size-full overflow-visible"
      >
        <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#ffffff" strokeOpacity={0.85} strokeWidth={1.5} />
        <circle cx={x1} cy={y1} r={5} fill="#fb2576" stroke="#ffffff" strokeWidth={1.5} />
      </svg>
      <section
        ref={cardRef}
        aria-label={label}
        data-testid="region-card"
        className={cn(
          "absolute z-20 rounded-card border border-line-strong bg-surface-raised/95 p-4 shadow-2xl backdrop-blur-md",
        )}
        style={{ left: placement.left, top: placement.top, width: CARD_WIDTH }}
      >
        {children}
      </section>
    </>
  );
}

/** Panel cố định ở đáy màn hình cho mobile (không có thẻ nổi, không có đường nối). */
export function BottomSheet({ label, children }: { label: string; children: ReactNode }) {
  return (
    <section
      aria-label={label}
      data-testid="region-sheet"
      className="fixed inset-x-0 bottom-0 z-40 max-h-[70dvh] overflow-y-auto rounded-t-card border-t border-line-strong bg-surface-raised p-5 pb-[max(1.25rem,env(safe-area-inset-bottom))] shadow-[0_-12px_40px_rgb(0_0_0/0.6)]"
    >
      {children}
    </section>
  );
}
