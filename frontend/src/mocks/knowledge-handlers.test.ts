import topicExample from "@examples/knowledge_topic.json";
import topicsExample from "@examples/knowledge_topics.json";

import { apiRequest } from "@/services/api";
import type { KnowledgeTopic } from "@/services/queries";

describe("handler MSW Kiến thức dùng ví dụ contract", () => {
  it("danh sách trả đúng ví dụ contract", async () => {
    expect(await apiRequest("/api/knowledge/topics")).toEqual(topicsExample);
  });

  it("bài đầu trả đúng ví dụ chi tiết", async () => {
    expect(await apiRequest(`/api/knowledge/topics/${topicExample.slug}`)).toEqual(topicExample);
  });

  it("mọi bài trong danh sách mở được và là dữ liệu mẫu", async () => {
    for (const item of topicsExample) {
      const topic = await apiRequest<KnowledgeTopic>(`/api/knowledge/topics/${item.slug}`);
      expect(topic.slug).toBe(item.slug);
      expect(topic.title).toBe(item.title);
      expect(topic.is_sample).toBe(true);
      expect(topic.body_markdown.length).toBeGreaterThan(0);
    }
  });

  it("slug lạ trả 404 not_found theo D11", async () => {
    await expect(apiRequest("/api/knowledge/topics/khong-co")).rejects.toMatchObject({
      status: 404,
      code: "not_found",
    });
  });
});
