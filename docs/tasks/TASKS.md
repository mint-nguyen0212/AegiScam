# Task AegiScam (gộp)

## CS311 · 22/12/2026

- [x] Xác nhận 48 dòng, freeze Dev v2 / Test v2.1, lưu SHA-256 và [cấu hình khóa trước test](../cs311/results/config.lock.json).
- [x] Calibration 15 tổ hợp trên dev, chọn K = 5 và λ = 0,02. Không kích hoạt sensitivity theo điều kiện đã đăng ký.
- [x] Retrieval 96 lượt, generation 192 đầu ra, RAGAS 509/510 điểm. Một Faithfulness thiếu sau retry. Đã xuất [bảng, hình, lỗi và chi phí](../cs311/RESULTS.md).
- [x] Tạo phiếu blind gồm 211 dòng với 19 bản lặp.
- [ ] Người duyệt chấm [phiếu local](../../eval/results/rag/cs311_final/blind.csv) theo [rubric](../cs311/EVALUATION.md), kiểm tra nhất quán rồi tổng hợp offline.
- [x] Chọn M2 local, kiểm tra API replay 32 câu, Chrome desktop/mobile và [tài liệu bàn giao](../cs311/SOLUTION_FREEZE.md).
- [x] Đã nghiệm thu và đóng băng local cs311-v1.0.0 với các giới hạn đã ghi nhận. Dừng phát triển tính năng, chuyển sang báo cáo và bảo vệ.
- [ ] Chờ blind_AI_review.csv riêng. Không gộp vào đánh giá của người chấm.
- [ ] Chờ xác nhận riêng trước khi push, merge hoặc deploy.

## Lịch sử MoMo Tech Contest

File này thay thế `BRO_TASKS.md` và `TEAMMATE_TASKS.md`. Hai file cũ giữ lại con trỏ về đây. ID `B-xx` và `T-xx` không đổi, để tham chiếu trong PR và tài liệu cũ vẫn đúng.

Trạng thái trong bảng dưới đây đối chiếu với PR đã merge trên `dev` (30/11/2026), không chỉ dựa vào tick trong file. Tick trong các mục chi tiết giữ nguyên như bản gốc. Chỉ người điều phối (không phải sub-agent) cập nhật bảng trạng thái, để tránh xung đột khi nhiều sub-agent cùng sửa.

## 0. Phạm vi MVP và Post-MVP (cập nhật 30/11/2026)

Quyết định dưới đây ghi đè các mục cũ khi có mâu thuẫn.

- **MVP:** phân tích scam (giữ nguyên pipeline), tra cứu Blocklist, Ổ dịch (danh sách, chi tiết, bản đồ cấp tỉnh/thành, kiến thức), trợ lý có grounding, đóng góp dữ liệu ẩn danh.
- **Đóng góp (MVP):** người dùng đồng ý → kiểm tra dữ liệu (PII, B-07) → ẩn danh → lưu với trạng thái `received` → thông báo đã tiếp nhận. Không cần Operator. Từ chối trả `declined`, không ghi gì.
- **`received`** nghĩa là hệ thống đã tiếp nhận. Không có nghĩa là đã xác minh hoặc công khai.
- **Đóng góp độc lập với pipeline và campaign.** MVP không tự động tạo campaign hoặc dữ liệu blocklist đã xác minh, và không cập nhật `campaigns.report_count`, `campaigns.distinct_reporters` hay `blocklist_entities.report_count`. Các trường này chỉ nạp từ seed.
- **D8 (MVP):** chỉ cấp tỉnh/thành. Người dùng tự chọn. Không GPS, không phường/xã, không tự lấy vị trí thiết bị. Thống kê khu vực chỉ hiện khi có ít nhất 5 người báo cáo độc lập (k ≥ 5).
- **Post-MVP (không triển khai trong MVP):** Operator Dashboard; hàng chờ duyệt (`pending_review`); API approve/reject (`approved`, `rejected`); quy trình kiểm duyệt thủ công campaign và đóng góp; theo dõi cảnh báo (bảng `alerts` giữ nguyên, chưa có API); phân cụm đóng góp; bộ lọc Ổ dịch theo trạng thái cho người dùng.
- **Chưa quyết định (không tự triển khai):** giữ bản ghi `contributions` sau khi report bị purge. Xem `docs/DATA_SCHEMA.md` mục 7.
- Pipeline phân tích scam, API phân tích và Blocklist không thay đổi.

## 1. Bảng trạng thái

