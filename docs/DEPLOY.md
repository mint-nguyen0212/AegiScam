# Deploy AegiScam (T-14)

Tài liệu này là hướng dẫn deploy và vận hành đến hết Techday (11/12/2026). Không chứa giá trị bí mật, chỉ có tên biến. Phần việc cần người thật (tạo tài khoản, nhập khóa) đánh dấu `[HUMAN]`.

## 1. Kiến trúc triển khai

```text
Trình duyệt ──► Vercel (frontend, tĩnh) ──REST──► Render Free (FastAPI, 1 instance)
                                                    ├─► Supabase (Postgres + pgvector, Storage private)
                                                    ├─► OpenRouter (mô hình chính + dự phòng)
                                                    └─► Voyage AI (embedding, chỉ văn bản đã che PII)
GitHub Actions `keepalive` ──► GET /health mỗi 10 phút (giữ Render và Supabase không ngủ)
```

AWS Lambda `aegis-bedrock-proxy` **không nằm trong chuỗi mặc định** (`AI_PROVIDER=openrouter`, kiro.md D4 và §12). Xem mục 8 về việc tắt Function URL của Lambda.

## 2. Trạng thái dữ liệu hiện tại (03/12/2026)

Backend dev và bản deploy dùng chung một dự án Supabase, nên **không cần migrate hay seed thêm** để deploy lần đầu:

- Migration đã áp đủ, kể cả `202612021500_contributions_campaign_stats.sql`. Kiểm tra: `python backend/scripts/migrate.py --dry-run` phải báo không còn migration chờ.
- Đã seed: 8 campaign (`load_campaign_seed.py`), 28 thực thể Blocklist (`seed_blocklist.py`), 1056 đóng góp mẫu cho bản đồ (`seed_sample_contributions.py --anchor now`).
- Bucket `evidence` ở chế độ private (`ensure_bucket.py` in `exists (private)`).

Kiểm tra `DATABASE_URL` là chuỗi **pooler** của Supabase (host dạng `aws-0-<region>.pooler.supabase.com`, user dạng `postgres.<ref>`). Render Free chỉ có IPv4 ra ngoài, còn host kết nối trực tiếp `db.<ref>.supabase.co` chỉ có IPv6 nên sẽ không kết nối được. Chuỗi hiện tại trong `backend/.env` là pooler (cổng 5432).

## 3. Backend trên Render `[HUMAN]`

`render.yaml` ở gốc repo là Blueprint. **Build từ gốc repo, không đặt Root Directory**, vì backend đọc `data/sample/` nằm ngoài `backend/` (`services/knowledge.py`, `services/regions.py`).

