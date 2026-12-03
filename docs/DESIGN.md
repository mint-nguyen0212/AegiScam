# DESIGN: hệ thống giao diện AegiScam

Nguồn sự thật cho giao diện frontend. Các màn hình T-08 đến T-13 dùng token và thành phần ở đây, không tự định nghĩa lại. Đổi quyết định trong file này cần người phụ trách duyệt.

Mã nguồn tương ứng: `frontend/src/index.css` (token CSS), `frontend/src/design/tokens.ts` (bản TypeScript, có test tương phản), `frontend/src/components/`.

## 1. Định hướng

- Phong cách: Dark Futuristic kết hợp Minimal Tech. Nền đen, quầng sáng navy, purple và hồng ở hero, lưới mờ. Không dùng ảnh minh họa trang trí.
- Dark mode là mặc định và là chế độ duy nhất trong MVP.
- Mật độ thông tin cân bằng: khoảng trắng rộng ở trang public, gọn hơn ở trang ứng dụng.
- Tiếng Việt là ngôn ngữ chính. Câu ngắn, xưng "bạn". Thuật ngữ tiếng Anh chỉ khi cần (AI, Blocklist).

## 2. Màu

| Vai trò | Token CSS | Giá trị | Ghi chú |
|---|---|---|---|
| Đen thương hiệu, nền | `--color-brand-black`, `--color-canvas` | `#000000` | |
| Hồng thương hiệu | `--color-brand-pink` | `#FB2576` | Nút chính, liên kết, điểm nhấn |
| Navy | `--color-brand-navy` | `#150050` | Quầng sáng nền |
| Purple | `--color-brand-purple` | `#3F0071` | Quầng sáng nền, nền ô biểu tượng, nhãn Dữ liệu mẫu |
| Bề mặt | `--color-surface`, `--color-surface-raised` | `#0B0B12`, `#12111D` | Thẻ, khối |
| Viền | `--color-line`, `--color-line-strong` | trắng 8%, 16% | |
| Chữ chính | `--color-fg` | `#F7F7F8` | |
| Chữ phụ | `--color-muted` | `#B4B4C0` | Mô tả, điều hướng chưa chọn |
| Chữ mờ | `--color-subtle` | `#8A8A99` | Chú thích, metadata |
| Rủi ro thấp | `--color-risk-low` | `#22C55E` | Nhãn "Rủi ro thấp" |
| Rủi ro trung bình | `--color-risk-medium` | `#F59E0B` | Nhãn "Cần thận trọng" |
| Rủi ro cao | `--color-risk-high` | `#EF4444` | Nhãn "Rủi ro cao" |

Quy tắc:

- Mọi chữ đạt tương phản WCAG AA (≥ 4.5:1) trên nền đen và bề mặt. Test: `src/design/tokens.test.ts`.
- Nút chính dùng **chữ đen trên nền hồng**. Chữ trắng trên `#FB2576` chỉ đạt khoảng 3.7:1, không đủ AA cho chữ 14–16px.
- Nhãn mức rủi ro luôn là chữ đen trên nền màu, kèm chữ và biểu tượng riêng cho từng mức (khiên, tam giác, bát giác). Không phân biệt chỉ bằng màu.
- Đỏ rủi ro cao gần với hồng thương hiệu. Không dùng hồng để báo nguy hiểm, và không dùng đỏ làm điểm nhấn thương hiệu.
- File logo dùng màu `#ED2D77`, hơi khác `#FB2576`. Giữ nguyên file logo, không đổi màu.

## 3. Chữ

Chỉ một font: **Montserrat**, tự lưu ở `frontend/assets/fonts/montserrat_woff2/` (subset latin, latin-ext, vietnamese), `font-display: swap`. Không tải từ CDN. Montserrat dùng giấy phép SIL Open Font License.

| Thành phần | Token | Weight | Cỡ |
|---|---|---|---|
| Hero heading | `text-hero` | 700–800 | 36px trên mobile, đến 64px trên desktop (`clamp`) |
| Page heading | `text-page` | 700 | 32–40px |
| Section heading | `text-section` | 600–700 | 24–28px |
| Card heading | `text-card` | 600 | 18px |
| Body | `text-body`, `text-body-sm` | 400 | 16px, 14px |
| Navigation | `text-body-sm` | 500, mục đang chọn 600 | 14px |
| Button | theo kích thước nút | 600 | 14px (md), 16px (lg) |
| Caption, metadata | `text-caption` | 400–500 | 13px |

