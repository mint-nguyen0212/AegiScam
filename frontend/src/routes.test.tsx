import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";

import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

describe("route", () => {
  // Trang bài kiến thức tải lười. Nạp trước để lần biên dịch đầu không làm quá hạn findBy.
  beforeAll(async () => {
    await import("@/pages/knowledge-topic-page");
  });

  it.each([
    ["/", /Kiểm tra trước khi/],
    ["/gioi-thieu", /AegiScam nhận diện lừa đảo dựa trên bằng chứng/],
    ["/quyen-rieng-tu", /Quyền riêng tư và dữ liệu/],
    ["/tong-quan", /Bạn muốn kiểm tra gì\?/],
    ["/phan-tich", /Phân tích bằng chứng/],
    ["/phan-tich/abc", /Kết quả phân tích/],
    ["/tra-cuu", /Tra cứu Blocklist/],
    ["/o-dich", /Ổ dịch lừa đảo/],
    ["/o-dich/ban-do", /Bản đồ ổ dịch/],
    ["/o-dich/cv-don-hang-nhanh", /Lừa cộng tác viên đẩy đơn hàng/],
    ["/kien-thuc", /Thư viện kiến thức/],
    ["/kien-thuc/nhan-dien-viec-lam-gia", /Nhận diện việc làm giả/],
  ])("%s hiển thị đúng tiêu đề", async (path, heading) => {
    renderRoute(path);
    expect(await screen.findByRole("heading", { level: 1, name: heading })).toBeInTheDocument();
  });

  it("đường dẫn không tồn tại hiển thị trang lỗi 404 có nút quay về", async () => {
    renderRoute("/khong-co-trang-nay");
    expect(await screen.findByRole("heading", { level: 1, name: "Không tìm thấy trang" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Về trang chủ/ })).toHaveAttribute("href", "/");
  });

  it("Phân tích và Kết quả là màn hình thật, không còn là placeholder (T-08)", async () => {
    const { unmount } = renderRoute("/phan-tich");
    expect(await screen.findByRole("button", { name: "Phân tích" })).toBeDisabled();
    expect(screen.queryByRole("heading", { name: "Đang phát triển" })).not.toBeInTheDocument();
    unmount();

    renderRoute("/phan-tich/abc");
    expect(await screen.findByRole("heading", { name: "Không tìm thấy báo cáo" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Đang phát triển" })).not.toBeInTheDocument();
  });

  it("Bản đồ ổ dịch là màn hình thật, không còn là placeholder (T-13F)", async () => {
    renderRoute("/o-dich/ban-do");
    expect(await screen.findByRole("group", { name: /Bản đồ Việt Nam/ })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Đang phát triển" })).not.toBeInTheDocument();
  });

  it("thanh tab Danh sách | Bản đồ điều hướng đúng hai route và đánh dấu tab đang mở", async () => {
    const user = userEvent.setup();
    const { router } = renderRoute("/o-dich");
    const tabs = await screen.findByRole("navigation", { name: "Chế độ xem Ổ dịch" });
    expect(within(tabs).getByRole("link", { name: "Danh sách" })).toHaveAttribute("aria-current", "page");
    expect(within(tabs).getByRole("link", { name: "Bản đồ" })).not.toHaveAttribute("aria-current");
    await user.click(within(tabs).getByRole("link", { name: "Bản đồ" }));
    await waitFor(() => expect(router.state.location.pathname).toBe("/o-dich/ban-do"));
    const mapTabs = await screen.findByRole("navigation", { name: "Chế độ xem Ổ dịch" });
    expect(within(mapTabs).getByRole("link", { name: "Bản đồ" })).toHaveAttribute("aria-current", "page");
    expect(within(mapTabs).getByRole("link", { name: "Danh sách" })).not.toHaveAttribute("aria-current");
    await user.click(within(mapTabs).getByRole("link", { name: "Danh sách" }));
    await waitFor(() => expect(router.state.location.pathname).toBe("/o-dich"));
    expect((await screen.findAllByTestId("outbreak-card")).length).toBeGreaterThan(0);
  });
  it("Ổ dịch và Chi tiết chiến dịch là màn hình thật, không còn là placeholder (T-11)", async () => {
    const { unmount } = renderRoute("/o-dich");
    expect((await screen.findAllByTestId("outbreak-card")).length).toBeGreaterThan(0);
    expect(screen.queryByRole("heading", { name: "Đang phát triển" })).not.toBeInTheDocument();
    unmount();

    renderRoute("/o-dich/khong-co-chien-dich-nay");
    expect(await screen.findByRole("heading", { name: "Không tìm thấy chiến dịch" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Đang phát triển" })).not.toBeInTheDocument();
  });
});

describe("header", () => {
  it("trang public có Tổng quan, Giới thiệu, Kiến thức và nút Kiểm tra ngay, không có đăng nhập", async () => {
    renderRoute("/");
    const banner = await screen.findByRole("banner");
    const nav = within(banner).getByRole("navigation", { name: "Điều hướng chính" });
    expect(within(nav).getAllByRole("link").map((link) => link.textContent)).toEqual([
      "Tổng quan",
      "Giới thiệu",
      "Kiến thức",
    ]);
    expect(within(nav).getByRole("link", { name: "Tổng quan" })).toHaveAttribute("href", "/tong-quan");
    expect(within(banner).getByRole("link", { name: "Kiểm tra ngay" })).toHaveAttribute("href", "/phan-tich");
    expect(within(banner).queryByText(/đăng nhập|tài khoản/i)).not.toBeInTheDocument();
  });

  it("trang ứng dụng có năm mục và đánh dấu mục đang mở", async () => {
    renderRoute("/o-dich");
    const banner = await screen.findByRole("banner");
    const nav = within(banner).getByRole("navigation", { name: "Điều hướng chính" });
    const links = within(nav).getAllByRole("link");
    expect(links.map((link) => link.textContent)).toEqual(["Tổng quan", "Phân tích", "Tra cứu", "Ổ dịch", "Kiến thức"]);
    expect(within(nav).getByRole("link", { name: "Ổ dịch" })).toHaveAttribute("aria-current", "page");
  });

  it.each(["/", "/gioi-thieu", "/tong-quan", "/o-dich", "/kien-thuc/phishing"])(
    "logo trên header của %s luôn về Landing",
    async (path) => {
      renderRoute(path);
      const banner = await screen.findByRole("banner");
      expect(within(banner).getByRole("link", { name: "AegiScam, về trang chủ" })).toHaveAttribute("href", "/");
    },
  );

  it("bấm logo từ trang ứng dụng chuyển về Landing", async () => {
    const user = userEvent.setup();
    const { router } = renderRoute("/tra-cuu");
    const banner = await screen.findByRole("banner");
    await user.click(within(banner).getByRole("link", { name: "AegiScam, về trang chủ" }));
    expect(router.state.location.pathname).toBe("/");
    expect(await screen.findByRole("heading", { level: 1, name: /Kiểm tra trước khi/ })).toBeInTheDocument();
  });

  it("nút menu trên mobile mở và đóng danh sách điều hướng", async () => {
    const user = userEvent.setup();
    renderRoute("/tong-quan");
    const toggle = await screen.findByRole("button", { name: "Mở menu" });
    const menu = document.getElementById(toggle.getAttribute("aria-controls") ?? "");
    expect(menu).not.toBeVisible();

    await user.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    expect(menu).toBeVisible();

    await user.keyboard("{Escape}");
    expect(menu).not.toBeVisible();
  });
});

describe("Tổng quan", () => {
  it("báo chế độ mô phỏng khi backend chạy AI_MODE=stub", async () => {
    renderRoute("/tong-quan");
    expect(await screen.findByText(/chế độ mô phỏng/)).toBeInTheDocument();
  });

  it("báo chưa kết nối được máy chủ khi /health lỗi", async () => {
    server.use(http.get("*/health", () => HttpResponse.error()));
    renderRoute("/tong-quan");
    // useHealth thử lại 1 lần sau khoảng 1 giây trước khi báo lỗi.
    expect(await screen.findByText(/Chưa kết nối được máy chủ/, {}, { timeout: 4000 })).toBeInTheDocument();
  });

  it("báo hoạt động bình thường khi AI thật và DB ổn", async () => {
    server.use(http.get("*/health", () => HttpResponse.json({ status: "ok", ai_mode: "real", db: "ok" })));
    renderRoute("/tong-quan");
    expect(await screen.findByText("Hệ thống hoạt động bình thường.")).toBeInTheDocument();
  });
});
