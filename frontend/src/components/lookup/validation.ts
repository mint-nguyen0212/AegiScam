/**
 * Kiểm tra giá trị phía client cho từng loại tra cứu, bám quy tắc chuẩn hóa của backend
 * (`backend/app/services/normalizers.py`, T-06) để báo lỗi sớm bằng tiếng Việt.
 *
 * Đây chỉ là bước kiểm tra nhanh. Backend vẫn là nơi quyết định: nếu client cho qua mà backend trả 422
 * thì UI hiển thị thông báo theo `error.code` (xem `lookup-errors.ts`). Vì vậy quy tắc ở đây cố ý
 * không chặt hơn backend, tránh từ chối nhầm giá trị hợp lệ.
 */
import type { LookupType } from "./lookup-config";

/** Khớp `max_length=500` của tham số `value` ở backend. */
export const LOOKUP_VALUE_MAX_LENGTH = 500;

export const INVALID_MESSAGES: Record<LookupType, string> = {
  url: "Đường link hoặc tên miền chưa đúng định dạng. Nhập dạng https://ten-mien.vn/abc hoặc ten-mien.vn.",
  phone:
    "Số điện thoại chưa đúng định dạng. Nhập số 10 chữ số bắt đầu bằng 0 (ví dụ 0912 345 678) hoặc dạng +84 912 345 678.",
  bank_account: "Số tài khoản chưa đúng định dạng. Chỉ nhập chữ số, dài từ 6 đến 19 chữ số.",
};

export const EMPTY_MESSAGE = "Hãy nhập giá trị cần tra cứu.";
export const TOO_LONG_MESSAGE = `Giá trị quá dài. Tối đa ${LOOKUP_VALUE_MAX_LENGTH} ký tự.`;

const PHONE_SEPARATORS = /[\s.\-()]/g;
const BANK_SEPARATORS = /[\s-]/g;
const MOBILE = /^0[35789][0-9]{8}$/;
const LANDLINE = /^02[0-9]{8,9}$/;
const BANK_DIGITS = /^[0-9]{6,19}$/;
// "xxx:" không theo sau bởi chữ số là scheme (javascript:, mailto:...). "host:port" thì không.
const SCHEME_LIKE = /^[A-Za-z][A-Za-z0-9+.-]*:(?!\d)/;
const DNS_LABEL = /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/;
const TLD = /^(?:[a-z]{2,63}|xn--[a-z0-9-]{1,59})$/;
const IPV4 = /^[0-9]{1,3}(?:\.[0-9]{1,3}){3}$/;

function clean(raw: string): string {
  return raw.normalize("NFKC").trim();
}

function isValidPhone(raw: string): boolean {
  const text = clean(raw).replace(PHONE_SEPARATORS, "");
  let national: string | null = null;
  if (text.startsWith("+")) {
    if (!text.startsWith("+84")) return false;
    national = text.slice(3);
  } else if (text.startsWith("0084")) {
    national = text.slice(4);
  } else if (text.startsWith("84") && (text.length === 11 || text.length === 12)) {
    national = text.slice(2);
  }
  let normalized = text;
  if (national !== null) {
    // Nhiều người viết "+84 (0) 912..." nên bỏ một số 0 sau mã quốc gia trước khi thêm lại.
    normalized = "0" + (national.startsWith("0") ? national.slice(1) : national);
  }
  return MOBILE.test(normalized) || LANDLINE.test(normalized);
}

function isValidBankAccount(raw: string): boolean {
  return BANK_DIGITS.test(clean(raw).replace(BANK_SEPARATORS, ""));
}

function isValidUrlOrDomain(raw: string): boolean {
  const text = clean(raw);
  if (!text || /[\s\p{C}]/u.test(text)) return false;
  let candidate: string;
  if (text.includes("://")) {
    const scheme = text.split("://", 1)[0]?.toLowerCase();
    if (scheme !== "http" && scheme !== "https") return false;
    candidate = text;
  } else {
    if (SCHEME_LIKE.test(text)) return false;
    candidate = `http://${text}`;
  }
  let host: string;
  try {
    host = new URL(candidate).hostname;
  } catch {
    return false;
  }
  if (!host || host.includes("%")) return false;
  host = host.replace(/\.+$/, "");
  if (host.startsWith("[") || IPV4.test(host)) return true;
  const labels = host.split(".");
  const tld = labels[labels.length - 1] ?? "";
  return labels.length >= 2 && labels.every((label) => DNS_LABEL.test(label)) && TLD.test(tld);
}

/** Trả thông báo lỗi tiếng Việt, hoặc `null` nếu giá trị dùng được để gửi. */
export function validateLookupValue(type: LookupType, raw: string): string | null {
  if (!raw.trim()) return EMPTY_MESSAGE;
  if (raw.length > LOOKUP_VALUE_MAX_LENGTH) return TOO_LONG_MESSAGE;
  const valid =
    type === "phone" ? isValidPhone(raw) : type === "bank_account" ? isValidBankAccount(raw) : isValidUrlOrDomain(raw);
  return valid ? null : INVALID_MESSAGES[type];
}
