import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";

import {
  DEMO_CONTRIBUTE_FAILING_REPORT_ID,
  DEMO_CONTRIBUTE_INVALID_REPORT_ID,
  DEMO_CONTRIBUTED_REPORT_ID,
  DEMO_REAL_REPORT_ID,
} from "@/mocks/assistant-handlers";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

import { AUDIENCE_GROUP_LABEL } from "./labels";

type Body = { consent: boolean; region_code?: string | null; audience_group?: string | null };

const user = () => userEvent.setup();
const AGREE = { name: "Đồng ý đóng góp" };
const DECLINE = { name: "Không, cảm ơn" };

/** Ghi lại body mỗi yêu cầu đóng góp rồi để handler kịch bản trong `assistant-handlers.ts` trả lời. */
function recordContribute() {
  const bodies: Body[] = [];
  server.use(
    http.post("*/api/reports/:reportId/contribute", async ({ request }) => {
      bodies.push((await request.clone().json()) as Body);
      return undefined;
    }),
  );
  return bodies;
}

async function openBlock(reportId = DEMO_REAL_REPORT_ID) {
  const view = renderRoute(`/phan-tich/${reportId}`);
  await screen.findByRole("heading", { name: "Đóng góp ẩn danh" });
  return { u: user(), ...view };
}

describe("Đóng góp ẩn danh: giải thích và lựa chọn", () => {
  it("giải thích dữ liệu nào được dùng, tùy chọn, từ chối không ảnh hưởng kết quả", async () => {
    await openBlock();
    const block = screen.getByRole("region", { name: "Đóng góp ẩn danh" });
    expect(within(block).getByText(/Không bắt buộc/)).toBeInTheDocument();
    expect(within(block).getByText("Từ chối không ảnh hưởng")).toBeInTheDocument();
    expect(within(block).getByText(/bản tóm tắt đã che thông tin cá nhân, nhóm kịch bản/)).toBeInTheDocument();
    expect(within(block).getByText(/Không lưu ảnh gốc và không lưu văn bản gốc/)).toBeInTheDocument();
    expect(within(block).getByText(/chưa dùng cho thống kê công khai và không tự tạo chiến dịch mới/)).toBeInTheDocument();
    expect(within(block).getByRole("link", { name: "Quyền riêng tư và dữ liệu" })).toHaveAttribute(
      "href",
      "/quyen-rieng-tu#dong-gop",
    );
  });

  it("hai lựa chọn ngang hàng, không đặt sẵn, và chưa hỏi tỉnh/thành hay nhóm đối tượng", async () => {
    await openBlock();
    const agree = screen.getByRole("button", AGREE);
    const decline = screen.getByRole("button", DECLINE);
    expect(agree).toBeEnabled();
    expect(decline).toBeEnabled();
    // Cùng kiểu nút và cùng kích thước: không có lựa chọn nào nổi bật hơn.
    expect(agree.className).toBe(decline.className);
    expect(agree).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByLabelText(/Tỉnh\/thành/)).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/Nhóm đối tượng/)).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Gửi đóng góp" })).not.toBeInTheDocument();
  });

  it("chỉ hiện ô tỉnh/thành, nhóm đối tượng và nút gửi sau khi chọn Đồng ý; mặc định 'Không chọn'", async () => {
    const { u } = await openBlock();
    await u.click(screen.getByRole("button", AGREE));

    expect(screen.getByRole("button", AGREE)).toHaveAttribute("aria-expanded", "true");
    const region = screen.getByLabelText(/Tỉnh\/thành \(tùy chọn\)/);
    const audience = screen.getByLabelText(/Nhóm đối tượng \(tùy chọn\)/);
    expect(region).toHaveValue("");
    expect(audience).toHaveValue("");
    expect(within(region).getByRole("option", { name: "Không chọn" })).toBeInTheDocument();
    expect(within(region).getAllByRole("option")).toHaveLength(35);
    expect(within(region).getByRole("option", { name: "Hà Nội" })).toHaveValue("01");
    expect(within(region).getByRole("option", { name: /Bắc Ninh \(đã sáp nhập Bắc Giang\)/ })).toHaveValue("02");
    expect(within(audience).getByRole("option", { name: AUDIENCE_GROUP_LABEL.jobseeker })).toHaveValue("jobseeker");
    expect(within(audience).getAllByRole("option")).toHaveLength(7);
    expect(screen.getByRole("button", { name: "Gửi đóng góp" })).toBeEnabled();
  });

  it("không hỏi vị trí, địa chỉ, phường/xã và không dùng navigator.geolocation", async () => {
    const getCurrentPosition = vi.fn();
    const watchPosition = vi.fn();
    Object.defineProperty(navigator, "geolocation", {
      value: { getCurrentPosition, watchPosition },
      configurable: true,
    });
    try {
      const { u } = await openBlock();
      await u.click(screen.getByRole("button", AGREE));
      await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
      await screen.findByText(/Đã tiếp nhận đóng góp/);

      expect(getCurrentPosition).not.toHaveBeenCalled();
      expect(watchPosition).not.toHaveBeenCalled();
      expect(screen.queryByLabelText(/địa chỉ|phường|xã|vị trí|gps/i)).not.toBeInTheDocument();
    } finally {
      Reflect.deleteProperty(navigator, "geolocation");
    }
  });
});

