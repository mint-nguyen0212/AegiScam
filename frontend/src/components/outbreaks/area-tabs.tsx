import { NavLink } from "react-router";

import { cn } from "@/lib/cn";

const TABS = [
  { to: "/o-dich", label: "Danh sách", end: true },
  { to: "/o-dich/ban-do", label: "Bản đồ", end: false },
] as const;

/** Thanh chuyển giữa Danh sách và Bản đồ trong khu vực Ổ dịch. Là điều hướng giữa hai route, không phải tab ẩn. */
export function OutbreakAreaTabs() {
  return (
    <nav aria-label="Chế độ xem Ổ dịch" className="flex gap-1 border-b border-line">
      {TABS.map((tab) => (
        <NavLink
          key={tab.to}
          to={tab.to}
          end={tab.end}
          className={({ isActive }) =>
            cn(
              "relative -mb-px inline-flex h-11 items-center px-4 text-body-sm font-medium transition-colors",
              "border-b-2",
              isActive
                ? "border-brand-pink font-semibold text-fg"
                : "border-transparent text-muted hover:text-fg",
            )
          }
        >
          {tab.label}
        </NavLink>
      ))}
    </nav>
  );
}
