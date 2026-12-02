import { BookOpen, FileSearch, Megaphone } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router";

import { resolveEvidenceAnchor } from "@/components/analysis/anchors";
import { AnchorLink } from "@/components/ui/anchor-link";
import type { Schemas } from "@/services/api";

import type { ChatCitation } from "./use-chat-session";

type ReportResponse = Schemas["ReportResponse"];

const ITEM_CLASS =
  "flex w-full items-start gap-2 rounded-control border border-line bg-white/[0.03] px-3 py-2 text-left text-caption";
const LINK_CLASS =
  `${ITEM_CLASS} text-fg transition-colors hover:bg-white/[0.08] ` +
  "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-pink";

function Body({ icon, label, snippet }: { icon: ReactNode; label: string; snippet: string }) {
  return (
    <>
      <span aria-hidden className="mt-0.5 shrink-0 text-brand-pink">
        {icon}
      </span>
      <span className="min-w-0">
        <span className="block font-semibold">{label}</span>
        <span className="line-clamp-3 break-words whitespace-pre-wrap text-muted">{snippet}</span>
      </span>
    </>
  );
}

function Citation({ citation, report }: { citation: ChatCitation; report: ReportResponse }) {
  const { kind, ref, snippet } = citation;

  if (kind === "evidence_span") {
    const targetId = resolveEvidenceAnchor(report, ref);
    return (
      <AnchorLink targetId={targetId} className={LINK_CLASS}>
        <Body icon={<FileSearch className="size-4" />} label="Xem bằng chứng trong báo cáo" snippet={snippet} />
      </AnchorLink>
    );
  }
  if (kind === "campaign") {
    return (
      <Link to={`/o-dich/${encodeURIComponent(ref)}`} className={LINK_CLASS}>
        <Body icon={<Megaphone className="size-4" />} label="Xem chiến dịch" snippet={snippet} />
      </Link>
    );
  }
  // `knowledge`: chưa có trang đích thật (T-13), nên chỉ hiển thị chữ, không tạo liên kết.
  return (
    <div className={ITEM_CLASS}>
      <Body icon={<BookOpen className="size-4" />} label="Bài kiến thức" snippet={snippet} />
    </div>
  );
}

/** Trích dẫn dưới một câu trả lời. Không bao giờ tạo liên kết ra ngoài ứng dụng. */
export function CitationList({ citations, report }: { citations: readonly ChatCitation[]; report: ReportResponse }) {
  if (citations.length === 0) return null;
  return (
    <div className="mt-3 space-y-2">
      <p className="text-caption font-semibold text-subtle">Căn cứ của câu trả lời</p>
      <ul className="space-y-2">
        {citations.map((citation, index) => (
          <li key={`${citation.kind}-${citation.ref}-${index}`}>
            <Citation citation={citation} report={report} />
          </li>
        ))}
      </ul>
    </div>
  );
}