| ID | Nhóm | Tên | Hạn | Phụ thuộc | Trạng thái | Bằng chứng | Đợt | Người làm |
|---|---|---|---|---|---|---|---|---|
| B-01 | Đã xong | AI workspace, môi trường, truy cập AWS | 26/11 | T-01 | Xong | PR #2 | — | — |
| B-02 | Đã xong | Contract AI: enum, schema, Protocol, ví dụ JSON | 26–27/11 | T-01 | Xong | PR #5, #11 | — | — |
| B-03 | Đã xong | StubPipeline và `build_pipeline` | 27/11 | B-02 | Xong (chưa tick) | PR #12, #14 | — | — |
| B-04 | Đã xong | Lớp provider: Gemini, Bedrock, router, smoke test | 27/11 | B-02 | Xong | PR #17, #18, #29 | — | — |
| B-05 | Đã xong | Nhà máy dữ liệu v1 (campaign, mẫu eval, ảnh) | 27–28/11 | B-02, B-04 | Xong | PR #22, #23, #24, #28 | — | — |
| B-06 | Đã xong | Benchmark và chốt provider/embedding | 28/11 | B-04, B-05 | Xong | PR #30 | — | — |
| B-07 | AI (sub-agent) | Quyền riêng tư: che PII, chống prompt injection | 28/11 | B-02 | Xong | PR #39 (`8615b06`) | W1 | Sub-agent |
| B-08 | AI (sub-agent) | Pipeline thật v1: vision, OCR, extraction | 29/11 | B-04, B-06, B-07 | Xong | PR #44 (`e37611d`), eval 70 mẫu dev: `eval/results/eval_20261201_dev.md` | W2 | Sub-agent |
| B-09 | AI (sub-agent) | Matching, decision rules, seed campaign | 30/11 | B-05, B-08 | Xong, còn mở | PR #49 (`11ee374`), `eval/results/eval_20261201_dev_b09.md` | W3 | Sub-agent |
| B-10 | AI (sub-agent) | Assistant có grounding + `api/assistant.py` | 01/12 | B-08, B-09, T-03 | Xong, còn mở | PR #54 (`7544aa9`), test 1270 passed | W4 | Sub-agent |
| B-11 | AI (sub-agent) | Đóng góp MVP (consent, tiếp nhận `received`, k≥5 cho thống kê khu vực) + `api/contribution.py` | 01/12 | B-02, T-03, B-07, PR contract `received` | Xong, còn mở | PR #47 (`ceb07de`) | W1 | Sub-agent |
| B-12 | AI (sub-agent) | [P1, cổng G1] Nội dung kiến thức + thống kê khu vực giả lập | 02/12 | B-05 | Xong | 6 bài: PR #65 (bản chỉnh sửa đã duyệt). Thống kê khu vực thay bằng `data/sample/outbreaks/contributions.sample.json` (PR #71, D12) | W1 | Sub-agent |
| B-13 | AI (sub-agent) | Hardening AI, eval cuối, rà bảo mật AI | 02/12 | B-08..B-11 | Chưa | — | W5 | Sub-agent |
| B-14 | AI (sub-agent) | Tài liệu nộp phần AI/Data/AWS | 02–03/12 | B-13 | Chưa | — | W6 | Sub-agent |
| T-01 | Đã xong | Repo, Git workflow, CI, khung thư mục | 26/11 | (không) | Xong (chưa tick) | repo, CI, dev | — | — |
| T-02 | Đã xong | Contract nền tảng: schema, OpenAPI, ví dụ JSON | 26–27/11 | T-01, B-02 | Xong (chưa tick) | PR #13 | — | — |
| T-03 | Đã xong | Backend nền tảng FastAPI + DI | 27/11 | T-01, T-02, B-02 | Xong | PR #15, #16 | — | — |
| T-04 | Đã xong | DB, migration, Storage, repository báo cáo | 27/11 | T-03 | Xong | PR #25, #26, #27 | — | — |
| T-05 | Backend (sub-agent) | API phân tích: upload nhiều ảnh, chạy nền, kết quả | 28/11 | T-04, B-03 | Xong | PR #40 (`d6f7372`) | W1 | Sub-agent |
| T-06 | Backend (sub-agent) | Blocklist backend: chuẩn hóa, tra cứu, `EntityLookup`, seed | 28/11 | T-04 | Xong | PR #41 (`64c6a2a`) | W1 | Sub-agent |
| T-07 | Frontend (thảo luận) | Frontend nền tảng mở rộng: design system, header, Landing, Giới thiệu, Quyền riêng tư, lỗi, MSW, API client | 27/11 | T-01, T-02 | Xong | PR #57 (`d38f190`), `docs/DESIGN.md` | W1 (thảo luận) | Agent (đã thảo luận với bạn) |
| T-08 | Frontend (thảo luận) | Frontend: Phân tích và Kết quả | 28–29/11 | T-07, T-05 (để chạy thật) | Xong | PR #59 (`a8cc646`), chạy với backend `stub` và `real` ngày 02/12 | W3 (thảo luận) | Agent (đã thảo luận với bạn) |
| T-09 | Frontend (thảo luận) | Frontend: Tra cứu Blocklist | 29/11 | T-07, T-06 | Xong | PR #58 (`fe2feb8`), chạy với backend đã seed ngày 02/12 | W2 (thảo luận) | Agent (đã thảo luận với bạn) |
| T-10 | Backend (sub-agent) | `PgCampaignRepository` và API Ổ dịch | 30/11 | T-04, B-09 | Xong, còn mở | PR #53 (squash), seed 8 campaign trên DB | W4 | Sub-agent |
| T-11 | Frontend (thảo luận) | Frontend: Ổ dịch (danh sách, chi tiết, timeline) | 30/11 | T-07, T-10 | Xong | PR #62 (`16f4873`), chạy với backend đã seed ngày 02/12 | W4 (thảo luận) | Agent (đã thảo luận với bạn) |
| T-12 | Tích hợp (FE cần thảo luận) | Assistant UI, Consent UI, store, tích hợp router của Bro | 01/12 | T-05, T-08, B-10, B-11 | Xong | PR #51 (store Postgres), PR #63 (`1ddc287`, giao diện Trợ lý và Đóng góp), chạy `AI_MODE=real` ngày 02/12. Còn mở: luồng từ chối đóng góp chưa chạy trực tiếp | W5 (thảo luận) | Agent (đã thảo luận với bạn) |
| T-13 | Tích hợp (FE cần thảo luận) | [P1, cổng G1] Kiến thức và Bản đồ (bản đồ theo chiến dịch, D12) | 02/12 | B-12, B-11 | Xong | PR #66 (contract D12), #67 (hình học 34 tỉnh), #68 (Kiến thức), #69 (ghi đóng góp), #70 (API thống kê, k ≥ 5), #71 (dữ liệu mẫu), #72 (đồng ý thống kê), #73 (bản đồ). Kiểm chứng với DB thật ngày 03/12. Nguồn GeoJSON: Free-GIS-Data (trích dẫn trong `data/sample/geo/README.md`) | W5 (P1, thảo luận) | Agent (đã thảo luận với bạn) |
| T-14 | Phát hành ([HUMAN]) | Hardening, deploy, đóng băng, release | 02/12 | T-05..T-12 | Chưa | — | W6 | Bạn [HUMAN] và sub-agent |
| T-15 | Phát hành ([HUMAN]) | Hồ sơ nộp: README, demo, video, slide, nộp | 03/12 | T-14, B-14 | Chưa | — | W7 | Bạn [HUMAN] và sub-agent |

