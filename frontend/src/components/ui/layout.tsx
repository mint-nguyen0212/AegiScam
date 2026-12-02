import type { HTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/cn";

/** Khung nội dung có bề rộng tối đa 1200px và lề hai bên theo kích thước màn hình. */
export function Container({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("mx-auto w-full max-w-[1200px] px-5 sm:px-8", className)} {...props} />;
}

export function Card({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn("rounded-card border border-line bg-surface/80 p-6 backdrop-blur-sm", className)}
      {...props}
    />
  );
}

interface PageHeaderProps {
  eyebrow?: string;
  title: string;
  description?: ReactNode;
  actions?: ReactNode;
}

/** Tiêu đề trang ứng dụng: nhãn nhỏ, tiêu đề 32–40px, mô tả. */
export function PageHeader({ eyebrow, title, description, actions }: PageHeaderProps) {
  return (
    <div className="flex flex-col gap-4 border-b border-line pb-8 sm:flex-row sm:items-end sm:justify-between">
      <div className="max-w-2xl">
        {eyebrow ? (
          <p className="mb-3 text-caption font-semibold tracking-[0.12em] text-brand-pink uppercase">{eyebrow}</p>
        ) : null}
        <h1 className="text-page font-bold">{title}</h1>
        {description ? <div className="mt-3 text-body text-muted">{description}</div> : null}
      </div>
      {actions ? <div className="flex flex-wrap gap-3">{actions}</div> : null}
    </div>
  );
}

export function SectionHeading({ id, title, description }: { id?: string; title: string; description?: string }) {
  return (
    <div className="mb-8 max-w-2xl">
      <h2 id={id} className="text-section font-bold">
        {title}
      </h2>
      {description ? <p className="mt-3 text-body text-muted">{description}</p> : null}
    </div>
  );
}
