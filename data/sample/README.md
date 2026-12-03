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
| Đóng góp cho bản đồ | `outbreaks/contributions.sample.json` | Hàng mẫu cho bảng `contributions` (D12). Xem mục "Đóng góp giả lập cho bản đồ". |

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

## Đóng góp giả lập cho bản đồ (T-13D, D12)

`outbreaks/contributions.sample.json` thay thống kê khu vực tổng hợp cũ. Mỗi dòng là một lượt đóng góp giả
lập sẽ nạp vào bảng `contributions` với `is_sample = true`, nên bản đồ mẫu đi qua CÙNG đường tổng hợp với dữ
liệu thật: API chỉ đếm hàng có `status = 'received'`, `stats_consent`, `campaign_id`, `region_code`,
`reporter_hash` và đúng nguồn `is_sample`, rồi ẩn ô dưới 5 người báo cáo khác nhau (k ≥ 5).

**Đây là dữ liệu giả lập (D9).** `reporter_hash` là SHA-256 của chuỗi giả `sample-reporter-<n>`, không có `report_id`,
không có số điện thoại hay tài khoản. `masked_summary` là câu mẫu ngắn, không chứa chữ số, và ghi "(Dữ liệu mẫu)".
Giao diện phải hiện nhãn "Dữ liệu mẫu" khi `OUTBREAK_STATS_SOURCE=sample`.

### Phân bố

Mỗi campaign đã duyệt có một kế hoạch cố định (`PLANS` trong bộ sinh), mã tỉnh/thành được chọn ngẫu nhiên có
seed từ `geo/regions.json` (34 đơn vị). Phần lớn tỉnh/thành không có dữ liệu cho từng campaign. Các loại ô:

| Loại ô | Người báo cáo khác nhau | Hiển thị |
|---|---|---|
| `recent` | từ 5 đến 38, có ít nhất 5 người trong 7 ngày | Hiện ở cả 7d, 30d, 90d, all. Mỗi người 1 đến 3 lượt. |
| `edge5` | đúng 5 trong 7 ngày | Sát ngưỡng, vẫn hiện. |
| `no7d` | ít nhất 5 trong 30 ngày, tối đa 3 trong 7 ngày | Ẩn ở 7d, hiện từ 30d. |
| `d90only` | ít nhất 5 trong 90 ngày, tối đa 2 trong 30 ngày | Ẩn ở 7d và 30d, hiện ở 90d. |
| `split` | 2 đến 4 trong 7 ngày, thêm 3 đến 6 trong 30 ngày | Ẩn ở 7d, hiện từ 30d. |
| `late_split` | 2 đến 4 trong 90 ngày, thêm 3 đến 6 người cũ hơn | Ẩn ở 90d, hiện ở `all`. |
| `all_only` | 5 đến 9, đều cũ hơn 90 ngày | Chỉ hiện ở kỳ `all`. |
| `hidden` | 1 đến 4 người, mỗi người 2 đến 5 lượt | Luôn ẩn. Tổng lượt lớn hơn số người để chứng minh số thật không lộ ra. |

`xac-minh-tai-khoan-online` có nhiều tỉnh hiện nhất (xếp hạng, thang màu). `ho-tro-hoan-tien-gia` gần như toàn ô
ẩn, chỉ một ô hiện và chỉ ở kỳ `all` (kiểm trạng thái "chưa đủ dữ liệu" ở 7d, 30d, 90d).

Tuổi của đóng góp (số ngày trước mốc neo) rơi vào bốn khoảng có chừa lề: 0,5 đến 5; 9 đến 27; 35 đến 85;
100 đến 170. Nhờ đó các kỳ 7d/30d/90d vẫn đúng khi API chạy muộn hơn mốc neo tới khoảng hai ngày.

### Cách sinh

Chạy từ thư mục gốc repo. Kết quả xác định: cùng seed, cùng đầu vào, cùng mốc neo thì cùng từng byte.

```powershell
python eval/gen/generate_contributions_sample.py                  # mặc định: --anchor campaign, --seed 13
python eval/gen/generate_contributions_sample.py --anchor now      # mốc neo là hôm nay (UTC, làm tròn đầu ngày)
```

Tham số: `--campaigns`, `--regions`, `--out`, `--seed`, `--anchor campaign|now`.

- `--anchor campaign` (mặc định, là bản commit): mốc kết thúc của từng campaign là `last_seen`, hoặc ngày muộn nhất trong
  `timeline` lúc 00:00 giờ Việt Nam. API tính kỳ 7d/30d/90d theo `now()`, nên với mốc cũ các kỳ này có thể rỗng.
- `--anchor now`: mốc neo là thời điểm chạy. Dùng trước Techday để mọi kỳ có số liệu. Tập dữ liệu vẫn giống hệt theo seed,
  chỉ lệch tịnh tiến thời gian.

### Cách nạp vào DB

Điều kiện: đã áp migration `202612021500_contributions_campaign_stats.sql` và đã nạp campaign
(`backend/scripts/load_campaign_seed.py`). Chạy từ thư mục `backend`:

```powershell
python scripts/seed_sample_contributions.py --dry-run              # không mở DB, chỉ in thống kê ô hiện/ẩn theo kỳ
python scripts/seed_sample_contributions.py                        # nạp file mặc định
python scripts/seed_sample_contributions.py --anchor now           # sinh lại trong bộ nhớ theo mốc hôm nay rồi nạp
```

Seeder chạy trong một transaction: `DELETE FROM contributions WHERE is_sample = true` rồi chèn lại toàn bộ, nên chạy lại
cho kết quả giống nhau và không bao giờ đụng hàng thật (`is_sample = false`). Campaign chưa có trong bảng `campaigns` bị
bỏ qua và được báo. `--file` và `--anchor` không dùng cùng nhau. Chạy lại với `--anchor now` mỗi khi mốc neo cũ quá hai
ngày để các kỳ ngắn vẫn có số liệu.

### Rủi ro đã biết

Hai kỳ lồng nhau (ví dụ 7 ngày và 30 ngày) cho phép suy ra phần chênh của một nhóm nhỏ bằng phép trừ: ô ẩn ở kỳ ngắn
nhưng hiện ở kỳ dài cho biết số người nằm ngoài kỳ ngắn. MVP chấp nhận rủi ro này (D12). Dữ liệu mẫu cố ý có các ô như vậy
(`no7d`, `split`, `late_split`) để thử giao diện.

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
