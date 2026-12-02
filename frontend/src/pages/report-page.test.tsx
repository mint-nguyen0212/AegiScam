import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";

import {
  clone,
  completedReport,
  examples,
  reportHandler,
  type ReportResponse,
} from "@/components/analysis/test-reports";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

const REPORT_ID = examples.completed.report_id;

async function openReport(report: ReportResponse) {
  server.use(reportHandler(report));
  const view = renderRoute(`/phan-tich/${report.report_id}`);
  await screen.findByRole("heading", { level: 1, name: "Kết quả phân tích" });
  return view;
}

describe("kết quả completed: known_campaign", () => {
  it("hiện badge trạng thái, mức rủi ro, tóm tắt, hành động, thủ thuật và giải thích", async () => {
    await openReport(examples.completed);
    expect(await screen.findByText("Khớp với chiến dịch đã ghi nhận")).toBeInTheDocument();
    expect(screen.getByText("Rủi ro cao")).toBeInTheDocument();
    expect(screen.getByText(/Tin nhắn mời làm cộng tác viên đẩy đơn hàng/)).toBeInTheDocument();
    expect(screen.getByText("Chuyển tiền đặt cọc để kích hoạt tài khoản")).toBeInTheDocument();
    expect(screen.getAllByText("Hứa thu nhập cao trong thời gian ngắn").length).toBeGreaterThan(0);
    expect(screen.getByText(/Nội dung yêu cầu nạp tiền trước để nhận việc/)).toBeInTheDocument();
    expect(screen.getByText("Kịch bản: Tuyển dụng giả mạo")).toBeInTheDocument();
  });

  it("hiện StubBanner khi is_stub=true và Disclaimer của AI", async () => {
    await openReport(examples.completed);
    expect(await screen.findByText("Kết quả mô phỏng, chưa phải AI thật.")).toBeInTheDocument();
    expect(within(screen.getByRole("main")).getByText("AI hỗ trợ nhận diện, không thay thế xác minh của bạn.")).toBeInTheDocument();
  });

  it("không hiện StubBanner khi is_stub=false", async () => {
    const report = clone(examples.completed);
    report.result!.model_info = { provider: "openrouter", model_id: "google/gemini", mode: "real", is_stub: false };
    await openReport(report);
    await screen.findByText("Khớp với chiến dịch đã ghi nhận");
    expect(screen.queryByText("Kết quả mô phỏng, chưa phải AI thật.")).not.toBeInTheDocument();
  });

  it("tô sáng đoạn đáng ngờ bằng <mark> trong văn bản đã che, kèm lý do", async () => {
    const report = clone(examples.completed);
    report.result!.suspicious_spans = [
      { evidence_id: "ev_text_01", text: "Nạp 500.000 đ", reason: "Yêu cầu chuyển tiền trước khi nhận việc" },
    ];
    await openReport(report);
    const mark = await screen.findByText("Nạp 500.000 đ", { selector: "mark" });
    expect(mark.tagName).toBe("MARK");
    expect(mark).toHaveTextContent("1");
    expect(screen.getByText(/Yêu cầu chuyển tiền trước khi nhận việc/)).toBeInTheDocument();
    // Phần còn lại của văn bản vẫn hiển thị, không bị tô.
    expect(screen.getByText(/vào tài khoản 999912345678 để kích hoạt/)).toBeInTheDocument();
  });

  it("span không tìm thấy trong văn bản đã che được hiển thị dạng trích dẫn kèm lý do, không có <mark>", async () => {
    const report = clone(examples.completed);
    report.result!.suspicious_spans = [
      { evidence_id: "ev_text_01", text: "Một câu không hề có trong bằng chứng", reason: "Lý do của đoạn lạ" },
    ];
    await openReport(report);
    const quote = await screen.findByText("Một câu không hề có trong bằng chứng");
    expect(quote.closest("blockquote")).not.toBeNull();
    expect(screen.getByText("Lý do của đoạn lạ")).toBeInTheDocument();
    expect(screen.getByText(/Không xác định được vị trí đoạn này/)).toBeInTheDocument();
    expect(document.querySelector("mark")).toBeNull();
  });

  it("không dùng dangerouslySetInnerHTML: thẻ HTML trong văn bản hiển thị nguyên dạng chữ", async () => {
    const report = clone(examples.completed);
    const payload = '<img src=x onerror="alert(1)"> nạp tiền';
    report.result!.evidence_summaries![0]!.extracted_text_masked = payload;
    report.result!.suspicious_spans = [{ evidence_id: "ev_text_01", text: "nạp tiền", reason: "r" }];
    await openReport(report);
    await screen.findByText("nạp tiền", { selector: "mark" });
    expect(document.querySelector("img[src='x']")).toBeNull();
    expect(screen.getByText(/<img src=x onerror="alert\(1\)">/)).toBeInTheDocument();
  });

  it("entity: nhãn Blocklist, hiện dạng chữ và không bao giờ là liên kết", async () => {
    await openReport(examples.completed);
    expect(await screen.findAllByText("Đã có báo cáo trong Blocklist")).toHaveLength(2);
    expect(screen.getByText("999912345678")).toBeInTheDocument();
    const domain = screen.getByText("congtac-nhanh.example");
    expect(domain.closest("a")).toBeNull();
    expect(screen.queryAllByRole("link").filter((link) => /example|999912345678/.test(link.textContent ?? ""))).toEqual([]);
    expect(document.querySelector('a[href*="example"]')).toBeNull();
  });

  it("campaign khớp: tiêu đề, độ giống, căn cứ khớp, điểm giống; không có nút Assistant hay Đóng góp", async () => {
    await openReport(examples.completed);
    expect(await screen.findByText(/Lừa cộng tác viên đẩy đơn hàng/)).toBeInTheDocument();
    expect(screen.getByText("91%")).toBeInTheDocument();
    expect(screen.getByText("Trùng thực thể: tài khoản nhận tiền")).toBeInTheDocument();
    expect(screen.getByText("Yêu cầu nạp tiền trước khi nhận việc")).toBeInTheDocument();
    expect(screen.queryByText("Điểm khác")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /trợ lý|hỏi|đóng góp/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /trợ lý|đóng góp/i })).not.toBeInTheDocument();
  });

  it("khuyến nghị và giới hạn được hiển thị", async () => {
    await openReport(examples.completed);
    expect(await screen.findByText("Không chuyển tiền và không cung cấp mã OTP cho bất kỳ ai.")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Giới hạn của kết quả này" })).toBeInTheDocument();
    expect(screen.getByText("Kết quả do AI hỗ trợ, cần người có thẩm quyền xác minh.")).toBeInTheDocument();
  });

  it("ảnh thu nhỏ của evidence có alt, ảnh lỗi hiện chỗ thay thế kèm nút tải lại", async () => {
    const report = clone(examples.completed);
    report.evidences = [
      ...report.evidences!,
      { evidence_id: "ev_img_01", kind: "image", order: 1, signed_url: "https://storage.example/a.png", text_preview_masked: null },
      { evidence_id: "ev_img_02", kind: "image", order: 2, signed_url: null, text_preview_masked: null },
    ];
    await openReport(report);
    const image = await screen.findByAltText("Ảnh bằng chứng 1 bạn đã gửi");
    expect(image).toHaveAttribute("src", "https://storage.example/a.png");
    expect(screen.getByText("Ảnh 2 chưa hiển thị được")).toBeInTheDocument();

    image.dispatchEvent(new Event("error"));
    expect(await screen.findByText("Ảnh 1 chưa hiển thị được")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Tải lại ảnh" })).toHaveLength(2);
  });
});

