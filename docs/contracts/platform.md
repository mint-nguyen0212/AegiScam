# Contract nền tảng (Teammate)

Schema nền tảng nằm trong `backend/app/schemas/{common,errors,reports,blocklist,outbreaks,knowledge}.py`. Schema AI của Bro nằm ở [`ai.md`](ai.md). Quy ước chung và mục lục endpoint nằm ở [`../API_CONTRACT.md`](../API_CONTRACT.md).

Mọi model dùng `extra="forbid"`, trừ các model đánh dấu khác trong bảng dưới.

## common.py

| Kiểu | Field | Ghi chú |
|---|---|---|
| `Period` | `"7d" \| "30d" \| "90d" \| "all"` | Phải khớp `Period` của Bro trong `contribution.py`. Test kiểm tra hai bên bằng nhau. |
| `Page[T]` | `items: list[T]`, `total: int ≥ 0`, `page: int ≥ 1`, `page_size: int 1..100` | Phân trang chung. |

## errors.py

| Kiểu | Field | Ghi chú |
|---|---|---|
| `ErrorBody` | `code: str`, `message: str`, `details: dict \| None` | `code` phải có trong `ERROR_CODES`. `message` tiếng Việt. |
| `ErrorResponse` | `error: ErrorBody` | Format D11 cho mọi lỗi. |
| `ERROR_HTTP_STATUS` | dict mã → HTTP status hoặc `None` | Nguồn duy nhất của danh sách mã. Bảng đọc ở `API_CONTRACT.md` §3. |

## reports.py

| Kiểu | Field | Ghi chú |
|---|---|---|
| `AnalyzeAccepted` | `report_id: str`, `status: ReportStatus` | Phản hồi 202 của `POST /api/reports/analyze`. |
| `EvidenceView` | `evidence_id`, `kind: EvidenceKind`, `order ≥ 0`, `signed_url \| None`, `text_preview_masked \| None` | `signed_url` TTL 300 giây (D7). Không chứa dữ liệu ảnh. |
| `ReportResponse` | `report_id`, `status: ReportStatus`, `created_at`, `evidences: list[EvidenceView]`, `result: AnalysisResult \| None`, `error: ErrorBody \| None` | Bất biến theo trạng thái (xem dưới). |

Bất biến của `ReportResponse`:

- `processing`: không có `result`, không có `error`.
- `completed`: có `result`, không có `error`. `result.report_id` phải trùng `report_id`.
- `failed`: có `error`, không có `result`.

`result` dùng `AnalysisResult` của Bro. Ví dụ `report_completed_known_campaign.json` lấy đúng nội dung `analysis_known_campaign.json`, test kiểm tra điều này.

## blocklist.py

| Kiểu | Field | Ghi chú |
|---|---|---|
| `BlocklistLookupResponse` | `type: "url" \| "phone" \| "bank_account"`, `entity_type: EntityType`, `normalized_value`, `display_value`, `status: BlocklistStatus`, `report_count: int \| None`, `first_reported_at`, `last_reported_at` (đều `\| None`), `related_campaign_ids: list[str]`, `is_sample: bool`, `disclaimer: str`, `recommendations: list[str]` | Phản hồi của `GET /api/blocklist/lookup`. |

Quy tắc:

- `type=url` đi với `entity_type=domain`. `type=phone` đi với `phone`. `type=bank_account` đi với `bank_account`.
- `status=no_report_found` bắt buộc `disclaimer` chứa nguyên văn "chưa có báo cáo không có nghĩa là an toàn" (không phân biệt hoa thường).

Ba ví dụ bao phủ ba trạng thái: `blocklist_reported.json`, `blocklist_pending_verification.json`, `blocklist_no_report_found.json`.

## outbreaks.py

