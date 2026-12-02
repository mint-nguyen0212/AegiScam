# Hợp đồng API AegiScam

Tài liệu này là mục lục và quy ước chung. Chi tiết schema:
- Nền tảng (Teammate): [`docs/contracts/platform.md`](contracts/platform.md)
- AI (Bro): [`docs/contracts/ai.md`](contracts/ai.md)
- Ví dụ JSON: [`docs/contracts/examples/`](contracts/examples/)
- OpenAPI sinh tự động: [`docs/contracts/openapi.json`](contracts/openapi.json), chạy lại bằng `python backend/scripts/export_openapi.py` từ thư mục gốc repo.

Mọi thay đổi contract đi qua PR có label `contract` và cần người còn lại duyệt (`.kiro/steering/kiro.md` §10).

## 1. Mục lục endpoint

| Method | Endpoint | Schema trả về | Ghi chú |
|---|---|---|---|
| POST | `/api/reports/analyze` | `AnalyzeAccepted` (202) | multipart: `text?`, `images[]`. Xử lý nền. |
| GET | `/api/reports/{report_id}` | `ReportResponse` | Không có endpoint liệt kê report (D7). |
| POST | `/api/reports/{report_id}/contribute` | `ContributeResponse` | Bro, `api/contribution.py`. Body có `stats_consent` và `reporter_token` (D12). |
| POST | `/api/assistant/chat` | `ChatResponse` | Bro, `api/assistant.py`. Chưa có trên `dev`. |
| GET | `/api/blocklist/lookup?type=&value=` | `BlocklistLookupResponse` | `type`: `url`, `phone`, `bank_account`. |
| GET | `/api/outbreaks` | `Page[OutbreakListItem]` | Lọc `period`, `scenario`, `group`; phân trang. |
| GET | `/api/outbreaks/campaigns/{campaign_id}` | `CampaignDetail` | Chỉ campaign `approved`. |
| GET | `/api/outbreaks/map?campaign_id=&period=` | `MapResponse` | P1. Theo một chiến dịch (D12), `campaign_id` bắt buộc. |
| GET | `/api/outbreaks/regions/{code}?campaign_id=&period=` | `RegionStats` | P1. Theo một chiến dịch (D12). |
| GET | `/api/outbreaks/regions/{code}/campaigns` | `RegionCampaigns` | P1, phân trang. |
| GET | `/api/knowledge/topics` | `list[KnowledgeTopicSummary]` | P1. |
| GET | `/api/knowledge/topics/{slug}` | `KnowledgeTopic` | P1. |
| GET | `/health` | Chưa định nghĩa schema | T-03 quyết định khi cài thật. |

Bro sở hữu hai endpoint có trong `kiro.md` §8 là `contribute` và `assistant/chat`. Chúng vào `openapi.json` khi Bro merge router (T-12 chạy lại export).

## 2. Quy ước chung

- **Lỗi (D11):** mọi lỗi trả về dạng `{"error": {"code": "...", "message": "...", "details": {...} | null}}`. `code` là snake_case tiếng Anh. `message` là tiếng Việt (D10).
- **Mã lỗi và HTTP status:** bảng ở mục 3. Mã có status `—` không trả HTTP riêng, mà nằm trong `ReportResponse.error` của báo cáo đã xử lý.
- **Thời gian:** ISO-8601 UTC, ví dụ `2026-11-28T10:15:00Z`. Ngày thuần dùng `YYYY-MM-DD`.
- **Phân trang:** `Page[T]` gồm `items`, `total`, `page` (từ 1), `page_size` (1 đến 100).
- **Khoảng thời gian:** `period` là `7d`, `30d`, `90d` hoặc `all`.
- **Dữ liệu mẫu (D9):** mọi bản ghi tạo từ dữ liệu giả lập có `is_sample=true`. Frontend hiện badge "Dữ liệu mẫu".
- **Ẩn số liệu (k ≥ 5):** khi số người báo cáo khác nhau dưới 5, số đếm là `null` và cờ `count_hidden=true`. Áp dụng cho danh sách, bản đồ và thống kê khu vực.
- **Ảnh:** truy cập qua `signed_url` có TTL 300 giây (D7). Không có URL công khai tới bucket.
- **Thực thể tra cứu:** `type=url` nhận URL hoặc tên miền, và luôn trả `entity_type=domain`. `type=phone` và `type=bank_account` trả đúng `entity_type` tương ứng.
- **Blocklist không đồng nghĩa an toàn:** khi `status=no_report_found`, `disclaimer` bắt buộc nêu "chưa có báo cáo không có nghĩa là an toàn".

## 3. Mã lỗi chuẩn

Danh sách mã nằm trong `backend/app/schemas/errors.py` (`ERROR_HTTP_STATUS`). Bảng dưới là bản đọc từ đó.

| Mã | HTTP | Ghi chú |
|---|---|---|
| `validation_error` | 422 | Sai định dạng request, do FastAPI trả. |
| `empty_input` | 422 | Không có text và không có ảnh. |
| `too_many_images` | 422 | Quá 6 ảnh. |
| `file_too_large` | 413 | Ảnh quá 5 MB. |
| `unsupported_media_type` | 415 | Không phải JPEG, PNG, WEBP (kiểm tra magic bytes). |
| `report_not_found` | 404 | `report_id` sai định dạng hoặc không tồn tại. |
| `analysis_timeout` | — | Trong `ReportResponse.error`, khi quá 90 giây (D5). |
| `provider_unavailable` | — | Trong `ReportResponse.error`, khi AI lỗi và không có dự phòng. |
| `rate_limited` | 429 | Vượt giới hạn tần suất. |
| `invalid_phone` | 422 | Số điện thoại không hợp lệ sau chuẩn hóa. |
| `invalid_bank_account` | 422 | Số tài khoản không hợp lệ sau chuẩn hóa. |
| `invalid_url` | 422 | URL hoặc tên miền không hợp lệ, hoặc scheme không cho phép. |
| `service_not_configured` | 503 | Dependency chưa cấu hình (getter DI chưa có bản thật). |
| `already_contributed` | 409 | Báo cáo đã có đóng góp (Bro, B-11). |
| `report_not_ready` | 409 | Báo cáo chưa `completed` khi đóng góp hoặc chat (Bro). |
| `not_found` | 404 | Tài nguyên khác không tồn tại (ví dụ campaign không công khai). |
| `not_implemented` | 501 | Route khung chưa cài (T-03 thêm). |
| `internal_error` | 500 | Lỗi không lường trước, không lộ stack trace (T-03 thêm). |

**Việc còn mở:** D11 trong `kiro.md` chưa liệt kê 409, 501 và 503. Cần một PR `contract` riêng sửa `kiro.md` §7 mục D11, có Bro duyệt. PR này không sửa `kiro.md`.

## 4. Quyết định khi viết contract

- `BlocklistLookupResponse.type` là giá trị truy vấn, `entity_type` là loại đã chuẩn hóa (chốt trong PR T-02).
- Cờ ẩn số liệu thống nhất là `count_hidden` ở mọi schema (danh sách, bản đồ, khu vực).
- `OutbreakListItem.status` chỉ nhận `approved`, vì chỉ campaign đã duyệt mới công khai (`kiro.md` §4 mục 6).
- Mã khu vực (`code` của `MapRegion`, `RegionStats`, `RegionCampaigns`) là mã tỉnh/thành hai chữ số trong `data/sample/geo/regions.json` (34 đơn vị, hiệu lực 01/07/2025; D8, D12). Ví dụ cũ `HCM`/`HN` không còn dùng.
