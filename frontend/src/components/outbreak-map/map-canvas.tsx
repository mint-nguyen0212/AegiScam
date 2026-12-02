import { memo, useCallback, useId, useRef, useState, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";

import { cn } from "@/lib/cn";

import type { MapGeometry, Point, ProvinceShape } from "./geometry";
import type { Size } from "./placement";
import { BUCKET_COLORS, BUCKET_SIDE_COLORS, type Bucket } from "./scale";
import { useElementSize } from "./use-element-size";

/** Phần mặt trên của tỉnh lún xuống bao nhiêu đơn vị viewBox khi rê chuột hoặc khi được chọn. */
const HOVER_PRESS = 3;
const SELECTED_PRESS = 4;
const NO_DATA_SIDE = "#14141c";
const FALLBACK_FILL = "#c3286e";

export interface FloatingContext {
  /** Điểm neo của tỉnh đang chọn, tính bằng pixel trong khung bản đồ. `null` khi chưa chọn. */
  anchor: Point | null;
  container: Size;
}

interface MapCanvasProps {
  geometry: MapGeometry;
  /** Chỉ chứa các tỉnh ĐANG HIỆN. Tỉnh vắng mặt (bị ẩn hoặc không có dữ liệu) vẽ bằng nền gạch chéo. */
  bucketByCode: ReadonlyMap<string, Bucket>;
  selectedCode: string | null;
  onToggle: (code: string, trigger: HTMLElement) => void;
  /** Đang cập nhật số liệu (đổi kỳ): làm mờ nhẹ và báo `aria-busy`. */
  busy?: boolean;
  /** Vẽ thẻ nổi và đường nối bên trong khung bản đồ (chỉ màn hình rộng). */
  renderFloating?: (context: FloatingContext) => ReactNode;
}

interface RegionPathProps {
  shape: ProvinceShape;
  selected: boolean;
  onToggle: (code: string, trigger: HTMLElement) => void;
  onHover: (code: string, event: PointerEvent<SVGPathElement>) => void;
  onMove: (event: PointerEvent<SVGPathElement>) => void;
  onLeave: (code: string) => void;
  onFocusChange: (code: string, visible: boolean) => void;
}

function focusIsVisible(element: Element): boolean {
  try {
    return element.matches(":focus-visible");
  } catch {
    return true;
  }
}

interface RegionFaceProps {
  d: string;
  fill: string;
  press: number;
}

/** Mặt trên (chỉ để nhìn). Lún xuống khi rê chuột hoặc được chọn. Không nhận sự kiện, nên lún không làm chớp hover. */
const RegionFace = memo(function RegionFace({ d, fill, press }: RegionFaceProps) {
  return (
    <path
      d={d}
      fill={fill}
      stroke="#0b0b12"
      strokeWidth={0.8}
      strokeLinejoin="round"
      style={{ transform: `translateY(${press}px)`, transition: "transform 120ms ease-out" }}
      className="motion-reduce:transition-none"
    />
  );
});

/**
 * Vùng bắt sự kiện của một tỉnh: nút trong suốt nằm trên cùng, cố định vị trí. `aria-label` chỉ chứa tên,
 * không bao giờ có số.
 */
const RegionPath = memo(function RegionPath({
  shape,
  selected,
  onToggle,
  onHover,
  onMove,
  onLeave,
  onFocusChange,
}: RegionPathProps) {
  const toggle = (element: Element) => onToggle(shape.code, element as HTMLElement);
  const onKeyDown = (event: KeyboardEvent<SVGPathElement>) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      toggle(event.currentTarget);
    }
  };
  return (
    <path
      d={shape.d}
      role="button"
      tabIndex={0}
      aria-label={shape.name}
      aria-pressed={selected}
      data-region-code={shape.code}
      fill="transparent"
      style={{ cursor: "pointer" }}
      className="outline-none"
      onClick={(event) => toggle(event.currentTarget)}
      onKeyDown={onKeyDown}
      onPointerEnter={(event) => onHover(shape.code, event)}
      onPointerMove={onMove}
      onPointerLeave={() => onLeave(shape.code)}
      onFocus={(event) => onFocusChange(shape.code, focusIsVisible(event.currentTarget))}
      onBlur={() => onFocusChange(shape.code, false)}
    />
  );
});

