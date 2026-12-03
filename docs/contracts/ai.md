# Contract AI (Bro sở hữu)

Tài liệu này mô tả các schema, Protocol và ví dụ JSON của phần AI. Nguồn enum và quyết định: `.kiro/steering/kiro.md` §6, §7.

Đây là hợp đồng giữa phần AI (Bro) và nền tảng (Teammate). Mọi đổi tên field, đổi kiểu hoặc đổi giá trị enum phải đi qua PR `contract` có người kia duyệt, và PR đó phải merge trước PR code phụ thuộc vào nó.

Toàn bộ ví dụ là dữ liệu giả lập: `model_info.mode = "stub"`, `is_stub = true`, domain dùng TLD `.example`, số điện thoại dạng `0900000xxx`, tài khoản dạng `9999xxxxxxxx`.

## 1. Vị trí file

| Nội dung | File |
|---|---|
| Enum (một nơi duy nhất) | `backend/app/schemas/ai_enums.py` |
| Phân tích báo cáo | `backend/app/schemas/analysis.py` |
| Trợ lý hỏi đáp | `backend/app/schemas/assistant.py` |
| Đóng góp dữ liệu | `backend/app/schemas/contribution.py` |
| Protocol giữa AI và nền tảng | `backend/app/ai/interfaces.py` |
| Ví dụ JSON | `docs/contracts/examples/*.json` (10 file) |
| Test kiểm tra contract | `backend/tests/ai/test_contract_examples.py` |

Thư mục `docs/contracts/examples/` cũng có file ví dụ của Teammate (`report_`, `blocklist_`, `outbreak_`, `knowledge_`, `error_`). Các file đó không thuộc phạm vi kiểm tra của tài liệu này và của test `test_ai_example_files_match_expected`.

Tất cả model dùng Pydantic v2 với `extra="forbid"`, nên field lạ bị từ chối.

## 2. Enum

Giá trị chuỗi khớp `kiro.md` §7. Test `test_enum_values_match_steering` kiểm tra từng giá trị.

| Enum | Giá trị |
|---|---|
| `AnalysisStatus` | `known_campaign`, `known_campaign_variant`, `novel_candidate`, `insufficient_evidence` |
| `ReportStatus` | `processing`, `completed`, `failed` |
| `BlocklistStatus` | `reported`, `pending_verification`, `no_report_found` |
| `EntityType` | `url`, `domain`, `phone`, `bank_account` |
| `RiskLevel` | `low`, `medium`, `high` |
| `EvidenceKind` | `text`, `image` |
| `ScenarioFamily` | `fake_recruitment`, `bank_or_authority_impersonation`, `investment_scam`, `loan_scam`, `advance_fee`, `phishing_link`, `other_scam`, `none_detected` |
| `CampaignStatus` | `draft`, `approved`, `retired` |
| `ContributionStatus` | `declined`, `received`, `pending_review`, `approved`, `rejected` |

`received` (MVP): hệ thống đã tiếp nhận đóng góp. Không đồng nghĩa dữ liệu đã xác minh hoặc công khai. `pending_review`, `approved`, `rejected` là trạng thái của quy trình Operator, thuộc Post-MVP.
| `AudienceGroup` | `student`, `office_worker`, `elderly`, `jobseeker`, `small_business`, `other` |

`EntityType` không có giá trị `email`. Email là PII và bị che trong `masked_text`, không đi vào bảng thực thể.

## 3. Phân tích báo cáo (`analysis.py`)

### 3.1 Kiểu nội bộ (không phải API)

- `EvidenceInput`: một bằng chứng của một report. `data` (bytes ảnh) không được xuất ra JSON và không hiện trong `repr`.
- `ReportInput`: đầu vào của pipeline. Một lần gửi là một report. Nhiều ảnh là nhiều `EvidenceInput` của cùng một report.

### 3.2 Kiểu trả về

`AnalysisResult` là kết quả đầy đủ. Các thành phần:

| Nhóm | Field |
|---|---|
| Định danh và trạng thái | `report_id`, `analysis_status`, `risk_level`, `scenario_family`, `confidence` (0 đến 1) |
| Nội dung | `summary`, `requested_actions`, `psychological_tactics`, `urgency`, `target_audience`, `suspicious_spans` |
| Thực thể | `entities` (`ResolvedEntity`, có `blocklist_status` và `campaign_ids`) |
| Đối chiếu | `matched_campaigns` (`CampaignMatch`) |
| Giải thích | `explanation`, `recommendations`, `limitations`, `flags` |
| Bằng chứng | `evidence_summaries` (`quality`: `good`, `low`, `unreadable`; `extracted_text_masked` là `null` khi không đọc được) |
| Model | `model_info` (`provider`, `model_id`, `mode`, `is_stub`) |