describe("kết quả completed: các trạng thái khác", () => {
  it("known_campaign_variant: badge riêng, có điểm khác với chiến dịch", async () => {
    await openReport(completedReport(examples.knownVariant));
    expect(await screen.findByText("Giống chiến dịch đã biết nhưng có điểm khác")).toBeInTheDocument();
    expect(screen.getByText("Điểm khác")).toBeInTheDocument();
    expect(screen.getByText("Tên miền khác với mẫu đã biết")).toBeInTheDocument();
    expect(screen.getByText("78%")).toBeInTheDocument();
    // Một suspect đang chờ xác minh, một suspect đã có báo cáo.
    expect(screen.getByText("Đang chờ xác minh")).toBeInTheDocument();
    expect(screen.getByText("Đã có báo cáo trong Blocklist")).toBeInTheDocument();
  });

  it("novel_candidate: nói rõ là ứng viên cần xem xét, không phải chiến dịch đã xác nhận", async () => {
    await openReport(completedReport(examples.novelCandidate));
    expect(
      await screen.findByText("Có dấu hiệu đáng ngờ, chưa khớp chiến dịch nào (cần xem xét)"),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/chỉ là ứng viên cần xem xét/).length).toBeGreaterThan(0);
    expect(screen.queryByRole("heading", { name: "Chiến dịch đã ghi nhận có liên quan" })).not.toBeInTheDocument();
  });

  it("no_report_found của suspect có câu 'không có nghĩa là an toàn'", async () => {
    await openReport(completedReport(examples.novelCandidate));
    expect(await screen.findByText("Chưa ghi nhận báo cáo")).toBeInTheDocument();
    expect(screen.getByText("Chưa ghi nhận không có nghĩa là an toàn.")).toBeInTheDocument();
  });

  it("entity role=other hiện nhẹ, không nhấn mạnh và không có câu 'không có nghĩa là an toàn'", async () => {
    const result = clone(examples.novelCandidate);
    result.entities = [
      ...result.entities!,
      { type: "phone", normalized_value: "1900000000", valid: true, role: "other", blocklist_status: "no_report_found", campaign_ids: [] },
    ];
    await openReport(completedReport(result));
    const other = await screen.findByText("1900000000");
    expect(screen.getByRole("heading", { name: "Thông tin khác được nhắc tới" })).toBeInTheDocument();
    expect(other.closest("ul[aria-label='Thông tin đáng ngờ']")).toBeNull();
    expect(screen.getAllByText("Chưa ghi nhận không có nghĩa là an toàn.")).toHaveLength(1);
  });

  it("insufficient_evidence không phải D1: badge 'Chưa đủ thông tin để kết luận' và không nói là không có dấu hiệu", async () => {
    const result = clone(examples.insufficient);
    result.risk_level = "medium";
    result.scenario_family = "other_scam";
    await openReport(completedReport(result));
    expect(await screen.findByText("Chưa đủ thông tin để kết luận")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Không thấy dấu hiệu lừa đảo rõ ràng" })).not.toBeInTheDocument();
    expect(screen.getByText("Cần thận trọng")).toBeInTheDocument();
  });

  it("D1: nội dung hợp lệ hiện 'không thấy dấu hiệu lừa đảo rõ ràng' kèm giới hạn, không dọa người dùng", async () => {
    await openReport(completedReport(examples.legitimate));
    expect(await screen.findByRole("heading", { name: "Không thấy dấu hiệu lừa đảo rõ ràng" })).toBeInTheDocument();
    expect(screen.getByText("Chưa đủ thông tin để kết luận")).toBeInTheDocument();
    expect(screen.getByText("Rủi ro thấp")).toBeInTheDocument();
    expect(screen.getByText(/Đây không phải xác nhận an toàn/)).toBeInTheDocument();
    expect(screen.getByText("Không xác nhận nội dung là an toàn.")).toBeInTheDocument();
    expect(screen.queryByText(/^Kịch bản:/)).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /Đoạn đáng ngờ/ })).not.toBeInTheDocument();
    expect(screen.queryByText("Rủi ro cao")).not.toBeInTheDocument();
  });
});

