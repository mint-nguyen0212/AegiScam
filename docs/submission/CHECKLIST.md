# Checklist nộp bài AegiScam (T-15)

Cấu trúc bốn nhóm theo handoff mục 10 (`.docs/AegiScam_Phan_chia_cong_viec_MoMo_Tech_Contest.md`). Mục tiêu nộp **trước 18:00 ngày 03/12/2026** (hạn cứng 23:59:59, giờ GMT+7).

Cách đọc:

- `[x]` chỉ khi đã kiểm chứng bằng file, lệnh hoặc kết quả ghi ở dòng "Bằng chứng". Giới hạn của bằng chứng ghi cùng dòng.
- `[ ]` là chưa làm hoặc chưa kiểm chứng được. `[HUMAN]` là việc cần người thật (nhập khóa, đặt biến, quay video, nộp bài).
- Kiểm tra cục bộ chạy trên nhánh `dev` tại commit `2bbb6e2` ngày 03/12/2026. Kiểm tra trên bản deploy ghi rõ thời điểm.
- **Ma trận kiểm thử mục 9 của handoff trên bản deploy đã chạy (03/12/2026 13:27 giờ Việt Nam): 9 PASS, 1 khác kỳ vọng (nhóm biến thể, do nhánh variant tắt theo cấu hình), 0 FAIL.** Kết quả ở `docs/deploy_matrix_result.md` và `docs/DEPLOY.md` mục 6.

## Kết quả kiểm tra tổng hợp

| Kiểm tra | Kết quả | Ghi chú |
|---|---|---|
| `pytest -q -m "not bedrock and not integration"` (cwd `backend`) | 1470 passed, 2 skipped, 9 deselected | Python 3.13.1 trên máy phát triển, CI dùng 3.12 |
| `ruff check .` và `ruff format --check .` (cwd `backend`) | Sạch (174 file đã định dạng) | |
| `npm run lint`, `typecheck`, `test -- --run`, `build` (cwd `frontend`) | Đạt. 40 file test, 555 test đạt. Build kèm kiểm tra không có mã MSW trong `dist` | Chạy sau `npm ci` trong bản checkout sạch của nhánh |
| `python data/sample/eval/gen/validate_dataset.py` | PASS, 0 lỗi, 0 cảnh báo | Kiểm tra dữ liệu mẫu |
| `python backend/scripts/smoke.py --base-url https://aegiscam-api.onrender.com --frontend-url https://aegiscam.vercel.app --with-assistant` | 17 PASS, 0 FAIL, 0 WARN (03/12/2026 12:33 giờ Việt Nam) | Do trưởng nhóm chạy và báo lại. Đầu ra chưa lưu trong repo |
| `GET /health` trên API deploy (lúc soạn tài liệu) | `{"status":"ok","ai_mode":"real","db":"ok"}`. Giao diện trả HTTP 200 ở `/` và `/o-dich/ban-do` | Giao diện là SPA nên HTTP 200 chỉ cho biết trang tải được |
| Quét mẫu khóa (OpenRouter, AWS, Voyage, JWT, URL Postgres có mật khẩu) trong 486 file văn bản được theo dõi | Không thấy khóa thật. Một chuỗi khớp mẫu URL Postgres là giá trị giả trong test (`backend/tests/api/test_config.py` dòng 67) | Quét bằng regex, không thay thế gitleaks (`.github/workflows/secrets.yml`) |
| Quét mẫu khóa (OpenRouter, AWS, Voyage, JWT) trên 278 revision của mọi nhánh | 0 khớp | Mẫu URL Postgres không có trong lần quét lịch sử |

## 1. Sản phẩm

