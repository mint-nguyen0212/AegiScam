import { Info } from "lucide-react";

import { EmptyState, ErrorState } from "@/components/feedback/states";
import { KNOWLEDGE_LIST_NOTE } from "@/components/knowledge/notes";
import { TopicCard } from "@/components/knowledge/topic-card";
import { PageHeader } from "@/components/ui/layout";
import { useKnowledgeTopics } from "@/services/queries";

/** Khung chờ cho danh sách chủ đề. Vùng này là `role="status"` để trình đọc màn hình biết đang tải. */
function TopicListSkeleton({ count = 6 }: { count?: number }) {
  return (
    <div role="status" aria-busy="true" data-testid="knowledge-skeleton">
      <span className="sr-only">Đang tải thư viện kiến thức…</span>
      <ul aria-hidden className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {Array.from({ length: count }, (_, index) => (
          <li key={index} className="h-48 animate-pulse rounded-card border border-line bg-white/[0.04]" />
        ))}
      </ul>
    </div>
  );
}

export function KnowledgePage() {
  const topics = useKnowledgeTopics();

  let content;
  if (topics.isPending) {
    content = <TopicListSkeleton />;
  } else if (topics.isError) {
    content = (
      <ErrorState
        title="Không tải được thư viện kiến thức"
        description={topics.error.message}
        onRetry={() => void topics.refetch()}
      />
    );
  } else if (topics.data.length === 0) {
    content = (
      <EmptyState
        title="Chưa có bài kiến thức nào"
        description="Thư viện hiện chưa có bài viết được công bố. Bạn vui lòng quay lại sau."
      />
    );
  } else {
    content = (
      <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {topics.data.map((topic) => (
          <li key={topic.slug}>
            <TopicCard topic={topic} />
          </li>
        ))}
      </ul>
    );
  }

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Kiến thức"
        title="Thư viện kiến thức"
        description="Cách nhận biết, kiểm tra và xử lý các kịch bản lừa đảo thường gặp."
      />

      <div className="flex items-start gap-3 rounded-control border border-line bg-white/[0.03] px-4 py-3 text-body-sm text-muted">
        <Info aria-hidden className="mt-0.5 size-5 shrink-0" />
        <p>{KNOWLEDGE_LIST_NOTE}</p>
      </div>

      <div aria-live="polite">{content}</div>
    </div>
  );
}
