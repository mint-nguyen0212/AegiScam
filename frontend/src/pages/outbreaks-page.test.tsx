import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import errorInternal from "@examples/error_internal_error.json";
import outbreakList from "@examples/outbreak_list.json";
import { http, HttpResponse } from "msw";

import { COUNT_HIDDEN_TEXT } from "@/components/outbreaks/labels";
import { PAGE_SIZE } from "@/components/outbreaks/filters";
import { outbreakSamples } from "@/mocks/outbreak-handlers";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

const LIST = "*/api/outbreaks";

type Item = (typeof outbreakList.items)[number];

/** Ghi lại các lần gọi danh sách. Không trả gì nên MSW chuyển tiếp sang handler mặc định. */
function recordRequests() {
  const urls: URL[] = [];
  server.use(
    http.get(LIST, ({ request }) => {
      urls.push(new URL(request.url));
    }),
  );
  return urls;
}

function mockPage(items: Partial<Item>[], total = items.length) {
  server.use(
    http.get(LIST, () =>
      HttpResponse.json({
        items: items.map((item) => ({ ...outbreakList.items[0], ...item })),
        total,
        page: 1,
        page_size: PAGE_SIZE,
      }),
    ),
  );
}

async function openList(path = "/o-dich") {
  const user = userEvent.setup();
  const view = renderRoute(path);
  await screen.findByRole("heading", { level: 1, name: "Ổ dịch lừa đảo" });
  return { user, ...view };
}

const cards = () => screen.queryAllByTestId("outbreak-card");
const lastUrl = (urls: URL[]) => {
  const url = urls.at(-1);
  if (!url) throw new Error("chưa có yêu cầu nào");
  return url;
};

