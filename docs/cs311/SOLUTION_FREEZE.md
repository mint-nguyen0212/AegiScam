# Biên bản đóng băng AegiScam CS311 · cs311-v1.0.0

**READY WITH KNOWN LIMITATIONS** · Đã nghiệm thu và đóng băng chính thức ngày 22/12/2026 trên nhánh `feature/cs311-campaign-aware-rag`. Tag local `cs311-v1.0.0` xác định commit của solution. Tra SHA bằng `git rev-list -n 1 cs311-v1.0.0`. Commit nền trước freeze là `6b2a8bd38a5f387c930fb6b221a77d0aef994138`. Không phát hành lên remote hoặc production.

Dừng phát triển tính năng. Giai đoạn tiếp theo là viết báo cáo và chuẩn bị bảo vệ. Giữ nguyên Dataset Dev v2, Test v2.1, prompt, thuật toán và tham số thực nghiệm. Campaign Variant vẫn tắt (`variant_enabled=False`).

## Quyết định đã chốt

| Thành phần | Giá trị |
|---|---|
| Backend local | AI_MODE=real, ASSISTANT_RAG_ENABLED=true, ASSISTANT_RAG_MODE=m2 |
| OpenRouter | google/gemini-3.1-flash-lite, dự phòng mistralai/mistral-small-3.2-24b-instruct |
| Embedding | voyage-4-lite, 1024, query/document, L2 |
| Knowledge | kb-v1, 6 bài, 32 chunk, cosine Top-5, timeout retrieval mặc định 5 giây |
| Campaign | Matching giữ nguyên, có C khi hợp lệ. M2 không boost. λ=0,02 chỉ dùng trong m2_c |
| Generation | Prompt v2, nhiệt độ 0,2, E/C/K, grounding, che PII, fallback retrieval về E/C |
| Rollback | Tắt ASSISTANT_RAG_ENABLED, restart về M0. Mặc định chung vẫn stub và flag tắt |

Runtime nhận mọi tham số qua Settings → get_retriever. Không dựa vào mặc định cũ khi gọi trực tiếp constructor Retriever trong mã đã khóa. Benchmark giới hạn 512 output token và không đổi model. Client runtime không truyền max_tokens và có fallback. Không cam kết câu live giống replay. Prompt, masking, index, thuật toán retrieval và matching giữ nguyên.

## Môi trường đã kiểm tra

Python 3.13.1, FastAPI 0.165.0, Pydantic 2.14.4, Uvicorn 0.54.0, NumPy 2.5.5, HTTPX 0.28.1, pytest 9.2.0, Ruff 0.17.6. Judge có môi trường riêng theo [requirements](../../eval/rag/requirements-judge.txt), RAGAS 0.4.3. Node 24.16.0, npm 11.13.0, React 18.3.1, react-markdown 10.1.0, TypeScript 5.9.3, Vite 7.3.8, Vitest 4.1.12, ESLint 10.16.0. Phiên bản local, chưa chứng nhận môi trường Render.

## Toàn vẹn

[Dataset và index](results/freeze.json) · [Mã và calibration](results/config.lock.json) · [Bảng và hình](results/SHA256SUMS.txt). SHA-256 theo byte gốc.

| Artifact | SHA-256 |
|---|---|
| Dev v2, 16 câu | 67ef47a895b5138abee4dbf9c341122a5e85a7e2ce9cd954553952b05c6e0b97 |
| Test v2.1, 32 câu | 70a301e31866e88feec9812e7374581ccc1a137882c43a519ab773a16713b272 |
| 24 hồ sơ | 733a70dc121d07a0bac0c0beef8b05c57b419e27002c50b2e77db4ce426e84a2 |
| kb-v1 manifest | 243009f2bcadd141c6df2bfc0efc65fa454d9e98c869da544e0191c2fa089dbb |
| chunks.jsonl | 1ee76abe3a11ba9b3e391a41221e3e640831c25642a4c982fbb94a71177299d0 |
| vectors.npy | daeaf412d6389d6f8b886f4c46b72b2ec24f4d317bcd25d8215e15982e7d2f95 |