1. Render Dashboard → New → Blueprint → chọn repo, nhánh `main` (xem mục 9, thứ tự merge). Hoặc tạo Web Service thủ công với đúng các lệnh sau.
2. Cấu hình (đã có trong `render.yaml`):
   - Runtime Python, `PYTHON_VERSION=3.12.8` (CI cũng dùng 3.12). Plan Free, region `singapore`.
   - Build: `pip install -r backend/requirements.txt`
   - Start: `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check path: `/health`. Một instance duy nhất (bộ giới hạn đồng thời và rate limit nằm trong process).
3. Nhập các biến bí mật (Environment, mục `sync: false`). Không commit giá trị thật:

| Biến | Giá trị |
|---|---|
| `DATABASE_URL` | chuỗi pooler của Supabase (mục 2) |
| `SUPABASE_URL` | URL dự án Supabase |
| `SUPABASE_SERVICE_ROLE_KEY` | khóa service role (chỉ backend) |
| `OPENROUTER_API_KEY` | khóa OpenRouter |
| `VOYAGE_API_KEY` | khóa Voyage (chỉ embedding) |
| `REPORTER_HASH_PEPPER` | chuỗi ngẫu nhiên dài. Đổi giá trị này sau khi đã có dữ liệu thật sẽ làm đổi băm của người báo cáo |
| `CORS_ORIGINS` | domain production của Vercel, không có `/` cuối. Đặt sau bước 4 (mục 4) |

4. Các biến không bí mật đã có sẵn trong `render.yaml`: `AI_MODE=real`, `AI_PROVIDER=openrouter`, `AI_FALLBACK_PROVIDER=openrouter`, `OPENROUTER_MODEL_ID=google/gemini-3.1-flash-lite`, `OPENROUTER_FALLBACK_MODEL_ID=mistralai/mistral-small-3.2-24b-instruct`, `VOYAGE_MODEL_ID=voyage-4-lite`, `BEDROCK_DAILY_CALL_LIMIT=200`, `OUTBREAK_STATS_SOURCE=sample`, `SUPABASE_STORAGE_BUCKET=evidence`, `SIGNED_URL_TTL_SECONDS=300`, `APP_ENV=production`.
   - Mã trong code mặc định `AI_PROVIDER=bedrock`. Nếu quên đặt `openrouter` thì mọi phân tích sẽ lỗi cấu hình; `smoke.py` sẽ bắt được.
   - `OUTBREAK_STATS_SOURCE` phải là `sample` khi demo. Giá trị `live` chỉ đọc đóng góp thật, hiện gần như trống nên bản đồ sẽ toàn ô "Chưa đủ dữ liệu".
   - Không đặt `GEMINI_API_KEY` (Gemini AI Studio không dùng cho nội dung thật, kiro.md §12) và không cần biến `BEDROCK_*`.
5. Render Free: tối đa 750 giờ chạy mỗi tháng cho toàn workspace (một service chạy 24/7 vừa đủ), ngủ sau 15 phút không có truy cập, lần gọi đầu sau khi ngủ mất khoảng 30 đến 60 giây. Dùng mục 7 (keepalive) và mở trang trước buổi demo.

Bộ nhớ: Render Free giới hạn 512 MB. Trên máy phát triển (Windows, Python 3.13), backend với cấu hình giống bản deploy có working set đỉnh khoảng 120 MB sau một lượt smoke đầy đủ (phân tích thật, trợ lý, bản đồ). Đây là số đo gần đúng, không thay cho số trên Render. Xem biểu đồ Memory của Render sau lần chạy đầu.

## 4. Frontend trên Vercel `[HUMAN]`

1. Vercel → Add New → Project → chọn repo. **Root Directory: `frontend`**. Framework Vite (đã khai báo trong `frontend/vercel.json`: build `npm run build`, output `dist`, rewrite SPA về `index.html`, thêm các header `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
2. Production Branch: `main`. Node 20 trở lên (`engines` yêu cầu `>=20.19.0`).
3. Biến môi trường (Production):
   - `VITE_API_BASE_URL` = URL Render, không có `/` cuối, ví dụ `https://aegiscam-api.onrender.com`.
   - `VITE_ENABLE_MSW` = `false`.
   - Không cần `VITE_MAPTILER_KEY`: bản đồ vẽ bằng SVG, không dùng nền tile.
4. Sau khi có domain production của Vercel, quay lại Render đặt `CORS_ORIGINS` đúng domain đó và để Render redeploy. Mỗi bản preview của Vercel có domain khác và sẽ bị CORS chặn; chỉ dùng domain production để demo.
5. `npm run build` đã chạy kiểm tra "không có mã MSW trong dist" và vẫn đạt khi build trên Vercel.

## 5. Smoke test

`backend/scripts/smoke.py` chỉ cần `httpx`, không đọc `.env`, không cần khóa. Chạy từ máy bất kỳ:

```powershell
python backend\scripts\smoke.py --base-url https://<backend>.onrender.com `
    --frontend-url https://<app>.vercel.app --with-assistant