describe("Ổ dịch: danh sách", () => {
  it("mặc định gọi 30 ngày, trang 1, không lọc kịch bản hay nhóm, và hiển thị ghi chú số liệu", async () => {
    const urls = recordRequests();
    await openList();
    expect(await screen.findAllByTestId("outbreak-card")).toHaveLength(PAGE_SIZE);
    const params = lastUrl(urls).searchParams;
    expect(params.get("period")).toBe("30d");
    expect(params.get("page")).toBe("1");
    expect(params.get("page_size")).toBe(String(PAGE_SIZE));
    expect(params.has("scenario")).toBe(false);
    expect(params.has("group")).toBe(false);
    expect(screen.getByText(/không phải toàn bộ vụ lừa đảo ngoài thực tế/)).toBeInTheDocument();
    expect(screen.getByLabelText("Khoảng thời gian")).toHaveValue("30d");
    expect(screen.getByLabelText("Kịch bản lừa đảo")).toHaveValue("");
    expect(screen.getByLabelText("Nhóm đối tượng")).toHaveValue("");
  });

  it("có đủ bốn lựa chọn thời gian và 'Tất cả' cho kịch bản và nhóm đối tượng, nhãn tiếng Việt", async () => {
    await openList();
    const options = (label: string) =>
      within(screen.getByLabelText(label))
        .getAllByRole("option")
        .map((option) => (option as HTMLOptionElement).value);
    expect(options("Khoảng thời gian")).toEqual(["7d", "30d", "90d", "all"]);
    expect(options("Kịch bản lừa đảo")).toEqual([
      "",
      "fake_recruitment",
      "bank_or_authority_impersonation",
      "investment_scam",
      "loan_scam",
      "advance_fee",
      "phishing_link",
      "other_scam",
    ]);
    expect(options("Nhóm đối tượng")).toEqual(["", "student", "office_worker", "elderly", "jobseeker", "small_business", "other"]);
    expect(screen.getByRole("option", { name: "Tất cả kịch bản" })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "Tất cả nhóm đối tượng" })).toBeInTheDocument();
  });

  it("đổi khoảng thời gian gọi đúng tham số và ghi lên URL", async () => {
    const urls = recordRequests();
    const { user, router } = await openList();
    await user.selectOptions(screen.getByLabelText("Khoảng thời gian"), "7d");
    await waitFor(() => expect(lastUrl(urls).searchParams.get("period")).toBe("7d"));
    expect(router.state.location.search).toBe("?period=7d");
    await waitFor(() => expect(cards()).toHaveLength(3));
  });

  it("lọc theo kịch bản chỉ trả thẻ đúng kịch bản", async () => {
    const urls = recordRequests();
    const { user, router } = await openList();
    await user.selectOptions(screen.getByLabelText("Kịch bản lừa đảo"), "loan_scam");
    await waitFor(() => expect(lastUrl(urls).searchParams.get("scenario")).toBe("loan_scam"));
    expect(router.state.location.search).toBe("?scenario=loan_scam");
    await waitFor(() => expect(cards().length).toBeGreaterThan(0));
    for (const card of cards()) expect(within(card).getByText("Lừa đảo cho vay")).toBeInTheDocument();
  });

  it("lọc theo nhóm đối tượng gọi tham số group", async () => {
    const urls = recordRequests();
    const { user, router } = await openList();
    await user.selectOptions(screen.getByLabelText("Nhóm đối tượng"), "elderly");
    await waitFor(() => expect(lastUrl(urls).searchParams.get("group")).toBe("elderly"));
    expect(router.state.location.search).toBe("?group=elderly");
    await waitFor(() => expect(cards().length).toBeGreaterThan(0));
    for (const card of cards()) expect(card).toHaveTextContent(/Nhóm đối tượng:.*Người lớn tuổi/);
  });

  it("đọc bộ lọc từ URL và hiển thị đúng trong các ô chọn", async () => {
    const urls = recordRequests();
    await openList("/o-dich?period=90d&scenario=phishing_link&group=student");
    await waitFor(() => expect(urls.length).toBeGreaterThan(0));
    const params = lastUrl(urls).searchParams;
    expect([params.get("period"), params.get("scenario"), params.get("group")]).toEqual([
      "90d",
      "phishing_link",
      "student",
    ]);
    expect(screen.getByLabelText("Khoảng thời gian")).toHaveValue("90d");
    expect(screen.getByLabelText("Kịch bản lừa đảo")).toHaveValue("phishing_link");
    expect(screen.getByLabelText("Nhóm đối tượng")).toHaveValue("student");
  });

  it("đổi bộ lọc thì về trang 1", async () => {
    const urls = recordRequests();
    const { user, router } = await openList("/o-dich?period=all&page=3");
    await screen.findByText("Trang 3/4");
    await user.selectOptions(screen.getByLabelText("Kịch bản lừa đảo"), "fake_recruitment");
    await waitFor(() => expect(lastUrl(urls).searchParams.get("scenario")).toBe("fake_recruitment"));
    expect(lastUrl(urls).searchParams.get("page")).toBe("1");
    expect(router.state.location.search).toBe("?period=all&scenario=fake_recruitment");
  });

  it("URL có tham số sai thì bỏ qua và dùng mặc định, không báo lỗi", async () => {
    const urls = recordRequests();
    await openList("/o-dich?period=1y&scenario=khong-co&group=alien&page=-3&x=<script>");
    expect(await screen.findAllByTestId("outbreak-card")).toHaveLength(PAGE_SIZE);
    const params = lastUrl(urls).searchParams;
    expect(params.get("period")).toBe("30d");
    expect(params.get("page")).toBe("1");
    expect(params.has("scenario")).toBe(false);
    expect(params.has("group")).toBe(false);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Khoảng thời gian")).toHaveValue("30d");
  });

  it("phân trang: Trang x/y, Trước vô hiệu ở trang đầu, Sau vô hiệu ở trang cuối", async () => {
    const urls = recordRequests();
    const { user, router } = await openList("/o-dich?period=all");
    expect(await screen.findByText("Trang 1/4")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Trước/ })).toBeDisabled();
    expect(cards()).toHaveLength(PAGE_SIZE);

    await user.click(screen.getByRole("button", { name: /Sau/ }));
    expect(await screen.findByText("Trang 2/4")).toBeInTheDocument();
    expect(lastUrl(urls).searchParams.get("page")).toBe("2");
    expect(router.state.location.search).toBe("?period=all&page=2");
    expect(screen.getByRole("button", { name: /Trước/ })).toBeEnabled();

    await user.click(screen.getByRole("button", { name: /Sau/ }));
    await user.click(await screen.findByRole("button", { name: /Sau/ }));
    expect(await screen.findByText("Trang 4/4")).toBeInTheDocument();
    expect(cards()).toHaveLength(outbreakSamples.length - 3 * PAGE_SIZE);
    expect(screen.getByRole("button", { name: /Sau/ })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: /Trước/ }));
    expect(await screen.findByText("Trang 3/4")).toBeInTheDocument();
  });

  it("trang hiện tại có aria-current và vùng danh sách báo thay đổi bằng aria-live", async () => {
    const { container } = await openList("/o-dich?period=all");
    expect(await screen.findByText("Trang 1/4")).toHaveAttribute("aria-current", "page");
    expect(container.querySelector('[aria-live="polite"]')).not.toBeNull();
  });

  it("chỉ có một trang thì không hiển thị phân trang", async () => {
    mockPage([{ id: "a", title: "Chiến dịch A" }]);
    await openList();
    await screen.findAllByTestId("outbreak-card");
    expect(screen.queryByRole("navigation", { name: /Phân trang/ })).not.toBeInTheDocument();
  });

  it("trang vượt quá số trang hiện có thì báo và có nút về trang 1", async () => {
    const { user, router } = await openList("/o-dich?period=all&page=9");
    expect(await screen.findByRole("heading", { name: "Trang này không có dữ liệu" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Về trang 1" }));
    expect(await screen.findByText("Trang 1/4")).toBeInTheDocument();
    expect(router.state.location.search).toBe("?period=all");
  });
});

describe("Ổ dịch: thẻ chiến dịch", () => {
  it("count_hidden=false: nêu số lượt báo cáo kèm khoảng thời gian của bộ lọc", async () => {
    mockPage([{ id: "cv-a", report_count: 42, count_hidden: false }]);
    const { user } = await openList();
    const card = (await screen.findAllByTestId("outbreak-card"))[0]!;
    expect(
      within(card).getByText(/^Hệ thống ghi nhận 42 lượt báo cáo từ \d{2}\/\d{2}\/\d{4} đến \d{2}\/\d{2}\/\d{4}$/),
    ).toBeInTheDocument();
    expect(within(card).queryByText(COUNT_HIDDEN_TEXT)).not.toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText("Khoảng thời gian"), "all");
    // Số lượng là tổng lượt báo cáo của chiến dịch, nên câu không đổi theo bộ lọc thời gian.
    expect(
      await screen.findByText(/^Hệ thống ghi nhận 42 lượt báo cáo từ \d{2}\/\d{2}\/\d{4} đến \d{2}\/\d{2}\/\d{4}$/),
    ).toBeInTheDocument();
  });

  it("count_hidden=true: chỉ hiển thị 'Chưa đủ dữ liệu để công bố số lượng', không có số", async () => {
    mockPage([{ id: "cv-b", title: "Chiến dịch ẩn số", report_count: null, count_hidden: true }]);
    await openList();
    const card = (await screen.findAllByTestId("outbreak-card"))[0]!;
    expect(within(card).getByText("Chưa đủ dữ liệu để công bố số lượng")).toBeInTheDocument();
    expect(card).not.toHaveTextContent(/Hệ thống ghi nhận/);
    expect(card).not.toHaveTextContent(/lượt báo cáo/);
  });

  it("count_hidden=true thì không bao giờ hiển thị số, kể cả khi server gửi nhầm report_count=0 hoặc số khác", async () => {
    mockPage([
      { id: "x1", title: "Ẩn số 1", report_count: 0, count_hidden: true },
      { id: "x2", title: "Ẩn số 2", report_count: 3, count_hidden: true },
    ]);
    await openList();
    const found = await screen.findAllByTestId("outbreak-card");
    expect(found).toHaveLength(2);
    for (const card of found) {
      expect(within(card).getByText(COUNT_HIDDEN_TEXT)).toBeInTheDocument();
      expect(card).not.toHaveTextContent(/Hệ thống ghi nhận/);
    }
  });

  it("trong dữ liệu mẫu có cả thẻ ẩn số lẫn thẻ hiện số", async () => {
    await openList();
    await screen.findAllByTestId("outbreak-card");
    expect(screen.getAllByText(COUNT_HIDDEN_TEXT).length).toBeGreaterThan(0);
    expect(
      screen.getAllByText(/^Hệ thống ghi nhận \d+ lượt báo cáo từ \d{2}\/\d{2}\/\d{4} đến \d{2}\/\d{2}\/\d{4}$/).length,
    ).toBeGreaterThan(0);
  });

  it("is_sample=true có badge 'Dữ liệu mẫu', is_sample=false thì không", async () => {
    mockPage([
      { id: "m1", title: "Mẫu", is_sample: true },
      { id: "m2", title: "Không mẫu", is_sample: false },
    ]);
    await openList();
    const [sample, real] = await screen.findAllByTestId("outbreak-card");
    expect(within(sample!).getByText("Dữ liệu mẫu")).toBeInTheDocument();
    expect(within(real!).queryByText("Dữ liệu mẫu")).not.toBeInTheDocument();
  });

  it("mọi thẻ trong dữ liệu mẫu mặc định đều có badge 'Dữ liệu mẫu'", async () => {
    await openList();
    const found = await screen.findAllByTestId("outbreak-card");
    for (const card of found) expect(within(card).getByText("Dữ liệu mẫu")).toBeInTheDocument();
  });

  it("thẻ có tiêu đề liên kết tới trang chi tiết, kịch bản, nhóm đối tượng và ngày theo giờ Việt Nam", async () => {
    mockPage([
      {
        id: "cv-don-hang-nhanh",
        title: "Lừa cộng tác viên",
        scenario_family: "fake_recruitment",
        audience_groups: ["jobseeker", "student"],
        // 18:30 UTC ngày 09/11 là 01:30 ngày 10/11 theo giờ Việt Nam.
        first_seen: "2026-11-09T18:30:00Z",
        last_seen: "2026-11-27T00:00:00Z",
      },
    ]);
    await openList();
    const card = (await screen.findAllByTestId("outbreak-card"))[0]!;
    expect(within(card).getByRole("link", { name: "Lừa cộng tác viên" })).toHaveAttribute(
      "href",
      "/o-dich/cv-don-hang-nhanh",
    );
    expect(within(card).getByText("Tuyển dụng giả mạo")).toBeInTheDocument();
    expect(card).toHaveTextContent("Nhóm đối tượng: Người tìm việc, Học sinh, sinh viên");
    expect(within(card).getByText("Lần đầu ghi nhận").nextElementSibling).toHaveTextContent("10/11/2026");
    expect(within(card).getByText("Lần gần nhất").nextElementSibling).toHaveTextContent("27/11/2026");
  });

  it("bấm thẻ mở chi tiết, nút Quay lại giữ nguyên bộ lọc đã chọn", async () => {
    const { user, router } = await openList("/o-dich?period=all&scenario=fake_recruitment");
    const card = (await screen.findAllByTestId("outbreak-card"))[0]!;
    await user.click(within(card).getByRole("link"));
    const back = await screen.findByRole("link", { name: /Quay lại danh sách Ổ dịch/ });
    expect(router.state.location.pathname).toMatch(/^\/o-dich\/.+/);
    expect(back).toHaveAttribute("href", "/o-dich?period=all&scenario=fake_recruitment");
    await user.click(back);
    expect(await screen.findByRole("heading", { level: 1, name: "Ổ dịch lừa đảo" })).toBeInTheDocument();
    expect(screen.getByLabelText("Khoảng thời gian")).toHaveValue("all");
    expect(screen.getByLabelText("Kịch bản lừa đảo")).toHaveValue("fake_recruitment");
  });
});

