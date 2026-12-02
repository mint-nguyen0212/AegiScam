import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { renderRoute } from "@/test/render";

describe("mục lục trang nội dung", () => {
  let scrollIntoView: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    // jsdom không cài scrollIntoView.
    scrollIntoView = vi.fn();
    Element.prototype.scrollIntoView = scrollIntoView as unknown as Element["scrollIntoView"];
  });

  it("một lần bấm là cuộn tới đúng mục, không làm router khôi phục vị trí cũ", async () => {
    const user = userEvent.setup();
    window.history.replaceState({ key: "router-key", idx: 0 }, "");
    renderRoute("/quyen-rieng-tu");
    const toc = await screen.findByRole("navigation", { name: "Mục lục" });
    const onPop = vi.fn();
    window.addEventListener("popstate", onPop);

    await user.click(within(toc).getByRole("link", { name: "Lưu trữ và thời hạn" }));

    window.removeEventListener("popstate", onPop);
    expect(scrollIntoView).toHaveBeenCalledTimes(1);
    expect(scrollIntoView.mock.contexts[0]).toBe(document.getElementById("luu-tru"));
    expect(window.location.hash).toBe("#luu-tru");
    // Giữ khóa của router và không có popstate: React Router không coi đây là điều hướng "quay lại".
    expect(window.history.state).toEqual({ key: "router-key", idx: 0 });
    expect(onPop).not.toHaveBeenCalled();
    expect(document.activeElement).toBe(document.getElementById("luu-tru"));
  });

  it("mở thẳng đường dẫn có hash thì cuộn tới đúng mục", async () => {
    renderRoute("/quyen-rieng-tu#luu-tru");
    await screen.findByRole("navigation", { name: "Mục lục" });
    expect(scrollIntoView.mock.contexts).toContain(document.getElementById("luu-tru"));
  });

  it("liên kết Bỏ qua đến nội dung chuyển focus vào vùng nội dung chính", async () => {
    const user = userEvent.setup();
    renderRoute("/gioi-thieu");
    await user.click(await screen.findByRole("link", { name: "Bỏ qua đến nội dung" }));
    expect(document.activeElement).toBe(document.getElementById("noi-dung"));
  });
});
