import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";

import {
  DEMO_CONTRIBUTE_FAILING_REPORT_ID,
  DEMO_CONTRIBUTE_INVALID_REPORT_ID,
  DEMO_CONTRIBUTED_REPORT_ID,
  DEMO_REAL_REPORT_ID,
} from "@/mocks/assistant-handlers";
import { clearReporterToken, REPORTER_TOKEN_STORAGE_KEY } from "@/lib/reporter-token";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

import { AUDIENCE_GROUP_LABEL, RECEIVED_TEXT, STATS_CONSENT_LABEL, STATS_CONSENT_NEEDS_REGION_TEXT } from "./labels";

type Body = {
  consent: boolean;
  region_code?: string | null;
  audience_group?: string | null;
  stats_consent?: boolean;
  reporter_token?: string | null;
};

const MESSAGE_DEFAULT = "Đã tiếp nhận đóng góp. Dữ liệu chưa được xác minh và không được dùng cho thống kê công khai.";
const MESSAGE_STATS =
  "Đã tiếp nhận đóng góp. Đóng góp này có thể được tính vào thống kê tổng hợp công khai theo chiến dịch và tỉnh/thành, chỉ hiển thị khi có ít nhất 5 người báo cáo khác nhau. Dữ liệu chưa được xác minh.";
const TOKEN_FORMAT = /^[A-Za-z0-9_-]{16,64}$/;
const STATS_BOX = { name: STATS_CONSENT_LABEL };

