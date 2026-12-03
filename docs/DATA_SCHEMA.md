# Schema dữ liệu AegiScam

Tài liệu này tổng hợp schema dữ liệu của dự án. Có hai loại nội dung:

- **Đã merge vào `dev`:** enum, schema AI và Protocol trong `backend/app/schemas/` và `backend/app/ai/interfaces.py` (B-02).
- **Chỉ là đặc tả, chưa có code:** schema nền tảng (T-02) và bảng DB (T-04, T-10, B-09).

Nguồn chuẩn: `.kiro/steering/kiro.md` (§7 từ vựng, §8 API, §10 vùng chung, D1–D11). Nếu tài liệu này mâu thuẫn với kiro.md hoặc contract đã merge thì kiro.md và contract thắng.

## 1. Quy ước chung

- Enum định nghĩa một lần trong `backend/app/schemas/ai_enums.py`. DB, API và UI đều dùng chung.
- Schema Pydantic dùng `extra="forbid"`: field lạ bị từ chối.
- Tên field, mã định danh và mã lỗi viết tiếng Anh `snake_case`. Chuỗi hiển thị cho người dùng viết tiếng Việt (D10).
- Mọi bản ghi tạo từ dữ liệu giả lập có `is_sample=true` (D9).
- Thời gian dùng ISO-8601 UTC.
- Ảnh truy cập qua signed URL có TTL 300 giây (D7).
- `report_id` là UUID4. Không có endpoint liệt kê report (D7).

## 2. Enum

| Enum | Giá trị | Ghi chú |
|---|---|---|
| `AnalysisStatus` | `known_campaign`, `known_campaign_variant`, `novel_candidate`, `insufficient_evidence` | `novel_candidate` chỉ là ứng viên, không công khai |
| `ReportStatus` | `processing`, `completed`, `failed` | |
| `BlocklistStatus` | `reported`, `pending_verification`, `no_report_found` | `no_report_found` không có nghĩa là an toàn |
| `EntityType` | `url`, `domain`, `phone`, `bank_account` | |
| `RiskLevel` | `low`, `medium`, `high` | |
| `EvidenceKind` | `text`, `image` | |
| `ScenarioFamily` | `fake_recruitment`, `bank_or_authority_impersonation`, `investment_scam`, `loan_scam`, `advance_fee`, `phishing_link`, `other_scam`, `none_detected` | Phiên bản v0 |
| `CampaignStatus` | `draft`, `approved`, `retired` | Chỉ `approved` được công khai |
| `ContributionStatus` | `declined`, `received`, `pending_review`, `approved`, `rejected` | MVP dùng `declined` và `received`. Ba giá trị còn lại thuộc Post-MVP (Operator). |
| `AudienceGroup` | `student`, `office_worker`, `elderly`, `jobseeker`, `small_business`, `other` | |

## 3. Schema AI (đã merge)

### 3.1 `analysis.py`

**`EvidenceInput`** (nội bộ giữa API và pipeline, không phải API công khai)

| Field | Kiểu | Ràng buộc |
|---|---|---|
| `evidence_id` | str | |
| `kind` | `EvidenceKind` | |
| `order` | int | ≥ 0 |
| `text` | str \| None | |
| `data` | bytes \| None | Loại khỏi serialize và repr. Không đưa vào JSON |
| `mime` | str \| None | |

**`ReportInput`** (nội bộ): `report_id: str`, `text: str | None`, `evidences: list[EvidenceInput]`.

**`ExtractedEntity`** (LLM trích ra)

| Field | Kiểu | Ràng buộc |
|---|---|---|
| `type` | `EntityType` | |
| `value` | str | |
| `role` | `"suspect"` \| `"other"` | D2 |
| `evidence_id` | str \| None | |

**`ResolvedEntity`** (sau chuẩn hóa và tra Blocklist)

| Field | Kiểu | Ràng buộc |
|---|---|---|
| `type` | `EntityType` | |
| `normalized_value` | str | |
| `valid` | bool | |
| `role` | `"suspect"` \| `"other"` | |
| `blocklist_status` | `BlocklistStatus` | |
| `campaign_ids` | list[str] | Mặc định rỗng |

**`SuspiciousSpan`**: `evidence_id: str | None`, `text: str`, `reason: str`.

