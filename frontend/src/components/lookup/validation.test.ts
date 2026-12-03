import { describeLookupError } from "./lookup-errors";
import { INVALID_MESSAGES, EMPTY_MESSAGE, TOO_LONG_MESSAGE, validateLookupValue } from "./validation";
import { ApiError } from "@/services/api";

describe("validateLookupValue: đường link", () => {
  it.each([
    "https://congtac-nhanh.example/khuyen-mai?x=1",
    "http://www.ten-mien.vn",
    "ten-mien.vn/abc",
    "ten-mien.vn:8080/abc",
    "Ten-Mien.VN.",
    "https://đại-học.vn/tuyển-sinh",
    "192.168.1.10",
  ])("chấp nhận %s", (value) => {
    expect(validateLookupValue("url", value)).toBeNull();
  });

  it.each(["tenmien", "ftp://ten-mien.vn", "javascript:alert(1)", "ten mien.vn", "https://", "a..b", "ten-mien.123"])(
    "từ chối %s bằng thông báo tiếng Việt",
    (value) => {
      expect(validateLookupValue("url", value)).toBe(INVALID_MESSAGES.url);
    },
  );
});

describe("validateLookupValue: số điện thoại", () => {
  it.each(["0912345678", "0912 345 678", "091.234.5678", "+84 912 345 678", "+84 (0) 912 345 678", "84912345678", "02838123456"])(
    "chấp nhận %s",
    (value) => {
      expect(validateLookupValue("phone", value)).toBeNull();
    },
  );

  it.each(["12345", "0112345678", "+1 202 555 0100", "091234567", "abcdefghij"])("từ chối %s", (value) => {
    expect(validateLookupValue("phone", value)).toBe(INVALID_MESSAGES.phone);
  });
});

describe("validateLookupValue: số tài khoản", () => {
  it.each(["123456", "0123456789", "1903 1234-5678", "1234567890123456789"])("chấp nhận %s", (value) => {
    expect(validateLookupValue("bank_account", value)).toBeNull();
  });

  it.each(["12345", "12345678901234567890", "12ab56789", "+84912345678"])("từ chối %s", (value) => {
    expect(validateLookupValue("bank_account", value)).toBe(INVALID_MESSAGES.bank_account);
  });
});

describe("validateLookupValue: giá trị chung", () => {
  it("giá trị rỗng hoặc chỉ khoảng trắng báo cần nhập", () => {
    expect(validateLookupValue("phone", "   ")).toBe(EMPTY_MESSAGE);
  });

  it("giá trị quá 500 ký tự báo quá dài", () => {
    expect(validateLookupValue("url", `${"a".repeat(501)}.vn`)).toBe(TOO_LONG_MESSAGE);
  });
});

describe("describeLookupError", () => {
  it.each([
    ["invalid_url", INVALID_MESSAGES.url],
    ["invalid_phone", INVALID_MESSAGES.phone],
    ["invalid_bank_account", INVALID_MESSAGES.bank_account],
  ])("%s hiển thị thông báo của đúng loại", (code, message) => {
    const view = describeLookupError(new ApiError(code, "bất kỳ", 422));
    expect(view).toMatchObject({ kind: "field", description: message });
  });

  it("422 validation_error là lỗi của giá trị nhập", () => {
    expect(describeLookupError(new ApiError("validation_error", "x", 422)).kind).toBe("field");
  });

  it("429 dùng retry_after_seconds khi có", () => {
    const view = describeLookupError(new ApiError("rate_limited", "x", 429, { retry_after_seconds: 60 }));
    expect(view.kind).toBe("retry");
    expect(view.description).toContain("60 giây");
  });

  it.each([
    ["network_error", 0],
    ["internal_error", 500],
    ["service_not_configured", 503],
    ["unexpected_response", 200],
  ])("%s (%i) cho phép thử lại", (code, status) => {
    expect(describeLookupError(new ApiError(code, "x", status)).kind).toBe("retry");
  });
});
