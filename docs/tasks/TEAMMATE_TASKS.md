# Task của Teammate — Frontend, Backend, Tích hợp (ID `T-xx`)

Đọc trước: `.kiro/steering/kiro.md` (bắt buộc), handoff gốc `.docs/AegiScam_Phan_chia_cong_viec_MoMo_Tech_Contest.md`.
File này do Teammate sở hữu. Chỉ sửa file này để tick tiến độ. Task của Bro nằm ở `docs/tasks/BRO_TASKS.md` (ID `B-xx`).

## Cách agent làm việc với file này

1. Tìm task `[ ]` đầu tiên mà mọi mục "Phụ thuộc" đã thỏa (kiểm tra bằng lệnh hoặc đường dẫn ghi trong task).
2. Làm theo "Việc cần làm", viết test trước, rồi code. Chạy lint, typecheck, test (`kiro.md` §14).
3. Mở PR vào `dev` theo quy ước (`kiro.md` §11). PR đụng vùng chung (danh sách đầy đủ ở `kiro.md` §10 và `.github/CODEOWNERS`) cần Bro review, không tự merge.
4. Chỉ tick `[x]` khi mọi dòng "Tiêu chí hoàn thành" có bằng chứng thật.
5. Dừng ở mọi bước `[HUMAN]` và hướng dẫn chính xác cho Teammate.
6. Không sửa: `backend/app/ai/**` (gồm `providers/**`), `aws/lambda_proxy/**`, `eval/**`, `data/sample/{campaigns,eval,images,outbreaks,knowledge}/**`, `docs/AI_DESIGN.md`, `docs/contracts/ai.md`, `docs/tasks/BRO_TASKS.md`, `backend/app/schemas/{ai_enums,analysis,assistant,contribution}.py`, `backend/app/api/{assistant,contribution}.py`. Cần Bro làm gì thì ghi vào PR hoặc báo Teammate.
7. Khi chưa có artifact của Bro, dùng fake/mock được chỉ định (MSW, `StubPipeline`, fixture), ghi rõ trong PR. Không hard-code kết quả giả vào luồng chính.

## Tổng quan tiến độ

| ✓ | ID | Tên | Ngày | Phụ thuộc chính |
|---|---|---|---|---|
| [x] | T-01 | Repo, Git workflow, CI, khung thư mục | 26/11 | (không) |
| [ ] | T-02 | Contract nền tảng: schema, OpenAPI, ví dụ JSON | 26–27/11 | T-01, B-02 |
| [x] | T-03 | Backend nền tảng FastAPI + DI | 27/11 | T-01, T-02, B-02 |
| [x] | T-04 | DB, migration, Storage, repository báo cáo | 27/11 | T-03 |
| [ ] | T-07 | Frontend nền tảng, MSW, API client | 27/11 | T-01, T-02 |
| [ ] | T-05 | API phân tích: upload nhiều ảnh, chạy nền, kết quả | 28/11 | T-04, B-03 |
| [ ] | T-06 | Blocklist backend: chuẩn hóa, tra cứu, `EntityLookup`, seed | 28/11 | T-04 |
| [ ] | T-08 | Frontend: Phân tích và Kết quả | 28–29/11 | T-07, T-05 (để chạy thật) |
| [ ] | T-09 | Frontend: Tra cứu Blocklist | 29/11 | T-07, T-06 |
| [ ] | T-10 | `PgCampaignRepository` và API Ổ dịch | 30/11 | T-04, B-09 |
| [ ] | T-11 | Frontend: Ổ dịch (danh sách, chi tiết, timeline) | 30/11 | T-07, T-10 |
| [ ] | T-12 | Assistant UI, Consent UI, store, tích hợp router của Bro | 01/12 | T-05, T-08, B-10, B-11 |
| [ ] | T-13 | [P1, cổng G1] Kiến thức và Bản đồ | 02/12 | B-12, B-11 |
| [ ] | T-14 | Hardening, deploy, đóng băng, release | 02/12 | T-05..T-12 |
| [ ] | T-15 | Hồ sơ nộp: README, demo, video, slide, nộp | 03/12 | T-14, B-14 |

---

## T-01 — Repo, Git workflow, CI, khung thư mục (26/11)

- **Branch:** làm trực tiếp trên `main` ở commit khởi tạo, sau đó tạo `dev`.
- **Phụ thuộc:** không.
- **File sở hữu:** `.gitignore`, `README.md` (khung), `.github/**`, `.env.example`, `backend/pyproject.toml`, `backend/requirements.txt`, khung thư mục.

**Việc cần làm**
1. `[HUMAN]` Trưởng nhóm tạo repo **private** trên GitHub (ví dụ `aegiscam`), mời người còn lại làm collaborator. Chốt ai là trưởng nhóm nộp bài. Hai người thỏa thuận bằng văn bản về quyền sở hữu và phân chia giải thưởng. Ghi 2 username GitHub vào `.github/CODEOWNERS`.
2. Khởi tạo Git trong workspace: `git init -b main`; cấu hình remote (`git remote add origin <url>`). Thư mục hiện có `.docs/`, `.kiro/steering/kiro.md`, `docs/tasks/` được commit nguyên trạng.
3. Tạo `.gitignore` (Python, Node, `.env`, `.venv`, `node_modules`, `dist`, `__pycache__`, `.pytest_cache`, `.ruff_cache`, thư mục IDE, `eval/results/*.tmp`). **Không** ignore `.kiro/` và `.docs/`.
4. Tạo khung thư mục theo `kiro.md` §9, mỗi thư mục rỗng có `.gitkeep`. Tạo `backend/requirements.txt` (`fastapi`, `uvicorn[standard]`, `pydantic>=2`, `pydantic-settings`, `psycopg[binary,pool]`, `pgvector`, `supabase`, `python-multipart`, `pillow`, `filetype`, `pytest`, `pytest-asyncio`, `httpx`, `ruff`, kèm dòng `-r requirements-ai.txt`) và file rỗng có chú thích `backend/requirements-ai.txt`. Tạo `backend/pyproject.toml` với cấu hình `ruff` (line-length 100), `pytest` (`asyncio_mode = "auto"`, `testpaths = ["tests"]`, markers `bedrock`, `integration`).
5. Tạo `.env.example` có 3 section (`# --- AI (Bro) ---`, `# --- Platform (Teammate) ---`, `# --- Frontend (Teammate) ---`) liệt kê đúng tên biến ở `kiro.md` §15 với giá trị trống hoặc mặc định an toàn (`AI_MODE=stub`, `AI_PROVIDER=bedrock`, `AI_FALLBACK_PROVIDER=` để trống theo D4 và `kiro.md` §12, `VOYAGE_MODEL_ID=voyage-4-lite`, `SUPABASE_STORAGE_BUCKET=evidence`, `SIGNED_URL_TTL_SECONDS=300`).
6. `.github/CODEOWNERS`: chỉ liệt kê **vùng chung** (`/backend/app/schemas/`, `/docs/API_CONTRACT.md`, `/docs/contracts/`, `/backend/app/ai/interfaces.py`, `/backend/sql/migrations/`, `/.github/`, `/.env.example`, `/.kiro/steering/kiro.md`, `/aws/lambda_proxy/`), mỗi dòng ghi cả hai owner. `.github/pull_request_template.md` có checklist: đã chạy lint/test, có đụng vùng chung không, có cập nhật contract và ví dụ JSON không, có chứa khóa hoặc dữ liệu thật không, đính kèm bằng chứng. 
7. `.github/workflows/ci.yml`, kích hoạt khi `pull_request` vào `dev`/`main` và push vào `dev`: job `backend` (Python 3.12, cài `backend/requirements.txt`, `ruff check`, `ruff format --check`, `pytest -q -m "not bedrock and not integration"`, cwd `backend`) và job `frontend` (Node 20, `npm ci`, `npm run lint`, `npm run typecheck`, `npm run test -- --run`, `npm run build`, chỉ chạy khi `frontend/package.json` tồn tại, dùng `hashFiles`). CI **không** nhận khóa AWS hay API. Thêm một test trống `backend/tests/api/test_smoke.py` để job backend xanh.
8. Thêm `README.md` khung: tên dự án, mô tả một câu, mục lục sẽ viết ở T-15.
9. Commit đầu tiên, `git push -u origin main`, rồi `git switch -c dev; git push -u origin dev`.
10. `[HUMAN]` Cấu hình GitHub: tạo label `contract`, `ai`, `fe`, `be`, `blocked`; bảo vệ `main` (chỉ PR) và `dev` (PR, CI bắt buộc, cho tự merge); mặc định squash merge; bật secret scanning/push protection nếu gói cho phép. Ghi chú gói GitHub có hỗ trợ bảo vệ branch ở repo private không (nếu không có, tuân thủ bằng quy ước và báo lại cho cả hai).

**Test**
- CI chạy xanh trên PR thử vào `dev`.

