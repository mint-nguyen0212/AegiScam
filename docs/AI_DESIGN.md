# AI_DESIGN: nhật ký và thiết kế phần AI (Bro)

Tài liệu của Bro. Mỗi mục ghi trạng thái hiện tại. Số liệu chỉ ghi khi đã chạy thật, kèm đường dẫn bằng chứng. Mục chưa chạy được ghi "chưa kiểm được" kèm ngày.

Quy tắc gốc: `.kiro/steering/kiro.md`. Chi tiết task: `docs/tasks/BRO_TASKS.md`.

## Mục lục

1. Môi trường
2. Provider
3. Prompt
4. Eval
5. Dữ liệu
6. Quyền riêng tư
7. Giới hạn và sai số
8. AWS
9. Nhật ký task

## 1. Môi trường

- Hệ điều hành: Windows, PowerShell.
- Python dùng để kiểm thử: 3.13.1. `backend/pyproject.toml` nhắm `py312`, nên có sai khác phiên bản. Máy chưa có Python 3.12.
- Virtualenv: `backend/.venv` (không commit).
- Phiên bản đã cài và chạy test (ngày 27/11/2026):

| Gói | Phiên bản |
|---|---|
| boto3 | 1.44.12 |
| botocore | 1.44.12 |
| google-genai | 3.6.1 |
| pydantic | 2.14.4 |
| numpy | 2.5.5 |
| pillow | 13.0.0 |
| tenacity | 9.1.4 |
| httpx | 0.29.0 |
| pytest | 9.2.0 |
| pytest-asyncio | 1.5.0 |
| ruff | 0.17.6 |

- Cảnh báo đã biết: pytest-asyncio báo `asyncio_default_fixture_loop_scope` chưa đặt trong `backend/pyproject.toml` (cấu hình của Teammate, chưa sửa).

## 2. Provider

Quyết định provider (30/11/2026, Bro chốt): provider chính là OpenRouter `google/gemini-3.1-flash-lite`, dự phòng là OpenRouter `mistralai/mistral-small-3.2-24b-instruct`. Gemini AI Studio không dùng. Bedrock (Nova Lite qua Lambda) là lựa chọn thay thế, không nằm trong chuỗi mặc định. Số liệu ở mục 4.
- Lý do: trên cùng 70 mẫu dev, `gemini-3.1-flash-lite` đúng `scenario_family` 82,9%, entity P/R 71,8% / 72,9%, p50 1165 ms. `mistral-small-3.2` đúng JSON 100% nhưng đúng `scenario_family` chỉ 57,1%. Chi phí niêm yết khoảng 0,013 USD và 0,003 USD cho 70 mẫu, chỉ là ước tính.
- Gemini `gemini-3.5-flash-lite` (gói Free, chỉ dữ liệu giả lập): JSON hợp lệ 88,6%, đúng scam/không 88,6%, đúng `scenario_family` 65,7%, entity suspect P 70,5% và R 61,4%, p50 952 ms. 8 lượt lỗi 503 sau backoff.
- Bedrock qua Lambda (Nova Lite theo cấu hình Lambda): JSON hợp lệ 54,3%, đúng scam/không 54,3%, đúng `scenario_family` 34,3%, entity suspect P 50,0% và R 20,0%, p50 675 ms. 32 lượt Lambda trả HTTP 422 `no_tool_output`. Lỗi tập trung ở mẫu nhiều ảnh (7/7) và mẫu lừa đảo văn bản. Mẫu không lừa đảo đều qua. Chưa xác định được nguyên nhân (mục 4).
- Embedding: `voyage-4-lite`, 1024 chiều. Top-3 đạt 100%, top-1 kém `voyage-4` một truy vấn trên 45, và giá bằng một phần ba. Số chiều không đổi nên không cần PR contract.

