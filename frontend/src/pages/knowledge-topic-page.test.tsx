import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import errorInternal from "@examples/error_internal_error.json";
import errorNotFound from "@examples/error_not_found.json";
import errorValidation from "@examples/error_validation_error.json";
import topicExample from "@examples/knowledge_topic.json";
import { delay, http, HttpResponse } from "msw";

import { KNOWLEDGE_SAMPLE_NOTE, KNOWLEDGE_TOPIC_NOTE } from "@/components/knowledge/notes";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

const TOPIC = "*/api/knowledge/topics/:slug";

const BODY = [
  "## Dấu hiệu nhận biết",
  "",
  "- Yêu cầu **chuyển tiền** trước.",
  "- Hứa thu nhập cao bất thường.",
  "",
  "### Chi tiết thêm",
  "",
  "Xem [Tra cứu](/tra-cuu) và [Phân tích](/phan-tich), đọc [trang ngoài](https://example.org/huong-dan).",
  "",
  "## Cách xác minh",
  "",
  "1. Bước một.",
  "2. Bước hai.",
  "",
  "> Tin nhắn mẫu giả lập.",
].join("\n");

function mockTopic(patch: Record<string, unknown> = {}) {
  server.use(http.get(TOPIC, () => HttpResponse.json({ ...topicExample, body_markdown: BODY, ...patch })));
}

async function openTopic(path = `/kien-thuc/${topicExample.slug}`) {
  const view = renderRoute(path);
  await screen.findByRole("heading", { level: 1, name: topicExample.title });
  return view;
}

