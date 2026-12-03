/**
 * Mã ẩn danh của thiết bị cho thống kê tổng hợp công khai (D12).
 *
 * - Chỉ tạo khi người dùng gửi đóng góp có bật ô thống kê. Không tạo khi vào trang, khi từ chối hay khi đóng góp
 *   không thống kê.
 * - Là UUID ngẫu nhiên, lưu ở `localStorage` của trình duyệt. Máy chủ chỉ giữ giá trị băm SHA-256 của mã.
 * - Không gắn vào URL, không ghi nhật ký, không hiển thị ở bất kỳ đâu.
 * - `localStorage` bị chặn hoặc lỗi thì dùng mã trong bộ nhớ của phiên, không ném lỗi.
 */

export const REPORTER_TOKEN_STORAGE_KEY = "aegiscam.reporter_token";

/** Định dạng máy chủ chấp nhận: 16 đến 64 ký tự `A-Za-z0-9_-`. */
const TOKEN_PATTERN = /^[A-Za-z0-9_-]{16,64}$/;

let memoryToken: string | null = null;
/** `true` khi lần ghi vào `localStorage` trước đó thất bại, nên phải giữ mã trong bộ nhớ. */
let memoryOnly = false;

export function isValidReporterToken(value: unknown): value is string {
  return typeof value === "string" && TOKEN_PATTERN.test(value);
}

function generateToken(): string | null {
  const cryptoApi = globalThis.crypto as Crypto | undefined;
  if (typeof cryptoApi?.randomUUID === "function") return cryptoApi.randomUUID();
  if (typeof cryptoApi?.getRandomValues === "function") {
    const bytes = cryptoApi.getRandomValues(new Uint8Array(16));
    // UUID phiên bản 4 (RFC 4122): đặt bit phiên bản và biến thể.
    bytes[6] = (bytes[6]! & 0x0f) | 0x40;
    bytes[8] = (bytes[8]! & 0x3f) | 0x80;
    const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
    return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
  }
  // Không có nguồn ngẫu nhiên an toàn: không tự chế mã bằng Math.random.
  return null;
}

function readStored(): { ok: boolean; value: string | null } {
  try {
    return { ok: true, value: window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY) };
  } catch {
    return { ok: false, value: null };
  }
}

function writeStored(token: string): boolean {
  try {
    window.localStorage.setItem(REPORTER_TOKEN_STORAGE_KEY, token);
    return true;
  } catch {
    return false;
  }
}

/**
 * Trả về mã của thiết bị, tạo mới nếu chưa có hoặc mã đã lưu sai định dạng.
 * Trả `null` khi trình duyệt không có nguồn ngẫu nhiên an toàn; khi đó không được gửi lời đồng ý thống kê.
 */
export function getOrCreateReporterToken(): string | null {
  const stored = readStored();
  if (stored.ok && isValidReporterToken(stored.value)) {
    memoryToken = stored.value;
    memoryOnly = false;
    return stored.value;
  }
  // Chỉ dùng mã trong bộ nhớ khi bộ nhớ trình duyệt không dùng được. Nếu người dùng đã xóa dữ liệu trình duyệt thì tạo mã mới.
  if ((!stored.ok || memoryOnly) && memoryToken) return memoryToken;

  const token = generateToken();
  if (!token) return null;
  memoryToken = token;
  memoryOnly = !writeStored(token);
  return token;
}

/** Xóa mã khỏi thiết bị (cả `localStorage` lẫn bộ nhớ phiên). Không ném lỗi. */
export function clearReporterToken(): void {
  memoryToken = null;
  memoryOnly = false;
  try {
    window.localStorage.removeItem(REPORTER_TOKEN_STORAGE_KEY);
  } catch {
    // Bộ nhớ trình duyệt bị chặn: không còn gì để xóa ngoài bộ nhớ phiên.
  }
}