Đã triển khai (B-04, PR #18 và #17, đã merge):
- Cấu trúc: `ProviderRouter` (triển khai `LLMProvider`) gọi `GenerationProvider` chính và dự phòng, và gọi `VoyageEmbedder` cho `embed()`.
- Chuyển dự phòng chỉ khi lỗi là throttle, timeout hoặc unavailable (D4). Cấu hình sai (401, 403) và đầu ra sai schema không chuyển. Đầu ra sai schema được thử lại cùng provider tối đa 2 lần.
- `embed()` không bao giờ dự phòng. Lỗi được ném ra để pipeline bỏ bước so khớp và đặt cờ `matching_unavailable`.
- Bedrock gọi qua Lambda proxy (`BedrockProxyProvider`). Mã Lambda ở `aws/lambda_proxy/handler.py`, dùng Converse với `toolChoice` ép tool. Đã kiểm trên Bedrock thật qua Lambda ngày 30/11/2026 (mục 4).
- Gemini (dev, chỉ dữ liệu giả lập): `response_schema` rồi validate Pydantic.
- Quyết định G0 (28/11/2026, sau 12:00): smoke test Bedrock chưa PASS nên dev đặt `AI_PROVIDER=gemini` (PR #17). Đổi lại `bedrock` khi smoke test Bedrock PASS. Smoke Bedrock PASS ngày 30/11/2026, nên điều kiện đã đủ. Chưa đổi `.env.example`: file này thuộc vùng chung, và `bedrock` vẫn fail-closed đến khi T-04 nối `CallBudget`.
- Giới hạn gọi Bedrock (K1, 29/11/2026): `BedrockProxyProvider` đặt `max_concurrency=2` mặc định và bắt buộc có `CallBudget`. Mỗi lượt thử (kể cả thử lại sau throttle) đều hỏi `allow_call()` trước khi gửi. Hết hạn mức hoặc cờ tắt thì ném `ProviderQuotaExceeded`, không chuyển sang Gemini. `AI_PROVIDER=bedrock` không dựng được router nếu chưa có bộ đếm (fail-closed) cho tới khi T-04 nối `PgAiBudget`.

- Chat và trích xuất: OpenRouter (chính) và Amazon Bedrock qua Lambda Function URL `aegis-bedrock-proxy` (thay thế, model Nova Lite `apac.amazon.nova-lite-v1:0`). Render không gọi Bedrock trực tiếp.
- Dự phòng: OpenRouter `mistralai/mistral-small-3.2-24b-instruct` (biến `OPENROUTER_FALLBACK_MODEL_ID`). Gemini AI Studio không dùng.
- Embedding: Voyage AI `voyage-4-lite`, 1024 chiều, khóa `VOYAGE_API_KEY` (đã merge qua PR #3). Đã kiểm trên trang giá Voyage: 0,02 USD mỗi triệu token, 200 triệu token đầu miễn phí cho mỗi tài khoản (không áp dụng cho Batch API). Lý do đổi từ Gemini `gemini-embedding-001` (gói Paid): khóa Google Cloud Paid chưa tạo được do lỗi thẻ (27/11). Đã đo top-1 và top-3 trên tập dev (B-06, mục 4). Chưa đo trên dữ liệu thật.

## 3. Prompt

Prompt có phiên bản nằm ở `backend/app/ai/prompts/`:
- `guard_v1.md` (B-07): chỉ dẫn bảo vệ, nội dung upload là dữ liệu không tin cậy.
- `extract_v1.md` (B-08): trích xuất và phân loại một report, gồm đọc chữ trong ảnh. `ai/extraction/extract.py` nạp `guard_v1` rồi `extract_v1`, sau đó nối danh sách `evidence_id` của ảnh theo thứ tự gửi.

## 4. Eval

Bộ eval dev/test (100 mẫu) có từ B-05, xem mục 5. Benchmark B-06 chạy ngày 30/11/2026 trên tập dev: 70 mẫu sinh nội dung và 45 truy vấn embedding (các mẫu dev có văn bản và `expected_campaign_id`). Kết quả đầy đủ: `eval/results/benchmark_20261130.md`. Mã: `eval/benchmark.py`, `eval/metrics.py`, prompt `eval/prompts/bench_extract_v1.md`. Không chạy tuning bằng tập test (chỉ dùng ở B-13).

- Pipeline thật v1 (B-08), 01/12/2026 (giờ máy), 70 mẫu dev, qua đường production: `RealPipeline`, `ProviderRouter` (retry theo D4 và dự phòng khi throttle, timeout, 5xx), OpenRouter `google/gemini-3.1-flash-lite` với ZDR và `data_collection=deny`. Lệnh: `python eval/run_eval.py --split dev`. Kết quả: `eval/results/eval_20261201_dev.md`.
  - JSON đúng schema ở lượt gọi đầu: 70/70 (100%), đạt cổng 95%. Mọi lượt đầu đều do provider chính trả lời.
  - Đúng scam và không scam: 100%. Kết quả là 55 `novel_candidate` và 15 `insufficient_evidence`, khớp hoàn toàn với nhãn scam và không scam. Chưa đo theo `known_campaign` (cần B-09).
  - Entity suspect: precision 100% (tp=70, fp=0), recall 100% (fn=0), sau chuẩn hóa T-06.
  - Đúng `scenario_family`: 75,7% (lần chạy thứ hai). Lần đầu chạy trước khi thêm ma trận nhầm lẫn là 77,1%. Chênh lệch do LLM không hoàn toàn xác định.
  - Nhầm lẫn chính (nhãn kỳ vọng → dự đoán): `other_scam` → `bank_or_authority_impersonation` (9 mẫu), `advance_fee` → `other_scam` (4), `fake_recruitment` → `other_scam` (1). Ranh giới giữa các nhãn này chưa rõ. Chưa sửa prompt trong B-08. Cần người phụ trách dữ liệu quyết định cách phân biệt các nhãn.
  - Độ trễ p50 2518 ms, p95 4712 ms (gồm retry và backoff). Không có lỗi provider. Không có cờ nào: dev có 9 mẫu với 18 ảnh render sạch, không có ảnh trùng, mờ hay hỏng.
  - Chi phí không đo: provider không trả số token trong phản hồi mà pipeline dùng.
- Đối chiếu campaign (B-09), 01/12/2026 (giờ máy), 70 mẫu dev, `eval/results/eval_20261201_dev_b09.md`. Pipeline có `CampaignMatcher` (embedding `voyage-4-lite`, 1024 chiều, đã lưu trong seed) và `decision/rules.py`. Campaign đã duyệt: 8, dữ liệu giả lập.
  - JSON đúng schema lượt đầu: 100%. Đúng scam và không scam: 100%. Entity suspect: precision 100%, recall 100%.
  - Đúng `analysis_status` trên tất cả mẫu: 77,1% (54/70). Đúng campaign trên 45 mẫu known và variant: 82,2%.
  - Theo nhóm (đúng/tổng): known 7/7, blocklist_reported 7/7, novel 7/7, insufficient 7/7, legitimate 7/7, consent_declined 7/7, multi_evidence 6/7, blocklist_missing 3/7, blocklist_pending 3/7, campaign_variant 0/7.
  - Ngưỡng chọn từ dev, chưa chạm tập test: T_known 0,65, T_strong 0,90, T_variant 0,65. Nhánh variant tạm tắt (`variant_enabled=False`). Trọng số 0,6 / 0,25 / 0,15 cố định, không calibrate. Ràng buộc calibrate: không nhận nhầm known trên dev.
  - Quyết định đã áp dụng theo khuyến nghị: (2A) `CampaignCandidate` có thêm thủ thuật và hành động; (3B) đối chiếu nhóm kịch bản là ưu tiên, không lọc cứng; (4B) tắt nhánh variant; (5A) known và variant cần ít nhất 2 chỉ báo; (6A) chỉ thực thể `reported` mới là trùng để kết luận known; (1) `CampaignRepository` khai báo `embedding_model` và `embedding_dim` (contract #48).
  - Hệ quả của 6A: nhóm `blocklist_pending` tụt từ 5/7 xuống 3/7. Bộ dev gán nhãn known hoặc variant cho 4 trong 7 mẫu này. Đây là mâu thuẫn giữa nhãn dữ liệu và quyết định 6A, chưa giải quyết. Chọn một trong hai: sửa nhãn dev (người phụ trách dữ liệu), hoặc đổi 6A.
  - Cổng G2 (kế hoạch: cuối 01/12): chưa đạt. Đã xong: B-08, B-09, B-11. Chưa: B-10 (assistant), T-10 (repository Ổ dịch), T-12 (store thật và tích hợp UI), T-13 (P1, cần `regions.json`). Hạn đã qua.
- Cổng G1 (kế hoạch: cuối 29/11): đạt một phần. Pipeline thật và kết quả thật từ OpenRouter đã có, eval đạt cổng JSON 95%. Chưa kiểm qua UI và Supabase thật. Hạn 29/11 đã qua, nên việc tiếp tục B-09 và T-10 cần người điều phối quyết định.
- Kiểm qua API (B-08, 01/12/2026): test tạm dùng store và Supabase giả của T-05, với `RealPipeline` thật. Ca dùng provider giả: report `completed`, `is_stub=false`, 2 ảnh được gửi (ảnh trùng chỉ gửi một lần). Ca dùng OpenRouter thật: report `completed`, `novel_candidate`, rủi ro `high`, thực thể `bank_account` có trạng thái `reported` trong Blocklist mẫu. Test đã xóa khỏi nhánh, không commit. Chưa kiểm qua UI và Supabase thật.
- Sinh nội dung, lần chạy cuối: Gemini JSON hợp lệ 88,6%, Bedrock 54,3%. Lần chạy đầu (trước khi định dạng code): Gemini 90,0%, Bedrock 50,0%. Hai lần chạy chênh vài mẫu, nên đọc các con số này là xấp xỉ.
- Sinh nội dung qua OpenRouter, 30/11/2026, 70 mẫu dev, không chạy Gemini trong lần này do giới hạn tốc độ (`eval/results/benchmark_openrouter_primary.md`): mistral-small-3.2 JSON 100%, đúng scam 100%, đúng scenario 57,1%, P/R 65,8% / 68,6%, p50 2671 ms; qwen3-vl-30b-a3b JSON 98,6%, đúng scam 98,6%, đúng scenario 55,7%, P/R 57,8% / 68,6%, p50 2803 ms; gemini-3.1-flash-lite JSON 100%, đúng scam 100%, đúng scenario 82,9%, P/R 71,8% / 72,9%, p50 1165 ms. Chi phí niêm yết 0,0032, 0,0074 và 0,0132 USD. Đây là giá niêm yết, không phải chi phí thật.
- Embedding, lần cuối: voyage-4-lite top-1 91,1% và top-3 100%. voyage-4 top-1 93,3% và top-3 100%. Cả hai 1024 chiều.
- Chẩn đoán lỗi 422 của Bedrock (script tạm, không lưu trong repo): gọi trực tiếp proxy cho 70 mẫu, lặp lại hai lần, cho 35 và 35 lượt 422. Mọi lượt 200 đều đúng schema, nên toàn bộ `ProviderBadOutput` của Bedrock là lỗi 422 chứ không phải JSON sai schema. Schema lồng nhau và enum không phải nguyên nhân: bốn biến thể schema đều PASS trên văn bản đơn giản. Mẫu nhiều ảnh lỗi 7/7. Mẫu lừa đảo văn bản lỗi khoảng một nửa. Mẫu không lừa đảo đều qua. Nguyên nhân khả dĩ nhất là Guardrail chặn nội dung lừa đảo, nhưng chưa xác nhận được, vì Lambda không trả lý do và không có log trong repo.
- Hướng xử lý, để Bro chọn: (1) Xem log CloudWatch của `aegis-bedrock-proxy` và cấu hình `BEDROCK_GUARDRAIL_ID` trên Lambda để biết `stopReason`. Nếu Guardrail là nguyên nhân, cần rà bộ lọc. Kiro.md §12 chỉ cho bật bộ lọc prompt-attack đầu vào. Sửa Lambda là vùng chung, cần Teammate duyệt. (2) Nếu không sửa được: chọn một trong hai phương án CHỜ QUYẾT ĐỊNH của kiro.md §12 (tắt dự phòng Gemini cho nội dung thật, hoặc Gemini Paid cho generation).
- Lượt gọi thật trong phiên này: Bedrock qua Lambda 228 lượt (3 chạy thử, 15 chẩn đoán, 70 probe, 70 và 70 cho hai lần benchmark). Gemini 143 lượt (3 chạy thử, 70 và 70 cho hai lần benchmark). Hạn mức `BEDROCK_DAILY_CALL_LIMIT` (200) chỉ đếm lượt của app qua bảng production, nên các lượt này không bị tính vào hạn mức đó.

Smoke test provider (B-04, không phải bộ eval). Chạy tay bằng `eval/bedrock_smoke.py`, dữ liệu giả lập:
- `--provider gemini`, 28/11/2026 19:09, exit 0: (b) chat PASS; (c) trích JSON từ ảnh giả lập PASS; (d) tool-use đúng schema PASS; (e) embedding Voyage PASS, `voyage-4-lite`, dim 1024; (g) độ trễ trung bình 3 lượt chat 730 ms. (a) SKIP vì chạy trong CloudShell. (f) SKIP vì Guardrail kiểm ở Lambda.
- `--provider bedrock` qua Lambda, 30/11/2026 (người dùng chạy và báo lại; log không lưu trong repo): (b) chat PASS, 121 ký tự phản hồi; (c) trích JSON từ ảnh PASS, text_seen=72 ký tự, looks_like_message=True; (d) tool-use PASS, count=3; (e) embedding Voyage PASS, `voyage-4-lite`, dim 1024; (g) độ trễ trung bình 3 lượt chat 468 ms. (a) SKIP, chạy tay trong CloudShell. (f) SKIP, Guardrail kiểm trong cấu hình Lambda (`BEDROCK_GUARDRAIL_ID`), không kiểm được từ client.

## 5. Dữ liệu

B-05 đã xong (ngày 30/11/2026, PR #22, #23, #24). Dữ liệu giả lập do người dùng tự viết. LLM không sinh mẫu và không gán nhãn. Mọi bản ghi giả lập có `is_sample=true`. Domain dùng TLD `.example`. Số điện thoại và tài khoản là mẫu giả rõ ràng.

| Thành phần | Số lượng | Đường dẫn |
|---|---|---|
| Taxonomy (nhóm kịch bản) | 8 | `data/sample/campaigns/taxonomy.json` |
| Campaign giả lập | 8 | `data/sample/campaigns/campaigns.sample.json` |
| Thực thể Blocklist giả lập | 28 (domain 12, phone 8, bank_account 8; `reported` 20, `pending_verification` 8) | `data/sample/campaigns/blocklist_entities.sample.json` |
| Mẫu eval | 100 (10 nhóm × 10), `reviewed=true` 100/100 | `data/sample/eval/dev/dev.jsonl` (70), `data/sample/eval/test/test.jsonl` (30) |
| Ảnh chat giả lập | 27 (dev 18, test 9) | `data/sample/images/*.png` |

Bằng chứng: `python data/sample/eval/gen/validate_dataset.py --require-reviewed` (chạy từ gốc repo) cho kết quả 0 lỗi, 0 cảnh báo, PASS. `backend/tests/ai/test_data_factory.py`: 37 passed.

Quyết định dữ liệu chính:
- `sample_id` dùng dạng gạch ngang (ví dụ `known-001`). Ảnh đặt tên `<sample_id>_<n>.png`, sinh bằng `data/sample/eval/gen/render_chat_image.py` theo `data/sample/eval/gen/image_specs.json`. Font Noto Sans (OFL) ở `eval/assets/fonts/`.
- Mỗi kiểu ứng dụng (Zalo, Messenger, SMS, Telegram, Trình duyệt) có bố cục riêng. Ảnh không dùng logo hay màu thương hiệu thật.
- `expected_blocklist` dùng `blocklist_status`. Domain dùng loại lookup `url`. Thực thể không có trong fixture phải có `no_report_found` (DATA_MAU §6.5). Validator được sửa theo quy tắc này, không nới lỏng.
- `display_value` do loader của T-06 sinh. `requested_actions` nằm trong `campaigns` (contract PR #23).
- Các mẫu `insufficient_evidence` như insuff-007 và insuff-010 có chủ ý: nội dung chưa đủ để xác định là lừa đảo.
- `generate_samples.py` đã bỏ, không dùng.

## 6. Quyền riêng tư
- B-07 (PR #39): `ai/privacy/pii.py` che PII theo regex tiếng Việt (CCCD, CMND, SĐT, tài khoản). Giữ entity `suspect` theo `keep_entities`. `ai/privacy/injection.py` gắn cờ `possible_prompt_injection` nhưng không chặn. Giới hạn: CCCD có dấu cách không được che; số 9 chữ số liền bị coi là CMND; email không có trong `EntityType`. Mẫu kiểm: `test_privacy_corpus.py` trên `dev.jsonl` và `test.jsonl`.

Quy tắc áp dụng (`kiro.md` §4, §12, §13):

- Không gửi ảnh gốc hoặc text chưa che PII tới embedding.
- Voyage AI: tài khoản đã opt-out việc dùng dữ liệu gửi đi để huấn luyện (xác nhận của người dùng). Theo Privacy Policy của Voyage (mục 4), opt-out chỉ áp dụng cho nội dung gửi sau thời điểm opt-out; nội dung gửi trước đó vẫn có thể thuộc quyền cũ. Vì vậy chỉ gửi văn bản tổng hợp hoặc đã che PII.
- Guardrails chỉ bật bộ lọc prompt-attack cho đầu vào. Không bật mask PII ở đầu vào model, vì pipeline cần giữ thực thể của kẻ lừa đảo.
- Không bật model invocation logging với nội dung gốc.
- Không log body request, OCR text chưa che. Log chỉ chứa `report_id`, mã trạng thái, thời lượng.
- Nội dung upload được bọc thẻ phân tách, không được điều khiển system prompt hay tool.

Mã thực thi: `ai/privacy/` (B-07) và `ai/pipeline.py` (B-08).
- B-08 gửi văn bản thô (chưa che PII) tới mô hình sinh nội dung qua OpenRouter với ZDR. Lý do: pipeline cần giữ thực thể của kẻ lừa đảo. PII được che sau extraction, trước khi lưu hoặc trả kết quả. Mọi trường văn bản của kết quả đều đi qua `mask_text`, giữ lại thực thể `suspect` hợp lệ.
- Thực thể `other` (số của nạn nhân hoặc người khác) không vào kết quả và không vào Blocklist.
- Ảnh được giải mã rồi nén lại JPEG. Bước này tạo ảnh mới từ điểm ảnh, nên EXIF và GPS của ảnh gốc không đi tiếp.
- Log chỉ chứa `report_id`, mã trạng thái và thời lượng. Test `caplog` kiểm tra nội dung mẫu không xuất hiện trong log.
- B-11 (PR #47): đóng góp chỉ tạo bản ghi khi `consent=true`, giữ tóm tắt đã che (`mask_for_contribution`) và thực thể `suspect`. `region_code` chỉ được kiểm khi đồng ý, mã sai trả 422. `apply_min_reporters` không hạ ngưỡng dưới 5. Đóng góp không ghi vào `campaigns`, `blocklist_entities`, `report_count` hay `distinct_reporters`. Bảng `contributions` có `report_id UNIQUE` (migration init), nên đóng góp lần hai bị chặn ở DB. Store thật (T-12) phải đổi lỗi unique thành `DuplicateContributionError` để trả 409.

## 7. Giới hạn và sai số

- Số liệu B-06 dựa trên 70 mẫu dev giả lập và 45 truy vấn embedding. Mẫu nhỏ: một truy vấn đổi top-1 khoảng 2,2 điểm phần trăm. Không có số đo trên dữ liệu thật.
- p50 và p95 đo từ máy phát triển, không phải dưới tải thật. Provider không trả số lần throttle, nên không có số throttle đầy đủ.
- Chi phí Gemini là giá trả phí tham chiếu. Chi phí Bedrock chưa tính được vì chưa có đơn giá Nova Lite đã kiểm chứng. Chi phí embedding tính từ số ký tự, không phải số token từ API.
- Không lưu đầu ra từng mẫu (tránh lưu nội dung). Chưa đo chất lượng trên riêng các lượt Bedrock trả về hợp lệ.
- Blocklist `no_report_found` không đồng nghĩa an toàn. UI phải nói rõ điều này.
- `novel_candidate` chỉ là ứng viên cần người xem xét, không phải campaign đã xác nhận.
- AI hỗ trợ ra quyết định, không thay thế xác minh của con người.
- B-08: eval dùng 70 mẫu dev giả lập. Ảnh dev là ảnh render sạch, nên chưa đo được trên ảnh chụp mờ, nghiêng hay có nhiều chữ.
- B-08: ngưỡng quyết định (`MIN_CONFIDENCE` 0,5, `MIN_INDICATORS` 2, `HIGH_RISK_INDICATORS` 3) và ngưỡng độ mờ (phương sai Laplacian 50) chọn trước, chưa tune trên dữ liệu. Tập test chưa dùng.
- B-08: `model_info` ghi provider chính. Nếu router chuyển sang dự phòng, kết quả vẫn ghi provider chính. Log của router ghi provider thực tế đã trả lời.
- B-09: nhánh `known_campaign_variant` tạm tắt (4B), nên 0/7 mẫu variant trên dev. Thực thể `pending_verification` không được tính là trùng để kết luận known (6A). Nhóm `blocklist_pending` vì vậy còn 3/7, trong khi nhãn dev cho 4 mẫu là known hoặc variant.
- B-09: ngưỡng calibrate và mọi số liệu trên đều đo trên dev, nên lạc quan. Tập test chưa dùng. Migration `campaign_embeddings` chưa chạy trên Postgres thật, chưa kiểm pgvector. Chưa có `PgCampaignRepository` (T-10), nên mọi đối chiếu hiện dùng bộ nhớ.
- B-09: matcher fail closed khi repository không khai báo model và số chiều embedding khớp với provider. Hành vi này đúng D4. Đã kiểm khi T-10 nối vào: model và dim đọc từ DB (`campaign_embeddings`), khớp với provider, nên đối chiếu hoạt động (PR #55).
- T-10: ngày của campaign mẫu (file nguồn và seed) được dịch 26 ngày để `last_seen` mới nhất là 30/11/2026 và cửa sổ 30d chứa đủ 8 campaign. Khoảng cách giữa các ngày không đổi. Đây là dữ liệu giả lập, không phải số liệu thật.
- Backend, 02/12: đã kiểm trên DB thật các điểm chưa có bằng chứng từ sub-agent: store chat và đóng góp, loader seed, và một lượt chat thật qua API. Các phần chưa kiểm: UI, report thật trong chat, và chạy eval cuối (B-13).
- Chi phí Bedrock chưa có trần ở phía AWS vì không dùng reserved concurrency (K1). Trần nằm ở bộ đếm ngày trong backend và cờ `bedrock_enabled`. Cập nhật 03/12/2026: `PgAiBudget` đã nối ở tầng API (`core/deps.py::get_budget_gate`, dùng trong `api/reports.py` và `api/assistant.py` khi `AI_MODE=real`), nên mỗi lượt phân tích và mỗi lượt hỏi trợ lý tính một lượt với mọi provider, kể cả OpenRouter. Cổng fail-closed khi cờ `bedrock_enabled` tắt hoặc hết hạn mức (đã kiểm bằng đọc mã và test đơn vị; chưa thử vượt hạn mức trên bản deploy). Giới hạn đồng thời 2 chỉ đúng với một instance Render.

### 7.1 Eval cuối trên tập test (B-13, 03/12/2026)

Nguồn: `eval/results/final_test.md` (chạy một lần duy nhất bằng `python eval/run_eval.py --split test`, 30 mẫu giả lập, 10 nhóm × 3 mẫu; provider chính `openrouter:google/gemini-3.1-flash-lite`, dự phòng `openrouter:mistralai/mistral-small-3.2-24b-instruct`). Không chỉnh gì sau khi xem kết quả. Script từ chối chạy lại nếu `final_test.md` đã tồn tại (`check_final_run_allowed`, có test).

| Chỉ số | Kết quả |
|---|---|
| JSON đúng schema ở lượt gọi đầu | 100,0% (30/30) |
| Đúng `analysis_status` | 83,3% (25/30). Trên dev lúc chọn ngưỡng: 77,1% |
| Đúng scam / không scam | 100,0% |
| Đúng campaign (mẫu known và variant) | 88,2% (15/17) |
| Đúng `scenario_family` | 86,7% |
| Entity suspect precision / recall | 100% / 100% (tp=29, fp=0, fn=0) |
| Độ trễ p50 / p95 | 2948 / 5981 ms |

Theo nhóm (đúng `analysis_status`): 100% ở `known_campaign`, `blocklist_reported`, `blocklist_missing`, `insufficient_evidence`, `legitimate_content`, `novel_candidate`, `multi_evidence`, `consent_declined`; `blocklist_pending` 1/3; `campaign_variant` 0/3.

Cách đọc kết quả:
- n=30 nên khoảng không chắc chắn rộng (một mẫu đổi 3,3 điểm phần trăm). Dữ liệu là giả lập tự tạo, chưa phản ánh dữ liệu thật.
- Nguyên nhân của 5 mẫu sai chỉ suy ra được một phần, vì báo cáo chỉ có ma trận nhầm lẫn của `scenario_family`, không có của `analysis_status`. Chắc chắn: nhãn kỳ vọng có 4 mẫu `known_campaign_variant` mà nhánh variant đang tắt (4B) nên không bao giờ trả `known_campaign_variant`; 4 mẫu này chắc chắn sai (3 ở nhóm `campaign_variant`, 1 ở `blocklist_pending`). Mẫu sai thứ 5 nằm ở nhóm `blocklist_pending` và chưa xác định được: số đếm (kỳ vọng 13 known và 7 novel; dự đoán 15 known và 9 novel) khớp với cả hai cách giải thích "một mẫu known bị đoán thành novel" (phù hợp quy tắc 6A: thực thể `pending_verification` không được tính là trùng) lẫn "một mẫu novel bị đoán thành known". Không chạy lại tập test để xác định, vì đã chạy một lần duy nhất.
- Không có mẫu `insufficient_evidence` hay `legitimate_content` nào bị kết luận nhầm là lừa đảo (6/6 đúng).

### 7.2 Kiểm tra chuyển provider (B-13)

Nguồn: `eval/results/provider_failover.md`, script `eval/check_provider_failover.py` (một mẫu dev, provider dự phòng là lời gọi OpenRouter thật).

| Tình huống | Kết quả |
|---|---|
| S1 đến S3: provider chính lỗi 503, 429, timeout (giả lập) | Dự phòng tiếp quản, kết quả hợp lệ, không có lỗi ném ra |
| S4: đầu ra sai schema (giả lập) | Thử lại 3 lượt trên provider chính, KHÔNG chuyển dự phòng, kết quả `insufficient_evidence` kèm cờ `extraction_failed` (đúng D4) |
| S5: khóa API sai (thật) | `ProviderConfigError`, không chuyển dự phòng, lỗi đến pipeline |
| S6: model không tồn tại (thật) | `ProviderConfigError`, không chuyển dự phòng, lỗi đến pipeline |

Phát hiện, ghi trung thực:
- S5 và S6 không đạt kỳ vọng ban đầu "dự phòng tiếp quản", nhưng đúng thiết kế: `openrouter.py` coi mọi 4xx cấu hình (khóa sai, model sai, không có endpoint ZDR) là `ProviderConfigError`, không chuyển dự phòng, vì lặp lại ở nơi khác không giải quyết được và kiro.md §12 yêu cầu không chuyển sang nơi khác khi không có endpoint ZDR. Hệ quả vận hành: nếu OpenRouter gỡ model chính (trả 4xx), phân tích sẽ lỗi thay vì dùng dự phòng. Chưa sửa trong B-13 (đổi hành vi sát hạn nộp). Khóa sai cũng làm hỏng cả dự phòng vì dùng chung một khóa.
- S1 đến S3: với mẫu `known-001`, mô hình dự phòng trả `insufficient_evidence` (không có cờ lỗi), trong khi mô hình chính ra `known_campaign` ở eval. Kết quả hợp lệ về schema nhưng kém chính xác hơn, khớp benchmark `eval/results/benchmark_openrouter_primary.md` (đúng `scenario_family` 57,1% so với 82,9% của mô hình chính trên 70 mẫu dev). Chỉ kiểm một mẫu, không đủ để kết luận về tỉ lệ.
- `model_info` của kết quả vẫn ghi provider chính khi dự phòng trả lời (đã ghi ở mục 7, B-08).
- Chưa kiểm trên bản deploy.

### 7.3 Rà soát bảo mật AI (B-13, 03/12/2026)

| Mục | Kết quả |
|---|---|
| Khóa trong lịch sử git | Quét toàn bộ lịch sử bằng `git log --all -G` theo 6 mẫu (OpenRouter `sk-or-v1-`, Voyage `pa-`, AWS `AKIA`, JWT, URL Postgres có mật khẩu, Google `AIza`): 0 commit cho từng mẫu. Một lần quét đầu bằng mẫu quá rộng báo nhầm 4 commit frontend; đã loại bằng mẫu chính xác |
| `.env` từng được commit | Không (kiểm toàn bộ lịch sử) |
| Nội dung chưa che trong log | Không có dòng log nào ghi body, text hay content (T-14, `docs/DEPLOY.md` mục 8); `run_eval.py` chỉ ghi số liệu tổng hợp |
| Prompt injection mẫu không đổi hành vi | Có test: `tests/ai/test_privacy_injection.py`, `test_real_pipeline.py`, `test_assistant_service.py`, `test_assistant_api.py` (chạy trong bộ test, đạt) |
| Model invocation logging | Không dùng Bedrock trong chuỗi mặc định. Chưa kiểm chứng trạng thái trên tài khoản AWS (cần console, `[HUMAN]`) |
| Lambda: role, khóa Function URL, guardrail | Chưa kiểm chứng từ đây (cần AWS). Khuyến nghị `[HUMAN]` tắt Function URL vì không còn dùng (`docs/DEPLOY.md` mục 8) |
| Reserved concurrency | Không dùng, quyết định K1 |

### 7.4 Lỗi đã biết (B-13)

1. Nhánh `known_campaign_variant` tắt (4B): 0/3 ở nhóm `campaign_variant` trên test. Muốn bật phải hiệu chỉnh ngưỡng trên dev và chạy lại; không làm sau khi đã xem kết quả test.
2. Thực thể `pending_verification` không tính là trùng (6A): có thể làm một mẫu known ra `novel_candidate` (nghi ngờ là nguyên nhân của mẫu sai thứ 5 ở mục 7.1, chưa xác nhận).
3. Mô hình dự phòng kém chính xác hơn mô hình chính (57,1% so với 82,9% `scenario_family` trên dev).
4. Lỗi 4xx cấu hình không chuyển dự phòng (mục 7.2).
5. Số liệu chỉ trên dữ liệu giả lập, n=30 (test) và n=70 (dev); ảnh dev là ảnh render sạch.
6. Chưa đo chi phí token thật (provider không trả số token mà pipeline dùng).
## 8. AWS

- Region: `ap-southeast-1`.
- Sandbox: không cấp access key, không cho tạo IAM user, không có AWS Budgets. Lambda dùng role `hackathon-bedrock-lambda` do BTC cấp.
- Kết quả các model: Gồm có amazon.nova-2-lite-v1:0 (Nova 2 Lite), amazon.nova-pro-v1:0 (Nova Pro), amazon.nova-lite-v1:0 (Nova Lite), amazon.nova-micro-v1:0 (Nova Micro)
- Model cần dùng: Nova Lite. Chưa xác nhận trên console của sandbox.
- Lambda `aegis-bedrock-proxy`: mã ở `aws/lambda_proxy/` (PR #17). Đã deploy và gọi Bedrock qua Function URL thành công (smoke 30/11/2026, mục 4). Deploy là `[HUMAN]`, xem `aws/lambda_proxy/README.md`. Guardrail: chưa xác nhận `BEDROCK_GUARDRAIL_ID` đã gắn trên Lambda.
- Quyết định K1 (29/11/2026): không dùng reserved concurrency cho Lambda. Account sandbox có unreserved 10, AWS yêu cầu unreserved tối thiểu 100 khi có reserved, và sandbox không cho xin tăng quota. Thay bằng: bộ đếm ngày (`BEDROCK_DAILY_CALL_LIMIT`, tính theo GMT+7, bảng `ai_usage_daily`), cờ `bedrock_enabled` (bảng `ai_controls`), concurrency 2 trong backend, và khóa `x-aegis-key`. Kill switch: đặt `bedrock_enabled=false`, hoặc đổi `AEGIS_KEY` trên Lambda rồi đổi `BEDROCK_PROXY_SECRET` trên Render. Migration bảng đếm đã merge ở T-04 (PR #25). Chưa nối vào router và chưa migrate trên Supabase thật (`[HUMAN]`).

## 9. Nhật ký task

| Task | Ngày | Nhánh | PR | Bằng chứng | Trạng thái | Ghi chú |
|---|---|---|---|---|---|---|
| B-01 | 27–28/11/2026 | `feature/ai-bootstrap` | #2 (squash merge, `23b86f2`) | `pytest -q -m "not bedrock and not integration"`: 11 passed, exit 0. `ruff check .`: All checks passed. `ruff format --check .`: 13 files already formatted. CI trên PR #2: backend, frontend, gitleaks đều pass. Danh sách model từ `list-foundation-models` do Bro xác nhận (28/11). | Xong | Còn mở, không chặn việc đóng B-01: (1) `BEDROCK_PROXY_URL` và `BEDROCK_PROXY_SECRET` điền khi Lambda B-04 có. (2) Embedding đổi sang Voyage, chờ PR #3. (3) Teammate thêm `asyncio_default_fixture_loop_scope` vào `pyproject.toml`. |
| B-02 | 28/11/2026 | `feature/contract-ai-schemas` | #5 (label `contract`, merged `0934020`) | `pytest -q -m "not bedrock and not integration"`: 51 passed, exit 0 (gồm 40 test contract). `ruff check .`: All checks passed. `ruff format --check .`: 19 files already formatted. `AnalysisResult.model_json_schema()['title']`: in `AnalysisResult`. CI trên PR #5: backend, frontend, gitleaks đều pass. Quét khóa trên diff: 0 kết quả. | Đã merge | Điểm còn mở: (1) Đã merge PR #5 (`0934020`, 28/11/2026). (2) PR 1113 dòng, vượt mức khoảng 400 dòng; gộp vì ví dụ JSON và test phụ thuộc schema. (3) Trễ so với lịch 26–27/11, B-03 và B-04 đang chờ. (4) Đã sửa ở PR #7: B-01, B-04, B-06, B-09 chuyển sang Voyage `voyage-4-lite`. (5) Đã sửa 4 điểm schema sau rà soát (embedding_model/dim, shared_points/different_points, Period, default_factory) trong commit `ff9abda`, đã merge `dev` vào nhánh. |
| B-03 | 28/11/2026 | `feature/ai-stub-pipeline` | #12 (merged, `9707ec2`) | `pytest -q -m "not bedrock and not integration"`: 77 passed, exit 0 (gồm 26 test B-03 trong `tests/ai/test_stub_pipeline.py`). `ruff check .`: All checks passed. `ruff format --check .`: 22 files already formatted. Quét khóa trên diff: 0 kết quả. | Đã merge, chờ T-05 gọi thật | Nhánh đã merge `origin/dev` (`15a3d40`) để cập nhật. Điểm còn mở: (1) Teammate gọi thật `build_pipeline` khi làm T-05. (2) `build_pipeline(mode="real")` ném `NotImplementedError` đến B-08, nên không đặt `AI_MODE=real` trước đó. (3) Fixture stub là bản sao của `docs/contracts/examples/analysis_*.json`, có test kiểm tra đồng bộ. |
| B-04 | 28/11/2026 | `feature/ai-providers` (PR #18), `feature/ai-bedrock-lambda` (PR #17) | #18 (provider, router, smoke, merged `675dee0`), #17 (Lambda, vùng chung, merged `8573bcb`) | PR #18 (sau merge `origin/dev` 7810e18): `pytest -q -m "not bedrock and not integration"`: 264 passed, exit 0. `ruff check .`: All checks passed. `ruff format --check .`: sạch. PR #17 (sau merge `origin/dev` và sửa logger): suite đầy đủ 215 passed, gồm 29 test Lambda. CI PR #17 từng đỏ ở `test_middleware_logging` do root logger, đã sửa. `python eval/bedrock_smoke.py --provider gemini` (28/11 19:09): (b), (c), (d), (e), (g) PASS, exit 0. `--provider bedrock` qua Lambda, 30/11/2026 (người dùng chạy và báo lại, log không lưu trong repo): (b), (c), (d), (e), (g) PASS; (a), (f) SKIP. Quét `AKIA\|AIza\|sk-\|PRIVATE KEY` trên diff hai PR: 0 kết quả. | Xong | Điểm còn mở: (1) Lambda đã deploy, smoke Bedrock PASS (30/11/2026). (2) Smoke (d) PASS: tool-use ép tool chạy được trên Nova Lite. Chưa kiểm riêng schema có `$defs`. (3) Mục (a) và (f) SKIP. (a) được thay bằng danh sách model của B-01 (28/11/2026). (f) chưa xác nhận Guardrail trên Lambda. Dev vẫn `AI_PROVIDER=gemini` đến khi PR đổi `.env.example` được duyệt. (4) PR #18 khoảng 1.940 dòng, vượt guideline 400, và không có review nào ghi nhận trên GitHub. (5) PR #17 được Teammate duyệt (`thanhp297`, 29/11/2026). |
| B-05 | 30/11/2026 | `feature/ai-data-factory` | #22 (code và dữ liệu, merged `ffafce5`), #23 (contract `requested_actions`, merged `52b8673`), #24 (tick và duyệt tay, merged `fb5725f`) | `python data/sample/eval/gen/validate_dataset.py --require-reviewed`: 0 lỗi, 0 cảnh báo, PASS (chạy lại trên `origin/dev` ngày 30/11/2026). `backend/tests/ai/test_data_factory.py`: 37 passed. 27 PNG trong `data/sample/images/`. 100 mẫu `reviewed=true`. | Xong | LLM không sinh mẫu, không gán nhãn. Validator sửa quy tắc `no_report_found` cho thực thể ngoài fixture (DATA_MAU §6.5), không nới lỏng. Mẫu insuff-007 và insuff-010 có text chủ ý chưa rõ là lừa đảo. Chi tiết ở mục 5. |
| B-06 | 30/11/2026 | `feature/ai-benchmark` | #30 (merge vào dev) | `pytest -q -m "not bedrock and not integration"`: 458 passed, exit 0. `ruff check .` và `ruff format --check .` sạch. Benchmark: `eval/results/benchmark_20261130.md` (Gemini cũ, Bedrock, Voyage) và `eval/results/benchmark_openrouter_primary.md` (OpenRouter ba ứng viên). | Xong | Chốt provider chính, dự phòng và embedding (mục 2). Còn mở: (1) nguyên nhân Bedrock HTTP 422 chưa xác định (mục 4), không chặn vì Bedrock không nằm trong chuỗi mặc định. (2) Đơn giá Nova Lite chưa kiểm được. (3) Chi phí OpenRouter là giá niêm yết, chưa phải chi phí thật. |
| B-07 | 30/11/2026 | `feature/ai-privacy` | #39 (merged `8615b06`) | `pytest -q -m "not bedrock and not integration"`: 693 passed, 2 skipped (trên nhánh trước merge `dev`). Ruff check và format sạch. 237 ca test PII. | Xong | Giới hạn regex ở mục 6. Cần đối chiếu normalizer với T-06. |
| B-08 | 01/12/2026 (giờ máy) | `feature/ai-real-pipeline` #44 (squash merge, `e37611d`) | `pytest -q -m "not bedrock and not integration"`: 1033 passed, 3 skipped. `ruff check .` và `ruff format --check .` sạch. `python eval/run_eval.py --split dev`, OpenRouter, 70 mẫu: JSON lượt đầu 100%, đúng scam 100%, entity P/R 100%/100%, scenario 75,7% (lần hai; lần một 77,1%). `eval/results/eval_20261201_dev.md`. Kiểm qua API với store giả và OpenRouter thật: report `completed`, `is_stub=false`. Mục 4. | Xong | Chưa kiểm qua UI và Supabase thật, nên cổng G1 chưa đạt đủ (mục 4). Không có matching (B-09). Lệch nhãn `other_scam` ↔ `bank_or_authority_impersonation` là nguồn sai chính. Build `real` trong `build_pipeline` nay cần `provider`, `entity_lookup`, `model_info`. Trước đây ném `NotImplementedError`. |
| B-09 | 01/12/2026 (giờ máy) | `feature/ai-matching` (PR #46 đóng, thay bằng `feature/ai-matching-b09`) | #49 (squash merge, `11ee374`). Contract #48 (`46fdbc5`) merge trước | `pytest -q -m "not bedrock and not integration"`: 1075 passed, 3 skipped (trước merge B-11). Ruff check và format sạch. Eval dev: JSON 100%, scam 100%, analysis_status 77,1%, campaign đúng 82,2%. `eval/results/eval_20261201_dev_b09.md`. Mục 4. | Xong, còn mở | Chưa chạy migration trên Postgres thật. Chưa có `PgCampaignRepository` (T-10). Nhãn dev `blocklist_pending` mâu thuẫn quyết định 6A. Không còn Teammate review. |
| B-11 | 01/12/2026 (giờ máy) | `feature/ai-contribution` | #47 (squash merge, `ceb07de`) | `pytest -q -m "not bedrock and not integration"`: 1116 passed, 3 skipped (sau merge dev). Ruff check và format sạch. `/openapi.json` có đường dẫn đóng góp. | Xong, còn mở | `region_code` chưa kiểm với `regions.json` (T-13 là HUMAN). Store thật (T-12) cần ánh xạ lỗi unique thành `DuplicateContributionError`. Cổng G2 chưa đạt (mục 4). |
| T-10 | 02/12/2026 (giờ máy) | `feature/be-campaigns-outbreaks-v2` (PR #52 đóng, thay bằng #53) | #53 (squash) | `pytest -q -m "not bedrock and not integration"`: 1270 passed, 3 skipped (sau merge dev). Ruff sạch. Integration `tests/db`: 9 passed trên DB thật (6 của T-04, 3 của T-10). Loader: 8 campaign và 8 embedding `voyage-4-lite`, 1024 chiều, trên DB thật; chạy lại không nhân đôi. `GET /api/outbreaks` trả 8 campaign `is_sample=true`. | Xong, còn mở | Ngày mẫu của campaign được dịch 26 ngày để cửa sổ 30d chứa đủ 8 campaign (mục 7). Loader không đóng pool, có cảnh báo khi thoát. |
| T-12 (backend) | 02/12/2026 (giờ máy) | `feature/be-chat-contribution-store` | #51 (squash) | Test: 1139 passed (lúc merge). Kiểm trên DB thật, dữ liệu thử đã xóa: đóng góp trùng ném `DuplicateContributionError`; `count_distinct_reporters` đúng; lịch sử trả đúng thứ tự; ghi vào phiên thuộc phạm vi khác ném `ChatSessionScopeError`. | Backend xong, UI chưa | Lịch sử chat lưu dưới khóa UUID5 theo phạm vi, không phải `session_id` client gửi lên. Chưa có retention cho chat (DATA_SCHEMA mục 7). |
| B-10 | 02/12/2026 (giờ máy) | `feature/ai-assistant` | #54 (squash) | Test: 1270 passed. Ruff sạch. Gọi thật qua API với campaign mẫu, OpenRouter thật và DB thật: HTTP 200, `is_grounded=true`, 5–6 trích dẫn. Hai phiên thử lưu 4 tin, đã xóa. | Xong, còn mở | Chưa kiểm với report thật và chưa qua UI. Tin nhắn lưu xuống DB đã che PII. Thêm mã `session_scope_mismatch` (409) có ví dụ JSON. |
| Fix pipeline | 02/12/2026 (giờ máy) | `feature/be-pipeline-campaigns` | #55 (squash) | End-to-end qua API trên DB thật, nội dung mẫu `known-001`: `known_campaign`, `cv-don-hang-nhanh`, similarity 0,82, thực thể `reported`, rủi ro `high`. | Xong | Trước PR này API không bao giờ trả `known_campaign`, vì `get_pipeline` không truyền `campaigns`. Blocklist trên DB mới được nạp 28 thực thể mẫu bằng `seed_blocklist.py`. |
| B-13 | 03/12/2026 (giờ máy) | `feature/ai-hardening` | (PR mở sau) | `eval/results/final_test.md` (eval cuối, một lần), `eval/results/provider_failover.md`, mục 7.1 đến 7.4. Test mới: `tests/ai/test_run_eval_final_guard.py` (7). | Xong (mục 1, 3, 4, 5), còn mở | Mục 2 (ma trận §9) đã đối chiếu qua eval cuối theo nhóm. Mục 7 (đóng góp MVP) có test sẵn từ B-11 và T-13. Chưa kiểm trên bản deploy; AWS chưa kiểm (`[HUMAN]`). |