**`EvidenceSummary`**: `evidence_id: str`, `extracted_text_masked: str | None`, `quality: "good" | "low" | "unreadable"`.

**`CampaignMatch`**

| Field | Kiểu | Ràng buộc |
|---|---|---|
| `campaign_id` | str | |
| `title` | str | |
| `similarity` | float \| None | 0 đến 1. Để `None` khi `matching_unavailable` |
| `match_basis` | list[str] | Căn cứ khớp |
| `shared_points` | list[str] | Điểm giống, là câu mô tả |
| `different_points` | list[str] | Điểm khác, là câu mô tả |

**`ModelInfo`**: `provider: str`, `model_id: str`, `mode: "stub" | "real"`, `is_stub: bool`. Validator bắt buộc `is_stub` khớp với `mode`.

**`AnalysisResult`** (kết quả trả về frontend)

| Field | Kiểu | Ghi chú |
|---|---|---|
| `report_id` | str | |
| `analysis_status` | `AnalysisStatus` | |
| `risk_level` | `RiskLevel` | |
| `scenario_family` | `ScenarioFamily` | |
| `summary` | str | |
| `requested_actions` | list[str] | Hành động kẻ lừa đảo yêu cầu |
| `psychological_tactics` | list[str] | |
| `urgency` | str \| None | |
| `target_audience` | `AudienceGroup` \| None | |
| `suspicious_spans` | list[`SuspiciousSpan`] | |
| `entities` | list[`ResolvedEntity`] | Xem mục 7, vấn đề 1 |
| `matched_campaigns` | list[`CampaignMatch`] | |
| `explanation` | str | |
| `recommendations` | list[str] | |
| `limitations` | list[str] | Giới hạn của kết quả (kiro.md §4 mục 8) |
| `flags` | list[str] | Cờ tự do, ví dụ `matching_unavailable` |
| `confidence` | float | 0 đến 1 |
| `evidence_summaries` | list[`EvidenceSummary`] | |
| `model_info` | `ModelInfo` | |

Ràng buộc (validator):

- Nếu `scenario_family = none_detected` thì bắt buộc `analysis_status = insufficient_evidence` và `risk_level = low` (D1).
- Nếu `analysis_status` là `known_campaign` hoặc `known_campaign_variant` thì `matched_campaigns` không được rỗng.

### 3.2 `assistant.py`

**`ChatMessage`**: `role: "user" | "assistant"`, `content: str`.

**`ChatRequest`**

| Field | Kiểu | Ràng buộc |
|---|---|---|
| `session_id` | str \| None | |
| `report_id` | str \| None | |
| `campaign_id` | str \| None | Đúng một trong `report_id` hoặc `campaign_id` |
| `message` | str | Độ dài 1 đến 1000 ký tự |

**`ChatCitation`**: `kind: "evidence_span" | "campaign" | "knowledge"`, `ref: str`, `snippet: str`.

**`ChatResponse`**: `session_id: str`, `reply: str`, `citations: list[ChatCitation]`, `is_grounded: bool`.

### 3.3 `contribution.py`

Đóng góp là tùy chọn. Từ chối không ảnh hưởng kết quả phân tích cá nhân (kiro.md §4 mục 3).

**`ContributeRequest`**: `consent: bool`, `region_code: str | None`, `audience_group: AudienceGroup | None`, `stats_consent: bool = false`, `reporter_token: str | None` (D12).

**`ContributeResponse`**: `status: ContributionStatus`, `message: str`.

**`ContributionRecord`** (bản ghi nội bộ)

| Field | Kiểu | Ghi chú |
|---|---|---|
| `report_id` | str | |
| `consent` | bool | |
| `region_code` | str \| None | D8 |
| `audience_group` | `AudienceGroup` \| None | |
| `masked_summary` | str | Đã che PII của nạn nhân |
| `scenario_family` | `ScenarioFamily` | |
| `suspect_entities_normalized` | list[str] | Thực thể kẻ lừa đảo đã chuẩn hóa |
| `created_at` | datetime | |
| `campaign_id` | str \| None | Snapshot campaign `approved` khớp lúc đóng góp (D12) |
| `reporter_hash` | str \| None | SHA-256 hex của `reporter_token`, không lưu token thô (D12) |
| `stats_consent` | bool | Ô đồng ý riêng cho thống kê công khai |
| `is_sample` | bool | Hàng dữ liệu mẫu (D9) |