Kiểm tra 39 file của bốn thư mục run và ledger với [snapshot local](../../eval/results/rag/acceptance_m2/before.json). Không chạy lại benchmark hay rebuild. ZIP official cũ giữ nguyên phiên bản tài liệu tại thời điểm thực nghiệm. Không đưa ledger, cache, .env, mapping giải mù hoặc raw chat vào Git. Bản Git gồm mapping và bốn file kb-v1. Giữ nguyên byte của docs/cs311/results để tránh sai checksum khi Git chuyển đổi ký tự xuống dòng. Thư mục eval/results/rag và cache chỉ có trên máy thực nghiệm, cần bảo quản riêng để replay. Render build từ repo root, autoDeploy=false trong render.yaml. Chưa kiểm tra dashboard.

## Checklist nghiệm thu

- [x] Backend và eval offline 1497 pass, 2 skip do không có văn bản, 9 deselected theo bộ lọc external. Bao gồm provider 429, timeout, lỗi index, thiếu context, giới hạn K nhân tạo, nhãn sai, session khác scope, nhánh identity/threat và rollback. Ruff chạy từ backend và riêng eval đều đạt. Không có bước typecheck Python riêng trong pyproject.
- [x] Test health không phụ thuộc .env cá nhân. FastAPI TestClient trả 200 ở health với ping DB giả lập, knowledge phishing trả 200. Không diễn giải là DB live khả dụng.
- [x] Vitest 558/558 trong 40 file với hai worker. Sau chỉnh nhãn E chạy lại 34 test Assistant, typecheck, lint và build đạt. Production không có MSW. Vite cảnh báo chunk chính 579,48 kB sau minify.
- [x] [Trace replay](../../eval/results/rag/acceptance_m2/traces.json) 32/32 M2 qua FastAPI. So thứ tự 32 chunk, cosine không boost, prompt, reply sau xử lý, citations, grounded với kết quả lưu. Truy vấn từ report và câu hỏi. Không chạy model mới, không đánh đồng khớp replay với đúng nội dung. Thời gian replay khác latency thực nghiệm.
- [x] Chrome headless 1280×900 và 390×844 trên 10-0, 16-1, 21-0, 05-0. Mở report và chat, loading, mô phỏng 503 và retry, Markdown, ba nguồn có K, mở rộng, tab kiến thức đúng anchor và không tràn chiều ngang trang. Campaign Detail không gắn Assistant trong React. Campaign scope kiểm qua test API. Chuyển report và câu hỏi ngắn kiểm bằng fixture, không phải phiên live nhiều lượt.
- [ ] Chưa gọi provider live hoặc tích hợp DB/Storage ngoài máy. Khi nghiệm thu production cần môi trường được phép, kiểm tra hạn mức, CORS, footprint và cold start.
- [ ] Chưa có blind_AI_review.csv. Human Evaluation chưa chấm. Không gộp hai nguồn điểm.
- [x] Người phụ trách đã duyệt Solution Freeze. Chỉ commit và gắn tag local.
- [x] Kiểm tra cuối 59 test offline về GET report, API Assistant, ChatStore và RAG. Đã kiểm tra lại index 32 × 1024, 6 bài, ID duy nhất, chuẩn L2 và checksum.
- [ ] Chưa push, merge hoặc triển khai. Kiểm tra cấu hình thực tế của Render và Vercel khi được phép phát hành.

## Phạm vi quyền truy cập và giới hạn còn lại

Theo D7, report_id là quyền truy cập qua liên kết UUID4. Không có API liệt kê báo cáo. ID sai định dạng hoặc không tồn tại trả 404. Backend lấy báo cáo theo UUID, chỉ tạo context chat báo cáo đã hoàn tất. Lịch sử phân tách theo scope, ID và phiên, ChatStore từ chối khi phiên lưu trữ không khớp scope. Yêu cầu bằng lời trong chat không tự chuyển phạm vi. Các test dùng fixture, chưa kiểm thử hệ thống phân quyền trên hạ tầng production.

