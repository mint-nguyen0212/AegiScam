# Đóng góp giả lập cho bản đồ Ổ dịch (T-13D, D12)

Toàn bộ dữ liệu trong thư mục này là **dữ liệu giả lập** (D9). Không phản ánh báo cáo thật của người dùng.
Chi tiết cách sinh, cách nạp và rủi ro: xem mục "Đóng góp giả lập cho bản đồ" trong `data/sample/README.md`.

## Tệp

`contributions.sample.json`: mảng các hàng cho bảng `contributions`. Mỗi hàng có `campaign_id`, `region_code`,
`reporter_hash` (SHA-256 của chuỗi giả `sample-reporter-<n>`), `created_at`, `audience_group`, `scenario_family`,
`masked_summary`, `status = "received"`, `stats_consent = true`, `is_sample = true`. Không có `report_id`.

Tệp do script sinh, không sửa tay. Sinh lại khi `campaigns.sample.json` hoặc `regions.json` đổi:

```powershell
python eval/gen/generate_contributions_sample.py
```
