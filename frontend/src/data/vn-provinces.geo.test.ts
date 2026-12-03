import { readFileSync } from "node:fs";
import { join } from "node:path";

import { listRegions } from "./regions";
import provinces from "./vn-provinces.geo.json";

// Vitest chạy với cwd là thư mục `frontend`.
const copyPath = join(process.cwd(), "src", "data", "vn-provinces.geo.json");
const sourcePath = join(process.cwd(), "..", "data", "sample", "geo", "vn-provinces.geo.json");

describe("hình học 34 tỉnh/thành", () => {
  it("có đúng 34 feature, mã duy nhất, mỗi feature là MultiPolygon", () => {
    expect(provinces.type).toBe("FeatureCollection");
    expect(provinces.features).toHaveLength(34);
    expect(new Set(provinces.features.map((feature) => feature.properties.code)).size).toBe(34);
    for (const feature of provinces.features) {
      expect(feature.geometry.type).toBe("MultiPolygon");
    }
  });

  it("mã và tên khớp với regions.json", () => {
    const regions = new Map(listRegions().map((region) => [region.code, region.name]));
    for (const feature of provinces.features) {
      expect(regions.get(feature.properties.code)).toBe(feature.properties.name);
    }
  });

  it("còn quần đảo Hoàng Sa (Đà Nẵng) và Trường Sa (Khánh Hòa)", () => {
    const islands = (code: string) =>
      provinces.features
        .find((feature) => feature.properties.code === code)
        ?.geometry.coordinates.filter((polygon) => (polygon[0] ?? []).every((position) => (position[0] ?? 0) > 110));
    expect(islands("21")?.length).toBeGreaterThan(0);
    expect(islands("23")?.length).toBeGreaterThan(0);
  });
});

describe("bản sao vn-provinces.geo.json", () => {
  it("giống hệt data/sample/geo/vn-provinces.geo.json (không để lệch)", () => {
    const copy = readFileSync(copyPath, "utf8");
    const source = readFileSync(sourcePath, "utf8");
    expect(copy).toBe(source);
  });
});
