import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";

import { DEMO_REAL_REPORT_ID } from "@/mocks/assistant-handlers";
import { renderRoute } from "@/test/render";
import { server } from "@/test/server";

import { ASSISTANT_HEADING, NOT_GROUNDED_WARNING, SUGGESTED_QUESTIONS } from "./chat-text";

type Body = { session_id?: string | null; report_id?: string | null; campaign_id?: string | null; message: string };

const user = () => userEvent.setup();

/** Ghi lại body mỗi yêu cầu chat rồi để handler kịch bản trong `assistant-handlers.ts` trả lời. */
function recordChat() {
  const bodies: Body[] = [];
  server.use(
    http.post("*/api/assistant/chat", async ({ request }) => {
      bodies.push((await request.clone().json()) as Body);
      return undefined;
    }),
  );
  return bodies;
}

async function openAssistant() {
  const u = user();
  const view = renderRoute(`/phan-tich/${DEMO_REAL_REPORT_ID}`);
  await screen.findByRole("heading", { name: ASSISTANT_HEADING });
  await u.click(screen.getByRole("button", { name: "Mở khung chat" }));
  return { u, ...view };
}

async function ask(u: ReturnType<typeof user>, text: string) {
  await u.type(screen.getByRole("textbox", { name: "Câu hỏi của bạn" }), text);
  await u.click(screen.getByRole("button", { name: "Gửi" }));
}

const log = () => screen.getByRole("log", { name: "Cuộc trò chuyện với trợ lý" });

beforeEach(() => {
  // jsdom không có scrollIntoView; `scrollToAnchor` gọi hàm này.
  Element.prototype.scrollIntoView = vi.fn();
});

describe("Trợ lý hỏi đáp: mở và đóng", () => {
  it("không tự mở, có aria-expanded và mở đóng bằng một nút", async () => {
    const u = user();
    renderRoute(`/phan-tich/${DEMO_REAL_REPORT_ID}`);
    const toggle = await screen.findByRole("button", { name: "Mở khung chat" });
    expect(toggle).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByRole("log")).not.toBeInTheDocument();

    await u.click(toggle);
    expect(screen.getByRole("button", { name: "Đóng khung chat" })).toHaveAttribute("aria-expanded", "true");
    expect(log()).toHaveAttribute("aria-live", "polite");
    expect(screen.getByText("Cuộc trò chuyện chỉ hiển thị trong lần xem này.")).toBeInTheDocument();
    expect(
      screen.getByText("Bài kiến thức chỉ hướng dẫn chung. Hãy xác minh riêng thông tin trong báo cáo."),
    ).toBeInTheDocument();

    await u.click(screen.getByRole("button", { name: "Đóng khung chat" }));
    expect(screen.queryByRole("log")).not.toBeInTheDocument();
  });

  it("đóng rồi mở lại vẫn giữ cuộc trò chuyện của lần xem này", async () => {
    const { u } = await openAssistant();
    await ask(u, "Tôi có cần chuyển tiền không?");
    await within(log()).findByText(/Không nên chuyển tiền/);
    await u.click(screen.getByRole("button", { name: "Đóng khung chat" }));
    await u.click(screen.getByRole("button", { name: "Mở khung chat" }));
    expect(within(log()).getByText(/Không nên chuyển tiền/)).toBeInTheDocument();
  });
});

