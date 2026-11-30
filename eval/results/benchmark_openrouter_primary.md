# Benchmark B-06 (2026-11-30)

Dữ liệu: tập `dev` (dữ liệu giả lập, `data/sample/eval/dev/dev.jsonl`), 70 mẫu. Tập `test` không dùng.
Prompt: `bench_extract_v1` (`eval/prompts/bench_extract_v1.md`).
Người chạy: agent Kiro trên máy Bro, qua `eval/benchmark.py`.

## 1. Sinh nội dung (trích JSON, phân loại, thực thể)

| Ứng viên | Mẫu | JSON hợp lệ (lượt đầu) | Đúng scam/không | Đúng scenario_family | Entity suspect P | Entity suspect R | p50 (ms) | p95 (ms) | Lỗi | Token vào / ra (ước tính) | Chi phí (USD, ước tính) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| openrouter:mistralai/mistral-small-3.2-24b-instruct | 70 | 100.0% | 100.0% | 57.1% | 65.8% | 68.6% | 2671 | 4688 | không | 33776 / 3176 | giá niêm yết OpenRouter 0.0032 (không phải số đo) |
| openrouter:qwen/qwen3-vl-30b-a3b-instruct | 70 | 98.6% | 98.6% | 55.7% | 57.8% | 68.6% | 2803 | 5138 | ProviderBadOutput=1 | 33776 / 3942 | giá niêm yết OpenRouter 0.0074 (không phải số đo) |
| openrouter:google/gemini-3.1-flash-lite | 70 | 100.0% | 100.0% | 82.9% | 71.8% | 72.9% | 1165 | 1910 | không | 33776 / 3152 | giá niêm yết OpenRouter 0.0132 (không phải số đo) |

## 2. Embedding (tìm campaign đúng, chỉ văn bản dev)

| Model | Chiều (thực tế) | Top-1 | Top-3 | Số truy vấn | Thời gian batch (ms) | Chi phí (USD, ước tính) |
|---|---|---|---|---|---|---|

## 3. Phương pháp và giới hạn

- Nhãn scam lấy từ `expected_status`: `known_campaign`, `known_campaign_variant`, `novel_candidate` là scam. Các trạng thái còn lại là không scam.
- Đầu ra sai schema tính là sai ở mọi độ chính xác. Entity P/R tính trên thực thể `role=suspect`.
- p50/p95 đo từng lượt gọi, gồm cả backoff nội bộ của provider. Provider không trả số lần throttle, nên bảng không có số đầy đủ. Lượt bị 429 cuối cùng vẫn thấy ở cột Lỗi.
- Token là ước lượng từ số ký tự (3 ký tự/token), không phải số đo từ API. Không tính token ảnh.
- Gemini chạy gói Free: chi phí thật bằng 0. Cột chi phí là giá trả phí tham chiếu.
- Bedrock: đơn giá Nova Lite chưa kiểm được, nên không tính chi phí.
- OpenRouter: chi phí là giá niêm yết tham chiếu, không phải chi phí thật. Mỗi endpoint có giá riêng.
- Embedding gửi văn bản không có input_type (Voyage mặc định). Chưa thử query/document riêng.
