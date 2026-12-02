# Thống kê khu vực giả lập (B-12)

Toàn bộ số liệu trong thư mục này là **dữ liệu giả lập**. Không phản ánh báo cáo thật của người dùng.

## Trạng thái

Đã có `region_stats.sample.json` (34 tỉnh/thành theo `data/sample/geo/regions.json`, kỳ `30d`, seed 1).
File này sinh bằng script, không sửa tay. Khi `regions.json` đổi thì sinh lại.

## Cách sinh

Chạy từ thư mục gốc repo:

```powershell
python eval/gen/generate_region_stats.py --regions data/sample/geo/regions.json --period 30d
```

Đầu vào là `regions.json` (`{"version": "1.0", "regions": [{"code": "...", "name": "...", ...}]}`). Đầu ra là mảng `RegionStats`
(`docs/contracts/platform.md`).

## Quy tắc

- Khu vực có ít hơn 5 người báo cáo khác nhau (k ≥ 5) bị ẩn: `report_count = null`, `count_hidden = true`.
- Mỗi dòng có ghi chú bắt đầu bằng "Dữ liệu mẫu". Schema `RegionStats` chưa có trường `is_sample`,
  nên việc thêm trường này cần PR `contract`.
- Số liệu ghi rõ khoảng thời gian bằng `period` (`7d`, `30d`, `90d`, `all`).
