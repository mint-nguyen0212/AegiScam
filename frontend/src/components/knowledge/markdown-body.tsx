import { ExternalLink } from "lucide-react";
import { useMemo, type ReactNode } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import { Link } from "react-router";

import { AnchorLink } from "@/components/ui/anchor-link";

import type { TocHeading } from "./headings";
import { classifyHref } from "./link-target";

const LINK_CLASS =
  "rounded-sm text-brand-pink underline underline-offset-4 hover:text-fg focus-visible:outline-offset-4";

interface MarkdownBodyProps {
  markdown: string;
  /** Mục lục của chính chuỗi `markdown` (từ `extractHeadings`), dùng để gắn `id` cho tiêu đề. */
  headings: readonly TocHeading[];
}

function buildComponents(headings: readonly TocHeading[]): Components {
  const idByLine = new Map(headings.map((heading) => [heading.line, heading.id]));
  const idOf = (node: { position?: { start: { line: number } } } | undefined) =>
    node?.position ? idByLine.get(node.position.start.line) : undefined;

  const heading = (Tag: "h2" | "h3", className: string): NonNullable<Components["h2"]> =>
    function Heading({ node, children }) {
      return (
        <Tag id={idOf(node)} tabIndex={-1} className={`scroll-mt-24 focus:outline-none ${className}`}>
          {children}
        </Tag>
      );
    };

  return {
    // Trang đã có một h1 (tên bài), nên h1 trong thân bài hạ xuống h2.
    h1: heading("h2", "mt-12 text-section font-bold first:mt-0"),
    h2: heading("h2", "mt-12 text-section font-bold first:mt-0"),
    h3: heading("h3", "mt-8 text-card font-semibold"),
    h4: ({ children }) => <h4 className="mt-6 font-semibold text-fg">{children}</h4>,
    h5: ({ children }) => <h4 className="mt-6 font-semibold text-fg">{children}</h4>,
    h6: ({ children }) => <h4 className="mt-6 font-semibold text-fg">{children}</h4>,
    p: ({ children }) => <p className="mt-4 text-muted first:mt-0">{children}</p>,
    strong: ({ children }) => <strong className="font-semibold text-fg">{children}</strong>,
    em: ({ children }) => <em className="italic">{children}</em>,
    ul: ({ children }) => (
      <ul className="mt-4 list-disc space-y-2 pl-6 text-muted marker:text-brand-pink">{children}</ul>
    ),
    ol: ({ children }) => (
      <ol className="mt-4 list-decimal space-y-2 pl-6 text-muted marker:font-semibold marker:text-brand-pink">
        {children}
      </ol>
    ),
    li: ({ children }) => <li className="pl-1">{children}</li>,
    blockquote: ({ children }) => (
      <blockquote className="mt-4 rounded-r-control border-l-2 border-brand-pink bg-white/[0.04] px-4 py-3 text-fg [&>p]:mt-0">
        {children}
      </blockquote>
    ),
    hr: () => <hr className="my-10 border-line" />,
    pre: ({ children }) => (
      <pre className="mt-4 overflow-x-auto rounded-control border border-line bg-white/[0.04] p-4 text-body-sm text-fg [&_code]:bg-transparent [&_code]:p-0">
        {children}
      </pre>
    ),
    code: ({ children }) => (
      <code className="rounded bg-white/10 px-1.5 py-0.5 text-[0.9em] text-fg">{children}</code>
    ),
    // Không tải ảnh ngoài từ nội dung bài (theo dõi, nội dung không kiểm soát được): chỉ giữ chữ thay thế.
    img: ({ alt }) => (alt ? <span>{alt}</span> : null),
    a: ({ href, children }) => <MarkdownLink href={href}>{children}</MarkdownLink>,
  };
}

function MarkdownLink({ href, children }: { href: string | undefined; children?: ReactNode }) {
  const target = classifyHref(href);
  switch (target.kind) {
    case "internal":
      return (
        <Link to={target.to} className={LINK_CLASS}>
          {children}
        </Link>
      );
    case "anchor":
      return (
        <AnchorLink targetId={target.targetId} className={LINK_CLASS}>
          {children}
        </AnchorLink>
      );
    case "external":
      return (
        <a href={target.href} target="_blank" rel="noopener noreferrer" className={LINK_CLASS}>
          {children}
          <ExternalLink aria-hidden className="ml-1 inline size-3.5 align-baseline" />
          <span className="sr-only"> (mở trong tab mới)</span>
        </a>
      );
    case "blocked":
      return <span>{children}</span>;
  }
}

/**
 * Hiển thị Markdown của bài kiến thức. An toàn theo thiết kế: không có `rehype-raw` và không có
 * `dangerouslySetInnerHTML`, nên HTML thô trong nội dung hiện như chữ; liên kết đi qua `classifyHref`;
 * ảnh không được tải.
 */
export function MarkdownBody({ markdown, headings }: MarkdownBodyProps) {
  const components = useMemo(() => buildComponents(headings), [headings]);
  return <ReactMarkdown components={components}>{markdown}</ReactMarkdown>;
}