**`AggregateKey`** (khóa đếm người báo cáo khác nhau, ngưỡng k ≥ 5)

| Field | Kiểu |
|---|---|
| `period` | `"7d" \| "30d" \| "90d" \| "all"` |
| `campaign_id` | str \| None |
| `scenario_family` | `ScenarioFamily` \| None |
| `region_code` | str \| None |
| `audience_group` | `AudienceGroup` \| None |

### 3.4 Protocol (`backend/app/ai/interfaces.py`)

| Thành phần | Chủ sở hữu | Nội dung chính |
|---|---|---|
| `CampaignCandidate` | Chung | `campaign_id`, `title`, `scenario_family`, `summary`, `similarity` (có thể `None`), `entity_values` (mặc định rỗng), `psychological_tactics` và `requested_actions` (mặc định rỗng, dùng để nêu điểm khác khi variant), `status`. Chỉ chứa campaign `approved` |
| `StoredReport` | Chung | `report_id`, `status: ReportStatus`, `result: AnalysisResult \| None`, `created_at` |
| `AnalysisPipeline` | Bro | `run(report: ReportInput) -> AnalysisResult` |
| `LLMProvider` | Bro | Thuộc tính `embedding_model`, `embedding_dim`. Hàm `extract_json`, `embed`, `chat` |
| `EntityLookup` | Teammate | `resolve(entities) -> list[ResolvedEntity]`. Không gọi LLM, không gọi mạng |
| `CampaignRepository` | Teammate | `embedding_model`, `embedding_dim` (model và số chiều của vector đã lưu, D4), `search_similar(embedding, scenario_family, limit)`, `get_campaigns(ids)` |
| `ReportReader` | Teammate | `get_report(report_id) -> StoredReport \| None` |
| `ChatStore` | Teammate | `load_history(session_id, limit)`, `save_message(...)` |
| `ContributionStore` | Teammate | `save_contribution(record)`, `count_distinct_reporters(key)` |

`LLMProvider` khai báo `embedding_model` và `embedding_dim` để pipeline kiểm tra khớp model khi so sánh vector (D4).

## 4. Schema nền tảng (đặc tả T-02, chưa có code)

Teammate sở hữu các file `common`, `errors`, `reports`, `blocklist`, `outbreaks`, `knowledge` trong `backend/app/schemas/`. Phần này mô tả đặc tả đã thống nhất trong `TEAMMATE_TASKS.md`.

| Schema | Field chính | Dùng cho |
|---|---|---|
| `Page[T]` | `items`, `total`, `page`, `page_size` | Phân trang |
| `ErrorBody` | `code`, `message` (tiếng Việt), `details` (dict \| None) | Lỗi |
| `ErrorResponse` | `error: ErrorBody` | Format lỗi chung D11 |
| `AnalyzeAccepted` | `report_id`, `status` | `POST /api/reports/analyze` trả 202 |
| `EvidenceView` | `evidence_id`, `kind`, `order`, `signed_url` (\| None), `text_preview_masked` (\| None) | Bằng chứng trong report |
| `ReportResponse` | `report_id`, `status: ReportStatus`, `created_at`, `evidences: list[EvidenceView]`, `result: AnalysisResult \| None`, `error: ErrorBody \| None` | `GET /api/reports/{id}` |
| `BlocklistLookupResponse` | `type`, `normalized_value`, `display_value`, `status: BlocklistStatus`, `report_count` (\| None), `first_reported_at`, `last_reported_at`, `related_campaign_ids`, `is_sample`, `disclaimer`, `recommendations` | `GET /api/blocklist/lookup`. Khi `no_report_found`, `disclaimer` bắt buộc nói "chưa có báo cáo không có nghĩa là an toàn" |
| `OutbreakListItem` | `id`, `title`, `scenario_family`, `status`, `first_seen`, `last_seen`, `report_count` (\| None), `count_hidden: bool`, `audience_groups`, `is_sample` | Danh sách Ổ dịch |
| `CampaignDetail` | Kế thừa `OutbreakListItem`, thêm `summary`, `psychological_tactics`, `indicators`, `timeline: [{date, event}]`, `sample_snippets_masked`, `related_entities` (tối đa 10), `variants`, `period_note` | `GET /api/outbreaks/campaigns/{id}` |
| `MapResponse` | `campaign_id`, `campaign_title`, `period`, `regions: [{code, name, reporter_count (\| None), count_hidden: bool}]`, `is_sample`, `note` | Bản đồ theo một chiến dịch (P1, D12) |
| `RegionStats` | `code`, `name`, `campaign_id`, `period`, `reporter_count`, `report_total`, `last_reported_on` (cả ba \| None), `count_hidden`, `is_sample`, `note` | P1, D12 |
| `RegionCampaigns` | Danh sách campaign theo tỉnh/thành | P1, chưa cài (501) |
| `KnowledgeTopicSummary` | `slug`, `title`, `scenario_family`, `summary` | Kiến thức (P1) |
| `KnowledgeTopic` | Kế thừa summary, thêm `body_markdown`, `is_sample` | Kiến thức (P1) |

