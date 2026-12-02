import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";

import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

import { stubObjectUrls } from "./test-files";
import { completedReport, examples, reportHandler } from "./test-reports";

const PROCESSING_PATH = `/phan-tich/${examples.processing.report_id}`;

/** Gửi `beforeunload` như trình duyệt và cho biết trang có xin xác nhận (preventDefault) hay không. */
function unloadIsBlocked(): boolean {
  const event = new Event("beforeunload", { cancelable: true });
  window.dispatchEvent(event);
  return event.defaultPrevented;
}

const logo = () => within(screen.getByRole("banner")).getByRole("link", { name: "AegiScam, về trang chủ" });

/** Mở `/phan-tich`, nhập văn bản và bấm gửi với server bị giữ lại tới khi gọi `release()`. */
async function startUpload() {
  let release!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  server.use(
    http.post("*/api/reports/analyze", async () => {
      await gate;
      return HttpResponse.json(examples.accepted, { status: 202 });
    }),
    reportHandler(examples.processing),
  );
  const user = userEvent.setup();
  const view = renderRoute("/phan-tich");
  await user.type(await screen.findByLabelText("Nội dung văn bản"), "Nội dung cần phân tích");
  await user.click(screen.getByRole("button", { name: "Phân tích" }));
  await screen.findByRole("button", { name: "Đang gửi…" });
  return { ...view, user, release };
}

beforeAll(stubObjectUrls);

describe("cảnh báo rời trang khi đang tải ảnh lên", () => {
  it("không cản khi trang rảnh: bấm logo đi thẳng, không có hộp thoại, beforeunload không xin xác nhận", async () => {
    const user = userEvent.setup();
    const { router } = renderRoute("/phan-tich");
    await screen.findByLabelText("Nội dung văn bản");
    expect(unloadIsBlocked()).toBe(false);

    await user.click(logo());
    expect(router.state.location.pathname).toBe("/");
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
  });

  it("đang gửi: beforeunload xin xác nhận, bấm logo hiện hộp thoại của ứng dụng", async () => {
    const { user, router, release } = await startUpload();
    expect(unloadIsBlocked()).toBe(true);

    await user.click(logo());
    const dialog = await screen.findByRole("alertdialog", { name: "Rời trang khi đang gửi?" });
    expect(dialog).toHaveAccessibleDescription(/phần chưa lưu xong có thể bị mất/);
    expect(router.state.location.pathname).toBe("/phan-tich");
    release();
  });

  it("'Ở lại' đóng hộp thoại và giữ nguyên trang, nội dung và trạng thái đang gửi", async () => {
    const { user, router, release } = await startUpload();
    await user.click(logo());
    const dialog = await screen.findByRole("alertdialog");
    expect(within(dialog).getByRole("button", { name: "Ở lại" })).toHaveFocus();

    await user.click(within(dialog).getByRole("button", { name: "Ở lại" }));
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/phan-tich");
    expect(screen.getByRole("button", { name: "Đang gửi…" })).toBeDisabled();
    expect(screen.getByLabelText("Nội dung văn bản")).toHaveValue("Nội dung cần phân tích");
    release();
  });

  it("Escape bằng bàn phím cũng là 'Ở lại'", async () => {
    const { user, router, release } = await startUpload();
    await user.click(logo());
    await screen.findByRole("alertdialog");
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/phan-tich");
    release();
  });

  it("Tab quay vòng giữa hai nút trong hộp thoại", async () => {
    const { user, release } = await startUpload();
    await user.click(logo());
    const dialog = await screen.findByRole("alertdialog");
    const stay = within(dialog).getByRole("button", { name: "Ở lại" });
    const leave = within(dialog).getByRole("button", { name: "Rời trang" });
    expect(stay).toHaveFocus();
    await user.tab();
    expect(leave).toHaveFocus();
    await user.tab();
    expect(stay).toHaveFocus();
    await user.tab({ shift: true });
    expect(leave).toHaveFocus();
    release();
  });

  it("'Rời trang' cho đi tới đích người dùng đã bấm (logo về Landing, mục điều hướng về Tra cứu)", async () => {
    const first = await startUpload();
    await first.user.click(logo());
    await first.user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Rời trang" }));
    expect(first.router.state.location.pathname).toBe("/");
    first.release();
    first.unmount();

    const second = await startUpload();
    const nav = within(screen.getByRole("banner")).getByRole("navigation", { name: "Điều hướng chính" });
    await second.user.click(within(nav).getByRole("link", { name: "Tra cứu" }));
    await second.user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Rời trang" }));
    expect(second.router.state.location.pathname).toBe("/tra-cuu");
    second.release();
  });

  it("gửi xong thì chuyển sang trang kết quả mà không bị cản", async () => {
    const { router, release } = await startUpload();
    release();
    await waitFor(() => expect(router.state.location.pathname).toBe(`/phan-tich/${examples.accepted.report_id}`));
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
  });

  it("đăng ký beforeunload khi bắt đầu gửi và gỡ đúng handler khi gửi xong", async () => {
    const add = vi.spyOn(window, "addEventListener");
    const remove = vi.spyOn(window, "removeEventListener");
    const registered = () => add.mock.calls.filter(([type]) => type === "beforeunload").map(([, handler]) => handler);
    const removed = () => remove.mock.calls.filter(([type]) => type === "beforeunload").map(([, handler]) => handler);

    const { router, release } = await startUpload();
    expect(registered()).toHaveLength(1);
    expect(removed()).toHaveLength(0);

    release();
    await waitFor(() => expect(router.state.location.pathname).toMatch(/^\/phan-tich\/.+/));
    expect(removed()).toEqual(registered());
    add.mockRestore();
    remove.mockRestore();
  });
});