- [x] Trang chủ và điều hướng ba khu vực hoạt động. Bằng chứng: `frontend/src/routes.tsx`, `frontend/src/components/layout/navigation.ts` (Tổng quan, Phân tích, Tra cứu, Ổ dịch, Kiến thức); 555 test frontend đạt; giao diện deploy tải được. Giới hạn: chưa duyệt tay từng trang trên bản deploy (ma trận mục 6 của `docs/DEPLOY.md`, đang chạy).
- [x] Phân tích văn bản chạy end-to-end trên bản deploy. Bằng chứng: smoke test 03/12/2026, phân tích thật trả `known_campaign` trong 5 giây (mẫu `known-001`).
- [x] Phân tích **ảnh** chạy end-to-end trên bản deploy. Bằng chứng: ma trận mục 9 nhóm 9 (`multi-001`, 2 ảnh PNG): `known_campaign`, 11 giây, một report có 1 evidence văn bản và 2 evidence ảnh (`docs/deploy_matrix_result.md`).
- [x] Nhiều ảnh thuộc cùng một report. Bằng chứng: `backend/tests/api/test_reports_upload.py` (`test_three_images_create_one_report_with_ordered_evidence`, `test_six_images_are_the_maximum`), `backend/tests/api/test_reports_analysis.py` (`test_images_reach_pipeline_with_bytes_in_position_order`). Giới hạn: kiểm bằng test, chưa kiểm trên bản deploy.
- [x] Kết quả có trạng thái, giải thích, bằng chứng và khuyến nghị. Bằng chứng: `frontend/src/components/analysis/result-view.tsx` (các mục "Nội dung này đang làm gì", "Đoạn đáng ngờ trong bằng chứng", "Bạn nên làm gì", "Giới hạn của kết quả này"), `docs/contracts/examples/report_completed_known_campaign.json`, smoke test.
- [x] Tra cứu Blocklist có đủ ba trạng thái. Bằng chứng: smoke test (đủ 3 trạng thái); GET trên API deploy lúc soạn tài liệu: `congtac-nhanh.example` là `reported`, `0900000123` là `pending_verification`, `0900000999` là `no_report_found`.
- [x] Ổ dịch có danh sách và chi tiết campaign. Bằng chứng: smoke test (8 chiến dịch, bản đồ 34 tỉnh/thành, ô ẩn không có số); `backend/tests/api/test_outbreaks_api.py`; `docs/tasks/TASKS.md` T-10, T-11.
- [x] Đóng góp dữ liệu có consent rõ ràng. Bằng chứng: `frontend/src/components/contribute/contribute-section.tsx` ("Đồng ý đóng góp" và "Không, cảm ơn", ô thống kê riêng không bật sẵn), `backend/tests/ai/test_contribution_api.py`, smoke test (từ chối trả `declined`). Giới hạn: luồng từ chối trên giao diện deploy chưa chạy trực tiếp (ma trận mục 10, đang chạy).
- [x] Không công khai `novel_candidate` tự động. Bằng chứng: không có endpoint liệt kê report (`kiro.md` D7, smoke test kiểm `GET /api/reports` trả 404); API công khai chỉ trả chiến dịch `approved` (`backend/tests/ai/test_matching_matcher.py` `test_draft_campaign_is_never_returned`, `backend/tests/db/test_campaign_repository.py`); MVP không có đường tạo chiến dịch từ đóng góp (`kiro.md` nguyên tắc 14, `docs/tasks/TASKS.md` mục 0; chưa có test riêng cho khẳng định này); giao diện ghi "chưa công khai" cho ứng viên mới.
- [x] Dữ liệu demo gắn nhãn "Dữ liệu mẫu". Bằng chứng: `is_sample=true` trong phản hồi API deploy (Blocklist, bản đồ, đã kiểm lúc soạn tài liệu); `frontend/src/components/feedback/badges.tsx`, `site-footer.tsx`; tiêu đề chiến dịch có "(dữ liệu mẫu)".
- [x] Loading, empty, error states không bị bỏ trống. Bằng chứng: `frontend/src/components/feedback/states.tsx`; `frontend/src/pages/report-page.tsx`, `outbreak-map-page.tsx` (đủ trạng thái đang tải, lỗi, rỗng, quá thời gian); test frontend đạt. Giới hạn: kiểm bằng đọc mã và test, chưa duyệt tay mọi trạng thái trên bản deploy.
- [ ] Link demo và API hoạt động ổn định. Hiện: `/health` trả `ok`, smoke 17 PASS lúc 12:33. Chưa đủ để tick vì (a) `keepalive` chưa kích hoạt nên Render vẫn ngủ sau 15 phút (`[HUMAN]` đặt `BACKEND_URL`), (b) chưa mở từ thiết bị khác (mục 4).

