import { ArrowLeft } from "lucide-react";
import { isRouteErrorResponse, useRouteError } from "react-router";

import { ButtonLink } from "@/components/ui/button";
import { Container } from "@/components/ui/layout";

interface ErrorPageProps {
  /** Mã hiển thị lớn. Mặc định 404. */
  code?: string;
  title?: string;
  description?: string;
}

/** Mẫu trang lỗi dùng chung: route không tồn tại, không tìm thấy dữ liệu, lỗi hệ thống. */
export function ErrorPage({
  code = "404",
  title = "Không tìm thấy trang",
  description = "Đường dẫn có thể đã sai hoặc nội dung không còn tồn tại.",
}: ErrorPageProps) {
  return (
    <section className="relative isolate overflow-hidden">
      <div aria-hidden className="bg-hero-glow absolute inset-0 -z-10 opacity-70" />
      <Container className="flex min-h-[60dvh] flex-col items-start justify-center py-24">
        <p className="text-caption font-bold tracking-[0.2em] text-brand-pink">LỖI {code}</p>
        <h1 className="mt-4 text-page font-bold">{title}</h1>
        <p className="mt-4 max-w-xl text-body text-muted">{description}</p>
        <div className="mt-10 flex flex-wrap gap-3">
          <ButtonLink to="/">
            <ArrowLeft aria-hidden className="size-4" />
            Về trang chủ
          </ButtonLink>
          <ButtonLink to="/tong-quan" variant="secondary">
            Đến Tổng quan
          </ButtonLink>
        </div>
      </Container>
    </section>
  );
}

/** Trang lỗi khi router bắt được lỗi (loader lỗi, render lỗi ngoài ErrorBoundary). */
export function RouteErrorPage() {
  const error = useRouteError();
  if (isRouteErrorResponse(error) && error.status === 404) return <ErrorPage />;
  return (
    <ErrorPage
      code="500"
      title="Hệ thống gặp lỗi"
      description="Đã có lỗi khi tải trang. Vui lòng thử lại sau ít phút."
    />
  );
}
