import { useEffect, type ReactNode } from "react";
import { useLocation } from "react-router";

import { AnchorLink } from "@/components/ui/anchor-link";
import { Container } from "@/components/ui/layout";

export interface ContentSection {
  id: string;
  title: string;
  body: ReactNode;
}

/**
 * Bố cục cho trang nội dung dài (Giới thiệu, Quyền riêng tư): tiêu đề, mục lục dính bên trái trên
 * desktop, nội dung đọc được ở bề rộng tối đa khoảng 70 ký tự mỗi dòng.
 */
export function ContentPage({
  eyebrow,
  title,
  lead,
  updated,
  sections,
}: {
  eyebrow: string;
  title: string;
  lead: ReactNode;
  updated?: string;
  sections: ContentSection[];
}) {
  const { hash } = useLocation();

  // Mở thẳng đường dẫn có hash (ví dụ /quyen-rieng-tu#luu-tru): cuộn tới mục đó sau khi render.
  // ScrollRestoration của router đặt cuộn thủ công nên trình duyệt không tự làm việc này.
  useEffect(() => {
    const id = decodeURIComponent(hash.slice(1));
    if (!id) return;
    let cancelled = false;
    const scroll = () => {
      if (!cancelled) document.getElementById(id)?.scrollIntoView({ block: "start" });
    };
    scroll();
    // Montserrat tải xong (font-display: swap) làm chữ đổi chiều cao, nên cuộn lại một lần nữa.
    void document.fonts?.ready.then(scroll);
    return () => {
      cancelled = true;
    };
  }, [hash]);

  return (
    <>
      <section className="relative isolate overflow-hidden border-b border-line">
        <div aria-hidden className="bg-hero-glow absolute inset-0 -z-10 opacity-80" />
        <Container className="py-16 sm:py-24">
          <p className="mb-4 text-caption font-semibold tracking-[0.12em] text-brand-pink uppercase">{eyebrow}</p>
          <h1 className="max-w-3xl text-page font-bold">{title}</h1>
          <div className="mt-5 max-w-2xl text-body text-muted sm:text-[1.0625rem] sm:leading-7">{lead}</div>
          {updated ? <p className="mt-6 text-caption text-subtle">Cập nhật: {updated}</p> : null}
        </Container>
      </section>
      <Container className="grid gap-12 py-14 lg:grid-cols-[220px_1fr] lg:gap-16 lg:py-20">
        <nav aria-label="Mục lục" className="hidden lg:block">
          <ol className="sticky top-24 space-y-2 border-l border-line text-body-sm">
            {sections.map((section) => (
              <li key={section.id}>
                <AnchorLink
                  targetId={section.id}
                  className="-ml-px block border-l border-transparent py-1 pl-4 text-muted hover:border-brand-pink hover:text-fg"
                >
                  {section.title}
                </AnchorLink>
              </li>
            ))}
          </ol>
        </nav>
        <div className="max-w-[70ch] space-y-14">
          {sections.map((section) => (
            <section
              key={section.id}
              id={section.id}
              aria-labelledby={`${section.id}-title`}
              tabIndex={-1}
              className="scroll-mt-24 focus:outline-none"
            >
              <h2 id={`${section.id}-title`} className="text-section font-bold">
                {section.title}
              </h2>
              <div className="mt-4 space-y-4 text-body text-muted">{section.body}</div>
            </section>
          ))}
        </div>
      </Container>
    </>
  );
}

/** Danh sách có dấu đầu dòng hồng, dùng trong trang nội dung. */
export function Bullets({ items }: { items: ReactNode[] }) {
  return (
    <ul className="space-y-3">
      {items.map((item, index) => (
        <li key={index} className="flex gap-3">
          <span aria-hidden className="mt-2.5 size-1.5 shrink-0 rounded-full bg-brand-pink" />
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}

export function Strong({ children }: { children: ReactNode }) {
  return <strong className="font-semibold text-fg">{children}</strong>;
}
