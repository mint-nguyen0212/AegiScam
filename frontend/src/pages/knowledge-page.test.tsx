import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import errorInternal from "@examples/error_internal_error.json";
import topicsExample from "@examples/knowledge_topics.json";
import { delay, http, HttpResponse } from "msw";

import { KNOWLEDGE_LIST_NOTE } from "@/components/knowledge/notes";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

const TOPICS = "*/api/knowledge/topics";

describe("Thư viện kiến thức", () => {
  it("hiển thị một thẻ cho mỗi chủ đề kèm nhãn kịch bản, tóm tắt và liên kết tới bài", async () => {
    renderRoute("/kien-thuc");
    const cards = await screen.findAllByTestId("knowledge-card");
    expect(cards).toHaveLength(topicsExample.length);

    topicsExample.forEach((topic, index) => {
      const card = cards[index]!;
      const link = within(card).getByRole("link", { name: topic.title });
      expect(link).toHaveAttribute("href", `/kien-thuc/${topic.slug}`);
      expect(within(card).getByText(topic.summary)).toBeInTheDocument();
      expect(within(card).getByRole("heading", { level: 2, name: topic.title })).toBeInTheDocument();
    });
    expect(within(cards[0]!).getByText("Tuyển dụng giả mạo")).toBeInTheDocument();
    expect(within(cards[1]!).getByText("Mạo danh ngân hàng hoặc cơ quan chức năng")).toBeInTheDocument();
  });

  it("có đúng một h1 và ghi chú dữ liệu giả lập, giới hạn nội dung", async () => {
    renderRoute("/kien-thuc");
    await screen.findAllByTestId("knowledge-card");
    expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
    expect(screen.getByRole("heading", { level: 1, name: "Thư viện kiến thức" })).toBeInTheDocument();
    expect(screen.getByText(KNOWLEDGE_LIST_NOTE)).toBeInTheDocument();
    expect(KNOWLEDGE_LIST_NOTE).toMatch(/dữ liệu giả lập/);
    expect(KNOWLEDGE_LIST_NOTE).toMatch(/không thay thế/);
  });

  it("không có nút hay liên kết giả: mỗi thẻ chỉ có một liên kết", async () => {
    renderRoute("/kien-thuc");
    const cards = await screen.findAllByTestId("knowledge-card");
    for (const card of cards) expect(within(card).getAllByRole("link")).toHaveLength(1);
    expect(within(screen.getByRole("main")).queryByRole("button")).not.toBeInTheDocument();
  });

  it("bấm thẻ chuyển sang trang bài", async () => {
    const user = userEvent.setup();
    const { router } = renderRoute("/kien-thuc");
    await user.click(await screen.findByRole("link", { name: "Mạo danh ngân hàng" }));
    expect(router.state.location.pathname).toBe("/kien-thuc/mao-danh-ngan-hang");
    expect(await screen.findByRole("heading", { level: 1, name: "Mạo danh ngân hàng" })).toBeInTheDocument();
  });

  it("đang tải thì hiển thị khung chờ có role status", async () => {
    server.use(http.get(TOPICS, async () => {
      await delay("infinite");
      return HttpResponse.json([]);
    }));
    renderRoute("/kien-thuc");
    expect(await screen.findByTestId("knowledge-skeleton")).toHaveAttribute("role", "status");
    expect(screen.getByText("Đang tải thư viện kiến thức…")).toBeInTheDocument();
  });

  it("danh sách rỗng hiển thị trạng thái trống, không có thẻ", async () => {
    server.use(http.get(TOPICS, () => HttpResponse.json([])));
    renderRoute("/kien-thuc");
    expect(await screen.findByRole("heading", { name: "Chưa có bài kiến thức nào" })).toBeInTheDocument();
    expect(screen.queryByTestId("knowledge-card")).not.toBeInTheDocument();
  });

  it("lỗi 500 có nút Thử lại và tải lại được", async () => {
    let calls = 0;
    server.use(
      http.get(TOPICS, () => {
        calls += 1;
        return calls === 1 ? HttpResponse.json(errorInternal, { status: 500 }) : HttpResponse.json(topicsExample);
      }),
    );
    const user = userEvent.setup();
    renderRoute("/kien-thuc");
    expect(await screen.findByRole("heading", { name: "Không tải được thư viện kiến thức" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Thử lại" }));
    expect(await screen.findAllByTestId("knowledge-card")).toHaveLength(topicsExample.length);
    expect(calls).toBe(2);
  });

  it("mục Kiến thức trên thanh điều hướng được đánh dấu khi đang mở", async () => {
    renderRoute("/kien-thuc");
    const banner = await screen.findByRole("banner");
    const nav = within(banner).getByRole("navigation", { name: "Điều hướng chính" });
    expect(within(nav).getByRole("link", { name: "Kiến thức" })).toHaveAttribute("aria-current", "page");
  });
});
