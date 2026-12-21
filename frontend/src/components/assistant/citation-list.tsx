import { BookOpen, FileSearch, Megaphone } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link } from "react-router";

import { resolveEvidenceAnchor } from "@/components/analysis/anchors";
import { ANALYSIS_STATUS_LABEL, SCENARIO_LABEL } from "@/components/analysis/labels";
import { AnchorLink } from "@/components/ui/anchor-link";
import type { Schemas } from "@/services/api";

import { VISIBLE_CITATIONS } from "./chat-text";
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
    const result = report.result;
    let text = snippet;
    if (result && ref === report.report_id) {
      const { analysis_status: status, risk_level: risk, scenario_family: scenario } = result;
      const summary = `Kết quả: trạng thái ${status}, mức rủi ro ${risk}, kịch bản ${scenario}.`;
      if (snippet === summary) {
        const level = { low: "thấp", medium: "trung bình", high: "cao" }[risk];
        text = `${ANALYSIS_STATUS_LABEL[status]}. Mức rủi ro ${level}. ${SCENARIO_LABEL[scenario]}.`;
      }
    }
    return (
      <AnchorLink targetId={targetId} className={LINK_CLASS}>
        <Body icon={<FileSearch className="size-4" />} label="Xem bằng chứng trong báo cáo" snippet={text} />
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
  if (/^[a-z0-9-]+#muc-[a-z0-9-]+$/.test(ref)) {
    const [heading = "", ...lines] = snippet.split("\n");
    const hasHeading = heading.includes(" — ") && lines.length > 0;
    return (
      <Link to={`/kien-thuc/${ref}`} className={LINK_CLASS} target="_blank" rel="noopener noreferrer">
        <Body
          icon={<BookOpen className="size-4" />}
          label={hasHeading ? heading : "Bài kiến thức (dữ liệu mẫu)"}
          snippet={hasHeading ? lines.join("\n") : snippet}
        />
        {hasHeading && <span className="shrink-0 text-subtle">Mẫu</span>}
      </Link>
    );
  }
  return (
    <div className={ITEM_CLASS}>
      <Body icon={<BookOpen className="size-4" />} label="Bài kiến thức" snippet={snippet} />
    </div>
  );
}

/** Trích dẫn dưới một câu trả lời. Không bao giờ tạo liên kết ra ngoài ứng dụng. */
export function CitationList({ citations, report }: { citations: readonly ChatCitation[]; report: ReportResponse }) {
  const [expanded, setExpanded] = useState(false);
  if (citations.length === 0) return null;
  const hidden = Math.max(0, citations.length - VISIBLE_CITATIONS);
  const preview = citations.slice(0, VISIBLE_CITATIONS);
  const knowledge = citations.find((item) => item.kind === "knowledge");
  if (knowledge && !preview.includes(knowledge)) {
    preview[preview.length - 1] = knowledge;
  }
  const shown = expanded ? citations : preview;
  return (
    <div className="mt-3 space-y-2">
      <p className="text-caption font-semibold text-subtle">Căn cứ của câu trả lời</p>
      <ul className="space-y-2">
        {shown.map((citation, index) => (
          <li key={`${citation.kind}-${citation.ref}-${index}`}>
            <Citation citation={citation} report={report} />
          </li>
        ))}
      </ul>
      {hidden > 0 ? (
        <button
          type="button"
          aria-expanded={expanded}
          onClick={() => setExpanded((value) => !value)}
          className="rounded-control text-caption font-semibold text-brand-pink underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-pink"
        >
          {expanded ? "Thu gọn căn cứ" : `Xem thêm ${hidden} căn cứ`}
        </button>
      ) : null}
    </div>
  );
}