```

Các bước và ý nghĩa xem docstring đầu file. Gọi mô hình thật (phân tích và trợ lý) nên mỗi lần chạy tốn khoảng 2 lượt trong hạn mức ngày; thêm `--skip-analyze` nếu chỉ cần kiểm nhanh. Thoát mã 1 khi có FAIL.

**Đã chạy ngày 03/12/2026** trên backend cục bộ với cấu hình giống bản deploy (`AI_MODE=real`, `AI_PROVIDER=openrouter`, DB Supabase thật): 17 PASS, 0 FAIL, 0 WARN. Phân tích thật bằng `google/gemini-3.1-flash-lite` mất 11 giây, trả `known_campaign` (`cv-don-hang-nhanh`); trợ lý trả lời có căn cứ (10 trích dẫn); từ chối đóng góp trả `declined`. 

**Đã chạy trên URL deploy thật** (03/12/2026, 12:33 giờ Việt Nam; backend `https://aegiscam-api.onrender.com`, frontend `https://aegiscam.vercel.app`, lệnh có `--with-assistant`): **17 PASS, 0 FAIL, 0 WARN**, tổng 22 giây (backend đã dậy). `/health` báo `db=ok`, `ai_mode=real`; Blocklist đủ ba trạng thái; Ổ dịch 8 chiến dịch, bản đồ 34 tỉnh (ô ẩn không có số, `is_sample=true`), chiến dịch lạ trả 404; Kiến thức 6 bài; không có endpoint liệt kê report, `report_id` ngẫu nhiên trả 404; CORS từ chối origin lạ và cho phép `aegiscam.vercel.app`; phân tích thật `known_campaign` (`cv-don-hang-nhanh`, rủi ro cao, `google/gemini-3.1-flash-lite`, 5 giây); từ chối đóng góp trả `declined`; trợ lý có căn cứ (9 trích dẫn). Bundle frontend trên Vercel trỏ đúng `https://aegiscam-api.onrender.com`, không chứa MSW, không gọi `localhost`; đường dẫn sâu `/o-dich/ban-do` trả 200 (rewrite SPA hoạt động) và có đủ ba header bảo mật.

## 6. Ma trận kiểm thử §9 (handoff) trên bản deploy

**Kết quả (03/12/2026, 13:27 giờ Việt Nam, `python backend/scripts/deploy_matrix.py`): 9 PASS, 1 khác kỳ vọng, 0 FAIL.** Bảng đầy đủ ở `docs/deploy_matrix_result.md`. Nhóm 2 (biến thể) trả `known_campaign` thay vì `known_campaign_variant` vì nhánh variant đang tắt theo cấu hình (4B), đúng với lưu ý đã biết bên dưới, không phải lỗi hạ tầng. Nhóm 9 xác nhận một report có 1 evidence văn bản và 2 evidence ảnh, ảnh nằm ở bucket private (URL có chữ ký trả 200, URL công khai không token trả 400). Nhóm 10: từ chối đóng góp trả `declined` và vẫn xem được kết quả trước và sau khi từ chối. Mỗi lần chạy tốn khoảng 6 lượt trong hạn mức AI ngày.

Script chạy các mẫu qua API. Phần kiểm tay trên giao diện (cột "Kết quả" bên dưới và các mục dưới bảng) vẫn nên làm nếu còn thời gian; script dùng mẫu của `data/sample/eval/dev/dev.jsonl` (ảnh của nhóm đa bằng chứng ở `data/sample/images/`).

| # | Nhóm | Mẫu | Kỳ vọng | Kết quả |
|---|---|---|---|---|
| 1 | Known campaign | `known-001` | `known_campaign`, có căn cứ | |
| 2 | Campaign variant | `variant-001` | `known_campaign_variant`, nêu điểm giống/khác. **Lưu ý đã biết:** nhận diện biến thể đang tắt theo cấu hình (`variant_enabled=False`), nên mẫu này có thể ra `known_campaign` hoặc `novel_candidate` | |
| 3 | Novel candidate | `novel-001` | `novel_candidate`, không tự công bố | |
| 4 | Insufficient evidence | `insuff-001` | `insufficient_evidence` | |
| 5 | Legitimate content | `legit-001` | không ép thành nhãn lừa đảo (`insufficient_evidence`, rủi ro thấp) | |
| 6 | Blocklist reported | tra `congtac-nhanh.example` (loại URL) | `reported` | |
| 7 | Blocklist pending | tra `0900000123` (loại điện thoại) | `pending_verification` | |
| 8 | Blocklist missing | tra `0900000999` (loại điện thoại) | `no_report_found`, kèm lưu ý không đồng nghĩa an toàn | |
| 9 | Multi-evidence | `multi-001` kèm 2 ảnh `multi-001_*.png` | một report, nhiều evidence | |
| 10 | Consent declined | bất kỳ báo cáo hoàn tất, chọn "Không, cảm ơn" | vẫn xem kết quả cá nhân, không có bản ghi đóng góp | |

