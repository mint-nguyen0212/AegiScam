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

**1. Tổng quan thực trạng & xu hướng tại Việt Nam (2025–2026)**
- Bộ Công an — Nâng cao cảnh giác trước 25 kịch bản lừa đảo trên không gian mạng năm 2026 (08/09/2026)
- Báo Điện tử Chính phủ — Dự báo năm 2026, mức độ tinh vi của lừa đảo trực tuyến gia tăng (khảo sát NCA 2025) (07/01/2026)
- VnEconomy — Tấn công mạng gây thiệt hại vượt xa nhiều loại hình tội phạm truyền thống (20/03/2026)

**2. Theo từng nhóm kịch bản và mẫu tin nhắn thực tế**
- Tuyển cộng tác viên đẩy đơn (fake_recruitment):
    - Công an TP. Hải Phòng — Cảnh báo thủ đoạn lừa đảo bằng hình thức tuyển cộng tác viên xử lý đơn hàng cho các trang thương mại điện tử (21/05/2025)
    - Công an tỉnh Khánh Hòa — Cảnh giác thủ đoạn lừa đảo tuyển "Cộng tác viên đóng gói quà Tết" cuối năm (19/11/2026)
    - Giả danh ngân hàng, công an, sinh trắc học, VNeID (bank_or_authority_impersonation):
    - Công an tỉnh Gia Lai — Cảnh báo thủ đoạn tấn công, bẻ khóa sinh trắc học tài khoản ngân hàng (22/11/2026)
    - Cổng TTĐT quận Hồng Bàng (Hải Phòng) — Bộ Công an hướng dẫn cách phòng tránh thủ đoạn lừa đảo cài ứng dụng VNeID giả mạo (10/07/2025)
- Đầu tư tài chính / nhóm kín đọc lệnh (investment_scam):
    - Bộ Công an — Cảnh báo thủ đoạn dụ dỗ tham gia đầu tư tài chính, sàn chứng khoán, tiền ảo trên không gian mạng (02/05/2025)
    - Công an tỉnh Phú Thọ — Tiếp tục cảnh báo thủ đoạn lừa đảo đầu tư tiền ảo, sàn giao dịch tài chính (06/11/2026)
- Vay tiền online không thế chấp & "bẫy kép" (loan_scam):
    - Công an tỉnh Lâm Đồng — Cảnh báo thủ đoạn lừa đảo vay tiền online trên mạng xã hội (14/04/2026)
    - Công an TP. Cần Thơ — Cảnh giác "bẫy kép" lừa đảo vay tiền online và mạo danh chuyên gia hỗ trợ tài chính (16/11/2026)
- Trúng thưởng, quà tri ân đóng phí trước (advance_fee):
    - Báo Hải quan Việt Nam — Cảnh giác thủ đoạn lừa đảo "tri ân, tặng quà trung thu" (22/09/2026)
    - Công an TP. Cần Thơ — Cảnh giác với tin nhắn "trúng thưởng giá trị cao" (07/10/2026)
- SMS Brandname giả & liên kết giả mạo (phishing_link):
    - Báo Gia Lai — Xuất hiện chiêu lừa đảo mới: Tin nhắn SMS giả chen ngang thông báo thật của ngân hàng (22/11/2026)
    - Báo Tin tức (TTXVN) — Cảnh báo thủ đoạn giả mạo tin nhắn ngân hàng thông báo đổi điểm thưởng (20/08/2026)
    - UBND xã Hải Hưng (Hải Phòng) — Thủ đoạn lừa đảo mới giả danh ngân hàng nhận điểm thưởng (31/07/2026)
    - Báo Điện tử Chính phủ — Cảnh báo tin nhắn SMS mạo danh NAPAS để đánh cắp tài khoản ngân hàng (25/11/2026)
    - Giả danh shipper / CSKH hoàn tiền thao túng trực tiếp qua hội thoại (other_scam):
    - CafeF — Vừa chuyển khoản trả tiền hàng, shipper báo "chuyển nhầm": Công an cảnh báo cuộc gọi tiếp theo (10/11/2026)
    - Công an tỉnh Lâm Đồng — Cảnh báo thủ đoạn giả danh shipper lừa đảo chiếm đoạt tài sản (29/08/2025)
    - Shopee Trung tâm trợ giúp — Cảnh báo lừa đảo giả mạo nhân viên giao hàng (shipper)
    
_Giấy phép: các nguồn trên là báo chí và thông báo công khai của cơ quan nhà nước. Bản quyền thuộc đơn vị đăng tải. Dữ liệu mẫu chỉ tham khảo chủ đề và kịch bản, không sao chép nội dung nguyên văn. Không áp dụng giấy phép mở nào._

## Đã duyệt

Trường `reviewed` đặt `true` chỉ sau khi người phụ trách dữ liệu đã kiểm tra thủ công từng mẫu.
