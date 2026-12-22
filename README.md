# AegiScam

AegiScam giúp người dùng kiểm tra tin nhắn và ảnh chụp đáng ngờ, tra cứu thực thể, đối chiếu với chiến dịch đã ghi nhận và tìm hướng xử lý. AI hỗ trợ người dùng đánh giá rủi ro. Người dùng vẫn cần xác minh qua kênh độc lập.

Dự án khởi đầu tại **MoMo Tech Contest 2026**. Đồ án **CS311 – Kỹ thuật lập trình Trí tuệ nhân tạo** tại Trường Đại học Công nghệ Thông tin, ĐHQG-HCM (UIT) mở rộng Trợ lý AI bằng **Context-aware RAG (M2)**. Khi người dùng hỏi “Làm sao kiểm tra lại?”, trợ lý dùng ngữ cảnh báo cáo để tìm đúng hướng dẫn cho khoản vay hoặc lời mời tuyển dụng.

[Chạy demo CS311](docs/cs311/DEMO.md) · [Thiết kế RAG](docs/cs311/RAG_DESIGN.md) · [Kết quả thực nghiệm](docs/cs311/RESULTS.md) · [Biên bản nghiệm thu](docs/cs311/SOLUTION_FREEZE.md)

> Bản CS311 đã đóng băng tại tag local `cs311-v1.0.0` ngày 22/12/2026 với trạng thái READY WITH KNOWN LIMITATIONS. Đã triển khai M2 lên production. Chiến dịch, Blocklist, thống kê và bài kiến thức đều là dữ liệu mẫu được tổng hợp qua nhiều vụ việc trên không gian mạng. Kết quả thực nghiệm chưa đo trên vụ việc thật.

## Mục lục