describe("Đóng góp ẩn danh: luồng đồng ý", () => {
  it("gửi consent=true kèm tỉnh/thành và nhóm đối tượng đã chọn rồi thay form bằng thông báo received", async () => {
    const bodies = recordContribute();
    const { u } = await openBlock();
    await u.click(screen.getByRole("button", AGREE));
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "01");
    await u.selectOptions(screen.getByLabelText(/Nhóm đối tượng/), "jobseeker");
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));

    const status = await screen.findByRole("status");
    expect(status).toHaveTextContent(
      "Đã tiếp nhận đóng góp. Dữ liệu chưa được xác minh và chưa dùng cho thống kê công khai.",
    );
    expect(bodies).toEqual([{ consent: true, region_code: "01", audience_group: "jobseeker", stats_consent: false }]);
    // Không cho gửi lần hai: form và hai nút biến mất.
    expect(screen.queryByRole("button", { name: "Gửi đóng góp" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", AGREE)).not.toBeInTheDocument();
    expect(screen.queryByRole("button", DECLINE)).not.toBeInTheDocument();
  });

  it("để trống tỉnh/thành và nhóm: gửi consent=true với hai trường là null", async () => {
    const bodies = recordContribute();
    const { u } = await openBlock();
    await u.click(screen.getByRole("button", AGREE));
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    await screen.findByText(/Đã tiếp nhận đóng góp/);
    expect(bodies).toEqual([{ consent: true, region_code: null, audience_group: null, stats_consent: false }]);
  });

  it("409 already_contributed: báo đã đóng góp trước đó, không phải lỗi nặng", async () => {
    const { u } = await openBlock(DEMO_CONTRIBUTED_REPORT_ID);
    await u.click(screen.getByRole("button", AGREE));
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));

    expect(await screen.findByText("Báo cáo này đã được đóng góp trước đó.")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Gửi đóng góp" })).not.toBeInTheDocument();
  });

  it("422: hiển thị error.message, giữ form để sửa và không có nút thử lại", async () => {
    const { u } = await openBlock(DEMO_CONTRIBUTE_INVALID_REPORT_ID);
    await u.click(screen.getByRole("button", AGREE));
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "02");
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Mã tỉnh/thành không hợp lệ.");
    expect(within(alert).queryByRole("button")).not.toBeInTheDocument();
    expect(screen.getByLabelText(/Tỉnh\/thành/)).toHaveValue("02");
    expect(screen.getByRole("button", { name: "Gửi đóng góp" })).toBeEnabled();
  });

  it("409 report_not_ready: báo kết quả chưa sẵn sàng và cho thử lại", async () => {
    server.use(
      http.post("*/api/reports/:reportId/contribute", () =>
        HttpResponse.json(
          { error: { code: "report_not_ready", message: "Báo cáo chưa xử lý xong", details: null } },
          { status: 409 },
        ),
      ),
    );
    const { u } = await openBlock();
    await u.click(screen.getByRole("button", AGREE));
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Kết quả chưa sẵn sàng, thử lại sau.");
    expect(within(alert).getByRole("button", { name: "Thử lại" })).toBeInTheDocument();
  });

  it("lỗi mạng: hiện nút Thử lại, gửi lại đúng nội dung và thành công", async () => {
    let calls = 0;
    server.use(
      http.post("*/api/reports/:reportId/contribute", () => {
        calls += 1;
        return calls === 1 ? HttpResponse.error() : undefined;
      }),
    );
    const bodies = recordContribute();
    const { u } = await openBlock();
    await u.click(screen.getByRole("button", AGREE));
    await u.selectOptions(screen.getByLabelText(/Nhóm đối tượng/), "student");
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Không kết nối được máy chủ");
    await u.click(within(alert).getByRole("button", { name: "Thử lại" }));

    expect(await screen.findByText(/Đã tiếp nhận đóng góp/)).toBeInTheDocument();
    expect(bodies.at(-1)).toEqual({ consent: true, region_code: null, audience_group: "student", stats_consent: false });
  });

  it("5xx: hiện lỗi kèm Thử lại, vẫn giữ lựa chọn từ chối", async () => {
    const { u } = await openBlock(DEMO_CONTRIBUTE_FAILING_REPORT_ID);
    await u.click(screen.getByRole("button", AGREE));
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    const alert = await screen.findByRole("alert");
    expect(within(alert).getByRole("button", { name: "Thử lại" })).toBeInTheDocument();
    expect(screen.getByRole("button", DECLINE)).toBeEnabled();
  });
});

