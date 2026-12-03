# Kiểm tra chuyển provider (B-13, 2026-12-03 10:47)

Mục đích: xác nhận provider dự phòng tiếp quản đúng khi provider chính lỗi, và không tiếp quản khi lỗi thuộc loại không nên chuyển (đầu ra sai schema, theo D4).
Provider dự phòng (thật): `openrouter:mistralai/mistral-small-3.2-24b-instruct`. Mẫu: một mẫu tập `dev` (`known-001`), không dùng `test`.
Tình huống S1 đến S4 giả lập lỗi ở provider chính (không gọi mạng cho phần chính); S5 và S6 là cấu hình sai thật gọi OpenRouter. Dự phòng luôn là lời gọi thật.
Tên lỗi mà router coi là đủ điều kiện chuyển: `ProviderThrottled`, `ProviderTimeout`, `ProviderUnavailable` (`providers/errors.py`).

| Mã | Tình huống | Chính (số lượt) | Lượt của dự phòng | Trạng thái cuối | is_stub | Lỗi cuối | Đúng kỳ vọng |
|---|---|---|---|---|---|---|---|
| S1 | Provider chính trả 503 (ProviderUnavailable, giả lập) | 1 | ok | insufficient_evidence | False | không | ĐẠT |
| S2 | Provider chính bị giới hạn tốc độ 429 (ProviderThrottled, giả lập) | 1 | ok | insufficient_evidence | False | không | ĐẠT |
| S3 | Provider chính quá thời gian (ProviderTimeout, giả lập) | 1 | ok | insufficient_evidence | False | không | ĐẠT |
| S4 | Provider chính trả đầu ra sai schema (ProviderBadOutput, giả lập) | 3 | không được gọi | insufficient_evidence | False | không | ĐẠT |
| S5 | Khóa API của provider chính sai (OpenRouter thật) | ProviderConfigError | không được gọi | - | - | ProviderConfigError | KHÔNG ĐẠT |
| S6 | Model của provider chính không tồn tại (OpenRouter thật) | ProviderConfigError | không được gọi | - | - | ProviderConfigError | KHÔNG ĐẠT |

Tổng: 4/6 tình huống đúng kỳ vọng.

## Ghi chú

- S1: kỳ vọng dự phòng phải trả lời được; cờ kết quả: `-`.
- S2: kỳ vọng dự phòng phải trả lời được; cờ kết quả: `-`.
- S3: kỳ vọng dự phòng phải trả lời được; cờ kết quả: `-`.
- S4: kỳ vọng dự phòng KHÔNG được gọi; cờ kết quả: `extraction_failed`.
- S5: kỳ vọng dự phòng phải trả lời được; cờ kết quả: `-`.
- S6: kỳ vọng dự phòng phải trả lời được; cờ kết quả: `-`.

Giới hạn: chỉ kiểm một mẫu mỗi tình huống; chỉ phần dự phòng gọi mạng thật ở S1 đến S4; chưa kiểm trên bản deploy; chưa kiểm chuyển ngược về provider chính khi nó hồi phục (router không có cơ chế ghi nhớ lỗi, mỗi lời gọi thử provider chính trước).
