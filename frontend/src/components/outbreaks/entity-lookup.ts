import type { EntityType } from "@/components/analysis/labels";
import type { LookupType } from "@/components/lookup/lookup-config";

/**
 * Loại tra cứu Blocklist tương ứng với loại thực thể. Tên miền tra như đường link (backend chỉ so khớp
 * tên miền). Loại không ánh xạ được thì trả `null`: chỉ hiển thị chữ, không có liên kết.
 */
export function lookupTypeFor(type: EntityType): LookupType | null {
  switch (type) {
    case "url":
    case "domain":
      return "url";
    case "phone":
      return "phone";
    case "bank_account":
      return "bank_account";
    default:
      return null;
  }
}

/** Liên kết nội bộ tới trang Tra cứu. Giá trị được mã hóa nên không thể tạo ra liên kết ngoài. */
export function lookupHref(type: LookupType, value: string): string {
  return `/tra-cuu?${new URLSearchParams({ type, value }).toString()}`;
}