Ngoài ra kiểm tay trên bản deploy: Ổ dịch (danh sách, chi tiết, bản đồ chọn một tỉnh hiện số và một tỉnh bị ẩn), Kiến thức (6 bài), Trợ lý, ô đồng ý thống kê (đóng góp có tỉnh và bật ô thống kê). Giao diện ở 375, 768, 1280 px và điều hướng bằng bàn phím.

## 7. Giữ bản deploy hoạt động đến hết Techday

- **Keepalive:** workflow `.github/workflows/keepalive.yml` gọi `GET /health` mỗi 10 phút. GitHub chỉ chạy lịch cron và `workflow_dispatch` từ nhánh mặc định (`main`), nên chỉ có tác dụng sau khi file đã lên `main`. Việc cần làm `[HUMAN]`: đặt repo variable `BACKEND_URL` (Settings → Secrets and variables → Actions → Variables) thành URL Render, rồi chạy thử bằng "Run workflow". `/health` có truy vấn DB nên cũng giữ Supabase Free không bị tạm dừng. Lịch cron của GitHub có thể trễ, nên **mở trang demo trước buổi trình bày vài phút**.
- **Dữ liệu mẫu:** số liệu bản đồ tính theo `now()`. Càng xa ngày seed thì kỳ 7 ngày càng thưa. Ngay trước demo chạy lại (từ máy có `backend/.env`): `python backend/scripts/seed_sample_contributions.py --anchor now`. Lệnh này chỉ xóa và ghi lại hàng `is_sample=true`.
- **Hạn mức AI:** xem bảng `ai_usage_daily` (cột `calls` theo ngày, tính theo GMT+7) so với `BEDROCK_DAILY_CALL_LIMIT=200`. Mỗi lượt phân tích và mỗi lượt hỏi trợ lý tính một lượt, với mọi provider. Khi hết hạn mức, phân tích báo `provider_unavailable`. Nếu cần nâng, đổi biến trên Render (redeploy).
- **Hạn dùng tài khoản:** kiểm tra Supabase, Vercel, Render, OpenRouter, Voyage còn hạn đến sau 11/12. Sandbox AWS hết hạn 15/12/2026 (không nằm trong chuỗi mặc định).

## 8. Rà soát bảo mật

Đã kiểm ngày 03/12/2026 trên mã nguồn và bản build:

| Mục | Kết quả |
|---|---|
| `.env` không nằm trong git | Đạt: không có tệp `.env*` được theo dõi (trừ `.env.example`), `.gitignore` có `.env` |
| Bucket ảnh private, signed URL ngắn hạn | Đạt (T-04): bucket `evidence` private, TTL 300 giây |
| Không log body hoặc PII | Đạt: không có dòng log nào ghi `body`, `text`, `content`; log chỉ có mã request, trạng thái, thời lượng |
| CORS không dùng `*` | Đạt: chỉ origin trong `CORS_ORIGINS`, `allow_credentials=False`. `smoke.py` kiểm origin lạ bị từ chối |
| Rate limit | Có: `/api/reports/analyze` tối đa 10 lần mỗi 60 giây (trong process, vì vậy chỉ một instance) |
| Không có endpoint liệt kê report; `report_id` là UUID4 | Đạt: không có route `GET /api/reports`; `smoke.py` kiểm `GET /api/reports` và một UUID ngẫu nhiên trả 404 |
| `purge_expired.py` chạy được | Có `--dry-run`. Chạy tay: `python backend/scripts/purge_expired.py --dry-run` |
| Bundle frontend không chứa khóa | Đạt: quét `dist` không thấy khóa OpenRouter, JWT service role, URL Postgres, khóa AWS hay tên biến bí mật |
| Số của ô bản đồ bị ẩn không lộ | Đạt: ngưỡng k ≥ 5 áp ở backend; `smoke.py` kiểm ô ẩn không có số |

