/**
 * Danh sách tỉnh/thành hợp lệ cho `region_code` (D8, cấp tỉnh/thành sau sáp nhập 01/07/2025).
 *
 * `regions.json` là bản sao nguyên văn của `data/sample/geo/regions.json`. Build deploy của Vercel có thể
 * chỉ thấy thư mục `frontend/`, nên không import file ngoài thư mục này. `regions.test.ts` canh hai file
 * không lệch nhau: khi đổi danh sách ở `data/sample/geo/`, hãy sao chép lại file này.
 */
import regionsFile from "./regions.json";

export interface Region {
  /** Mã gửi lên backend ở `region_code`. */
  code: string;
  name: string;
  type: string;
  /** Tên các tỉnh/thành cũ đã sáp nhập vào đơn vị này. */
  aliases: readonly string[];
}

interface RegionsFile {
  version: string;
  regions: readonly Region[];
}

const file: RegionsFile = regionsFile;

/** Tỉnh/thành sắp xếp theo tên có dấu tiếng Việt. Trả bản sao mới mỗi lần gọi. */
export function listRegions(): Region[] {
  return [...file.regions].sort((a, b) => a.name.localeCompare(b.name, "vi"));
}

export function findRegion(code: string): Region | undefined {
  return file.regions.find((region) => region.code === code);
}
