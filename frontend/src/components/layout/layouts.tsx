import type { ReactNode } from "react";
import { Outlet, ScrollRestoration } from "react-router";

import { ErrorBoundary } from "@/components/feedback/states";
import { AnchorLink } from "@/components/ui/anchor-link";
import { Container } from "@/components/ui/layout";

import { SiteFooter } from "./site-footer";
import { SiteHeader, type HeaderVariant } from "./site-header";

function SkipLink() {
  return (
    <AnchorLink
      targetId="noi-dung"
      className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-control focus:bg-brand-pink focus:px-4 focus:py-2 focus:font-semibold focus:text-brand-black"
    >
      Bỏ qua đến nội dung
    </AnchorLink>
  );
}

function Shell({ variant, children }: { variant: HeaderVariant; children: ReactNode }) {
  return (
    <div className="flex min-h-dvh flex-col">
      <SkipLink />
      <SiteHeader variant={variant} />
      <main id="noi-dung" tabIndex={-1} className="flex-1 focus:outline-none">
        <ErrorBoundary>{children}</ErrorBoundary>
      </main>
      <SiteFooter />
      <ScrollRestoration />
    </div>
  );
}

/** Trang public: Landing, Giới thiệu, Quyền riêng tư, trang lỗi. Nội dung tự quản lý bề rộng. */
export function PublicLayout() {
  return (
    <Shell variant="public">
      <Outlet />
    </Shell>
  );
}

/** Trang ứng dụng: Tổng quan, Phân tích, Tra cứu, Ổ dịch, Kiến thức. */
export function AppLayout() {
  return (
    <Shell variant="app">
      <Container className="py-10 sm:py-14">
        <Outlet />
      </Container>
    </Shell>
  );
}