interface Hover {
  code: string;
  x: number;
  y: number;
}

/**
 * Bản đồ SVG pseudo-3D: mỗi tỉnh có "mặt bên" (đường path thứ hai dịch xuống, màu đậm, có bóng) nằm dưới
 * "mặt trên" tô màu theo thang phân vị. Mọi mặt bên vẽ trước mọi mặt trên, nên mặt bên không bao giờ che
 * tỉnh khác. Lớp phủ cuối cùng vẽ viền nhấn cho tỉnh đang rê chuột, đang chọn hoặc đang focus bàn phím.
 */
export function MapCanvas({ geometry, bucketByCode, selectedCode, onToggle, busy, renderFloating }: MapCanvasProps) {
  const uid = useId().replace(/:/g, "");
  const hatchId = `${uid}-hatch`;
  const shadowId = `${uid}-shadow`;
  const containerRef = useRef<HTMLDivElement>(null);
  const container = useElementSize(containerRef, { width: geometry.width, height: geometry.height });
  const [hover, setHover] = useState<Hover | null>(null);
  const [focusRing, setFocusRing] = useState<string | null>(null);

  const relative = useCallback((event: PointerEvent<SVGPathElement>) => {
    const rect = containerRef.current?.getBoundingClientRect();
    return { x: event.clientX - (rect?.left ?? 0), y: event.clientY - (rect?.top ?? 0) };
  }, []);
  const onHover = useCallback(
    (code: string, event: PointerEvent<SVGPathElement>) => {
      // Chạm không có hover: chỉ chuột và bút mới hiện tooltip.
      if (event.pointerType === "touch") return;
      setHover({ code, ...relative(event) });
    },
    [relative],
  );
  const onMove = useCallback(
    (event: PointerEvent<SVGPathElement>) => {
      if (event.pointerType === "touch") return;
      const point = relative(event);
      setHover((current) => (current ? { ...current, ...point } : current));
    },
    [relative],
  );
  const onLeave = useCallback((code: string) => {
    setHover((current) => (current?.code === code ? null : current));
  }, []);
  const onFocusChange = useCallback((code: string, visible: boolean) => {
    setFocusRing((current) => (visible ? code : current === code ? null : current));
  }, []);

  const shapeByCode = new Map(geometry.shapes.map((shape) => [shape.code, shape]));
  const scale = container.width / geometry.width;
  const selectedShape = selectedCode ? shapeByCode.get(selectedCode) : undefined;
  const anchor: Point | null = selectedShape
    ? [selectedShape.anchor[0] * scale, selectedShape.anchor[1] * scale]
    : null;
  const hoverShape = hover ? shapeByCode.get(hover.code) : undefined;
  const focusShape = focusRing ? shapeByCode.get(focusRing) : undefined;

  const overlay = (shape: ProvinceShape, key: string, press: number, kind: "hover" | "selected" | "focus") => (
    <g key={key} style={{ transform: `translateY(${press}px)` }}>
      {kind === "focus" ? (
        <path d={shape.d} fill="none" stroke="#fb2576" strokeOpacity={0.75} strokeWidth={7} strokeLinejoin="round" />
      ) : null}
      <path
        d={shape.d}
        fill={kind === "focus" ? "none" : kind === "selected" ? "rgb(255 255 255 / 0.12)" : "rgb(255 255 255 / 0.16)"}
        stroke={kind === "hover" ? "#ffd1e3" : "#ffffff"}
        strokeWidth={kind === "focus" ? 2.5 : 2.2}
        strokeLinejoin="round"
      />
    </g>
  );

  return (
    <div ref={containerRef} className="relative">
      <svg
        viewBox={`0 0 ${geometry.width} ${geometry.height}`}
        role="group"
        aria-label="Bản đồ Việt Nam theo tỉnh/thành"
        aria-busy={busy ? true : undefined}
        className={cn("block h-auto w-full select-none transition-opacity", busy && "opacity-60")}
        onClick={(event) => {
          // Bấm ra vùng trống (biển) thì bỏ chọn.
          if (event.target === event.currentTarget && selectedCode) {
            onToggle(selectedCode, event.currentTarget as unknown as HTMLElement);
          }
        }}
      >
        <defs>
          <pattern id={hatchId} width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="7" height="7" fill="#262632" />
            <line x1="0" y1="0" x2="0" y2="7" stroke="#4a4a5e" strokeWidth="2.4" />
          </pattern>
          <filter id={shadowId} x="-10%" y="-10%" width="120%" height="125%">
            <feDropShadow dx="0" dy="5" stdDeviation="5" floodColor="#000000" floodOpacity="0.55" />
          </filter>
        </defs>

        <g aria-hidden="true" filter={`url(#${shadowId})`} pointerEvents="none">
          {geometry.shapes.map((shape) => {
            const bucket = bucketByCode.get(shape.code);
            const side = bucket === undefined ? NO_DATA_SIDE : (BUCKET_SIDE_COLORS[bucket] ?? NO_DATA_SIDE);
            return (
              <path
                key={shape.code}
                d={shape.d}
                transform={`translate(0 ${geometry.depth})`}
                fill={side}
                stroke={side}
                strokeWidth={1}
                strokeLinejoin="round"
              />
            );
          })}
        </g>

        <g aria-hidden="true" pointerEvents="none">
          {geometry.shapes.map((shape) => {
            const bucket = bucketByCode.get(shape.code);
            const press = shape.code === selectedCode ? SELECTED_PRESS : shape.code === hover?.code ? HOVER_PRESS : 0;
            return (
              <RegionFace
                key={shape.code}
                d={shape.d}
                fill={bucket === undefined ? `url(#${hatchId})` : (BUCKET_COLORS[bucket] ?? FALLBACK_FILL)}
                press={press}
              />
            );
          })}
        </g>

        <g aria-hidden="true" pointerEvents="none">
          {hoverShape && hoverShape.code !== selectedCode
            ? overlay(hoverShape, "hover", HOVER_PRESS, "hover")
            : null}
          {selectedShape ? overlay(selectedShape, "selected", SELECTED_PRESS, "selected") : null}
          {focusShape ? overlay(focusShape, "focus", focusShape.code === selectedCode ? SELECTED_PRESS : 0, "focus") : null}
        </g>

        <g aria-hidden="true" pointerEvents="none" fontSize="15" fill="#b4b4c0" textAnchor="middle">
          {geometry.islandLabels.map((label) => (
            <text key={label.text} x={label.x} y={label.y}>
              {label.text}
            </text>
          ))}
        </g>

        <g>
          {geometry.shapes.map((shape) => (
            <RegionPath
              key={shape.code}
              shape={shape}
              selected={shape.code === selectedCode}
              onToggle={onToggle}
              onHover={onHover}
              onMove={onMove}
              onLeave={onLeave}
              onFocusChange={onFocusChange}
            />
          ))}
        </g>
      </svg>

      {hover && hoverShape ? (
        <div
          aria-hidden="true"
          data-testid="region-tooltip"
          className="pointer-events-none absolute z-30 rounded-control border border-line-strong bg-black/90 px-2.5 py-1 text-caption font-semibold whitespace-nowrap text-fg shadow-lg"
          style={{ left: hover.x, top: hover.y, transform: "translate(-50%, calc(-100% - 14px))" }}
        >
          {hoverShape.name}
        </div>
      ) : null}

      {renderFloating ? renderFloating({ anchor, container }) : null}
    </div>
  );
}
