/**
 * Hình học 34 tỉnh/thành đã chiếu sẵn. Module này kéo theo d3-geo và file GeoJSON (240 KB), nên chỉ được nạp
 * từ trang bản đồ (tải lười ở `pages/outbreak-map-lazy.tsx`) để bundle chính không phình.
 *
 * `vn-provinces.geo.json` là bản sao của `data/sample/geo/vn-provinces.geo.json` (có test chống lệch).
 */
import provinces from "@/data/vn-provinces.geo.json";

import { buildMapGeometry, type MapGeometry, type ProvinceCollection } from "./geometry";

let cached: MapGeometry | null = null;

export function getProvinceGeometry(): MapGeometry {
  cached ??= buildMapGeometry(provinces as unknown as ProvinceCollection);
  return cached;
}