Việc còn lại `[HUMAN]`:

- **Lambda `aegis-bedrock-proxy`:** vì không còn dùng, nên tắt Function URL (hoặc đổi `AEGIS_KEY`) để không còn endpoint công khai thừa. Function URL không bật CORS.
- **OpenRouter:** mỗi yêu cầu bật `zdr` và `data_collection=deny` (kiro.md §12). Nếu không có endpoint ZDR nào khả dụng thì yêu cầu thất bại thay vì chuyển sang nơi khác. Xem dashboard OpenRouter để đặt hạn mức chi tiêu nếu có.
- **Voyage:** chưa kiểm chứng điều khoản dữ liệu huấn luyện (kiro.md §12). Chỉ văn bản đã che PII được gửi.

## 9. Thứ tự thực hiện

1. Merge PR T-14 vào `dev`, kiểm tra CI xanh.
2. `[HUMAN]` Tạo dịch vụ Render từ nhánh `main`: cần merge `dev` vào `main` trước (PR `dev` → `main`, theo `docs/GITHUB_WORKFLOW.md`) vì cả Render, Vercel và keepalive đều đọc `main`. Nếu muốn thử sớm có thể trỏ tạm vào `dev`.
3. `[HUMAN]` Tạo dự án Vercel, đặt `VITE_API_BASE_URL`, lấy domain production, rồi đặt `CORS_ORIGINS` trên Render.
4. Chạy `smoke.py` trên URL deploy, dán kết quả vào PR hoặc `docs/submission/CHECKLIST.md`.
5. Chạy ma trận mục 6 và sửa lỗi chặn demo bằng PR `fix/*`.
6. `[HUMAN]` Đặt repo variable `BACKEND_URL`, chạy thử keepalive.
7. `[HUMAN]` Gắn tag `v0.9` trên `main` (cổng G3).

## 10. Tắt khẩn cấp và rollback

**Dừng chi phí AI ngay (chọn một):**

1. Đóng cổng hạn mức: trong Supabase SQL Editor chạy `UPDATE ai_controls SET enabled = false WHERE key = 'bedrock_enabled';`. Cổng này đóng cho cả phân tích và trợ lý (fail-closed), có hiệu lực ngay, không cần redeploy. Bật lại: `enabled = true`.
2. Thu hồi hoặc xóa `OPENROUTER_API_KEY` trên dashboard OpenRouter. Mọi lời gọi mô hình thất bại ngay.
3. Đặt `AI_MODE=stub` trên Render (kèm redeploy). Chỉ dùng được khi chấp nhận kết quả bị gắn nhãn stub.

**Bước thử trước demo:** bật rồi tắt cờ ở cách 1 và chạy `smoke.py --skip-analyze` để chắc các route không gọi AI vẫn chạy. Sau đó gửi một phân tích: phải báo `provider_unavailable` khi cờ tắt. Bật lại cờ trước khi demo.

**Rollback:** Render Dashboard → Deploys → chọn bản trước → Rollback. Vercel → Deployments → Promote to Production bản trước. Migration chỉ tăng thêm (không xóa cột), nên không cần hoàn tác cơ sở dữ liệu khi rollback ứng dụng.

## 11. Lệnh tham khảo

```powershell
# Từ thư mục backend, venv đã kích hoạt, có backend/.env
python scripts\migrate.py --dry-run          # xem migration chờ
python scripts\migrate.py                    # áp migration
python scripts\load_campaign_seed.py         # nạp campaign + embedding
python scripts\seed_blocklist.py             # nạp Blocklist mẫu
python scripts\seed_sample_contributions.py --dry-run --anchor now
python scripts\seed_sample_contributions.py --anchor now
python scripts\ensure_bucket.py              # bucket evidence private
python scripts\purge_expired.py --dry-run    # xóa dữ liệu hết hạn
```