describe("kết quả failed và lỗi", () => {
  it("failed: hiện thông báo tiếng Việt theo error.code và nút Thử lại về trang nhập", async () => {
    const u = userEvent.setup();
    const { router } = await openReport(examples.failed);
    expect(await screen.findByText("Phân tích mất quá 90 giây nên đã dừng. Bạn có thể thử lại.")).toBeInTheDocument();
    const retry = screen.getByRole("link", { name: "Thử lại" });
    expect(retry).toHaveAttribute("href", "/phan-tich");
    await u.click(retry);
    expect(router.state.location.pathname).toBe("/phan-tich");
    expect(await screen.findByRole("heading", { level: 1, name: "Phân tích bằng chứng" })).toBeInTheDocument();
  });

  it.each([
    ["provider_unavailable", /Dịch vụ phân tích tạm thời không khả dụng/],
    ["rate_limited", /quá nhiều yêu cầu/],
    ["một_mã_lạ", /Máy chủ nói thế này/],
  ])("failed với mã %s", async (code, message) => {
    const report = clone(examples.failed);
    report.error = { code, message: "Máy chủ nói thế này", details: null };
    await openReport(report);
    expect(await screen.findByText(message)).toBeInTheDocument();
  });

  it("404 report_not_found: báo không tìm thấy kèm nút phân tích nội dung mới", async () => {
    server.use(
      http.get("*/api/reports/:reportId", () =>
        HttpResponse.json({ error: { code: "report_not_found", message: "Không tìm thấy báo cáo", details: null } }, { status: 404 }),
      ),
    );
    renderRoute(`/phan-tich/${REPORT_ID}`);
    expect(await screen.findByRole("heading", { name: "Không tìm thấy báo cáo" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Phân tích nội dung mới" })).toHaveAttribute("href", "/phan-tich");
  });

  it("lỗi mạng khi mở report: hiện thông báo và nút Thử lại tải lại được", async () => {
    const u = userEvent.setup();
    let calls = 0;
    server.use(
      http.get("*/api/reports/:reportId", () => {
        calls += 1;
        return calls === 1 ? HttpResponse.error() : HttpResponse.json(completedReport(examples.novelCandidate));
      }),
    );
    renderRoute(`/phan-tich/${REPORT_ID}`);
    const alert = await screen.findByRole("alert");
    expect(within(alert).getByRole("heading", { name: "Không mở được báo cáo" })).toBeInTheDocument();
    await u.click(within(alert).getByRole("button", { name: "Thử lại" }));
    expect(await screen.findByText("Có dấu hiệu đáng ngờ, chưa khớp chiến dịch nào (cần xem xét)")).toBeInTheDocument();
  });
});

describe("nút chỉnh bằng chứng", () => {
  it("completed có nút 'Chỉnh bằng chứng và phân tích lại' dẫn về /phan-tich", async () => {
    const u = userEvent.setup();
    const { router } = await openReport(examples.completed);
    const link = await screen.findByRole("link", { name: "Chỉnh bằng chứng và phân tích lại" });
    expect(link).toHaveAttribute("href", "/phan-tich");
    await u.click(link);
    expect(router.state.location.pathname).toBe("/phan-tich");
    expect(router.state.location.state).toEqual({ restoreDraft: true });
  });
});
