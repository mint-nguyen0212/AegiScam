/**
 * Hình học bản đồ: chiếu GeoJSON 34 tỉnh/thành ra đường path SVG bằng d3-geo (T-13F).
 *
 * Hàm thuần, không phụ thuộc React. `fitWidth` đảm bảo TOÀN BỘ lãnh thổ (gồm Hoàng Sa và Trường Sa)
 * nằm trong khung nhìn, nên chiều cao khung do hình học quyết định, không phải hằng số.
 */
import { geoMercator, geoPath } from "d3-geo";

export type Point = readonly [number, number];

export interface ProvinceFeature {
  type: "Feature";
  properties: { code: string; name: string };
  geometry: { type: "MultiPolygon"; coordinates: number[][][][] };
}

export interface ProvinceCollection {
  type: "FeatureCollection";
  features: ProvinceFeature[];
}

export interface ProvinceShape {
  code: string;
  name: string;
  /** Đường path SVG trong hệ tọa độ viewBox. */
  d: string;
  /** Điểm neo cho đường nối của thẻ nổi, luôn nằm trong phần lớn nhất của tỉnh. */
  anchor: Point;
  /** [[x0, y0], [x1, y1]] của path trong hệ tọa độ viewBox. */
  bounds: readonly [Point, Point];
}

export interface IslandLabel {
  text: string;
  x: number;
  y: number;
}

export interface MapGeometry {
  width: number;
  height: number;
  /** Độ dày "khối" (px trong viewBox) mà bản đồ chừa lại ở đáy. */
  depth: number;
  shapes: ProvinceShape[];
  islandLabels: IslandLabel[];
}

export interface GeometryOptions {
  width?: number;
  padding?: number;
  depth?: number;
}

/** Quần đảo thuộc Đà Nẵng (21) và Khánh Hòa (23). Đảo nằm phía đông kinh tuyến này, đất liền thì không. */
const ISLAND_LONGITUDE = 110;
const ISLAND_GROUPS: readonly { code: string; text: string }[] = [
  { code: "21", text: "Quần đảo Hoàng Sa (Đà Nẵng)" },
  { code: "23", text: "Quần đảo Trường Sa (Khánh Hòa)" },
];

function ringArea(ring: readonly Point[]): number {
  let sum = 0;
  for (let i = 0; i < ring.length; i += 1) {
    const [x1, y1] = ring[i] as Point;
    const [x2, y2] = ring[(i + 1) % ring.length] as Point;
    sum += x1 * y2 - x2 * y1;
  }
  return Math.abs(sum) / 2;
}

