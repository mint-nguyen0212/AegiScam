#!/usr/bin/env node
/**
 * Kiểm tra bản build production không chứa mã khởi động MSW (T-07 mục 6).
 *
 * Cách dùng: `node scripts/check-no-msw-in-prod.mjs dist`. Thoát mã 1 nếu tìm thấy dấu hiệu MSW
 * trong file JS hoặc HTML, hoặc nếu có file `mockServiceWorker.js` trong thư mục build.
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

/** Chuỗi chỉ xuất hiện khi mã MSW được đóng gói vào bản build. */
export const MSW_MARKERS = ["mockServiceWorker", "setupWorker", "[MSW]", "msw/browser"];

function walk(dir) {
  const files = [];
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    if (statSync(full).isDirectory()) files.push(...walk(full));
    else files.push(full);
  }
  return files;
}

/** Trả danh sách vi phạm dạng `đường_dẫn: lý do`. Rỗng nghĩa là sạch. */
export function findMswInBuild(dir) {
  const problems = [];
  for (const file of walk(dir)) {
    const rel = relative(dir, file);
    if (/mockServiceWorker\.js$/.test(file)) {
      problems.push(`${rel}: có file service worker của MSW`);
      continue;
    }
    if (!/\.(m?js|html)$/.test(file)) continue;
    const text = readFileSync(file, "utf8");
    for (const marker of MSW_MARKERS) {
      if (text.includes(marker)) problems.push(`${rel}: chứa "${marker}"`);
    }
  }
  return problems;
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (isMain) {
  const dir = process.argv[2] ?? "dist";
  const problems = findMswInBuild(dir);
  if (problems.length > 0) {
    console.error("Bản build production chứa mã MSW:");
    for (const problem of problems) console.error(`  - ${problem}`);
    process.exit(1);
  }
  console.log(`OK: không có mã MSW trong ${dir}`);
}