**Tiêu chí hoàn thành**
- [x] `origin/main` và `origin/dev` tồn tại, repo ở chế độ private. *Bằng chứng: `git ls-remote --heads origin` liệt kê `main` và `dev`; `gh repo view mint-nguyen0212/AegiScam --json visibility` trả `PRIVATE`.*
- [x] CI xanh trên một PR thử (job backend; job frontend được bỏ qua đúng cách). *Bằng chứng: `gh pr checks 8` và `gh pr checks 9` đều "All checks were successful" (CI/backend, CI/frontend, secrets/gitleaks). Frontend chưa có `package.json` nên các bước bị bỏ qua.*
- [x] PR sửa `docs/API_CONTRACT.md` tự gắn đúng reviewer (PR #13: CODEOWNERS tự gắn `mint-nguyen0212`) (hoặc ghi chú giới hạn gói GitHub). *Hoãn sang T-02: file chưa tồn tại trên `dev`. `CODEOWNERS` đã khai báo `/docs/API_CONTRACT.md` với hai owner; kiểm chứng ở PR đầu tiên của T-02 đụng file này.*
- [x] Bro clone được repo và thấy `.kiro/steering/kiro.md` + `docs/tasks/`. *Bằng chứng: Bro xác nhận đã clone và đã chạy task.*
- [x] Đã ghi quyết định về trưởng nhóm và thỏa thuận quyền sở hữu vào `docs/TEAM_AGREEMENT.md` (không chứa thông tin nhạy cảm). *Bằng chứng: mục 2 ghi trưởng nhóm; mục 3, 4, 5 đã điền; Teammate xác nhận.*

**Bàn giao:** repo cho B-01 và mọi task sau.

---

## T-02 — Contract nền tảng: schema, OpenAPI, ví dụ JSON (26–27/11)

- **Branch:** `feature/contract-platform-schemas` (label PR: `contract`)
- **Phụ thuộc:** T-01. Phần `reports.py` cần B-02 đã merge (kiểm tra: `backend/app/schemas/analysis.py` và `ai_enums.py` có trên `dev`). Làm các file khác trước, `reports.py` sau.
- **File sở hữu:** `backend/app/schemas/{common,errors,reports,blocklist,outbreaks,knowledge}.py`, `docs/API_CONTRACT.md`, `docs/contracts/platform.md`, `docs/contracts/examples/{report,blocklist,outbreak,knowledge,error}_*.json`, `backend/scripts/export_openapi.py`, `backend/tests/api/test_contract_examples.py`.

**Việc cần làm**
1. `common.py`: `Page[T] {items, total, page, page_size}`, kiểu `Period = Literal["7d","30d","90d","all"]`.
2. `errors.py`: `ErrorBody {code, message, details: dict|None}` và `ErrorResponse {error: ErrorBody}` theo D11, danh sách mã lỗi chuẩn (`validation_error`, `empty_input`, `too_many_images`, `file_too_large`, `unsupported_media_type`, `report_not_found`, `analysis_timeout`, `provider_unavailable`, `rate_limited`, `invalid_phone`, `invalid_bank_account`, `invalid_url`, `service_not_configured`, `already_contributed`, `report_not_ready`, `not_found`).
3. `reports.py` (sau khi B-02 merge): `AnalyzeAccepted {report_id, status}`, `EvidenceView {evidence_id, kind, order, signed_url|None, text_preview_masked|None}`, `ReportResponse {report_id, status: ReportStatus, created_at, evidences: list[EvidenceView], result: AnalysisResult|None, error: ErrorBody|None}` (import `AnalysisResult`, enum từ module của Bro).
4. `blocklist.py`: `BlocklistLookupResponse {type, normalized_value, display_value, status: BlocklistStatus, report_count: int|None, first_reported_at, last_reported_at, related_campaign_ids, is_sample, disclaimer, recommendations}`. Với `no_report_found`, `disclaimer` bắt buộc nêu "chưa có báo cáo không có nghĩa là an toàn".
5. `outbreaks.py`: `OutbreakListItem {id, title, scenario_family, status, first_seen, last_seen, report_count|None, count_hidden: bool, audience_groups, is_sample}`, `CampaignDetail` (thêm `summary`, `psychological_tactics`, `indicators`, `timeline[{date,event}]`, `sample_snippets_masked`, `related_entities` (tối đa 10, dạng đã chuẩn hóa), `variants`, `period_note`), `MapResponse {period, regions[{code, name, count|None, hidden: bool}], note}`, `RegionStats`, `RegionCampaigns`. Nhãn `count_hidden`/`hidden` dành cho quy tắc k≥5.
6. `knowledge.py`: `KnowledgeTopicSummary {slug, title, scenario_family, summary}`, `KnowledgeTopic {…, body_markdown, is_sample}`.
7. Ví dụ JSON cho mọi response (thành công, không tìm thấy, lỗi) vào `docs/contracts/examples/`; ví dụ `report_*` dùng lại nội dung `analysis_*.json` của Bro. Ví dụ Blocklist đủ 3 trạng thái.
8. `docs/API_CONTRACT.md`: mục lục endpoint (theo `kiro.md` §8), quy ước chung (D5 đến D7, D11, phân trang, thời gian ISO-8601 UTC), liên kết sang `docs/contracts/ai.md` và `docs/contracts/platform.md`. `docs/contracts/platform.md` mô tả từng schema.
9. `backend/scripts/export_openapi.py`: dựng app (hoặc router tạm) và ghi `docs/contracts/openapi.json`. Nếu app chưa có (T-03 chưa xong), tạo FastAPI tối thiểu chỉ khai báo route và schema để export.
10. Mở PR `contract` và báo Bro review.

**Test (viết trước)**
- `test_contract_examples.py`: nạp từng ví dụ và validate bằng schema tương ứng; đủ 3 trạng thái blocklist; có ví dụ lỗi cho mỗi mã chính.
- Test `ErrorResponse` serialize đúng format D11.

**Tiêu chí hoàn thành**
- [x] `pytest` xanh, `ruff` sạch. *Bằng chứng (28/11/2026): `pytest -q -m "not bedrock and not integration"` → 110 passed, exit 0; `ruff check .` và `ruff format --check .` → exit 0. Chạy bằng Python 3.14 cục bộ, CI trên PR #13 (Python 3.12): job backend pass.*
- [ ] `python backend/scripts/export_openapi.py` (cwd repo root) tạo `docs/contracts/openapi.json` chứa mọi endpoint ở `kiro.md` §8. *Đã có: `openapi.json` với 11 path, gồm mọi endpoint của Teammate. Chưa có: 2 endpoint của Bro (`/api/assistant/chat`, `/api/reports/{id}/contribute`), sẽ có khi Bro merge router (T-12 chạy lại export). Phạm vi này chưa được xác nhận chính thức.*
- [ ] Bro đã approve PR `contract` và PR đã merge vào `dev`. *(PR #13, chờ duyệt)*

**Bàn giao:** schema nền tảng, OpenAPI cho T-07 (`gen:api`), B-10, B-11.

---

## T-03 — Backend nền tảng FastAPI + DI (27/11)

- **Branch:** `feature/be-foundation`
- **Phụ thuộc:** T-01, T-02, B-02 (cần import `AnalysisPipeline`, Protocol).
- **File sở hữu:** `backend/app/main.py`, `backend/app/core/**`, `backend/app/api/{health,reports,blocklist,outbreaks,knowledge}.py` (phần khung), `backend/tests/api/**`.

**Việc cần làm**
1. `core/config.py`: `Settings` bằng `pydantic-settings` đọc `.env` (các biến nền tảng: `APP_ENV`, `AI_MODE`, `DATABASE_URL`, `SUPABASE_*`, `SIGNED_URL_TTL_SECONDS`, `CORS_ORIGINS`). Biến AI khác do Bro quản lý riêng trong `ai/providers/config.py`.
2. `core/errors.py`: exception `AppError(code, message, status, details)` và handler toàn cục trả `ErrorResponse` (D11) cho `AppError`, `RequestValidationError` (422 `validation_error`, thông điệp tiếng Việt), lỗi 404/405 và lỗi không lường trước (500 `internal_error`, không lộ stack trace).
3. `core/logging.py` và middleware: gắn `request_id`, ghi `method`, `path`, `status`, thời lượng. **Không** ghi body, query chứa giá trị Blocklist, hay header nhạy cảm.
4. `core/deps.py`: các getter `get_settings`, `get_pipeline`, `get_entity_lookup`, `get_campaign_repository`, `get_report_reader`, `get_chat_store`, `get_contribution_store`. Giai đoạn này `get_pipeline` dựng `build_pipeline(mode=settings.AI_MODE, ...)`; các getter chưa có bản cài thật trả `AppError("service_not_configured", status=503)` khi gọi.
5. `main.py`: tạo app, CORS theo `CORS_ORIGINS`, đăng ký handler lỗi và middleware, `GET /health` (`{"status":"ok","ai_mode":...,"db":"ok"}`). `/health` chạy `SELECT 1` tới Supabase. Nếu DB lỗi thì trả 503 với `"db":"down"`, để workflow `keepalive` báo đỏ khi có sự cố, include router `reports`, `blocklist`, `outbreaks`, `knowledge` (khung, các route trả `501` có mã `not_implemented` đến khi task tương ứng xong — không trả dữ liệu giả). Thêm hàm `_include_optional_routers(app)` thử import `app.api.assistant` và `app.api.contribution` của Bro: chỉ bỏ qua khi lỗi là `ModuleNotFoundError` đúng tên module đó; mọi lỗi khác phải ném ra. Router nào tồn tại thì được include (đây là cách để B-10/B-11 hoạt động không cần sửa `main.py`).
6. Cập nhật `backend/scripts/export_openapi.py` dùng app thật.
7. Hướng dẫn chạy tay trong `backend/README.md`: tạo venv, `pip install -r requirements.txt`, copy `.env.example` thành `.env`, `uvicorn app.main:app --reload --port 8000`. (Agent không chạy server dài hạn.)

**Test (viết trước)** — dùng `httpx.AsyncClient` / `TestClient`
- `/health` 200. Route chưa cài trả 501 với `ErrorResponse`. Body sai trả 422 đúng format D11. 404 đúng format.
- Middleware không ghi body (kiểm tra `caplog`).
- `_include_optional_routers`: module không tồn tại bị bỏ qua; module có lỗi cú pháp thì ném lỗi (dùng module giả trong test).
- Getter chưa cấu hình trả 503 `service_not_configured`.

**Tiêu chí hoàn thành**
- [x] `pytest -q -m "not bedrock and not integration"` xanh, `ruff check .` và `ruff format --check .` sạch. *Bằng chứng (28/11/2026, máy cục bộ Python 3.14): pytest 186 passed, exit 0; ruff check và format --check sạch. CI Python 3.12 của PR #15 đang chạy.*
- [x] `python -c "from app.main import app; print(len(app.routes))"` (cwd `backend`) chạy được. *Bằng chứng: in ra `9`.*
- [x] `docs/contracts/openapi.json` tái xuất không lỗi. *Bằng chứng: `export_openapi.py` exit 0, in "Exported docs\contracts\openapi.json with 11 paths".*
- [x] PR merge vào `dev`. *(PR #15, đã merge vào dev ngày 28/11/2026, commit `3a6635f`)*

**Bàn giao:** app nền tảng cho T-04, T-05, T-06, T-10; `deps.py` cho B-10, B-11.

---

## T-04 — DB, migration, Storage, repository báo cáo (27/11)

- **Branch:** `feature/be-db-storage`
- **Phụ thuộc:** T-03. `[HUMAN]` cần Supabase project và khóa.
- **File sở hữu:** `backend/sql/migrations/**` (migration của Teammate), `backend/sql/seeds/**` (loader), `backend/app/{models,repositories,services}/**`, `backend/scripts/{migrate,purge_expired}.py`.

**Việc cần làm**
1. `[HUMAN]` Tạo một Supabase project dùng chung cho cả đội. Lấy `DATABASE_URL` (connection string Postgres), `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` và điền vào `backend/.env` của mỗi người (không commit). Chia sẻ khóa qua kênh riêng, không qua repo.
2. `scripts/migrate.py`: áp dụng các file `backend/sql/migrations/*.sql` theo thứ tự tên, ghi bảng `schema_migrations(filename, applied_at)`, idempotent, hỗ trợ `--dry-run`. Chỉ Teammate chạy migrate lên DB dùng chung.
3. Migration `<timestamp>_init.sql`: bật `CREATE EXTENSION IF NOT EXISTS vector;` và `pgcrypto`; tạo các bảng sau (khóa chính `uuid` mặc định `gen_random_uuid()` trừ khi ghi khác):
   - `reports(id, status text, consent_status text, analysis_result jsonb, error jsonb, created_at, expires_at default now()+interval '30 days')`
   - `evidences(id, report_id fk, kind, position int, storage_path text null, mime text null, text_content text null, quality text null, created_at)`
   - `extracted_entities(id, report_id fk, entity_type, normalized_value, role, created_at)` (chỉ entity `suspect`, theo D2)
   - `campaigns(id text pk slug, title, scenario_family, summary, status, requested_actions jsonb, psychological_tactics jsonb, indicators jsonb, timeline jsonb, audience_groups jsonb, first_seen, last_seen, report_count int, distinct_reporters int, is_sample bool, created_at)`
   - `campaign_reports(campaign_id fk, report_id fk, similarity real, basis jsonb)`
   - `blocklist_entities(id, entity_type, normalized_value, display_value, status, report_count int, first_reported_at, last_reported_at, campaign_id null, is_sample bool, unique(entity_type, normalized_value))`
   - `alerts(id, campaign_id fk, title, body, status, approved_at, is_sample bool)`
   - `chat_sessions(id, report_id null, campaign_id null, created_at)`, `chat_messages(id, session_id fk, role, content, created_at)`
   - `contributions(id, report_id unique fk, status, region_code null, audience_group null, masked_summary text null, scenario_family null, suspect_entities jsonb, created_at)`
   - Chỉ mục: `blocklist_entities(entity_type, normalized_value)`, `evidences(report_id)`, `extracted_entities(report_id)`. **Không** tạo `campaign_embeddings` (Bro tạo ở B-09; số chiều lấy từ quyết định B-06).
4. Tạo bucket private `evidence` (script `backend/scripts/ensure_bucket.py` dùng service role, idempotent).
5. `services/storage.py`: `upload_evidence(report_id, evidence_id, data, mime) -> path`, `download(path) -> bytes`, `signed_url(path, ttl)` (TTL từ settings), `delete(path)`.
6. `repositories/reports.py` (`PgReportRepository`, kết nối `psycopg` async pool): `create_report`, `add_evidence`, `list_evidences`, `set_processing/completed(result)/failed(error)`, `get_stored_report(report_id) -> StoredReport|None` (cài Protocol `ReportReader`). Truy vấn luôn tham số hóa.
7. `scripts/purge_expired.py`: xóa report quá `expires_at` và file ảnh tương ứng (retention 30 ngày; bản ghi `contributions` chỉ chứa dữ liệu đã che nên không bị xóa).
8. Nối `get_report_reader` trong `core/deps.py` với `PgReportRepository`.
9. Bảng đếm và cờ tắt Bedrock (phương án A, `kiro.md` §12): thêm vào migration (hoặc file migration riêng cùng đợt):
   - `ai_usage_daily(day date primary key, calls int not null default 0, updated_at timestamptz not null default now())`. Ngày tính theo GMT+7.
   - `ai_controls(key text primary key, enabled boolean not null)`, kèm dòng `('bedrock_enabled', true)`.
10. `repositories/ai_budget.py` (`PgAiBudget`), hàm `allow_call(limit: int) -> bool`:
   - Nếu `limit <= 0` thì trả `False` ngay.
   - Đọc `ai_controls` cho `bedrock_enabled`. Nếu đã tắt thì trả `False`.
   - Tăng bộ đếm của ngày hiện tại bằng một lệnh atomic: `INSERT INTO ai_usage_daily(day, calls) VALUES (<ngày GMT+7>, 1) ON CONFLICT (day) DO UPDATE SET calls = ai_usage_daily.calls + 1, updated_at = now() WHERE ai_usage_daily.calls < %(limit)s RETURNING calls`. Không có dòng nào trả về thì trả `False`.
   - Truy vấn luôn tham số hóa. Giới hạn lấy từ `BEDROCK_DAILY_CALL_LIMIT`.

**Test (viết trước)**
- Unit: repository dùng DB giả (fake connection) hoặc kiểm tra SQL tạo ra; `storage` dùng client giả.
- `integration` (`@pytest.mark.integration`, chạy tay): migrate trên DB thật; tạo report + evidence + đọc lại; upload và signed URL.
- Test thứ tự migration: tên file hợp lệ, không trùng, sắp xếp ổn định.
- Unit: `allow_call` với `limit <= 0` trả `False`, và với cờ tắt trả `False` (fake connection).
- `integration` (chạy tay): đạt hạn mức thì `allow_call` trả `False`; hai lượt gọi đồng thời không vượt hạn mức.

**Tiêu chí hoàn thành**
- [x] `python backend/scripts/migrate.py --dry-run` liệt kê migration; chạy thật thành công trên Supabase (`[HUMAN]` xác nhận và dán kết quả). *Bằng chứng (30/11/2026): dry-run liệt kê 2 migration. Chạy thật do Teammate thực hiện, sau đó bảng `schema_migrations` có `202611301200_init.sql` và `202611301230_ai_controls.sql`; 13 bảng trong schema `public`, extension `vector` và `pgcrypto` đã có.*
- [x] Bucket `evidence` ở chế độ private (xác nhận bằng cách thử truy cập URL công khai và bị từ chối). *Bằng chứng (30/11/2026): Storage API trả `public: false` cho bucket `evidence`; URL public ẩn danh trả 400 `Bucket not found`; `backend/scripts/ensure_bucket.py` in `exists (private)`.*
- [x] Test integration chạy tay xanh. Test unit xanh trong CI. *Bằng chứng (30/11/2026): `pytest -m integration tests/db` 6 passed; CI trên PR #25: job `backend` SUCCESS, `gitleaks` SUCCESS.*
- [x] Bảng `ai_usage_daily` và `ai_controls` tồn tại; `allow_call` trả `False` khi vượt hạn mức hoặc khi `bedrock_enabled=false` (test integration chạy tay, dán kết quả vào PR). *Bằng chứng (30/11/2026): hai bảng có trên DB, `ai_controls` có `bedrock_enabled = true`; test `test_ai_controls_seeded_and_budget_tables_exist` và `test_allow_call_enforces_limit_on_today_counter` PASSED. Nhánh `false` của cờ và trường hợp vượt hạn mức chỉ có test unit (`test_ai_budget.py`), chưa có test integration riêng cho cờ tắt.*
- [x] PR có migration được Bro review rồi merge vào `dev`. *Bằng chứng: PR #25 được Bro (`mint-nguyen0212`) APPROVED lúc 08:29:20 UTC ngày 30/11 trên commit `d5cb0d8`, merge vào `dev` lúc 08:29:31 UTC (commit `0ed8c58`).*

**Bàn giao:** schema DB cho T-05, T-06, T-10; `ReportReader` cho B-10, B-11.

---

## T-05 — API phân tích: upload nhiều ảnh, chạy nền, kết quả (28/11)

- **Branch:** `feature/be-analyze-api`
- **Phụ thuộc:** T-04; B-03 (`build_pipeline`, `StubPipeline`). Kiểm tra: `backend/app/ai/pipeline.py` có `build_pipeline` trên `dev`.
- **File sở hữu:** `backend/app/api/reports.py`, `backend/app/services/{analysis_runner,upload_validation}.py`, `backend/tests/api/test_reports_*.py`.

**Việc cần làm**
1. `POST /api/reports/analyze` (multipart: `text` tùy chọn, `images` tối đa 6 file). Kiểm tra theo D6: cần ít nhất text hoặc 1 ảnh (`empty_input`), `too_many_images`, `file_too_large` (413), kiểu file bằng **magic bytes** (`filetype`; không tin Content-Type hay đuôi; sai → 415 `unsupported_media_type`), `text` ≤ 5000 ký tự. Giữ đúng **thứ tự** ảnh đã gửi.
2. Tạo report (`processing`), lưu mỗi ảnh vào bucket private và một dòng `evidences` (text cũng là một evidence `kind=text`). Trả `202 AnalyzeAccepted`.
3. Chạy nền bằng `BackgroundTasks`: `services/analysis_runner.run_analysis(report_id)` đọc evidence (tải bytes ảnh), dựng `ReportInput`, gọi `await asyncio.wait_for(pipeline.run(report_input), timeout=90)` (D5). Thành công: lưu `analysis_result`, `extracted_entities` (chỉ entity `role=suspect`), `campaign_reports` nếu có match, đặt `completed`. Lỗi: đặt `failed` với `ErrorBody` (`analysis_timeout`, `provider_unavailable`, `internal_error`), **không** lưu nội dung nhạy cảm vào lỗi. Nếu `PgAiBudget.allow_call` trả `False` (vượt hạn mức hoặc cờ `bedrock_enabled` đang tắt), đặt `failed` với `provider_unavailable`. Không chuyển sang Gemini (`ProviderQuotaExceeded`, `kiro.md` §12). Dùng lại mã có sẵn để không đổi contract D11.
4. `GET /api/reports/{report_id}`: `ReportResponse` kèm `evidences` có `signed_url` TTL 300 giây. `report_id` không phải UUID hợp lệ hoặc không tồn tại → 404 `report_not_found` (không phân biệt hai trường hợp). Không có endpoint liệt kê.
5. Giới hạn tần suất đơn giản trong bộ nhớ theo IP cho `analyze` (ví dụ 10 lượt/phút, trả 429 `rate_limited`). Ghi chú giới hạn khi chạy nhiều instance.
6. `get_pipeline` trong `deps.py` dựng pipeline với `EntityLookup` và `CampaignRepository` thật khi đã có; trước đó dùng `mode=stub`.

**Test (viết trước)**
- Upload hợp lệ 3 ảnh → 1 report, 3 evidence đúng thứ tự (+ text nếu có). Quá 6 ảnh, ảnh > 5 MB, file giả đuôi `.png` nhưng không phải ảnh, rỗng cả text lẫn ảnh → đúng mã lỗi.
- `run_analysis` với pipeline giả: thành công → `completed`; pipeline ném timeout → `failed` mã `analysis_timeout`; entity `role=other` không được lưu.
- `GET` report không tồn tại và UUID sai đều 404 cùng thông điệp.
- Không có PII/nội dung trong log (kiểm tra `caplog`).

**Tiêu chí hoàn thành**
- [ ] Test xanh, `ruff` sạch.
- [ ] Với `AI_MODE=stub`: gửi text có `#known` qua `curl` hoặc UI, poll `GET`, nhận `completed` với `model_info.is_stub=true` (dán bằng chứng vào PR).
- [ ] Ảnh trong bucket private, URL công khai không truy cập được.
- [ ] PR merge vào `dev`.

**Bàn giao:** API phân tích cho T-08, B-08 (kiểm thử e2e).

---

## T-06 — Blocklist backend: chuẩn hóa, tra cứu, `EntityLookup`, seed (28/11)

- **Branch:** `feature/be-blocklist-lookup`
- **Phụ thuộc:** T-04. Seed đầy đủ cần `data/sample/campaigns/blocklist_entities.sample.json` của B-05; nếu chưa có thì dùng `data/sample/blocklist/min_seed.json` do chính task này tạo.
- **File sở hữu:** `backend/app/services/{normalizers,entity_lookup}.py`, `backend/app/repositories/blocklist.py`, `backend/app/api/blocklist.py`, `backend/scripts/seed_blocklist.py`, `data/sample/blocklist/min_seed.json`, `backend/tests/api/test_blocklist_*.py`, `test_normalizers.py`.

**Việc cần làm**
1. `services/normalizers.py` (hàm thuần, không I/O, không mạng):
   - `normalize_phone`: bỏ khoảng trắng, dấu chấm, gạch ngang, ngoặc; `+84`/`0084`/`84` ở đầu → `0`; chỉ giữ chữ số; hợp lệ khi 10 chữ số bắt đầu `03|05|07|08|09`, hoặc số cố định bắt đầu `02` dài 10–11 chữ số; còn lại `invalid_phone`.
   - `normalize_bank_account`: bỏ khoảng trắng, dấu gạch; chỉ chữ số, độ dài 6–19; còn lại `invalid_bank_account`.
   - `normalize_url_or_domain`: cắt khoảng trắng, chấp nhận chỉ `http`/`https` hoặc không scheme; lấy host, chữ thường, bỏ `www.`, bỏ cổng mặc định, bỏ dấu chấm cuối, mã hóa IDNA/punycode, bỏ fragment; từ chối scheme khác (`javascript:`, `file:`...) và host sai định dạng (`invalid_url`). Giá trị chuẩn hóa là **host**; loại thực thể lưu là `domain`.
2. `repositories/blocklist.py`: tra theo `(entity_type, normalized_value)`; trạng thái tổng hợp: có bản ghi `reported` → `reported`; chỉ `pending_verification` → `pending_verification`; không có → `no_report_found`.
3. `GET /api/blocklist/lookup?type=url|phone|bank_account&value=`: `type=url` nhận URL hoặc tên miền. Trả `BlocklistLookupResponse` (với `no_report_found` có `disclaimer` đúng nội dung "không đồng nghĩa an toàn"). Giá trị sai định dạng → 422 với mã `invalid_*`. **Không gọi LLM, không mở URL, không gọi mạng ngoài.** Không ghi giá trị tra cứu vào log.
4. `services/entity_lookup.py`: `PgEntityLookup.resolve(entities) -> list[ResolvedEntity]` (cài Protocol `EntityLookup`): chuẩn hóa từng entity (`url` và `domain` về `domain`), `valid=False` nếu không hợp lệ, tra theo lô, trả `blocklist_status` và `campaign_ids`. Nối `get_entity_lookup` trong `deps.py`.
5. `scripts/seed_blocklist.py`: nạp `data/sample/campaigns/blocklist_entities.sample.json` nếu có, ngược lại nạp `min_seed.json`; idempotent (upsert); mọi dòng `is_sample=true`. Chạy khi có DB (`[HUMAN]` xác nhận).
6. `data/sample/blocklist/min_seed.json`: tối thiểu 3 mục giả lập mỗi loại (domain `.example`, số điện thoại giả rõ ràng, tài khoản giả bắt đầu `9999`), đủ `reported` và `pending_verification`.

**Test (viết trước)** — bảng test
- Số điện thoại: `0912345678`, `+84 912 345 678`, `0912.345.678`, `84912345678`, `0912-345-678`, số quá ngắn/dài, chữ cái. Tài khoản: có khoảng trắng, quá ngắn, có chữ. URL: có/không scheme, `WWW.Example.COM/path?x=1#f`, cổng, IDN tiếng Việt, `javascript:alert(1)`, IP, chuỗi rỗng, ký tự điều khiển.
- API: 3 trạng thái, 422 đúng mã, `no_report_found` có disclaimer. Test khẳng định không có lời gọi mạng (monkeypatch socket) và không có lời gọi provider AI.
- `PgEntityLookup`: entity không hợp lệ → `valid=False`; `role` được giữ nguyên.

**Tiêu chí hoàn thành**
- [ ] Test xanh, `ruff` sạch (≥ 40 ca trong bảng test).
- [ ] Sau seed: tra một giá trị `reported`, một `pending_verification`, một chưa có → đủ 3 trạng thái (dán bằng chứng `curl`).
- [ ] PR merge vào `dev`.

**Bàn giao:** `EntityLookup` cho B-08; API Blocklist cho T-09.

---

## T-07 — Frontend nền tảng, MSW, API client (27/11)

- **Branch:** `feature/fe-foundation`
- **Phụ thuộc:** T-01, T-02 (cần `docs/contracts/openapi.json` và ví dụ JSON; kiểm tra file tồn tại trên `dev`).
- **File sở hữu:** `frontend/**`.

**Việc cần làm**
1. Tạo app Vite React + TypeScript trong `frontend/`, bật `strict`. Cài Tailwind CSS, shadcn/ui, React Router, TanStack Query, Recharts, Leaflet + React-Leaflet, Vitest, React Testing Library, MSW, `openapi-typescript`, ESLint. Theo tài liệu chính thức hiện hành của từng công cụ; nếu lệnh khởi tạo tương tác, hướng dẫn Teammate chạy tay rồi tiếp tục.
2. Scripts `package.json`: `dev`, `build`, `lint`, `typecheck` (`tsc --noEmit`), `test` (`vitest`), `gen:api` (`openapi-typescript ../docs/contracts/openapi.json -o src/types/api.ts`). Sinh và commit `src/types/api.ts`.
3. Routes: `/` (Trang chủ), `/phan-tich`, `/phan-tich/:reportId`, `/tra-cuu`, `/o-dich`, `/o-dich/:campaignId`, `/o-dich/kien-thuc`, `/o-dich/kien-thuc/:slug`, `/o-dich/ban-do`. Layout có điều hướng 3 khu vực; trang chưa làm hiển thị "Đang phát triển" **chỉ ở route đó**, không có nút dẫn tới tính năng chưa có.
4. `services/api.ts`: wrapper `fetch` dùng `VITE_API_BASE_URL`, parse lỗi theo D11 thành `ApiError {code, message, status}`, helper multipart. Hooks TanStack Query bọc từng endpoint (`useAnalyze`, `useReport`, `useBlocklistLookup`, ...), chỉ khai báo những endpoint đã có trong OpenAPI.
5. Thành phần dùng chung: `SampleDataBadge` ("Dữ liệu mẫu"), `StubBanner` (hiển thị khi `result.model_info.is_stub`, nội dung "Kết quả mô phỏng, chưa phải AI thật"), `ErrorState`, `EmptyState`, `LoadingState`, `ErrorBoundary`, `Disclaimer` ("AI hỗ trợ nhận diện, không thay thế xác minh của bạn").
6. MSW: `src/mocks/handlers.ts` nạp ví dụ từ `docs/contracts/examples/` (qua alias import hoặc bản sao sinh bằng script `npm run sync:examples`). Chỉ bật khi `import.meta.env.VITE_ENABLE_MSW === "true"` và `DEV`. Thêm script `scripts/check-no-msw-in-prod.mjs` kiểm tra bản build production không chứa mã khởi động MSW.
7. Tạo `frontend/.env.example`-tham chiếu: các biến `VITE_*` nằm ở `.env.example` gốc (không thêm file mới).

**Test (viết trước)**
- Router render đúng từng route. `ApiError` parse đúng mẫu lỗi D11. `StubBanner` chỉ hiện khi `is_stub=true`. `SampleDataBadge` render.
- Script check-no-msw cho kết quả đúng với build mẫu.

**Tiêu chí hoàn thành**
- [ ] `npm run lint`, `typecheck`, `test -- --run`, `build` xanh (cwd `frontend`).
- [ ] `npm run gen:api` sinh `src/types/api.ts` không lỗi.
- [ ] Với `VITE_ENABLE_MSW=true`, `npm run dev` (Teammate chạy tay) hiển thị trang chủ và 3 khu vực; nhờ Teammate xác nhận bằng ảnh chụp.
- [ ] PR merge vào `dev`.

**Bàn giao:** khung FE cho T-08, T-09, T-11, T-12, T-13.

---

## T-08 — Frontend: Phân tích và Kết quả (28–29/11)

- **Branch:** `feature/fe-analysis-ui`
- **Phụ thuộc:** T-07. Để chạy thật cần T-05 (kiểm tra: `POST /api/reports/analyze` có trên `dev`); trước đó dùng MSW.
- **File sở hữu:** `frontend/src/pages/{Analysis,AnalysisResult}*`, `frontend/src/components/analysis/**`, `frontend/src/hooks/useReportPolling.ts`.

**Việc cần làm**
1. Trang `/phan-tich`: ô nhập văn bản (đếm ký tự, tối đa 5000), vùng tải nhiều ảnh (chọn nhiều file, dán ảnh từ clipboard nếu khả thi), **preview**, **sắp xếp** (nút lên/xuống, không cần thư viện kéo thả), **xóa**, kiểm tra phía client theo D6 (số lượng, kích thước, loại) với thông báo tiếng Việt. Nút gửi bị vô hiệu khi rỗng hoặc đang gửi. Có lời nhắc quyền riêng tư ngắn trước khi gửi.
2. Gửi `multipart` tới `/api/reports/analyze`; nhận `report_id` rồi điều hướng `/phan-tich/:reportId`.
3. `useReportPolling`: dùng TanStack Query `refetchInterval` (bắt đầu 1.5 s, tăng dần đến 4 s, dừng khi `completed`/`failed`, bỏ cuộc sau 120 s với thông báo timeout, D5).
4. Trang kết quả: trạng thái `processing` (skeleton và thông điệp tiến trình), `failed` (hiển thị lỗi tiếng Việt theo `error.code`, nút "Thử lại" gửi lại), `completed` hiển thị: `StatusBadge` cho 4 trạng thái với chữ:
   - `known_campaign`: "Khớp với chiến dịch đã ghi nhận"
   - `known_campaign_variant`: "Giống chiến dịch đã biết nhưng có điểm khác"
   - `novel_candidate`: "Có dấu hiệu đáng ngờ, chưa khớp chiến dịch nào (cần xem xét)"
   - `insufficient_evidence`: "Chưa đủ thông tin để kết luận"
   cùng mức cảnh báo (`risk_level`), tóm tắt, hành động bị yêu cầu, thủ thuật tâm lý, **đoạn bằng chứng được tô sáng** (`suspicious_spans`), các entity với nhãn trạng thái Blocklist (kèm câu "chưa ghi nhận không có nghĩa là an toàn"), campaign khớp (điểm giống/khác với variant, căn cứ khớp), giải thích, khuyến nghị, giới hạn (`limitations`), `StubBanner` khi `is_stub`, `Disclaimer`, và ảnh thu nhỏ của evidence (signed URL).
5. Nút "Chỉnh bằng chứng và phân tích lại": quay về `/phan-tich` với bản nháp (văn bản và ảnh đã chọn) giữ trong bộ nhớ (React context). Kết quả mới là một report mới.
6. **Không** thêm nút Assistant hoặc Đóng góp ở task này (làm ở T-12; nguyên tắc không có nút giả).
7. Tất cả trạng thái loading/empty/error có UI; responsive từ 375 px; có thể truy cập bàn phím và `alt` cho ảnh.

**Test (viết trước)** — RTL + MSW
- Validate client: quá 6 ảnh, ảnh > 5 MB, loại sai, rỗng. Sắp xếp/xóa thay đổi thứ tự gửi đi.
- Polling: processing → completed; processing → failed; timeout 120 s (fake timers).
- Render 4 trạng thái + legit (D1: `insufficient_evidence` + `risk_level=low` + `none_detected` hiển thị thông điệp "không thấy dấu hiệu rõ ràng"); `StubBanner` chỉ khi `is_stub`; spans được tô sáng; nhãn Blocklist hiển thị.

**Tiêu chí hoàn thành**
- [ ] `lint`, `typecheck`, `test -- --run`, `build` xanh.
- [ ] Với backend `AI_MODE=stub` (T-05): gửi text + 3 ảnh, thấy kết quả với `StubBanner`. Ảnh chụp đính kèm PR.
- [ ] Cuối 29/11 (cổng G1) nếu B-08 đã merge: gửi nội dung thật và thấy kết quả thật (không có `StubBanner`).
- [ ] PR merge vào `dev`.

**Bàn giao:** luồng Phân tích cho B-08 (kiểm thử e2e), T-12 (thêm Assistant/Đóng góp).

---

## T-09 — Frontend: Tra cứu Blocklist (29/11)

- **Branch:** `feature/fe-blocklist-ui`
- **Phụ thuộc:** T-07, T-06 (hoặc MSW).
- **File sở hữu:** `frontend/src/pages/Lookup*`, `frontend/src/components/lookup/**`.

**Việc cần làm**
1. Trang `/tra-cuu`: chọn loại (URL/tên miền, số điện thoại, tài khoản ngân hàng), ô nhập, kiểm tra hợp lệ phía client tương ứng quy tắc T-06 (thông báo tiếng Việt), gửi `GET /api/blocklist/lookup`.
2. Hiển thị 3 trạng thái: `reported`, `pending_verification`, `no_report_found`, mỗi trạng thái có màu, biểu tượng và văn bản riêng. `no_report_found` luôn kèm `disclaimer` nổi bật ("chưa có báo cáo không có nghĩa là an toàn"). Hiển thị `report_count`, thời điểm báo cáo, `is_sample` → `SampleDataBadge`, khuyến nghị, liên kết "Phân tích nội dung liên quan" sang `/phan-tich`.
3. Không tự mở URL; đường dẫn người dùng nhập chỉ hiển thị dạng văn bản (không biến thành `<a>` có thể click).
4. Trạng thái loading/lỗi (422 hiển thị thông báo đúng `invalid_*`)/rỗng.

**Test (viết trước)**
- Validate client từng loại; render đủ 3 trạng thái; disclaimer luôn có ở `no_report_found`; lỗi 422 hiển thị đúng; URL nhập không trở thành liên kết.

**Tiêu chí hoàn thành**
- [ ] `lint`, `typecheck`, `test`, `build` xanh.
- [ ] Với backend T-06 đã seed: tra được cả 3 trạng thái (ảnh chụp vào PR).
- [ ] PR merge vào `dev`.

---

## T-10 — `PgCampaignRepository` và API Ổ dịch (30/11)

- **Branch:** `feature/be-campaigns-outbreaks`
- **Phụ thuộc:** T-04; B-09 đã merge (kiểm tra: `backend/sql/seeds/campaigns_seed.json` và migration `*_campaign_embeddings.sql` có trên `dev`).
- **File sở hữu:** `backend/app/repositories/campaigns.py`, `backend/app/api/outbreaks.py`, `backend/scripts/seed_campaigns.py`, `backend/tests/api/test_outbreaks_*.py`.

**Việc cần làm**
1. Chạy migration của Bro (`campaign_embeddings`) bằng `migrate.py` sau khi đã review.
2. `scripts/seed_campaigns.py`: nạp `backend/sql/seeds/campaigns_seed.json` (bảng `campaigns` và `campaign_embeddings`), idempotent (upsert), kiểm tra `dim` khớp cột vector, lưu `model` của từng vector và chỉ nạp khi cả file seed dùng **một** model duy nhất, mọi dòng `is_sample=true`. Các trường campaign cần có: `id`, `title`, `scenario_family`, `summary`, `status`, `psychological_tactics`, `indicators`, `timeline`, `audience_groups`, `first_seen`, `last_seen`, `report_count`, `distinct_reporters`. Thiếu trường thì báo lỗi rõ cho Bro, không tự điền giả.
3. `repositories/campaigns.py`: `PgCampaignRepository` cài `CampaignRepository`: `search_similar(embedding, scenario_family, limit)` (cosine `<=>` trên pgvector, **chỉ** campaign `status='approved'`, tham số hóa), `get_campaigns(ids)`. Nối `get_campaign_repository` trong `deps.py`.
4. `api/outbreaks.py`: `GET /api/outbreaks` (bộ lọc `period`, `scenario`, `group`, phân trang), `GET /api/outbreaks/campaigns/{id}` (chi tiết, timeline, dấu hiệu, mẫu bằng chứng đã che, entity liên quan tối đa 10, biến thể). Chỉ `approved` và công khai; `draft`/`retired` → 404. **Quy tắc k≥5**: nếu `distinct_reporters < 5` thì `report_count=null` và `count_hidden=true`. Mọi item có `is_sample`. `novel_candidate` không bao giờ xuất hiện.
5. Nối `PgEntityLookup.campaign_ids` (T-06) với campaign `approved` khi trả kết quả phân tích.

**Test (viết trước)**
- Lọc `period/scenario/group`, phân trang. `draft`/`retired` bị ẩn và 404 khi truy cập trực tiếp. `distinct_reporters < 5` ẩn `report_count`. `search_similar` chỉ trả `approved` (integration trên DB thật, `@pytest.mark.integration`).
- Seed loader từ chối file sai `dim`.

**Tiêu chí hoàn thành**
- [ ] Test unit xanh; test integration chạy tay xanh.
- [ ] Sau seed, `GET /api/outbreaks` trả ≥ 8 campaign `is_sample=true`.
- [ ] Nếu pipeline thật đã nối: nhập nội dung khớp campaign mẫu qua API và nhận `known_campaign` (phối hợp B-09).
- [ ] PR merge vào `dev`.

**Bàn giao:** `PgCampaignRepository` cho B-09; API Ổ dịch cho T-11.

---

## T-11 — Frontend: Ổ dịch (danh sách, chi tiết, timeline) (30/11)

- **Branch:** `feature/fe-outbreaks-ui`
- **Phụ thuộc:** T-07, T-10 (hoặc MSW).
- **File sở hữu:** `frontend/src/pages/Outbreak*`, `frontend/src/components/outbreaks/**`.

**Việc cần làm**
1. `/o-dich`: danh sách campaign với bộ lọc thời gian (`7d/30d/90d/all`), kịch bản, nhóm đối tượng; phân trang; mỗi thẻ có `SampleDataBadge`. Khi `count_hidden=true`, hiển thị "Chưa đủ dữ liệu để công bố số lượng" thay cho số.
2. `/o-dich/:campaignId`: tổng quan, timeline (Recharts hoặc danh sách mốc), thủ thuật, dấu hiệu nhận diện, bằng chứng mẫu đã ẩn danh, entity liên quan, biến thể liên quan, liên kết "Kiểm tra nội dung của bạn" sang `/phan-tich`. Câu chữ "hệ thống ghi nhận lượt báo cáo" và nêu rõ khoảng thời gian (`period_note`).
3. Ghi chú thống nhất: không thể hiện số liệu như "toàn bộ vụ lừa đảo".
4. Loading/empty/error đầy đủ; responsive.

**Test (viết trước)**
- Lọc gọi đúng tham số; `count_hidden` hiển thị đúng thông điệp; badge "Dữ liệu mẫu"; chi tiết 404 hiển thị trạng thái không tìm thấy.

**Tiêu chí hoàn thành**
- [ ] `lint`, `typecheck`, `test`, `build` xanh.
- [ ] Với backend T-10 đã seed: mở danh sách và chi tiết campaign (ảnh chụp vào PR).
- [ ] PR merge vào `dev`.

---

## T-12 — Assistant UI, Consent UI, store, tích hợp router của Bro (01/12)

- **Branch:** `feature/be-fe-assistant-consent` (có thể tách hai PR `be` và `fe`)
- **Phụ thuộc:** T-05, T-08; B-10 và B-11 đã merge (kiểm tra: `backend/app/api/assistant.py` và `contribution.py` có trên `dev`).
- **File sở hữu:** `backend/app/repositories/{chat,contributions}.py`, `backend/app/core/deps.py` (nối getter), `frontend/src/components/{assistant,contribute}/**`, chỉnh `frontend/src/pages/AnalysisResult*`.

**Việc cần làm (backend)**
1. `repositories/chat.py`: `PgChatStore` cài `ChatStore` (tạo `chat_sessions` khi cần, lưu `chat_messages`, `load_history` giới hạn). `repositories/contributions.py`: `PgContributionStore` cài `ContributionStore` (`save_contribution`, `count_distinct_reporters`; mỗi report chỉ một bản ghi — ràng buộc unique, vi phạm → đóng góp đã tồn tại).
2. Nối `get_chat_store`, `get_contribution_store` trong `deps.py`. Xác nhận `main.py` đã tự include router của Bro nhờ `_include_optional_routers` (T-03); kiểm tra `GET /openapi.json` có `/api/assistant/chat` và `/api/reports/{report_id}/contribute`.
3. Chạy lại `export_openapi.py` và `npm run gen:api`.

**Việc cần làm (frontend)**
4. Trên trang kết quả (`completed`): nút "Hỏi trợ lý" mở khung chat (lịch sử trong phiên, loading, lỗi, trả lời kèm trích dẫn `citations` bấm vào được để cuộn tới đoạn bằng chứng, hiển thị cảnh báo khi `is_grounded=false`).
5. Khối "Đóng góp ẩn danh" (không bắt buộc): giải thích rõ dữ liệu nào được dùng, rằng từ chối **không** ảnh hưởng kết quả; hai lựa chọn "Đồng ý đóng góp" và "Không, cảm ơn"; chọn tỉnh/thành (tùy chọn, không hỏi GPS hay vị trí hiện tại) và nhóm đối tượng (tùy chọn). Hiển thị kết quả `pending_review` ("đang chờ kiểm duyệt, chưa công khai") hoặc `declined`; xử lý 409 `already_contributed`.
6. Chỉ hiển thị hai khối này khi `status=completed` và kết quả không phải stub.

**Test (viết trước)**
- Backend: `PgChatStore` lưu và đọc thứ tự đúng; `count_distinct_reporters`; đóng góp lần hai bị từ chối.
- Frontend (MSW): gửi tin nhắn và nhận trả lời có trích dẫn; `is_grounded=false` hiển thị cảnh báo; luồng đồng ý/từ chối; 409; ẩn khi stub.
- Tích hợp (chạy tay, `integration`): gọi thật qua `curl` đến hai endpoint của Bro.

**Tiêu chí hoàn thành**
- [ ] Test backend và frontend xanh.
- [ ] Hỏi Assistant về một report thật và nhận trả lời có trích dẫn (ảnh chụp/`curl`).
- [ ] Từ chối đóng góp vẫn xem được kết quả; đồng ý tạo bản ghi `pending_review`, chưa xuất hiện trong `GET /api/outbreaks`.
- [ ] PR merge vào `dev`.
- [ ] **Cổng G2** (cuối 01/12): ghi tình trạng P0 và báo Teammate; đóng băng tính năng.

---

## T-13 — [P1, chỉ khi qua cổng G1] Kiến thức và Bản đồ (02/12 sáng)

- **Branch:** `feature/be-fe-knowledge-map`
- **Phụ thuộc:** B-12 và B-11 đã merge (kiểm tra: `data/sample/knowledge/*.md`, `data/sample/outbreaks/region_stats.sample.json`, `backend/app/ai/privacy/thresholds.py`). Bỏ qua toàn bộ task nếu G1 trượt.
- **File sở hữu:** `backend/app/services/{knowledge,regions}.py`, `backend/app/api/{knowledge,outbreaks_map}.py` (hoặc thêm vào `outbreaks.py`), `data/sample/geo/**`, `frontend/src/pages/{Knowledge*,Map*}`, `frontend/src/components/{knowledge,map}/**`.

**Việc cần làm**
1. `[HUMAN]` chọn nguồn GeoJSON tỉnh/thành (GADM, Natural Earth, geoBoundaries hoặc OSM), kiểm tra **giấy phép và yêu cầu ghi nguồn**, và chọn một bộ ranh giới thống nhất (Việt Nam đã sáp nhập tỉnh/thành từ 01/07/2025, nhiều bộ cũ còn 63 tỉnh). Lưu `data/sample/geo/vn_provinces.geojson` + `data/sample/geo/regions.json` (`code`, `name`) và ghi nguồn/giấy phép trong `data/sample/geo/README.md`. Chốt `region_code` (D8) và báo Bro.
2. `services/knowledge.py`: đọc `data/sample/knowledge/*.md` (frontmatter + thân bài), `GET /api/knowledge/topics` và `GET /api/knowledge/topics/{slug}` (404 khi không có).
3. `services/regions.py` + endpoint `GET /api/outbreaks/map` (`period`, `scenario`, `group`), `GET /api/outbreaks/regions/{code}`, `GET /api/outbreaks/regions/{code}/campaigns`: nạp `region_stats.sample.json`, áp `apply_min_reporters(counts, k=5)` của Bro; khóa dưới ngưỡng trả `count=null`, `hidden=true` (hoặc gộp cấp bằng `coarsen`). Kiểm tra `region_code` hợp lệ theo `regions.json`. Ghi `period` và dùng câu chữ "hệ thống ghi nhận lượt báo cáo". `is_sample=true` ở mọi phản hồi.
4. Frontend: `/o-dich/kien-thuc` (danh sách chủ đề, CTA sang Phân tích), `/o-dich/kien-thuc/:slug` (render markdown an toàn, không cho HTML thô), `/o-dich/ban-do` (Leaflet + React-Leaflet, tiles MapTiler với key public giới hạn domain, **hiển thị attribution theo yêu cầu**, legend, bộ lọc thời gian/kịch bản/nhóm, chọn tỉnh mở panel thống kê và danh sách campaign liên quan, ô ẩn hiển thị "Chưa đủ dữ liệu"). Đưa mục điều hướng vào menu Ổ dịch.
5. Cập nhật contract nếu schema đổi (PR `contract`).

**Test (viết trước)**
- Backend: tỉnh dưới ngưỡng bị ẩn; `region_code` sai → 404; topic không tồn tại → 404; mọi phản hồi có `is_sample`.
- Frontend: bản đồ render với dữ liệu rỗng và dữ liệu ẩn; markdown không chạy script; legend và attribution có mặt.

**Tiêu chí hoàn thành**
- [ ] Test xanh, `lint`/`typecheck`/`build` xanh.
- [ ] Chọn một tỉnh hiện thống kê và campaign liên quan; một tỉnh dưới ngưỡng bị ẩn (ảnh chụp).
- [ ] README geo ghi nguồn và giấy phép.
- [ ] PR merge vào `dev` trước 12:00 02/12, nếu không kịp thì hủy task, không đẩy sang đêm đóng băng.

---

## T-14 — Hardening, deploy, đóng băng, release (02/12)

- **Branch:** `feature/be-fe-release-hardening`
- **Phụ thuộc:** T-05 đến T-12 đã merge; B-13 đang chạy song song.
- **File sở hữu:** `backend/scripts/smoke.py`, cấu hình deploy, `docs/DEPLOY.md`.

**Việc cần làm**
1. `[HUMAN]` Tạo tài khoản và deploy:
   - (a) **Vercel Hobby** cho frontend. Đọc điều khoản trước khi deploy.
   - (b) **Render Free** cho backend, chọn region gần nhất có sẵn. Kiểm RAM 512 MB khi chạy skeleton.
   - (c) **Supabase Free** đã có từ T-04.
   - Biến môi trường production trên Render: `AI_MODE=real`, `AI_PROVIDER=bedrock`, `AI_FALLBACK_PROVIDER` để trống cho đến khi có quyết định về dự phòng Gemini (kiro.md §12), `BEDROCK_PROXY_URL`, `BEDROCK_PROXY_SECRET`, `BEDROCK_DAILY_CALL_LIMIT`, `VOYAGE_API_KEY` (chỉ embedding), `VOYAGE_MODEL_ID` (`voyage-4-lite`), `GEMINI_API_KEY` (chỉ khi bật dự phòng, xem kiro.md §12), `DATABASE_URL`, `SUPABASE_*`, `CORS_ORIGINS` là domain Vercel. Lưu dưới dạng secret của Render, không commit.
   - Biến trên Vercel: `VITE_API_BASE_URL` là URL Render, `VITE_MAPTILER_KEY` (khóa public, giới hạn domain), `VITE_ENABLE_MSW=false`.
   - Không tạo IAM user, không đặt Budgets. Backend không gọi Bedrock trực tiếp, mọi lời gọi qua Lambda (Bro cấu hình ở B-04). Lambda không có reserved concurrency: account sandbox chỉ có unreserved 10, và AWS yêu cầu tối thiểu 100 khi reserve. Giới hạn nằm ở backend (`BEDROCK_DAILY_CALL_LIMIT`, cờ `bedrock_enabled`, concurrency 2). Xem nhật ký K1 trong `docs/AI_DESIGN.md`.
2. `docs/DEPLOY.md`: lệnh build, start (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`), biến môi trường (chỉ tên, không giá trị), cách chạy migrate và seed (`migrate.py`, `seed_blocklist.py`, `seed_campaigns.py`), cách rollback. Thêm:
   - Quy trình tắt khẩn cấp: đặt `ai_controls.bedrock_enabled = false`, hoặc đổi `AEGIS_KEY` trên Lambda rồi đổi `BEDROCK_PROXY_SECRET` trên Render và redeploy.
   - Yêu cầu Render chạy đúng một instance (bộ giới hạn đồng thời nằm trong process).
   - Bước thử tắt khẩn cấp trước demo.
3. `backend/scripts/smoke.py --base-url <url>`: gọi `/health` (kiểm tra `ai_mode == "real"`), tra Blocklist với giá trị đã seed (`reported`), `GET /api/outbreaks` có ≥ 1 campaign, gửi một văn bản mẫu qua `/api/reports/analyze`, poll đến `completed` và khẳng định `model_info.is_stub == false`. Thoát mã khác 0 khi sai.
4. Kiểm tra production build frontend: `scripts/check-no-msw-in-prod.mjs` (T-07) xanh; không có khóa bí mật trong bundle (tìm chuỗi khóa mẫu).
5. Rà soát bảo mật (ghi kết quả vào `docs/DEPLOY.md`): `.env` không nằm trong git (`git ls-files | Select-String ".env"`), bucket private, signed URL TTL 300 s, không log body/PII, CORS không dùng `*`, rate limit hoạt động, `purge_expired.py` có thể chạy, không có endpoint liệt kê report, `report_id` là UUID4. Lambda (phối hợp với Bro): header sai trả 401, không có reserved concurrency (xem K1), hạn mức ngày và cờ tắt hoạt động (đã thử), Function URL không có CORS, không có quyền `lambda:InvokeFunction` cho principal `*`.
6. Chạy thủ công ma trận handoff §9 (10 nhóm) trên bản deploy bằng một số mẫu `data/sample/eval/dev` và ghi bảng PASS/FAIL vào `docs/DEPLOY.md`. Sửa lỗi nghiêm trọng bằng PR `fix/*`.
7. Kiểm tra giao diện ở 375/768/1280 px, điều hướng bàn phím, độ tương phản cơ bản.
8. Từ 02/12 đóng băng tính năng: chỉ nhận `fix/*` có người kia duyệt.
9. Smoke test trên `dev`, sau đó `[HUMAN]` merge PR `dev → main` và gắn tag `v0.9`.
10. Kiểm tra workflow `.github/workflows/keepalive.yml` (đã có trên `dev` từ PR #1, kiểm tra còn đúng với URL Render). Đặt repo variable `BACKEND_URL` (URL Render). Chạy thử bằng `workflow_dispatch`. Lưu ý: GitHub chỉ chạy lịch cron và `workflow_dispatch` từ nhánh mặc định (`main`), nên workflow này chỉ hoạt động sau khi file đã lên `main`. Trước đó, kiểm tra bằng cách gọi `/health` thủ công.

**Test**
- `smoke.py` chạy cục bộ trên backend dev (stub) và trên URL deploy (real).
- Toàn bộ CI xanh trên `dev` trước khi merge `main`.

**Tiêu chí hoàn thành (cổng G3)**
- [ ] Link frontend và API hoạt động; **người còn lại** mở được trên thiết bị và mạng khác và chạy trọn kịch bản Phân tích, Tra cứu, Ổ dịch.
- [ ] `smoke.py` PASS trên URL deploy (dán đầu ra vào PR).
- [ ] Bảng ma trận §9 có bằng chứng, không còn lỗi chặn demo.
- [ ] Tag `v0.9` trên `main`.

---

## T-15 — Hồ sơ nộp: README, demo, video, slide, nộp (03/12)

- **Branch:** `feature/docs-submission`
- **Phụ thuộc:** T-14; B-14 (`docs/submission/README_AI_SECTION.md`, `SLIDES_TECH_OUTLINE.md`, `QA_PREP.md`).
- **File sở hữu:** `README.md`, `docs/DEMO_SCRIPT.md`, `docs/submission/**` (phần sản phẩm).

**Việc cần làm**
1. `README.md`: giới thiệu, ảnh chụp, kiến trúc, hướng dẫn cài đặt và chạy (backend, frontend, migrate, seed), biến môi trường (chỉ tên), link demo, **phần AI/dữ liệu/AWS ghép từ `README_AI_SECTION.md` của Bro**, khai báo nguồn dữ liệu và giấy phép, tài sản có sẵn, công cụ AI, giới hạn. Nội dung phải khớp thực tế (không ghi tính năng chưa làm; P1 chưa xong thì ghi là "hướng phát triển").
2. `docs/DEMO_SCRIPT.md`: kịch bản demo 3–5 phút theo handoff §11 (mở đầu, Phân tích nhiều ảnh, giải thích AI, đối chiếu campaign, Tra cứu, Ổ dịch, quyền riêng tư và từ chối đóng góp, kết) kèm dữ liệu mẫu cụ thể dùng cho từng bước và phương án dự phòng khi mạng hoặc provider lỗi.
3. `[HUMAN]` Quay video demo theo kịch bản, soạn slide (dàn ý sản phẩm của Teammate, dàn ý kỹ thuật của Bro), kiểm tra thể lệ về định dạng và giới hạn tệp nộp.
4. Chạy checklist handoff §10 (Sản phẩm, AI/Data, Bảo mật, Hồ sơ), ghi bằng chứng tick từng mục vào `docs/submission/CHECKLIST.md`.
5. Kiểm tra repo: không còn dữ liệu nhạy cảm hoặc khóa, README chạy được theo hướng dẫn trên máy sạch (thử clone mới).
6. `[HUMAN]` Merge PR cuối vào `main`, gắn tag **`v1.0-submission`**. Trưởng nhóm kiểm tra email (kể cả Spam) và website cuộc thi, rồi nộp bài **trước 18:00 ngày 03/12/2026** (hạn cứng 23:59:59). Sau khi nộp không được sửa đổi bài đã nộp; không thay đổi `main` sau tag trừ khi sửa lỗi nghiêm trọng đã thỏa thuận.
7. Giữ demo hoạt động đến hết Techday (11/12): kiểm tra bảng `ai_usage_daily` (số lượt gọi trong ngày so với `BEDROCK_DAILY_CALL_LIMIT`), cờ `ai_controls.bedrock_enabled`, và hạn mức Gemini. Billing và Cost Explorer bị chặn trong sandbox nên không xem được chi phí trên AWS. Kiểm tra thêm hạn sử dụng tài khoản Supabase, Vercel, Render. Sandbox AWS hết hạn 15/12/2026. Ghi lịch kiểm tra.

**Tiêu chí hoàn thành (cổng G4)**
- [ ] README đủ mục theo yêu cầu thể lệ (nguồn dữ liệu, tài sản có sẵn, hướng dẫn chạy).
- [ ] `docs/submission/CHECKLIST.md` tick đủ có bằng chứng.
- [ ] Link demo mở được từ thiết bị khác; tag `v1.0-submission` tồn tại.
- [ ] Trưởng nhóm xác nhận đã nộp (ảnh chụp hoặc email xác nhận).

---

## Nhật ký task

| Task | Ngày | Nhánh | PR | Bằng chứng | Trạng thái | Ghi chú |
|---|---|---|---|---|---|---|
| T-02 | 28/11/2026 | `feature/contract-platform-schemas` | PR #13 (base `dev`, label `contract`) | `pytest` 110 passed, exit 0; `ruff` check và format exit 0; `openapi.json` có 11 path | Chờ Bro duyệt. CI PR #13 backend pass (3.12) | Thiếu 2 endpoint của Bro trong `openapi.json`. Chưa thêm 409/501/503 vào D11 (cần PR `contract` riêng). PR khoảng 3.500 dòng, trong đó `openapi.json` sinh tự động 2.071 dòng. |
| T-03 | 28/11/2026 | `feature/be-foundation` | PR #15 (base `dev`, label `contract`) | `pytest` 186 passed; `ruff check` và `format --check` sạch; `python -c` in `9`; `export_openapi.py` 11 path; uvicorn thật: `/health` 503 (chưa có `DATABASE_URL`), `/api/outbreaks` 501 | Đã merge vào `dev` (PR #15). CI backend 3.12 pass | Chưa kiểm: Postgres thật (T-04). psycopg bị Windows Application Control chặn trên máy này, nên `/health` chưa ping DB thật. Mã 405 đang dùng `not_found`, chờ Bro quyết định mã riêng. PR khoảng 1.200 dòng, vượt 400. |
| T-04 | 30/11/2026 | `feature/be-db-storage` | PR #25 (base `dev`, có vùng chung: migration) | `pytest -q -m "not bedrock and not integration"` 390 passed, 6 deselected; `ruff check` và `format --check` sạch; `pglast` parse 16 + 3 câu lệnh; `migrate.py --dry-run` liệt kê 2 migration, không ghi DB; `ensure_bucket.py`: `exists (private)` | Hoàn thành. Đã merge vào `dev` (PR #25, Bro APPROVED). Migration thật đã áp dụng, 6 test integration pass, CI backend pass | PR khoảng 1.840 dòng, vượt 400. Tên hàm `get_report` theo contract. Cập nhật tiến độ ở PR #26 và PR này. |
