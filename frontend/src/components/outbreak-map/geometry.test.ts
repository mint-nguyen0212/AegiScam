import { geoArea } from "d3-geo";

import provinces from "@/data/vn-provinces.geo.json";

import { buildMapGeometry, rewindForD3, type ProvinceCollection } from "./geometry";

const collection = provinces as unknown as ProvinceCollection;
const geometry = buildMapGeometry(collection);

describe("hình học bản đồ", () => {
  it("dựng đủ 34 hình, mỗi hình có path không rỗng", () => {
    expect(geometry.shapes).toHaveLength(34);
    expect(new Set(geometry.shapes.map((shape) => shape.code)).size).toBe(34);
    for (const shape of geometry.shapes) {
      expect(shape.d.startsWith("M")).toBe(true);
      expect(shape.name.length).toBeGreaterThan(0);
    }
  });

  it("toàn bộ lãnh thổ, gồm Hoàng Sa và Trường Sa, nằm trong khung nhìn", () => {
    for (const shape of geometry.shapes) {
      const [[x0, y0], [x1, y1]] = shape.bounds;
      expect(x0).toBeGreaterThanOrEqual(0);
      expect(y0).toBeGreaterThanOrEqual(0);
      expect(x1).toBeLessThanOrEqual(geometry.width);
      expect(y1 + geometry.depth).toBeLessThanOrEqual(geometry.height);
    }
    const khanhHoa = geometry.shapes.find((shape) => shape.code === "23");
    // Khánh Hòa gồm cả Trường Sa nên trải rộng sang phía đông hơn nhiều so với một tỉnh ven biển.
    expect((khanhHoa?.bounds[1][0] ?? 0) - (khanhHoa?.bounds[0][0] ?? 0)).toBeGreaterThan(geometry.width * 0.4);
  });

  it("không có hình nào tô kín cả khung (lỗi hướng vòng làm d3 hiểu là phần còn lại của quả cầu)", () => {
    for (const shape of geometry.shapes) {
      const [[x0, y0], [x1, y1]] = shape.bounds;
      expect((x1 - x0) * (y1 - y0)).toBeLessThan(geometry.width * geometry.height * 0.6);
    }
  });

  it("đảo hướng vòng để d3 coi mỗi polygon là một vùng nhỏ", () => {
    const original = collection.features[0]?.geometry.coordinates[0]?.[0] ?? [];
    expect(geoArea({ type: "Polygon", coordinates: [original] })).toBeGreaterThan(2 * Math.PI);
    const rewound = rewindForD3(collection).features[0]?.geometry.coordinates[0]?.[0] ?? [];
    expect(geoArea({ type: "Polygon", coordinates: [rewound] })).toBeLessThan(0.01);
  });

  it("điểm neo nằm trong khung và trong phạm vi của chính tỉnh đó", () => {
    for (const shape of geometry.shapes) {
      const [ax, ay] = shape.anchor;
      const [[x0, y0], [x1, y1]] = shape.bounds;
      expect(ax).toBeGreaterThanOrEqual(x0);
      expect(ax).toBeLessThanOrEqual(x1);
      expect(ay).toBeGreaterThanOrEqual(y0);
      expect(ay).toBeLessThanOrEqual(y1);
    }
  });

  it("có nhãn cho hai quần đảo, nằm trong khung", () => {
    expect(geometry.islandLabels.map((label) => label.text)).toEqual([
      "Quần đảo Hoàng Sa (Đà Nẵng)",
      "Quần đảo Trường Sa (Khánh Hòa)",
    ]);
    for (const label of geometry.islandLabels) {
      expect(label.x).toBeGreaterThan(0);
      expect(label.x).toBeLessThan(geometry.width);
      expect(label.y).toBeGreaterThan(0);
    }
  });

  it("không làm thay đổi dữ liệu đầu vào", () => {
    const before = JSON.stringify(collection.features[0]?.geometry.coordinates[0]?.[0]?.slice(0, 3));
    buildMapGeometry(collection);
    expect(JSON.stringify(collection.features[0]?.geometry.coordinates[0]?.[0]?.slice(0, 3))).toBe(before);
  });
});