describe("Ổ dịch: trạng thái loading, rỗng, lỗi", () => {
  it("hiển thị khung chờ trong lúc tải", async () => {
    renderRoute("/o-dich");
    expect(screen.getByTestId("outbreak-skeleton")).toBeInTheDocument();
    expect(screen.getByText("Đang tải danh sách Ổ dịch…")).toBeInTheDocument();
    await screen.findAllByTestId("outbreak-card");
    expect(screen.queryByTestId("outbreak-skeleton")).not.toBeInTheDocument();
  });

  it("không có chiến dịch khớp bộ lọc thì báo rỗng và nút Xóa bộ lọc đưa về mặc định", async () => {
    server.use(
      http.get(LIST, ({ request }) => {
        if (new URL(request.url).searchParams.has("scenario")) {
          return HttpResponse.json({ items: [], total: 0, page: 1, page_size: PAGE_SIZE });
        }
      }),
    );
    const urls = recordRequests();
    const { user, router } = await openList("/o-dich?scenario=loan_scam&group=elderly&period=7d");
    const empty = await screen.findByRole("heading", { name: "Không có chiến dịch khớp bộ lọc" });
    expect(cards()).toHaveLength(0);

    expect(empty).toBeInTheDocument();
    // Một nút ở thanh bộ lọc, một nút ở trạng thái rỗng; cả hai đều đưa về mặc định.
    const clearButtons = screen.getAllByRole("button", { name: "Xóa bộ lọc" });
    expect(clearButtons).toHaveLength(2);
    await user.click(clearButtons[1]!);
    await waitFor(() => expect(cards().length).toBeGreaterThan(0));
    expect(router.state.location.search).toBe("");
    const params = lastUrl(urls).searchParams;
    expect([params.get("period"), params.has("scenario"), params.has("group"), params.get("page")]).toEqual([
      "30d",
      false,
      false,
      "1",
    ]);
  });

  it("rỗng khi không có bộ lọc nào thì đề nghị xem toàn bộ thời gian", async () => {
    mockPage([], 0);
    await openList();
    expect(await screen.findByRole("heading", { name: "Không có chiến dịch khớp bộ lọc" })).toBeInTheDocument();
    expect(screen.getByText(/Chưa có chiến dịch nào được công bố trong 30 ngày gần nhất/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Xem toàn bộ thời gian" })).toBeInTheDocument();
  });

  it("lỗi 500 hiển thị thông báo và nút Thử lại tải lại được", async () => {
    let calls = 0;
    server.use(
      http.get(LIST, () => {
        calls += 1;
        if (calls === 1) return HttpResponse.json(errorInternal, { status: 500 });
      }),
    );
    const { user } = await openList();
    expect(await screen.findByRole("heading", { name: "Không tải được danh sách Ổ dịch" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Thử lại" }));
    expect((await screen.findAllByTestId("outbreak-card")).length).toBeGreaterThan(0);
    expect(calls).toBe(2);
  });

  it("lỗi mạng cũng có nút Thử lại", async () => {
    server.use(http.get(LIST, () => HttpResponse.error()));
    await openList();
    expect(await screen.findByRole("button", { name: "Thử lại" })).toBeInTheDocument();
    expect(screen.getByText(/Không kết nối được máy chủ/)).toBeInTheDocument();
  });
});
