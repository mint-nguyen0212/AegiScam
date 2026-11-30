# Dữ liệu mẫu AegiScam (B-05)

Toàn bộ dữ liệu trong thư mục này là **dữ liệu tổng hợp (synthetic)**. Không chứa thông tin thật của
nạn nhân hay kẻ lừa đảo. Đặc tả đầy đủ: `docs/DATA_MAU.md`.

## Quy tắc dữ liệu

- Số điện thoại có dạng `0900000xxx`. Số tài khoản có 12 chữ số, bắt đầu `9999`. Domain dùng TLD `.example`.
- Mọi bản ghi có `is_sample = true` (hoặc `is_synthetic = true` trong JSONL).
- Campaign và blocklist là dữ liệu mẫu, không phải báo cáo thật. Hiển thị ra giao diện phải có nhãn "Dữ liệu mẫu".
- Nội dung hội thoại trong ảnh được tự viết. Không chép từ cuộc trò chuyện thật, không chép nguyên văn bài báo.
- Không có công cụ sinh dữ liệu tự động. Nhãn `expected_*` do người phụ trách dữ liệu viết tay.
- `campaigns_seed.json` và vector embedding do B-09 sinh, không nằm ở thư mục này.

## Cấu trúc

| Thành phần | Đường dẫn | Nội dung |
|---|---|---|
| Taxonomy | `campaigns/taxonomy.json` | 8 `ScenarioFamily`, field `label_vi`, `description`, `typical_indicators`, `typical_tactics`. |
| Campaign | `campaigns/campaigns.sample.json` | 8 campaign đã duyệt (`status = approved`), mảng JSON. |
| Blocklist | `campaigns/blocklist_entities.sample.json` | Ít nhất 28 thực thể giả, trạng thái `reported` hoặc `pending_verification`. |
| Eval dev | `eval/dev/*.jsonl` | 70 mẫu (7 mẫu mỗi nhóm). |
| Eval test | `eval/test/*.jsonl` | 30 mẫu (3 mẫu mỗi nhóm). Chỉ dùng để đánh giá cuối (B-13). |
| Ảnh | `images/<sample_id>_<n>.png` | Ảnh hội thoại giả, có watermark "Dữ liệu mẫu". |
| Công cụ | `eval/gen/render_chat_image.py`, `eval/gen/validate_dataset.py` | Vẽ ảnh và kiểm tra dữ liệu. |

Quan hệ giữa các file:
- `expected_campaign_id` trong eval phải là một `id` của `campaigns.sample.json` có trạng thái `approved`.
- `expected_blocklist` (nhóm `blocklist_reported`, `blocklist_pending`) phải khớp một thực thể trong blocklist fixture về `value` và trạng thái. Nhóm `blocklist_missing` dùng giá trị không có trong fixture.
- `image_files` trong eval trỏ tới file trong `images/`, đặt tên theo `sample_id`.

## Loại tra cứu blocklist

Fixture dùng `type` thuộc `domain`, `phone`, `bank_account`. Mẫu eval dùng loại tra cứu API: domain được tra
dưới loại `url`. Loader (T-06) map sang DB: `type` → `entity_type`, `value` → `normalized_value`, và sinh `display_value` từ `value`.

## Ảnh hội thoại

- Font: Noto Sans (SIL Open Font License 1.1). File font: `eval/assets/fonts/NotoSans-VariableFont.ttf`. Giấy phép: `eval/assets/fonts/OFL.txt`.
- Vẽ ảnh từ file spec JSON (một mảng, mỗi phần tử gồm `file`, `title`, `transform`, `messages`).

## Cách tái tạo

Chạy từ thư mục gốc repo:

```powershell
# Vẽ ảnh từ file spec
python data/sample/eval/gen/render_chat_image.py --spec <file_spec.json> --out-dir data/sample/images

# Kiểm tra toàn bộ dữ liệu (thêm --require-reviewed khi đã duyệt tay)
python data/sample/eval/gen/validate_dataset.py
```

Validator thoát mã 0 khi PASS. Lỗi được báo kèm đường dẫn file, `sample_id` và tên field.

## Nguồn cảm hứng công khai

[Data Owner điền: tên nguồn, đường dẫn và giấy phép nếu có dùng. Nếu không dùng, ghi "không có".]

## Đã duyệt

Trường `reviewed` đặt `true` chỉ sau khi người phụ trách dữ liệu đã kiểm tra thủ công từng mẫu.
