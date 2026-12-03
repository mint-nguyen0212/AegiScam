import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import blocklistNoReport from "@examples/blocklist_no_report_found.json";
import blocklistPending from "@examples/blocklist_pending_verification.json";
import blocklistReported from "@examples/blocklist_reported.json";
import errorInternal from "@examples/error_internal_error.json";
import errorInvalidPhone from "@examples/error_invalid_phone.json";
import errorRateLimited from "@examples/error_rate_limited.json";
import { delay, http, HttpResponse } from "msw";
import { INVALID_MESSAGES } from "@/components/lookup/validation";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

const LOOKUP = "*/api/blocklist/lookup";

/** Ghi lại các yêu cầu tra cứu MSW nhận được và trả `body` (hoặc `status`). */
function mockLookup(body: unknown, status = 200) {
  const requests: URL[] = [];
  server.use(
    http.get(LOOKUP, ({ request }) => {
      requests.push(new URL(request.url));
      return HttpResponse.json(body as Record<string, unknown>, { status });
    }),
  );
  return requests;
}

async function openPage(path = "/tra-cuu") {
  const user = userEvent.setup();
  const view = renderRoute(path);
  await screen.findByRole("heading", { level: 1, name: "Tra cứu Blocklist" });
  return { user, ...view };
}

const input = () => screen.getByRole("textbox");
const submit = () => screen.getByRole("button", { name: "Tra cứu" });

describe("Tra cứu: biểu mẫu", () => {
  it("có ba lựa chọn loại dạng nhóm radio, mặc định là đường link, không có lựa chọn tự đoán", async () => {
    await openPage();
    const group = screen.getByRole("group", { name: "Bạn muốn tra cứu gì?" });
    const radios = within(group).getAllByRole("radio");
    expect(radios.map((radio) => (radio as HTMLInputElement).value)).toEqual(["url", "phone", "bank_account"]);
    expect(screen.getByRole("radio", { name: "Đường link" })).toBeChecked();
  });

  it("đổi loại thì đổi nhãn và placeholder của ô nhập", async () => {
    const { user } = await openPage();
    expect(screen.getByRole("textbox", { name: /Đường link hoặc tên miền/ })).toHaveAttribute(
      "placeholder",
      expect.stringContaining("https://"),
    );
    await user.click(screen.getByRole("radio", { name: "Số điện thoại" }));
    expect(screen.getByRole("textbox", { name: "Số điện thoại cần kiểm tra" })).toHaveAttribute(
      "placeholder",
      expect.stringContaining("0912"),
    );
    await user.click(screen.getByRole("radio", { name: "Số tài khoản" }));
    expect(screen.getByRole("textbox", { name: "Số tài khoản ngân hàng cần kiểm tra" })).toHaveAttribute(
      "placeholder",
      expect.stringContaining("6 đến 19"),
    );
  });

  it("nút Tra cứu vô hiệu khi ô nhập rỗng hoặc chỉ có khoảng trắng", async () => {
    const { user } = await openPage();
    expect(submit()).toBeDisabled();
    await user.type(input(), "   ");
    expect(submit()).toBeDisabled();
    await user.type(input(), "ten-mien.vn");
    expect(submit()).toBeEnabled();
  });

  it("có câu giải thích: khớp chính xác, không dùng AI, không tự mở đường link", async () => {
    await openPage();
    expect(screen.getByText(/khớp chính xác/)).toHaveTextContent(/Không dùng AI và không tự mở đường link/);
  });

  it("không có nút Trợ lý hay Đóng góp", async () => {
    await openPage();
    expect(screen.queryByRole("button", { name: /trợ lý|đóng góp/i })).not.toBeInTheDocument();
  });

  it("gửi đúng tham số type và value, Enter cũng gửi được", async () => {
    const requests = mockLookup(blocklistPending);
    const { user } = await openPage();
    await user.click(screen.getByRole("radio", { name: "Số điện thoại" }));
    await user.type(input(), "0999 000 111{Enter}");
    expect(await screen.findByTestId("lookup-result")).toBeInTheDocument();
    expect(requests).toHaveLength(1);
    expect(requests[0]?.searchParams.get("type")).toBe("phone");
    expect(requests[0]?.searchParams.get("value")).toBe("0999 000 111");
  });

  it("bấm nút Tra cứu gửi yêu cầu, đổi loại hoặc sửa giá trị thì xóa kết quả cũ", async () => {
    mockLookup(blocklistReported);
    const { user } = await openPage();
    await user.type(input(), "congtac-nhanh.example");
    await user.click(submit());
    expect(await screen.findByTestId("lookup-result")).toBeInTheDocument();

    await user.type(input(), "x");
    expect(screen.queryByTestId("lookup-result")).not.toBeInTheDocument();

    await user.click(submit());
    expect(await screen.findByTestId("lookup-result")).toBeInTheDocument();
    await user.click(screen.getByRole("radio", { name: "Số điện thoại" }));
    expect(screen.queryByTestId("lookup-result")).not.toBeInTheDocument();
  });

  it("giá trị sai định dạng bị báo ngay ở client bằng tiếng Việt và không gửi yêu cầu", async () => {
    const requests = mockLookup(blocklistPending);
    const { user } = await openPage();
    await user.click(screen.getByRole("radio", { name: "Số điện thoại" }));
    await user.type(input(), "12345{Enter}");
    expect(await screen.findByRole("alert")).toHaveTextContent(INVALID_MESSAGES.phone);
    expect(input()).toHaveAttribute("aria-invalid", "true");
    expect(requests).toHaveLength(0);
  });

  it("vùng kết quả có aria-live polite", async () => {
    await openPage();
    expect(screen.getByLabelText("Kết quả tra cứu")).toHaveAttribute("aria-live", "polite");
  });

  it("trạng thái ban đầu hướng dẫn ngắn kèm ví dụ định dạng, không có dữ liệu", async () => {
    await openPage();
    expect(screen.getByText("Chưa có kết quả")).toBeInTheDocument();
    expect(screen.queryByTestId("lookup-result")).not.toBeInTheDocument();
    expect(screen.queryByText("Dữ liệu mẫu")).not.toBeInTheDocument();
  });
});