Mọi chuỗi hiển thị cho người dùng (`summary`, `explanation`, `recommendations`, `limitations`) viết bằng tiếng Việt.

### 3.3 Bất biến được kiểm tra bởi schema

1. `scenario_family = none_detected` chỉ hợp lệ khi `analysis_status = insufficient_evidence` và `risk_level = low`. Đây là quyết định D1.
2. `analysis_status` là `known_campaign` hoặc `known_campaign_variant` thì `matched_campaigns` không được rỗng.
3. `model_info.is_stub` phải khớp `mode`: `mode = "stub"` thì `is_stub = true`, và ngược lại. Điều này chặn kết quả stub bị gắn nhãn thật.
4. `confidence`, `similarity` nằm trong khoảng 0 đến 1.

Các bất biến khác (số ảnh tối đa, kích thước, định dạng file, độ dài text) thuộc vùng kiểm tra đầu vào của Teammate (D6), không nằm trong schema.

### 3.4 Quyết định D1 và D2

- **D1, nội dung hợp lệ nhưng không có dấu hiệu lừa đảo:** trả `insufficient_evidence`, `risk_level = low`, `scenario_family = none_detected`, kèm `explanation` ("không thấy dấu hiệu lừa đảo rõ ràng") và `limitations`. Không có nhãn thứ năm.
- **D2, vai trò thực thể:** LLM trích từng thực thể với `role` là `suspect` hoặc `other`. Chỉ `suspect` đi vào Blocklist workflow. Số điện thoại, email, CCCD/CMND và tài khoản có `role = other` bị che trong văn bản hiển thị và không lưu thô.

## 4. Trợ lý (`assistant.py`)

- `ChatRequest`: `message` từ 1 đến 1000 ký tự. Phải có **đúng một** trong `report_id` hoặc `campaign_id`, nếu không sẽ bị từ chối.
- `ChatResponse`: `reply`, `citations` (`kind` là `evidence_span`, `campaign` hoặc `knowledge`), và `is_grounded`. `is_grounded = false` nghĩa là câu trả lời không dựa trên trích dẫn nào.

## 5. Đóng góp dữ liệu (`contribution.py`)

- Đóng góp là tùy chọn. `consent = false` là một lựa chọn hợp lệ, không ảnh hưởng đến phân tích cá nhân (kiro.md §4 mục 3).
- `ContributeRequest.region_code` là mã tỉnh/thành hai chữ số trong `data/sample/geo/regions.json` (D8), tùy chọn.
- `ContributeRequest.stats_consent` (mặc định `false`) là ô đồng ý riêng cho thống kê tổng hợp công khai. `reporter_token` (tùy chọn, 16 đến 64 ký tự `A-Za-z0-9_-`) là mã ngẫu nhiên do trình duyệt tạo; server chỉ lưu SHA-256 của nó (D12).
- `ContributionRecord` là bản ghi nội bộ. `masked_summary` đã che PII của nạn nhân. Thêm `campaign_id` (snapshot campaign khớp lúc đóng góp), `reporter_hash` (SHA-256 hex 64 ký tự), `stats_consent`, `is_sample`.
- `AggregateKey` dùng để đếm số người báo cáo khác nhau, nay có `campaign_id`. Thống kê chỉ hiển thị khi số người đó từ 5 trở lên (k ≥ 5).
- `ContributeResponse.message` có hai giá trị khi `status=received`: mặc định `"Đã tiếp nhận đóng góp. Dữ liệu chưa được xác minh và không được dùng cho thống kê công khai."`; khi bản ghi đủ điều kiện được đếm (`stats_consent`, có `reporter_hash`, có `region_code`, có `campaign_id`): `"Đã tiếp nhận đóng góp. Đóng góp này có thể được tính vào thống kê tổng hợp công khai theo chiến dịch và tỉnh/thành, chỉ hiển thị khi có ít nhất 5 người báo cáo khác nhau. Dữ liệu chưa được xác minh."`. UI hiển thị nguyên văn `message`. Hằng số nằm ở `backend/app/api/contribution.py`.
- `campaign_id` chỉ được gắn khi kết quả không phải stub, `analysis_status` là `known_campaign` hoặc `known_campaign_variant`, `confidence ≥ 0,5` và có campaign khớp `approved`. Thông điệp "có thể được tính" dựa trên điều kiện tính trước khi ghi; nếu campaign không còn `approved` lúc ghi thì `campaign_id` là NULL và bản ghi không được đếm.

