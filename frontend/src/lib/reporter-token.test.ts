import {
  clearReporterToken,
  getOrCreateReporterToken,
  isValidReporterToken,
  REPORTER_TOKEN_STORAGE_KEY,
} from "./reporter-token";

const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

beforeEach(() => {
  window.localStorage.clear();
  clearReporterToken();
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("getOrCreateReporterToken", () => {
  it("tạo UUID, lưu dưới khóa có tiền tố và trả lại đúng mã đó ở lần sau", () => {
    const first = getOrCreateReporterToken();
    expect(first).toMatch(UUID_V4);
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBe(first);
    expect(REPORTER_TOKEN_STORAGE_KEY.startsWith("aegiscam.")).toBe(true);
    expect(getOrCreateReporterToken()).toBe(first);
  });

  it("không tạo mã khi chưa được gọi", () => {
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBeNull();
  });

  it("mã đã lưu sai định dạng thì tạo mã mới và ghi đè", () => {
    for (const bad of ["", "ngan", "có dấu và khoảng trắng 0123456789", "x".repeat(65), "abc def ghi jkl mno pqr"]) {
      window.localStorage.setItem(REPORTER_TOKEN_STORAGE_KEY, bad);
      const token = getOrCreateReporterToken();
      expect(token).not.toBe(bad);
      expect(isValidReporterToken(token)).toBe(true);
      expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBe(token);
    }
  });

  it("mã hợp lệ (16 đến 64 ký tự A-Za-z0-9_-) được giữ nguyên", () => {
    for (const good of ["a".repeat(16), "Z_-".repeat(21) + "z", "00000000-0000-4000-8000-000000000001"]) {
      window.localStorage.setItem(REPORTER_TOKEN_STORAGE_KEY, good);
      expect(getOrCreateReporterToken()).toBe(good);
    }
  });

  it("không có randomUUID thì dùng getRandomValues và vẫn ra UUID v4", () => {
    const real = globalThis.crypto;
    vi.stubGlobal("crypto", {
      getRandomValues: <T extends ArrayBufferView>(array: T) => real.getRandomValues(array),
    });
    const token = getOrCreateReporterToken();
    expect(token).toMatch(UUID_V4);
  });

  it("không có nguồn ngẫu nhiên an toàn thì trả null, không dùng Math.random", () => {
    const random = vi.spyOn(Math, "random");
    vi.stubGlobal("crypto", {});
    expect(getOrCreateReporterToken()).toBeNull();
    expect(random).not.toHaveBeenCalled();
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBeNull();
  });

  it("localStorage đọc/ghi ném lỗi: không ném, giữ một mã ổn định trong bộ nhớ phiên", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });
    const first = getOrCreateReporterToken();
    expect(isValidReporterToken(first)).toBe(true);
    expect(getOrCreateReporterToken()).toBe(first);
  });

  it("chỉ ghi được là lỗi (đầy bộ nhớ): vẫn giữ một mã ổn định", () => {
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("quota", "QuotaExceededError");
    });
    const first = getOrCreateReporterToken();
    expect(isValidReporterToken(first)).toBe(true);
    expect(getOrCreateReporterToken()).toBe(first);
  });

  it("người dùng xóa dữ liệu trình duyệt giữa chừng thì lần sau ra mã mới", () => {
    const first = getOrCreateReporterToken();
    window.localStorage.clear();
    const second = getOrCreateReporterToken();
    expect(isValidReporterToken(second)).toBe(true);
    expect(second).not.toBe(first);
  });
});

describe("clearReporterToken", () => {
  it("xóa mã khỏi localStorage; lần sau tạo mã mới", () => {
    const first = getOrCreateReporterToken();
    clearReporterToken();
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBeNull();
    expect(getOrCreateReporterToken()).not.toBe(first);
  });

  it("không ném lỗi khi localStorage bị chặn và xóa luôn mã trong bộ nhớ phiên", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });
    vi.spyOn(Storage.prototype, "removeItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });
    const first = getOrCreateReporterToken();
    expect(() => clearReporterToken()).not.toThrow();
    expect(getOrCreateReporterToken()).not.toBe(first);
  });
});