describe("Chi tiết bài kiến thức", () => {
  // Trang bài tải lười (lazy). Nạp trước để lần đầu biên dịch react-markdown không làm quá hạn findBy.
  beforeAll(async () => {
    await import("./knowledge-topic-page");
  });

  it("hiển thị tiêu đề, tóm tắt, nhãn kịch bản và badge Dữ liệu mẫu", async () => {
    mockTopic();
    await openTopic();
    expect(screen.getByText(topicExample.summary)).toBeInTheDocument();
    expect(screen.getByText("Tuyển dụng giả mạo")).toBeInTheDocument();
    expect(screen.getByText("Dữ liệu mẫu")).toBeInTheDocument();
  });

  it("is_sample=false thì không có badge và không có ghi chú giả lập", async () => {
    mockTopic({ is_sample: false });
    await openTopic();
    expect(screen.queryByText("Dữ liệu mẫu")).not.toBeInTheDocument();
    expect(screen.queryByText(KNOWLEDGE_SAMPLE_NOTE)).not.toBeInTheDocument();
    expect(screen.getByText(KNOWLEDGE_TOPIC_NOTE)).toBeInTheDocument();
  });

  it("ghi chú giới hạn: nội dung tham khảo, không thay thế xác minh", async () => {
    mockTopic();
    await openTopic();
    expect(screen.getByText(KNOWLEDGE_TOPIC_NOTE)).toBeInTheDocument();
    expect(KNOWLEDGE_TOPIC_NOTE).toMatch(/không thay thế/);
    expect(screen.getByText(KNOWLEDGE_SAMPLE_NOTE)).toBeInTheDocument();
  });

  it("chỉ có một h1, thân bài dùng h2 và h3 có id theo mục lục", async () => {
    mockTopic();
    await openTopic();
    expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
    const article = screen.getByRole("article");
    expect(within(article).getByRole("heading", { level: 2, name: "Dấu hiệu nhận biết" })).toHaveAttribute(
      "id",
      "muc-dau-hieu-nhan-biet",
    );
    expect(within(article).getByRole("heading", { level: 3, name: "Chi tiết thêm" })).toHaveAttribute(
      "id",
      "muc-chi-tiet-them",
    );
    expect(within(article).getByRole("heading", { level: 2, name: "Cách xác minh" })).toHaveAttribute(
      "id",
      "muc-cach-xac-minh",
    );
  });

  it("tiêu đề cấp 1 trong thân bài bị hạ xuống h2 để không có hai h1", async () => {
    mockTopic({ body_markdown: "# Tiêu đề trong bài\n\nNội dung.\n\n## Mục hai\n\nNội dung." });
    await openTopic();
    expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
    expect(screen.getByRole("heading", { level: 2, name: "Tiêu đề trong bài" })).toBeInTheDocument();
  });

  it("render danh sách, đậm, danh sách có số và trích dẫn", async () => {
    mockTopic();
    await openTopic();
    const article = screen.getByRole("article");
    const lists = within(article).getAllByRole("list");
    expect(lists.map((list) => list.tagName)).toEqual(["UL", "OL"]);
    expect(within(lists[0]!).getAllByRole("listitem")).toHaveLength(2);
    expect(within(article).getByText("chuyển tiền").tagName).toBe("STRONG");
    expect(within(article).getByText("Tin nhắn mẫu giả lập.").closest("blockquote")).not.toBeNull();
  });

  it("mục lục là nav có aria-label, mỗi mục trỏ tới id của tiêu đề", async () => {
    mockTopic();
    await openTopic();
    const nav = screen.getByRole("navigation", { name: "Mục lục bài viết" });
    const links = within(nav).getAllByRole("link");
    expect(links.map((link) => [link.textContent, link.getAttribute("href")])).toEqual([
      ["Dấu hiệu nhận biết", "#muc-dau-hieu-nhan-biet"],
      ["Chi tiết thêm", "#muc-chi-tiet-them"],
      ["Cách xác minh", "#muc-cach-xac-minh"],
    ]);
    for (const link of links) {
      const id = link.getAttribute("href")!.slice(1);
      expect(document.getElementById(id)).not.toBeNull();
    }
  });

  it("bấm mục lục cuộn tới tiêu đề và chuyển focus tới đó", async () => {
    const user = userEvent.setup();
    const scrollIntoView = vi.fn();
    Element.prototype.scrollIntoView = scrollIntoView;
    mockTopic();
    await openTopic();
    const nav = screen.getByRole("navigation", { name: "Mục lục bài viết" });
    await user.click(within(nav).getByRole("link", { name: "Cách xác minh" }));
    expect(scrollIntoView).toHaveBeenCalled();
    expect(document.activeElement).toBe(document.getElementById("muc-cach-xac-minh"));
  });

  it("bài chỉ có một mục thì không hiện mục lục", async () => {
    mockTopic({ body_markdown: "## Duy nhất\n\nNội dung." });
    await openTopic();
    expect(screen.queryByRole("navigation", { name: "Mục lục bài viết" })).not.toBeInTheDocument();
  });

  it("liên kết nội bộ dùng Link của router, bấm không tải lại trang", async () => {
    const user = userEvent.setup();
    mockTopic();
    const { router } = await openTopic();
    const link = within(screen.getByRole("article")).getByRole("link", { name: "Tra cứu" });
    expect(link).toHaveAttribute("href", "/tra-cuu");
    expect(link).not.toHaveAttribute("target");
    await user.click(link);
    expect(router.state.location.pathname).toBe("/tra-cuu");
    expect(await screen.findByRole("heading", { level: 1, name: "Tra cứu Blocklist" })).toBeInTheDocument();
  });

  it("liên kết ngoài mở tab mới với rel noopener noreferrer", async () => {
    mockTopic();
    await openTopic();
    const link = within(screen.getByRole("article")).getByRole("link", { name: /trang ngoài/ });
    expect(link).toHaveAttribute("href", "https://example.org/huong-dan");
    expect(link).toHaveAttribute("target", "_blank");
    expect(link.getAttribute("rel")!.split(" ").sort()).toEqual(["noopener", "noreferrer"]);
    expect(link).toHaveTextContent("mở trong tab mới");
  });

  it("chặn javascript:, data:, vbscript:, mailto: và //host: chỉ còn chữ, không có thẻ a", async () => {
    mockTopic({
      body_markdown: [
        "## Liên kết",
        "",
        "[bẫy một](javascript:alert(1)) [bẫy hai](data:text/html,x) [bẫy ba](vbscript:x)",
        "",
        "[bẫy bốn](mailto:a@example.org) [bẫy năm](//evil.example/x) [bẫy sáu](JaVaScRiPt:alert(1))",
        "",
        "## Mục khác",
      ].join("\n"),
    });
    await openTopic();
    const article = screen.getByRole("article");
    expect(within(article).queryAllByRole("link")).toHaveLength(0);
    for (const label of ["bẫy một", "bẫy hai", "bẫy ba", "bẫy bốn", "bẫy năm", "bẫy sáu"]) {
      expect(within(article).getByText(label).closest("a")).toBeNull();
    }
    expect(article.innerHTML).not.toMatch(/javascript:|vbscript:/i);
  });

  it("HTML thô hiện như chữ, không thực thi và không tạo phần tử", async () => {
    const win = window as unknown as { __pwned?: boolean };
    delete win.__pwned;
    mockTopic({
      body_markdown: [
        "## HTML thô",
        "",
        "<script>window.__pwned = true</script>",
        "",
        'Đoạn có <img src="x" onerror="window.__pwned = true"> và <b>đậm</b> thô.',
        "",
        '<a href="javascript:alert(1)">bấm vào</a>',
        "",
        "## Mục hai",
      ].join("\n"),
    });
    await openTopic();
    const article = screen.getByRole("article");
    expect(article.querySelector("script, img, b, a")).toBeNull();
    expect(article.textContent).toContain("<script>window.__pwned = true</script>");
    expect(article.textContent).toContain("<b>đậm</b>");
    expect(win.__pwned).toBeUndefined();
  });

  it("ảnh trong Markdown không được tải, chỉ giữ chữ thay thế", async () => {
    mockTopic({
      body_markdown: "## Ảnh\n\n![Chữ thay thế](https://tracker.example/pixel.png)\n\n## Mục hai",
    });
    await openTopic();
    const article = screen.getByRole("article");
    expect(article.querySelector("img")).toBeNull();
    expect(within(article).getByText("Chữ thay thế")).toBeInTheDocument();
  });

  it("nút Quay lại về danh sách kiến thức", async () => {
    mockTopic();
    await openTopic();
    expect(screen.getByRole("link", { name: /Quay lại Thư viện kiến thức/ })).toHaveAttribute("href", "/kien-thuc");
  });

  it("mở bài theo slug của handler MSW mặc định", async () => {
    renderRoute("/kien-thuc/nhan-dien-viec-lam-gia");
    expect(await screen.findByRole("heading", { level: 1, name: topicExample.title })).toBeInTheDocument();
    expect(await screen.findByRole("heading", { level: 2, name: "Dấu hiệu nhận biết" })).toBeInTheDocument();
  });

  it("mở đường dẫn có hash thì cuộn tới mục đó", async () => {
    const scrollIntoView = vi.fn();
    Element.prototype.scrollIntoView = scrollIntoView;
    mockTopic();
    renderRoute(`/kien-thuc/${topicExample.slug}#muc-cach-xac-minh`);
    await screen.findByRole("heading", { level: 1, name: topicExample.title });
    await waitFor(() => expect(scrollIntoView).toHaveBeenCalled());
  });

  it("đang tải thì hiển thị trạng thái loading", async () => {
    server.use(
      http.get(TOPIC, async () => {
        await delay("infinite");
        return HttpResponse.json(topicExample);
      }),
    );
    renderRoute(`/kien-thuc/${topicExample.slug}`);
    expect(await screen.findByText("Đang tải bài viết…")).toBeInTheDocument();
    expect(screen.getAllByRole("status").length).toBeGreaterThan(0);
  });

  it("404 hiển thị 'Không tìm thấy bài viết' và nút về thư viện", async () => {
    server.use(http.get(TOPIC, () => HttpResponse.json(errorNotFound, { status: 404 })));
    renderRoute("/kien-thuc/khong-ton-tai");
    expect(await screen.findByRole("heading", { name: "Không tìm thấy bài viết" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Về Thư viện kiến thức" })).toHaveAttribute("href", "/kien-thuc");
    expect(screen.queryByRole("button", { name: "Thử lại" })).not.toBeInTheDocument();
    expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
  });

  it("422 (slug sai định dạng) cũng hiển thị không tìm thấy", async () => {
    server.use(http.get(TOPIC, () => HttpResponse.json(errorValidation, { status: 422 })));
    renderRoute("/kien-thuc/SAI_DINH_DANG");
    expect(await screen.findByRole("heading", { name: "Không tìm thấy bài viết" })).toBeInTheDocument();
  });

  it("slug lạ trên handler mặc định là 404", async () => {
    renderRoute("/kien-thuc/slug-la");
    expect(await screen.findByRole("heading", { name: "Không tìm thấy bài viết" })).toBeInTheDocument();
  });

  it("lỗi 500 có nút Thử lại và tải lại được", async () => {
    let calls = 0;
    server.use(
      http.get(TOPIC, () => {
        calls += 1;
        return calls === 1
          ? HttpResponse.json(errorInternal, { status: 500 })
          : HttpResponse.json({ ...topicExample, body_markdown: BODY });
      }),
    );
    const user = userEvent.setup();
    renderRoute(`/kien-thuc/${topicExample.slug}`);
    expect(await screen.findByRole("heading", { name: "Không tải được bài viết" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Thử lại" }));
    expect(await screen.findByRole("heading", { level: 1, name: topicExample.title })).toBeInTheDocument();
    expect(calls).toBe(2);
  });
});
