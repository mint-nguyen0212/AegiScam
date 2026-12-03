import { Info } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { useSearchParams } from "react-router";

import { SampleDataBadge } from "@/components/feedback/badges";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { OutbreakAreaTabs } from "@/components/outbreaks/area-tabs";
import { MapCanvas, type FloatingContext } from "@/components/outbreak-map/map-canvas";
import { MapControls, type CampaignOption } from "@/components/outbreak-map/map-controls";
import { MapLegend } from "@/components/outbreak-map/map-legend";
import { MAP_BOUNDARY_NOTE, MAP_LIMITATION, describePeriod, parseMapPeriod } from "@/components/outbreak-map/labels";
import { getProvinceGeometry } from "@/components/outbreak-map/province-geometry";
import { RankingTable } from "@/components/outbreak-map/ranking-table";
import {
  BottomSheet,
  FloatingCard,
  RegionDetail,
  type RegionDetailState,
} from "@/components/outbreak-map/region-detail";
import { buildColorScale, rankRegions, type Bucket } from "@/components/outbreak-map/scale";
import { MOBILE_QUERY, useMediaQuery } from "@/components/outbreak-map/use-media-query";
import { isStatsVisible } from "@/components/outbreak-map/visibility";
import { formatNumber } from "@/components/outbreaks/labels";
import { Button, ButtonLink } from "@/components/ui/button";
import { PageHeader } from "@/components/ui/layout";
import { cn } from "@/lib/cn";
import { scrollToAnchor } from "@/lib/scroll-to-anchor";
import { useOutbreakMap, useOutbreaks, useRegionStats, type OutbreakMapPeriod } from "@/services/queries";

const RANKING_ID = "bang-xep-hang";

interface Selection {
  code: string;
  /** Khóa chiến dịch và kỳ lúc chọn. Khác khóa hiện tại thì lựa chọn không còn hiệu lực (thẻ tự đóng). */
  key: string;
}

type MobileView = "map" | "table";

function Header() {
  return (
    <>
      <OutbreakAreaTabs />
      <PageHeader
        eyebrow="Ổ dịch"
        title="Bản đồ ổ dịch"
        description="Chiến dịch này đang được cộng đồng phát hiện tập trung ở tỉnh/thành nào?"
      />
    </>
  );
}

function announcement(name: string | null, period: OutbreakMapPeriod, state: RegionDetailState | null): string {
  if (!name || !state) return "";
  if (state.kind === "loading") return `Đã chọn ${name}. Đang tải số liệu.`;
  if (state.kind === "error") return `Không tải được số liệu của ${name}.`;
  const { stats } = state;
  if (!isStatsVisible(stats)) return `${name}: Chưa đủ dữ liệu để công bố số lượng.`;
  const reporters = formatNumber(stats.reporter_count ?? 0);
  const total = typeof stats.report_total === "number" ? `, ${formatNumber(stats.report_total)} lượt báo cáo hệ thống ghi nhận` : "";
  return `${name}: ${reporters} người báo cáo khác nhau (ước tính theo thiết bị)${total}, ${describePeriod(period)}.`;
}

