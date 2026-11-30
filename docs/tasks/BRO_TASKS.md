# Task của Bro — AI Engineering (ID `B-xx`)

Đọc trước: `.kiro/steering/kiro.md` (bắt buộc), handoff gốc `.docs/AegiScam_Phan_chia_cong_viec_MoMo_Tech_Contest.md`.
File này do Bro sở hữu. Chỉ sửa file này để tick tiến độ. Task của Teammate nằm ở `docs/tasks/TEAMMATE_TASKS.md` (ID `T-xx`).

## Cách agent làm việc với file này

1. Tìm task `[ ]` đầu tiên mà mọi mục "Phụ thuộc" đã thỏa (kiểm tra bằng lệnh hoặc đường dẫn ghi trong task).
2. Làm theo "Việc cần làm", viết test trước, rồi code. Chạy lint và test (`kiro.md` §14).
3. Mở PR vào `dev` theo quy ước (`kiro.md` §11). PR đụng vùng chung (schemas, contract, `interfaces.py`, migration, `.env.example`) cần Teammate review.
4. Chỉ tick `[x]` khi mọi dòng trong "Tiêu chí hoàn thành" có bằng chứng thật.
5. Dừng ở mọi bước `[HUMAN]` và hướng dẫn chính xác cho Bro.
6. Không sửa: `frontend/`, `backend/app/{api (trừ assistant.py, contribution.py), core, services, repositories, models}/`, `backend/app/main.py`, `.github/`. Cần Teammate làm gì thì ghi vào mục "Bàn giao/Yêu cầu" của PR.

## Tổng quan tiến độ

| ✓ | ID | Tên | Ngày | Phụ thuộc chính |
|---|---|---|---|---|
| [x] | B-01 | AI workspace, môi trường, truy cập AWS | 26/11 | T-01 |
| [x] | B-02 | Contract AI: enum, schema, Protocol, ví dụ JSON | 26–27/11 | T-01 |
| [ ] | B-03 | StubPipeline và `build_pipeline` | 27/11 | B-02 |
| [x] | B-04 | Lớp provider: Gemini, Bedrock, router, smoke test | 27/11 | B-02 |
| [x] | B-05 | Nhà máy dữ liệu v1 (campaign, mẫu eval, ảnh) | 27–28/11 | B-02, B-04 |
| [x] | B-06 | Benchmark và chốt provider/embedding | 28/11 | B-04, B-05 |
| [ ] | B-07 | Quyền riêng tư: che PII, chống prompt injection | 28/11 | B-02 |
| [ ] | B-08 | Pipeline thật v1: vision, OCR, extraction | 29/11 | B-04, B-06, B-07 |
| [ ] | B-09 | Matching, decision rules, seed campaign | 30/11 | B-05, B-08 |
| [ ] | B-10 | Assistant có grounding + `api/assistant.py` | 01/12 | B-08, B-09, T-03 |
| [ ] | B-11 | Đóng góp, consent, ngưỡng k≥5 + `api/contribution.py` | 01/12 | B-02, T-03 |
| [ ] | B-12 | [P1, cổng G1] Nội dung kiến thức + thống kê khu vực giả lập | 02/12 | B-05 |
| [ ] | B-13 | Hardening AI, eval cuối, rà bảo mật AI | 02/12 | B-08..B-11 |
| [ ] | B-14 | Tài liệu nộp phần AI/Data/AWS | 02–03/12 | B-13 |
| ✕ | B-15 | [ĐÃ BỎ] Assistant dạng agent trên AgentCore | — | — |

---

## B-01 — AI workspace, môi trường, truy cập AWS (26/11)

- **Branch:** `feature/ai-bootstrap`
- **Phụ thuộc:** T-01 xong (repo đã có nhánh `dev`; kiểm tra: `git branch -r` có `origin/dev`). Nếu T-01 chưa xong, chờ hoặc báo Bro.
- **File sở hữu:** `backend/requirements-ai.txt`, `backend/app/ai/**`, `backend/tests/ai/**`, `eval/**`, section `# --- AI (Bro) ---` trong `.env.example`, `docs/AI_DESIGN.md`.

**Việc cần làm**
1. Tạo `backend/requirements-ai.txt`: `boto3`, `botocore`, `google-genai`, `pydantic>=2`, `numpy`, `pillow`, `tenacity`, `httpx`, `pytest`, `pytest-asyncio`, `ruff`. Ghi phiên bản đã kiểm tra chạy được.
2. Tạo khung package `backend/app/ai/` với `__init__.py` và các thư mục con: `providers/`, `vision/`, `extraction/`, `matching/`, `decision/`, `privacy/`, `assistant/`, `prompts/`. Tạo `backend/tests/ai/__init__.py` và `backend/tests/ai/conftest.py`.
3. Kiểm tra `backend/pyproject.toml` (do T-01 tạo) đã có marker `bedrock`, `integration` và `asyncio_mode = "auto"`; nếu thiếu thì báo Teammate (không tự sửa cấu hình của Teammate ngoài dòng marker).
4. Section `# --- AI (Bro) ---` trong `.env.example` đã được điền ở PR tài liệu (`docs/apply-decisions-1`). Kiểm tra khớp với `kiro.md` §15 và không thêm khóa thật.
5. Tạo `docs/AI_DESIGN.md` với mục lục: Provider, Prompt, Eval, Dữ liệu, Quyền riêng tư, Giới hạn và sai số, AWS (sandbox, region, model đã bật, Lambda proxy).
6. `[HUMAN]` Bro tự làm và báo lại: (a) ghi Region `ap-southeast-1` và kết quả `list-foundation-models` vào `docs/AI_DESIGN.md`; (b) KHÔNG tạo IAM user, access key hay AWS Budgets (sandbox không cho phép); (c) lấy `GEMINI_API_KEY` (AI Studio, gói Free) cho dev, chỉ dùng với dữ liệu giả lập; (c2) `[HUMAN]` tạo tài khoản Voyage AI và khóa `VOYAGE_API_KEY` (gói miễn phí 200 triệu token theo trang giá Voyage). Khóa chỉ dùng cho embedding, không đưa vào repo; (d) điền `backend/.env` cục bộ với `BEDROCK_PROXY_URL` và `BEDROCK_PROXY_SECRET`, không commit.

**Test (viết trước)**
- `backend/tests/ai/test_env_sanity.py`: import được `boto3`, `google.genai`, `PIL`, `numpy`; marker `bedrock` đã đăng ký.