describe("Tra cứu: ba trạng thái kết quả", () => {
  it("reported: nêu số lượt báo cáo, khoảng thời gian, Dữ liệu mẫu và khuyến nghị", async () => {
    mockLookup(blocklistReported);
    const { user } = await openPage();
    await user.type(input(), "https://congtac-nhanh.example/abc{Enter}");
    const card = await screen.findByTestId("lookup-result");
    expect(within(card).getByRole("heading", { name: "Đã có báo cáo về mục này" })).toBeInTheDocument();
    expect(within(card).getByText("Đã có báo cáo")).toBeInTheDocument();
    expect(
      within(card).getByText("Hệ thống ghi nhận 14 lượt báo cáo từ 20/11/2026 đến 27/11/2026."),
    ).toBeInTheDocument();
    expect(within(card).getByText("Dữ liệu mẫu")).toBeInTheDocument();
    expect(within(card).getByText(blocklistReported.disclaimer)).toBeInTheDocument();
    for (const item of blocklistReported.recommendations) {
      expect(within(card).getByText(item)).toBeInTheDocument();
    }
    expect(within(card).getByText("Có liên quan tới 1 chiến dịch đã ghi nhận.")).toBeInTheDocument();
    expect(within(card).getByText("Tên miền được tra cứu")).toBeInTheDocument();
  });

  it("pending_verification: hiện Đang chờ xác minh kèm số lượt báo cáo", async () => {
    mockLookup(blocklistPending);
    const { user } = await openPage();
    await user.click(screen.getByRole("radio", { name: "Số điện thoại" }));
    await user.type(input(), "0999000111{Enter}");
    const card = await screen.findByTestId("lookup-result");
    expect(card).toHaveAttribute("data-status", "pending_verification");
    expect(within(card).getByRole("heading", { name: "Đang chờ xác minh" })).toBeInTheDocument();
    expect(within(card).getByText("Hệ thống ghi nhận 3 lượt báo cáo từ 26/11/2026 đến 27/11/2026.")).toBeInTheDocument();
    expect(within(card).queryByText(/liên quan tới/)).not.toBeInTheDocument();
  });

  it("no_report_found: luôn nêu 'không có nghĩa là an toàn', không dùng màu hay biểu tượng an toàn", async () => {
    mockLookup({ ...blocklistNoReport, is_sample: false });
    const { user } = await openPage();
    await user.click(screen.getByRole("radio", { name: "Số tài khoản" }));
    await user.type(input(), "9999123456780{Enter}");
    const card = await screen.findByTestId("lookup-result");
    expect(
      within(card).getByRole("heading", {
        name: "Hiện chưa ghi nhận báo cáo nào. Điều này không có nghĩa là an toàn.",
      }),
    ).toBeInTheDocument();
    expect(within(card).getByText(blocklistNoReport.disclaimer)).toBeInTheDocument();
    expect(within(card).queryByText("Dữ liệu mẫu")).not.toBeInTheDocument();
    // Không có nhãn hay biểu tượng gợi ý an toàn.
    expect(within(card).queryByText(/rủi ro thấp/i)).not.toBeInTheDocument();
    expect(card.querySelector(".lucide-shield-check, .lucide-check, .lucide-circle-check")).toBeNull();
    expect(card.innerHTML).not.toMatch(/risk-low/);
    expect(within(card).getByText("Chưa ghi nhận báo cáo")).toHaveAttribute("data-status", "no_report_found");
  });

  it("is_sample=true thì hiện Dữ liệu mẫu cho cả ba trạng thái", async () => {
    mockLookup(blocklistNoReport);
    const { user } = await openPage();
    await user.type(input(), "ten-mien.vn{Enter}");
    expect(within(await screen.findByTestId("lookup-result")).getByText("Dữ liệu mẫu")).toBeInTheDocument();
  });

  it("đường link hiển thị dạng chữ, không tạo thẻ a và không tự mở", async () => {
    mockLookup(blocklistReported);
    const openSpy = vi.spyOn(window, "open");
    const { user } = await openPage();
    await user.type(input(), "https://congtac-nhanh.example/abc{Enter}");
    const card = await screen.findByTestId("lookup-result");
    const code = within(card).getByText("congtac-nhanh.example");
    expect(code.tagName).toBe("CODE");
    expect(code.closest("a")).toBeNull();
    const hrefs = within(card)
      .queryAllByRole("link")
      .map((link) => link.getAttribute("href"));
    expect(hrefs).toEqual(["/phan-tich"]);
    expect(card.querySelectorAll("a[href^='http']")).toHaveLength(0);
    expect(openSpy).not.toHaveBeenCalled();
    openSpy.mockRestore();
  });

  it("dùng MSW mặc định: giá trị nhập được lặp lại ở kết quả", async () => {
    const { user } = await openPage();
    await user.click(screen.getByRole("radio", { name: "Số điện thoại" }));
    await user.type(input(), "0900 000 999{Enter}");
    const card = await screen.findByTestId("lookup-result");
    expect(card).toHaveAttribute("data-status", "no_report_found");
    expect(within(card).getByText("0900000999")).toBeInTheDocument();
  });
});