## 2. AI/Data

- [x] JSON output được validate bằng Pydantic. Bằng chứng: `backend/app/ai/extraction/schema.py`, `extract.py`; `eval/results/final_test.md` (JSON đúng schema ở lượt gọi đầu 100.0% trên 30 mẫu có gọi mô hình); sai schema thử lại tối đa 2 lần rồi trả `insufficient_evidence` (`docs/submission/README_AI_SECTION.md` mục 2).
- [x] Có test known, variant, novel, insufficient, legitimate. Bằng chứng: `backend/tests/ai/test_decision_rules.py`; mẫu eval trong `data/sample/eval/{dev,test}/` (dev 70, test 30, 10 nhóm); `eval/results/final_test.md`; `docs/contracts/examples/analysis_*.json`. Giới hạn: nhánh nhận diện biến thể đang tắt (`variant_enabled=False`), nhóm campaign_variant đúng 0.0% trên 3 mẫu test.
- [x] Không dùng similarity thấp làm bằng chứng duy nhất để kết luận lừa đảo mới. Bằng chứng: `backend/app/ai/decision/rules.py` (`novel_candidate` cần ít nhất 2 chỉ báo); `backend/tests/ai/test_decision_rules.py` (`test_two_indicators_without_candidates_is_novel_candidate`, `test_no_approved_candidate_never_gives_known_status`).
- [x] Blocklist exact lookup không gọi LLM. Bằng chứng: `backend/app/services/entity_lookup.py`; `backend/tests/api/test_blocklist_api.py` (`test_endpoint_makes_no_network_calls`, chặn mọi kết nối ra ngoài loopback); `backend/tests/api/test_blocklist_entity_lookup.py`.
- [x] Có che PII trước khi dùng cho thống kê và hiển thị. Bằng chứng: `backend/app/ai/privacy/pii.py`; `backend/tests/ai/test_privacy_pii.py`, `test_privacy_corpus.py`, `test_contribution_privacy.py`. Giới hạn: bộ che dựa trên regex nên có thể sót, ảnh gửi tới mô hình không được che (`docs/AI_DESIGN.md` mục 6).
- [x] Có mô tả giới hạn và sai số của AI. Bằng chứng: `README.md` mục 8.6 và 12; `docs/submission/README_AI_SECTION.md` mục 10 và 11; `eval/results/final_test.md` (n=30 giả lập, khoảng tin cậy 95% của analysis_status 66.4% đến 92.7%).

## 3. Bảo mật và tuân thủ

