/**
 * Cấu hình ba loại tra cứu Blocklist. Giá trị `type` trùng tham số `type` của
 * `GET /api/blocklist/lookup` (docs/contracts/platform.md). API bắt buộc `type`, nên UI không tự đoán.
 */
export type LookupType = "url" | "phone" | "bank_account";

export interface LookupTypeConfig {
  type: LookupType;
  /** Nhãn ngắn trên lựa chọn loại. */
  optionLabel: string;
  /** Nhãn ô nhập. */
  inputLabel: string;
  placeholder: string;
  /** Ví dụ định dạng hợp lệ, dùng ở trạng thái trống. */
  examples: string[];
  /** Nhãn của giá trị trong kết quả. */
  resultLabel: string;
  inputMode: "url" | "tel" | "numeric";
}

export const LOOKUP_TYPES: readonly LookupTypeConfig[] = [
  {
    type: "url",
    optionLabel: "Đường link",
    inputLabel: "Đường link hoặc tên miền cần kiểm tra",
    placeholder: "Ví dụ: https://ten-mien.vn/duong-dan",
    examples: ["https://ten-mien.vn/khuyen-mai", "ten-mien.vn"],
    resultLabel: "Tên miền được tra cứu",
    inputMode: "url",
  },
  {
    type: "phone",
    optionLabel: "Số điện thoại",
    inputLabel: "Số điện thoại cần kiểm tra",
    placeholder: "Ví dụ: 0912 345 678 hoặc +84 912 345 678",
    examples: ["0912 345 678", "+84 912 345 678"],
    resultLabel: "Số điện thoại được tra cứu",
    inputMode: "tel",
  },
  {
    type: "bank_account",
    optionLabel: "Số tài khoản",
    inputLabel: "Số tài khoản ngân hàng cần kiểm tra",
    placeholder: "Ví dụ: 0123456789 (6 đến 19 chữ số)",
    examples: ["0123456789", "1903 1234 5678"],
    resultLabel: "Số tài khoản được tra cứu",
    inputMode: "numeric",
  },
];

export function getLookupConfig(type: LookupType): LookupTypeConfig {
  const config = LOOKUP_TYPES.find((item) => item.type === type);
  if (!config) throw new Error(`Loại tra cứu không hợp lệ: ${type}`);
  return config;
}

export function isLookupType(value: unknown): value is LookupType {
  return LOOKUP_TYPES.some((item) => item.type === value);
}