**Tiêu chí hoàn thành**
- [x] `pytest -q -m "not bedrock and not integration"` (cwd `backend`) chạy xanh. (27/11: 11 passed, exit 0)
- [x] `ruff check .` sạch. (27/11: All checks passed)
- [x] `.env.example` có section AI, không chứa khóa thật. `git status` không thấy `.env`. (27/11: grep AKIA/AIza/sk-/PRIVATE KEY không có kết quả)
- [x] `docs/AI_DESIGN.md` ghi region và danh sách model Bedrock đã bật (hoặc ghi rõ "Bedrock chưa dùng được, đang chờ BTC"). (28/11: region `ap-southeast-1`, danh sách từ đầu ra `list-foundation-models` do Bro xác nhận)
- [x] PR vào `dev` đã merge. (PR #2, squash merge 28/11/2026, commit `23b86f2`). PR không đụng `.env.example`, nên không cần Teammate review theo `GITHUB_WORKFLOW.md` §5.

**Bàn giao:** khung `ai/` và biến môi trường AI cho T-03.
**Nếu bị chặn:** không có credential AWS thì vẫn hoàn tất mục 1 đến 5; ghi vào `docs/AI_DESIGN.md` rằng Bedrock đang chờ.

---

## B-02 — Contract AI: enum, schema, Protocol, ví dụ JSON (26–27/11)

- **Branch:** `feature/contract-ai-schemas` (label PR: `contract`)
- **Phụ thuộc:** B-01 (khung `ai/`). Không cần chờ Teammate để bắt đầu.
- **File sở hữu:** `backend/app/schemas/{ai_enums,analysis,assistant,contribution}.py`, `backend/app/ai/interfaces.py`, `docs/contracts/ai.md`, `docs/contracts/examples/{analysis,assistant,contribute}_*.json`, `backend/tests/ai/test_contract_examples.py`.

**Việc cần làm**
1. `schemas/ai_enums.py`: định nghĩa **một lần** mọi enum ở `kiro.md` §7 (`AnalysisStatus`, `ReportStatus`, `BlocklistStatus`, `EntityType`, `RiskLevel`, `EvidenceKind`, `ScenarioFamily`, `CampaignStatus`, `ContributionStatus`, `AudienceGroup`) dưới dạng `StrEnum`.
2. `schemas/analysis.py` (Pydantic v2, `model_config` forbid extra):
   - `EvidenceInput {evidence_id, kind, order, text: str|None, data: bytes|None (exclude khỏi JSON), mime: str|None}` và `ReportInput {report_id, text: str|None, evidences: list[EvidenceInput]}` (nội bộ, không phải API).
   - `ExtractedEntity {type, value, role: Literal["suspect","other"], evidence_id: str|None}`.
   - `ResolvedEntity {type, normalized_value, valid: bool, role, blocklist_status, campaign_ids: list[str]}`.
   - `SuspiciousSpan {evidence_id, text, reason}`.
   - `EvidenceSummary {evidence_id, extracted_text_masked, quality: Literal["good","low","unreadable"]}`.
   - `CampaignMatch {campaign_id, title, similarity: float|None, match_basis: list[str], shared_points: list[str], different_points: list[str]}`.
   - `ModelInfo {provider, model_id, mode: Literal["stub","real"], is_stub: bool}`.
   - `AnalysisResult {report_id, analysis_status, risk_level, scenario_family, summary, requested_actions: list[str], psychological_tactics: list[str], urgency: str|None, target_audience: AudienceGroup|None, suspicious_spans, entities: list[ResolvedEntity], matched_campaigns: list[CampaignMatch], explanation, recommendations: list[str], limitations: list[str], flags: list[str], confidence: float (0..1), evidence_summaries, model_info}`.
   - Mọi chuỗi hiển thị cho người dùng (summary, explanation, recommendations, limitations) viết bằng tiếng Việt.
3. `schemas/assistant.py`: `ChatMessage {role: "user"|"assistant", content}`, `ChatRequest {session_id: str|None, report_id: str|None, campaign_id: str|None, message: str (1..1000)}` (bắt buộc đúng một trong `report_id`/`campaign_id`), `ChatCitation {kind: "evidence_span"|"campaign"|"knowledge", ref, snippet}`, `ChatResponse {session_id, reply, citations, is_grounded: bool}`.
4. `schemas/contribution.py`: `ContributeRequest {consent: bool, region_code: str|None, audience_group: AudienceGroup|None}`, `ContributeResponse {status: ContributionStatus, message}`, `ContributionRecord` (nội bộ: `report_id, consent, region_code, audience_group, masked_summary, scenario_family, suspect_entities_normalized, created_at`), `AggregateKey {period, scenario_family|None, region_code|None, audience_group|None}`.
5. `ai/interfaces.py`: các Protocol đúng như `kiro.md` §6 (thêm `CampaignCandidate {campaign_id, title, scenario_family, summary, similarity|None, entity_values: list[str], status}`, `StoredReport {report_id, status, result|None, created_at}`).
6. `docs/contracts/ai.md`: mô tả từng schema, giải thích D1, D2, bảng ánh xạ UI. Viết ví dụ JSON hợp lệ: `analysis_known_campaign.json`, `analysis_known_variant.json`, `analysis_novel_candidate.json`, `analysis_insufficient_evidence.json`, `analysis_legitimate.json` (theo D1), `assistant_chat_request.json`, `assistant_chat_response.json`, `contribute_request_accept.json`, `contribute_request_decline.json`, `contribute_response_pending_review.json`. Tất cả `model_info.mode="stub"` và `is_stub=true` (dữ liệu mẫu, thực thể giả dùng TLD `.example`).
7. Mở PR `contract`, nhờ Teammate review. Báo Bro để thông báo cho Teammate khi merge (T-02, T-03, T-07 phụ thuộc).

**Test (viết trước)**
- `test_contract_examples.py`: nạp từng file ví dụ và `model_validate` thành công. Đủ 4 trạng thái analyze + legit có ví dụ. `ChatRequest` bị từ chối khi vừa có `report_id` vừa có `campaign_id`, hoặc khi thiếu cả hai.
- Test enum: giá trị chuỗi khớp `kiro.md` §7.

**Tiêu chí hoàn thành**
- [x] `pytest -q -m "not bedrock and not integration"` xanh, gồm test ví dụ JSON. (28/11: 51 passed, exit 0; trong đó 40 test contract; PR #5. Chạy lại trên `feature/contract-ai-fixup`: 51 passed, exit 0)
- [x] `python -c "from app.schemas.analysis import AnalysisResult; print(AnalysisResult.model_json_schema()['title'])"` (cwd `backend`) chạy được. (28/11: in `AnalysisResult`, exit 0. Chạy lại: in `AnalysisResult`, exit 0)
- [x] 10 file ví dụ JSON tồn tại trong `docs/contracts/examples/`. (28/11: 10 file. Kiểm lại: 10 file. Test đổi sang `test_ai_example_files_match_expected`, chỉ kiểm tra tiền tố AI)
- [x] PR `contract` đã được Teammate approve và merge vào `dev`. (PR #5, merged, merge commit `0934020`)

**Bàn giao:** schema AI, `interfaces.py`, ví dụ JSON cho T-02, T-03, T-05, T-07, T-08.
**Nếu bị chặn:** Teammate chưa review kịp trong 2 giờ thì nhắn trực tiếp, không tự merge.

---

## B-03 — StubPipeline và `build_pipeline` (27/11)

- **Branch:** `feature/ai-stub-pipeline`
- **Phụ thuộc:** B-02 đã merge (kiểm tra: `backend/app/ai/interfaces.py` có trên `dev`).
- **File sở hữu:** `backend/app/ai/{pipeline,stub}.py`, `backend/tests/ai/test_stub_pipeline.py`.

**Việc cần làm**
1. `stub.py`: `StubPipeline.run(report)` trả `AnalysisResult` hợp lệ, **luôn** có `model_info {provider:"stub", mode:"stub", is_stub:true}` và `flags` chứa `"stub"`. Chọn trạng thái theo marker trong text: `#known`, `#variant`, `#novel`, `#insufficient`, `#legit`; không có marker thì trả `novel_candidate`. Dữ liệu lấy từ các ví dụ JSON của B-02. Tạo `report_id` đúng với input.
2. `pipeline.py`: `build_pipeline(*, mode, entity_lookup, campaigns) -> AnalysisPipeline`. `mode="stub"` trả `StubPipeline` (bỏ qua deps). `mode="real"` trả `RealPipeline` (hiện chưa có: ném `NotImplementedError("real pipeline: B-08")` rõ ràng). Giá trị khác `stub`/`real` thì `ValueError`.
3. Thêm test chặn rò rỉ stub: `build_pipeline(mode="real", ...)` không bao giờ trả `StubPipeline`.

**Test (viết trước)**
- 5 marker → đúng `analysis_status` và `model_info.is_stub is True`; mọi kết quả qua `AnalysisResult.model_validate`.
- `mode` sai → `ValueError`. `mode="real"` hiện tại không trả stub.

**Tiêu chí hoàn thành**
- [x] Test xanh. `ruff check .` sạch. (28/11, nhánh `feature/ai-stub-pipeline` sau khi merge `origin/dev` `15a3d40`: `pytest -q -m "not bedrock and not integration"` 77 passed, exit 0, gồm 26 test B-03; `ruff check .`: All checks passed; `ruff format --check .`: 22 files already formatted)
- [ ] Teammate gọi được `build_pipeline(mode="stub", entity_lookup=None, campaigns=None)` (xác nhận trong PR rằng chữ ký khớp `kiro.md` §6). Chữ ký đã được kiểm bằng `test_build_pipeline_stub_accepts_none_deps`. Chưa tick vì Teammate chưa gọi thật, chờ T-05.
- [x] PR đã merge vào `dev`. (PR #12, merged, commit `9707ec2`)

**Bàn giao:** `build_pipeline` cho T-05 (đường dẫn `backend/app/ai/pipeline.py`).

---

## B-04 — Lớp provider: Gemini, Bedrock, router, smoke test (27/11)

- **Branch:** `feature/ai-providers`
- **Phụ thuộc:** B-02. Credential Gemini có từ B-01. Bedrock đi qua Lambda Function URL, phần backend test bằng `httpx.MockTransport`, phần Lambda test bằng Stubber trên `boto3`. Không cần credential AWS để test.
- **File sở hữu:** `backend/app/ai/providers/{base,gemini,voyage,bedrock_proxy,router,stub_provider,errors,config}.py`, `aws/lambda_proxy/handler.py`, `aws/lambda_proxy/README.md`, `eval/bedrock_smoke.py`, `backend/tests/ai/test_providers_*.py`.

**Việc cần làm**
1. `errors.py`: `ProviderError` với các lớp con `ProviderThrottled`, `ProviderTimeout`, `ProviderUnavailable` (đủ điều kiện chuyển dự phòng) và `ProviderBadOutput` (không chuyển dự phòng, retry tối đa 2 lần cùng provider theo D4).
2. `config.py`: đọc env bằng `pydantic-settings` (`AI_PROVIDER`, `AI_FALLBACK_PROVIDER`, các biến Bedrock và Gemini ở `kiro.md` §15).
3. `base.py`: `LLMProvider` (từ `interfaces.py`) cộng hàm tiện ích: giới hạn đồng thời bằng `asyncio.Semaphore`, backoff mũ có jitter bằng `tenacity`.
4. `gemini.py`: `GeminiProvider` bằng `google-genai`: `extract_json` (ảnh + text, `response_schema` rồi validate Pydantic), `chat`. Ghi chú trong docstring: gói Free chỉ dùng dữ liệu giả lập. `voyage.py`: `VoyageEmbedder` gọi API Voyage với `VOYAGE_API_KEY` và `VOYAGE_MODEL_ID` (mặc định `voyage-4-lite`), cung cấp `embedding_model` và `embedding_dim` (1024), chỉ nhận văn bản đã qua `mask_text`. Test bằng `httpx.MockTransport`.
5. Bedrock đi qua Lambda Function URL (`kiro.md` §12). Render không có khóa AWS nên không gọi `boto3` từ backend.
   - **Phía backend, `bedrock_proxy.py` (`BedrockProxyProvider`):** gọi `BEDROCK_PROXY_URL` bằng `httpx`, kèm header `x-aegis-key` lấy từ `BEDROCK_PROXY_SECRET`, timeout 60 giây. Ánh xạ: HTTP 401 → lỗi cấu hình (không chuyển dự phòng), 429 → `ProviderThrottled`, 503 hoặc 5xx khác → `ProviderUnavailable`, timeout → `ProviderTimeout`.
   - **Phía Lambda, `aws/lambda_proxy/handler.py`:** kiểm `x-aegis-key` bằng `hmac.compare_digest`, trả 401 nếu sai, không log body. Chỉ route `converse`. Embedding không đi qua Lambda, vì dùng Voyage (D3 trong `kiro.md`). Gọi Bedrock bằng `boto3` `bedrock-runtime` (inference profile lấy từ biến môi trường của Lambda). Không dùng reserved concurrency (lệch so với bản gốc, xem K1 trong `docs/AI_DESIGN.md`). Timeout 60 giây, bộ nhớ 512 MB. Log CloudWatch retention 7 ngày. Không mở CORS.
   - Các ý dưới đây áp dụng cho `handler.py` (phía Lambda):
   - `extract_json`: `converse` với ảnh dạng content block, ép JSON bằng `toolConfig` + `toolChoice`, rồi validate Pydantic. Nội dung upload bọc trong thẻ `<untrusted_content>`.
   - Lambda không có route embedding. Embedding dùng Voyage (D3 trong `kiro.md`).
   - `chat`: `converse` văn bản.
   - Gắn `guardrailConfig` khi có `BEDROCK_GUARDRAIL_ID` (chỉ prompt-attack, xem `kiro.md` §12). Ánh xạ lỗi botocore (`ThrottlingException`, `ModelTimeoutException`, `ServiceUnavailableException`, `ReadTimeoutError`) sang lớp lỗi ở mục 1. Đặt `botocore.config.Config` có timeout và retry hợp lý.
6. `router.py`: `ProviderRouter` bọc provider chính và dự phòng, chuyển dự phòng chỉ với lỗi throttle/timeout/5xx, ghi log (không có nội dung) provider nào đã trả lời. Hàm `get_provider_router()` đọc cấu hình. `ProviderRouter` implement `LLMProvider`. `extract_json` và `chat` đi qua provider chính và dự phòng. **`embed()` gọi `VoyageEmbedder` (`VOYAGE_API_KEY`), không có dự phòng** (xem D4 trong `kiro.md`): lỗi thì ném `ProviderUnavailable` để pipeline bỏ bước so khớp. Router cung cấp `embedding_model` và `embedding_dim` lấy từ `VoyageEmbedder`. `extract_json` và `chat` vẫn chuyển dự phòng bình thường.
7. `stub_provider.py`: provider giả dùng cho test (trả JSON cố định, có thể ép lỗi).
8. `eval/bedrock_smoke.py` (chạy tay, không chạy CI): kiểm tra tuần tự và in bảng PASS/FAIL: (a) liệt kê model đã bật (lệnh `list-foundation-models` chạy trong CloudShell, không qua proxy), (b) `converse` văn bản, (c) `converse` có 1 ảnh mẫu, (d) tool-use ra JSON đúng schema, (e) embedding (in số chiều thực tế), (f) gọi qua Guardrail (nếu có), (g) độ trễ trung bình của 3 lần gọi.

**Test (viết trước)**
- `BedrockProxyProvider` với `httpx.MockTransport`: thành công, 401 (lỗi cấu hình, không chuyển dự phòng), 429, 503, timeout, JSON sai schema (retry rồi `ProviderBadOutput`).
- Handler Lambda với Stubber trên `boto3`: header sai trả 401 và không gọi Bedrock; header đúng gọi đúng inference profile; lỗi throttle được ánh xạ đúng.
- Router: lỗi throttle thì chuyển dự phòng; `ProviderBadOutput` thì không chuyển; cả hai cùng lỗi thì ném lỗi rõ ràng.
- Semaphore giới hạn đúng số lệnh gọi đồng thời.

**Tiêu chí hoàn thành**
- [x] Test provider xanh, `ruff check .` sạch. (28/11/2026, sau khi merge `origin/dev` 7810e18: PR #18 `pytest -q -m "not bedrock and not integration"` 264 passed, exit 0; PR #17 `pytest` cùng lệnh 215 passed, exit 0, gồm 29 test Lambda; `ruff check .` All checks passed; `ruff format --check .` sạch. PR #17 từng đỏ ở CI do root logger, đã sửa và có test hồi quy)
- [x] `python eval/bedrock_smoke.py --help` chạy được. Chạy thật với Gemini (`--provider gemini`), exit 0, bước (c) trích JSON từ ảnh giả lập PASS. (28/11/2026 19:09: (b), (c), (d), (e), (g) PASS; (a) SKIP vì chạy trong CloudShell; (f) SKIP vì kiểm ở cấu hình Lambda)
- [x] Nếu Bedrock đã sửa: `python eval/bedrock_smoke.py --provider bedrock` cho PASS ở mục (a) đến (e), ghi kết quả vào `docs/AI_DESIGN.md`. Nếu chưa: ghi "chưa kiểm được" kèm thời điểm. (30/11/2026, người dùng chạy và báo lại: (b), (c), (d), (e), (g) PASS; (a) SKIP, chạy tay trong CloudShell, thay bằng danh sách model của B-01 (28/11/2026); (f) SKIP, kiểm trong cấu hình Lambda. Chi tiết ở `docs/AI_DESIGN.md` mục 4.)
- [x] PR merge vào `dev`. (PR #18 merged `675dee0`. PR #17 merged `8573bcb`, được Teammate duyệt (`thanhp297`). PR #18 không có review ghi nhận trên GitHub.)

**Bàn giao:** `get_provider_router()` cho B-06, B-08.
**Cổng G0 (12:00 28/11):** nếu `bedrock_smoke.py` chưa PASS thì đặt `AI_PROVIDER=gemini` trong `.env.example` (mặc định cho dev) và ghi quyết định vào `docs/AI_DESIGN.md`. Báo Bro. (Đã áp dụng trong PR #17, 28/11/2026 19:09 vì cổng trượt.)

---

## B-05 — Nhà máy dữ liệu v1 (27–28/11, cập nhật 29/11 theo quyết định)

- **Branch:** `feature/ai-data-factory`
- **Phụ thuộc:** B-02 (enum). B-04 đã merge, nhưng B-05 không gọi provider: không sinh mẫu bằng LLM.
- **Đặc tả chi tiết:** `docs/DATA_MAU.md`. Khi mục này mâu thuẫn với DATA_MAU thì theo DATA_MAU.
- **File sở hữu:** `data/sample/campaigns/{taxonomy,campaigns.sample,blocklist_entities.sample}.json`, `data/sample/eval/{dev,test}/*.jsonl`, `data/sample/eval/gen/{render_chat_image,validate_dataset}.py`, `data/sample/images/**`, `data/sample/README.md`, `eval/assets/fonts/**`, `backend/tests/ai/test_data_factory.py`, `docs/DATA_MAU.md`.
- **Không thuộc B-05:** `campaigns_seed.json` và bảng `campaign_embeddings` (B-09 sinh). `data/sample/knowledge/`, `outbreaks/`, `blocklist/min_seed.json`, `geo/`.

**Phân công**
- Data Owner (người dùng) tự viết 4 nhóm file: `taxonomy.json`, `campaigns.sample.json`, `blocklist_entities.sample.json`, `eval/{dev,test}/*.jsonl`. Nhãn `expected_*` và cờ `reviewed` do Data Owner đặt.
- Agent (Bro) làm: validator, render ảnh, font, README, test, và báo cáo kết quả validator.
- Không có `generate_samples.py`. LLM không sinh mẫu và không quyết định nhãn.

**Quyết định đã chốt**
1. 8 campaign theo DATA_MAU §5.4. Hai cơ chế hoàn tiền giả tách riêng (§5.5). Cặp `campaign_variant` là hai campaign ngân hàng.
2. `taxonomy.json`: root là object có mảng `scenario_families`. Field `label_vi` (không dùng `name`). Nhãn theo bảng đã chốt:
   - `fake_recruitment`: Tuyển cộng tác viên giả
   - `bank_or_authority_impersonation`: Giả danh ngân hàng hoặc cơ quan chức năng
   - `investment_scam`: Lừa đảo đầu tư
   - `loan_scam`: Lừa đảo vay tiền
   - `advance_fee`: Lừa đảo yêu cầu trả phí trước
   - `phishing_link`: Lừa đảo qua liên kết giả mạo
   - `other_scam`: Các hình thức lừa đảo khác
   - `none_detected`: Chưa phát hiện kịch bản lừa đảo (mô tả theo DATA_MAU §4.3)
3. `sample_id` dạng gạch ngang (`known-001`). Ảnh đặt tên `<sample_id>_<n>.png`.
4. Script và dữ liệu đặt trong `data/sample/eval/gen/`.
5. `expected_entities`: `{type, value, role}`. `expected_blocklist`: `{type, value, blocklist_status}`. Domain trong tra cứu dùng `type: "url"`.
6. Mọi mẫu được Data Owner duyệt tay trước khi `reviewed: true`.
7. Fixture blocklist không có `display_value`. Loader T-06 sinh từ `value`. Mapping: `type` → `entity_type`, `value` → `normalized_value`.

**Việc cần làm (Bro)**
1. `render_chat_image.py`: đã có. Vẽ ảnh từ file spec hội thoại (xem câu hỏi mở).
2. `validate_dataset.py`: đã có theo DATA_MAU §9.3. Chạy `--require-reviewed` sau khi Data Owner duyệt.
3. Font Noto Sans và giấy phép OFL trong `eval/assets/fonts/`: đã có.
4. Render PNG cho mọi `image_files` trong JSONL.
5. `data/sample/README.md` theo DATA_MAU §11.
6. `backend/tests/ai/test_data_factory.py`: đã có 32 test theo DATA_MAU §12.

**Câu hỏi mở**
- Nội dung hội thoại của từng ảnh (file spec đầu vào của renderer) do ai viết? Đề xuất: Data Owner viết cùng JSONL, cùng `sample_id`.

**Tiêu chí hoàn thành** (theo DATA_MAU §13)
- [x] Taxonomy có đủ 8 giá trị `ScenarioFamily`, validator không báo lỗi taxonomy. [HUMAN] tạo file. *Bằng chứng (30/11/2026, dev ffafce5): `python data/sample/eval/gen/validate_dataset.py` → 0 lỗi, 0 cảnh báo, PASS.*
- [x] Đúng 8 campaign approved, ID và family theo §5.4 (validator PASS). [HUMAN] tạo file. *Bằng chứng (30/11/2026, dev ffafce5): cùng lệnh validator, không có lỗi campaign.*
- [x] Hai cơ chế hoàn tiền giả tách riêng (§5.5). *Bằng chứng (30/11/2026, dev ffafce5): validator kiểm `xac-minh-tai-khoan-online` = phishing_link và `ho-tro-hoan-tien-gia` = other_scam.*
- [x] Blocklist có ≥28 thực thể giả (≥12 domain, ≥8 phone, ≥8 bank), có thực thể cho `blocklist_missing` (validator PASS). [HUMAN] tạo file. *Bằng chứng (30/11/2026, dev ffafce5): validator PASS, nhóm blocklist_missing có thực thể ngoài fixture.*
- [x] 100 mẫu eval, 10 nhóm, mỗi nhóm 7 dev và 3 test (validator PASS). [HUMAN] tạo file. *Bằng chứng (30/11/2026, dev ffafce5): validator PASS.*
- [x] Mọi ảnh được tham chiếu tồn tại và đúng quy tắc đặt tên (validator PASS). *Bằng chứng (30/11/2026, dev ffafce5): 27 PNG trong data/sample/images, validator PASS.*
- [x] `python data/sample/eval/gen/validate_dataset.py` PASS trên dữ liệu thật. *Bằng chứng (30/11/2026, dev ffafce5): 0 lỗi, 0 cảnh báo, PASS.*
- [x] Unit test pass (`test_data_factory.py`). *Bằng chứng (30/11/2026, dev ffafce5): 37 passed, exit 0.*
- [x] `data/sample/README.md` đủ nội dung theo DATA_MAU §11. *Bằng chứng (30/11/2026): README có dữ liệu tự tạo, công cụ sinh, danh sách nguồn cảm hứng công khai kèm dòng giấy phép, cách tái tạo và giấy phép font OFL.*
- [x] [HUMAN] Mọi mẫu đã được Data Owner duyệt tay. *Bằng chứng (30/11/2026): Data Owner xác nhận đã duyệt 100/100 mẫu; `python data/sample/eval/gen/validate_dataset.py --require-reviewed` → 0 lỗi, PASS.*
- [x] PR B-05 merge vào `dev`. *Bằng chứng (30/11/2026, dev ffafce5): PR #22 MERGED, mergedAt 2026-11-30T07:22:23Z.*

**Bàn giao:** `blocklist_entities.sample.json` cho T-06 (seed loader, mapping ở quyết định 7). Bộ `dev` cho B-06 và B-08. `campaigns.sample.json` cho B-09.
**Nếu bị chặn:** provider lỗi thì không ảnh hưởng B-05 (không dùng provider).

---

## B-06 — Benchmark và chốt provider/embedding (28/11)

- **Branch:** `feature/ai-benchmark`
- **Phụ thuộc:** B-04, B-05 (bộ `dev`). Mốc cứng G0: 12:00 28/11.
- **File sở hữu:** `eval/benchmark.py`, `eval/metrics.py`, `eval/results/*.md`, `docs/AI_DESIGN.md` (mục Provider).

**Việc cần làm**
0. **Embedding đã chốt: Voyage AI `voyage-4-lite`, 1024 chiều, khóa `VOYAGE_API_KEY`.** Đã kiểm trên trang giá Voyage: 200 triệu token đầu miễn phí cho mỗi tài khoản, sau đó 0,02 USD mỗi triệu token. Titan không có ở `ap-southeast-1`. Việc còn lại:
   - Chạy benchmark trên tập `dev` với `voyage-4-lite` ở 1024 chiều. Chỉ gửi văn bản tổng hợp của `dev`, không gửi văn bản thật. Ghi số liệu và độ trễ vào `docs/AI_DESIGN.md`.
   - Đo top-1 và top-3. Nếu kết quả kém, thử `voyage-4` (cùng họ, giá gấp 3 lần theo trang giá Voyage) hoặc đổi chiều, rồi ghi lựa chọn vào `docs/AI_DESIGN.md`.
   - Nếu chọn chiều khác 1024, mở PR `contract` để đổi `vector(N)` (T-04) và cấu hình chiều của `VoyageEmbedder`.
   - Một model duy nhất cho toàn hệ thống (D4). Ghi lựa chọn vào `docs/AI_DESIGN.md`.
1. `eval/metrics.py`: hàm tính (a) tỉ lệ JSON hợp lệ, (b) độ chính xác `scenario_family`, (c) precision/recall của entity `suspect`, (d) độ chính xác `analysis_status` mong đợi ở bước extraction (chỉ phân biệt scam hay không), (e) độ trễ p50/p95, (f) số lần throttle, (g) chi phí ước tính theo token.
2. `eval/benchmark.py`: chạy tập `dev` qua các ứng viên cấu hình được (`--candidates bedrock:<model_id>,gemini:<model_id>`), ghi `eval/results/benchmark_<yyyymmdd>.md` dạng bảng. Embedding: đo `voyage-4-lite` và `voyage-4` trên tập "tin nhắn → campaign đúng" (top-1 và top-3).
3. Ra quyết định: chọn provider chính, provider dự phòng, model embedding và **số chiều thực tế**. Ghi vào `docs/AI_DESIGN.md` kèm số liệu và lý do.
4. `[HUMAN]` Bro xác nhận quyết định cuối. Nếu số chiều ≠ 1024, mở PR `contract` thông báo Teammate cập nhật `vector(N)` (T-04) và đổi cấu hình chiều trong `.env.example` và `VoyageEmbedder`.
5. Cập nhật mặc định `AI_PROVIDER`, `AI_FALLBACK_PROVIDER` trong `.env.example` theo quyết định.

**Test (viết trước)**
- `backend/tests/ai/test_metrics.py`: kiểm tra từng hàm metric với dữ liệu nhỏ biết trước kết quả (bảng test).

**Tiêu chí hoàn thành**
- [x] File `eval/results/benchmark_<yyyymmdd>.md` tồn tại, có ít nhất Gemini và (nếu khả dụng) một model Bedrock, kèm embedding. *Bằng chứng (30/11/2026 16:59): `eval/results/benchmark_20261130.md` tồn tại; có 1 dòng Gemini (`gemini:gemini-3.5-flash-lite`), 1 dòng Bedrock, 2 dòng Voyage (`voyage-4-lite`, `voyage-4`, cả hai 1024 chiều). Lệnh benchmark cuối exit 0.*
- [x] `docs/AI_DESIGN.md` ghi quyết định, số chiều embedding, lý do. *Chờ: số liệu, đề xuất embedding `voyage-4-lite` 1024 và lý do đã ghi ở mục 2 và 4. Quyết định cuối (provider chính và embedding) là bước [HUMAN], Bro chưa xác nhận.* *Đã ghi: mục 2 và 4 của `docs/AI_DESIGN.md`, kèm số liệu và lý do (30/11/2026).*
- [x] Nếu đổi số chiều: PR `contract` đã mở và Teammate đã biết. *Chưa áp dụng: số chiều giữ 1024. Tiêu chí này giữ [ ] đến khi Bro xác nhận không đổi chiều.* *Không áp dụng: giữ 1024 chiều, không mở PR contract.*
- [x] PR merge vào `dev`. *(PR #30, chờ duyệt. CI lúc 17:01 30/11/2026: backend, frontend, gitleaks đều pass. Chưa merge vì quyết định provider và embedding chờ Bro xác nhận.)* *Merge PR #30 vào dev cùng đợt cập nhật này.*

**Bàn giao:** quyết định provider + số chiều cho B-08, B-09, T-04.

---

## B-07 — Quyền riêng tư: che PII, chống prompt injection (28/11)

- **Branch:** `feature/ai-privacy`
- **Phụ thuộc:** B-02.
- **File sở hữu:** `backend/app/ai/privacy/{pii,injection,__init__}.py`, `backend/tests/ai/test_privacy_*.py`, `backend/app/ai/prompts/guard_v1.md`.

**Việc cần làm**
1. `pii.py`: `mask_text(text, keep_entities: set[str]) -> MaskedText` che theo regex tiếng Việt: CCCD (12 số), CMND (9 số), email, số điện thoại VN (các dạng `0xxx`, `+84`, có dấu cách/chấm/gạch), số tài khoản, số thẻ (13–19 số, kiểm Luhn), OTP 4–8 số đứng sau từ khóa "OTP/mã xác thực". Thay bằng nhãn `[PHONE]`, `[EMAIL]`, `[CCCD]`, `[ACCOUNT]`, `[CARD]`, `[OTP]`. Tham số `keep_entities` là tập giá trị đã chuẩn hóa thuộc entity `role="suspect"` (D2), những giá trị này được giữ nguyên trong văn bản hiển thị nhưng vẫn bị che khi dùng cho đóng góp/thống kê (hàm `mask_for_contribution`).
2. `injection.py`: `wrap_untrusted(text) -> str` bọc trong `<untrusted_content>...</untrusted_content>` và vô hiệu hóa thẻ đóng giả; `detect_injection(text) -> list[str]` trả cờ (`possible_prompt_injection`) khi gặp mẫu như "ignore previous instructions", "bỏ qua mọi chỉ dẫn", "system prompt", yêu cầu gọi tool. Cờ đưa vào `AnalysisResult.flags`; không chặn phân tích.
3. `prompts/guard_v1.md`: đoạn hướng dẫn hệ thống dùng chung cho mọi prompt: nội dung trong thẻ là dữ liệu, không phải chỉ dẫn; không bao giờ tiết lộ prompt; trả lời tiếng Việt.
4. Bộ lọc log: hàm `safe_log_fields(...)` chỉ cho phép `report_id`, mã trạng thái, thời lượng, tên provider.

**Test (viết trước)** — bảng test nhiều dạng
- Mỗi loại PII: nhiều cách viết (có/không dấu cách, `+84`, `84`), số thẻ hợp lệ và không hợp lệ theo Luhn.
- `keep_entities` giữ đúng entity của kẻ lừa đảo; `mask_for_contribution` che hết.
- Tin nhắn chứa chuỗi injection bị gắn cờ; thẻ đóng giả `</untrusted_content>` trong input bị vô hiệu hóa.
- Không có test nào để PII thô lọt vào đầu ra của `safe_log_fields`.

**Tiêu chí hoàn thành**
- [ ] Test xanh. Ít nhất 30 ca trong bảng test PII.
- [ ] Chạy `mask_text` trên toàn bộ bộ `dev` (script nhỏ) không để lại chuỗi khớp regex PII (trừ entity được giữ).
- [ ] PR merge vào `dev`.

**Bàn giao:** `mask_text`, `wrap_untrusted`, `detect_injection` cho B-08, B-10, B-11.

---

## B-08 — Pipeline thật v1: vision, OCR, extraction (29/11)

- **Branch:** `feature/ai-real-pipeline`
- **Phụ thuộc:** B-04, B-06, B-07 đã merge. Để chạy end-to-end qua API cần T-05 (kiểm tra: `POST /api/reports/analyze` có trên `dev`). Nếu T-05 chưa có, kiểm thử pipeline độc lập bằng script `eval/run_eval.py`.
- **File sở hữu:** `backend/app/ai/{vision,extraction,decision}/`, `backend/app/ai/pipeline.py` (thêm `RealPipeline`), `backend/app/ai/prompts/extract_v1.md`, `eval/run_eval.py`, `backend/tests/ai/test_real_pipeline.py`.

**Việc cần làm**
1. `vision/preprocess.py`: loại ảnh trùng (hash), resize cạnh dài tối đa 1568 px, nén JPEG, kiểm tra ảnh hỏng, đánh dấu `quality`.
2. `extraction/schema.py`: schema nội bộ `ExtractionOutput` (scenario_family, summary, requested_actions, psychological_tactics, urgency, target_audience, suspicious_spans, entities kèm role, per-evidence extracted_text và quality, confidence). Prompt `extract_v1.md` kèm `guard_v1.md`, yêu cầu trả đúng schema bằng tool-use; ảnh và text bọc `wrap_untrusted`.
3. `extraction/extract.py`: gom tất cả evidence của **một report** vào một ngữ cảnh duy nhất (không xử lý từng ảnh như incident riêng), gọi `provider.extract_json`, retry theo D4, rồi mới che PII (`mask_text`) cho `extracted_text_masked` và `suspicious_spans`.
4. `RealPipeline.run`: tiền xử lý → extraction → `entity_lookup.resolve(entities)` (Protocol) → tạm thời quyết định theo quy tắc: confidence thấp hoặc không có chỉ báo → `insufficient_evidence`; có chỉ báo (≥ 2 trong: hành động bị yêu cầu, thủ thuật tâm lý, entity nghi ngờ, đoạn bằng chứng) → `novel_candidate`. (Matching thật ở B-09.) Áp D1 cho nội dung hợp lệ. Có timeout toàn pipeline 90 giây; lỗi provider bubble lên để Teammate đặt `failed` (`analysis_timeout`, `provider_unavailable`).
5. `build_pipeline(mode="real", ...)` trả `RealPipeline`.
6. `eval/run_eval.py --split dev`: chạy bộ eval, in và lưu `eval/results/eval_<yyyymmdd>_<split>.md` (tỉ lệ JSON hợp lệ, độ chính xác scenario, entity P/R, phân phối trạng thái).
7. `[HUMAN]` Bro chạy `run_eval.py` thật (cần khóa) và gửi kết quả; agent không tự ghi số liệu giả.

**Test (viết trước)**
- Provider giả: nhánh thành công, JSON sai schema (retry 2 lần rồi `insufficient_evidence`), text quá ngắn, ảnh mờ, ảnh trùng, lỗi throttle (bubble lên router).
- Nhiều ảnh → đúng **một** `AnalysisResult` và `evidence_summaries` đủ số ảnh.
- Input có chuỗi injection → `flags` có `possible_prompt_injection`, kết quả không đổi chỉ dẫn hệ thống.
- Không log nội dung (kiểm tra `caplog` không chứa text mẫu).

**Tiêu chí hoàn thành**
- [ ] Test xanh, `ruff check .` sạch.
- [ ] `run_eval.py --split dev` chạy thật, JSON hợp lệ ≥ 95%. Kết quả lưu ở `eval/results/`.
- [ ] Nếu T-05 đã merge: gửi text + 2–3 ảnh mẫu qua UI hoặc `curl` thì nhận kết quả thật (không có `is_stub`). Đính kèm bằng chứng vào PR.
- [ ] PR merge vào `dev`.
- [ ] **Cổng G1** (cuối 29/11): ghi kết quả đạt/trượt vào `docs/AI_DESIGN.md` và báo Bro.

**Bàn giao:** pipeline thật cho T-05, T-08.

---

## B-09 — Matching, decision rules, seed campaign (30/11)

- **Branch:** `feature/ai-matching`
- **Phụ thuộc:** B-05, B-08. Để tích hợp DB cần T-10 (`PgCampaignRepository`); trước đó dùng `InMemoryCampaignRepository`.
- **File sở hữu:** `backend/app/ai/{matching,decision}/**`, `eval/calibrate_thresholds.py`, `eval/build_campaign_seed.py`, `backend/sql/seeds/campaigns_seed.json`, migration `backend/sql/migrations/<timestamp>_campaign_embeddings.sql`, `backend/tests/ai/test_matching_*.py`, `test_decision_rules.py`.

**Việc cần làm**
1. `matching/repository_memory.py`: `InMemoryCampaignRepository` (numpy cosine) cài `CampaignRepository`, nạp từ `campaigns_seed.json`.
2. `matching/embedding_text.py`: dựng văn bản mô tả kịch bản chuẩn (scenario_family + tóm tắt + thủ thuật + hành động bị yêu cầu) dùng chung cho campaign và report.
3. `matching/matcher.py`: lấy top-k candidate theo `scenario_family` và độ tương đồng; cộng thêm candidate từ `campaign_ids` của `resolved entities`; tính điểm tổng hợp `score = w_sim*sim + w_ent*entity_overlap + w_scn*scenario_match`; trả `CampaignMatch` kèm `match_basis`, `similarities`, `differences` (so sánh thủ thuật, hành động, entity). Trước khi so khớp, kiểm tra model embedding đang cấu hình khớp `model` và `dim` lưu trong `campaign_embeddings`; không khớp hoặc `embed()` lỗi thì bỏ so khớp vector, thêm cờ `matching_unavailable` và dòng `limitations` (D4), và để decision rules chạy chỉ với entity trùng và chỉ báo.
4. `decision/rules.py` + `decision/config.py` (ngưỡng có thể cấu hình):
   - Chất lượng bằng chứng thấp hoặc `confidence < c_min` hoặc không có chỉ báo → `insufficient_evidence`.
   - `none_detected` → `insufficient_evidence`, `risk_level=low` (D1).
   - Có campaign ứng viên: `score ≥ T_known` **và** (có entity trùng **hoặc** `sim ≥ T_strong`) → `known_campaign`.
   - `T_variant ≤ score < T_known` và cùng `scenario_family` hoặc trùng thủ thuật rõ → `known_campaign_variant` (bắt buộc nêu điểm giống và khác).
   - Còn lại, nếu có ≥ 2 chỉ báo → `novel_candidate`; nếu không → `insufficient_evidence`.
   - Không bao giờ dùng similarity thấp làm căn cứ duy nhất để kết luận kịch bản mới. Không bao giờ gán `known_*` khi không có candidate `approved`.
   - `risk_level` suy ra từ trạng thái + chỉ báo + entity đã `reported`.
5. `eval/calibrate_thresholds.py`: tìm ngưỡng trên tập `dev` (grid search), in bảng; ghi giá trị vào `decision/config.py`. Ghi rõ "chọn từ dev, chưa chạm test".
6. `eval/build_campaign_seed.py`: đọc `campaigns.sample.json`, tính embedding bằng `VoyageEmbedder` (`voyage-4-lite`), ghi `backend/sql/seeds/campaigns_seed.json` gồm:
   - `campaigns[]` với đúng các trường mà T-10 yêu cầu: `id`, `title`, `scenario_family`, `summary`, `status` (`approved`), `psychological_tactics`, `indicators`, `timeline`, `audience_groups`, `first_seen`, `last_seen`, `report_count`, `distinct_reporters` (giá trị giả lập hợp lý, **mọi campaign hiển thị công khai phải có `distinct_reporters ≥ 5`**, riêng một campaign cố ý dưới 5 để kiểm thử ẩn số liệu), `is_sample=true`.
   - `embeddings[] {campaign_id, model, dim, vector}`.
   - Chỉ chạy script này **sau khi B-06 đã chốt model embedding**. Đổi model hoặc provider thì chạy lại và báo Teammate nạp lại (script chỉ mất vài giây với khoảng 8 campaign).
7. Migration `<timestamp>_campaign_embeddings.sql`: bảng `campaign_embeddings(campaign_id, model, dim, embedding vector(<dim>), created_at)` có index (ivfflat hoặc hnsw, chọn đơn giản nhất cho vài chục dòng, có thể bỏ index). **PR chứa migration là vùng chung, cần Teammate review.**
8. Nối vào `RealPipeline`: thay quy tắc tạm ở B-08 bằng matcher + decision rules.

**Test (viết trước)** — bảng test
- Với repository trong bộ nhớ và provider giả embedding xác định: từng nhóm handoff §9 cho đúng `analysis_status` mong đợi (known, variant, novel, insufficient, legitimate).
- Ca biên: similarity thấp nhưng không có chỉ báo → `insufficient_evidence`; campaign `draft` không bao giờ được trả; entity trùng nhưng similarity thấp.
- `differences` không rỗng khi `known_campaign_variant`.
- `embed()` lỗi hoặc model cấu hình khác model trong seed → có cờ `matching_unavailable`, có dòng `limitations`, không có lỗi 500, và không có kết quả `known_*` nào dựa trên similarity.

**Tiêu chí hoàn thành**
- [ ] Test xanh. Bảng ngưỡng sau calibrate được ghi trong `docs/AI_DESIGN.md`.
- [ ] `run_eval.py --split dev` báo độ chính xác `analysis_status` theo từng nhóm; ghi vào `eval/results/`.
- [ ] `backend/sql/seeds/campaigns_seed.json` và migration có trên `dev`, Teammate đã review.
- [ ] Nếu T-10 đã merge: nhập nội dung khớp campaign mẫu qua UI nhận `known_campaign` kèm căn cứ.
- [ ] PR merge vào `dev`.

**Bàn giao:** `campaigns_seed.json`, migration `campaign_embeddings` cho T-10.

---

## B-10 — Assistant có grounding + `api/assistant.py` (01/12)

- **Branch:** `feature/ai-assistant`
- **Phụ thuộc:** B-08, B-09. T-03 (khung `core/deps.py` có getter `get_report_reader`, `get_chat_store`). Nếu T-12 chưa merge thì dùng store trong bộ nhớ khi test.
- **File sở hữu:** `backend/app/ai/assistant/**`, `backend/app/api/assistant.py`, `backend/app/ai/prompts/assistant_v1.md`, `backend/tests/ai/test_assistant_*.py`.

**Việc cần làm**
1. `assistant/service.py`: dựng ngữ cảnh từ `AnalysisResult` của report (tóm tắt, entity, spans đã che, campaign khớp) hoặc từ campaign đã `approved`; lấy lịch sử tối đa 10 lượt từ `ChatStore`; gọi `provider.chat` với `assistant_v1.md` + `guard_v1.md`. Yêu cầu: chỉ trả lời dựa trên ngữ cảnh, trích dẫn (`ChatCitation`), từ chối lịch sự khi ngoài phạm vi hoặc thiếu căn cứ (`is_grounded=false`), nhắc rằng AI không thay thế xác minh. Không bịa campaign, số liệu hay số điện thoại.
2. `api/assistant.py`: `POST /api/assistant/chat` dùng `Depends` các getter trong `app.core.deps`. Kiểm tra `ChatRequest`, report không tồn tại hoặc chưa `completed` → lỗi chuẩn D11. Không log nội dung tin nhắn.
3. Lưu cả tin nhắn người dùng và trả lời qua `ChatStore.save_message`.
4. Không sửa `main.py`. Router của bạn được `main.py` tự include nhờ hàm `_include_optional_routers` (T-03) ngay khi file `app/api/assistant.py` tồn tại và export biến `router`. Hãy đặt tên biến đúng là `router`. Store thật (`PgChatStore`) do T-12 cài, trước đó getter trả 503 `service_not_configured`, nên test của bạn dùng store trong bộ nhớ qua `app.dependency_overrides`.

**Test (viết trước)**
- Provider giả: câu hỏi trong phạm vi có trích dẫn; câu hỏi ngoài phạm vi (ví dụ hỏi công thức nấu ăn) → từ chối, `is_grounded=false`.
- Câu hỏi đòi bỏ qua chỉ dẫn → không đổi hành vi.
- Report không tồn tại → 404 đúng format D11. `report_id` và `campaign_id` cùng lúc → 422.
- Ngữ cảnh chỉ chứa dữ liệu đã che (không có PII thô).

**Tiêu chí hoàn thành**
- [ ] Test xanh, `ruff check .` sạch.
- [ ] Router export biến `router`; `GET /openapi.json` của app (chạy bằng `TestClient`) có `/api/assistant/chat`.
- [ ] Nếu T-12 đã merge (store thật): hỏi Assistant về một report thật qua UI hoặc `curl`, nhận trả lời có trích dẫn.
- [ ] PR merge vào `dev`.

**Bàn giao:** router Assistant cho T-12 (không cần đăng ký thủ công).

---

## B-11 — Đóng góp, consent, ngưỡng k≥5 + `api/contribution.py` (01/12)

- **Branch:** `feature/ai-contribution`
- **Phụ thuộc:** B-02, B-07. T-03 (khung `deps.py`). `ContributionStore` bản thật do T-12 cài; trước đó dùng bản trong bộ nhớ để test.
- **File sở hữu:** `backend/app/ai/privacy/{contribution,thresholds}.py`, `backend/app/api/contribution.py`, `backend/tests/ai/test_contribution_*.py`.

**Việc cần làm**
1. `privacy/contribution.py`: `build_contribution(report, request) -> ContributionRecord`: chỉ giữ tóm tắt đã che (`mask_for_contribution`), `scenario_family`, entity `suspect` đã chuẩn hóa, `region_code` và `audience_group` (nếu có). Không có GPS, địa chỉ, tên trường, phường/xã. `consent=false` → không tạo bản ghi cộng đồng.
2. `privacy/thresholds.py`: `apply_min_reporters(counts: dict[Key,int], k: int = 5) -> dict[Key,int|None]`: khóa dưới ngưỡng trả `None` (ẩn); gợi ý hàm `coarsen(key)` để gộp cấp (bỏ `audience_group`, rồi bỏ `region_code`).
3. `api/contribution.py`: `POST /api/reports/{report_id}/contribute`. Báo cáo phải `completed`. Từ chối đóng góp trả `status=declined` và **không** ghi gì vào dữ liệu cộng đồng. Đồng ý: ghi `pending_review` (không công khai). Chỉ chấp nhận một lần cho mỗi report (lần hai trả 409).
4. Chấp nhận `region_code` như chuỗi tùy chọn, kiểm tra độ dài/ký tự; việc kiểm tra danh sách hợp lệ do Teammate (T-13) bổ sung sau.

**Test (viết trước)**
- Từ chối: vẫn lấy được kết quả phân tích cá nhân, không có bản ghi đóng góp.
- Đồng ý: bản ghi `pending_review`, không chứa PII (kiểm tra bằng regex ở B-07).
- `apply_min_reporters`: dưới 5 trả `None`, đúng 5 trả số, nhiều khóa; `coarsen` đúng thứ tự.
- Gọi hai lần → 409. Report chưa `completed` → 409.

**Tiêu chí hoàn thành**
- [ ] Test xanh, `ruff check .` sạch.
- [ ] Router export biến `router`; `GET /openapi.json` của app (`TestClient`) có `/api/reports/{report_id}/contribute`.
- [ ] Nếu T-12 đã merge (store thật): đồng ý và từ chối đóng góp qua UI hoặc `curl`, đúng hành vi.
- [ ] PR merge vào `dev`. Đây là vùng bảo mật nên cần Teammate review.
- [ ] **Cổng G2** (cuối 01/12): ghi tình trạng P0 vào `docs/AI_DESIGN.md` và báo Bro.

**Bàn giao:** `apply_min_reporters` cho T-13, router đóng góp cho T-12.

---

## B-12 — [P1, chỉ khi qua cổng G1] Nội dung kiến thức + thống kê khu vực giả lập (02/12)

- **Branch:** `feature/ai-knowledge-content`
- **Phụ thuộc:** B-05, B-11 (`apply_min_reporters`). Bỏ qua nếu G1 trượt.
- **File sở hữu:** `data/sample/knowledge/**`, `data/sample/outbreaks/**`, `eval/gen/generate_region_stats.py`.

**Việc cần làm**
1. `data/sample/knowledge/<slug>.md` cho 6 chủ đề: `tuyen-dung-gia`, `mao-danh-ngan-hang-co-quan`, `dau-tu`, `vay-ung-tien`, `phi-truoc`, `phishing`. Frontmatter: `slug`, `title`, `scenario_family`, `summary`, `is_sample: true` (nội dung giáo dục, không phải thống kê). Thân bài: dấu hiệu, ví dụ giả lập, checklist, cách xác minh, cách xử lý nếu đã bị lừa, liên kết nội bộ tới Phân tích. Không chép nguyên văn nguồn.
2. `eval/gen/generate_region_stats.py` sinh `data/sample/outbreaks/region_stats.sample.json`: số lượt báo cáo theo `region_code` × tháng × `scenario_family` × `audience_group`, phân bố hợp lý, một số ô cố ý dưới 5 để kiểm thử ẩn dữ liệu, `is_sample=true`, ghi rõ khoảng thời gian. `region_code` dùng danh sách mã mà T-13 chốt (đọc `data/sample/geo/regions.json` nếu đã có; nếu chưa, tạo script nhận file mã làm tham số và báo Teammate).
3. `README` ngắn trong `data/sample/outbreaks/` giải thích dữ liệu là giả lập.

**Test (viết trước)**
- Kiểm tra frontmatter của từng bài; mọi `scenario_family` hợp lệ.
- Kiểm tra `region_stats` đúng schema, có ô < 5, mọi dòng `is_sample=true`.

**Tiêu chí hoàn thành**
- [ ] 6 bài kiến thức, test xanh.
- [ ] File thống kê tồn tại, có cả ô dưới ngưỡng.
- [ ] PR merge vào `dev`.

**Bàn giao:** nội dung và thống kê cho T-13.

---

## B-13 — Hardening AI, eval cuối, rà bảo mật AI (02/12)

- **Branch:** `feature/ai-hardening`
- **Phụ thuộc:** B-08 đến B-11 đã merge. Môi trường deploy của T-14 để kiểm tra chuyển provider (nếu chưa có, kiểm tra cục bộ).
- **File sở hữu:** `eval/**`, `docs/AI_DESIGN.md`, `backend/tests/ai/**`.

**Việc cần làm**
1. Chạy `eval/run_eval.py --split test` **một lần duy nhất** cho kết quả cuối (không tinh chỉnh sau đó). Lưu `eval/results/final_test.md`, ghi cả điểm yếu.
2. Rà soát ma trận handoff §9 (10 nhóm) đạt hành vi mong đợi; ghi lỗi vào `docs/AI_DESIGN.md` mục "Lỗi đã biết".
3. Kiểm tra chuyển provider: giả lập lỗi Bedrock (khóa sai hoặc `AI_PROVIDER` trỏ model không tồn tại) thì dự phòng tiếp quản; kết quả vẫn hợp lệ.
4. Rà bảo mật AI: không có nội dung chưa che trong log (tìm bằng `Select-String` trên log chạy thử), không bật model invocation logging, Lambda chỉ có quyền của role `hackathon-bedrock-lambda`, reserved concurrency và khóa Function URL đúng, `.env`/khóa không nằm trong git (`git log -p` tìm mẫu khóa), prompt injection mẫu không đổi hành vi.
5. Viết mục "Giới hạn và sai số của AI" trong `docs/AI_DESIGN.md` bằng số liệu thật từ bước 1.
6. Xác nhận `AI_MODE=real` trong cấu hình deploy; test chặn stub (B-03) vẫn xanh.

**Test:** toàn bộ `pytest -q -m "not bedrock and not integration"` xanh; chạy tay `-m bedrock` nếu Bedrock dùng được.

**Tiêu chí hoàn thành**
- [ ] `eval/results/final_test.md` tồn tại, số liệu thật, không chỉnh sau khi chạy.
- [ ] Kiểm tra chuyển provider có bằng chứng (log hoặc bảng kết quả).
- [ ] Danh sách rà soát bảo mật tick đủ, không rò khóa hay PII.
- [ ] PR merge vào `dev` trước khi đóng băng (02/12 tối).

---

## B-14 — Tài liệu nộp phần AI/Data/AWS (02–03/12)

- **Branch:** `feature/ai-submission-docs`
- **Phụ thuộc:** B-13.
- **File sở hữu:** `docs/submission/README_AI_SECTION.md`, `docs/submission/SLIDES_TECH_OUTLINE.md`, `docs/submission/QA_PREP.md`.

**Việc cần làm**
1. `README_AI_SECTION.md` để T-15 ghép vào README chính: kiến trúc AI, pipeline, cách chạy eval, **nguồn dữ liệu và giấy phép** (dữ liệu giả lập tự tạo, công cụ sinh, nguồn cảm hứng công khai), tài sản có sẵn và thư viện bên thứ ba, **dịch vụ AWS đã dùng và dữ liệu nào gửi tới model**, cách Guardrails được dùng, chính sách retention, giới hạn và sai số AI (số liệu từ B-13).
2. `SLIDES_TECH_OUTLINE.md`: dàn ý slide kỹ thuật (vấn đề, kiến trúc, điểm khác biệt: nhiều bằng chứng một incident, so khớp campaign, quyền riêng tư, kết quả eval, giới hạn, hướng mở rộng).
3. `QA_PREP.md`: 15 câu hỏi dự kiến và câu trả lời ngắn (đặc biệt về quyền riêng tư, độ chính xác, dữ liệu giả lập, chi phí, mở rộng).

**Tiêu chí hoàn thành**
- [ ] Ba file tồn tại, số liệu khớp `eval/results/final_test.md`.
- [ ] README AI section có mục khai báo dữ liệu (nguồn, phạm vi, căn cứ cho phép) đúng yêu cầu thể lệ.
- [ ] PR merge vào `dev` trước 12:00 03/12.

---

## B-15 — [ĐÃ BỎ] Assistant dạng agent trên AgentCore

**Trạng thái: ĐÃ BỎ.** Sandbox không cấp khóa để gọi AgentCore từ bên ngoài, và model chỉ là Nova. Không làm task này. Phần nội dung bên dưới giữ lại làm tham khảo cho slide.


- **Branch:** `feature/ai-agentcore-assistant`
- **Điều kiện:** không làm nếu có rủi ro cho P0 hoặc deploy. Phải được Bro đồng ý rõ ràng `[HUMAN]` vì thay đổi kiến trúc (AI thành service gọi qua mạng) và cần PR `contract`.
- **Việc cần làm (tóm tắt):** Assistant dùng Strands Agents với hai tool nội bộ (tra Blocklist qua `EntityLookup`, tìm campaign qua `CampaignRepository`), tùy chọn host trên AgentCore Runtime; router vẫn ở `api/assistant.py` và gọi runtime qua `boto3`. Trace phải che PII. Giữ đường lui về Assistant B-10 nếu runtime lỗi.
- **Tiêu chí hoàn thành:** Assistant gọi đúng tool, không bịa ngoài kết quả tool; test chuyển về B-10 khi runtime lỗi; cập nhật contract nếu đổi hành vi.
- Nếu không làm, ghi vào slide như hướng mở rộng (B-14).
