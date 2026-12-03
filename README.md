# AegiScam

AegiScam là nền tảng giúp người dùng nhận diện, tra cứu và theo dõi các kịch bản lừa đảo dựa trên bằng chứng, dữ liệu cộng đồng và AI. Người dùng dán một tin nhắn hoặc tải nhiều ảnh chụp của cùng một sự việc, hệ thống giải thích dấu hiệu đáng ngờ, đối chiếu với các chiến dịch đã ghi nhận và gợi ý bước tiếp theo. AI hỗ trợ ra quyết định, không thay thế việc xác minh của con người. Dự án tham dự **MoMo Tech Contest 2026**.

> Toàn bộ chiến dịch, Blocklist, thống kê bản đồ và bài kiến thức trong bản demo là **dữ liệu mẫu** do nhóm tự tạo, luôn có nhãn "Dữ liệu mẫu". Hệ thống chưa được đánh giá trên dữ liệu thật.

## Mục lục

1. [Bản demo](#1-bản-demo)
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
| Trợ lý AI | trong trang kết quả (`/phan-tich/<report_id>`), nút "Mở khung chat" | Trả lời dựa trên báo cáo đang xem, kèm trích dẫn nguồn. API trợ lý có hỗ trợ phạm vi chiến dịch, nhưng giao diện chưa có khung chat ở trang chi tiết chiến dịch. |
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

Nguồn quy tắc đầy đủ: `.kiro/steering/kiro.md` mục 4, 7, 12, 13.

## 4. Kiến trúc và công nghệ

```text
Trình duyệt --> Vercel (React, tĩnh) --REST--> Render Free (FastAPI, 1 instance)
                                                 |-- Supabase: PostgreSQL + pgvector, Storage private
                                                 |-- OpenRouter: google/gemini-3.1-flash-lite (chính),
                                                 |               mistralai/mistral-small-3.2-24b-instruct (dự phòng)
                                                 |-- Voyage AI: voyage-4-lite (embedding, chỉ văn bản đã che số)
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

Yêu cầu: Python 3.12 (CI và Render dùng 3.12), Node.js từ 20.19 trở lên, một dự án Supabase (hoặc PostgreSQL có extension `pgvector`; chưa kiểm chứng với PostgreSQL tự dựng). Lệnh dưới đây cho PowerShell. Với bash, thay `.venv\Scripts\Activate.ps1` bằng `source .venv/bin/activate` và `Copy-Item` bằng `cp`.

### 5.1. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item ..\.env.example .env
```

Mở `backend/.env`, điền `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` và giữ `AI_MODE=stub` để chạy **không cần khóa AI**. Chế độ stub trả kết quả mô phỏng có gắn nhãn, không dùng cho trình diễn chính thức. Không commit `.env`.

Với `AI_MODE=real`, cần thêm `OPENROUTER_API_KEY`, `VOYAGE_API_KEY` và kiểm tra `OPENROUTER_MODEL_ID` chỉ xuất hiện **một lần** với giá trị `google/gemini-3.1-flash-lite`. Bản `.env.example` hiện có một dòng `OPENROUTER_MODEL_ID` thứ hai (dòng 30) đặt model Mistral, và theo cách đọc `.env` thông thường dòng sau ghi đè dòng trước. Xóa dòng đó khi sao chép.

Khởi tạo cơ sở dữ liệu (chạy trong thư mục `backend`, theo thứ tự):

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

Kết quả chạy trên nhánh `dev` tại commit `2bbb6e2` ngày 03/12/2026 (máy phát triển Windows, Python 3.13.1 cho backend, CI dùng 3.12):

- Backend: **1470 passed, 2 skipped, 9 deselected** (cũng đạt khi cài mới bằng `pip install -r requirements.txt` trong venv trống). `ruff check` và `ruff format --check` sạch.
- Frontend: lint, typecheck và build đạt. **40 file test, 555 test đạt.**

Test gắn marker `bedrock` hoặc `integration` cần dịch vụ thật, chạy tay, không chạy trong CI (`.github/workflows/ci.yml`). Kiểm tra trên bản deploy: `backend/scripts/smoke.py` (xem `docs/DEPLOY.md` mục 5).

## 7. Deploy

Hướng dẫn đầy đủ, gồm biến môi trường, thứ tự thực hiện, giữ bản demo hoạt động, tắt khẩn cấp và rollback: [`docs/DEPLOY.md`](docs/DEPLOY.md).

Tóm tắt: backend dựng bằng Blueprint `render.yaml` (build từ gốc repo vì backend đọc `data/sample/`, chỉ một instance), frontend trên Vercel với Root Directory `frontend` (`frontend/vercel.json`). `CORS_ORIGINS` phải khớp domain production của Vercel.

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

- **Trợ lý** (`backend/app/ai/assistant/`): chỉ trả lời dựa trên ngữ cảnh đã che PII của báo cáo đang xem (API còn hỗ trợ phạm vi chiến dịch, giao diện chưa dùng), trích dẫn bằng nhãn `[E1]`, `[C1]`. Nhãn không có trong ngữ cảnh bị bỏ. Số từ 9 chữ số trở lên không có trong ngữ cảnh bị coi là bịa. Cách kiểm này chưa bắt được mọi câu sai nghĩa.
- **Đóng góp**: chỉ ghi khi người dùng đồng ý, trạng thái `received` chỉ nghĩa là hệ thống đã tiếp nhận, không phải đã xác minh. Từ chối trả `declined`, không ghi gì. Bản ghi giữ tóm tắt đã che PII, thực thể `suspect` đã chuẩn hóa, tỉnh/thành và nhóm đối tượng do người dùng tự chọn. Đóng góp không tạo chiến dịch và không cập nhật `report_count`, `distinct_reporters`.
- **Thống kê bản đồ**: chỉ tính đóng góp có ô đồng ý thống kê riêng, gắn được với một chiến dịch đã duyệt (`known_campaign*`, độ tin cậy ≥ 0,5, không phải stub), có tỉnh/thành và mã người báo cáo. Mã người báo cáo là SHA-256 của token ngẫu nhiên trong trình duyệt (kèm pepper nếu cấu hình), không dùng IP, không gắn tài khoản. Tỉnh/thành dưới 5 người báo cáo khác nhau thì mọi số bị ẩn ngay ở backend. Rủi ro đã biết: hai kỳ lồng nhau (7 và 30 ngày) cho phép suy ra phần chênh của nhóm nhỏ bằng phép trừ. MVP chấp nhận rủi ro này.

### 8.3. Mô hình, nhà cung cấp và dữ liệu gửi đi

Cấu hình bản deploy (`render.yaml`): `AI_MODE=real`, `AI_PROVIDER=openrouter`, `AI_FALLBACK_PROVIDER=openrouter`.

| Bên nhận | Dùng cho | Dữ liệu gửi tới | Điều kiện và giới hạn |
|---|---|---|---|
| OpenRouter, `google/gemini-3.1-flash-lite` (chính) | Trích xuất, phân loại, trợ lý | **Văn bản người dùng gửi (chưa che PII)** và ảnh đã nén lại JPEG (**không che gì trên ảnh**). Với trợ lý: câu hỏi (chưa che) và ngữ cảnh đã che PII | Mỗi yêu cầu bật `zdr=true`, `data_collection=deny`, `require_parameters=true`. Không có endpoint ZDR thì yêu cầu thất bại, không chuyển sang nơi khác. Endpoint ZDR của mô hình chính hiện chỉ có qua Google |
| OpenRouter, `mistralai/mistral-small-3.2-24b-instruct` (dự phòng) | Như trên khi mô hình chính lỗi | Như trên | Cùng ràng buộc ZDR. Endpoint ZDR cụ thể của mô hình này chưa kiểm chứng |
| Voyage AI, `voyage-4-lite` | Embedding để so khớp chiến dịch | **Chỉ văn bản mô tả kịch bản đã che số.** Không gửi ảnh, thực thể hay văn bản gốc | Điều khoản dùng dữ liệu để huấn luyện của Voyage **chưa kiểm chứng**. Tài khoản đã opt-out theo xác nhận của người phụ trách, nhưng opt-out chỉ áp dụng cho nội dung gửi sau thời điểm đó |

Văn bản chưa che được gửi tới mô hình sinh vì pipeline cần giữ thực thể của kẻ lừa đảo để tra Blocklist. PII được che sau bước trích xuất, trước khi lưu hoặc trả kết quả. Bộ che dựa trên regex nên có thể sót (xem `docs/AI_DESIGN.md` mục 6). Gemini AI Studio **không** dùng cho nội dung thật.

### 8.4. Quyền riêng tư và lưu trữ

- Ảnh gốc ở bucket Supabase private, truy cập bằng signed URL 300 giây. `report_id` là UUID4, không có endpoint liệt kê báo cáo.
- Báo cáo và ảnh hết hạn sau 30 ngày. Việc xóa do `backend/scripts/purge_expired.py` thực hiện (có `--dry-run`) và **chạy tay**, chưa có lịch tự động.
- Log chỉ có mã request, trạng thái và thời lượng. Không ghi nội dung request hay văn bản OCR.
- Lịch sử trợ lý lưu bản đã che PII. **Chưa có chính sách retention cho lịch sử chat.**
- **Chưa quyết định:** có giữ bản ghi đóng góp sau khi báo cáo bị xóa hay không. Hiện `contributions.report_id` là `ON DELETE SET NULL` nên bản ghi còn lại (`docs/DATA_SCHEMA.md` mục 7).

### 8.5. Dịch vụ AWS

**Bản deploy mặc định không gọi AWS.** Nhóm đã xây `BedrockProxyProvider` (`backend/app/ai/providers/bedrock_proxy.py`) và Lambda `aegis-bedrock-proxy` (`aws/lambda_proxy/handler.py`, vùng `ap-southeast-1`, Nova Lite qua Converse API, kiểm header `x-aegis-key`) và đã smoke test ngày 30/11/2026 (kết quả do người dùng chạy và báo lại, log không lưu trong repo). Không dùng làm chính vì trên 70 mẫu dev, đường Bedrock cho JSON hợp lệ 54.3% và đúng scenario_family 34.3% (32 lượt Lambda trả HTTP 422, nguyên nhân chưa xác định), còn OpenRouter `google/gemini-3.1-flash-lite` đạt 100.0% và 82.9% (`eval/results/benchmark_20261130.md`, `eval/results/benchmark_openrouter_primary.md`; cùng prompt benchmark, không phải prompt production). Sandbox AWS không có AWS Budgets nên phía AWS không có trần chi phí riêng. Chưa xác nhận Guardrail đã gắn trên Lambda đã deploy. Việc còn lại `[HUMAN]`: tắt Function URL của Lambda (`docs/DEPLOY.md` mục 8). Sandbox AWS hết hạn 15/12/2026.

### 8.6. Kết quả eval cuối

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

---

## 9. Khai báo nguồn dữ liệu và giấy phép

**Dữ liệu cá nhân thật: không dùng.** Mọi dữ liệu dưới đây là dữ liệu giả lập do nhóm tự tạo, gắn `is_sample=true`. Domain dùng TLD `.example`, số điện thoại dạng `0900000xxx`, số tài khoản 12 chữ số bắt đầu `9999`.

| Dữ liệu | Số lượng | Cách tạo | Đường dẫn |
|---|---|---|---|
| Nhóm kịch bản | 8 | Người phụ trách dữ liệu soạn | `data/sample/campaigns/taxonomy.json` |
| Chiến dịch đã duyệt | 8 | Người phụ trách dữ liệu soạn | `data/sample/campaigns/campaigns.sample.json` |
| Thực thể Blocklist | 28 | Người phụ trách dữ liệu soạn | `data/sample/campaigns/blocklist_entities.sample.json` |
| Mẫu eval | 100 (dev 70, test 30) | Người phụ trách dữ liệu viết và gán nhãn, LLM không sinh mẫu | `data/sample/eval/{dev,test}/` |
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
- **Công cụ AI khi phát triển:** nhóm dùng trợ lý lập trình AI **Kiro** để viết mã, kiểm thử và tài liệu theo quy trình trong `.kiro/steering/kiro.md` và `docs/tasks/TASKS.md`. Mọi thay đổi đi qua pull request và CI. Bài kiến thức do tác tử AI soạn và người phụ trách duyệt. Repo không ghi nhận công cụ AI nào khác. `[HUMAN]` cần rà lại mục này.
- **AI chạy trong sản phẩm:** OpenRouter (Gemini 3.1 Flash Lite, Mistral Small 3.2) và Voyage AI, xem mục 8.3.

## 11. Phạm vi MVP và Post-MVP

**Có trong MVP:** phân tích văn bản và nhiều ảnh, tra cứu Blocklist (khớp chính xác), Ổ dịch (danh sách, chi tiết, bản đồ cấp tỉnh/thành, kiến thức), trợ lý có căn cứ, đóng góp dữ liệu ẩn danh.

**Chưa có, thuộc Post-MVP (hướng phát triển):** Operator Dashboard, hàng chờ duyệt (`pending_review`), duyệt hoặc từ chối đóng góp, quy trình kiểm duyệt thủ công, theo dõi cảnh báo (bảng `alerts` có trong schema nhưng chưa có API hay giao diện), phân cụm đóng góp, bộ lọc Ổ dịch theo trạng thái.

Chiến dịch trong bản demo là dữ liệu mẫu nạp từ seed, không phải kết quả của một quy trình xác minh. Đóng góp của người dùng không tự thành chiến dịch. Nguồn: `docs/tasks/TASKS.md` mục 0, `docs/USER_FLOWS.md`.

## 12. Giới hạn đã biết

- **Eval nhỏ và giả lập.** Tập test 30 mẫu, dữ liệu do nhóm tự tạo, ảnh là ảnh dựng sạch. Chưa có số đo trên dữ liệu thật hay ảnh chụp thật. Ngưỡng đối chiếu chọn từ dev nên số trên dev lạc quan hơn thực tế.
- **Nhận diện biến thể campaign đang tắt** (`variant_enabled=False`, `backend/app/ai/decision/config.py`), nên trạng thái `known_campaign_variant` hiện không ra.
- **Chưa đo** tỉ lệ thành công của prompt injection, chi phí token thật, tải đồng thời và độ trễ dưới tải thật.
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
eval/            Công cụ đánh giá AI và sinh dữ liệu; results/ chứa kết quả đã chạy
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
| `.kiro/steering/kiro.md` | Quy tắc chung, từ vựng chuẩn, quyết định đã chốt |
| `docs/tasks/TASKS.md`, [`docs/GITHUB_WORKFLOW.md`](docs/GITHUB_WORKFLOW.md) | Task và quy trình làm việc |