describe("cảnh báo rời trang khi đang chờ kết quả", () => {
  it("processing: beforeunload xin xác nhận và hộp thoại nói có thể xem lại bằng đường dẫn", async () => {
    const user = userEvent.setup();
    const { router } = renderRoute(PROCESSING_PATH);
    server.use(reportHandler(examples.processing));
    await screen.findByRole("heading", { name: "Đang phân tích bằng chứng của bạn" });
    expect(unloadIsBlocked()).toBe(true);

    await user.click(logo());
    const dialog = await screen.findByRole("alertdialog", { name: "Rời trang khi đang phân tích?" });
    expect(dialog).toHaveAccessibleDescription(/xem lại kết quả bằng đường dẫn của trang này/);
    await user.click(within(dialog).getByRole("button", { name: "Ở lại" }));
    expect(router.state.location.pathname).toBe(PROCESSING_PATH);
    expect(screen.getByRole("heading", { name: "Đang phân tích bằng chứng của bạn" })).toBeInTheDocument();

    await user.click(logo());
    await user.click(within(await screen.findByRole("alertdialog")).getByRole("button", { name: "Rời trang" }));
    expect(router.state.location.pathname).toBe("/");
  });

  it("hết processing thì gỡ cảnh báo, và hộp thoại đang mở tự đóng để người dùng thấy kết quả", async () => {
    const user = userEvent.setup();
    let finished = false;
    server.use(
      http.get("*/api/reports/:reportId", () =>
        HttpResponse.json(finished ? completedReport(examples.novelCandidate) : examples.processing),
      ),
    );
    const { router } = renderRoute(PROCESSING_PATH);
    await screen.findByRole("heading", { name: "Đang phân tích bằng chứng của bạn" });
    await user.click(logo());
    await screen.findByRole("alertdialog");

    finished = true;
    expect(
      await screen.findByText("Có dấu hiệu đáng ngờ, chưa khớp chiến dịch nào (cần xem xét)", {}, { timeout: 5000 }),
    ).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
    expect(router.state.location.pathname).toBe(PROCESSING_PATH);
    expect(unloadIsBlocked()).toBe(false);

    await user.click(logo());
    expect(router.state.location.pathname).toBe("/");
  }, 15_000);

  it.each([
    ["completed", examples.completed],
    ["failed", examples.failed],
  ])("report %s không bật cảnh báo", async (_name, report) => {
    const user = userEvent.setup();
    server.use(reportHandler(report));
    const { router } = renderRoute(`/phan-tich/${report.report_id}`);
    await screen.findByRole("heading", { level: 1, name: "Kết quả phân tích" });
    await screen.findByRole(report.status === "failed" ? "alert" : "main");
    await waitFor(() => expect(screen.queryByText("Đang tải báo cáo…")).not.toBeInTheDocument());
    expect(unloadIsBlocked()).toBe(false);
    await user.click(logo());
    expect(router.state.location.pathname).toBe("/");
  });
});
