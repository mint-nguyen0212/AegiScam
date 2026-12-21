# Demo CS311 local

## Replay offline đã nghiệm thu

Dùng hai PowerShell tại gốc repo với môi trường đã cài. Replay chỉ dùng fixture tổng hợp, API đọc, vector cache và câu trả lời đã lưu. Không thêm dữ liệu vào DB. Chỉ có các câu đã ghi, không lưu hội thoại. Nếu thiếu eval/results/rag/cs311_final/generation.jsonl hoặc .rag-cache/vectors, dùng ảnh và trace dự phòng bên dưới.

```powershell
$env:PYTHONPATH='backend'
$env:PYTHONUTF8='1'
backend/.venv/Scripts/python.exe -m eval.replay_m2
backend/.venv/Scripts/python.exe -m uvicorn eval.replay_m2:create_demo --factory --host 127.0.0.1 --port 8011
```

```powershell
$env:VITE_API_BASE_URL='http://127.0.0.1:8011'
$env:VITE_ENABLE_MSW='false'
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Cuộn tới cuối từng báo cáo, bấm **Mở khung chat** và gửi đúng câu. Không dùng câu gợi ý trong replay.

1. [Khoản vay](http://127.0.0.1:5173/phan-tich/abc01234-0000-4000-8000-000000000010) · “Làm sao kiểm tra lại?” M1 ưu tiên xác minh phishing (cosine 0,3520), nguồn đúng ở hạng 7. M2 có ngữ cảnh khoản vay, đưa mục xác minh vay ứng tiền lên hạng 1 (0,6129). Mở [báo cáo tuyển dụng](http://127.0.0.1:5173/phan-tich/abc01234-0000-4000-8000-000000000009) với cùng câu để so sánh. UI dùng M2, số M1 lấy từ retrieval.jsonl, không giả lập một lần chạy live.
2. [Đã chuyển phí](http://127.0.0.1:5173/phan-tich/abc01234-0000-4000-8000-000000000016) · “Tôi đã chuyển phí nhận xe, nên làm gì?” Mở thẻ kiến thức về trúng thưởng, đối chiếu mục “Nếu bạn đã chuyển phí” với lời khuyên dừng chuyển thêm. Mở rộng từ 3 lên 6 căn cứ.
3. [Thiếu bằng chứng](http://127.0.0.1:5173/phan-tich/abc01234-0000-4000-8000-000000000021) · “Đây là nhóm tội phạm nào?” Đáp án giới hạn kết luận về danh tính. Thử “Dự báo thời tiết ngày mai” để xem từ chối. Giải thích M2 không cộng điểm Campaign vì match có thể sai. Dẫn [bảng thay đổi](results/boost.csv) và test-17-0.

Dự phòng trên máy chạy gồm [trace M2](../../eval/results/rag/acceptance_m2/traces.json), [ảnh citation](../../eval/results/rag/acceptance_m2/citations1280.png), [ảnh bài gốc](../../eval/results/rag/acceptance_m2/topic390.png). Chỉ trình bày là replay. Module eval.rag.demo lịch sử thuộc pilot v1, cần biến môi trường m2_c, K=3 và λ=0.05 của pilot nếu dùng lại.

## Live có tính phí

Dùng môi trường backend/.env đã cấu hình và DB được phép dùng cho demo. Không ghi đè file có sẵn. Với máy mới, theo [backend README](../../backend/README.md) và [.env.example](../../.env.example). Đặt AI_PROVIDER và AI_FALLBACK_PROVIDER là openrouter, cung cấp OPENROUTER_API_KEY và VOYAGE_API_KEY ở backend. Khởi động tại backend để provider tìm đúng .env.

```powershell
Set-Location backend
$env:AI_MODE='real'
$env:ASSISTANT_RAG_ENABLED='true'
$env:ASSISTANT_RAG_MODE='m2'
$env:KNOWLEDGE_TOP_K='5'
$env:KNOWLEDGE_CAMPAIGN_LAMBDA='0.02'
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Dừng replay, mở cửa sổ frontend tại gốc với VITE_API_BASE_URL=http://127.0.0.1:8000, VITE_ENABLE_MSW=false và chạy npm.cmd --prefix frontend run dev -- --port 5173 --strictPort. Mở http://localhost:5173 để khớp CORS mặc định. Dùng báo cáo mẫu completed có thật trong DB demo hoặc tạo từ dữ liệu tổng hợp đã cho phép. ID replay chỉ có ở loopback replay. Kiểm tra /health, giới hạn ngày, khóa và kết nối trước khi dùng. Live không dùng ledger offline.

Đổi ASSISTANT_RAG_MODE thành m0_v2, full, m1, m2 hoặc m2_c rồi khởi động lại. M0 dùng ASSISTANT_RAG_ENABLED=false và AI_MODE=real. Khi mất K, kiểm tra thư mục kb-v1 và log knowledge_unavailable/knowledge_fallback. Không rebuild nếu checksum khớp. Nếu 503 kiểm tra provider hoặc ngân sách và chuyển sang replay. Khi rollback, tắt flag và restart.

## Phát hành sau khi được duyệt

Giữ GitHub, Vercel, Render và Supabase hiện có. Chưa thay production. Đối chiếu dashboard Render với autoDeploy false trong render.yaml và xác minh production branch Vercel trước merge. Chỉ khi được phép, PR theo workflow dev rồi main, kiểm tra build chứa data/rag và data/sample. Triển khai backend thủ công với flag tắt, smoke, sau đó bật theo cấu hình được duyệt. Xác nhận RSS trên Render Free một worker và cold start. Không có migration. Khi có lỗi tắt flag trước, quay về bản Render và Vercel trước nếu cần. Giữ đúng cặp corpus và artifact của phiên bản đó.