- [x] Không lộ API key và secret. Bằng chứng: không có `.env*` được theo dõi trừ `.env.example` (`git ls-files`); quét mẫu khóa trên 486 file và 278 revision không thấy khóa thật (bảng đầu file); `docs/DEPLOY.md` mục 8 (quét bundle `dist` không thấy khóa); workflow gitleaks `.github/workflows/secrets.yml`. Giới hạn: quét bằng regex, `[HUMAN]` xem kết quả gitleaks trên GitHub trước khi nộp.
- [x] Ảnh gốc lưu private. Bằng chứng: bucket `evidence` ở chế độ private (`ensure_bucket.py` báo `exists (private)`, `docs/DEPLOY.md` mục 2), signed URL 300 giây (`SIGNED_URL_TTL_SECONDS`, `render.yaml`). Giới hạn: không tự kiểm tra lại bucket trên Supabase trong lần soạn tài liệu này.
- [x] README ghi nguồn, giấy phép, phạm vi sử dụng dữ liệu. Bằng chứng: `README.md` mục 9 (dữ liệu giả lập tự tạo; GeoJSON của Nguyễn Duy Liêm kèm trích dẫn và nêu rõ không có file giấy phép chính thức; font; thư viện), `data/sample/README.md`, `data/sample/geo/README.md`.
- [x] README khai báo tài sản có sẵn và công cụ AI. Bằng chứng: `README.md` mục 10 (git bắt đầu 27/11/2026; trợ lý lập trình AI Kiro; OpenRouter và Voyage trong sản phẩm).
- [ ] `[HUMAN]` Trưởng nhóm xác nhận nội dung `README.md` mục 10 (tài sản có sẵn, công cụ AI) và quyền dùng logo `frontend/assets/logo/aegiscam_logo.svg` (nguồn gốc chưa ghi trong repo).
- [x] Không dùng dữ liệu cá nhân thật nếu không có căn cứ cho phép. Bằng chứng: toàn bộ dữ liệu là giả lập (domain `.example`, số điện thoại `0900000xxx`, tài khoản bắt đầu `9999`), `python data/sample/eval/gen/validate_dataset.py` PASS, `data/sample/README.md`. Giới hạn: kiểm quy ước định dạng, không phải rà từng câu chữ.
- [x] Không còn dữ liệu nhạy cảm trong log và repository. Bằng chứng: log chỉ có mã request, trạng thái, thời lượng (`backend/README.md`, `docs/DEPLOY.md` mục 8, `backend/tests/ai/test_privacy_logging.py`); quét repository và lịch sử git (bảng đầu file); `.playwright-mcp/` không được theo dõi bởi git.
- [ ] `[HUMAN]` Tắt Function URL của Lambda `aegis-bedrock-proxy` hoặc đổi `AEGIS_KEY` (không còn dùng, `docs/DEPLOY.md` mục 8).
- [ ] `[HUMAN]` Kiểm chứng điều khoản huấn luyện dữ liệu của Voyage AI và đặt hạn mức chi tiêu OpenRouter (`.kiro/steering/kiro.md` mục 12; `docs/DEPLOY.md` mục 8).

## 4. Hồ sơ dự thi

- [ ] `[HUMAN]` Mã nguồn theo đúng yêu cầu đề. Lý do: đề và thể lệ chính thức (định dạng, giới hạn tệp nộp, có yêu cầu video hay không) không có trong repo, chỉ có bản tóm tắt trong handoff. Trưởng nhóm đối chiếu với `techday.momo.vn`.
- [x] README hướng dẫn cài đặt, chạy, kiến trúc, dữ liệu và tài sản có sẵn. Bằng chứng: `README.md` (mục 4, 5, 9, 10). Giới hạn: lệnh frontend đã chạy trong bản checkout sạch (`npm ci`, lint, typecheck, test, build). Lệnh backend: xem dòng kế tiếp.
- [ ] Hướng dẫn backend chạy được trên máy sạch từ đầu đến cuối (venv mới, migrate, seed, chạy server) trên một dự án Supabase mới. Chưa thử phần cần DB: cần dự án Supabase riêng và khóa (`[HUMAN]`). Đã kiểm: tạo venv mới, `pip install -r requirements.txt` thành công và `pytest -q -m "not bedrock and not integration"` đạt 1470 passed, 2 skipped, 9 deselected (Python 3.13.1). Đã kiểm không cần DB: `--help` của `migrate.py`, `--dry-run` của `load_campaign_seed.py` (8 campaign, 8 vector, `voyage-4-lite`, 1024 chiều), `seed_blocklist.py` (28 dòng) và `seed_sample_contributions.py`.
- [ ] `[HUMAN]` Slide thuyết trình. Có sẵn dàn ý kỹ thuật `docs/submission/SLIDES_TECH_OUTLINE.md` và hỏi đáp `docs/submission/QA_PREP.md`. Chưa có dàn ý sản phẩm và chưa có file slide.
- [ ] `[HUMAN]` Video demo (nếu đề yêu cầu, chưa đối chiếu). Kịch bản: `docs/DEMO_SCRIPT.md`. Chưa quay.
- [ ] `[HUMAN]` Link demo được kiểm tra từ thiết bị hoặc tài khoản khác (`https://aegiscam.vercel.app`, `https://aegiscam-api.onrender.com`).
- [ ] `[HUMAN]` Trưởng nhóm xác nhận đã tải lên đúng phiên bản cuối (tag `v1.0-submission`).
- [ ] `[HUMAN]` Nộp bài trước 18:00 ngày 03/12/2026 (hạn cứng 23:59:59). Lưu ảnh chụp hoặc email xác nhận.