Mã lỗi chuẩn: `validation_error`, `empty_input`, `too_many_images`, `file_too_large`, `unsupported_media_type`, `report_not_found`, `analysis_timeout`, `provider_unavailable`, `rate_limited`, `invalid_phone`, `invalid_bank_account`, `invalid_url`, `service_not_configured`, `already_contributed`, `report_not_ready`, `not_found`.

Tham số `type` của Blocklist lookup là `url`, `phone` hoặc `bank_account`. Giá trị `domain` không nằm trong tham số này, `url` nhận cả URL lẫn tên miền (T-06).

## 5. Bảng cơ sở dữ liệu (đặc tả, chưa có migration)

Database là Supabase PostgreSQL có pgvector. Khóa chính là `uuid` với `gen_random_uuid()`, trừ khi ghi khác.

### 5.1 Bảng do Teammate tạo (T-04)

**`reports`**

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | uuid | |
| `status` | text | `ReportStatus` |
| `consent_status` | text | |
| `analysis_result` | jsonb | `AnalysisResult` |
| `error` | jsonb | `ErrorBody` khi `failed` |
| `created_at` | timestamptz | |
| `expires_at` | timestamptz | Mặc định `now() + 30 ngày`. Job `purge_expired.py` xóa khi quá hạn |

**`evidences`**: `id`, `report_id` (FK `reports`), `kind`, `position` (int), `storage_path` (text, null), `mime` (text, null), `text_content` (text, null, lưu bản đã che PII), `quality` (text, null), `created_at`.

**`extracted_entities`**: `id`, `report_id` (FK), `entity_type`, `normalized_value`, `role`, `created_at`. Chỉ lưu entity có `role = suspect` (D2).

**`campaigns`**

| Cột | Kiểu |
|---|---|
| `id` | text (slug), khóa chính |
| `title`, `scenario_family`, `summary`, `status` | text |
| `requested_actions`, `psychological_tactics`, `indicators`, `timeline`, `audience_groups` | jsonb |
| `first_seen`, `last_seen` | timestamptz |
| `report_count`, `distinct_reporters` | int |
| `is_sample` | bool |
| `created_at` | timestamptz |

**`campaign_reports`**: `campaign_id` (FK), `report_id` (FK), `similarity` (real), `basis` (jsonb).

**`blocklist_entities`**: `id`, `entity_type`, `normalized_value`, `display_value`, `status` (`BlocklistStatus`), `report_count` (int), `first_reported_at`, `last_reported_at`, `campaign_id` (null), `is_sample` (bool). Ràng buộc unique `(entity_type, normalized_value)`. `display_value` do seed loader sinh từ `value` của fixture (fixture không có trường này, xem `docs/DATA_MAU.md` mục 6.6). Chỉ mục trên `(entity_type, normalized_value)`.

**`alerts`**: `id`, `campaign_id` (FK), `title`, `body`, `status`, `approved_at`, `is_sample`.

**`chat_sessions`**: `id`, `report_id` (null), `campaign_id` (null), `created_at`.

**`chat_messages`**: `id`, `session_id` (FK), `role`, `content`, `created_at`.