describe("Đóng góp ẩn danh: luồng từ chối", () => {
  it("'Không, cảm ơn' gửi ngay consent=false, không kèm tỉnh/nhóm, và hiện lời cảm ơn", async () => {
    const bodies = recordContribute();
    const { u } = await openBlock();
    await u.click(screen.getByRole("button", DECLINE));

    const status = await screen.findByRole("status");
    expect(status).toHaveTextContent("Đã ghi nhận lựa chọn của bạn. Kết quả phân tích không bị ảnh hưởng.");
    expect(bodies).toEqual([{ consent: false, region_code: null, audience_group: null, stats_consent: false }]);
    expect(screen.queryByLabelText(/Tỉnh\/thành/)).not.toBeInTheDocument();
  });

  it("từ chối sau khi đã mở form và chọn tỉnh: không gửi tỉnh/nhóm", async () => {
    const bodies = recordContribute();
    const { u } = await openBlock();
    await u.click(screen.getByRole("button", AGREE));
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "01");
    await u.selectOptions(screen.getByLabelText(/Nhóm đối tượng/), "elderly");
    await u.click(screen.getByRole("button", DECLINE));

    await screen.findByText(/Đã ghi nhận lựa chọn của bạn/);
    expect(bodies).toEqual([{ consent: false, region_code: null, audience_group: null, stats_consent: false }]);
  });

  it("từ chối không ảnh hưởng kết quả đang xem", async () => {
    const { u } = await openBlock();
    await u.click(screen.getByRole("button", DECLINE));
    await screen.findByText(/Đã ghi nhận lựa chọn của bạn/);
    expect(screen.getByText("Khớp với chiến dịch đã ghi nhận")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Giải thích" })).toBeInTheDocument();
  });

  it("lỗi mạng khi từ chối: Thử lại gửi lại consent=false", async () => {
    let calls = 0;
    server.use(
      http.post("*/api/reports/:reportId/contribute", () => {
        calls += 1;
        return calls === 1 ? HttpResponse.error() : undefined;
      }),
    );
    const bodies = recordContribute();
    const { u } = await openBlock();
    await u.click(screen.getByRole("button", DECLINE));
    const alert = await screen.findByRole("alert");
    await u.click(within(alert).getByRole("button", { name: "Thử lại" }));
    await screen.findByText(/Đã ghi nhận lựa chọn của bạn/);
    await waitFor(() => expect(bodies).toHaveLength(2));
    for (const body of bodies) expect(body).toEqual({ consent: false, region_code: null, audience_group: null, stats_consent: false });
  });
});
