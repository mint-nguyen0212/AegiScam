/**
 * Handler MSW cho Kiến thức (T-13G), chỉ dùng trong dev và test. Đứng trước các handler tĩnh trong
 * `handlers.ts` nên được ưu tiên.
 *
 * Danh sách lấy từ ví dụ contract `knowledge_topics.json`. Bài đầu dùng nguyên `knowledge_topic.json`.
 * Các bài còn lại chỉ có tóm tắt trong ví dụ, nên phần thân là một đoạn ngắn dựng từ tóm tắt và ghi rõ là
 * nội dung mẫu (`is_sample=true`). Slug lạ trả 404 `not_found` (D11), giống backend.
 */
import { http, HttpResponse } from "msw";

import errorNotFound from "@examples/error_not_found.json";
import knowledgeTopic from "@examples/knowledge_topic.json";
import knowledgeTopics from "@examples/knowledge_topics.json";

import type { KnowledgeTopic, KnowledgeTopicSummary } from "@/services/queries";

const api = (path: string) => `*${path}`;

export const knowledgeSummaries = knowledgeTopics as unknown as readonly KnowledgeTopicSummary[];

function toTopic(summary: KnowledgeTopicSummary): KnowledgeTopic {
  if (summary.slug === knowledgeTopic.slug) return knowledgeTopic as unknown as KnowledgeTopic;
  return {
    ...summary,
    body_markdown: `## Tóm tắt\n\n${summary.summary}\n\n*Nội dung mẫu, dùng để demo.*`,
    is_sample: true,
  };
}

export const knowledgeHandlers = [
  http.get(api("/api/knowledge/topics"), () => HttpResponse.json(knowledgeSummaries)),

  http.get(api("/api/knowledge/topics/:slug"), ({ params }) => {
    const summary = knowledgeSummaries.find((item) => item.slug === params.slug);
    if (!summary) return HttpResponse.json(errorNotFound, { status: 404 });
    return HttpResponse.json(toTopic(summary));
  }),
];