## 5. Phát hành và vận hành (task T-14, T-15)

- [x] Deploy chạy và smoke test đạt. Bằng chứng: 17 PASS, 0 FAIL, 0 WARN (bảng đầu file); `render.yaml`, `frontend/vercel.json`, `docs/DEPLOY.md`.
- [x] Ma trận kiểm thử mục 9 của handoff trên bản deploy. Bằng chứng: `docs/deploy_matrix_result.md` (9 PASS, 1 khác kỳ vọng, 0 FAIL; nhóm biến thể trả `known_campaign` vì nhánh variant tắt, đã ghi trong `docs/AI_DESIGN.md` mục 7.4).
- [ ] `[HUMAN]` Gắn tag `v0.9` trên `main` (chưa có).
- [ ] `[HUMAN]` Merge PR `dev` vào `main` sau smoke test, rồi gắn tag `v1.0-submission` (chưa có). Không thay đổi `main` sau tag trừ khi sửa lỗi nghiêm trọng đã thỏa thuận.
- [ ] `[HUMAN]` Đặt repo variable `BACKEND_URL` (Settings, Secrets and variables, Actions, Variables) và chạy thử workflow `keepalive`. Workflow chỉ chạy từ nhánh `main`.
- [ ] `[HUMAN]` Kiểm tra hạn tài khoản Supabase, Vercel, Render, OpenRouter, Voyage còn hiệu lực đến sau 11/12/2026 (chung kết). Sandbox AWS hết hạn 15/12/2026.
- [x] Sửa `.env.example`: đã xóa dòng `OPENROUTER_MODEL_ID` trùng (đang chờ PR này merge).

## Việc còn lại trước 18:00 (theo ưu tiên)

| # | Việc | Ai | Ghi chú |
|---|---|---|---|
| 1 | Xem kết quả ma trận mục 9 (đã chạy) và quyết định có chụp thêm ảnh giao diện làm bằng chứng | Trưởng nhóm | Không chặn nộp bài |
| 2 | Mở và merge PR hồ sơ T-15 (3 file: `README.md`, `docs/DEMO_SCRIPT.md`, `docs/submission/CHECKLIST.md`) vào `dev` | Trưởng nhóm | Cổng review vùng chung; sau đó cập nhật dòng ma trận ở trên |
| 3 | Đối chiếu đề và thể lệ chính thức: định dạng, giới hạn tệp, yêu cầu video và slide | Trưởng nhóm | Quyết định phải quay video và slide ở mức nào |
| 4 | Xác nhận khai báo: quyền dùng logo, tài sản có sẵn, công cụ AI (`README.md` mục 9 và 10) | Trưởng nhóm | Nếu logo không rõ nguồn, thay hoặc ghi rõ trong README trước khi gắn tag |
| 5 | Quay video demo theo `docs/DEMO_SCRIPT.md`, soạn slide | Trưởng nhóm | Chạy thử `multi-001` trước khi quay |
| 6 | Merge `dev` vào `main`, gắn tag `v0.9`, chạy lại smoke test trên bản deploy từ `main` | Trưởng nhóm | |
| 7 | Đặt `BACKEND_URL`, chạy thử `keepalive` | Trưởng nhóm | Chỉ có tác dụng khi workflow đã nằm trên `main` |
| 8 | Mở link demo từ thiết bị khác, kiểm tra không có lỗi CORS | Trưởng nhóm | |
| 9 | Gắn tag `v1.0-submission`, tải bài lên, nộp **trước 18:00**, lưu xác nhận | Trưởng nhóm | Hạn cứng 23:59:59, không sửa được sau khi nộp |
| 10 | Sau khi nộp: tắt Function URL của Lambda, kiểm tra hạn tài khoản, sửa `.env.example`, kiểm điều khoản Voyage | Trưởng nhóm | Không chặn việc nộp bài |
