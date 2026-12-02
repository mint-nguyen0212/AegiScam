import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";

import { fakeFile, JPEG_HEAD, PNG_HEAD, stubObjectUrls, WEBP_HEAD } from "@/components/analysis/test-files";
import { completedReport, examples, reportHandler } from "@/components/analysis/test-reports";
import { MAX_IMAGE_BYTES, MAX_TEXT_LENGTH } from "@/components/analysis/validation";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

const user = () => userEvent.setup({ applyAccept: false });
const submitButton = () => screen.getByRole("button", { name: /^(Phân tích|Đang gửi…)$/ });
const fileInput = () => screen.getByLabelText("Chọn ảnh bằng chứng");

async function openForm() {
  const view = renderRoute("/phan-tich");
  await screen.findByRole("heading", { level: 1, name: "Phân tích bằng chứng" });
  return view;
}

beforeAll(stubObjectUrls);

describe("trang nhập /phan-tich", () => {
  it("nút gửi bị vô hiệu khi rỗng và nói rõ cần gì, bật lại khi có văn bản", async () => {
    const u = user();
    await openForm();
    expect(submitButton()).toBeDisabled();
    expect(screen.getByText("Cần nhập nội dung hoặc tải lên ít nhất một ảnh.")).toBeInTheDocument();

    await u.type(screen.getByLabelText("Nội dung văn bản"), "Xin chào");
    expect(submitButton()).toBeEnabled();
    expect(screen.getByText("8 / 5.000 ký tự")).toBeInTheDocument();
  });

  it("chỉ có khoảng trắng vẫn coi là rỗng", async () => {
    const u = user();
    await openForm();
    await u.type(screen.getByLabelText("Nội dung văn bản"), "   ");
    expect(submitButton()).toBeDisabled();
  });

  it("chỉ có ảnh cũng gửi được", async () => {
    const u = user();
    await openForm();
    await u.upload(fileInput(), fakeFile("a.jpg", JPEG_HEAD));
    expect(await screen.findByRole("list", { name: "Ảnh đã chọn" })).toBeInTheDocument();
    expect(submitButton()).toBeEnabled();
  });

  it("văn bản vượt 5.000 ký tự hiện lỗi, đếm đỏ và khóa nút gửi", async () => {
    await openForm();
    const textarea = screen.getByLabelText("Nội dung văn bản");
    fireEvent.change(textarea, { target: { value: "a".repeat(MAX_TEXT_LENGTH) } });
    expect(submitButton()).toBeEnabled();

    fireEvent.change(textarea, { target: { value: "a".repeat(MAX_TEXT_LENGTH + 1) } });
    expect(await screen.findByText(/dài hơn 5\.000 ký tự/)).toBeInTheDocument();
    expect(textarea).toHaveAttribute("aria-invalid", "true");
    expect(submitButton()).toBeDisabled();
  });

  it("chỉ nhận 6 ảnh và báo số ảnh bị bỏ qua", async () => {
    const u = user();
    await openForm();
    const files = Array.from({ length: 7 }, (_, index) => fakeFile(`anh${index + 1}.jpg`, JPEG_HEAD));
    await u.upload(fileInput(), files);

    const list = await screen.findByRole("list", { name: "Ảnh đã chọn" });
    expect(within(list).getAllByRole("listitem")).toHaveLength(6);
    expect(screen.getByRole("alert")).toHaveTextContent("Đã bỏ qua 1 ảnh vượt giới hạn");
    expect(screen.getByRole("button", { name: "Chọn ảnh" })).toBeDisabled();
  });

  it("từ chối ảnh lớn hơn 5 MB", async () => {
    const u = user();
    await openForm();
    await u.upload(fileInput(), fakeFile("to.jpg", JPEG_HEAD, { size: MAX_IMAGE_BYTES + 1 }));
    expect(await screen.findByRole("alert")).toHaveTextContent('Ảnh "to.jpg" vượt quá 5 MB.');
    expect(screen.queryByRole("list", { name: "Ảnh đã chọn" })).not.toBeInTheDocument();
  });

  it("từ chối file đổi đuôi giả mạo dù khai báo là ảnh (kiểm bằng magic bytes)", async () => {
    const u = user();
    await openForm();
    const fake = fakeFile("giamao.png", new TextEncoder().encode("khong phai anh"), { type: "image/png" });
    await u.upload(fileInput(), fake);
    expect(await screen.findByRole("alert")).toHaveTextContent("không phải ảnh JPEG, PNG hoặc WebP hợp lệ");
    expect(screen.queryByRole("list", { name: "Ảnh đã chọn" })).not.toBeInTheDocument();
  });

  it("nhận ảnh kéo thả và ảnh dán từ clipboard", async () => {
    await openForm();
    fireEvent.drop(screen.getByTestId("image-dropzone"), {
      dataTransfer: { files: [fakeFile("keo.png", PNG_HEAD, { type: "image/png" })] },
    });
    await screen.findByRole("list", { name: "Ảnh đã chọn" });

    const pasted = fakeFile("image.png", WEBP_HEAD, { type: "image/png" });
    fireEvent.paste(screen.getByLabelText("Nội dung văn bản"), {
      clipboardData: { files: [pasted], getData: () => "" },
    });
    await waitFor(() => expect(within(screen.getByRole("list", { name: "Ảnh đã chọn" })).getAllByRole("listitem")).toHaveLength(2));
  });

  it("có lời nhắc quyền riêng tư với liên kết tới /quyen-rieng-tu", async () => {
    await openForm();
    const link = screen.getByRole("link", { name: /Xem chi tiết về quyền riêng tư/ });
    expect(link).toHaveAttribute("href", "/quyen-rieng-tu");
    expect(screen.getByText(/được che trước khi lưu/)).toBeInTheDocument();
    expect(screen.getByText(/30 ngày/)).toBeInTheDocument();
  });

  it("sắp xếp và xóa ảnh làm đổi đúng thứ tự trong FormData gửi đi, rồi chuyển sang trang kết quả", async () => {
    const u = user();
    // Bắt FormData thật mà `apiRequest` đưa cho fetch. Không đọc ở phía MSW vì undici của Node không
    // phân tích được File của jsdom.
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    server.use(
      http.post("*/api/reports/analyze", () => HttpResponse.json(examples.accepted, { status: 202 })),
      reportHandler(examples.processing),
    );
    const { router } = await openForm();

    await u.type(screen.getByLabelText("Nội dung văn bản"), "  Nạp tiền ngay  ");
    await u.upload(fileInput(), ["a.jpg", "b.jpg", "c.jpg", "d.jpg"].map((name) => fakeFile(name, JPEG_HEAD)));
    await screen.findByRole("list", { name: "Ảnh đã chọn" });

    // a b c d -> chuyển ảnh 3 (c) lên trước: a c b d -> xóa ảnh 1 (a): c b d -> chuyển ảnh 1 (c) xuống: b c d
    await u.click(screen.getByRole("button", { name: "Chuyển ảnh 3 lên trước" }));
    await u.click(screen.getByRole("button", { name: "Xóa ảnh 1" }));
    await u.click(screen.getByRole("button", { name: "Chuyển ảnh 1 xuống sau" }));

    const items = within(screen.getByRole("list", { name: "Ảnh đã chọn" })).getAllByRole("listitem");
    expect(items.map((item) => item.textContent)).toEqual([
      expect.stringContaining("b.jpg"),
      expect.stringContaining("c.jpg"),
      expect.stringContaining("d.jpg"),
    ]);

    await u.click(submitButton());
    await waitFor(() => expect(router.state.location.pathname).toBe(`/phan-tich/${examples.accepted.report_id}`));
    const call = fetchSpy.mock.calls.find(([url]) => String(url).endsWith("/api/reports/analyze"));
    const body = call?.[1]?.body as FormData;
    expect(body.get("text")).toBe("Nạp tiền ngay");
    expect(body.getAll("images").map((file) => (file as File).name)).toEqual(["b.jpg", "c.jpg", "d.jpg"]);
    fetchSpy.mockRestore();
  });

  it("lỗi từ máy chủ hiện thông báo tiếng Việt và giữ nguyên nội dung đã nhập", async () => {
    const u = user();
    server.use(
      http.post("*/api/reports/analyze", () =>
        HttpResponse.json(
          { error: { code: "rate_limited", message: "Bạn gọi quá nhiều yêu cầu. Thử lại sau ít phút.", details: null } },
          { status: 429 },
        ),
      ),
    );
    const { router } = await openForm();
    await u.type(screen.getByLabelText("Nội dung văn bản"), "Nội dung của tôi");
    await u.click(submitButton());

    expect(await screen.findByRole("alert")).toHaveTextContent("Bạn gọi quá nhiều yêu cầu");
    expect(screen.getByLabelText("Nội dung văn bản")).toHaveValue("Nội dung của tôi");
    expect(submitButton()).toBeEnabled();
    expect(router.state.location.pathname).toBe("/phan-tich");
  });

  it("vào bằng menu thì form trống, không khôi phục bản nháp cũ", async () => {
    const u = user();
    server.use(reportHandler(completedReport(examples.novelCandidate)));
    const { router } = await openForm();
    await u.type(screen.getByLabelText("Nội dung văn bản"), "Bản nháp");
    await u.click(submitButton());
    await waitFor(() => expect(router.state.location.pathname).toMatch(/^\/phan-tich\/.+/));
    await screen.findByText(/Có dấu hiệu đáng ngờ, chưa khớp chiến dịch nào/);

    await router.navigate("/phan-tich");
    expect(await screen.findByLabelText("Nội dung văn bản")).toHaveValue("");
  });
  it("'Chỉnh bằng chứng và phân tích lại' khôi phục văn bản và ảnh đã gửi, kết quả mới là report mới", async () => {
    const u = user();
    const ids = ["11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"];
    let posts = 0;
    server.use(
      http.post("*/api/reports/analyze", () => {
        const id = ids[posts++] as string;
        return HttpResponse.json({ report_id: id, status: "processing" }, { status: 202 });
      }),
      http.get("*/api/reports/:reportId", ({ params }) =>
        HttpResponse.json(completedReport({ ...examples.novelCandidate, report_id: String(params.reportId) })),
      ),
    );
    const { router } = await openForm();
    await u.type(screen.getByLabelText("Nội dung văn bản"), "Tin nhắn cần giữ lại");
    await u.upload(fileInput(), [fakeFile("x.jpg", JPEG_HEAD), fakeFile("y.png", PNG_HEAD, { type: "image/png" })]);
    await screen.findByRole("list", { name: "Ảnh đã chọn" });
    await u.click(submitButton());
    await waitFor(() => expect(router.state.location.pathname).toBe(`/phan-tich/${ids[0]}`));

    await u.click(await screen.findByRole("link", { name: "Chỉnh bằng chứng và phân tích lại" }));
    expect(await screen.findByLabelText("Nội dung văn bản")).toHaveValue("Tin nhắn cần giữ lại");
    const items = within(screen.getByRole("list", { name: "Ảnh đã chọn" })).getAllByRole("listitem");
    expect(items.map((item) => item.textContent)).toEqual([expect.stringContaining("x.jpg"), expect.stringContaining("y.png")]);

    await u.click(screen.getByRole("button", { name: "Xóa ảnh 2" }));
    await u.click(submitButton());
    await waitFor(() => expect(router.state.location.pathname).toBe(`/phan-tich/${ids[1]}`));
  });
});
