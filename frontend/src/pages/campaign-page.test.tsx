import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import errorInternal from "@examples/error_internal_error.json";
import errorNotFound from "@examples/error_not_found.json";
import detailExample from "@examples/outbreak_campaign_detail.json";
import { http, HttpResponse } from "msw";

import { COUNT_HIDDEN_TEXT } from "@/components/outbreaks/labels";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

const DETAIL = "*/api/outbreaks/campaigns/:campaignId";

/** Ví dụ contract (ngày cố định) cộng phần ghi đè của từng test. */
function mockDetail(patch: Record<string, unknown> = {}) {
  server.use(http.get(DETAIL, () => HttpResponse.json({ ...detailExample, ...patch })));
}

async function openCampaign(path = "/o-dich/cv-don-hang-nhanh") {
  const user = userEvent.setup();
  const view = renderRoute(path);
  await screen.findByRole("heading", { level: 1, name: /Lừa cộng tác viên đẩy đơn hàng/ });
  return { user, ...view };
}

const section = (name: string) => {
  const heading = screen.getByRole("heading", { level: 2, name });
  return heading.closest("div")!;
};

describe("Chi tiết chiến dịch", () => {
  it("có liên kết Xem trên bản đồ tới /o-dich/ban-do?campaign=<id>", async () => {
    mockDetail();
    await openCampaign();
    expect(screen.getByRole("link", { name: "Xem trên bản đồ" })).toHaveAttribute(
      "href",
      `/o-dich/ban-do?campaign=${detailExample.id}`,
    );
  });
  it("hiển thị tiêu đề, badge dữ liệu mẫu, kịch bản, khoảng thời gian, tóm tắt, nhóm đối tượng và period_note nguyên văn", async () => {
    mockDetail();
    await openCampaign();
    expect(screen.getByText("Dữ liệu mẫu")).toBeInTheDocument();
    expect(screen.getByText("Tuyển dụng giả mạo")).toBeInTheDocument();
    expect(screen.getByText("Thời gian ghi nhận").nextElementSibling).toHaveTextContent("10/11/2026 đến 27/11/2026");
    expect(screen.getByText(detailExample.summary)).toBeInTheDocument();
    expect(screen.getByText("Người tìm việc")).toBeInTheDocument();
    expect(screen.getByText("Học sinh, sinh viên")).toBeInTheDocument();
    expect(screen.getByText(detailExample.period_note)).toBeInTheDocument();
  });

  it("count_hidden=false: nêu số lượt báo cáo kèm khoảng thời gian", async () => {
    mockDetail();
    await openCampaign();
    expect(
      screen.getByText("Hệ thống ghi nhận 42 lượt báo cáo từ 10/11/2026 đến 27/11/2026"),
    ).toBeInTheDocument();
    expect(screen.queryByText(COUNT_HIDDEN_TEXT)).not.toBeInTheDocument();
  });

  it("count_hidden=true: chỉ hiển thị thông báo chưa đủ dữ liệu, không có số", async () => {
    mockDetail({ count_hidden: true, report_count: null });
    await openCampaign();
    expect(screen.getByText(COUNT_HIDDEN_TEXT)).toBeInTheDocument();
    expect(screen.queryByText(/Hệ thống ghi nhận \d+/)).not.toBeInTheDocument();
    expect(screen.queryByText("0")).not.toBeInTheDocument();
  });

  it("is_sample=false thì không có badge Dữ liệu mẫu", async () => {
    mockDetail({ is_sample: false, period_note: null });
    await openCampaign();
    expect(screen.queryByText("Dữ liệu mẫu")).not.toBeInTheDocument();
  });

  it("timeline sắp theo thời gian tăng dần, mỗi mốc có ngày và nội dung", async () => {
    mockDetail({
      timeline: [
        { date: "2026-11-20", event: "Mốc thứ ba" },
        { date: "2026-11-10", event: "Mốc thứ nhất" },
        { date: "2026-11-15", event: "Mốc thứ hai" },
      ],
    });
    await openCampaign();
    const list = screen.getByRole("list", { name: "Các mốc theo thời gian" });
    const items = within(list).getAllByRole("listitem");
    expect(items.map((item) => item.textContent)).toEqual([
      "10/11/2026Mốc thứ nhất",
      "15/11/2026Mốc thứ hai",
      "20/11/2026Mốc thứ ba",
    ]);
    expect(list.tagName).toBe("OL");
  });

  it("hiển thị thủ thuật tâm lý, dấu hiệu nhận diện và đoạn mẫu đã che dạng trích dẫn", async () => {
    mockDetail();
    await openCampaign();
    for (const text of [...detailExample.psychological_tactics, ...detailExample.indicators]) {
      expect(screen.getByText(text)).toBeInTheDocument();
    }
    expect(screen.getByRole("heading", { name: "Thủ thuật tâm lý" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Dấu hiệu nhận diện" })).toBeInTheDocument();
    const quote = screen.getByText(detailExample.sample_snippets_masked[0]!);
    expect(quote.tagName).toBe("BLOCKQUOTE");
    expect(screen.getByText("Đoạn mẫu đã được che thông tin cá nhân trước khi hiển thị.")).toBeInTheDocument();
  });

  it("thực thể liên quan là chữ thuần, không có liên kết ra ngoài, chỉ có liên kết nội bộ Tra cứu", async () => {
    mockDetail({
      related_entities: [
        { type: "bank_account", normalized_value: "9999123456780" },
        { type: "domain", normalized_value: "congtac-nhanh.example" },
        { type: "phone", normalized_value: "0900000001" },
        { type: "url", normalized_value: "https://evil.example/login?a=1&b=2" },
        { type: "email", normalized_value: "khong-anh-xa@example.test" },
      ],
    });
    await openCampaign();
    const entities = section("Thực thể liên quan");

    // Toàn trang không có liên kết tuyệt đối hoặc ngoài origin, và không có liên kết mở tab mới.
    const hrefs = Array.from(document.querySelectorAll("a")).map((link) => link.getAttribute("href") ?? "");
    expect(hrefs.filter((href) => /^(https?:)?\/\//i.test(href))).toEqual([]);
    expect(document.querySelectorAll('a[target="_blank"]')).toHaveLength(0);

    const links = within(entities).getAllByRole("link");
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "/tra-cuu?type=bank_account&value=9999123456780",
      "/tra-cuu?type=url&value=congtac-nhanh.example",
      "/tra-cuu?type=phone&value=0900000001",
      "/tra-cuu?type=url&value=https%3A%2F%2Fevil.example%2Flogin%3Fa%3D1%26b%3D2",
    ]);

    // Giá trị hiển thị là chữ, không nằm trong thẻ <a>.
    for (const value of ["9999123456780", "congtac-nhanh.example", "https://evil.example/login?a=1&b=2"]) {
      expect(within(entities).getByText(value).closest("a")).toBeNull();
    }
    // Loại không ánh xạ được: chỉ có chữ, không có liên kết.
    const unmapped = within(entities).getByText("khong-anh-xa@example.test");
    expect(unmapped.closest("a")).toBeNull();
    expect(unmapped.closest("li")!.querySelector("a")).toBeNull();
  });

  it("bấm Tra cứu của thực thể chuyển sang trang Tra cứu với đúng type và value", async () => {
    mockDetail();
    const { user, router } = await openCampaign();
    await user.click(screen.getByRole("link", { name: /Tra cứu tên miền congtac-nhanh\.example/ }));
    expect(router.state.location.pathname).toBe("/tra-cuu");
    expect(router.state.location.search).toBe("?type=url&value=congtac-nhanh.example");
    expect(await screen.findByRole("heading", { level: 1, name: "Tra cứu Blocklist" })).toBeInTheDocument();
  });

  it("biến thể là danh sách chữ, không có liên kết", async () => {
    mockDetail({ variants: ["Biến thể một", "Biến thể hai"] });
    await openCampaign();
    const variants = section("Biến thể liên quan");
    expect(within(variants).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
      "Biến thể một",
      "Biến thể hai",
    ]);
    expect(within(variants).queryByRole("link")).not.toBeInTheDocument();
  });

  it("phần nào rỗng thì ẩn, không bịa nội dung", async () => {
    mockDetail({
      variants: [],
      sample_snippets_masked: [],
      related_entities: [],
      psychological_tactics: [],
      indicators: [],
      timeline: [],
      audience_groups: [],
      period_note: null,
    });
    await openCampaign();
    for (const name of [
      "Biến thể liên quan",
      "Đoạn mẫu",
      "Thực thể liên quan",
      "Thủ thuật tâm lý",
      "Dấu hiệu nhận diện",
      "Diễn biến theo thời gian",
    ]) {
      expect(screen.queryByRole("heading", { name })).not.toBeInTheDocument();
    }
    expect(screen.getByText(detailExample.summary)).toBeInTheDocument();
  });

  it("có nút Kiểm tra nội dung của bạn dẫn tới /phan-tich và ghi chú 'hệ thống ghi nhận'", async () => {
    mockDetail();
    await openCampaign();
    expect(screen.getByRole("link", { name: "Kiểm tra nội dung của bạn" })).toHaveAttribute("href", "/phan-tich");
    expect(screen.getByText(/chỉ gồm các lượt báo cáo hệ thống ghi nhận/)).toBeInTheDocument();
  });

  it("chỉ có liên kết Xem trên bản đồ (T-13F), không có Kiến thức, Trợ lý hay nút Đóng góp", async () => {
    mockDetail();
    await openCampaign();
    const main = screen.getByRole("main");
    expect(within(main).queryByRole("link", { name: /kiến thức/i })).not.toBeInTheDocument();
    expect(within(main).getAllByRole("link", { name: /bản đồ/i })).toHaveLength(1);
    expect(within(main).queryByRole("button", { name: /đóng góp|trợ lý|hỏi/i })).not.toBeInTheDocument();
  });

  it("nút Quay lại về /o-dich khi mở trực tiếp", async () => {
    mockDetail();
    await openCampaign();
    expect(screen.getByRole("link", { name: /Quay lại danh sách Ổ dịch/ })).toHaveAttribute("href", "/o-dich");
  });

  it("dữ liệu mẫu mặc định của MSW mở được chi tiết theo id trong danh sách", async () => {
    renderRoute("/o-dich/gia-mao-ngan-hang");
    expect(await screen.findByRole("heading", { level: 1, name: /Mạo danh ngân hàng/ })).toBeInTheDocument();
    expect(screen.getByText(COUNT_HIDDEN_TEXT)).toBeInTheDocument();
  });

  it("đang tải thì hiển thị trạng thái loading", () => {
    renderRoute("/o-dich/cv-don-hang-nhanh");
    expect(screen.getByRole("status")).toHaveTextContent("Đang tải chiến dịch…");
  });

  it("404 hiển thị 'Không tìm thấy chiến dịch' và nút về danh sách", async () => {
    server.use(http.get(DETAIL, () => HttpResponse.json(errorNotFound, { status: 404 })));
    renderRoute("/o-dich/khong-ton-tai");
    expect(await screen.findByRole("heading", { name: "Không tìm thấy chiến dịch" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Về danh sách Ổ dịch" })).toHaveAttribute("href", "/o-dich");
    expect(screen.queryByRole("button", { name: "Thử lại" })).not.toBeInTheDocument();
  });

  it("id lạ trên handler mặc định cũng là 404", async () => {
    renderRoute("/o-dich/id-la");
    expect(await screen.findByRole("heading", { name: "Không tìm thấy chiến dịch" })).toBeInTheDocument();
  });

  it("lỗi 500 có nút Thử lại và tải lại được", async () => {
    let calls = 0;
    server.use(
      http.get(DETAIL, () => {
        calls += 1;
        return calls === 1 ? HttpResponse.json(errorInternal, { status: 500 }) : HttpResponse.json(detailExample);
      }),
    );
    const user = userEvent.setup();
    renderRoute("/o-dich/cv-don-hang-nhanh");
    expect(await screen.findByRole("heading", { name: "Không tải được chiến dịch" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Thử lại" }));
    expect(await screen.findByRole("heading", { level: 1, name: /Lừa cộng tác viên/ })).toBeInTheDocument();
    expect(calls).toBe(2);
  });
});
