import { readFileSync } from "node:fs";
import { join } from "node:path";

import { findRegion, listRegions } from "./regions";

// Vitest chạy với cwd là thư mục `frontend`.
const copyPath = join(process.cwd(), "src", "data", "regions.json");
const sourcePath = join(process.cwd(), "..", "data", "sample", "geo", "regions.json");

describe("danh sách tỉnh/thành", () => {
  it("có đúng 34 mục với mã duy nhất", () => {
    const regions = listRegions();
    expect(regions).toHaveLength(34);
    expect(new Set(regions.map((region) => region.code)).size).toBe(34);
  });

  it("mỗi mục có mã và tên không rỗng", () => {
    for (const region of listRegions()) {
      expect(region.code.trim()).not.toBe("");
      expect(region.name.trim()).not.toBe("");
    }
  });

  it("sắp xếp theo tên tiếng Việt và không làm đổi dữ liệu gốc", () => {
    const first = listRegions();
    const names = first.map((region) => region.name);
    expect(names).toEqual([...names].sort((a, b) => a.localeCompare(b, "vi")));
    first.reverse();
    expect(listRegions().map((region) => region.name)).toEqual(names);
  });

  it("findRegion tìm theo mã", () => {
    expect(findRegion("01")?.name).toBe("Hà Nội");
    expect(findRegion("không-có")).toBeUndefined();
  });
});

describe("bản sao regions.json", () => {
  it("giống hệt data/sample/geo/regions.json (không để lệch)", () => {
    const copy = readFileSync(copyPath, "utf8");
    const source = readFileSync(sourcePath, "utf8");
    expect(copy).toBe(source);
  });
});
