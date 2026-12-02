import { Menu, X } from "lucide-react";
import { useEffect, useId, useState } from "react";
import { NavLink, useLocation } from "react-router";

import { Logo } from "@/components/brand/logo";
import { ButtonLink } from "@/components/ui/button";
import { Container } from "@/components/ui/layout";
import { cn } from "@/lib/cn";

import { APP_NAV, PRIMARY_CTA, PUBLIC_NAV, type NavItem } from "./navigation";

export type HeaderVariant = "public" | "app";

function desktopLinkClass({ isActive }: { isActive: boolean }) {
  return cn(
    "relative inline-flex h-16 items-center whitespace-nowrap px-2.5 text-body-sm font-medium transition-colors lg:px-3",
    "after:absolute after:inset-x-2.5 after:bottom-0 after:h-0.5 after:rounded-full after:transition-colors lg:after:inset-x-3",
    isActive ? "text-fg font-semibold after:bg-brand-pink" : "text-muted hover:text-fg after:bg-transparent",
  );
}

function mobileLinkClass({ isActive }: { isActive: boolean }) {
  return cn(
    "flex items-center rounded-control px-4 py-3 text-body font-medium transition-colors",
    isActive ? "bg-white/[0.06] text-fg font-semibold" : "text-muted hover:bg-white/[0.04] hover:text-fg",
  );
}

/**
 * Header ngang dùng chung (docs/DESIGN.md §4).
 * - `app`: Tổng quan, Phân tích, Tra cứu, Ổ dịch, Kiến thức.
 * - `public`: Giới thiệu, Kiến thức và nút "Kiểm tra ngay".
 * Dưới 768px, các mục điều hướng gom vào menu mở bằng nút.
 */
export function SiteHeader({ variant }: { variant: HeaderVariant }) {
  const items: readonly NavItem[] = variant === "app" ? APP_NAV : PUBLIC_NAV;
  const menuId = useId();
  const { pathname } = useLocation();
  // Menu nhớ trang nơi nó được mở. Chuyển trang thì tự đóng, không cần effect đặt lại state.
  const [openOn, setOpenOn] = useState<string | null>(null);
  const open = openOn === pathname;
  const setOpen = (next: boolean | ((value: boolean) => boolean)) => {
    const value = typeof next === "function" ? next(open) : next;
    setOpenOn(value ? pathname : null);
  };

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpenOn(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-black/70 backdrop-blur-xl">
      <Container className="flex h-16 items-center gap-6">
        {/* Logo luôn về Landing, ở cả trang public và trang ứng dụng. */}
        <Logo />

        <nav aria-label="Điều hướng chính" className="hidden flex-1 md:block">
          <ul className={cn("flex items-center", variant === "app" ? "justify-end lg:justify-center" : "justify-end")}>
            {items.map((item) => (
              <li key={item.to}>
                <NavLink to={item.to} className={desktopLinkClass}>
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        <div className="ml-auto flex items-center gap-2 md:ml-0">
          {variant === "public" ? (
            <ButtonLink to={PRIMARY_CTA.to} size="md" className="h-9 px-3.5 sm:h-10 sm:px-4">
              {PRIMARY_CTA.label}
            </ButtonLink>
          ) : (
            // Giữ cân đối với logo khi menu căn giữa trên desktop.
            <span aria-hidden className="hidden w-[164px] lg:block" />
          )}
          <button
            type="button"
            className="inline-grid size-10 place-items-center rounded-control text-fg hover:bg-white/[0.06] md:hidden"
            aria-expanded={open}
            aria-controls={menuId}
            aria-label={open ? "Đóng menu" : "Mở menu"}
            onClick={() => setOpen((value) => !value)}
          >
            {open ? <X aria-hidden className="size-5" /> : <Menu aria-hidden className="size-5" />}
          </button>
        </div>
      </Container>

      <div id={menuId} hidden={!open} className="border-t border-line bg-black/95 md:hidden">
        <nav aria-label="Điều hướng chính trên thiết bị di động">
          <Container className="flex flex-col gap-1 py-3">
            {items.map((item) => (
              <NavLink key={item.to} to={item.to} className={mobileLinkClass}>
                {item.label}
              </NavLink>
            ))}
          </Container>
        </nav>
      </div>
    </header>
  );
}