function insideRing(point: Point, ring: readonly Point[]): boolean {
  const [px, py] = point;
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i, i += 1) {
    const [xi, yi] = ring[i] as Point;
    const [xj, yj] = ring[j] as Point;
    if (yi > py !== yj > py && px < ((xj - xi) * (py - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function distanceToSegment(point: Point, a: Point, b: Point): number {
  const [px, py] = point;
  const dx = b[0] - a[0];
  const dy = b[1] - a[1];
  const lengthSquared = dx * dx + dy * dy;
  const t = lengthSquared === 0 ? 0 : Math.max(0, Math.min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / lengthSquared));
  return Math.hypot(px - (a[0] + t * dx), py - (a[1] + t * dy));
}

function distanceToRing(point: Point, ring: readonly Point[]): number {
  let best = Infinity;
  for (let i = 0; i < ring.length; i += 1) {
    best = Math.min(best, distanceToSegment(point, ring[i] as Point, ring[(i + 1) % ring.length] as Point));
  }
  return best;
}

const ANCHOR_GRID = 18;

/**
 * Điểm nằm sâu nhất trong vòng ngoài của polygon (xấp xỉ "pole of inaccessibility" bằng lưới).
 * Trọng tâm hình học có thể rơi ra ngoài tỉnh hình lưỡi liềm, nên không dùng.
 */
function deepestPoint(ring: readonly Point[]): Point {
  let minX = Infinity;
  let minY = Infinity;
  let maxX = -Infinity;
  let maxY = -Infinity;
  for (const [x, y] of ring) {
    minX = Math.min(minX, x);
    minY = Math.min(minY, y);
    maxX = Math.max(maxX, x);
    maxY = Math.max(maxY, y);
  }
  let best: Point = [(minX + maxX) / 2, (minY + maxY) / 2];
  let bestDistance = -1;
  for (let i = 0; i < ANCHOR_GRID; i += 1) {
    for (let j = 0; j < ANCHOR_GRID; j += 1) {
      const candidate: Point = [
        minX + ((i + 0.5) / ANCHOR_GRID) * (maxX - minX),
        minY + ((j + 0.5) / ANCHOR_GRID) * (maxY - minY),
      ];
      if (!insideRing(candidate, ring)) continue;
      const distance = distanceToRing(candidate, ring);
      if (distance > bestDistance) {
        bestDistance = distance;
        best = candidate;
      }
    }
  }
  return best;
}

/**
 * GeoJSON theo RFC 7946 có vòng ngoài ngược chiều kim đồng hồ, còn d3-geo (hình học cầu) cần cùng chiều kim
 * đồng hồ. Sai chiều thì d3 hiểu là "phần còn lại của quả cầu" và tô kín cả khung. Đảo mọi vòng (vòng ngoài
 * và lỗ) để đúng quy ước của d3.
 */
export function rewindForD3(collection: ProvinceCollection): ProvinceCollection {
  return {
    ...collection,
    features: collection.features.map((feature) => ({
      ...feature,
      geometry: {
        ...feature.geometry,
        coordinates: feature.geometry.coordinates.map((polygon) => polygon.map((ring) => [...ring].reverse())),
      },
    })),
  };
}

export function buildMapGeometry(input: ProvinceCollection, options: GeometryOptions = {}): MapGeometry {
  const { width = 720, padding = 16, depth = 8 } = options;
  const collection = rewindForD3(input);
  const projection = geoMercator();
  projection.fitWidth(width - 2 * padding, collection);
  const [tx, ty] = projection.translate();
  projection.translate([tx + padding, ty + padding]);
  const path = geoPath(projection).digits(1);
  const bounds = path.bounds(collection);
  const height = Math.ceil(bounds[1][1] + padding + depth);

  const shapes = collection.features.map((feature): ProvinceShape => {
    const projected = feature.geometry.coordinates.map((polygon) => {
      const outer = polygon[0] ?? [];
      return outer.map((position): Point => {
        const point = projection([position[0] ?? 0, position[1] ?? 0]);
        return point ?? [0, 0];
      });
    });
    const largest = projected.reduce<readonly Point[]>(
      (best, ring) => (ringArea(ring) > ringArea(best) ? ring : best),
      [],
    );
    const [[x0, y0], [x1, y1]] = path.bounds(feature);
    return {
      code: feature.properties.code,
      name: feature.properties.name,
      d: path(feature) ?? "",
      anchor: deepestPoint(largest),
      bounds: [
        [x0, y0],
        [x1, y1],
      ],
    };
  });

  const islandLabels = ISLAND_GROUPS.flatMap(({ code, text }): IslandLabel[] => {
    const feature = collection.features.find((item) => item.properties.code === code);
    if (!feature) return [];
    const islands = feature.geometry.coordinates.filter((polygon) =>
      (polygon[0] ?? []).every((position) => (position[0] ?? 0) > ISLAND_LONGITUDE),
    );
    if (islands.length === 0) return [];
    const [[x0, y0], [x1]] = path.bounds({
      type: "Feature",
      properties: {},
      geometry: { type: "MultiPolygon", coordinates: islands },
    });
    // Nhãn đặt ngay trên cụm đảo, canh giữa, kẹp trong khung để không bị cắt.
    const half = text.length * 3.9;
    const x = Math.max(padding + half, Math.min(width - padding - half, (x0 + x1) / 2));
    return [{ text, x, y: y0 - 8 }];
  });

  return { width, height, depth, shapes, islandLabels };
}