Cập nhật 03/12/2026: T-13 đã merge (PR #66 đến #73). Kiểm tra trên `dev` (`53000ac`): backend 1446 test đạt, `ruff check` và `ruff format --check` sạch; frontend lint, typecheck, 555 test và build đạt.

Chú thích: B-03, T-01, T-02 đã merge nhưng tick trong file chưa được cập nhật. Cần tick khi có người duyệt.

## 2. Đợt chạy và phụ thuộc

Mỗi đợt chỉ chạy khi mọi task phụ thuộc của đợt đó đã merge vào `dev`. Các task trong cùng đợt không phụ thuộc nhau, nên chạy song song.

| Đợt | Task | Điều kiện | Ghi chú |
|---|---|---|---|
| W1 | B-07, B-11, B-12, T-05, T-06 | Đã đủ phụ thuộc (B-02, T-03, T-04, B-03, B-05) | Song song, 5 sub-agent. B-07 và B-11 chạm bảo mật và consent, là vùng chung. |
| W1 | T-07 | Đủ phụ thuộc | Frontend: chờ thảo luận trước khi làm. |
| W2 | B-08 | B-07 merge | Pipeline thật, cần B-04 và B-06. |
| W2 | T-09 | T-06, T-07 merge | Frontend. |
| W3 | B-09 | B-08 merge | Matching và seed. Migration là vùng chung. |
| W3 | T-08 | T-05, T-07 merge | Frontend, chạy thật cần T-05. |
| W4 | B-10 | B-08, B-09 merge | Assistant. Schema là vùng chung. |
| W4 | T-10 | B-09 merge | Repository Ổ dịch và API. |
| W4 | T-11 | T-10 merge | Frontend. |
| W5 | B-13 | B-08..B-11 merge | Hardening AI và eval cuối. |
| W5 | T-12 | T-08, B-10, B-11 merge | Phần backend (store, DI) cho sub-agent, phần UI cần thảo luận. |
| W5 | T-13 | B-11, B-12 merge | P1. Không cắt. Cần thảo luận phần bản đồ và nguồn GeoJSON. |
| W6 | B-14 | B-13 merge | Tài liệu nộp phần AI. |
| W6 | T-14 | T-05..T-12 merge | Deploy có bước [HUMAN]. |
| W7 | T-15 | T-14, B-14 merge | Hồ sơ nộp, có bước [HUMAN]. |

Đường găng: B-07 → B-08 → B-09 → B-10 → T-12 → T-14 → T-15. Đường song song: B-08 → B-13 → B-14.

## 3. Phân công sub-agent

Mỗi sub-agent nhận một task, một `git worktree` từ `dev` mới nhất, và một nhánh theo quy tắc `feature/<vùng>-<việc>` (kiro.md §11). Sub-agent không sửa `docs/tasks/TASKS.md`, không sửa file của task khác, và không đọc `backend/.env` hay các file chứa khóa. Sub-agent không hỏi lại được, nên mọi quyết định cần thiết phải có trong prompt.

| Task | Nhánh gợi ý | Vùng chung chạm tới | Đầu ra |
|---|---|---|---|
| B-07 | feature/ai-privacy | Có (bảo mật, PII) | PR, test, báo cáo bằng chứng |
| B-11 | feature/ai-contribution | Có (consent, schemas, PII) | PR, test k≥5 |
| B-12 | feature/ai-knowledge | Không (dữ liệu và nội dung) | PR nội dung, validator |
| T-05 | feature/be-analyze-api | Có (schemas/reports.py) | PR API phân tích |
| T-06 | feature/be-blocklist-lookup | Có nếu đổi schemas/blocklist.py | PR API Blocklist |
| B-08 | feature/ai-pipeline-real | Không | PR (sau B-07) |
| B-09 | feature/ai-matching | Có (migration) | PR (sau B-08) |
| B-10 | feature/ai-assistant | Có (schemas/assistant.py) | PR (sau B-09) |
| T-10 | feature/be-campaigns-outbreaks | Có (schemas/outbreaks.py) | PR (sau B-09) |
| B-13 | feature/ai-hardening | Không | PR (sau B-08..B-11) |
| B-14 | docs/submission-ai | Không | PR (sau B-13) |
| T-14 | feature/be-fe-release-hardening | Có (cấu hình deploy) | PR và [HUMAN] deploy |
| T-15 | feature/docs-submission | Không | PR và [HUMAN] nộp |

Vùng chung (`kiro.md` §10) gồm schemas, migration, contract và bảo mật. Hầu hết PR của sub-agent chạm vùng này. Quy tắc CODEOWNERS yêu cầu người khác duyệt, nên cần quyết định về ruleset trước khi chạy W1. Đề xuất: giữ CI bắt buộc, bỏ yêu cầu Code Owners, và dùng sub-agent `semantic_reviewer` làm bước review trước khi merge.

Nội dung prompt cho mỗi sub-agent gồm:
- Toàn bộ section của task (mục 5 đến 8 bên dưới) và `kiro.md`.
- Đường dẫn các artifact đã merge mà task phụ thuộc vào.
- Lệnh chuẩn: `pytest -q -m "not bedrock and not integration"`, `ruff check .`, `ruff format --check .` (cwd `backend`).
- Điều kiện dừng: có PR, CI xanh, và báo cáo bằng chứng. Không tick task.

## 4. Frontend: cần thảo luận trước khi làm

Các task T-07, T-08, T-09, T-11 và phần giao diện của T-12, T-13 chưa được giao cho sub-agent. Cần chốt các điểm sau:

1. Stack frontend: React 18, TypeScript strict, Vite, Tailwind, shadcn/ui, TanStack Query, React-Leaflet, Recharts. Đây có phải stack cuối cùng không?
2. Phạm vi giao diện cho demo: các màn hình và trạng thái nào là bắt buộc, màn hình nào có thể đơn giản hóa mà không cắt tính năng.
3. Bản đồ (T-13, P1): nguồn GeoJSON và MapTiler key có giới hạn domain. Ai lấy khóa và chọn bộ ranh giới?
4. Cách kiểm thử: MSW trong dev, Vitest và RTL, hay chạy thẳng với backend stub.
5. Ai duyệt giao diện trước khi merge và ai chụp ảnh bằng chứng cho từng tiêu chí.

## 5. Chi tiết: AI (B-xx)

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
- **Cập nhật MVP (30/11/2026):** `ContributionStatus` thêm `received` (PR contract `feature/contract-contribution-received`). Ví dụ `contribute_response_pending_review.json` đổi thành `contribute_response_received.json`. Test enum cập nhật. Không xóa giá trị nào.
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
- **Ghi chú hoàn thành (30/11/2026):** `normalize_phone` và `normalize_account` của B-07 cần được đối chiếu với chuẩn hóa của T-06 (`services/normalizers.py`), để entity `suspect` không bị che nhầm. Giới hạn regex: CCCD có dấu cách không được che, số 9 chữ số liền bị coi là CMND, email không có trong `EntityType` nên không được giữ. `guard_v1.md` chưa có loader, B-08 cần đọc file này.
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
- [x] Test xanh. Ít nhất 30 ca trong bảng test PII. *Bằng chứng: 237 ca thu thập, pytest xanh trên nhánh trước merge (693 passed).*
- [ ] Chạy `mask_text` trên toàn bộ bộ `dev` (script nhỏ) không để lại chuỗi khớp regex PII (trừ entity được giữ). *Chưa xác nhận: test corpus chạy trên `dev.jsonl` và `test.jsonl`, nhưng chưa có script báo cáo số chuỗi PII còn lại.*
- [x] PR merge vào `dev`. *PR #39 đã merge (`8615b06`).*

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
- [x] Test xanh, `ruff check .` sạch. (01/12/2026: `pytest -q -m "not bedrock and not integration"` 1033 passed, 3 skipped; ruff check và format sạch)
- [x] `run_eval.py --split dev` chạy thật, JSON hợp lệ ≥ 95%. Kết quả lưu ở `eval/results/`. (01/12/2026: JSON lượt đầu 70/70 = 100%; `eval/results/eval_20261201_dev.md`)
- [ ] Nếu T-05 đã merge: gửi text + 2–3 ảnh mẫu qua UI hoặc `curl` thì nhận kết quả thật (không có `is_stub`). Đính kèm bằng chứng vào PR. (Chưa đạt đủ: đã kiểm qua API với store giả và OpenRouter thật, chưa qua UI và Supabase thật. Xem `docs/AI_DESIGN.md` mục 4.)
- [x] PR merge vào `dev`. (PR #44, squash merge `e37611d`, 01/12/2026)
- [ ] **Cổng G1** (cuối 29/11): ghi kết quả đạt/trượt vào `docs/AI_DESIGN.md` và báo Bro. (Đã ghi trạng thái "đạt một phần" ở `docs/AI_DESIGN.md` mục 4. Chờ người dùng quyết định đạt/trượt.)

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
- [x] Test xanh. Bảng ngưỡng sau calibrate được ghi trong `docs/AI_DESIGN.md` mục 4. (1075 passed, 3 skipped trước merge B-11; ruff sạch)
- [x] `run_eval.py --split dev` báo độ chính xác `analysis_status` theo từng nhóm; ghi vào `eval/results/`. (`eval/results/eval_20261201_dev_b09.md`)
- [ ] `backend/sql/seeds/campaigns_seed.json` và migration có trên `dev` (đã có, PR #49), Teammate đã review. Chưa chạy migration trên Postgres thật, chưa kiểm pgvector. Không còn Teammate để review.
- [ ] Nếu T-10 đã merge: nhập nội dung khớp campaign mẫu qua UI nhận `known_campaign` kèm căn cứ. (T-10 chưa merge.)
- [x] PR merge vào `dev`. (PR #49, squash `11ee374`)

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
- [x] Test xanh, `ruff check .` sạch. (1270 passed, 3 skipped; ruff sạch)
- [x] Router export biến `router`; `GET /openapi.json` của app (chạy bằng `TestClient`) có `/api/assistant/chat`.
- [ ] Nếu T-12 đã merge (store thật): hỏi Assistant về một report thật qua UI hoặc `curl`, nhận trả lời có trích dẫn. (Đã kiểm với campaign mẫu qua API, OpenRouter thật và DB thật: HTTP 200, `is_grounded=true`, 5–6 trích dẫn. Chưa kiểm với report thật và chưa qua UI.)
- [x] PR merge vào `dev`. (PR #54)

**Bàn giao:** router Assistant cho T-12 (không cần đăng ký thủ công).

---

## B-11 — Đóng góp, consent, ngưỡng k≥5 + `api/contribution.py` (01/12)

- **Branch:** `feature/ai-contribution`
- **Phụ thuộc:** B-02, B-07, T-03 (khung `deps.py`), PR contract `received` đã merge. `region_code` cần `data/sample/geo/regions.json` (T-13 bước 1, `[HUMAN]`). `ContributionStore` bản thật do T-12 cài; trước đó dùng bản trong bộ nhớ để test.
- **File sở hữu:** `backend/app/ai/privacy/{contribution,thresholds}.py`, `backend/app/api/contribution.py`, `backend/tests/ai/test_contribution_*.py`.

**Việc cần làm**
1. `privacy/contribution.py`: `build_contribution(report, request) -> ContributionRecord`: chỉ giữ tóm tắt đã che (`mask_for_contribution`), `scenario_family`, entity `suspect` đã chuẩn hóa, `region_code` và `audience_group` (nếu có). Không có GPS, địa chỉ, tên trường, phường/xã. `consent=false` → không tạo bản ghi cộng đồng. Không ghi vào `campaigns` hoặc `blocklist_entities`, không cập nhật `report_count` hay `distinct_reporters`.
2. `privacy/thresholds.py`: `apply_min_reporters(counts: dict[Key,int], k: int = 5) -> dict[Key,int|None]`: khóa dưới ngưỡng trả `None` (ẩn); gợi ý hàm `coarsen(key)` để gộp cấp (bỏ `audience_group`, rồi bỏ `region_code`).
3. `api/contribution.py`: `POST /api/reports/{report_id}/contribute`. Báo cáo phải `completed`. Từ chối đóng góp trả `status=declined` và **không** ghi gì vào dữ liệu cộng đồng. Đồng ý: ghi `received` (không công khai, không dùng cho thống kê, không tạo campaign). Chỉ chấp nhận một lần cho mỗi report (lần hai trả 409).
4. `region_code` là mã tỉnh/thành theo D8, tùy chọn. Kiểm tra thuộc `data/sample/geo/regions.json`. Nếu file chưa có, chỉ kiểm tra độ dài và ký tự, và ghi rõ việc kiểm tra danh sách còn thiếu.

**Test (viết trước)**
- Từ chối: vẫn lấy được kết quả phân tích cá nhân, không có bản ghi đóng góp.
- Đồng ý: bản ghi `received`, không chứa PII (kiểm tra bằng regex ở B-07). Đồng ý không làm thay đổi `campaigns`, `blocklist_entities`, `report_count`, `distinct_reporters`.
- `apply_min_reporters`: dưới 5 trả `None`, đúng 5 trả số, nhiều khóa; `coarsen` đúng thứ tự.
- Gọi hai lần → 409. Report chưa `completed` → 409.

**Tiêu chí hoàn thành**
- [x] Test xanh, `ruff check .` sạch. (1116 passed, 3 skipped; ruff và format sạch)
- [x] Router export biến `router`; `GET /openapi.json` của app (`TestClient`) có `/api/reports/{report_id}/contribute`.
- [ ] Nếu T-12 đã merge (store thật): đồng ý và từ chối đóng góp qua UI hoặc `curl`, đúng hành vi. (T-12 chưa merge.)
- [x] PR merge vào `dev`. (PR #47, squash `ceb07de`). Vùng bảo mật: không có Code Owner khác, bạn đã tự quyết định.
- [ ] **Cổng G2** (cuối 01/12): ghi tình trạng P0 vào `docs/AI_DESIGN.md` và báo Bro.

**Bàn giao:** `apply_min_reporters` cho T-13, router đóng góp cho T-12.

---

## B-12 — [P1, chỉ khi qua cổng G1] Nội dung kiến thức + thống kê khu vực giả lập (02/12)

- **Branch:** `feature/ai-knowledge-content`
- **Phụ thuộc:** B-05, B-11 (`apply_min_reporters`). Bỏ qua nếu G1 trượt.
- **Trạng thái (30/11/2026):** PR #38 mở, chờ `[HUMAN]` duyệt 6 bài kiến thức. Phần thống kê bị chặn, xem tiêu chí.
- **File sở hữu:** `data/sample/knowledge/**`, `data/sample/outbreaks/**`, `eval/gen/generate_region_stats.py`.

**Việc cần làm**
1. `data/sample/knowledge/<slug>.md` cho 6 chủ đề: `tuyen-dung-gia`, `mao-danh-ngan-hang-co-quan`, `dau-tu`, `vay-ung-tien`, `phi-truoc`, `phishing`. Frontmatter: `slug`, `title`, `scenario_family`, `summary`, `is_sample: true` (nội dung giáo dục, không phải thống kê). Thân bài: dấu hiệu, ví dụ giả lập, checklist, cách xác minh, cách xử lý nếu đã bị lừa, liên kết nội bộ tới Phân tích. Không chép nguyên văn nguồn.
2. `eval/gen/generate_region_stats.py` sinh `data/sample/outbreaks/region_stats.sample.json`: số lượt báo cáo theo `region_code` × tháng × `scenario_family` × `audience_group`, phân bố hợp lý, một số ô cố ý dưới 5 để kiểm thử ẩn dữ liệu, `is_sample=true`, ghi rõ khoảng thời gian. `region_code` dùng danh sách mã mà T-13 chốt (đọc `data/sample/geo/regions.json` nếu đã có; nếu chưa, tạo script nhận file mã làm tham số và báo Teammate).
3. `README` ngắn trong `data/sample/outbreaks/` giải thích dữ liệu là giả lập.

**Test (viết trước)**
- Kiểm tra frontmatter của từng bài; mọi `scenario_family` hợp lệ.
- Kiểm tra `region_stats` đúng schema, có ô < 5, mọi dòng `is_sample=true`.

**Tiêu chí hoàn thành**
- [x] 6 bài kiến thức, test xanh. (PR #65, bản chỉnh sửa đã được bạn duyệt)
- [x] File thống kê tồn tại, có cả ô dưới ngưỡng. (Theo D12 thay `region_stats.sample.json` bằng `data/sample/outbreaks/contributions.sample.json`, 1056 dòng; có ô ẩn mỗi người 2–5 lượt. Bộ sinh `eval/gen/generate_contributions_sample.py`, PR #71)
- [x] PR merge vào `dev`. (PR #65 và #71)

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
7. Kiểm thử MVP đóng góp: đồng ý tạo `received`; từ chối không ghi gì; đóng góp không ghi vào `campaigns`, `blocklist_entities`, không đổi `report_count` hay `distinct_reporters`; đóng góp không đổi kết quả phân tích.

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
- **Cập nhật MVP (30/11/2026):** mô tả đúng phạm vi MVP và Post-MVP (mục 0 của file này), không quảng bá Operator Dashboard hay hàng chờ duyệt là đã có.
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

## 6. Chi tiết: Backend (T-xx, sub-agent)

## T-05 — API phân tích: upload nhiều ảnh, chạy nền, kết quả (28/11)

- **Branch:** `feature/be-analyze-api`
- **Phụ thuộc:** T-04; B-03 (`build_pipeline`, `StubPipeline`). Kiểm tra: `backend/app/ai/pipeline.py` có `build_pipeline` trên `dev`.
- **Ghi chú hoàn thành (30/11/2026):** văn bản chưa được che và chưa lưu vào DB. Cần nối `mask_text` của B-07 vào luồng lưu evidence. Cổng hạn mức chỉ áp dụng khi `AI_MODE=real`. Mode `real` chưa có pipeline (B-08). Rate limit ở bộ nhớ, đúng với một instance. Report có thể kẹt ở `processing` nếu tiến trình khởi động lại, chưa có bộ quét. PR #40 khoảng 1.835 dòng, vượt ngưỡng 400.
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
- [x] Test xanh, `ruff` sạch. *758 passed, 2 skipped sau khi merge `dev`.*
- [ ] Với `AI_MODE=stub`: gửi text có `#known` qua `curl` hoặc UI, poll `GET`, nhận `completed` với `model_info.is_stub=true`. *Chưa kiểm chứng: cần ứng dụng chạy với Supabase thật.*
- [ ] Ảnh trong bucket private, URL công khai không truy cập được. *Chưa kiểm chứng: cần bucket Supabase thật.*
- [x] PR merge vào `dev`. *PR #40 đã merge (`d6f7372`).*

**Bàn giao:** API phân tích cho T-08, B-08 (kiểm thử e2e).

---

## T-06 — Blocklist backend: chuẩn hóa, tra cứu, `EntityLookup`, seed (28/11)

- **Branch:** `feature/be-blocklist-lookup`
- **Phụ thuộc:** T-04. Seed đầy đủ cần `data/sample/campaigns/blocklist_entities.sample.json` của B-05; nếu chưa có thì dùng `data/sample/blocklist/min_seed.json` do chính task này tạo.
- **Ghi chú hoàn thành (30/11/2026):** cần đối chiếu normalizer với B-07 (xem B-07). Seed và tra cứu thật cần DB Supabase, chạy integration chưa thực hiện.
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
- [x] Test xanh, `ruff` sạch (≥ 40 ca trong bảng test). *184 ca thu thập, ruff sạch.*
- [ ] Sau seed: tra một giá trị `reported`, một `pending_verification`, một chưa có → đủ 3 trạng thái (dán bằng chứng `curl`). *Chưa kiểm chứng: cần DB Supabase thật để seed và gọi `curl`.*
- [x] PR merge vào `dev`. *PR #41 đã merge (`64c6a2a`).*

**Bàn giao:** `EntityLookup` cho B-08; API Blocklist cho T-09.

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
- [x] Test unit xanh; test integration chạy tay xanh. (1270 passed; `tests/db` integration 9 passed trên DB thật)
- [x] Sau seed, `GET /api/outbreaks` trả ≥ 8 campaign `is_sample=true`. (Kiểm trên DB thật: 8 campaign, cửa sổ mặc định 30d. Ngày mẫu được dịch 26 ngày, xem AI_DESIGN mục 9.)
- [x] Nếu pipeline thật đã nối: nhập nội dung khớp campaign mẫu qua API và nhận `known_campaign` (phối hợp B-09). (Đã kiểm end-to-end trên DB thật với nội dung mẫu `known-001`: `known_campaign`, `cv-don-hang-nhanh`, similarity 0,82. Nối bằng PR #55.)
- [x] PR merge vào `dev`. (PR #53)

**Bàn giao:** `PgCampaignRepository` cho B-09; API Ổ dịch cho T-11.

---

## 7. Chi tiết: Frontend và tích hợp (T-xx, thảo luận)

## T-07 — Frontend nền tảng, MSW, API client (27/11)

- **Branch:** `feature/fe-foundation`
- **Phụ thuộc:** T-01, T-02 (cần `docs/contracts/openapi.json` và ví dụ JSON; kiểm tra file tồn tại trên `dev`).
- **File sở hữu:** `frontend/**`, `docs/DESIGN.md`.
- **Mở rộng (02/12/2026, đã thống nhất với người dùng):** thêm design system theo `docs/DESIGN.md` (Montserrat, bảng màu thương hiệu, màu rủi ro, dark mode), Public Header và Application Header, Landing có hero, trang Giới thiệu, trang Quyền riêng tư và dữ liệu, mẫu trang lỗi dùng chung, trang Tổng quan. Kiến thức là mục cấp một nên route là `/kien-thuc`, không phải `/o-dich/kien-thuc`.
- **Lệch so với mục 1 (có chủ đích):** chưa cài shadcn/ui, Recharts, Leaflet. Nền chưa dùng đến. Các thành phần UI tự viết theo cùng cách shadcn/ui (Tailwind, `clsx`, `tailwind-merge`). Recharts và Leaflet cài khi làm T-11, T-13. Phiên bản chọn để chạy được trên Node 20 của CI: React 18, React Router 7, Vite 7, Vitest 4, MSW 2.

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
- [x] `npm run lint`, `typecheck`, `test -- --run`, `build` xanh (cwd `frontend`). (02/12/2026: lint và typecheck sạch, 60 test pass, build kèm kiểm tra không có MSW: OK)
- [x] `npm run gen:api` sinh `src/types/api.ts` không lỗi. (13 path từ `docs/contracts/openapi.json`)
- [x] Với `VITE_ENABLE_MSW=true`, `npm run dev` hiển thị trang chủ và 3 khu vực. Người dùng đã xác nhận nội dung (02/12/2026). Agent đã chụp qua Playwright ở 390px, 768px, 1440px; ảnh ở `.playwright-mcp/aegis/`, không commit.
- [x] PR merge vào `dev`. (PR #57, squash `d38f190`, 02/12/2026)

**Bàn giao:** khung FE cho T-08, T-09, T-11, T-12, T-13. Hook API trong `frontend/src/services/queries.ts`, thành phần dùng chung theo `docs/DESIGN.md` §6.

---

## T-08 — Frontend: Phân tích và Kết quả (28–29/11)

- **Branch:** `feature/fe-analysis-ui`
- **Phụ thuộc:** T-07. Để chạy thật cần T-05 (kiểm tra: `POST /api/reports/analyze` có trên `dev`); trước đó dùng MSW.
- **Bổ sung (02/12/2026, người dùng yêu cầu):** cảnh báo trước khi rời trang khi đang tải ảnh lên hoặc đang chờ kết quả phân tích, gồm cả bấm logo (luôn về Landing), mục điều hướng và đóng tab. T-07 chưa làm phần này.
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
- [x] `lint`, `typecheck`, `test -- --run`, `build` xanh.
- [x] Với backend `AI_MODE=stub` (T-05): gửi text + 3 ảnh, thấy kết quả với `StubBanner`. (02/12/2026: chạy qua giao diện với backend local và DB Supabase, 3 ảnh tải được từ signed URL. Ảnh chụp lưu cục bộ ở `.playwright-mcp/verify/`, không commit.)
- [x] Cuối 29/11 (cổng G1) nếu B-08 đã merge: gửi nội dung thật và thấy kết quả thật (không có `StubBanner`). (02/12/2026, `AI_MODE=real`: mẫu dev `multi-003` với 3 ảnh trả `known_campaign`, 3 đoạn tô sáng, 2 entity `reported`. Mẫu test `variant-009`, `blrep-010`, `blmiss-010` chạy đúng trên giao diện. Đúng 3 mẫu, chưa phải số liệu độ chính xác; số liệu cả tập thuộc B-13.)
- [x] PR merge vào `dev`. (PR #59, squash `a8cc646`, 02/12/2026)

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
- [x] `lint`, `typecheck`, `test`, `build` xanh.
- [x] Với backend T-06 đã seed: tra được cả 3 trạng thái (ảnh chụp vào PR). (02/12/2026: `reported`, `pending_verification`, `no_report_found` và lỗi định dạng đã thử qua giao diện với backend local và DB đã seed. Ảnh chụp lưu cục bộ, không commit.)
- [x] PR merge vào `dev`. (PR #58, squash `fe2feb8`, 02/12/2026)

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
- [x] `lint`, `typecheck`, `test`, `build` xanh.
- [x] Với backend T-10 đã seed: mở danh sách và chi tiết campaign (ảnh chụp vào PR). (02/12/2026: backend local và DB đã seed 8 campaign, danh sách 8 thẻ, lọc 7d còn 3, chi tiết `ho-tro-hoan-tien-gia` có timeline 3 mốc và 3 thực thể, id lạ hiện "Không tìm thấy". Ảnh chụp lưu cục bộ ở `.playwright-mcp/verify/`, không commit.)
- [x] PR merge vào `dev`. (PR #62, squash `16f4873`, 02/12/2026)

---

## T-12 — Assistant UI, Consent UI, store, tích hợp router của Bro (01/12)

- **Branch:** `feature/be-fe-assistant-consent` (có thể tách hai PR `be` và `fe`)
- **Phụ thuộc:** T-05, T-08; B-10 và B-11 đã merge (kiểm tra: `backend/app/api/assistant.py` và `contribution.py` có trên `dev`).
- **File sở hữu:** `backend/app/repositories/{chat,contributions}.py`, `backend/app/core/deps.py` (nối getter), `frontend/src/components/{assistant,contribute}/**`, chỉnh `frontend/src/pages/AnalysisResult*`.

**Việc cần làm (backend)**
1. `repositories/chat.py`: `PgChatStore` cài `ChatStore` (tạo `chat_sessions` khi cần, lưu `chat_messages`, `load_history` giới hạn). `repositories/contributions.py`: `PgContributionStore` cài `ContributionStore`. MVP chỉ cần `save_contribution`; `count_distinct_reporters` không được gọi trong MVP. Mỗi report chỉ một bản ghi, ràng buộc unique. Vi phạm → đóng góp đã tồn tại (409).
2. Nối `get_chat_store`, `get_contribution_store` trong `deps.py`. Xác nhận `main.py` đã tự include router của Bro nhờ `_include_optional_routers` (T-03); kiểm tra `GET /openapi.json` có `/api/assistant/chat` và `/api/reports/{report_id}/contribute`.
3. Chạy lại `export_openapi.py` và `npm run gen:api`.

**Việc cần làm (frontend)**
4. Trên trang kết quả (`completed`): nút "Hỏi trợ lý" mở khung chat (lịch sử trong phiên, loading, lỗi, trả lời kèm trích dẫn `citations` bấm vào được để cuộn tới đoạn bằng chứng, hiển thị cảnh báo khi `is_grounded=false`).
5. Khối "Đóng góp ẩn danh" (không bắt buộc): giải thích rõ dữ liệu nào được dùng, rằng từ chối **không** ảnh hưởng kết quả; hai lựa chọn "Đồng ý đóng góp" và "Không, cảm ơn"; chọn tỉnh/thành (tùy chọn, không hỏi GPS hay vị trí hiện tại) và nhóm đối tượng (tùy chọn). Hiển thị kết quả `received` ("Đã tiếp nhận đóng góp. Dữ liệu chưa được xác minh và chưa dùng cho thống kê công khai") hoặc `declined`; xử lý 409 `already_contributed`.
6. Chỉ hiển thị hai khối này khi `status=completed` và kết quả không phải stub.

**Test (viết trước)**
- Backend: `PgChatStore` lưu và đọc thứ tự đúng; đóng góp lần hai bị từ chối; đồng ý tạo `received` và không ghi vào campaign hay blocklist.
- Frontend (MSW): gửi tin nhắn và nhận trả lời có trích dẫn; `is_grounded=false` hiển thị cảnh báo; luồng đồng ý/từ chối; 409; ẩn khi stub.
- Tích hợp (chạy tay, `integration`): gọi thật qua `curl` đến hai endpoint của Bro.

**Tiêu chí hoàn thành**
- [x] Test backend và frontend xanh. *Chỉ phần frontend (nhánh `feature/fe-assistant-ui`): `lint`, `typecheck`, `test` (283 test, 21 file) và `build` đều xanh, kiểm tra trực quan bằng MSW. Test backend đã xanh ở PR backend riêng; chưa kiểm chứng với backend thật.*
- [x] Hỏi Assistant về một report thật và nhận trả lời có trích dẫn (ảnh chụp/`curl`). (02/12/2026, `AI_MODE=real`: hỏi hai câu qua giao diện với báo cáo mẫu `blrep-010`, trả lời có căn cứ, không còn nhãn `[E..]`, trích dẫn bấm được. Ảnh chụp lưu cục bộ ở `.playwright-mcp/verify/`, không commit.)
- [x] Từ chối đóng góp vẫn xem được kết quả; đồng ý tạo bản ghi `received`, chưa xuất hiện trong `GET /api/outbreaks`. (02/12/2026 với `AI_MODE=real`: đồng ý tạo bản ghi `received`, `GET /api/outbreaks` vẫn 8 campaign. Luồng từ chối được kiểm bằng test frontend và backend, chưa chạy tay trên bản thật.)
- [x] PR merge vào `dev`. (PR #51 phần backend, PR #63 squash `1ddc287` phần giao diện, 02/12/2026)
- [x] **Cổng G2** (cuối 01/12): P0 xong (B-10 PR #54, B-11 PR #47, T-12 PR #51 và #63). Sau đó bạn quyết định làm tiếp T-13 (03/12).

---

## T-13 — [P1, chỉ khi qua cổng G1] Kiến thức và Bản đồ (02/12 sáng)

- **Branch:** `feature/be-fe-knowledge-map`
- **Phụ thuộc:** B-12 và B-11 đã merge (kiểm tra: `data/sample/knowledge/*.md`, `data/sample/outbreaks/region_stats.sample.json`, `backend/app/ai/privacy/thresholds.py`). Bỏ qua toàn bộ task nếu G1 trượt.
- **Cập nhật MVP (30/11/2026):** D8 đã chốt (`kiro.md` §7): chỉ cấp tỉnh/thành, không GPS. Bước 1 vẫn là `[HUMAN]` chọn GeoJSON, vì file `regions.json` là đầu vào của B-11. Không mở rộng phạm vi T-13.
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

**Thực hiện thực tế (D12, chốt 02/12/2026; ghi đè các bước 1 đến 4 ở trên khi mâu thuẫn)**
- Bản đồ trả lời "chiến dịch này tập trung ở tỉnh/thành nào" cho MỘT chiến dịch: `GET /api/outbreaks/map?campaign_id=&period=` và `GET /api/outbreaks/regions/{code}?campaign_id=&period=`. Không còn bộ lọc `scenario`/`group`; `GET /regions/{code}/campaigns` giữ 501 (ngoài phạm vi).
- Số liệu: người báo cáo khác nhau (ước tính theo thiết bị) qua `reporter_hash` (SHA-256 của mã ngẫu nhiên trên trình duyệt), chỉ tính đóng góp có `stats_consent` và khớp một chiến dịch đã biết. Ngưỡng k ≥ 5 áp ở backend. Nguồn `OUTBREAK_STATS_SOURCE=sample|live`, không trộn. Chi tiết ở `kiro.md` D12.
- Hình học: `data/sample/geo/vn-provinces.geo.json` (34 tỉnh/thành, 240 KB, có Hoàng Sa và Trường Sa), dựng bằng `eval/gen/build_vn_provinces_geojson.py` từ `Provinces.geojson` (không commit). Bản đồ vẽ bằng SVG + `d3-geo`, không dùng Leaflet/MapTiler (không cần khóa bản đồ).
- Kiến thức: `/kien-thuc` và `/kien-thuc/:slug` (đường dẫn khác bản kế hoạch ban đầu), API đọc `data/sample/knowledge`.
- Mã tỉnh/thành theo QĐ 19/2025/QĐ-TTg (`01`..`34`; TP. Hồ Chí Minh là `29`, đã sửa từ `79`).

**Tiêu chí hoàn thành**
- [x] Test xanh, `lint`/`typecheck`/`build` xanh. (Trên `dev` `53000ac` ngày 03/12/2026: backend 1446 passed, 2 skipped; ruff sạch; frontend 555 test, lint, typecheck, build đạt)
- [x] Chọn một tỉnh hiện thống kê và campaign liên quan; một tỉnh dưới ngưỡng bị ẩn (ảnh chụp). (03/12/2026, backend thật với DB đã seed: Bắc Ninh hiện 28 người báo cáo ở kỳ 30 ngày; Hà Nội bị ẩn, thẻ chỉ có "Chưa đủ dữ liệu để công bố số lượng". Ảnh lưu cục bộ ở `.playwright-mcp/e2e-map-*.png`, không commit. Danh sách campaign theo tỉnh không làm, xem trên.)
- [x] README geo ghi nguồn và giấy phép. (`data/sample/geo/README.md`: nguồn là kho `nguyenduy1133/Free-GIS-Data` do bạn xác nhận 03/12/2026; điều khoản là "miễn phí cho mục đích sử dụng công cộng, đề nghị trích dẫn", không có file giấy phép chính thức; kèm trích dẫn và miễn trừ "as is". README chính và hồ sơ nộp phải giữ trích dẫn này.)
- [x] PR merge vào `dev`. (PR #66 đến #73, 03/12/2026. Trễ mốc 12:00 02/12 do bạn quyết định tiếp tục làm T-13.)

---

## 8. Chi tiết: Nền tảng đã xong và phát hành (T-xx)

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
- **Cập nhật MVP (30/11/2026):** ví dụ đóng góp đổi thành `received`. `docs/API_CONTRACT.md` không liệt kê giá trị enum nên không đổi. `openapi.json` không chứa schema đóng góp, không cần tái sinh cho thay đổi này.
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
- **Cập nhật MVP (30/11/2026):** thêm migration `202611302345_contributions_received.sql` để mở rộng CHECK `contributions.status`. Không sửa migration `init`. Vấn đề giữ bản ghi đóng góp sau purge chưa quyết, xem `docs/DATA_SCHEMA.md` mục 7.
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

## T-14 — Hardening, deploy, đóng băng, release (02/12)

- **Branch:** `feature/be-fe-release-hardening`
- **Phụ thuộc:** T-05 đến T-12 đã merge; B-13 đang chạy song song.
- **Cập nhật MVP (30/11/2026):** trước deploy, chạy `migrate.py --dry-run` rồi áp migration `202611302345_contributions_received.sql` trên Supabase (`[HUMAN]`). Bản deploy không có Operator. Smoke test không kiểm tra hàng chờ duyệt.
- **Cập nhật 03/12/2026:** các bước 1 đến 3 và 10 viết lại theo thực tế trong docs/DEPLOY.md (nguồn sự thật cho deploy). Khác kế hoạch ban đầu: provider là OpenRouter (AI_PROVIDER=openrouter, AI_FALLBACK_PROVIDER=openrouter), không dùng Bedrock/Lambda; không cần VITE_MAPTILER_KEY (bản đồ SVG); Render build từ gốc repo vì backend đọc data/sample/; thêm OUTBREAK_STATS_SOURCE=sample, REPORTER_HASH_PEPPER. Đã có ender.yaml, rontend/vercel.json, ackend/scripts/smoke.py (kèm test), docs/DEPLOY.md. Smoke chạy với backend cục bộ cấu hình giống deploy: 17 PASS, 0 FAIL. Các tiêu chí cổng G3 bên dưới chưa tick vì cần deploy thật ([HUMAN]).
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
- [ ] Link frontend và API hoạt động; **người còn lại** mở được trên thiết bị và mạng khác và chạy trọn kịch bản Phân tích, Tra cứu, Ổ dịch. (Link hoạt động và smoke đạt từ máy phát triển; chưa mở từ thiết bị và mạng khác `[HUMAN]`)
- [x] `smoke.py` PASS trên URL deploy (dán đầu ra vào PR). (03/12/2026 12:33 giờ Việt Nam, `https://aegiscam-api.onrender.com` và `https://aegiscam.vercel.app`: 17 PASS, 0 FAIL, 0 WARN; tóm tắt ở `docs/DEPLOY.md` mục 5)
- [x] Bảng ma trận §9 có bằng chứng, không còn lỗi chặn demo. (03/12/2026 13:27: 9 PASS, 1 khác kỳ vọng do nhánh variant tắt theo cấu hình, 0 FAIL; `docs/deploy_matrix_result.md`, `backend/scripts/deploy_matrix.py`. Chưa chụp ảnh giao diện)
- [ ] Tag `v0.9` trên `main`. (`[HUMAN]`: `main` đã có `dev` từ PR #78; còn chờ bạn gắn tag)

---

## T-15 — Hồ sơ nộp: README, demo, video, slide, nộp (03/12)

- **Branch:** `feature/docs-submission`
- **Phụ thuộc:** T-14; B-14 (`docs/submission/README_AI_SECTION.md`, `SLIDES_TECH_OUTLINE.md`, `QA_PREP.md`).
- **Cập nhật MVP (30/11/2026):** README và `DEMO_SCRIPT.md` ghi rõ phạm vi MVP và Post-MVP. Không có Operator Dashboard, hàng chờ, duyệt thủ công. Không mô tả đóng góp là dữ liệu đã xác minh.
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
