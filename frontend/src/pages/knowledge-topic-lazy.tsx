import { lazy, Suspense } from "react";

import { LoadingState } from "@/components/feedback/states";

// Trang bài viết kéo theo react-markdown, nên chỉ tải khi người dùng mở một bài.
const KnowledgeTopicPage = lazy(() =>
  import("./knowledge-topic-page").then((module) => ({ default: module.KnowledgeTopicPage })),
);

export function LazyKnowledgeTopicPage() {
  return (
    <Suspense fallback={<LoadingState title="Đang tải bài viết…" />}>
      <KnowledgeTopicPage />
    </Suspense>
  );
}