**`contributions`**: `id`, `report_id` (unique, FK), `status` (`ContributionStatus`), `region_code` (null), `audience_group` (null), `masked_summary` (null), `scenario_family` (null), `suspect_entities` (jsonb), `created_at`, và từ migration `202612021500`: `campaign_id` (FK `campaigns`, `ON DELETE SET NULL`, null), `reporter_hash` (null, CHECK 64 ký tự hex), `stats_consent` (mặc định `false`), `is_sample` (mặc định `false`). Chỉ mục có điều kiện `(campaign_id, region_code, created_at)` cho truy vấn tổng hợp (D12). Chỉ mục trên `evidences(report_id)` và `extracted_entities(report_id)`.

### 5.2 Bảng do Bro tạo (B-09)

**`campaign_embeddings`**

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `campaign_id` | text (FK `campaigns`) | |
| `model` | text | Tên model embedding, ví dụ `voyage-4-lite` |
| `dim` | int | Số chiều, 1024 theo D3 |
| `embedding` | `vector(1024)` | Đổi số chiều cần PR contract |
| `created_at` | timestamptz | |

Đặc tả chưa ghi khóa chính. Đề xuất `(campaign_id, model)` để một campaign có thể có vector từ nhiều model, nhưng pipeline chỉ dùng một model tại một thời điểm (D4).

### 5.3 Lưu trữ ảnh

Ảnh gốc nằm trong bucket Supabase Storage `evidence`, chế độ private. Bucket này không có bảng. Đường dẫn lưu trong `evidences.storage_path`.

## 6. Ràng buộc quyền riêng tư ảnh hưởng schema

- Chỉ entity `suspect` vào `extracted_entities` và Blocklist workflow (D2). Số điện thoại, email, CCCD và tài khoản `other` bị che trong `masked_text` và không lưu thô.
- `ContributionRecord.masked_summary` và `evidences.text_content` chỉ chứa bản đã che PII của nạn nhân.
- Số liệu theo khu vực hoặc nhóm chỉ hiện khi có ít nhất 5 người báo cáo khác nhau (k ≥ 5). Dưới ngưỡng thì trả `count = null` và `hidden = true` (hoặc `count_hidden = true`).
- Log không chứa body request, OCR chưa che hay giá trị tra cứu Blocklist.

## 7. Vấn đề còn mở (phát hiện khi viết tài liệu)

1. **`AnalysisResult.entities` cho phép `role = "other"`.** Schema không ép chỉ có `suspect`. Pipeline phải lọc theo D2 trước khi trả kết quả. Nếu muốn schema tự chặn thì phải mở PR contract.
2. ~~`ContributionRecord` không có field `status`~~ **Đã giải quyết (MVP):** trạng thái nằm trong bảng `contributions.status`. `ContributionRecord` là bản ghi nội bộ, không mang trạng thái.
3. **Đặc tả `campaign_embeddings` chưa có khóa chính.** Cần chốt trước khi viết migration B-09.
4. **`BRO_TASKS.md` trên `dev` còn ghi embedding là Gemini** (bước 0 của B-06 và các chỗ liên quan). Đây là bản cũ. Quyết định hiện tại là Voyage `voyage-4-lite`, 1024 chiều (D3). PR #7 sửa phần này, nhưng chưa merge. Tài liệu này dùng Voyage.
5. **`flags` và `limitations` là danh sách chuỗi tự do.** Nên chốt danh sách giá trị hợp lệ, ít nhất cho `matching_unavailable`, để UI xử lý đúng.
6. **`SuspiciousSpan.text` và `ExtractedEntity` không được schema ép đã che PII.** Đây là trách nhiệm của pipeline (kiro.md §12).
7. **Giữ bản ghi đóng góp sau khi report bị purge (chưa quyết).** `contributions.report_id` là `ON DELETE SET NULL`, nên bản ghi còn lại sau khi report bị xóa. Nội dung còn gồm tóm tắt đã che, tỉnh/thành, nhóm đối tượng và thực thể kẻ lừa đảo. Cần đánh giá nguy cơ nhận diện ngược khi tổ hợp hiếm, rồi mới quyết định giữ hay xóa. Chưa triển khai. Lưu ý: `campaign_id`, `reporter_hash` và `stats_consent` nằm trong cùng bản ghi nên cũng còn lại sau purge; thống kê tổng hợp tiếp tục đếm các hàng này, vì vậy quyết định giữ hay xóa cũng ảnh hưởng số liệu bản đồ.
