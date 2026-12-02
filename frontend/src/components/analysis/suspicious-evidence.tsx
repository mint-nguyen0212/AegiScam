import { Quote } from "lucide-react";

import { Card } from "@/components/ui/layout";

import { textEvidenceAnchorId } from "./anchors";
import {
  buildSegments,
  collectEvidenceTexts,
  locateSpans,
  type EvidenceText,
  type HighlightRange,
  type SuspiciousSpan,
} from "./highlight";
import type { Schemas } from "@/services/api";

type ReportResponse = Schemas["ReportResponse"];

function sourceLabel(source: EvidenceText): string {
  return source.imageNumber === null ? "Văn bản bạn gửi" : `Chữ trong ảnh ${source.imageNumber}`;
}

function HighlightedText({ source, ranges }: { source: EvidenceText; ranges: readonly HighlightRange[] | undefined }) {
  return (
    <p className="text-body-sm leading-7 break-words whitespace-pre-wrap">
      {buildSegments(source.text, ranges).map((segment, index) =>
        segment.spans.length > 0 ? (
          <mark
            key={index}
            className="rounded-[0.25rem] bg-brand-pink/25 px-0.5 text-fg underline decoration-brand-pink decoration-2 underline-offset-4"
          >
            {segment.text}
            <sup className="ml-0.5 text-[0.7em] font-bold text-brand-pink">{segment.spans.join(",")}</sup>
          </mark>
        ) : (
          <span key={index}>{segment.text}</span>
        ),
      )}
    </p>
  );
}

/**
 * Các đoạn đáng ngờ, tô sáng bằng `<mark>` trong văn bản ĐÃ CHE PII do server trả về.
 * Không hiển thị bản nháp gốc của người dùng ở đây. Span không tìm thấy trong văn bản đã che được
 * hiển thị dạng trích dẫn kèm lý do, nên không bị mất.
 */
export function SuspiciousEvidence({ report, spans }: { report: ReportResponse; spans: readonly SuspiciousSpan[] }) {
  if (spans.length === 0) return null;
  const sources = collectEvidenceTexts(report);
  const { ranges, unmatched } = locateSpans(sources, spans);
  const highlighted = sources.filter((source) => ranges.has(source.id));

  return (
    <Card className="space-y-4">
      <div>
        <h2 className="text-card font-semibold">Đoạn đáng ngờ trong bằng chứng</h2>
        <p className="mt-1 text-body-sm text-muted">
          Đoạn được tô sáng là phần hệ thống thấy đáng ngờ, trong văn bản đã che thông tin cá nhân.
        </p>
      </div>

      {highlighted.map((source) => (
        <figure
          key={source.id}
          id={textEvidenceAnchorId(source.id)}
          className="scroll-mt-24 space-y-2 rounded-control border border-line bg-surface-raised/60 p-4"
        >
          <figcaption className="text-caption font-semibold text-subtle">{sourceLabel(source)}</figcaption>
          <HighlightedText source={source} ranges={ranges.get(source.id)} />
          {source.quality === "low" ? (
            <p className="text-caption text-subtle">Ảnh khó đọc, chữ trích ra có thể thiếu hoặc sai.</p>
          ) : null}
        </figure>
      ))}

      <ol className="space-y-3">
        {spans.map((span, index) => {
          const number = index + 1;
          const isUnmatched = unmatched.includes(number);
          return (
            <li key={number} className="flex gap-3 text-body-sm">
              <span
                aria-hidden
                className="grid size-6 shrink-0 place-items-center rounded-full bg-brand-pink/25 text-caption font-bold"
              >
                {number}
              </span>
              <div className="min-w-0 space-y-1">
                {isUnmatched ? (
                  <blockquote className="flex gap-2 border-l-2 border-line-strong pl-3 text-muted">
                    <Quote aria-hidden className="mt-1 size-4 shrink-0" />
                    <span className="break-words whitespace-pre-wrap">{span.text}</span>
                  </blockquote>
                ) : null}
                <p>
                  <span className="sr-only">Lý do đoạn {number}: </span>
                  {span.reason}
                </p>
                {isUnmatched ? (
                  <p className="text-caption text-subtle">Không xác định được vị trí đoạn này trong văn bản đã trích.</p>
                ) : null}
              </div>
            </li>
          );
        })}
      </ol>
    </Card>
  );
}