1. [Bản demo](#1-bản-demo) · [Kết quả CS311](#kết-quả-cs311)
2. [Chức năng](#2-chức-năng)
3. [Nguyên tắc sản phẩm](#3-nguyên-tắc-sản-phẩm)
4. [Kiến trúc và công nghệ](#4-kiến-trúc-và-công-nghệ)
5. [Cài đặt và chạy trên máy](#5-cài-đặt-và-chạy-trên-máy)
6. [Kiểm thử](#6-kiểm-thử)
7. [Deploy](#7-deploy)
8. [AI, dữ liệu và dịch vụ đám mây](#8-ai-dữ-liệu-và-dịch-vụ-đám-mây)
9. [Khai báo nguồn dữ liệu và giấy phép](#9-khai-báo-nguồn-dữ-liệu-và-giấy-phép)
10. [Tài sản có sẵn và công cụ AI](#10-tài-sản-có-sẵn-và-công-cụ-ai)
11. [Phạm vi MVP và Post-MVP](#11-phạm-vi-mvp-và-post-mvp)
12. [Giới hạn đã biết](#12-giới-hạn-đã-biết)
13. [Cấu trúc thư mục](#13-cấu-trúc-thư-mục)
14. [Giấy phép của repo](#14-giấy-phép-của-repo)
15. [Tài liệu khác](#15-tài-liệu-khác)

## 1. Bản demo

### CS311 trên máy thực nghiệm

Dùng [hướng dẫn replay](docs/cs311/DEMO.md) để thử 32 câu M2 đã lưu, không cần gọi API trả phí hoặc kết nối Supabase. Replay cần thư mục kết quả và cache vector local, không có sẵn khi chỉ clone repo. Nếu thiếu các file này, xem [bảng kết quả](docs/cs311/RESULTS.md) hoặc [cấu hình chạy live](#51-backend).

| Tình huống | Câu hỏi | Điều cần quan sát |
|---|---|---|
| Vay tiền và tuyển dụng | Làm sao kiểm tra lại? | Cùng câu hỏi, hai báo cáo dẫn đến hai hướng dẫn khác nhau |
| Đã chuyển phí nhận thưởng | Tôi đã chuyển phí nhận xe, nên làm gì? | Mở nguồn kiến thức tới đúng đề mục xử lý sau sự cố |
| Thiếu bằng chứng | Đây là nhóm tội phạm nào? | Trợ lý nêu giới hạn khi chưa đủ căn cứ xác định danh tính |

### Website và API của bản MoMo

| | Địa chỉ |
|---|---|
| Giao diện (Vercel) | <https://aegiscam.vercel.app> |
| API (Render Free) | <https://aegiscam-api.onrender.com> (tài liệu tương tác: `/docs`, kiểm tra sống: `/health`) |
| Cơ sở dữ liệu và kho ảnh | Supabase (PostgreSQL + pgvector, Storage private) |

- **Render Free ngủ sau 15 phút không có truy cập.** Lần gọi đầu sau khi ngủ mất khoảng 30 giây đến 1 phút. Nếu trang báo lỗi lúc mới mở, đợi một phút rồi tải lại, hoặc mở `/health` của API để đánh thức.
- Smoke test trên địa chỉ thật ngày 03/12/2026 lúc 12:33 (giờ Việt Nam): 17 PASS, 0 FAIL, 0 WARN. Lệnh: `python backend/scripts/smoke.py --base-url https://aegiscam-api.onrender.com --frontend-url https://aegiscam.vercel.app --with-assistant`. Kết quả do trưởng nhóm chạy và báo lại, đầu ra chưa được lưu trong repo.
- Ảnh chụp màn hình: chưa đưa vào repo, xem trực tiếp trên bản demo. Kịch bản trình diễn: [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md).

## 2. Chức năng

Ba khu vực chính và hai chức năng đi kèm. Đường dẫn lấy từ `frontend/src/routes.tsx`.

| Khu vực | Trang | Nội dung |
|---|---|---|
| **Phân tích** | `/phan-tich` | Nhập văn bản và/hoặc tải tối đa 6 ảnh. Một lần gửi là một báo cáo, nhiều ảnh là nhiều bằng chứng của cùng báo cáo. Kết quả nêu trạng thái, hành động bị yêu cầu, thủ thuật tâm lý, đoạn đáng ngờ, khuyến nghị và giới hạn. |
| **Tra cứu** | `/tra-cuu` | Tra Blocklist theo đường link/tên miền, số điện thoại hoặc số tài khoản. Khớp chính xác trong cơ sở dữ liệu, không dùng AI, không tự mở link. Ba trạng thái: `reported`, `pending_verification`, `no_report_found`. |
| **Ổ dịch** | `/o-dich`, `/o-dich/ban-do`, `/kien-thuc` | Danh sách và chi tiết chiến dịch đã duyệt. Bản đồ theo chiến dịch × tỉnh/thành, lọc 7, 30, 90 ngày hoặc tất cả. Thư viện kiến thức (6 bài). |
| Trợ lý AI | Trong trang kết quả, chọn “Mở khung chat” | Hỏi theo báo cáo và mở căn cứ. Khi bật RAG, trợ lý có thể dẫn tới đề mục bài kiến thức. API hỗ trợ cả phạm vi chiến dịch, giao diện chat hiện chỉ có ở báo cáo. |
| Đóng góp ẩn danh | trong trang kết quả | Tùy chọn. Từ chối không ảnh hưởng kết quả phân tích. Ô đồng ý thống kê riêng, không bật sẵn. |

Không cần đăng nhập.

## 3. Nguyên tắc sản phẩm

- Không đăng nhập vẫn dùng được kiểm tra cơ bản. Phân tích cá nhân không phụ thuộc việc người dùng có đóng góp dữ liệu hay không.
- Blocklist `no_report_found` **không có nghĩa là an toàn**. Giao diện nói rõ điều này ở mọi kết quả "chưa ghi nhận".
- `novel_candidate` chỉ là ứng viên cần xem xét: không công khai, không phải chiến dịch đã xác nhận. Người dùng công khai chỉ thấy chiến dịch `approved`.
- Thống kê theo tỉnh/thành chỉ hiện khi có từ 5 người báo cáo khác nhau trở lên (k ≥ 5). Dưới ngưỡng, backend không gửi số xuống trình duyệt.
- Không thu GPS, địa chỉ, phường/xã. Chỉ hỏi tỉnh/thành, tùy chọn.
- Mọi dữ liệu demo gắn nhãn "Dữ liệu mẫu" (`is_sample=true` ở DB và API, badge ở giao diện).
- Số liệu bản đồ gọi là "người báo cáo (ước tính theo thiết bị)" và "lượt báo cáo hệ thống ghi nhận", không phải số người thật hay số liệu thật.
- Tra cứu Blocklist không gọi LLM. Backend không tự mở URL do người dùng nhập.
- AI hỗ trợ, không thay thế xác minh của con người. Mọi kết quả kèm phần "Giới hạn của kết quả này".

Xem thêm [luồng người dùng](docs/USER_FLOWS.md) và [hợp đồng API](docs/API_CONTRACT.md).

## 4. Kiến trúc và công nghệ

```text
Trình duyệt --> Vercel (React, tĩnh) --REST--> Render Free (FastAPI, 1 instance)
                                                 |-- Supabase: PostgreSQL + pgvector, Storage private
                                                 |-- OpenRouter: google/gemini-3.1-flash-lite (chính),
                                                 |               mistralai/mistral-small-3.2-24b-instruct (dự phòng)
                                                 |-- Voyage AI: voyage-4-lite (embedding văn bản)
                                                 |-- CS311 khi bật RAG: kb-v1 trong RAM, 32 × 1024
GitHub Actions `keepalive` --> GET /health mỗi 10 phút (chỉ có tác dụng khi đã đặt BACKEND_URL, xem mục 12)
```

Lớp AI (`backend/app/ai/`) chỉ giao tiếp với phần còn lại qua các `Protocol` trong `backend/app/ai/interfaces.py` và schema trong `backend/app/schemas/`.

| Lớp | Công nghệ (theo `frontend/package.json`, `backend/requirements*.txt`) |
|---|---|
| Frontend | React 18, TypeScript (strict), Vite 7, Tailwind CSS 4, React Router 7, TanStack Query 5, d3-geo (bản đồ vẽ bằng SVG, không dùng nền tile), react-markdown, lucide-react. Kiểm thử: Vitest, Testing Library, MSW (chỉ khi phát triển), ESLint, `openapi-typescript` |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic v2, psycopg 3 + pgvector, supabase (chỉ cho Storage), Pillow, filetype, httpx, tenacity, numpy. Kiểm thử: pytest, pytest-asyncio, ruff |
| Dữ liệu | Supabase PostgreSQL + pgvector, Supabase Storage (bucket `evidence`, private) |
| AI | OpenRouter (chính và dự phòng), Voyage AI (embedding). AWS Bedrock qua Lambda là phương án thay thế, không nằm trong chuỗi mặc định (mục 8.5) |
| Deploy | Vercel Hobby (frontend), Render Free (backend), Supabase Free |

## 5. Cài đặt và chạy trên máy

Các bước sau dành cho ứng dụng đầy đủ. Chuẩn bị Python 3.12, Node.js từ 20.19 và dự án Supabase dành cho phát triển. Bản CS311 cũng đã được kiểm thử local với Python 3.13.1 và Node.js 24.16.0. Chạy lệnh PowerShell từ gốc repo.

### 5.1. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item ..\.env.example .env }
```

Mở `backend/.env`, điền `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` và giữ `AI_MODE=stub` để chạy **không cần khóa AI**. Chế độ stub trả kết quả mô phỏng có gắn nhãn, không dùng cho trình diễn chính thức. Không commit `.env`.

Để chạy **M2 live**, đặt `OPENROUTER_API_KEY` và `VOYAGE_API_KEY` trong `backend/.env`. Đối chiếu các biến dưới đây với [mẫu cấu hình](.env.example). Khởi động từ thư mục `backend` để provider đọc đúng file. Các lượt gọi live có thể tính phí.

```dotenv
AI_MODE=real
AI_PROVIDER=openrouter
AI_FALLBACK_PROVIDER=openrouter
OPENROUTER_MODEL_ID=google/gemini-3.1-flash-lite
OPENROUTER_FALLBACK_MODEL_ID=mistralai/mistral-small-3.2-24b-instruct
VOYAGE_MODEL_ID=voyage-4-lite
ASSISTANT_RAG_ENABLED=true
ASSISTANT_RAG_MODE=m2
KNOWLEDGE_INDEX_VERSION=kb-v1
KNOWLEDGE_TOP_K=5
KNOWLEDGE_CAMPAIGN_LAMBDA=0.02
```

Mặc định chung là stub và RAG tắt. Với AI real, đặt `ASSISTANT_RAG_ENABLED=false` rồi khởi động lại để quay về M0. Chỉ `m2_c` dùng λ = 0,02. Không cần tạo lại embedding tài liệu khi khởi động.

Chỉ thực hiện các bước khởi tạo sau trên **database phát triển mới** cần nạp dữ liệu mẫu. Bỏ qua khi dùng replay hoặc môi trường đã khởi tạo. Chạy từ thư mục `backend`.

```powershell
python scripts\migrate.py --dry-run               # xem migration chờ
python scripts\migrate.py                         # áp migration (backend/sql/migrations)
python scripts\load_campaign_seed.py              # nạp 8 chiến dịch mẫu + vector embedding đã sinh sẵn
python scripts\seed_blocklist.py                  # nạp Blocklist mẫu
python scripts\seed_sample_contributions.py --anchor now   # đóng góp mẫu cho bản đồ (chỉ ghi hàng is_sample=true)
python scripts\ensure_bucket.py                   # tạo bucket evidence ở chế độ private
```

Chạy server:

```powershell
uvicorn app.main:app --reload --port 8000
```

Kiểm tra: `http://localhost:8000/health` trả `{"status":"ok",...}` khi kết nối được cơ sở dữ liệu. Tài liệu API: `http://localhost:8000/docs`. Xem thêm `backend/README.md`.

### 5.2. Frontend

```powershell
cd frontend
npm ci
```

Tạo `frontend/.env.local`:

```text
VITE_API_BASE_URL=http://localhost:8000
VITE_ENABLE_MSW=false
```

```powershell
npm run dev          # http://localhost:5173
```

Nếu chưa có backend, đặt `VITE_ENABLE_MSW=true` để dev server dùng dữ liệu ví dụ của hợp đồng API (`docs/contracts/examples/`). Chế độ này chỉ chạy ở dev server và bị loại khỏi bản build (`npm run build` kiểm tra không còn mã MSW trong `dist`).

### 5.3. Biến môi trường (chỉ ghi tên)

| Nhóm | Biến |
|---|---|
| Chung | `APP_ENV`, `CORS_ORIGINS` |
| AI | `AI_MODE` (`stub` hoặc `real`), `AI_PROVIDER`, `AI_FALLBACK_PROVIDER`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL_ID`, `OPENROUTER_FALLBACK_MODEL_ID`, `VOYAGE_API_KEY`, `VOYAGE_MODEL_ID`, `BEDROCK_DAILY_CALL_LIMIT` (hạn mức lượt gọi mô hình mỗi ngày, áp cho mọi provider) |
| RAG | `ASSISTANT_RAG_ENABLED`, `ASSISTANT_RAG_MODE`, `KNOWLEDGE_INDEX_VERSION`, `KNOWLEDGE_TOP_K`, `KNOWLEDGE_CAMPAIGN_LAMBDA`, `KNOWLEDGE_RETRIEVAL_TIMEOUT_SECONDS` |
| Dữ liệu | `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`, `SIGNED_URL_TTL_SECONDS` |
| Bản đồ | `OUTBREAK_STATS_SOURCE` (`sample` hoặc `live`, không bao giờ trộn), `REPORTER_HASH_PEPPER` |
| Frontend | `VITE_API_BASE_URL`, `VITE_ENABLE_MSW` (`.env.example` còn khai báo `VITE_MAPTILER_KEY` nhưng bản đồ hiện không dùng) |

Mã trong code mặc định `AI_PROVIDER=bedrock`. Bản deploy đặt `AI_PROVIDER=openrouter` trong `render.yaml`.

## 6. Kiểm thử

```powershell
# backend (cwd backend, đã kích hoạt venv)
pytest -q -m "not bedrock and not integration"
ruff check .
ruff format --check .

# frontend (cwd frontend)
npm run lint
npm run typecheck
npm run test -- --run
npm run build
```

### Nghiệm thu CS311

Từ gốc repo, chạy cả test backend và evaluation offline với môi trường Python đã cài.

```powershell
$env:PYTHONPATH='backend'
backend/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider -m "not integration and not bedrock" -c backend/pyproject.toml backend/tests eval/rag
npm.cmd --prefix frontend run test -- --run --maxWorkers=2
```

Đã ghi nhận 1.497 test Python đạt, 2 bỏ qua và 9 loại theo bộ lọc dịch vụ ngoài. Frontend đạt 558 test. Replay khớp 32/32 câu M2. Xem [phạm vi kiểm thử và giới hạn](docs/cs311/SOLUTION_FREEZE.md).

### Mốc kiểm thử MoMo

Kết quả chạy trên nhánh `dev` tại commit `2bbb6e2` ngày 03/12/2026 (máy phát triển Windows, Python 3.13.1 cho backend, CI dùng 3.12):

- Backend: **1470 passed, 2 skipped, 9 deselected** (cũng đạt khi cài mới bằng `pip install -r requirements.txt` trong venv trống). `ruff check` và `ruff format --check` sạch.
- Frontend: lint, typecheck và build đạt. **40 file test, 555 test đạt.**

Test gắn marker `bedrock` hoặc `integration` cần dịch vụ thật, chạy tay, không chạy trong CI (`.github/workflows/ci.yml`). Kiểm tra trên bản deploy: `backend/scripts/smoke.py` (xem `docs/DEPLOY.md` mục 5).

## 7. Deploy

Hướng dẫn đầy đủ, gồm biến môi trường, thứ tự thực hiện, giữ bản demo hoạt động, tắt khẩn cấp và rollback: [`docs/DEPLOY.md`](docs/DEPLOY.md).

Render build từ gốc repo theo `render.yaml` với `autoDeploy: false`. Vercel dùng Root Directory `frontend`. `CORS_ORIGINS` phải khớp domain giao diện. Khi phát hành CS311 cần đóng gói `data/sample/`, `data/rag/campaign_knowledge.json` và đủ bốn file trong `data/rag/indexes/kb-v1/`. Không cần migration cho RAG. Xem [quy trình phát hành sau duyệt](docs/cs311/DEMO.md).

---

## 8. AI, dữ liệu và dịch vụ đám mây

Bản đầy đủ, kèm nguồn từng số liệu: [`docs/submission/README_AI_SECTION.md`](docs/submission/README_AI_SECTION.md). Thiết kế và nhật ký: [`docs/AI_DESIGN.md`](docs/AI_DESIGN.md). **AI hỗ trợ ra quyết định, không thay thế việc xác minh của con người.**

### 8.1. Pipeline phân tích

Một lần gửi là một báo cáo (tối đa 6 ảnh, mỗi ảnh tối đa 5 MB, văn bản tối đa 5000 ký tự).

1. **Tiền xử lý ảnh** (`backend/app/ai/vision/preprocess.py`): nhận dạng định dạng bằng magic bytes, nén lại JPEG (cạnh dài tối đa 1568 px), đo độ mờ, bỏ ảnh trùng. Ảnh được tạo lại từ điểm ảnh nên EXIF và GPS không đi tiếp.
2. **Trích xuất** (`backend/app/ai/extraction/`): mô hình đọc chữ trong ảnh và trả JSON gồm nhóm kịch bản, hành động bị yêu cầu, thủ thuật tâm lý, đoạn đáng ngờ, thực thể kèm vai trò (`suspect` hoặc `other`). Nội dung người dùng được bọc thẻ `<untrusted_content>` và coi là dữ liệu. Đầu ra luôn được kiểm lại bằng Pydantic. Sai schema thì thử lại cùng provider tối đa 2 lần, vẫn sai thì trả `insufficient_evidence`.
3. **Tra Blocklist**: chỉ thực thể `suspect` được tra, bằng khớp chính xác. Không dùng LLM, không tự mở URL.
4. **So khớp chiến dịch đã duyệt** (`backend/app/ai/matching/`): embedding so với vector của chiến dịch trong pgvector. Điểm tổng hợp = 0,6 × độ tương đồng + 0,25 × trùng thực thể + 0,15 × cùng nhóm kịch bản.
5. **Luật quyết định** (`backend/app/ai/decision/rules.py`, hàm thuần có test). `known_campaign` cần điểm ≥ 0,65, ít nhất 2 chỉ báo, và (thực thể trùng hoặc độ tương đồng ≥ 0,90). Chỉ thực thể `reported` mới tính là trùng. `novel_candidate` cần ít nhất 2 chỉ báo. Độ tương đồng không bao giờ là căn cứ duy nhất để kết luận một kịch bản mới.
6. **Che PII và giải thích**: mọi trường văn bản của kết quả đi qua bộ che PII bằng regex tiếng Việt. Kết quả kèm `limitations`.

Bốn trạng thái: `known_campaign`, `known_campaign_variant`, `novel_candidate`, `insufficient_evidence`. Nội dung hợp lệ trả `insufficient_evidence` với rủi ro thấp, không có nhãn thứ năm.

**Khi AI lỗi.** Lỗi throttling, timeout hoặc 5xx chuyển sang mô hình dự phòng. Lỗi cấu hình 4xx không chuyển, theo thiết kế. Hết hạn mức ngày hoặc cờ `bedrock_enabled` tắt thì báo `provider_unavailable`. Embedding lỗi thì bỏ bước so khớp, thêm cờ `matching_unavailable` và ghi vào giới hạn. `embed()` không bao giờ chuyển sang model khác vì vector của hai model không so sánh được. Quá 90 giây thì báo cáo `failed` (`analysis_timeout`). Chuyển dự phòng đã kiểm bằng test đơn vị và `eval/check_provider_failover.py` (`eval/results/provider_failover.md`), **chưa kiểm trên bản deploy**.

### 8.2. Trợ lý, đóng góp ẩn danh, thống kê k ≥ 5

- **Trợ lý** lấy bằng chứng `[E]` và chiến dịch `[C]` theo phạm vi hội thoại. M2 bổ sung nhóm kịch bản, tóm tắt và tối đa ba hành động từ báo cáo đủ bằng chứng vào truy vấn đã làm sạch. Voyage tạo vector truy vấn. Hệ thống xếp hạng 32 đoạn trong RAM theo cosine, lấy tối đa 5 đoạn trong ngân sách 4.000 ký tự cho nguồn `[K]`. Campaign Matching của pipeline phân tích vẫn dùng pgvector. M2 không cộng điểm ưu tiên Campaign.
- Nếu index hoặc truy xuất gặp lỗi, trợ lý dùng prompt v2 với E/C. Khi trả lời, hệ thống loại nhãn không tồn tại và kiểm tra một số dấu hiệu thiếu căn cứ. Citation hợp lệ chưa chứng minh mọi nhận định được nguồn hỗ trợ. Hướng dẫn chung không xác nhận một thực thể cụ thể là lừa đảo.
- **Đóng góp**: chỉ ghi khi người dùng đồng ý, trạng thái `received` chỉ nghĩa là hệ thống đã tiếp nhận, không phải đã xác minh. Từ chối trả `declined`, không ghi gì. Bản ghi giữ tóm tắt đã che PII, thực thể `suspect` đã chuẩn hóa, tỉnh/thành và nhóm đối tượng do người dùng tự chọn. Đóng góp không tạo chiến dịch và không cập nhật `report_count`, `distinct_reporters`.
- **Thống kê bản đồ**: chỉ tính đóng góp có ô đồng ý thống kê riêng, gắn được với một chiến dịch đã duyệt (`known_campaign*`, độ tin cậy ≥ 0,5, không phải stub), có tỉnh/thành và mã người báo cáo. Mã người báo cáo là SHA-256 của token ngẫu nhiên trong trình duyệt (kèm pepper nếu cấu hình), không dùng IP, không gắn tài khoản. Tỉnh/thành dưới 5 người báo cáo khác nhau thì mọi số bị ẩn ngay ở backend. Rủi ro đã biết: hai kỳ lồng nhau (7 và 30 ngày) cho phép suy ra phần chênh của nhóm nhỏ bằng phép trừ. MVP chấp nhận rủi ro này.

### 8.3. Mô hình, nhà cung cấp và dữ liệu gửi đi

Cấu hình bản deploy (`render.yaml`): `AI_MODE=real`, `AI_PROVIDER=openrouter`, `AI_FALLBACK_PROVIDER=openrouter`.

| Bên nhận | Dùng cho | Dữ liệu gửi tới | Điều kiện và giới hạn |
|---|---|---|---|
| OpenRouter, `google/gemini-3.1-flash-lite` (chính) | Trích xuất, phân loại, trợ lý | **Văn bản người dùng gửi (chưa che PII)** và ảnh đã nén lại JPEG (**không che gì trên ảnh**). Với trợ lý: câu hỏi (chưa che) và ngữ cảnh đã che PII | Mỗi yêu cầu bật `zdr=true`, `data_collection=deny`, `require_parameters=true`. Không có endpoint ZDR thì yêu cầu thất bại, không chuyển sang nơi khác. Endpoint ZDR của mô hình chính hiện chỉ có qua Google |
| OpenRouter, `mistralai/mistral-small-3.2-24b-instruct` (dự phòng) | Như trên khi mô hình chính lỗi | Như trên | Cùng ràng buộc ZDR. Endpoint ZDR cụ thể của mô hình này chưa kiểm chứng |
| Voyage AI, `voyage-4-lite` | Embedding cho Campaign Matching và truy xuất kiến thức | Mô tả kịch bản đã che số. Khi bật M2, gửi thêm truy vấn đã làm sạch và ngữ cảnh báo cáo đủ điều kiện. Bước lập index gửi văn bản bài mẫu. Không gửi ảnh tới Voyage. | Masking dựa trên mẫu có thể bỏ sót PII. Điều khoản huấn luyện của Voyage chưa kiểm chứng. |

Văn bản chưa che được gửi tới mô hình sinh vì pipeline cần giữ thực thể của kẻ lừa đảo để tra Blocklist. PII được che sau bước trích xuất, trước khi lưu hoặc trả kết quả. Bộ che dựa trên regex nên có thể sót (xem `docs/AI_DESIGN.md` mục 6). Gemini AI Studio **không** dùng cho nội dung thật.

### 8.4. Quyền riêng tư và lưu trữ

- Ảnh gốc ở bucket Supabase private, truy cập bằng signed URL 300 giây. `report_id` là UUID4, không có endpoint liệt kê báo cáo.
- Báo cáo và ảnh hết hạn sau 30 ngày. Việc xóa do `backend/scripts/purge_expired.py` thực hiện (có `--dry-run`) và **chạy tay**, chưa có lịch tự động.
- Log chỉ có mã request, trạng thái và thời lượng. Không ghi nội dung request hay văn bản OCR.
- Lịch sử trợ lý lưu bản đã che PII. **Chưa có chính sách retention cho lịch sử chat.**
- **Chưa quyết định:** có giữ bản ghi đóng góp sau khi báo cáo bị xóa hay không. Hiện `contributions.report_id` là `ON DELETE SET NULL` nên bản ghi còn lại (`docs/DATA_SCHEMA.md` mục 7).

### 8.5. Dịch vụ AWS

**Bản deploy mặc định không gọi AWS.** Nhóm đã xây `BedrockProxyProvider` (`backend/app/ai/providers/bedrock_proxy.py`) và Lambda `aegis-bedrock-proxy` (`aws/lambda_proxy/handler.py`, vùng `ap-southeast-1`, Nova Lite qua Converse API, kiểm header `x-aegis-key`) và đã smoke test ngày 30/11/2026 (kết quả do người dùng chạy và báo lại, log không lưu trong repo). Không dùng làm chính vì trên 70 mẫu dev, đường Bedrock cho JSON hợp lệ 54.3% và đúng scenario_family 34.3% (32 lượt Lambda trả HTTP 422, nguyên nhân chưa xác định), còn OpenRouter `google/gemini-3.1-flash-lite` đạt 100.0% và 82.9% (`eval/results/benchmark_20261130.md`, `eval/results/benchmark_openrouter_primary.md`; cùng prompt benchmark, không phải prompt production). Sandbox AWS không có AWS Budgets nên phía AWS không có trần chi phí riêng. Chưa xác nhận Guardrail đã gắn trên Lambda đã deploy. Việc còn lại `[HUMAN]`: tắt Function URL của Lambda (`docs/DEPLOY.md` mục 8). Sandbox AWS hết hạn 15/12/2026.

### 8.6. Đánh giá Analysis Pipeline tại MoMo Tech Contest

Nguồn: `eval/results/final_test.md`, chạy một lần ngày 03/12/2026 lúc 10:14 trên tập test **30 mẫu giả lập** (10 nhóm × 3 mẫu). Cách chạy: `docs/submission/README_AI_SECTION.md` mục 9.

| Chỉ số | Giá trị |
|---|---|
| JSON đúng schema ở lượt gọi đầu | 100.0% (30 mẫu có gọi mô hình) |
| Đúng analysis_status | 83.3% (khoảng tin cậy 95% Wilson, tự tính: 66.4% đến 92.7%) |
| Đúng scam / không scam | 100.0% |
| Đúng campaign (mẫu known và variant) | 88.2% (trên 17 mẫu) |
| Đúng scenario_family | 86.7% |
| Entity suspect precision / recall | 100.0% / 100.0% (tp=29, fp=0, fn=0) |
| Độ trễ p50 / p95 | 2948 ms / 5981 ms |

Nhóm yếu: campaign_variant 0.0% (nhánh nhận diện biến thể đang tắt, mục 12) và blocklist_pending 33.3%. Với 3 mẫu mỗi nhóm, tỉ lệ theo nhóm không đủ để kết luận.

### Kết quả CS311

Đánh giá Assistant dùng **24 báo cáo mô phỏng và 48 câu hỏi**, chia Dev v2 (16 câu) và Test v2.1 (32 câu). Chọn K = 5 và λ = 0,02 trên dev trước khi mở test. Bảng dưới tính trung bình trên 21 câu test cần kiến thức. MRR dùng toàn bộ thứ hạng.

| Phương pháp | Precision@5 | Recall@5 | Hit Rate@5 | MRR | Fact Coverage@5 |
|---|---:|---:|---:|---:|---:|
| M1 · Chỉ câu hỏi | 0,4286 | 0,6730 | 0,9048 | 0,7870 | 0,8651 |
| **M2 · Thêm ngữ cảnh báo cáo** | **0,4571** | **0,8262** | **1,0000** | **1,0000** | 0,9365 |
| M2-C · Thêm ưu tiên Campaign | 0,4381 | 0,8024 | **1,0000** | 0,9762 | **0,9603** |

**Chọn M2 cho sản phẩm** vì đạt Precision@5, Recall@5 và MRR cao nhất. Toàn bộ mức tăng Fact Coverage của M2-C đến từ một câu cố ý gán sai Campaign. Ba câu gán đúng lại mất nguồn liên quan. M2-C được giữ làm phương pháp nghiên cứu.

Sáu cấu hình M0, M0-v2, Full, M1, M2 và M2-C tạo 192 câu trả lời. RAGAS có 509/510 điểm hợp lệ. Faithfulness M2 đạt 0,8229 trên 31 câu, thiếu một điểm do giới hạn token của Judge. Chưa có điểm Human Evaluation. Xem [protocol](docs/cs311/EVALUATION.md) và [kết quả, chi phí, phân tích lỗi](docs/cs311/RESULTS.md).

---

## 9. Khai báo nguồn dữ liệu và giấy phép

Bộ dữ liệu đánh giá dùng tình huống mô phỏng. Các thực thể mẫu dùng domain `.example`, số điện thoại dạng `0900000xxx` và tài khoản giả lập. Bài kiến thức được biên soạn theo chủ đề có nguồn tham khảo, chưa xác minh độc lập từng nhận định. Xem [nguồn và giới hạn dữ liệu CS311](docs/cs311/DATASET.md).

| Dữ liệu | Số lượng | Cách tạo | Đường dẫn |
|---|---|---|---|
| Nhóm kịch bản | 8 | Người phụ trách dữ liệu soạn | `data/sample/campaigns/taxonomy.json` |
| Chiến dịch đã duyệt | 8 | Người phụ trách dữ liệu soạn | `data/sample/campaigns/campaigns.sample.json` |
| Thực thể Blocklist | 28 | Người phụ trách dữ liệu soạn | `data/sample/campaigns/blocklist_entities.sample.json` |
| Mẫu eval | 100 (dev 70, test 30) | Người phụ trách dữ liệu viết và gán nhãn, LLM không sinh mẫu | `data/sample/eval/{dev,test}/` |
| QA Assistant CS311 | 24 hồ sơ, 48 câu | Nhãn đã duyệt, chia theo hồ sơ | [data/rag/eval](data/rag/eval/) |
| Knowledge Index | 6 bài, 32 đoạn | Chunk theo cấu trúc, vector Voyage 1024 chiều | [kb-v1](data/rag/indexes/kb-v1/) |
| Ảnh hội thoại | 27 | Vẽ bằng `data/sample/eval/gen/render_chat_image.py`, có watermark "Dữ liệu mẫu", không dùng logo hay màu thương hiệu thật | `data/sample/images/` |
| Đóng góp giả lập cho bản đồ | 1056 hàng | Sinh có seed cố định, không dùng LLM | `data/sample/outbreaks/contributions.sample.json` |
| Seed chiến dịch và vector | 8 | `eval/build_campaign_seed.py` gọi Voyage `voyage-4-lite` | `backend/sql/seeds/campaigns_seed.json` |
| Bài kiến thức | 6 | Soạn trong task B-12 do tác tử AI thực hiện, người phụ trách duyệt | `data/sample/knowledge/*.md` |

Chi tiết: `data/sample/README.md`, `docs/DATA_MAU.md`. Bài báo và thông báo công khai chỉ làm nguồn tham khảo chủ đề và kịch bản, không sao chép nguyên văn và không áp dụng giấy phép mở nào (danh sách nguồn: `data/sample/README.md`, mục "Nguồn cảm hứng công khai"; mục "Nguồn tham khảo" trong từng bài kiến thức).

**Dữ liệu công khai bên ngoài: ranh giới tỉnh/thành.** Bản đồ dùng `Provinces.geojson` lấy từ kho Free GIS Data của Nguyễn Duy Liêm (<https://github.com/nguyenduy1133/Free-GIS-Data>, mục "Vietnam Administrative Divisions (Post-2025)"). Tác giả cung cấp miễn phí cho mục đích sử dụng công cộng và đề nghị trích dẫn. Kho gốc **không có file giấy phép mã nguồn mở chính thức**, chỉ có đề nghị trích dẫn. Tác giả ghi dữ liệu được cung cấp "as is", có thể chưa đầy đủ hoặc chưa chính xác tuyệt đối. File nguồn (15,2 MiB) không được commit. File dẫn xuất `data/sample/geo/vn-provinces.geo.json` đã sửa thuộc tính và đơn giản hóa mạnh đường biên, chỉ để minh họa, không có giá trị pháp lý và không dùng để xác định ranh giới hành chính, biên giới hay chủ quyền. Chi tiết, lỗi đã sửa trong file nguồn và đối chiếu diện tích: `data/sample/geo/README.md`.

> Nguyễn Duy Liêm. (2025). Dữ liệu GIS Việt Nam. <https://github.com/nguyenduy1133/Free-GIS-Data>

Mã tỉnh/thành (34 đơn vị, hiệu lực từ 01/07/2025, theo Quyết định 19/2025/QĐ-TTg) lấy từ nguồn thứ cấp, **chưa đối chiếu văn bản gốc**.

**Font và logo.**

- Montserrat (SIL Open Font License theo `docs/DESIGN.md`), lưu tại `frontend/assets/fonts/montserrat_woff2/`. Thư mục này chưa kèm file giấy phép OFL.
- Noto Sans (SIL OFL 1.1) cho ảnh hội thoại mẫu, giấy phép ở `eval/assets/fonts/OFL.txt`.
- Logo `frontend/assets/logo/aegiscam_logo.svg`: **nguồn gốc và quyền sử dụng chưa xác nhận** (repo không ghi). `[HUMAN]` cần xác nhận trước khi nộp.

**Thư viện bên thứ ba (nhóm chính).** Backend: FastAPI, Uvicorn, Pydantic, psycopg, pgvector, supabase, Pillow, filetype, httpx, tenacity, numpy, boto3/botocore (Lambda và smoke test), google-genai (`GeminiProvider`, chỉ dữ liệu giả lập). Frontend: React, React Router, TanStack Query, Tailwind CSS, d3-geo, react-markdown, lucide-react, clsx, tailwind-merge. Công cụ: Vite, Vitest, Testing Library, MSW, ESLint, TypeScript, pytest, ruff. Giấy phép từng thư viện **chưa được rà soát đầy đủ**. Danh sách phiên bản: `backend/requirements*.txt`, `frontend/package.json`.

**Dịch vụ bên ngoài.** Supabase, Render, Vercel, GitHub Actions, OpenRouter, Voyage AI, AWS Lambda và Bedrock (phương án thay thế).

## 10. Tài sản có sẵn và công cụ AI

- **Tài sản có sẵn:** lịch sử git bắt đầu ngày 27/11/2026 (sau ngày công bố đề thi 20/11/2026). Repo không ghi nhận mã nguồn hay sản phẩm phát triển trước cuộc thi cho bài toán này. `[HUMAN]` cần xác nhận khai báo.
- **Công cụ phát triển.** Giai đoạn MoMo dùng Kiro. Giai đoạn CS311 kế thừa nền tảng này và dùng Codex hỗ trợ lập trình, kiểm thử, thực nghiệm và tài liệu. Người phụ trách duyệt nhãn QA và quyết định cấu hình sản phẩm.
- **AI chạy trong sản phẩm:** OpenRouter (Gemini 3.1 Flash Lite, Mistral Small 3.2) và Voyage AI, xem mục 8.3.

## 11. Phạm vi MVP và Post-MVP

**Có trong MVP:** phân tích văn bản và nhiều ảnh, tra cứu Blocklist (khớp chính xác), Ổ dịch (danh sách, chi tiết, bản đồ cấp tỉnh/thành, kiến thức), trợ lý có căn cứ, đóng góp dữ liệu ẩn danh.

**Chưa có, thuộc Post-MVP (hướng phát triển):** Operator Dashboard, hàng chờ duyệt (`pending_review`), duyệt hoặc từ chối đóng góp, quy trình kiểm duyệt thủ công, theo dõi cảnh báo (bảng `alerts` có trong schema nhưng chưa có API hay giao diện), phân cụm đóng góp, bộ lọc Ổ dịch theo trạng thái.

Chiến dịch trong bản demo là dữ liệu mẫu nạp từ seed, không phải kết quả của một quy trình xác minh. Đóng góp của người dùng không tự thành chiến dịch. Nguồn: `docs/tasks/TASKS.md` mục 0, `docs/USER_FLOWS.md`.

## 12. Giới hạn đã biết

- **Độ bao phủ.** Analysis Pipeline được kiểm tra trên 30 mẫu test giả lập. Assistant có 32 câu test đơn trên 16 hồ sơ. Chưa đánh giá tổng quát hóa sang dữ liệu thật hay hội thoại dài.
- **Nhận diện biến thể campaign đang tắt** (`variant_enabled=False`, `backend/app/ai/decision/config.py`), nên trạng thái `known_campaign_variant` hiện không ra.
- **Đánh giá vận hành.** Đã ghi nhận token và chi phí OpenRouter cho benchmark CS311. Chưa đo chi phí phục vụ thực tế, tỉ lệ prompt injection thành công, tải đồng thời hoặc độ trễ dưới tải thật.
- **Render Free ngủ** sau 15 phút. Workflow `keepalive` đã có trong repo nhưng chỉ chạy từ nhánh `main` và cần repo variable `BACKEND_URL`, **chưa được đặt** (`[HUMAN]`). Bộ giới hạn đồng thời và rate limit nằm trong process nên chỉ đúng với một instance.
- **Hạn mức AI** 200 lượt gọi mô hình mỗi ngày (`BEDROCK_DAILY_CALL_LIMIT`). Hết hạn mức thì phân tích báo `provider_unavailable`.
- **Dữ liệu giả lập:** số liệu bản đồ tính theo `now()` từ đóng góp mẫu, càng xa ngày seed thì kỳ 7 ngày càng thưa (cách nạp lại: `docs/DEPLOY.md` mục 7).
- **Bộ che PII dựa trên regex**, có thể sót. Ảnh gửi tới mô hình không được che.
- **Mục còn mở về dữ liệu:** purge chạy tay, chưa có retention cho lịch sử chat, chưa quyết định giữ đóng góp sau khi báo cáo bị xóa (mục 8.4).
- **Chưa xác nhận:** quyền dùng logo, giấy phép từng thư viện, điều khoản huấn luyện của Voyage.

## 13. Cấu trúc thư mục

```text
frontend/        React + TypeScript (src/pages, src/components, src/services); assets/ (font, logo)
backend/         FastAPI: app/api, app/services, app/repositories, app/schemas, app/ai (pipeline AI)
  sql/           migrations/ và seeds/
  scripts/       migrate, seed, ensure_bucket, purge_expired, smoke, export_openapi
  tests/         pytest (api, ai, db)
aws/lambda_proxy/ Lambda aegis-bedrock-proxy (phương án thay thế)
eval/            Đánh giá Analysis, runner RAG và replay_m2.py
data/rag/        Mapping, QA và Knowledge Index kb-v1
docs/cs311/      Thiết kế, protocol, kết quả, demo và biên bản đóng băng
data/sample/     Dữ liệu mẫu (campaigns, eval, images, knowledge, outbreaks, geo)
docs/            Tài liệu, hợp đồng API (contracts/), task, hồ sơ nộp (submission/)
.github/         CI, secrets scan (gitleaks), keepalive
render.yaml      Blueprint deploy backend
```

## 14. Giấy phép của repo

Repo **chưa có file `LICENSE`**, nhóm chưa chọn giấy phép. Quyền sử dụng bài dự thi cho Ban tổ chức theo thể lệ cuộc thi. Các thành phần bên thứ ba giữ giấy phép của chúng (mục 9).

## 15. Tài liệu khác

| Tài liệu | Nội dung |
|---|---|
| [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md) | Kịch bản demo 3 đến 5 phút, dữ liệu mẫu cụ thể, phương án dự phòng |
| [`docs/DEPLOY.md`](docs/DEPLOY.md) | Deploy, vận hành, tắt khẩn cấp, rà soát bảo mật |
| [`docs/submission/CHECKLIST.md`](docs/submission/CHECKLIST.md) | Checklist nộp bài kèm bằng chứng |
| [`docs/submission/QA_PREP.md`](docs/submission/QA_PREP.md), [`SLIDES_TECH_OUTLINE.md`](docs/submission/SLIDES_TECH_OUTLINE.md) | Chuẩn bị hỏi đáp, dàn ý slide kỹ thuật |
| [`docs/USER_FLOWS.md`](docs/USER_FLOWS.md), [`docs/DESIGN.md`](docs/DESIGN.md) | Luồng người dùng, thiết kế giao diện |
| [`docs/DATA_SCHEMA.md`](docs/DATA_SCHEMA.md), [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md) | Cơ sở dữ liệu, hợp đồng API |
| [CS311](docs/cs311/README.md) | Tổng quan đồ án, lựa chọn M2 và tài liệu tái lập |
| `docs/tasks/TASKS.md`, [`docs/GITHUB_WORKFLOW.md`](docs/GITHUB_WORKFLOW.md) | Task và quy trình làm việc |
