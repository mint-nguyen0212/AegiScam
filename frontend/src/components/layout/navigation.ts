export interface NavItem {
  to: string;
  label: string;
}

/** Application Header (docs/DESIGN.md §4). Không có đăng nhập, tài khoản hay avatar. */
export const APP_NAV: readonly NavItem[] = [
  { to: "/tong-quan", label: "Tổng quan" },
  { to: "/phan-tich", label: "Phân tích" },
  { to: "/tra-cuu", label: "Tra cứu" },
  { to: "/o-dich", label: "Ổ dịch" },
  { to: "/kien-thuc", label: "Kiến thức" },
];

/** Public Header: Tổng quan, Giới thiệu, Kiến thức, kèm nút hành động "Kiểm tra ngay". */
export const PUBLIC_NAV: readonly NavItem[] = [
  { to: "/tong-quan", label: "Tổng quan" },
  { to: "/gioi-thieu", label: "Giới thiệu" },
  { to: "/kien-thuc", label: "Kiến thức" },
];

export const PRIMARY_CTA: NavItem = { to: "/phan-tich", label: "Kiểm tra ngay" };

export const FOOTER_NAV: readonly NavItem[] = [
  { to: "/gioi-thieu", label: "Giới thiệu" },
  { to: "/kien-thuc", label: "Kiến thức" },
  { to: "/quyen-rieng-tu", label: "Quyền riêng tư và dữ liệu" },
];
