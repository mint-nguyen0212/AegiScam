/**
 * Bảng màu dùng trong TypeScript (badge, biểu đồ). Phải khớp các biến `--color-*` trong `src/index.css`.
 * Nguồn quyết định: docs/DESIGN.md.
 */
export const colors = {
  black: "#000000",
  pink: "#fb2576",
  navy: "#150050",
  purple: "#3f0071",
  canvas: "#000000",
  surface: "#0b0b12",
  surfaceRaised: "#12111d",
  fg: "#f7f7f8",
  muted: "#b4b4c0",
  subtle: "#8a8a99",
  riskLow: "#22c55e",
  riskMedium: "#f59e0b",
  riskHigh: "#ef4444",
} as const;

function channel(value: number): number {
  const c = value / 255;
  return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
}

/** Độ sáng tương đối theo WCAG 2.x. `hex` dạng `#rrggbb`. */
export function luminance(hex: string): number {
  const match = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex);
  if (!match) throw new Error(`Mã màu không hợp lệ: ${hex}`);
  const [r, g, b] = [match[1], match[2], match[3]].map((part) => channel(parseInt(part ?? "0", 16)));
  return 0.2126 * (r ?? 0) + 0.7152 * (g ?? 0) + 0.0722 * (b ?? 0);
}

/** Tỉ lệ tương phản WCAG giữa hai màu, từ 1 đến 21. */
export function contrastRatio(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return ((hi ?? 0) + 0.05) / ((lo ?? 0) + 0.05);
}