Tiêu đề dùng `letter-spacing: -0.02em` (hero `-0.03em`). Khi thêm cỡ chữ mới, phải thêm vào `src/lib/cn.ts`, nếu không `tailwind-merge` sẽ xóa nhầm class.

## 4. Bố cục

- Header ngang dùng chung, cao 64px, dính trên cùng, nền đen 70% có blur, viền dưới mờ. Không có sidebar.
- **Application Header:** Tổng quan, Phân tích, Tra cứu, Ổ dịch, Kiến thức. Mục đang chọn có chữ trắng đậm và gạch chân hồng.
- **Public Header:** logo, Tổng quan, Giới thiệu, Kiến thức, nút "Kiểm tra ngay".
- **Logo** luôn dẫn về Landing (`/`), ở cả trang public và trang ứng dụng.
- Cảnh báo khi rời trang lúc đang tải ảnh lên hoặc đang chờ kết quả phân tích (kể cả khi bấm logo hay mục điều hướng) đã làm ở T-08 (PR #59). Hộp thoại xác nhận bằng tiếng Việt, kèm `beforeunload` khi đóng tab hoặc tải lại.
- Không có đăng nhập, tài khoản, avatar hay menu cá nhân.
- Dưới 768px, mục điều hướng gom vào menu mở bằng nút. Menu đóng khi chọn mục, chuyển trang hoặc nhấn Escape. Nút "Kiểm tra ngay" vẫn hiện trên mobile.
- Nội dung tối đa 1200px, lề 20px trên mobile và 32px từ 640px.
- Landing có hero toàn chiều rộng, cao gần bằng màn hình.
- Chân trang có liên kết Giới thiệu, Kiến thức, Quyền riêng tư và dòng ghi chú dữ liệu mẫu.
- Mỗi trang có liên kết "Bỏ qua đến nội dung" cho bàn phím.

Điểm ngắt kiểm tra: 390px (mobile), 768px (tablet), 1440px (desktop).

## 5. Route

| Đường dẫn | Layout | Màn hình | Task |
|---|---|---|---|
| `/` | Public | Landing | T-07 |
| `/gioi-thieu` | Public | Giới thiệu | T-07 |
| `/quyen-rieng-tu` | Public | Quyền riêng tư và dữ liệu | T-07 |
| `*` | Public | Lỗi 404 (mẫu lỗi dùng chung) | T-07 |
| `/tong-quan` | Ứng dụng | Tổng quan, có trạng thái hệ thống từ `/health` | T-07 |
| `/phan-tich`, `/phan-tich/:reportId` | Ứng dụng | Phân tích và kết quả | T-08 |
| `/tra-cuu` | Ứng dụng | Tra cứu Blocklist | T-09 |
| `/o-dich`, `/o-dich/:campaignId` | Ứng dụng | Ổ dịch | T-11 |
| `/o-dich/ban-do` | Ứng dụng | Bản đồ (P1) | T-13 |
| `/kien-thuc`, `/kien-thuc/:slug` | Ứng dụng | Kiến thức (P1) | T-13 |

`/kien-thuc` thay cho `/o-dich/kien-thuc` trong đặc tả T-07 gốc, vì Kiến thức là mục cấp một trong header. Route chưa làm hiển thị "Đang phát triển", không có dữ liệu giả và không có nút dẫn tới tính năng chưa có.

## 6. Thành phần dùng chung

| Thành phần | File | Dùng khi |
|---|---|---|
| `Button`, `ButtonLink` | `components/ui/button.tsx` | `primary`, `secondary`, `ghost`; cỡ `md`, `lg` |
| `Container`, `Card`, `PageHeader`, `SectionHeading` | `components/ui/layout.tsx` | Khung trang |
| `RiskBadge` | `components/feedback/badges.tsx` | Mức rủi ro thấp, trung bình, cao |
| `SampleDataBadge` | `components/feedback/badges.tsx` | Mọi dữ liệu `is_sample=true` |
| `StubBanner` | `components/feedback/notices.tsx` | Khi `model_info.is_stub=true` |
| `Disclaimer` | `components/feedback/notices.tsx` | Kết quả AI, chân trang |
| `LoadingState`, `EmptyState`, `ErrorState`, `ComingSoonState`, `ErrorBoundary` | `components/feedback/states.tsx` | Trạng thái tải, rỗng, lỗi |

Quy tắc nội dung bắt buộc (kiro.md §4):

- `no_report_found` luôn kèm câu "chưa có báo cáo không có nghĩa là an toàn".
- `novel_candidate` là "kịch bản mới tiềm năng", không viết như kết luận lừa đảo đã xác nhận.
- Số liệu có khoảng thời gian, diễn đạt là "hệ thống ghi nhận lượt báo cáo". Ẩn số khi `count_hidden=true`.

## 7. Dữ liệu và API

- Gọi backend qua hook trong `src/services/queries.ts`, không gọi `fetch` trực tiếp. Lỗi D11 thành `ApiError {code, message, status}`.
- Kiểu dữ liệu sinh từ OpenAPI: `npm run gen:api` (file `src/types/api.ts`, không sửa tay).
- MSW chỉ chạy khi `npm run dev` với `VITE_ENABLE_MSW=true`, dùng ví dụ trong `docs/contracts/examples/`. `npm run build` kiểm tra bản production không chứa MSW.

## 8. Nguồn tham khảo đã nghiên cứu (02/12/2026)

Chỉ rút nguyên tắc, không sao chép thương hiệu, hình ảnh hay bố cục.

| Trang | Nguyên tắc rút ra |
|---|---|
| OpenRouter (chế độ tối) | Hero căn trái chữ lớn tracking âm, hai nút hành động chính và phụ, dải số liệu ngắn dưới hero |
| Linear | Header cố định trong suốt có blur và viền 8%, chữ điều hướng xám nhạt cỡ 13–14px, nhiều khoảng trắng, menu thu gọn trên mobile giữ nút hành động |
| Stripe | Phân cấp tiêu đề rõ, mô tả màu xám dịu, khoảng cách section lớn |
| Have I Been Pwned (bảo mật) | Ô tra cứu là trung tâm của trang, kết quả có khung và màu theo mức độ, điều khoản sử dụng ngay dưới ô nhập |

## 9. Bản đồ Ổ dịch (T-13F)

Route `/o-dich/ban-do?campaign=<id>&period=<7d|30d|90d|all>`. Bản đồ trả lời "chiến dịch này đang được cộng đồng phát hiện tập trung ở tỉnh/thành nào" theo MỘT chiến dịch (D12). Mã nguồn: `frontend/src/components/outbreak-map/`, `frontend/src/pages/outbreak-map-page.tsx`.

- Vẽ bằng SVG và `d3-geo` (phép chiếu Mercator, `fitWidth`), không có nền tile. Hình học là `frontend/src/data/vn-provinces.geo.json`, bản sao của `data/sample/geo/vn-provinces.geo.json` (có test chống lệch). Trang tải lười nên file này và d3-geo nằm ngoài bundle chính.
- GeoJSON theo RFC 7946 có vòng ngoài ngược chiều kim đồng hồ, còn d3-geo cần cùng chiều kim đồng hồ. `rewindForD3` đảo chiều trước khi chiếu. Quên bước này thì mỗi tỉnh bị tô kín cả khung.
- Pseudo-3D: mọi "mặt bên" (path dịch xuống 8 đơn vị, màu đậm, có bóng) vẽ trước mọi "mặt trên", nên mặt bên không che tỉnh khác. Rê chuột hoặc chọn thì mặt trên lún xuống 3 đến 4 đơn vị. Lớp bắt sự kiện là các nút trong suốt cố định nằm trên cùng, nên việc lún không làm chớp hover.
- Màu: thang hồng 5 bậc theo phân vị của các tỉnh đang hiện (`scale.ts`), sáng dần theo số người báo cáo, bậc 4 là hồng thương hiệu. Không dùng đỏ, cam, xanh vì đó là màu mức rủi ro (§2). Tỉnh bị ẩn hoặc không có số liệu: nền xám gạch chéo. Hai chú giải luôn hiện.
- Tooltip chỉ có tên tỉnh. `aria-label` của tỉnh chỉ có tên. Số của ô bị ẩn không bao giờ xuất hiện trong DOM, kể cả khi API lỡ gửi kèm (client bỏ số khi `count_hidden`).
- Thẻ chi tiết: màn hình rộng là thẻ nổi có đường nối, tự lật trái/phải, trên/dưới và kẹp trong khung (`placement.ts`). Dưới 768px là panel cố định ở đáy, không có thẻ nổi và đường nối.
- Bàn phím: mỗi tỉnh là `role="button"`, `tabindex=0`; Enter hoặc Space chọn, Esc đóng. Bảng xếp hạng là cách xem thay thế (không dựa vào màu). Vùng `aria-live="polite"` đọc nội dung thẻ khi mở.
- Điều hướng khu vực Ổ dịch có thanh "Danh sách | Bản đồ". Trang chi tiết chiến dịch có nút "Xem trên bản đồ".