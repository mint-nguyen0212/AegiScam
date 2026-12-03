import { ArrowRight } from "lucide-react";
import { Link } from "react-router";

import { SCENARIO_LABEL } from "@/components/analysis/labels";
import { Tag } from "@/components/outbreaks/tag";
import type { KnowledgeTopicSummary } from "@/services/queries";

/**
 * Thẻ một chủ đề. Cả thẻ bấm được qua liên kết ở tiêu đề (lớp phủ `after:`), nên chỉ có một điểm dừng
 * bàn phím. Bản tóm tắt của API không có `is_sample`, nên nhãn "Dữ liệu mẫu" nằm ở trang chi tiết.
 */
export function TopicCard({ topic }: { topic: KnowledgeTopicSummary }) {
  return (
    <article
      data-testid="knowledge-card"
      className="relative flex h-full flex-col gap-4 rounded-card border border-line bg-surface/80 p-5 transition-colors hover:border-line-strong has-[a:focus-visible]:border-brand-pink"
    >
      <div>
        <Tag>{SCENARIO_LABEL[topic.scenario_family]}</Tag>
      </div>

      <h2 className="text-card font-semibold">
        <Link
          to={`/kien-thuc/${encodeURIComponent(topic.slug)}`}
          className="rounded-control outline-offset-4 after:absolute after:inset-0 after:content-['']"
        >
          {topic.title}
        </Link>
      </h2>

      <p className="text-body-sm text-muted">{topic.summary}</p>

      <p aria-hidden className="mt-auto flex items-center gap-2 border-t border-line pt-4 text-body-sm font-semibold text-brand-pink">
        Đọc bài
        <ArrowRight className="size-4" />
      </p>
    </article>
  );
}
