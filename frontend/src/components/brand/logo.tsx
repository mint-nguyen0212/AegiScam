import logoUrl from "@assets/logo/aegiscam_logo.svg";
import { Link } from "react-router";

import { cn } from "@/lib/cn";

/**
 * Logo chính thức AegiScam (`frontend/assets/logo/aegiscam_logo.svg`). Dùng nguyên file, không
 * vẽ lại, không đổi màu. Tỉ lệ gốc 381.45 × 65.11.
 */
export function Logo({ className, to = "/" }: { className?: string; to?: string }) {
  return (
    <Link
      to={to}
      className={cn("inline-flex shrink-0 items-center rounded-md py-2", className)}
      aria-label="AegiScam, về trang chủ"
    >
      <img src={logoUrl} alt="AegiScam" width={164} height={28} className="h-6 w-auto sm:h-7" />
    </Link>
  );
}