describe("Trợ lý hỏi đáp: gửi tin và trích dẫn", () => {
  it("gửi tin của người dùng tới đúng báo cáo, không gửi campaign_id và session_id lần đầu", async () => {
    const bodies = recordChat();
    const { u } = await openAssistant();
    await ask(u, "Tôi có cần chuyển tiền không?");

    expect(await within(log()).findByText(/Không nên chuyển tiền/)).toBeInTheDocument();
    expect(within(log()).getByText("Tôi có cần chuyển tiền không?")).toBeInTheDocument();
    expect(bodies).toHaveLength(1);
    expect(bodies[0]).toEqual({ report_id: DEMO_REAL_REPORT_ID, message: "Tôi có cần chuyển tiền không?" });
  });

  it("dùng lại session_id của máy chủ ở các lượt sau", async () => {
    const bodies = recordChat();
    const { u } = await openAssistant();
    await ask(u, "Câu thứ nhất");
    await within(log()).findByText(/Không nên chuyển tiền/);
    await ask(u, "Câu thứ hai");
    await waitFor(() => expect(bodies).toHaveLength(2));

    expect(bodies[0]?.session_id).toBeUndefined();
    expect(bodies[1]?.session_id).toMatch(/^sess_mock_\d+$/);
    expect(bodies[1]?.report_id).toBe(DEMO_REAL_REPORT_ID);
  });

  it("trích dẫn hiện dưới câu trả lời kèm snippet; campaign là liên kết nội bộ /o-dich/...", async () => {
    const { u } = await openAssistant();
    await ask(u, "Tôi có cần chuyển tiền không?");
    await within(log()).findByText(/Không nên chuyển tiền/);

    const evidence = within(log()).getByRole("link", { name: /Xem bằng chứng trong báo cáo/ });
    expect(evidence).toHaveTextContent("Nạp 500.000 đ vào tài khoản 999912345678");
    const campaign = within(log()).getByRole("link", { name: /Xem chiến dịch/ });
    expect(campaign).toHaveAttribute("href", "/o-dich/cv-don-hang-nhanh");
    expect(campaign).toHaveTextContent("Lừa cộng tác viên đẩy đơn hàng");
    // Không có liên kết ra ngoài ứng dụng trong khung chat.
    for (const link of within(log()).getAllByRole("link")) expect(link.getAttribute("href")).not.toMatch(/^https?:/);
  });

  it("bấm trích dẫn evidence_span cuộn và chuyển focus tới khối văn bản bằng chứng", async () => {
    const { u } = await openAssistant();
    await ask(u, "Tôi có cần chuyển tiền không?");
    await within(log()).findByText(/Không nên chuyển tiền/);

    await u.click(within(log()).getByRole("link", { name: /Xem bằng chứng trong báo cáo/ }));
    const target = document.getElementById("bang-chung-chu-ev_text_01");
    expect(target).not.toBeNull();
    expect(target).toContainElement(screen.getByText("Nạp 500.000 đ", { exact: false, selector: "mark" }));
    expect(document.activeElement).toBe(target);
    expect(Element.prototype.scrollIntoView).toHaveBeenCalled();
  });

  it("bấm trích dẫn trỏ tới ảnh sẽ cuộn tới ảnh trong mục 'Ảnh đã gửi'", async () => {
    const { u } = await openAssistant();
    await ask(u, "Xem image giúp tôi");
    await u.click(await within(log()).findByRole("link", { name: /Xem bằng chứng trong báo cáo/ }));
    const target = document.getElementById("bang-chung-anh-ev_img_01");
    expect(target).not.toBeNull();
    expect(document.activeElement).toBe(target);
  });

  it("trích dẫn evidence_span có ref là report_id cuộn tới phần tóm tắt kết quả", async () => {
    const { u } = await openAssistant();
    await ask(u, "Cho tôi reportref");
    await u.click(await within(log()).findByRole("link", { name: /Xem bằng chứng trong báo cáo/ }));
    expect(document.activeElement?.id).toBe("ket-qua-tom-tat");
  });

  it("mở đúng mục bài viết và bỏ nhãn ghép", async () => {
    server.use(
      http.post("*/api/assistant/chat", () =>
        HttpResponse.json({
          session_id: "s1",
          reply: "Cẩn trọng [E1, K2].",
          citations: [{ kind: "knowledge", ref: "phishing#muc-cach-xac-minh", snippet: "Kiểm tra nguồn" }],
          is_grounded: true,
        }),
      ),
    );
    const { u } = await openAssistant();
    await ask(u, "Cách xác minh?");
    const item = await within(log()).findByText("Kiểm tra nguồn");
    expect(item.closest("a")).toHaveAttribute("href", "/kien-thuc/phishing#muc-cach-xac-minh");
    expect(within(log()).getByText("Cẩn trọng.")).toBeInTheDocument();
  });

  it("giữ một nguồn K trong ba nguồn đầu và mở đủ E/C/K đúng thứ tự", async () => {
    const citations = [
      { kind: "evidence_span", ref: "e1", snippet: "Bằng chứng đầu" },
      { kind: "campaign", ref: "c1", snippet: "Chiến dịch mẫu" },
      { kind: "evidence_span", ref: "e2", snippet: "Bằng chứng sau" },
      ...["Hỗ trợ kỹ thuật và định danh", "Cảnh báo và đe dọa pháp lý"].map((detail) => ({
        kind: "knowledge",
        ref: "mao-danh-ngan-hang-co-quan#muc-kich-ban-thuong-gap",
        snippet: "Mạo danh ngân hàng — Kịch bản thường gặp\n" + detail,
      })),
    ];
    server.use(
      http.post("*/api/assistant/chat", () =>
        HttpResponse.json({ session_id: "s1", reply: "Kiểm tra [E1, C1, K1].", citations, is_grounded: true }),
      ),
    );
    const { u } = await openAssistant();
    await ask(u, "Dấu hiệu?");
    const view = within(log());
    await view.findByText("Mạo danh ngân hàng — Kịch bản thường gặp");
    expect(view.getByText("Hỗ trợ kỹ thuật và định danh")).toBeInTheDocument();
    expect(view.queryByText("Bằng chứng sau")).toBeNull();
    await u.click(view.getByRole("button", { name: "Xem thêm 2 căn cứ" }));
    expect(view.getByText("Bằng chứng sau")).toBeInTheDocument();
    expect(view.getByText("Cảnh báo và đe dọa pháp lý")).toBeInTheDocument();
    expect(view.getAllByRole("link", { name: /Mạo danh ngân hàng/ })).toHaveLength(2);
  });

  it("trích dẫn knowledge cũ thiếu anchor vẫn hiển thị chữ", async () => {
    const { u } = await openAssistant();
    await ask(u, "Cho tôi knowledge");
    const snippet = await within(log()).findByText(/Dấu hiệu nhận biết tuyển dụng giả/);
    expect(snippet.closest("a")).toBeNull();
    expect(within(log()).getByText("Bài kiến thức")).toBeInTheDocument();
  });

  it("định dạng Markdown nhưng không mở liên kết hoặc ảnh do model tạo", async () => {
    server.use(
      http.post("*/api/assistant/chat", () =>
        HttpResponse.json({
          session_id: "s1",
          reply: "**Dừng lại** [K1]\n\n1. [Kiểm tra](https://example.org)\n2. ![Ảnh](https://example.org/a)",
          citations: [],
          is_grounded: true,
        }),
      ),
    );
    const { u } = await openAssistant();
    await ask(u, "hello");
    expect((await within(log()).findByText("Dừng lại")).tagName).toBe("STRONG");
    expect(log().querySelectorAll("ol > li")).toHaveLength(2);
    expect(log().querySelector("img, a")).toBeNull();
    expect(log()).not.toHaveTextContent("[K1]");
  });

  it("hiển thị reply dạng chữ, không diễn giải HTML", async () => {
    server.use(
      http.post("*/api/assistant/chat", () =>
        HttpResponse.json({
          session_id: "s1",
          reply: '<img src=x onerror="alert(1)">\nDòng hai',
          citations: [{ kind: "campaign", ref: "a/b", snippet: "<b>đậm</b>" }],
          is_grounded: true,
        }),
      ),
    );
    const { u } = await openAssistant();
    await ask(u, "hello");
    expect(await within(log()).findByText(/<img src=x onerror="alert\(1\)">/)).toBeInTheDocument();
    expect(document.querySelector("img[src='x']")).toBeNull();
    expect(within(log()).getByText("<b>đậm</b>")).toBeInTheDocument();
    expect(within(log()).getByRole("link", { name: /Xem chiến dịch/ })).toHaveAttribute("href", "/o-dich/a%2Fb");
  });

  it("bỏ nhãn trích dẫn nội bộ như [E3] khỏi câu trả lời hiển thị", async () => {
    server.use(
      http.post("*/api/assistant/chat", () =>
        HttpResponse.json({
          session_id: "s1",
          reply: "Không nên chuyển tiền [E17]. Đây là dấu hiệu lừa đảo [E2, E3].",
          citations: [],
          is_grounded: true,
        }),
      ),
    );
    const { u } = await openAssistant();
    await ask(u, "hello");
    expect(await within(log()).findByText("Không nên chuyển tiền. Đây là dấu hiệu lừa đảo.")).toBeInTheDocument();
    expect(log()).not.toHaveTextContent(/\[E\d/);
  });
  it("trên 3 trích dẫn thì chỉ hiện 3 cái đầu, phần còn lại nằm sau nút Xem thêm", async () => {
    const citations = Array.from({ length: 5 }, (_, i) => ({
      kind: "knowledge" as const,
      ref: `k${i}`,
      snippet: `Căn cứ số ${i + 1}`,
    }));
    server.use(
      http.post("*/api/assistant/chat", () =>
        HttpResponse.json({ session_id: "s1", reply: "Trả lời có nhiều căn cứ.", citations, is_grounded: true }),
      ),
    );
    const { u } = await openAssistant();
    await ask(u, "hello");
    await within(log()).findByText("Căn cứ số 3");
    expect(within(log()).queryByText("Căn cứ số 4")).not.toBeInTheDocument();
    const more = within(log()).getByRole("button", { name: "Xem thêm 2 căn cứ" });
    expect(more).toHaveAttribute("aria-expanded", "false");
    await u.click(more);
    expect(within(log()).getByText("Căn cứ số 5")).toBeInTheDocument();
    const less = within(log()).getByRole("button", { name: "Thu gọn căn cứ" });
    expect(less).toHaveAttribute("aria-expanded", "true");
    await u.click(less);
    expect(within(log()).queryByText("Căn cứ số 4")).not.toBeInTheDocument();
  });  it("is_grounded=false hiển thị cảnh báo ngay dưới câu trả lời đó và không có trích dẫn", async () => {
    const { u } = await openAssistant();
    await ask(u, "Hỏi ungrounded");
    expect(await within(log()).findByText(NOT_GROUNDED_WARNING)).toBeInTheDocument();
    expect(within(log()).queryByText("Căn cứ của câu trả lời")).not.toBeInTheDocument();
  });

  it("câu trả lời có căn cứ không hiện cảnh báo", async () => {
    const { u } = await openAssistant();
    await ask(u, "Tôi có cần chuyển tiền không?");
    await within(log()).findByText(/Không nên chuyển tiền/);
    expect(screen.queryByText(NOT_GROUNDED_WARNING)).not.toBeInTheDocument();
  });

  it("không lưu nội dung chat vào localStorage hay sessionStorage", async () => {
    const { u } = await openAssistant();
    await ask(u, "Tôi có cần chuyển tiền không?");
    await within(log()).findByText(/Không nên chuyển tiền/);
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });
});

describe("Trợ lý hỏi đáp: gợi ý và ô nhập", () => {
  it("3 câu gợi ý là nút gửi câu hỏi thật, rồi ẩn đi", async () => {
    const bodies = recordChat();
    const { u } = await openAssistant();
    const group = screen.getByRole("group", { name: "Câu hỏi gợi ý" });
    expect(within(group).getAllByRole("button").map((button) => button.textContent)).toEqual([...SUGGESTED_QUESTIONS]);

    await u.click(within(group).getByRole("button", { name: SUGGESTED_QUESTIONS[2] }));
    await within(log()).findByText(/Không nên chuyển tiền/);
    expect(bodies[0]?.message).toBe(SUGGESTED_QUESTIONS[2]);
    expect(screen.queryByRole("group", { name: "Câu hỏi gợi ý" })).not.toBeInTheDocument();
  });

  it("Enter gửi tin, Shift+Enter xuống dòng và không gửi", async () => {
    const bodies = recordChat();
    const { u } = await openAssistant();
    const input = screen.getByRole("textbox", { name: "Câu hỏi của bạn" });

    await u.type(input, "dòng một{Shift>}{Enter}{/Shift}dòng hai");
    expect(bodies).toHaveLength(0);
    expect(input).toHaveValue("dòng một\ndòng hai");

    await u.type(input, "{Enter}");
    await within(log()).findByText(/Không nên chuyển tiền/);
    expect(bodies).toHaveLength(1);
    expect(bodies[0]?.message).toBe("dòng một\ndòng hai");
    expect(input).toHaveValue("");
  });

  it("nút Gửi vô hiệu khi rỗng hoặc chỉ có khoảng trắng; Enter khi rỗng không gửi", async () => {
    const bodies = recordChat();
    const { u } = await openAssistant();
    const send = screen.getByRole("button", { name: "Gửi" });
    const input = screen.getByRole("textbox", { name: "Câu hỏi của bạn" });
    expect(send).toBeDisabled();

    await u.type(input, "   ");
    expect(send).toBeDisabled();
    await u.type(input, "{Enter}");
    expect(bodies).toHaveLength(0);

    await u.type(input, "a");
    expect(send).toBeEnabled();
  });

  it("đang chờ trả lời: hiện chỉ báo, nút Gửi và gợi ý vô hiệu, không gửi trùng", async () => {
    let release: () => void = () => {};
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    let calls = 0;
    server.use(
      http.post("*/api/assistant/chat", async () => {
        calls += 1;
        await gate;
        return undefined;
      }),
    );
    const { u } = await openAssistant();
    const input = screen.getByRole("textbox", { name: "Câu hỏi của bạn" });
    await u.type(input, "Câu hỏi đầu");
    await u.click(screen.getByRole("button", { name: "Gửi" }));

    expect(await screen.findByText("Trợ lý đang trả lời…")).toBeInTheDocument();
    await u.type(input, "Câu thứ hai");
    expect(screen.getByRole("button", { name: "Gửi" })).toBeDisabled();
    await u.type(input, "{Enter}");
    expect(calls).toBe(1);

    release();
    await within(log()).findByText(/Không nên chuyển tiền/);
    expect(screen.queryByText("Trợ lý đang trả lời…")).not.toBeInTheDocument();
    expect(input).toHaveValue("Câu thứ hai");
  });

  it("hiển thị bộ đếm ký tự theo giới hạn 1000 và chặn nhập quá giới hạn", async () => {
    const { u } = await openAssistant();
    const input = screen.getByRole("textbox", { name: "Câu hỏi của bạn" });
    expect(screen.getByText(/0\/1000 ký tự/)).toBeInTheDocument();
    expect(input).toHaveAttribute("maxlength", "1000");
    await u.type(input, "abc");
    expect(screen.getByText(/3\/1000 ký tự/)).toBeInTheDocument();
  });
});

describe("Trợ lý hỏi đáp: lỗi", () => {
  it("429: báo quá tải kèm số giây và cho thử lại đúng tin nhắn, không nhân đôi tin của người dùng", async () => {
    const bodies = recordChat();
    const { u } = await openAssistant();
    await ask(u, "Hỏi ratelimit");

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Trợ lý đang quá tải, thử lại sau khoảng 60 giây.");
    expect(within(log()).getAllByText("Hỏi ratelimit")).toHaveLength(1);

    await u.click(within(alert).getByRole("button", { name: "Thử lại" }));
    await waitFor(() => expect(bodies).toHaveLength(2));
    expect(bodies[1]?.message).toBe("Hỏi ratelimit");
    expect(within(log()).getAllByText("Hỏi ratelimit")).toHaveLength(1);
  });

  it("429 không có retry_after_seconds vẫn có thông báo", async () => {
    server.use(
      http.post("*/api/assistant/chat", () =>
        HttpResponse.json({ error: { code: "rate_limited", message: "Quá nhiều", details: null } }, { status: 429 }),
      ),
    );
    const { u } = await openAssistant();
    await ask(u, "abc");
    expect(await screen.findByRole("alert")).toHaveTextContent("Trợ lý đang quá tải, thử lại sau.");
  });

  it("409 session_scope_mismatch: bỏ session_id, báo phiên mới và gửi lại không kèm session_id", async () => {
    const bodies = recordChat();
    const { u } = await openAssistant();
    await ask(u, "Câu đầu tiên");
    await within(log()).findByText(/Không nên chuyển tiền/);

    await ask(u, "Câu mismatch");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Phiên trò chuyện cũ không còn dùng được nên đã bắt đầu một phiên mới");
    expect(bodies[1]?.session_id).toMatch(/^sess_mock_/);

    await u.click(within(alert).getByRole("button", { name: "Gửi lại" }));
    await waitFor(() => expect(bodies).toHaveLength(3));
    expect(bodies[2]?.message).toBe("Câu mismatch");
    expect(bodies[2]?.session_id).toBeUndefined();
    await waitFor(() => expect(screen.queryByRole("alert")).not.toBeInTheDocument());
    // Câu trả lời mới đã vào lịch sử, và tin của người dùng không bị nhân đôi.
    expect(within(log()).getAllByText(/Không nên chuyển tiền/)).toHaveLength(2);
    expect(within(log()).getAllByText("Câu mismatch")).toHaveLength(1);
  });

  it("404: báo báo cáo không còn, không có nút thử lại", async () => {
    const { u } = await openAssistant();
    await ask(u, "Hỏi notfound");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Báo cáo này không còn");
    expect(within(alert).queryByRole("button")).not.toBeInTheDocument();
  });

  it("lỗi mạng: hiện thông báo, 'Thử lại' gửi lại đúng tin nhắn và thành công", async () => {
    let calls = 0;
    server.use(
      http.post("*/api/assistant/chat", () => {
        calls += 1;
        return calls === 1 ? HttpResponse.error() : undefined;
      }),
    );
    const bodies = recordChat();
    const { u } = await openAssistant();
    await ask(u, "Gửi khi mất mạng");

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Không kết nối được máy chủ");
    await u.click(within(alert).getByRole("button", { name: "Thử lại" }));

    expect(await within(log()).findByText(/Không nên chuyển tiền/)).toBeInTheDocument();
    expect(bodies.at(-1)?.message).toBe("Gửi khi mất mạng");
    expect(within(log()).getAllByText("Gửi khi mất mạng")).toHaveLength(1);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("5xx: hiện thông báo của máy chủ và cho thử lại", async () => {
    const { u } = await openAssistant();
    await ask(u, "Hỏi servererror");
    const alert = await screen.findByRole("alert");
    expect(within(alert).getByRole("button", { name: "Thử lại" })).toBeInTheDocument();
  });

  it("422 validation_error: hiển thị error.message, không có nút thử lại và không mất tin trong khung chat", async () => {
    server.use(
      http.post("*/api/assistant/chat", () =>
        HttpResponse.json(
          { error: { code: "validation_error", message: "Dữ liệu gửi lên không hợp lệ.", details: null } },
          { status: 422 },
        ),
      ),
    );
    const { u } = await openAssistant();
    await ask(u, "Tin bị từ chối");
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Dữ liệu gửi lên không hợp lệ.");
    expect(within(alert).queryByRole("button")).not.toBeInTheDocument();
    expect(within(log()).getByText("Tin bị từ chối")).toBeInTheDocument();
  });

  it("lỗi của một báo cáo không rò sang báo cáo khác: mỗi báo cáo có phiên riêng", async () => {
    const bodies = recordChat();
    const { u, router } = await openAssistant();
    await ask(u, "Câu ở báo cáo thứ nhất");
    await within(log()).findByText(/Không nên chuyển tiền/);

    await router.navigate("/phan-tich/9d1f6a40-3b7c-4e25-8a90-5c2e7d1b0f02");
    await u.click(await screen.findByRole("button", { name: "Mở khung chat" }));
    expect(within(log()).queryByText("Câu ở báo cáo thứ nhất")).not.toBeInTheDocument();
    await ask(u, "Câu ở báo cáo thứ hai");
    await within(log()).findByText(/Không nên chuyển tiền/);
    expect(bodies[1]?.session_id).toBeUndefined();
    expect(bodies[1]?.report_id).toBe("9d1f6a40-3b7c-4e25-8a90-5c2e7d1b0f02");
  });
});