export function OutbreakMapPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const period = parseMapPeriod(searchParams.get("period"));
  const campaignParam = searchParams.get("campaign");
  const isMobile = useMediaQuery(MOBILE_QUERY);
  const [view, setView] = useState<MobileView>("map");
  const [selection, setSelection] = useState<Selection | null>(null);
  const triggerRef = useRef<HTMLElement | null>(null);

  const campaigns = useOutbreaks({ period: "all", page_size: 100 });
  const options = useMemo<CampaignOption[]>(
    () => campaigns.data?.items.map((item) => ({ id: item.id, title: item.title })) ?? [],
    [campaigns.data],
  );
  const campaignId = campaignParam || options[0]?.id;

  const map = useOutbreakMap({ campaignId, period });
  const key = `${campaignId ?? ""}|${period}`;
  const selectedCode = selection && selection.key === key ? selection.code : null;
  const stats = useRegionStats({ code: selectedCode, campaignId, period });

  const geometry = useMemo(() => getProvinceGeometry(), []);
  const regions = useMemo(() => map.data?.regions ?? [], [map.data]);
  // Tỉnh có hình nhưng API không nhắc tới coi như chưa có số liệu (cùng nhóm với ô bị ẩn).
  const ranking = useMemo(() => {
    const known = new Set(regions.map((item) => item.code));
    const missing = geometry.shapes
      .filter((shape) => !known.has(shape.code))
      .map((shape) => ({ code: shape.code, name: shape.name, reporter_count: null, count_hidden: true }));
    return rankRegions([...regions, ...missing]);
  }, [regions, geometry]);
  const scale = useMemo(() => buildColorScale(ranking.visible.map((item) => item.reporterCount)), [ranking]);
  const bucketByCode = useMemo(
    () => new Map<string, Bucket>(ranking.visible.map((item) => [item.code, scale.bucketOf(item.reporterCount)])),
    [ranking, scale],
  );

  const toggle = useCallback(
    (code: string, trigger: HTMLElement) => {
      triggerRef.current = trigger;
      setSelection((current) => (current && current.key === key && current.code === code ? null : { code, key }));
    },
    [key],
  );
  const close = useCallback(() => {
    setSelection(null);
    const trigger = triggerRef.current;
    if (trigger?.isConnected) trigger.focus();
  }, []);

  useEffect(() => {
    if (!selectedCode) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setSelection(null);
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [selectedCode]);

  const changeParams = (next: { campaign: string; period: OutbreakMapPeriod }) => {
    setSearchParams(new URLSearchParams({ campaign: next.campaign, period: next.period }));
  };

  if (campaigns.isPending) {
    return (
      <div className="space-y-8">
        <Header />
        <LoadingState title="Đang tải danh sách chiến dịch…" />
      </div>
    );
  }
  if (campaigns.isError) {
    return (
      <div className="space-y-8">
        <Header />
        <ErrorState
          title="Không tải được danh sách chiến dịch"
          description={campaigns.error.message}
          onRetry={() => void campaigns.refetch()}
        />
      </div>
    );
  }
  if (!campaignId) {
    return (
      <div className="space-y-8">
        <Header />
        <EmptyState
          title="Chưa có chiến dịch nào để hiển thị trên bản đồ"
          description="Bản đồ hiển thị theo từng chiến dịch đã được duyệt và công khai. Khi có chiến dịch, bạn sẽ chọn được ở đây. Trong lúc chờ, bạn có thể xem phần Danh sách."
          action={
            <ButtonLink to="/o-dich" variant="secondary">
              Xem danh sách Ổ dịch
            </ButtonLink>
          }
        />
      </div>
    );
  }

  // Chiến dịch trên URL không nằm trong 100 mục đầu của danh sách: vẫn cho chọn để người dùng thấy đang xem gì.
  const selectOptions = options.some((option) => option.id === campaignId)
    ? options
    : [{ id: campaignId, title: map.data?.campaign_title ?? campaignId }, ...options];

  const controls = (
    <MapControls
      campaigns={selectOptions}
      campaignId={campaignId}
      period={period}
      onCampaignChange={(id) => changeParams({ campaign: id, period })}
      onPeriodChange={(next) => changeParams({ campaign: campaignId, period: next })}
    />
  );

  if (map.isPending) {
    return (
      <div className="space-y-8">
        <Header />
        {controls}
        <LoadingState title="Đang tải bản đồ…" />
      </div>
    );
  }
  if (map.isError) {
    const notFound = map.error.status === 404;
    return (
      <div className="space-y-8">
        <Header />
        {controls}
        {notFound ? (
          <EmptyState
            title="Không tìm thấy chiến dịch này"
            description="Chiến dịch không tồn tại hoặc chưa được công khai. Hãy chọn chiến dịch khác trong ô Chiến dịch."
            action={
              <ButtonLink to="/o-dich/ban-do" variant="secondary">
                Chọn lại chiến dịch
              </ButtonLink>
            }
          />
        ) : (
          <ErrorState
            title="Không tải được bản đồ"
            description={map.error.message}
            onRetry={() => void map.refetch()}
          />
        )}
      </div>
    );
  }

  const data = map.data;
  const selectedName = selectedCode
    ? (regions.find((item) => item.code === selectedCode)?.name ??
      geometry.shapes.find((shape) => shape.code === selectedCode)?.name ??
      selectedCode)
    : null;
  const detailState: RegionDetailState | null = !selectedCode
    ? null
    : stats.isError
      ? { kind: "error", message: stats.error.message, onRetry: () => void stats.refetch() }
      : stats.data
        ? { kind: "ready", stats: stats.data }
        : { kind: "loading" };

  const detail =
    selectedName && detailState ? (
      <RegionDetail name={selectedName} period={period} state={detailState} onClose={close} />
    ) : null;
  const sheetOpen = isMobile && detail !== null;

  const renderFloating = ({ anchor, container }: FloatingContext) =>
    !isMobile && detail && anchor && selectedName ? (
      <FloatingCard anchor={anchor} container={container} label={`Thông tin ${selectedName}`}>
        {detail}
      </FloatingCard>
    ) : null;

  return (
    <div className={cn("space-y-6", sheetOpen && "pb-80")}>
      <div className="space-y-8">
        <Header />
        {controls}
      </div>

      <div className="flex items-start gap-3 rounded-control border border-line bg-white/[0.03] px-4 py-3 text-body-sm text-muted">
        <Info aria-hidden className="mt-0.5 size-5 shrink-0" />
        <div className="space-y-1.5">
          <p>{data.note}</p>
          <p>{MAP_LIMITATION}</p>
        </div>
      </div>

      <div role="status" aria-live="polite" className="sr-only" data-testid="region-announcement">
        {announcement(selectedName, period, detailState)}
      </div>

      <div role="group" aria-label="Cách xem" className="flex gap-2 lg:hidden">
        {(
          [
            ["map", "Bản đồ"],
            ["table", "Bảng xếp hạng"],
          ] as const
        ).map(([value, label]) => (
          <Button
            key={value}
            variant={view === value ? "primary" : "secondary"}
            aria-pressed={view === value}
            onClick={() => setView(value)}
            className="flex-1"
          >
            {label}
          </Button>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] lg:items-start">
        <section
          aria-labelledby="map-title"
          className={cn(
            "space-y-4 rounded-card border border-line bg-surface/80 p-4 sm:p-6",
            view === "table" && "hidden lg:block",
          )}
        >
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <h2 id="map-title" className="text-card font-bold">
                Bản đồ theo tỉnh/thành
              </h2>
              {data.is_sample ? <SampleDataBadge /> : null}
            </div>
            <p className="text-body-sm text-muted">
              <span className="font-semibold text-fg">{data.campaign_title}</span>, {describePeriod(data.period)}.
              Chọn một tỉnh/thành để xem chi tiết.
            </p>
            <button
              type="button"
              onClick={() => {
                flushSync(() => setView("table"));
                scrollToAnchor(RANKING_ID);
              }}
              className="sr-only rounded-control bg-brand-pink px-3 py-2 text-body-sm font-semibold text-brand-black focus:not-sr-only"
            >
              Chuyển tới bảng xếp hạng
            </button>
          </div>
          <MapCanvas
            geometry={geometry}
            bucketByCode={bucketByCode}
            selectedCode={selectedCode}
            onToggle={toggle}
            busy={map.isPlaceholderData}
            renderFloating={renderFloating}
          />
          <MapLegend scale={scale} visibleCount={ranking.visible.length} />
          <p className="text-caption text-subtle">{MAP_BOUNDARY_NOTE}</p>
        </section>

        <section
          id={RANKING_ID}
          aria-labelledby="ranking-title"
          className={cn(
            "space-y-4 rounded-card border border-line bg-surface/80 p-4 focus:outline-none sm:p-6",
            view === "map" && "hidden lg:block",
          )}
        >
          <div className="space-y-1">
            <h2 id="ranking-title" className="text-card font-bold">
              Bảng xếp hạng
            </h2>
            <p className="text-body-sm text-muted">
              Cùng số liệu với bản đồ, dành cho bạn dùng bàn phím, trình đọc màn hình hoặc không phân biệt được màu.
            </p>
          </div>
          <RankingTable ranking={ranking} selectedCode={selectedCode} onToggle={toggle} />
        </section>
      </div>

      {sheetOpen && selectedName ? <BottomSheet label={`Thông tin ${selectedName}`}>{detail}</BottomSheet> : null}
    </div>
  );
}
