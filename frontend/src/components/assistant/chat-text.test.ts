import { describe, expect, it } from "vitest";

import { stripReferenceMarkers } from "./chat-text";

describe("stripReferenceMarkers", () => {
  it("bỏ nhãn trích dẫn nội bộ và khoảng trắng đứng trước", () => {
    expect(stripReferenceMarkers("Không nên chuyển tiền [E17]. Đây là dấu hiệu lừa đảo [E2, E3, C1].")).toBe(
      "Không nên chuyển tiền. Đây là dấu hiệu lừa đảo.",
    );
  });

  it("giữ nguyên chữ không phải nhãn trích dẫn", () => {
    const text = "Tài khoản [đã báo cáo] và mã [A1] vẫn giữ nguyên, số 12 [x].";
    expect(stripReferenceMarkers(text)).toBe(text);
  });

  it("không đụng tới xuống dòng", () => {
    expect(stripReferenceMarkers("Dòng một [E1]\nDòng hai [C2]")).toBe("Dòng một\nDòng hai");
  });
});