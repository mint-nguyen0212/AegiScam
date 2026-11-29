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

Chưa chốt cuối. Quyết định provider chat và số chiều thuộc B-06 (28/11).

Đã triển khai (B-04, PR #18 và #17, chưa merge):
- Cấu trúc: `ProviderRouter` (triển khai `LLMProvider`) gọi `GenerationProvider` chính và dự phòng, và gọi `VoyageEmbedder` cho `embed()`.
- Chuyển dự phòng chỉ khi lỗi là throttle, timeout hoặc unavailable (D4). Cấu hình sai (401, 403) và đầu ra sai schema không chuyển. Đầu ra sai schema được thử lại cùng provider tối đa 2 lần.
- `embed()` không bao giờ dự phòng. Lỗi được ném ra để pipeline bỏ bước so khớp và đặt cờ `matching_unavailable`.
- Bedrock gọi qua Lambda proxy (`BedrockProxyProvider`). Mã Lambda ở `aws/lambda_proxy/handler.py`, dùng Converse với `toolChoice` ép tool. Chưa kiểm được trên Bedrock thật.
- Gemini (dev, chỉ dữ liệu giả lập): `response_schema` rồi validate Pydantic.
- Quyết định G0 (28/11/2026, sau 12:00): smoke test Bedrock chưa PASS nên dev đặt `AI_PROVIDER=gemini` (PR #17). Đổi lại `bedrock` khi smoke test Bedrock PASS.
- Giới hạn gọi Bedrock (K1, 29/11/2026): `BedrockProxyProvider` đặt `max_concurrency=2` mặc định và bắt buộc có `CallBudget`. Mỗi lượt thử (kể cả thử lại sau throttle) đều hỏi `allow_call()` trước khi gửi. Hết hạn mức hoặc cờ tắt thì ném `ProviderQuotaExceeded`, không chuyển sang Gemini. `AI_PROVIDER=bedrock` không dựng được router nếu chưa có bộ đếm (fail-closed) cho tới khi T-04 nối `PgAiBudget`.

- Chat và trích xuất: Amazon Bedrock qua Lambda Function URL `aegis-bedrock-proxy`, model Nova Lite (`apac.amazon.nova-lite-v1:0`). Render không gọi Bedrock trực tiếp.
- Dự phòng: Gemini gói Free, chỉ dùng cho dữ liệu giả lập. `AI_FALLBACK_PROVIDER` để trống trên bản deploy cho đến khi có quyết định (`kiro.md` §12).
- Embedding: Voyage AI `voyage-4-lite`, 1024 chiều, khóa `VOYAGE_API_KEY` (đã merge qua PR #3). Đã kiểm trên trang giá Voyage: 0,02 USD mỗi triệu token, 200 triệu token đầu miễn phí cho mỗi tài khoản (không áp dụng cho Batch API). Lý do đổi từ Gemini `gemini-embedding-001` (gói Paid): khóa Google Cloud Paid chưa tạo được do lỗi thẻ (27/11). Chưa đo chất lượng tiếng Việt. B-06 đo top-1 và top-3 trên tập dev trước khi chốt cuối.

## 3. Prompt

Chưa có. Prompt sẽ nằm ở `backend/app/ai/prompts/` theo phiên bản (`guard_v1.md`, `extract_v1.md`, B-07 và B-08).

## 4. Eval

Chưa có. Bộ eval dev/test sinh ở B-05. Benchmark ở B-06. Không chạy tuning bằng tập test (chỉ dùng ở B-13).

Smoke test provider (B-04, không phải bộ eval). Chạy tay bằng `eval/bedrock_smoke.py`, dữ liệu giả lập:
- `--provider gemini`, 28/11/2026 19:09, exit 0: (b) chat PASS; (c) trích JSON từ ảnh giả lập PASS; (d) tool-use đúng schema PASS; (e) embedding Voyage PASS, `voyage-4-lite`, dim 1024; (g) độ trễ trung bình 3 lượt chat 730 ms. (a) SKIP vì chạy trong CloudShell. (f) SKIP vì Guardrail kiểm ở Lambda.
- `--provider bedrock`: chưa kiểm được (28/11/2026 19:09). Lambda chưa deploy, Bedrock còn chờ xác minh tài khoản.

## 5. Dữ liệu

Chưa có. Dữ liệu giả lập (campaign, thực thể, ảnh, mẫu eval) thuộc B-05. Mọi bản ghi giả lập có `is_sample=true`. Domain dùng TLD `.example`. Số điện thoại và tài khoản là mẫu giả rõ ràng.

## 6. Quyền riêng tư

Quy tắc áp dụng (`kiro.md` §4, §12, §13):

- Không gửi ảnh gốc hoặc text chưa che PII tới embedding.
- Voyage AI: tài khoản đã opt-out việc dùng dữ liệu gửi đi để huấn luyện (xác nhận của người dùng). Theo Privacy Policy của Voyage (mục 4), opt-out chỉ áp dụng cho nội dung gửi sau thời điểm opt-out; nội dung gửi trước đó vẫn có thể thuộc quyền cũ. Vì vậy chỉ gửi văn bản tổng hợp hoặc đã che PII.
- Guardrails chỉ bật bộ lọc prompt-attack cho đầu vào. Không bật mask PII ở đầu vào model, vì pipeline cần giữ thực thể của kẻ lừa đảo.
- Không bật model invocation logging với nội dung gốc.
- Không log body request, OCR text chưa che. Log chỉ chứa `report_id`, mã trạng thái, thời lượng.
- Nội dung upload được bọc thẻ phân tách, không được điều khiển system prompt hay tool.

Hiện chưa có mã nguồn thực thi các quy tắc trên (B-07).

## 7. Giới hạn và sai số

- Chưa có số liệu đo. Mọi chỉ số (JSON hợp lệ, độ chính xác, P/R, độ trễ) sẽ ghi sau khi chạy eval thật.
- Blocklist `no_report_found` không đồng nghĩa an toàn. UI phải nói rõ điều này.
- `novel_candidate` chỉ là ứng viên cần người xem xét, không phải campaign đã xác nhận.
- AI hỗ trợ ra quyết định, không thay thế xác minh của con người.
- Chi phí Bedrock chưa có trần ở phía AWS vì không dùng reserved concurrency (K1). Trần nằm ở bộ đếm ngày trong backend (T-04, chưa làm) và cờ `bedrock_enabled`. Giới hạn đồng thời 2 chỉ đúng với một instance Render.

## 8. AWS

- Region: `ap-southeast-1`.
- Sandbox: không cấp access key, không cho tạo IAM user, không có AWS Budgets. Lambda dùng role `hackathon-bedrock-lambda` do BTC cấp.
- Kết quả các model: Gồm có amazon.nova-2-lite-v1:0 (Nova 2 Lite), amazon.nova-pro-v1:0 (Nova Pro), amazon.nova-lite-v1:0 (Nova Lite), amazon.nova-micro-v1:0 (Nova Micro)
- Model cần dùng: Nova Lite. Chưa xác nhận trên console của sandbox.
- Lambda `aegis-bedrock-proxy`: mã đã viết ở `aws/lambda_proxy/` (PR #17), **chưa deploy**. Deploy là `[HUMAN]`, xem `aws/lambda_proxy/README.md`. Bedrock: chưa kiểm được (28/11/2026 19:09).
- Quyết định K1 (29/11/2026): không dùng reserved concurrency cho Lambda. Account sandbox có unreserved 10, AWS yêu cầu unreserved tối thiểu 100 khi có reserved, và sandbox không cho xin tăng quota. Thay bằng: bộ đếm ngày (`BEDROCK_DAILY_CALL_LIMIT`, tính theo GMT+7, bảng `ai_usage_daily`), cờ `bedrock_enabled` (bảng `ai_controls`), concurrency 2 trong backend, và khóa `x-aegis-key`. Kill switch: đặt `bedrock_enabled=false`, hoặc đổi `AEGIS_KEY` trên Lambda rồi đổi `BEDROCK_PROXY_SECRET` trên Render. Việc triển khai bảng đếm thuộc T-04 (TEAMMATE_TASKS.md).

## 9. Nhật ký task

| Task | Ngày | Nhánh | PR | Bằng chứng | Trạng thái | Ghi chú |
|---|---|---|---|---|---|---|
| B-01 | 27–28/11/2026 | `feature/ai-bootstrap` | #2 (squash merge, `23b86f2`) | `pytest -q -m "not bedrock and not integration"`: 11 passed, exit 0. `ruff check .`: All checks passed. `ruff format --check .`: 13 files already formatted. CI trên PR #2: backend, frontend, gitleaks đều pass. Danh sách model từ `list-foundation-models` do Bro xác nhận (28/11). | Xong | Còn mở, không chặn việc đóng B-01: (1) `BEDROCK_PROXY_URL` và `BEDROCK_PROXY_SECRET` điền khi Lambda B-04 có. (2) Embedding đổi sang Voyage, chờ PR #3. (3) Teammate thêm `asyncio_default_fixture_loop_scope` vào `pyproject.toml`. |
| B-02 | 28/11/2026 | `feature/contract-ai-schemas` | #5 (label `contract`, chờ Teammate review) | `pytest -q -m "not bedrock and not integration"`: 51 passed, exit 0 (gồm 40 test contract). `ruff check .`: All checks passed. `ruff format --check .`: 19 files already formatted. `AnalysisResult.model_json_schema()['title']`: in `AnalysisResult`. CI trên PR #5: backend, frontend, gitleaks đều pass. Quét khóa trên diff: 0 kết quả. | Chờ merge | Điểm còn mở: (1) Teammate review và merge PR #5 vì đụng vùng chung. (2) PR 1113 dòng, vượt mức khoảng 400 dòng; gộp vì ví dụ JSON và test phụ thuộc schema. (3) Trễ so với lịch 26–27/11, B-03 và B-04 đang chờ. (4) Đã sửa ở PR #7: B-01, B-04, B-06, B-09 chuyển sang Voyage `voyage-4-lite`. (5) Đã sửa 4 điểm schema sau rà soát (embedding_model/dim, shared_points/different_points, Period, default_factory) trong commit `ff9abda`, đã merge `dev` vào nhánh. |
| B-03 | 28/11/2026 | `feature/ai-stub-pipeline` | #12 (merged, `9707ec2`) | `pytest -q -m "not bedrock and not integration"`: 77 passed, exit 0 (gồm 26 test B-03 trong `tests/ai/test_stub_pipeline.py`). `ruff check .`: All checks passed. `ruff format --check .`: 22 files already formatted. Quét khóa trên diff: 0 kết quả. | Đã merge, chờ T-05 gọi thật | Nhánh đã merge `origin/dev` (`15a3d40`) để cập nhật. Điểm còn mở: (1) Teammate gọi thật `build_pipeline` khi làm T-05. (2) `build_pipeline(mode="real")` ném `NotImplementedError` đến B-08, nên không đặt `AI_MODE=real` trước đó. (3) Fixture stub là bản sao của `docs/contracts/examples/analysis_*.json`, có test kiểm tra đồng bộ. |
| B-04 | 28/11/2026 | `feature/ai-providers` (PR #18), `feature/ai-bedrock-lambda` (PR #17) | #18 (provider, router, smoke), #17 (Lambda, vùng chung) | PR #18 (sau merge `origin/dev` 7810e18): `pytest -q -m "not bedrock and not integration"`: 264 passed, exit 0. `ruff check .`: All checks passed. `ruff format --check .`: sạch. PR #17 (sau merge `origin/dev` và sửa logger): suite đầy đủ 215 passed, gồm 29 test Lambda. CI PR #17 từng đỏ ở `test_middleware_logging` do root logger, đã sửa. `python eval/bedrock_smoke.py --provider gemini` (28/11 19:09): (b), (c), (d), (e), (g) PASS, exit 0. `--provider bedrock`: chưa kiểm được. Quét `AKIA\|AIza\|sk-\|PRIVATE KEY` trên diff hai PR: 0 kết quả. | Chờ merge | Điểm còn mở: (1) Lambda chưa deploy, `[HUMAN]`. (2) Bedrock chờ xác minh tài khoản. Chưa kiểm được `toolChoice` ép tool và JSON schema có `$defs` trên Nova Lite. (3) Cổng G0 trượt, dev đặt `AI_PROVIDER=gemini` (PR #17). (4) PR #18 khoảng 1.940 dòng, vượt guideline 400. (5) Dòng B-02 và B-03 ở trên còn ghi "chờ merge", nhưng `origin/dev` đã có PR #5 và #12. |