| Kiểu | Field | Ghi chú |
|---|---|---|
| `OutbreakListItem` | `id`, `title`, `scenario_family`, `status: "approved"`, `first_seen`, `last_seen`, `report_count \| None`, `count_hidden: bool`, `audience_groups`, `is_sample` | Chỉ campaign đã duyệt. |
| `TimelineEvent` | `date: date`, `event: str` | Mốc thời gian của campaign. |
| `RelatedEntity` | `type: EntityType`, `normalized_value: str` | Thực thể đã chuẩn hóa, không kèm giá trị thô. |
| `CampaignDetail` (kế thừa `OutbreakListItem`) | thêm `summary`, `psychological_tactics`, `indicators`, `timeline`, `sample_snippets_masked`, `related_entities` (tối đa 10), `variants: list[str]`, `period_note \| None` | `GET /api/outbreaks/campaigns/{campaign_id}`. |
| `MapRegion` | `code`, `name`, `reporter_count \| None`, `count_hidden: bool` | Một tỉnh/thành trên bản đồ của MỘT chiến dịch. `reporter_count` là số người báo cáo khác nhau (ước tính theo thiết bị, D12). |
| `MapResponse` | `campaign_id`, `campaign_title`, `period: Period`, `regions: list[MapRegion]` (luôn đủ 34), `is_sample: bool`, `note: str` | P1. `GET /api/outbreaks/map?campaign_id=&period=`, `campaign_id` bắt buộc. |
| `RegionStats` | `code`, `name`, `campaign_id`, `period`, `reporter_count \| None`, `report_total \| None`, `last_reported_on: date \| None`, `count_hidden`, `is_sample: bool`, `note` | P1. `GET /api/outbreaks/regions/{code}?campaign_id=&period=`. Khi `count_hidden=true` cả ba số đều `null`. |
| `RegionCampaigns` (kế thừa `Page[OutbreakListItem]`) | thêm `code: str` | P1. |

Quy tắc:

- `count_hidden=true` đi với số đếm `null`. `count_hidden=false` đi với số đếm khác `null`. Áp dụng cho `OutbreakListItem`, `MapRegion` và `RegionStats` (với `RegionStats`, cả `reporter_count`, `report_total` và `last_reported_on`).
- Ngưỡng k ≥ 5 là quy tắc hiển thị. Ngưỡng này do backend áp dụng (`apply_min_reporters` của Bro, T-13). Schema chỉ kiểm tra tính nhất quán giữa cờ và số đếm.

- Mã khu vực là mã đơn vị hành chính cấp tỉnh/thành 34 đơn vị hiệu lực từ 01/07/2025 (QĐ 19/2025/QĐ-TTg), chuỗi hai chữ số `"01"`..`"34"`; danh sách ở `data/sample/geo/regions.json`. TP. Hồ Chí Minh là `"29"`. `RegionStats` và `MapResponse` tính trên đóng góp có `stats_consent` (D12); nguồn do `OUTBREAK_STATS_SOURCE` chọn và `is_sample` phản ánh nguồn đó.
- `GET /api/outbreaks/regions/{code}/campaigns` chưa cài (501), ngoài phạm vi T-13.
- Lỗi: `campaign_id` không tồn tại hoặc không `approved` trả 404 `not_found`; mã tỉnh/thành lạ trả 404 `not_found`; thiếu `campaign_id` trả 422.
Ví dụ: `outbreak_list.json`, `outbreak_campaign_detail.json`, `outbreak_map.json`, `outbreak_region_stats.json`, `outbreak_region_stats_hidden.json`, `outbreak_region_campaigns.json`.

## knowledge.py (P1)

| Kiểu | Field | Ghi chú |
|---|---|---|
| `KnowledgeTopicSummary` | `slug` (chữ thường, số và dấu gạch ngang), `title`, `scenario_family`, `summary` | Danh sách chủ đề. Endpoint trả `list[KnowledgeTopicSummary]`. |
| `KnowledgeTopic` (kế thừa summary) | thêm `body_markdown: str`, `is_sample: bool` | Nội dung một chủ đề. |

Ví dụ: `knowledge_topics.json`, `knowledge_topic.json`.

## Mã khu vực

Mã `code` của khu vực trong ví dụ (`HCM`, `HN`) chỉ là giá trị tạm. Bộ mã thật phụ thuộc bộ GeoJSON T-13 chọn (D8). Khi đổi bộ mã, phải sửa ví dụ và mở PR `contract`.
