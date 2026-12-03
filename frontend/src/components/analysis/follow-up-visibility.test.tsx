import { screen } from "@testing-library/react";

import { ASSISTANT_HEADING } from "@/components/assistant/chat-text";
import { renderRoute } from "@/test/render";

import { clone, completedReport, examples, reportHandler, type ReportResponse } from "./test-reports";
import { server } from "@/test/server";

/** Trợ lý và Đóng góp chỉ hiện khi báo cáo `completed` và kết quả không phải stub (T-12). */
function realReport(): ReportResponse {
  const report = clone(examples.completed);
  report.result!.model_info = { provider: "openrouter", model_id: "google/gemini", mode: "real", is_stub: false };
  return report;
}

async function openReport(report: ReportResponse) {
  server.use(reportHandler(report));
  renderRoute(`/phan-tich/${report.report_id}`);
  await screen.findByRole("heading", { level: 1, name: "Kết quả phân tích" });
}

const assistant = () => screen.queryByRole("heading", { name: ASSISTANT_HEADING });
const contribute = () => screen.queryByRole("heading", { name: "Đóng góp ẩn danh" });

describe("điều kiện hiển thị Trợ lý và Đóng góp ẩn danh", () => {
  it("hiện cả hai khối khi completed và is_stub=false, nằm sau kết quả chính", async () => {
    await openReport(realReport());
    await screen.findByText("Khớp với chiến dịch đã ghi nhận");
    expect(assistant()).toBeInTheDocument();
    expect(contribute()).toBeInTheDocument();

    const main = screen.getByRole("heading", { name: "Bạn nên làm gì" });
    const order = (a: Element, b: Element) => a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING;
    expect(order(main, assistant()!)).toBeTruthy();
    expect(order(assistant()!, contribute()!)).toBeTruthy();
  });

  it("ẩn cả hai khối khi is_stub=true và không có nút giả", async () => {
    await openReport(examples.completed);
    await screen.findByText("Khớp với chiến dịch đã ghi nhận");
    expect(assistant()).not.toBeInTheDocument();
    expect(contribute()).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /khung chat|đồng ý đóng góp|không, cảm ơn/i })).not.toBeInTheDocument();
  });

  it("ẩn cả hai khối với mọi ví dụ stub khác", async () => {
    await openReport(completedReport(examples.novelCandidate));
    await screen.findByText(/Có dấu hiệu đáng ngờ, chưa khớp chiến dịch nào/);
    expect(assistant()).not.toBeInTheDocument();
    expect(contribute()).not.toBeInTheDocument();
  });

  it("ẩn cả hai khối khi đang processing", async () => {
    await openReport(examples.processing);
    await screen.findByText("Đang phân tích bằng chứng của bạn");
    expect(assistant()).not.toBeInTheDocument();
    expect(contribute()).not.toBeInTheDocument();
  });

  it("ẩn cả hai khối khi failed", async () => {
    await openReport(examples.failed);
    await screen.findByText("Không phân tích được");
    expect(assistant()).not.toBeInTheDocument();
    expect(contribute()).not.toBeInTheDocument();
  });

  it("ẩn cả hai khối khi model_info.is_stub bị thiếu (không coi là kết quả thật)", async () => {
    const report = realReport();
    delete (report.result!.model_info as { is_stub?: boolean }).is_stub;
    await openReport(report);
    await screen.findByText("Khớp với chiến dịch đã ghi nhận");
    expect(assistant()).not.toBeInTheDocument();
    expect(contribute()).not.toBeInTheDocument();
  });
});
