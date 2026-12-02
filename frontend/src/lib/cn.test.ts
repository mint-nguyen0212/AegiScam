import { cn } from "./cn";

describe("cn", () => {
  it("giữ cả cỡ chữ tùy biến và màu chữ", () => {
    expect(cn("text-body", "text-fg")).toBe("text-body text-fg");
  });

  it("cỡ chữ sau ghi đè cỡ chữ trước", () => {
    expect(cn("text-body", "text-hero")).toBe("text-hero");
  });
});
