import { act, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";

import { completedReport, examples } from "@/components/analysis/test-reports";
import { reportPollInterval } from "@/services/queries";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

import { POLL_GIVE_UP_MS } from "./useReportPolling";

const PATH = `/phan-tich/${examples.processing.report_id}`;

/** Trả lần lượt các phản hồi, lặp lại phản hồi cuối. Đếm số lần gọi qua `calls()`. */
function sequence(...responses: unknown[]) {
  let count = 0;
  server.use(
    http.get("*/api/reports/:reportId", () => {
      const body = responses[Math.min(count, responses.length - 1)];
      count += 1;
      return HttpResponse.json(body as Record<string, unknown>);
    }),
  );
  return { calls: () => count };
}

describe("reportPollInterval (D5)", () => {
  it("bắt đầu 1,5 giây, tăng dần và dừng ở 4 giây", () => {
    expect([0, 1, 2, 3, 4, 5, 6, 20].map(reportPollInterval)).toEqual([1500, 2000, 2500, 3000, 3500, 4000, 4000, 4000]);
  });
});

describe("theo dõi report (thời gian thật)", () => {
  it("processing rồi completed: hiện tiến trình, sau đó hiện kết quả và dừng poll", async () => {
    const polling = sequence(examples.processing, completedReport(examples.novelCandidate));
    renderRoute(PATH);

    expect(await screen.findByRole("heading", { name: "Đang phân tích bằng chứng của bạn" })).toBeInTheDocument();
    expect(await screen.findByText("Có dấu hiệu đáng ngờ, chưa khớp chiến dịch nào (cần xem xét)", {}, { timeout: 5000 })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Đang phân tích bằng chứng của bạn" })).not.toBeInTheDocument();

    const settled = polling.calls();
    await new Promise((resolve) => setTimeout(resolve, 2300));
    expect(polling.calls()).toBe(settled);
  }, 15_000);

  it("processing rồi failed: hiện lỗi tiếng Việt theo mã và dừng poll", async () => {
    const polling = sequence(examples.processing, examples.failed);
    renderRoute(PATH);

    expect(await screen.findByText("Phân tích mất quá 90 giây nên đã dừng. Bạn có thể thử lại.", {}, { timeout: 5000 })).toBeInTheDocument();
    const settled = polling.calls();
    await new Promise((resolve) => setTimeout(resolve, 2300));
    expect(polling.calls()).toBe(settled);
  }, 15_000);
});

describe("theo dõi report (đồng hồ giả)", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "setInterval", "clearInterval", "Date"] });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  const advance = (ms: number) =>
    act(async () => {
      await vi.advanceTimersByTimeAsync(ms);
    });

  it("poll theo 1,5 s rồi tăng dần, và bỏ cuộc sau 120 s với thông báo timeout", async () => {
    const polling = sequence(examples.processing);
    renderRoute(PATH);

    await advance(50);
    expect(polling.calls()).toBe(1);

    await advance(1400);
    expect(polling.calls()).toBe(1);
    await advance(100);
    expect(polling.calls()).toBe(2);

    // Lần poll kế tiếp cách 2 giây.
    await advance(1900);
    expect(polling.calls()).toBe(2);
    await advance(100);
    expect(polling.calls()).toBe(3);

    await advance(POLL_GIVE_UP_MS);
    expect(screen.getByRole("heading", { name: "Phân tích đang mất nhiều thời gian hơn dự kiến" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Kiểm tra lại" })).toBeInTheDocument();

    // Đã bỏ cuộc thì không còn chờ nữa, nên không xin xác nhận khi đóng tab.
    const unload = new Event("beforeunload", { cancelable: true });
    window.dispatchEvent(unload);
    expect(unload.defaultPrevented).toBe(false);

    const stopped = polling.calls();
    await advance(30_000);
    expect(polling.calls()).toBe(stopped);
  });

  it("nút 'Kiểm tra lại' sau timeout tải lại ngay và poll tiếp", async () => {
    const polling = sequence(examples.processing);
    renderRoute(PATH);
    await advance(POLL_GIVE_UP_MS + 100);
    const stopped = polling.calls();
    expect(screen.getByRole("button", { name: "Kiểm tra lại" })).toBeInTheDocument();

    server.use(http.get("*/api/reports/:reportId", () => HttpResponse.json(completedReport(examples.novelCandidate))));
    await act(async () => {
      screen.getByRole("button", { name: "Kiểm tra lại" }).click();
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(polling.calls()).toBe(stopped);
    expect(screen.getByText("Có dấu hiệu đáng ngờ, chưa khớp chiến dịch nào (cần xem xét)")).toBeInTheDocument();
  });
});
