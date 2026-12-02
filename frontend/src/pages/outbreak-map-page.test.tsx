import errorInternal from "@examples/error_internal_error.json";
import errorNotFound from "@examples/error_not_found.json";
import { act, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { delay, http, HttpResponse } from "msw";

import { BUCKET_COLORS } from "@/components/outbreak-map/scale";
import { HIDDEN_HEADLINE, MAP_LIMITATION, REPORTERS_LABEL } from "@/components/outbreak-map/labels";
import { listRegions } from "@/data/regions";
import { outbreakSamples } from "@/mocks/outbreak-handlers";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

const FIRST = outbreakSamples[0]?.id ?? "";
const SECOND = outbreakSamples[1]?.id ?? "";
const PATH = `/o-dich/ban-do?campaign=${FIRST}&period=30d`;
const MAP = "*/api/outbreaks/map";
const REGION = "*/api/outbreaks/regions/:code";

type Counts = Record<string, number>;

/** Số liệu cố định: các tỉnh không có trong `counts` bị ẩn. `leaks` giả lập backend lỡ gửi số cho ô bị ẩn. */
function mapBody(counts: Counts, leaks: Counts = {}, period = "30d") {
  return {
    campaign_id: FIRST,
    campaign_title: "Chiến dịch thử",
    period,
    regions: listRegions().map((region) => {
      const count = counts[region.code];
      return count === undefined
        ? { code: region.code, name: region.name, reporter_count: leaks[region.code] ?? null, count_hidden: true }
        : { code: region.code, name: region.name, reporter_count: count, count_hidden: false };
    }),
    is_sample: true,
    note: "Ghi chú từ API: số liệu mẫu.",
  };
}

const BASE: Counts = { "23": 83, "11": 60, "29": 60, "07": 34 };

type Json = string | number | boolean | null;

function statsBody(code: string, patch: Record<string, Json> = {}): Record<string, Json> {
  const region = listRegions().find((item) => item.code === code);
  return {
    code,
    name: region?.name ?? code,
    campaign_id: FIRST,
    period: "30d",
    reporter_count: 42,
    report_total: 57,
    last_reported_on: "2026-11-27",
    count_hidden: false,
    is_sample: true,
    note: "Dữ liệu mẫu. Số liệu tổng hợp, không chứa thông tin cá nhân.",
    ...patch,
  };
}

function mockMap(counts: Counts = BASE, leaks: Counts = {}) {
  const calls: URLSearchParams[] = [];
  server.use(
    http.get(MAP, ({ request }) => {
      const url = new URL(request.url);
      calls.push(url.searchParams);
      return HttpResponse.json(mapBody(counts, leaks, url.searchParams.get("period") ?? "30d"));
    }),
  );
  return calls;
}

function mockRegion(build: (code: string, params: URLSearchParams) => Record<string, Json>) {
  const calls: { code: string; params: URLSearchParams }[] = [];
  server.use(
    http.get(REGION, ({ request, params }) => {
      const url = new URL(request.url);
      const code = String(params.code);
      calls.push({ code, params: url.searchParams });
      return HttpResponse.json(build(code, url.searchParams));
    }),
  );
  return calls;
}

const mapGroup = () => screen.getByRole("group", { name: /Bản đồ Việt Nam/ });
const mapButton = (name: string) => within(mapGroup()).getByRole("button", { name });

async function openMap(path = PATH) {
  const user = userEvent.setup();
  const view = renderRoute(path);
  await screen.findByRole("group", { name: /Bản đồ Việt Nam/ });
  return { user, ...view };
}

const card = (name: string) => screen.findByRole("region", { name: `Thông tin ${name}` });

describe("Bản đồ Ổ dịch", () => {
  // Trang bản đồ tải lười. Nạp trước để lần biên dịch đầu không làm quá hạn findBy.
  beforeAll(async () => {
    await import("@/pages/outbreak-map-page");
  });

  afterEach(() => {
    Reflect.deleteProperty(window, "matchMedia");
  });

  describe("hiển thị", () => {
    it("có đúng một h1, 34 tỉnh là nút, chú giải, badge dữ liệu mẫu, ghi chú API và ghi chú giới hạn", async () => {
      mockMap();
      await openMap();
      expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
      expect(screen.getByRole("heading", { level: 1, name: "Bản đồ ổ dịch" })).toBeInTheDocument();
      expect(within(mapGroup()).getAllByRole("button")).toHaveLength(34);
      expect(screen.getByRole("group", { name: "Chú giải bản đồ" })).toBeInTheDocument();
      expect(screen.getByTestId("legend-scale").children).toHaveLength(5);
      expect(screen.getByTestId("legend-hidden")).toHaveTextContent("Chưa đủ dữ liệu");
      expect(screen.getAllByText("Dữ liệu mẫu").length).toBeGreaterThan(0);
      expect(screen.getByText("Ghi chú từ API: số liệu mẫu.")).toBeInTheDocument();
      expect(screen.getByText(MAP_LIMITATION)).toBeInTheDocument();
      expect(screen.getByText(/Chiến dịch thử/)).toBeInTheDocument();
    });

    it("tô màu theo thang 5 bậc cho tỉnh đang hiện và nền gạch chéo cho tỉnh bị ẩn", async () => {
      mockMap();
      await openMap();
      const svg = mapGroup();
      const faces = [...svg.querySelectorAll('path[stroke="#0b0b12"]')];
      expect(faces).toHaveLength(34);
      const hatched = faces.filter((face) => face.getAttribute("fill")?.startsWith("url(#"));
      expect(hatched).toHaveLength(30);
      expect(svg.querySelector("pattern")).not.toBeNull();
      const colored = faces.filter((face) => !face.getAttribute("fill")?.startsWith("url(#"));
      expect(colored).toHaveLength(4);
      for (const face of colored) expect(BUCKET_COLORS).toContain(face.getAttribute("fill"));
      // 83 cao nhất, 34 thấp nhất: nhạt nhất và đậm nhất khác nhau.
      expect(new Set(colored.map((face) => face.getAttribute("fill"))).size).toBeGreaterThan(1);
    });

    it("aria-label của tỉnh chỉ có tên, không có số, không có title hay data-* khác ngoài mã", async () => {
      mockMap();
      await openMap();
      for (const button of within(mapGroup()).getAllByRole("button")) {
        expect(button.getAttribute("aria-label")).toMatch(/^[^\d]+$/);
        expect(button).not.toHaveAttribute("title");
        const dataAttributes = button.getAttributeNames().filter((name) => name.startsWith("data-"));
        expect(dataAttributes).toEqual(["data-region-code"]);
        expect(button).toHaveAttribute("tabindex", "0");
      }
      expect(mapGroup().querySelector("title")).toBeNull();
    });

    it("mặc định chọn chiến dịch đầu danh sách và kỳ 30 ngày khi URL không có tham số", async () => {
      const calls = mockMap();
      await openMap("/o-dich/ban-do");
      expect(screen.getByLabelText("Chiến dịch")).toHaveValue(FIRST);
      expect(screen.getByRole("radio", { name: "30 ngày" })).toBeChecked();
      expect(calls[0]?.get("campaign_id")).toBe(FIRST);
      expect(calls[0]?.get("period")).toBe("30d");
    });

    it("kỳ sai trên URL quay về 30 ngày, kỳ hợp lệ được giữ", async () => {
      mockMap();
      const first = await openMap(`/o-dich/ban-do?campaign=${FIRST}&period=bogus`);
      expect(screen.getByRole("radio", { name: "30 ngày" })).toBeChecked();
      first.unmount();
      await openMap(`/o-dich/ban-do?campaign=${FIRST}&period=90d`);
      expect(screen.getByRole("radio", { name: "90 ngày" })).toBeChecked();
    });

    it("có nhóm radio kỳ và ô chọn chiến dịch có nhãn tiếng Việt", async () => {
      mockMap();
      await openMap();
      const group = screen.getByRole("group", { name: "Khoảng thời gian" });
      expect(within(group).getAllByRole("radio").map((radio) => radio.getAttribute("value"))).toEqual([
        "7d",
        "30d",
        "90d",
        "all",
      ]);
      expect(screen.getByRole("combobox", { name: "Chiến dịch" })).toBeInTheDocument();
    });
  });

  describe("bảng xếp hạng", () => {
    it("xếp giảm dần, hòa cùng hạng, kèm hạng", async () => {
      mockMap();
      await openMap();
      const rows = within(screen.getByRole("table")).getAllByRole("row").slice(1);
      const text = rows.map((row) => within(row).getAllByRole("cell").map((cell) => cell.textContent));
      const names = rows.map((row) => within(row).getByRole("rowheader").textContent);
      expect(names).toEqual(["Khánh Hòa", "Lạng Sơn", "TP. Hồ Chí Minh", "Cao Bằng"]);
      expect(text).toEqual([
        ["1", "83"],
        ["2", "60"],
        ["2", "60"],
        ["4", "34"],
      ]);
    });

    it("phần Chưa đủ dữ liệu chỉ liệt kê tên các tỉnh bị ẩn, không có số", async () => {
      mockMap();
      await openMap();
      const list = screen.getByTestId("ranking-hidden-list");
      expect(within(list).getAllByRole("listitem")).toHaveLength(30);
      expect(within(list).getByText("Hà Nội")).toBeInTheDocument();
      expect(list.textContent ?? "").not.toMatch(/\d/);
      expect(within(screen.getByRole("table")).queryByText("Hà Nội")).not.toBeInTheDocument();
    });

    it("chọn một dòng mở cùng thẻ chi tiết và đồng bộ lựa chọn với bản đồ", async () => {
      mockMap();
      mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      const table = screen.getByRole("table");
      await user.click(within(table).getByRole("button", { name: "Khánh Hòa" }));
      expect(await card("Khánh Hòa")).toBeInTheDocument();
      expect(mapButton("Khánh Hòa")).toHaveAttribute("aria-pressed", "true");
      expect(within(table).getByRole("button", { name: "Khánh Hòa" })).toHaveAttribute("aria-pressed", "true");
      await user.click(within(table).getByRole("button", { name: "Khánh Hòa" }));
      expect(screen.queryByTestId("region-card")).not.toBeInTheDocument();
    });

    it("không có tỉnh nào hiện số thì nói rõ, không có bảng", async () => {
      mockMap({});
      await openMap();
      expect(screen.queryByRole("table")).not.toBeInTheDocument();
      const ranking = screen.getByRole("region", { name: "Bảng xếp hạng" });
      expect(within(ranking).getByText(/Chưa có tỉnh\/thành nào đủ dữ liệu/)).toBeInTheDocument();
      expect(screen.getByTestId("legend-scale")).toBeInTheDocument();
    });
  });

  describe("tương tác", () => {
    it("rê chuột chỉ hiện tooltip có tên tỉnh, tuyệt đối không có số", async () => {
      mockMap();
      const { user } = await openMap();
      await user.hover(mapButton("Lạng Sơn"));
      const tooltip = await screen.findByTestId("region-tooltip");
      expect(tooltip.textContent).toBe("Lạng Sơn");
      await user.unhover(mapButton("Lạng Sơn"));
      expect(screen.queryByTestId("region-tooltip")).not.toBeInTheDocument();
      await user.hover(mapButton("Hà Nội"));
      expect((await screen.findByTestId("region-tooltip")).textContent).toBe("Hà Nội");
    });

    it("bấm tỉnh mở thẻ có số đúng, bấm lại thì đóng", async () => {
      mockMap();
      mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      await user.click(mapButton("TP. Hồ Chí Minh"));
      const region = await card("TP. Hồ Chí Minh");
      expect(within(region).getByRole("heading", { level: 3, name: "TP. Hồ Chí Minh" })).toBeInTheDocument();
      expect(await within(region).findByText("57")).toBeInTheDocument();
      expect(within(region).getByText(REPORTERS_LABEL)).toBeInTheDocument();
      expect(within(region).getByText("Lượt báo cáo hệ thống ghi nhận")).toBeInTheDocument();
      expect(within(region).getByText("42")).toBeInTheDocument();
      expect(within(region).getByText("30 ngày gần nhất")).toBeInTheDocument();
      expect(within(region).getByText("Thời điểm ghi nhận gần nhất")).toBeInTheDocument();
      expect(within(region).getByText("27/11/2026")).toBeInTheDocument();
      expect(within(region).getByText("Dữ liệu mẫu")).toBeInTheDocument();
      expect(mapButton("TP. Hồ Chí Minh")).toHaveAttribute("aria-pressed", "true");
      expect(screen.getByTestId("leader-line")).toBeInTheDocument();
      await user.click(mapButton("TP. Hồ Chí Minh"));
      expect(screen.queryByTestId("region-card")).not.toBeInTheDocument();
      expect(mapButton("TP. Hồ Chí Minh")).toHaveAttribute("aria-pressed", "false");
    });

    it("kỳ 'Tất cả' được diễn đạt thành chữ trong thẻ", async () => {
      mockMap();
      mockRegion((code) => statsBody(code, { period: "all" }));
      const { user } = await openMap(`/o-dich/ban-do?campaign=${FIRST}&period=all`);
      await user.click(mapButton("Lạng Sơn"));
      const region = await card("Lạng Sơn");
      expect(await within(region).findByText("Toàn bộ thời gian có dữ liệu")).toBeInTheDocument();
    });

    it("chỉ gọi /regions/{code} khi người dùng chọn tỉnh, kèm đúng chiến dịch và kỳ", async () => {
      mockMap();
      const calls = mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      expect(calls).toHaveLength(0);
      await user.click(mapButton("Cao Bằng"));
      await card("Cao Bằng");
      await waitFor(() => expect(calls).toHaveLength(1));
      expect(calls[0]?.code).toBe("07");
      expect(calls[0]?.params.get("campaign_id")).toBe(FIRST);
      expect(calls[0]?.params.get("period")).toBe("30d");
    });

    it("phím Esc đóng thẻ", async () => {
      mockMap();
      mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      await user.click(mapButton("Lạng Sơn"));
      await card("Lạng Sơn");
      await user.keyboard("{Escape}");
      expect(screen.queryByTestId("region-card")).not.toBeInTheDocument();
    });

    it("nút đóng đóng thẻ và trả focus về tỉnh đã mở", async () => {
      mockMap();
      mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      await user.click(mapButton("Lạng Sơn"));
      const region = await card("Lạng Sơn");
      await user.click(within(region).getByRole("button", { name: "Đóng thông tin Lạng Sơn" }));
      expect(screen.queryByTestId("region-card")).not.toBeInTheDocument();
      expect(mapButton("Lạng Sơn")).toHaveFocus();
    });

    it("bàn phím: Enter và Space chọn tỉnh đang focus, Esc bỏ chọn", async () => {
      mockMap();
      mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      const province = mapButton("Khánh Hòa");
      act(() => province.focus());
      expect(province).toHaveFocus();
      await user.keyboard("{Enter}");
      expect(await card("Khánh Hòa")).toBeInTheDocument();
      expect(province).toHaveAttribute("aria-pressed", "true");
      await user.keyboard("{Escape}");
      expect(screen.queryByTestId("region-card")).not.toBeInTheDocument();
      await user.keyboard(" ");
      expect(await card("Khánh Hòa")).toBeInTheDocument();
      await user.keyboard(" ");
      expect(screen.queryByTestId("region-card")).not.toBeInTheDocument();
    });

    it("chọn tỉnh khác thì thẻ chuyển sang tỉnh đó", async () => {
      mockMap();
      mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      await user.click(mapButton("Lạng Sơn"));
      await card("Lạng Sơn");
      await user.click(mapButton("Cao Bằng"));
      await card("Cao Bằng");
      expect(screen.queryByRole("region", { name: "Thông tin Lạng Sơn" })).not.toBeInTheDocument();
      expect(mapButton("Lạng Sơn")).toHaveAttribute("aria-pressed", "false");
    });

    it("vùng aria-live đọc ra khi mở thẻ", async () => {
      mockMap();
      mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      const live = screen.getByTestId("region-announcement");
      expect(live).toHaveAttribute("aria-live", "polite");
      expect(live).toHaveTextContent("");
      await user.click(mapButton("TP. Hồ Chí Minh"));
      await waitFor(() =>
        expect(live).toHaveTextContent(
          "TP. Hồ Chí Minh: 42 người báo cáo khác nhau (ước tính theo thiết bị), 57 lượt báo cáo hệ thống ghi nhận, 30 ngày gần nhất.",
        ),
      );
    });
  });

  describe("đổi bộ lọc", () => {
    it("đổi kỳ gọi lại API đúng period, cập nhật URL và đóng thẻ đang mở", async () => {
      const calls = mockMap();
      mockRegion((code) => statsBody(code));
      const { user, router } = await openMap();
      await user.click(mapButton("Lạng Sơn"));
      await card("Lạng Sơn");
      await user.click(screen.getByRole("radio", { name: "7 ngày" }));
      await waitFor(() => expect(calls.at(-1)?.get("period")).toBe("7d"));
      expect(screen.queryByTestId("region-card")).not.toBeInTheDocument();
      expect(router.state.location.search).toContain("period=7d");
      expect(router.state.location.search).toContain(`campaign=${FIRST}`);
      expect(screen.getByRole("radio", { name: "7 ngày" })).toBeChecked();
      await user.click(screen.getByRole("radio", { name: "Tất cả" }));
      await waitFor(() => expect(calls.at(-1)?.get("period")).toBe("all"));
    });

    it("chọn lại tỉnh sau khi đổi kỳ thì gọi stats với kỳ mới", async () => {
      mockMap();
      const calls = mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      await user.click(screen.getByRole("radio", { name: "90 ngày" }));
      await waitFor(() => expect(screen.getByRole("radio", { name: "90 ngày" })).toBeChecked());
      await user.click(mapButton("Lạng Sơn"));
      await card("Lạng Sơn");
      await waitFor(() => expect(calls.at(-1)?.params.get("period")).toBe("90d"));
    });

    it("đổi chiến dịch gọi lại API với campaign_id mới và đóng thẻ", async () => {
      const calls = mockMap();
      mockRegion((code) => statsBody(code));
      const { user, router } = await openMap();
      await user.click(mapButton("Lạng Sơn"));
      await card("Lạng Sơn");
      await user.selectOptions(screen.getByLabelText("Chiến dịch"), SECOND);
      await waitFor(() => expect(calls.at(-1)?.get("campaign_id")).toBe(SECOND));
      expect(screen.queryByTestId("region-card")).not.toBeInTheDocument();
      expect(router.state.location.search).toContain(`campaign=${SECOND}`);
      expect(router.state.location.search).toContain("period=30d");
    });

    it("chiến dịch trên URL không có trong danh sách vẫn được chọn và hiện tên từ bản đồ", async () => {
      mockMap();
      await openMap("/o-dich/ban-do?campaign=ngoai-danh-sach&period=30d");
      const select = screen.getByLabelText("Chiến dịch");
      expect(select).toHaveValue("ngoai-danh-sach");
      expect(within(select).getByRole("option", { name: "Chiến dịch thử" })).toBeInTheDocument();
    });
  });

  describe("ô bị ẩn", () => {
    it("thẻ chỉ có thông điệp Chưa đủ dữ liệu, DOM không chứa số của ô đó dù API lỡ gửi", async () => {
      // Backend lỗi: gửi số cho ô bị ẩn ở cả bản đồ và chi tiết. Client không được hiện.
      mockMap(BASE, { "01": 7777 });
      mockRegion((code) =>
        code === "01"
          ? statsBody(code, {
              count_hidden: true,
              reporter_count: 7777,
              report_total: 8888,
              last_reported_on: "2026-11-30",
            })
          : statsBody(code),
      );
      const { user } = await openMap();
      await user.hover(mapButton("Hà Nội"));
      await user.click(mapButton("Hà Nội"));
      const region = await card("Hà Nội");
      expect(await within(region).findByText(HIDDEN_HEADLINE)).toBeInTheDocument();
      expect(within(region).getByText(/ít nhất 5 người báo cáo khác nhau/)).toBeInTheDocument();
      expect(within(region).queryByText(REPORTERS_LABEL)).not.toBeInTheDocument();
      expect(within(region).queryByText("Lượt báo cáo hệ thống ghi nhận")).not.toBeInTheDocument();
      expect(within(region).queryByText("Thời điểm ghi nhận gần nhất")).not.toBeInTheDocument();
      expect(region.querySelector('[data-count-hidden="true"]')).not.toBeNull();

      const html = document.body.innerHTML;
      for (const leaked of ["7777", "8888", "30/11/2026", "2026-11-30"]) expect(html).not.toContain(leaked);
      for (const element of document.querySelectorAll("*")) {
        for (const name of element.getAttributeNames()) {
          expect(element.getAttribute(name)).not.toContain("7777");
        }
      }
    });
  });

  describe("trạng thái tải, lỗi và trống", () => {
    it("hiện trạng thái đang tải rồi hiện bản đồ", async () => {
      server.use(
        http.get(MAP, async () => {
          await delay(200);
          return HttpResponse.json(mapBody(BASE));
        }),
      );
      renderRoute(PATH);
      expect(await screen.findByText("Đang tải bản đồ…")).toBeInTheDocument();
      expect(await screen.findByRole("group", { name: /Bản đồ Việt Nam/ })).toBeInTheDocument();
    });

    it("lỗi máy chủ hiện thông báo kèm nút Thử lại, bấm thử lại thì tải được", async () => {
      server.use(http.get(MAP, () => HttpResponse.json(errorInternal, { status: 500 })));
      const user = userEvent.setup();
      renderRoute(PATH);
      const alert = await screen.findByRole("alert");
      expect(within(alert).getByText("Không tải được bản đồ")).toBeInTheDocument();
      mockMap();
      await user.click(within(alert).getByRole("button", { name: "Thử lại" }));
      expect(await screen.findByRole("group", { name: /Bản đồ Việt Nam/ })).toBeInTheDocument();
    });

    it("chiến dịch không tồn tại (404) hiện trạng thái trống có hướng dẫn, vẫn còn ô chọn chiến dịch", async () => {
      server.use(http.get(MAP, () => HttpResponse.json(errorNotFound, { status: 404 })));
      renderRoute(PATH);
      expect(await screen.findByText("Không tìm thấy chiến dịch này")).toBeInTheDocument();
      expect(screen.getByLabelText("Chiến dịch")).toBeInTheDocument();
      expect(screen.queryByRole("group", { name: /Bản đồ Việt Nam/ })).not.toBeInTheDocument();
    });

    it("danh sách chiến dịch rỗng hiện trạng thái trống có hướng dẫn và liên kết về Danh sách", async () => {
      server.use(
        http.get("*/api/outbreaks", () => HttpResponse.json({ items: [], total: 0, page: 1, page_size: 100 })),
      );
      renderRoute("/o-dich/ban-do");
      expect(await screen.findByText("Chưa có chiến dịch nào để hiển thị trên bản đồ")).toBeInTheDocument();
      expect(screen.getByRole("link", { name: "Xem danh sách Ổ dịch" })).toHaveAttribute("href", "/o-dich");
      expect(screen.queryByRole("group", { name: /Bản đồ Việt Nam/ })).not.toBeInTheDocument();
    });

    it("không tải được danh sách chiến dịch thì báo lỗi", async () => {
      server.use(http.get("*/api/outbreaks", () => HttpResponse.json(errorInternal, { status: 500 })));
      renderRoute("/o-dich/ban-do");
      expect(await screen.findByText("Không tải được danh sách chiến dịch")).toBeInTheDocument();
    });

    it("thẻ có trạng thái đang tải số liệu của tỉnh", async () => {
      mockMap();
      server.use(
        http.get(REGION, async ({ params }) => {
          await delay(200);
          return HttpResponse.json(statsBody(String(params.code)));
        }),
      );
      const { user } = await openMap();
      await user.click(mapButton("Lạng Sơn"));
      const region = await card("Lạng Sơn");
      expect(within(region).getByText("Đang tải số liệu…")).toBeInTheDocument();
      expect(await within(region).findByText("57")).toBeInTheDocument();
    });

    it("thẻ báo lỗi khi không tải được số liệu của tỉnh, bấm Thử lại thì có số", async () => {
      mockMap();
      server.use(http.get(REGION, () => HttpResponse.json(errorInternal, { status: 500 })));
      const { user } = await openMap();
      await user.click(mapButton("Lạng Sơn"));
      const region = await card("Lạng Sơn");
      const alert = await within(region).findByRole("alert");
      mockRegion((code) => statsBody(code));
      await user.click(within(alert).getByRole("button", { name: "Thử lại" }));
      expect(await within(region).findByText("57")).toBeInTheDocument();
    });

    it("tỉnh không có trong dữ liệu bản đồ vẫn vẽ nền gạch chéo, không làm hỏng trang", async () => {
      server.use(
        http.get(MAP, () =>
          HttpResponse.json({ ...mapBody(BASE), regions: mapBody(BASE).regions.filter((item) => item.code !== "01") }),
        ),
      );
      await openMap();
      expect(within(mapGroup()).getAllByRole("button")).toHaveLength(34);
      expect(within(screen.getByTestId("ranking-hidden-list")).getByText("Hà Nội")).toBeInTheDocument();
    });
  });

  describe("mobile (dưới 768px)", () => {
    function mockMobile() {
      Object.defineProperty(window, "matchMedia", {
        configurable: true,
        writable: true,
        value: (query: string) => ({
          matches: query.includes("max-width: 767px"),
          media: query,
          onchange: null,
          addEventListener: () => {},
          removeEventListener: () => {},
          addListener: () => {},
          removeListener: () => {},
          dispatchEvent: () => false,
        }),
      });
    }

    it("dùng panel cố định phía dưới, không dùng thẻ nổi và đường nối", async () => {
      mockMobile();
      mockMap();
      mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      await user.click(mapButton("TP. Hồ Chí Minh"));
      const sheet = await screen.findByTestId("region-sheet");
      expect(await within(sheet).findByText("57")).toBeInTheDocument();
      expect(within(sheet).getByRole("heading", { level: 3, name: "TP. Hồ Chí Minh" })).toBeInTheDocument();
      expect(sheet.className).toContain("fixed");
      expect(sheet.className).toContain("bottom-0");
      expect(screen.queryByTestId("region-card")).not.toBeInTheDocument();
      expect(screen.queryByTestId("leader-line")).not.toBeInTheDocument();
    });

    it("đóng panel bằng nút đóng và bằng Esc", async () => {
      mockMobile();
      mockMap();
      mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      await user.click(mapButton("Lạng Sơn"));
      const sheet = await screen.findByTestId("region-sheet");
      await user.click(within(sheet).getByRole("button", { name: "Đóng thông tin Lạng Sơn" }));
      expect(screen.queryByTestId("region-sheet")).not.toBeInTheDocument();
      await user.click(mapButton("Lạng Sơn"));
      await screen.findByTestId("region-sheet");
      await user.keyboard("{Escape}");
      expect(screen.queryByTestId("region-sheet")).not.toBeInTheDocument();
    });

    it("ô bị ẩn trên mobile cũng chỉ có thông điệp Chưa đủ dữ liệu", async () => {
      mockMobile();
      mockMap();
      mockRegion((code) =>
        statsBody(code, { count_hidden: true, reporter_count: null, report_total: null, last_reported_on: null }),
      );
      const { user } = await openMap();
      await user.click(mapButton("Hà Nội"));
      const sheet = await screen.findByTestId("region-sheet");
      expect(await within(sheet).findByText(HIDDEN_HEADLINE)).toBeInTheDocument();
    });

    it("có nút chuyển Bản đồ và Bảng xếp hạng, chọn dòng ở bảng vẫn mở panel", async () => {
      mockMobile();
      mockMap();
      mockRegion((code) => statsBody(code));
      const { user } = await openMap();
      const switcher = screen.getByRole("group", { name: "Cách xem" });
      expect(within(switcher).getByRole("button", { name: "Bản đồ" })).toHaveAttribute("aria-pressed", "true");
      await user.click(within(switcher).getByRole("button", { name: "Bảng xếp hạng" }));
      expect(within(switcher).getByRole("button", { name: "Bảng xếp hạng" })).toHaveAttribute("aria-pressed", "true");
      await user.click(within(screen.getByRole("table")).getByRole("button", { name: "Khánh Hòa" }));
      expect(await screen.findByTestId("region-sheet")).toBeInTheDocument();
    });
  });
});