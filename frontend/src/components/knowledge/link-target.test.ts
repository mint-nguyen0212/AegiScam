import { classifyHref } from "./link-target";

describe("classifyHref", () => {
  it.each(["/tra-cuu", "/phan-tich", "/o-dich/abc?x=1#y"])("%s là liên kết nội bộ", (href) => {
    expect(classifyHref(href)).toEqual({ kind: "internal", to: href });
  });

  it.each(["https://example.org/a?b=1", "http://example.org"])("%s là liên kết ngoài", (href) => {
    expect(classifyHref(href)).toEqual({ kind: "external", href });
  });

  it("#muc-1 là mục trên cùng trang, giải mã phần trăm", () => {
    expect(classifyHref("#muc-1")).toEqual({ kind: "anchor", targetId: "muc-1" });
    expect(classifyHref("#m%C3%A0")).toEqual({ kind: "anchor", targetId: "mà" });
  });

  it.each([
    undefined,
    null,
    "",
    "#",
    "#%E0%A4%A",
    "javascript:alert(1)",
    "JaVaScRiPt:alert(1)",
    "java\tscript:alert(1)",
    "java\nscript:alert(1)",
    " javascript:alert(1)",
    "data:text/html,<script>alert(1)</script>",
    "vbscript:msgbox(1)",
    "mailto:a@example.org",
    "tel:0900000001",
    "ftp://example.org/file",
    "//evil.example/x",
    "/\\evil.example/x",
    "/ngoai\u0000",
    "tra-cuu",
    "./tra-cuu",
    "../etc/passwd",
    "https://",
  ])("%j bị chặn", (href) => {
    expect(classifyHref(href)).toEqual({ kind: "blocked" });
  });
});