describe("Tra cứu: loading và lỗi", () => {
  it("hiển thị đang tra cứu rồi đến kết quả, nút bị vô hiệu trong lúc tra", async () => {
    server.use(
      http.get(LOOKUP, async () => {
        await delay(60);
        return HttpResponse.json(blocklistPending);
      }),
    );
    const { user } = await openPage();
    await user.type(input(), "ten-mien.vn{Enter}");
    expect(await screen.findByText("Đang tra cứu…")).toBeInTheDocument();
    expect(submit()).toBeDisabled();
    expect(await screen.findByTestId("lookup-result")).toBeInTheDocument();
    expect(screen.queryByText("Đang tra cứu…")).not.toBeInTheDocument();
  });

  it("422 invalid_phone từ backend hiển thị thông báo tiếng Việt ngay dưới ô nhập, không có nút Thử lại", async () => {
    mockLookup(errorInvalidPhone, 422);
    const { user } = await openPage();
    await user.click(screen.getByRole("radio", { name: "Số điện thoại" }));
    await user.type(input(), "0900000123{Enter}");
    expect(await screen.findByRole("alert")).toHaveTextContent(INVALID_MESSAGES.phone);
    expect(screen.queryByRole("button", { name: /Thử lại/ })).not.toBeInTheDocument();
    expect(screen.queryByTestId("lookup-result")).not.toBeInTheDocument();
  });

  it("sửa lại giá trị sau lỗi 422 thì thông báo lỗi biến mất", async () => {
    mockLookup(errorInvalidPhone, 422);
    const { user } = await openPage();
    await user.click(screen.getByRole("radio", { name: "Số điện thoại" }));
    await user.type(input(), "0900000123{Enter}");
    await screen.findByRole("alert");
    await user.type(input(), "4");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("429 báo tra cứu quá nhanh, kèm số giây chờ và nút Thử lại", async () => {
    mockLookup(errorRateLimited, 429);
    const { user } = await openPage();
    await user.type(input(), "ten-mien.vn{Enter}");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Bạn tra cứu quá nhanh");
    expect(alert).toHaveTextContent("60 giây");
    expect(within(alert).getByRole("button", { name: /Thử lại/ })).toBeInTheDocument();
  });

  it("500 có nút Thử lại, bấm Thử lại gọi lại và hiển thị kết quả khi máy chủ hồi phục", async () => {
    const requests = mockLookup(errorInternal, 500);
    const { user } = await openPage();
    await user.type(input(), "ten-mien.vn{Enter}");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Máy chủ đang gặp sự cố");
    mockLookup(blocklistPending);
    await user.click(within(alert).getByRole("button", { name: /Thử lại/ }));
    expect(await screen.findByTestId("lookup-result")).toBeInTheDocument();
    expect(requests).toHaveLength(1);
  });

  it("lỗi mạng hiển thị thông báo kết nối và nút Thử lại", async () => {
    server.use(http.get(LOOKUP, () => HttpResponse.error()));
    const { user } = await openPage();
    await user.type(input(), "ten-mien.vn{Enter}");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Không kết nối được máy chủ");
    expect(within(alert).getByRole("button", { name: /Thử lại/ })).toBeInTheDocument();
  });
});

describe("Tra cứu: query string", () => {
  it("URL có đủ type và value hợp lệ thì tự tra và điền sẵn ô nhập", async () => {
    const requests = mockLookup(blocklistPending);
    await openPage("/tra-cuu?type=phone&value=0999000111");
    expect(await screen.findByTestId("lookup-result")).toBeInTheDocument();
    expect(input()).toHaveValue("0999000111");
    expect(screen.getByRole("radio", { name: "Số điện thoại" })).toBeChecked();
    expect(requests).toHaveLength(1);
  });

  it("gửi form cập nhật URL để chia sẻ và làm mới được", async () => {
    mockLookup(blocklistPending);
    const { user, router } = await openPage();
    await user.click(screen.getByRole("radio", { name: "Số điện thoại" }));
    await user.type(input(), "0999000111{Enter}");
    await screen.findByTestId("lookup-result");
    expect(router.state.location.search).toBe("?type=phone&value=0999000111");
    await user.type(input(), "2");
    await waitFor(() => expect(router.state.location.search).toBe(""));
  });

  it("URL có giá trị sai định dạng thì không tự tra, hiện lỗi để người dùng sửa", async () => {
    const requests = mockLookup(blocklistPending);
    await openPage("/tra-cuu?type=phone&value=123");
    expect(await screen.findByRole("alert")).toHaveTextContent(INVALID_MESSAGES.phone);
    expect(requests).toHaveLength(0);
    expect(screen.queryByTestId("lookup-result")).not.toBeInTheDocument();
  });

  it("URL có type không hợp lệ hoặc thiếu value thì bỏ qua, không tự tra", async () => {
    const requests = mockLookup(blocklistPending);
    await openPage("/tra-cuu?type=email&value=a@b.c");
    expect(requests).toHaveLength(0);
    expect(screen.getByRole("radio", { name: "Đường link" })).toBeChecked();
  });

  it("tra lại cùng giá trị gọi lại API", async () => {
    const requests = mockLookup(blocklistPending);
    const { user } = await openPage("/tra-cuu?type=url&value=ten-mien.vn");
    await screen.findByTestId("lookup-result");
    await user.click(submit());
    await waitFor(() => expect(requests).toHaveLength(2));
    expect(await screen.findByTestId("lookup-result")).toBeInTheDocument();
  });
});
