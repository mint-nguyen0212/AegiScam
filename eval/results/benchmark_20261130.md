# Benchmark B-06 (2026-11-30)

Dữ liệu: tập `dev` (dữ liệu giả lập, `data/sample/eval/dev/dev.jsonl`), 70 mẫu. Tập `test` không dùng.
Prompt: `bench_extract_v1` (`eval/prompts/bench_extract_v1.md`).
Người chạy: agent Kiro trên máy Bro, qua `eval/benchmark.py`.

## 1. Sinh nội dung (trích JSON, phân loại, thực thể)

| Ứng viên | Mẫu | JSON hợp lệ (lượt đầu) | Đúng scam/không | Đúng scenario_family | Entity suspect P | Entity suspect R | p50 (ms) | p95 (ms) | Lỗi | Token vào / ra (ước tính) | Chi phí (USD, ước tính) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemini:gemini-3.5-flash-lite | 70 | 88.6% | 88.6% | 65.7% | 70.5% | 61.4% | 952 | 1410 | ProviderUnavailable=8 | 33776 / 2787 | 0 (gói Free); trả phí tham chiếu 0.0171 |
| bedrock (model theo cấu hình Lambda) | 70 | 54.3% | 54.3% | 34.3% | 50.0% | 20.0% | 675 | 1260 | ProviderBadOutput=32 | 33776 / 1454 | chưa kiểm được đơn giá |

## 2. Embedding (tìm campaign đúng, chỉ văn bản dev)

| Model | Chiều (thực tế) | Top-1 | Top-3 | Số truy vấn | Thời gian batch (ms) | Chi phí (USD, ước tính) |
|---|---|---|---|---|---|---|
| voyage-4-lite | 1024 | 91.1% | 100.0% | 45 | 2391 (2 lượt batch) | 0.000116 |
| voyage-4 | 1024 | 93.3% | 100.0% | 45 | 5139 (2 lượt batch) | 0.000349 |

## 3. Phương pháp và giới hạn

- Nhãn scam lấy từ `expected_status`: `known_campaign`, `known_campaign_variant`, `novel_candidate` là scam. Các trạng thái còn lại là không scam.
- Đầu ra sai schema tính là sai ở mọi độ chính xác. Entity P/R tính trên thực thể `role=suspect`.
- p50/p95 đo từng lượt gọi, gồm cả backoff nội bộ của provider. Provider không trả số lần throttle, nên bảng không có số đầy đủ. Lượt bị 429 cuối cùng vẫn thấy ở cột Lỗi.
- Token là ước lượng từ số ký tự (3 ký tự/token), không phải số đo từ API. Không tính token ảnh.
- Gemini chạy gói Free: chi phí thật bằng 0. Cột chi phí là giá trả phí tham chiếu.
- Bedrock: đơn giá Nova Lite chưa kiểm được, nên không tính chi phí.
- Embedding gửi văn bản không có input_type (Voyage mặc định). Chưa thử query/document riêng.
