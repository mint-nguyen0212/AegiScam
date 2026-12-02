import errorEmpty from "@examples/error_empty_input.json";
import errorInvalidPhone from "@examples/error_invalid_phone.json";

import { ApiError, apiRequest, buildAnalyzeForm, buildUrl, parseApiError } from "./api";

describe("parseApiError", () => {
  it("đọc đúng mẫu lỗi D11 từ ví dụ contract", () => {
    const error = parseApiError(422, errorEmpty);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.code).toBe(errorEmpty.error.code);
    expect(error.message).toBe(errorEmpty.error.message);
    expect(error.status).toBe(422);
  });

  it("giữ details khi có", () => {
    const error = parseApiError(422, errorInvalidPhone);
    expect(error.code).toBe("invalid_phone");
    expect(error.details).toEqual(errorInvalidPhone.error.details ?? null);
  });

  it.each([null, "lỗi", { error: "x" }, { error: { code: 1 } }, []])(
    "body không đúng D11 thành unexpected_response: %j",
    (body) => {
      const error = parseApiError(500, body);
      expect(error.code).toBe("unexpected_response");
      expect(error.message).toMatch(/không hợp lệ/);
    },
  );
});

describe("buildUrl", () => {
  it("bỏ tham số rỗng và mã hóa giá trị", () => {
    // Môi trường test đặt VITE_API_BASE_URL=http://api.test (vite.config.ts).
    expect(buildUrl("/api/blocklist/lookup", { type: "phone", value: "0900 000 123", x: "", y: null })).toBe(
      "http://api.test/api/blocklist/lookup?type=phone&value=0900+000+123",
    );
  });
});

describe("apiRequest", () => {
  afterEach(() => vi.restoreAllMocks());

  it("ném ApiError D11 khi HTTP lỗi", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(errorEmpty), { status: 422, headers: { "Content-Type": "application/json" } }),
    );
    await expect(apiRequest("/api/reports/analyze", { method: "POST" })).rejects.toMatchObject({
      code: "empty_input",
      status: 422,
    });
  });

  it("lỗi mạng thành network_error", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));
    await expect(apiRequest("/health")).rejects.toMatchObject({ code: "network_error", status: 0 });
  });

  it("trả JSON khi thành công", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({ status: "ok" })));
    await expect(apiRequest<{ status: string }>("/health")).resolves.toEqual({ status: "ok" });
  });
});

describe("buildAnalyzeForm", () => {
  it("bỏ text rỗng và giữ đúng thứ tự ảnh", () => {
    const a = new File(["a"], "a.png", { type: "image/png" });
    const b = new File(["b"], "b.jpg", { type: "image/jpeg" });
    const form = buildAnalyzeForm({ text: "   ", images: [a, b] });
    expect(form.has("text")).toBe(false);
    expect(form.getAll("images").map((f) => (f as File).name)).toEqual(["a.png", "b.jpg"]);
  });
});
