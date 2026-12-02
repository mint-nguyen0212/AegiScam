import { readFileSync } from "node:fs";
import { join } from "node:path";

import { colors, contrastRatio } from "./tokens";

// Vitest chạy với cwd là thư mục `frontend`.
const css = readFileSync(join(process.cwd(), "src", "index.css"), "utf8");

const AA_TEXT = 4.5;

describe("bảng màu", () => {
  it.each([
    ["fg", colors.fg],
    ["muted", colors.muted],
    ["subtle", colors.subtle],
    ["pink (chữ nhấn)", colors.pink],
  ])("chữ %s đạt AA trên nền đen và surface", (_name, color) => {
    expect(contrastRatio(color, colors.canvas)).toBeGreaterThanOrEqual(AA_TEXT);
    expect(contrastRatio(color, colors.surfaceRaised)).toBeGreaterThanOrEqual(AA_TEXT);
  });

  it.each([
    ["thấp", colors.riskLow],
    ["trung bình", colors.riskMedium],
    ["cao", colors.riskHigh],
  ])("nhãn rủi ro %s dùng chữ đen đạt AA", (_name, color) => {
    expect(contrastRatio(colors.black, color)).toBeGreaterThanOrEqual(AA_TEXT);
  });

  it("nút chính dùng chữ đen trên nền hồng, vì chữ trắng không đạt AA", () => {
    expect(contrastRatio(colors.black, colors.pink)).toBeGreaterThanOrEqual(AA_TEXT);
    expect(contrastRatio("#ffffff", colors.pink)).toBeLessThan(AA_TEXT);
  });

  it("khớp biến CSS trong src/index.css", () => {
    const pairs: Array<[string, string]> = [
      ["--color-brand-pink", colors.pink],
      ["--color-brand-navy", colors.navy],
      ["--color-brand-purple", colors.purple],
      ["--color-surface", colors.surface],
      ["--color-surface-raised", colors.surfaceRaised],
      ["--color-fg", colors.fg],
      ["--color-muted", colors.muted],
      ["--color-subtle", colors.subtle],
      ["--color-risk-low", colors.riskLow],
      ["--color-risk-medium", colors.riskMedium],
      ["--color-risk-high", colors.riskHigh],
    ];
    for (const [name, value] of pairs) {
      expect(css).toContain(`${name}: ${value};`);
    }
  });
});
