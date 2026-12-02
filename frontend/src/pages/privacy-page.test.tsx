import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { CLEAR_TOKEN_BUTTON_TEXT, CLEAR_TOKEN_DONE_TEXT } from "@/components/contribute/clear-reporter-token";
import { getOrCreateReporterToken, REPORTER_TOKEN_STORAGE_KEY } from "@/lib/reporter-token";
import { renderRoute } from "@/test/render";

beforeEach(() => {
  window.localStorage.clear();
});

async function openPrivacy() {
  renderRoute("/quyen-rieng-tu");
  await screen.findByRole("heading", { level: 1, name: "Quyền riêng tư và dữ liệu" });
}

function section(id: string): HTMLElement {
  const element = document.getElementById(id);
  if (!element) throw new Error(`Không có mục ${id}`);
  return element;
}

describe("Trang Quyền riêng tư: đóng góp và thống kê (D12)", () => {
  it("nói rõ dữ liệu nào được lưu khi đóng góp", async () => {
    await openPrivacy();
    const block = section("dong-gop");
    const text = block.textContent ?? "";
    expect(text).toMatch(/tóm tắt đã che toàn bộ thông tin cá nhân/);
    expect(text).toMatch(/số điện thoại, tài khoản và đường dẫn của kẻ lừa đảo/);
    expect(text).toMatch(/tỉnh\/thành và nhóm đối tượng nếu bạn chọn/);
    expect(text).toMatch(/chiến dịch đã biết/);
    expect(text).toMatch(/giá trị băm của mã ngẫu nhiên/);
    expect(text).toMatch(/không lưu chính mã đó/);
    expect(text).toMatch(/Không có GPS, địa chỉ cụ thể, tên trường hay phường, xã/);
  });

  it("nói rõ khi nào đóng góp được dùng cho thống kê và rằng mặc định là không", async () => {
    await openPrivacy();
    const text = section("dong-gop").textContent ?? "";
    expect(text).toMatch(/Mặc định là không/);
    expect(text).toMatch(/ô đồng ý riêng cho thống kê \(không bật sẵn\)/);
    expect(text).toMatch(/chọn tỉnh\/thành/);
    expect(text).toMatch(/khớp một chiến dịch đã biết/);
    expect(text).toMatch(/ít nhất 5 người báo cáo khác nhau/);
  });

  it("không cập nhật số liệu chiến dịch gốc và không tạo chiến dịch từ đóng góp", async () => {
    await openPrivacy();
    expect(section("dong-gop").textContent).toMatch(/không bao giờ tự tạo chiến dịch mới/);
    expect(section("dong-gop").textContent).toMatch(/không làm thay đổi số liệu của chiến dịch gốc/);
    expect(section("thong-ke").textContent).toMatch(/không tạo chiến dịch mới từ đóng góp/);
  });

  it("giải thích người báo cáo là ước tính theo thiết bị và ngưỡng 5 người", async () => {
    await openPrivacy();
    const text = section("thong-ke").textContent ?? "";
    expect(text).toMatch(/ước tính theo thiết bị/);
    expect(text).toMatch(/nhiều thiết bị hoặc trình duyệt có thể được tính nhiều lần/);
    expect(text).toMatch(/ít nhất 5 người báo cáo khác nhau/);
    expect(text).toMatch(/số thật không được gửi tới trình duyệt/);
    expect(text).toMatch(/khoảng thời gian/);
    expect(text).not.toMatch(/(?<!\p{L})(ca|vụ)(?!\p{L})/iu);
  });

  it("không còn khẳng định đóng góp 'chưa dùng cho thống kê công khai' như trước", async () => {
    await openPrivacy();
    expect(document.body.textContent).not.toMatch(/chưa dùng cho thống kê công khai/);
  });

  it("mục mã ẩn danh nêu xóa dữ liệu trình duyệt tạo mã mới và giới hạn của việc xóa mã", async () => {
    await openPrivacy();
    const text = section("ma-an-danh").textContent ?? "";
    expect(text).toMatch(/Xóa dữ liệu trình duyệt/);
    expect(text).toMatch(/tính như một người báo cáo khác/);
    expect(text).toMatch(/chỉ ngắt liên hệ với các đóng góp gửi sau đó/);
    expect(text).toMatch(/vẫn nằm trong thống kê ẩn danh/);
    expect(text).toMatch(/không tạo mã khi bạn chỉ xem trang, từ chối hoặc đóng góp mà không bật ô thống kê/i);
  });

  it("có nút xóa mã; bấm thì xóa thật khỏi localStorage và báo bằng role=status", async () => {
    const token = getOrCreateReporterToken();
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBe(token);
    await openPrivacy();
    const u = userEvent.setup();

    const area = section("ma-an-danh");
    const status = within(area).getByRole("status");
    expect(status).toBeEmptyDOMElement();

    await u.click(within(area).getByRole("button", { name: CLEAR_TOKEN_BUTTON_TEXT }));

    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBeNull();
    expect(within(area).getByRole("status")).toHaveTextContent(CLEAR_TOKEN_DONE_TEXT);
    expect(CLEAR_TOKEN_DONE_TEXT).toMatch(/Các đóng góp đã gửi trước đó vẫn nằm trong thống kê ẩn danh/);
    // Mã không bị hiển thị ở đâu trên trang.
    expect(document.body.textContent).not.toContain(token);
  });

  it("bấm xóa khi chưa có mã vẫn không lỗi và vẫn xác nhận", async () => {
    await openPrivacy();
    const u = userEvent.setup();
    await u.click(screen.getByRole("button", { name: CLEAR_TOKEN_BUTTON_TEXT }));
    expect(within(section("ma-an-danh")).getByRole("status")).toHaveTextContent(CLEAR_TOKEN_DONE_TEXT);
  });

  it("nút xóa dùng được bằng bàn phím", async () => {
    getOrCreateReporterToken();
    await openPrivacy();
    const u = userEvent.setup();
    const button = screen.getByRole("button", { name: CLEAR_TOKEN_BUTTON_TEXT });
    button.focus();
    expect(button).toHaveFocus();
    await u.keyboard("{Enter}");
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBeNull();
  });
});