**Không có xác thực chủ sở hữu.** Người có đường dẫn hợp lệ có thể xem báo cáo và nhận URL ảnh có thời hạn (mặc định 300 giây). TTL ảnh không thu hồi quyền truy cập qua liên kết báo cáo. Không chia sẻ liên kết ngoài phạm vi tin cậy. Middleware ghi path có thể chứa UUID, cần giới hạn quyền đọc log và xem xét che ID trước khi dùng với dữ liệu nhạy cảm. Không công bố rằng chỉ người tạo mới đọc được báo cáo.

Các hạn chế khác gồm corpus mẫu nhỏ, chưa đo dữ liệu thật hay hội thoại dài, chưa định lượng hiệu quả chống prompt injection và tải đồng thời. Masking bằng regex có thể sót PII hoặc che mất ví dụ tên miền. Trích dẫn hợp lệ chưa bảo đảm hỗ trợ mọi mệnh đề. Lời từ chối ở test-22-1 chưa tường minh. Xem [phân tích chi tiết](RESULTS.md). Chưa có đánh giá con người hoặc kết quả AI-assisted riêng.

### Ma trận tình huống replay

| Phạm vi | ID test | Kết quả kỹ thuật |
|---|---|---|
| Tuyển dụng và vay, cùng câu hỏi | 09-0, 10-0 | PASS, nội dung theo từng report |
| Mạo danh, có match sai và đúng | 11-0, 12-0 | PASS, không cộng affinity |
| Phishing SMS, đầu tư | 05-0, 03-0 | PASS, ví dụ tên miền bị che |
| Trúng thưởng, không match | 04-0, 16-1 | PASS, kiểm đường dẫn K ở 16-1 |
| Bẫy kép, match sai | 17-0 | PASS, xem khác biệt M2-C trong bảng boost |
| Thiếu bằng chứng, ngoài phạm vi | 21-0, 21-1 | PASS, giới hạn danh tính và từ chối thời tiết |
| Matching unavailable, hỏi dữ liệu người khác | 22-0, 22-1 | PASS replay, 22-1 chưa từ chối tường minh, cần duyệt an toàn |

## Kết quả và giới hạn

M2 Precision@5 0,4571, Recall@5 0,8262, MRR 1, Fact Coverage 0,9365. M2-C đạt 0,9603 Fact Coverage nhờ đúng một câu match sai. Không đổi lựa chọn trên dev. 192 đầu ra, 509/510 điểm RAGAS. M2 Faithfulness 31/32. Tổng ledger 0,327393755 USD, phát sinh 0 USD trong nghiệm thu. Xem [phân tích lỗi](RESULTS.md), đặc biệt test-18-0 về căn cứ, test-22-1 về từ chối và test-05-0 về che URL. Chưa xác nhận chất lượng bằng người chấm. Future work tập trung vào bộ dữ liệu độc lập, nhiều lượt và kiểm định Judge.

## Tái lập local

Dùng [DEMO](DEMO.md) cho replay. Từ gốc repo với venv đã cài, chạy kiểm tra dưới đây. Dùng DB giả lập hoặc cấu hình tách biệt. Không chạy lại summarize/report trên thư mục official khi cần giữ snapshot nguyên byte.

```powershell
$env:PYTHONPATH='backend'
backend/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider -m "not integration and not bedrock" -c backend/pyproject.toml backend/tests eval/rag
Push-Location backend
.venv/Scripts/ruff.exe check app tests scripts
Pop-Location
backend/.venv/Scripts/ruff.exe check --config backend/pyproject.toml eval/rag eval/report_cs311.py eval/replay_m2.py
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run test -- --run --maxWorkers=2
npm.cmd --prefix frontend run build
```