beforeEach(() => {
  window.localStorage.clear();
  clearReporterToken();
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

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
    expect(within(block).getByText(/không công khai và không tự tạo chiến dịch mới/)).toBeInTheDocument();
    expect(within(block).getByText(/Mặc định đóng góp/)).toHaveTextContent(
      "Mặc định đóng góp không dùng cho thống kê công khai.",
    );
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
    expect(status).toHaveTextContent(MESSAGE_DEFAULT);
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

describe("Đóng góp ẩn danh: ô đồng ý thống kê riêng (D12)", () => {
  async function openForm() {
    const ctx = await openBlock();
    await ctx.u.click(screen.getByRole("button", AGREE));
    return ctx;
  }

  it("có nhãn, mặc định tắt, giải thích ngắn và liên kết mô tả bằng aria-describedby", async () => {
    await openForm();
    const box = screen.getByRole("checkbox", STATS_BOX);
    expect(box).not.toBeChecked();
    const describedBy = (box.getAttribute("aria-describedby") ?? "").split(" ");
    const description = describedBy
      .map((id) => document.getElementById(id)?.textContent ?? "")
      .join(" ");
    expect(description).toMatch(/ít nhất 5 người báo cáo khác nhau/);
    expect(description).toMatch(/mã ngẫu nhiên lưu trên thiết bị này/);
    expect(description).toMatch(/không phải tài khoản/);
    expect(description).toMatch(/không thu GPS hay địa chỉ/);
    expect(description).toMatch(/xóa mã trong phần Quyền riêng tư/);
  });

  it("vô hiệu khi chưa chọn tỉnh/thành, kèm lý do đọc được qua aria-describedby", async () => {
    await openForm();
    const box = screen.getByRole("checkbox", STATS_BOX);
    expect(box).toBeDisabled();
    const reason = screen.getByText(STATS_CONSENT_NEEDS_REGION_TEXT);
    expect(reason).toBeInTheDocument();
    expect(box.getAttribute("aria-describedby")).toContain(reason.id);
  });

  it("chọn tỉnh/thành thì ô dùng được và lý do biến mất; vẫn tắt", async () => {
    const { u } = await openForm();
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    const box = screen.getByRole("checkbox", STATS_BOX);
    expect(box).toBeEnabled();
    expect(box).not.toBeChecked();
    expect(screen.queryByText(STATS_CONSENT_NEEDS_REGION_TEXT)).not.toBeInTheDocument();
  });

  it("đang bật mà bỏ chọn tỉnh/thành thì tự tắt ô và vô hiệu lại", async () => {
    const bodies = recordContribute();
    const { u } = await openForm();
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    await u.click(screen.getByRole("checkbox", STATS_BOX));
    expect(screen.getByRole("checkbox", STATS_BOX)).toBeChecked();

    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "");
    const box = screen.getByRole("checkbox", STATS_BOX);
    expect(box).not.toBeChecked();
    expect(box).toBeDisabled();

    // Chọn lại tỉnh: ô vẫn tắt (không tự bật lại), gửi đi không có lời đồng ý thống kê và không tạo mã.
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    expect(screen.getByRole("checkbox", STATS_BOX)).not.toBeChecked();
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    await screen.findByRole("status");
    expect(bodies).toEqual([{ consent: true, region_code: "29", audience_group: null, stats_consent: false }]);
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBeNull();
  });

  it("không tạo mã khi chỉ vào trang, mở form hay bật ô rồi chưa gửi", async () => {
    const { u } = await openForm();
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBeNull();
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    await u.click(screen.getByRole("checkbox", STATS_BOX));
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBeNull();
  });

  it("bật ô + chọn tỉnh: body có stats_consent=true và reporter_token đúng định dạng, mã được lưu", async () => {
    const bodies = recordContribute();
    const { u } = await openForm();
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    await u.selectOptions(screen.getByLabelText(/Nhóm đối tượng/), "jobseeker");
    await u.click(screen.getByRole("checkbox", STATS_BOX));
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));

    const status = await screen.findByRole("status");
    expect(bodies).toHaveLength(1);
    const body = bodies[0]!;
    expect(body).toMatchObject({
      consent: true,
      region_code: "29",
      audience_group: "jobseeker",
      stats_consent: true,
    });
    expect(body.reporter_token).toMatch(TOKEN_FORMAT);
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBe(body.reporter_token);
    // Mã không xuất hiện ở bất kỳ chỗ nào trên màn hình hay trong URL.
    expect(document.body.textContent).not.toContain(body.reporter_token);
    expect(window.location.href).not.toContain(body.reporter_token!);
    expect(status).toHaveTextContent(MESSAGE_STATS);
  });

  it("lần đóng góp sau dùng lại đúng mã đã lưu", async () => {
    const bodies = recordContribute();
    const first = await openForm();
    await first.u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    await first.u.click(screen.getByRole("checkbox", STATS_BOX));
    await first.u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    await screen.findByRole("status");
    first.unmount();

    const second = await openBlock(DEMO_REAL_REPORT_ID);
    await second.u.click(screen.getByRole("button", AGREE));
    await second.u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "01");
    await second.u.click(screen.getByRole("checkbox", STATS_BOX));
    await second.u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    await waitFor(() => expect(bodies).toHaveLength(2));

    expect(bodies[0]!.reporter_token).toMatch(TOKEN_FORMAT);
    expect(bodies[1]!.reporter_token).toBe(bodies[0]!.reporter_token);
  });

  it("dùng lại mã hợp lệ đã có sẵn trong localStorage", async () => {
    const stored = "stored-token-0123456789";
    window.localStorage.setItem(REPORTER_TOKEN_STORAGE_KEY, stored);
    const bodies = recordContribute();
    const { u } = await openForm();
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    await u.click(screen.getByRole("checkbox", STATS_BOX));
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    await screen.findByRole("status");
    expect(bodies[0]!.reporter_token).toBe(stored);
  });

  it("không bật ô thống kê: body KHÔNG có mã và localStorage không có mã", async () => {
    const bodies = recordContribute();
    const { u } = await openForm();
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));

    expect(await screen.findByRole("status")).toHaveTextContent(MESSAGE_DEFAULT);
    expect(bodies).toEqual([{ consent: true, region_code: "29", audience_group: null, stats_consent: false }]);
    expect("reporter_token" in bodies[0]!).toBe(false);
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBeNull();
    expect(window.localStorage).toHaveLength(0);
  });

  it("bật rồi tắt ô trước khi gửi: không gửi mã, không tạo mã", async () => {
    const bodies = recordContribute();
    const { u } = await openForm();
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    await u.click(screen.getByRole("checkbox", STATS_BOX));
    await u.click(screen.getByRole("checkbox", STATS_BOX));
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    await screen.findByRole("status");
    expect("reporter_token" in bodies[0]!).toBe(false);
    expect(bodies[0]!.stats_consent).toBe(false);
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBeNull();
  });

  it("từ chối không tạo mã dù đã bật ô thống kê trong form", async () => {
    const bodies = recordContribute();
    const { u } = await openForm();
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    await u.click(screen.getByRole("checkbox", STATS_BOX));
    await u.click(screen.getByRole("button", DECLINE));
    await screen.findByText(/Đã ghi nhận lựa chọn của bạn/);
    expect(bodies).toEqual([{ consent: false, region_code: null, audience_group: null, stats_consent: false }]);
    expect(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY)).toBeNull();
  });

  it("localStorage ném lỗi vẫn gửi được, kèm mã trong bộ nhớ phiên", async () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });
    const bodies = recordContribute();
    const { u } = await openForm();
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    await u.click(screen.getByRole("checkbox", STATS_BOX));
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));

    expect(await screen.findByRole("status")).toHaveTextContent(MESSAGE_STATS);
    expect(bodies[0]).toMatchObject({ stats_consent: true });
    expect(bodies[0]!.reporter_token).toMatch(TOKEN_FORMAT);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("trình duyệt không có nguồn ngẫu nhiên an toàn: gửi với stats_consent=false, không mã", async () => {
    vi.stubGlobal("crypto", {});
    const bodies = recordContribute();
    const { u } = await openForm();
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    await u.click(screen.getByRole("checkbox", STATS_BOX));
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    await screen.findByRole("status");
    expect(bodies).toEqual([{ consent: true, region_code: "29", audience_group: null, stats_consent: false }]);
  });

  it("hiển thị nguyên văn message của máy chủ, không tự đoán", async () => {
    server.use(
      http.post("*/api/reports/:reportId/contribute", () =>
        HttpResponse.json({ status: "received", message: "Thông điệp riêng do máy chủ trả về." }),
      ),
    );
    const { u } = await openForm();
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    expect(await screen.findByRole("status")).toHaveTextContent(/^Thông điệp riêng do máy chủ trả về\.$/);
  });

  it("hiển thị thông điệp mặc định của máy chủ khi không bật thống kê (không có từ 'ca' hay 'vụ')", async () => {
    const { u } = await openForm();
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    const status = await screen.findByRole("status");
    expect(status).toHaveTextContent(MESSAGE_DEFAULT);
    expect(status.textContent).not.toMatch(/(?<!\p{L})(ca|vụ)(?!\p{L})/iu);
  });

  it("dùng thông điệp dự phòng khi máy chủ trả message rỗng", async () => {
    server.use(
      http.post("*/api/reports/:reportId/contribute", () => HttpResponse.json({ status: "received", message: "" })),
    );
    const { u } = await openForm();
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));
    expect(await screen.findByRole("status")).toHaveTextContent(RECEIVED_TEXT);
    expect(RECEIVED_TEXT).toBe(MESSAGE_DEFAULT);
  });

  it("lỗi mạng rồi Thử lại: gửi lại cùng body (cùng mã) và không tạo mã thứ hai", async () => {
    let calls = 0;
    server.use(
      http.post("*/api/reports/:reportId/contribute", () => {
        calls += 1;
        return calls === 1 ? HttpResponse.error() : undefined;
      }),
    );
    const bodies = recordContribute();
    const { u } = await openForm();
    await u.selectOptions(screen.getByLabelText(/Tỉnh\/thành/), "29");
    await u.click(screen.getByRole("checkbox", STATS_BOX));
    await u.click(screen.getByRole("button", { name: "Gửi đóng góp" }));

    const alert = await screen.findByRole("alert");
    await u.click(within(alert).getByRole("button", { name: "Thử lại" }));
    expect(await screen.findByText(MESSAGE_STATS)).toBeInTheDocument();
    expect(bodies).toHaveLength(2);
    expect(bodies[0]).toMatchObject({ consent: true, region_code: "29", stats_consent: true });
    expect(bodies[1]).toEqual(bodies[0]);
    expect(bodies[0]!.reporter_token).toBe(window.localStorage.getItem(REPORTER_TOKEN_STORAGE_KEY));
  });
});
