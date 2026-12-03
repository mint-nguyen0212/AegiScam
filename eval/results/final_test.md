# Eval cuối (B-13) (2026-12-03 10:14)

Dữ liệu: tập `test` (dữ liệu giả lập, `data/sample/eval/test/test.jsonl`), 30 mẫu. Chạy một lần duy nhất, không tinh chỉnh sau khi xem kết quả.
Pipeline: `RealPipeline` có đối chiếu campaign. Provider chính: `openrouter:google/gemini-3.1-flash-lite`. Dự phòng: `openrouter:mistralai/mistral-small-3.2-24b-instruct`. Mọi request bật ZDR và `data_collection=deny`.
Embedding: Voyage (`voyage-4-lite`). Chiến dịch đã duyệt: 8. Mô hình embedding đã lưu: voyage-4-lite, 1024 chiều.
Người chạy: `eval/run_eval.py` qua đường production (ProviderRouter, retry theo D4).

## 1. Chỉ số

| Chỉ số | Giá trị | Ghi chú |
|---|---|---|
| JSON đúng schema ở lượt gọi đầu | 100.0% (30 mẫu có gọi mô hình) | Cổng D4/B-08: ≥ 95%. Kết quả: PASS |
| JSON hợp lệ sau thử lại (router) | 100.0% | Không tính mẫu không gọi mô hình |
| Đúng analysis_status (tất cả mẫu) | 83.3% | So với nhãn kỳ vọng đầy đủ |
| Đúng scam / không scam | 100.0% | Scam = trạng thái khác `insufficient_evidence` |
| Đúng campaign (mẫu known và variant) | 88.2% | Trên 17 mẫu. Campaign khớp đầu tiên là mã kỳ vọng |
| Đúng scenario_family | 86.7% | |
| Entity suspect precision | 100.0% | tp=29, fp=0 |
| Entity suspect recall | 100.0% | fn=0 |
| Lỗi (không có kết quả) | không | |
| Độ trễ p50 / p95 (ms) | 2948 / 5981 | Gồm cả retry, backoff và đối chiếu |

## 2. Độ chính xác analysis_status theo nhóm

| Nhóm | Số mẫu | Đúng | Tỉ lệ |
|---|---|---|---|
| blocklist_missing | 3 | 3 | 100.0% |
| blocklist_pending | 3 | 1 | 33.3% |
| blocklist_reported | 3 | 3 | 100.0% |
| campaign_variant | 3 | 0 | 0.0% |
| consent_declined | 3 | 3 | 100.0% |
| insufficient_evidence | 3 | 3 | 100.0% |
| known_campaign | 3 | 3 | 100.0% |
| legitimate_content | 3 | 3 | 100.0% |
| multi_evidence | 3 | 3 | 100.0% |
| novel_candidate | 3 | 3 | 100.0% |

## 3. Phân bố trạng thái

| analysis_status | Số mẫu |
|---|---|
| insufficient_evidence | 6 |
| known_campaign | 15 |
| novel_candidate | 9 |

## 4. Cờ (flags)

| Cờ | Số mẫu |
|---|---|
| (không có) | 0 |

## 5. Nhầm lẫn scenario_family (nhãn kỳ vọng → nhãn dự đoán)

| Nhãn kỳ vọng | Nhãn dự đoán | Số mẫu |
|---|---|---|
| advance_fee | advance_fee | 1 |
| bank_or_authority_impersonation | bank_or_authority_impersonation | 8 |
| fake_recruitment | fake_recruitment | 2 |
| fake_recruitment | investment_scam | 1 |
| investment_scam | investment_scam | 2 |
| none_detected | none_detected | 6 |
| other_scam | other_scam | 3 |
| other_scam | bank_or_authority_impersonation | 1 |
| phishing_link | phishing_link | 4 |
| phishing_link | bank_or_authority_impersonation | 2 |

## 6. Phương pháp và giới hạn

- Ngưỡng đối chiếu chọn từ dev bằng `eval/calibrate_thresholds.py`. Chưa chạy trên tập test. Kết quả trên dev là số trong mẫu đã dùng để chọn ngưỡng, nên lạc quan hơn thực tế.
- Campaign đã duyệt và vector là dữ liệu giả lập (`is_sample=true`). Chưa đo trên dữ liệu thật.
- Chi phí không đo: provider không trả số token trong phản hồi mà pipeline sử dụng.
- Entity suspect được so sánh sau chuẩn hóa (T-06). Giá trị `other` không được tính.
- Số liệu là tổng hợp. Không có nội dung mẫu, ảnh hay đầu ra trong file này.