## 6. Protocol (`interfaces.py`)

| Protocol | Chủ sở hữu | Ghi chú |
|---|---|---|
| `AnalysisPipeline.run` | Bro | Trả `AnalysisResult`. |
| `LLMProvider` | Bro | `extract_json`, `embed`, `chat`, và hai thuộc tính `embedding_model`, `embedding_dim` (bắt buộc để so khớp vector, D4). Không định nghĩa model cụ thể ở đây. |
| `EntityLookup.resolve` | Teammate cài | Không gọi LLM, không gọi mạng. |
| `CampaignRepository` | Teammate cài | Chỉ trả campaign `approved`. Khai báo `embedding_model` và `embedding_dim` của vector đã lưu (`voyage-4-lite`, 1024), để pipeline so khớp với cấu hình hiện tại (D4). |
| `ReportReader.get_report` | Teammate cài | Trả `StoredReport` hoặc `None`. |
| `ChatStore` | Teammate cài | Lịch sử và tin nhắn theo `session_id`. |
| `ContributionStore` | Teammate cài | Lưu đóng góp và đếm người báo cáo khác nhau. |

`CampaignCandidate` và `StoredReport` là model phụ trợ, định nghĩa cùng file. `build_pipeline(...)` không nằm trong file này; B-03 viết ở `backend/app/ai/pipeline.py`.

## 7. Flags đã dùng

`flags` là danh sách chuỗi. Các giá trị hiện có:

| Flag | Ý nghĩa | Task dự kiến |
|---|---|---|
| `stub` | Kết quả từ provider giả | B-03 |
| `low_quality_image` | Có ảnh quá mờ hoặc bị cắt | B-08 |
| `possible_prompt_injection` | Nội dung có mẫu tấn công prompt. Không chặn phân tích. | B-07 |
| `matching_unavailable` | Không đối chiếu được vector, chỉ dựa trên thực thể và chỉ báo (D4) | B-09 |

## 8. Ánh xạ sang UI

| Trạng thái | Hiển thị |
|---|---|
| `known_campaign`, `known_campaign_variant` | Nêu tên chiến dịch đã biết. Với `variant`, nói rõ đây là biến thể. |
| `novel_candidate` | "Ứng viên cần xem xét", không gọi là chiến dịch đã xác nhận, không công khai. |
| `insufficient_evidence` | Nêu rõ thiếu bằng chứng. Với `none_detected`, ghi "không thấy dấu hiệu lừa đảo rõ ràng" và hiển thị `limitations`. |
| `BlocklistStatus.no_report_found` | Ghi rõ "không có báo cáo" không đồng nghĩa an toàn. |

Kết quả nào cũng hiển thị `limitations`: AI hỗ trợ ra quyết định, không thay thế xác minh của con người.

## 9. Ví dụ JSON

| File | Nội dung |
|---|---|
| `analysis_known_campaign.json` | Khớp chiến dịch đã biết, thực thể đã báo cáo |
| `analysis_known_variant.json` | Biến thể của chiến dịch đã biết, một thực thể đang chờ xác minh |
| `analysis_novel_candidate.json` | Ứng viên mới, không khớp chiến dịch nào, thực thể `no_report_found` |
| `analysis_insufficient_evidence.json` | Ảnh không đọc được |
| `analysis_legitimate.json` | Nội dung hợp lệ, không có dấu hiệu lừa đảo (D1) |
| `assistant_chat_request.json` | Hỏi trong phạm vi một report |
| `assistant_chat_response.json` | Trả lời có trích dẫn |
| `contribute_request_accept.json` | Đồng ý đóng góp |
| `contribute_request_decline.json` | Từ chối đóng góp |
| `contribute_response_received.json` | Đóng góp đã được tiếp nhận (MVP) |

Test `test_contract_examples.py` validate từng file với đúng model và kiểm tra đủ bốn trạng thái phân tích cùng trường hợp hợp lệ.

## 10. Thay đổi contract

1. Mở PR riêng, gắn label `contract`, nhờ Teammate review.
2. Cập nhật luôn file trong `docs/contracts/examples/` và test.
3. Merge trước PR code phụ thuộc vào thay đổi.
4. Không đổi field đã tích hợp mà chưa có PR `contract` được duyệt.
