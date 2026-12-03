# Dữ liệu địa lý mẫu (tỉnh/thành, địa giới từ 01/07/2025)

Thư mục này có hai file dữ liệu được commit và một file nguồn không commit.

| File | Mục đích | Commit |
|---|---|---|
| `regions.json` | Danh sách 34 tỉnh/thành với `code`, `name`, `type`, `aliases` (D8). | Có |
| `vn-provinces.geo.json` | Ranh giới đã đơn giản hóa của 34 tỉnh/thành, để frontend vẽ bằng SVG + d3-geo. | Có |
| `Provinces.geojson` | File nguồn (15,2 MiB, 356.229 đỉnh) để sinh ra `vn-provinces.geo.json`. | **Không** (đã nằm trong `.gitignore`) |

## Nguồn gốc và giấy phép

`Provinces.geojson` lấy từ kho **Free GIS Data** của Nguyễn Duy Liêm: <https://github.com/nguyenduy1133/Free-GIS-Data> (mục "Vietnam Administrative Divisions (Post-2025)", 34 tỉnh/thành, gồm quần đảo Hoàng Sa và Trường Sa). Chủ repo xác nhận nguồn này ngày 03/12/2026. Chúng tôi chưa so khớp từng byte file đang dùng với bản trên GitHub.

**Điều khoản của tác giả** (trích từ mục "Copyright and Attribution" trong README kho gốc, kiểm tra ngày 03/12/2026): dữ liệu được cung cấp miễn phí cho mục đích sử dụng công cộng; tác giả đề nghị trích dẫn kho lưu trữ làm nguồn khi sử dụng hoặc phân phối. Kho gốc không kèm file giấy phép mã nguồn mở chính thức (như MIT hay CC BY) mà chỉ có đề nghị trích dẫn này. Tác giả cũng ghi rõ dữ liệu được cung cấp "as is", có thể chưa đầy đủ hoặc chưa chính xác tuyệt đối, và dữ liệu sau 2025 dựa trên kế hoạch hiện hành, có thể thay đổi.

**Trích dẫn** (mẫu tiếng Việt rút gọn do tác giả đưa ra):

> Nguyễn Duy Liêm. (2025). Dữ liệu GIS Việt Nam. <https://github.com/nguyenduy1133/Free-GIS-Data>

**Cách chúng tôi dùng:** `vn-provinces.geo.json` là bản dẫn xuất (đã sửa thuộc tính, đơn giản hóa đường biên, chỉ giữ `code` và `name`) dùng để minh họa bản đồ. Bản đồ trên giao diện ghi chú "Đường biên đã được đơn giản hóa, chỉ mang tính minh họa". File nguồn 15,2 MiB không được commit. README chính và hồ sơ nộp phải giữ trích dẫn ở trên.

`vn-provinces.geo.json` là bản đã đơn giản hóa mạnh, chỉ dùng để minh họa trên bản đồ. Đường biên không có giá trị pháp lý và không dùng để xác định ranh giới hành chính, biên giới hay chủ quyền.

## Định dạng `vn-provinces.geo.json`

- `FeatureCollection` có đúng 34 feature, sắp xếp theo `code`.
- Mỗi feature chỉ có `properties: {code, name}`. `code` là chuỗi hai chữ số `"01"`..`"34"`, `name` trùng `name` trong `regions.json` (TP. Hồ Chí Minh là `"29"`, tên `"TP. Hồ Chí Minh"`).
- Hình học là `MultiPolygon`, tọa độ `[kinh độ, vĩ độ]` (WGS84), làm tròn 3 chữ số thập phân (khoảng 100 m).
- Giữ quần đảo Hoàng Sa (thuộc Đà Nẵng) và Trường Sa (thuộc Khánh Hòa) dưới dạng nhiều polygon nhỏ. Các đảo khác nhỏ hơn 5 km² bị bỏ.
- Dung lượng: **240.220 byte (234,6 KiB)**, so với 15.927.222 byte của file nguồn (nhỏ hơn khoảng 66 lần). Số đỉnh: 356.229 → 14.104.
- `type` trong `regions.json` (28 tỉnh + 6 thành phố theo Quyết định 19/2025/QĐ-TTg) không hiển thị trên UI. Một số nguồn khác ghi 25 tỉnh + 9 thành phố, chưa kiểm chứng.

## Cách tái tạo

Cần Node.js (để `npx` tải `mapshaper`) và file `Provinces.geojson` đặt ở thư mục này. Chạy từ thư mục gốc repo (PowerShell):

```powershell
python -X utf8 eval/gen/build_vn_provinces_geojson.py
# hoặc chỉ định đầy đủ tham số
python -X utf8 eval/gen/build_vn_provinces_geojson.py --src data/sample/geo/Provinces.geojson --out data/sample/geo/vn-provinces.geo.json --simplify 4% --precision 0.001 --min-island-km2 5
```

Script chỉ dùng thư viện chuẩn của Python, kết quả xác định. Các bước: xác định mã chuẩn cho 34 feature và đối chiếu diện tích; bỏ đảo nhỏ; `mapshaper -snap -clean -simplify visvalingam 4% keep-shapes -clean` (giữ đường biên chung giữa các tỉnh); làm tròn tọa độ và loại đỉnh trùng. Nếu mã hoặc diện tích của bất kỳ feature nào không khớp, script dừng và báo lỗi thay vì đoán.

Test dữ liệu: `backend/tests/api/test_vn_provinces_geojson.py` (chỉ đọc file đã commit, không cần file nguồn).

## Lỗi đã phát hiện trong file nguồn và cách xử lý

1. Feature có `Ma = "31"` mang thuộc tính tên `Lạng Sơn` (trùng với feature `Ma = "11"`), nhưng hình học là **Đồng Tháp** (diện tích tính được 5.818 km², lệch -2,0% so với 5.939 km² của Đồng Tháp; Lạng Sơn là 8.310 km²). Đã gán mã 31, tên Đồng Tháp.
2. Feature mang mã cũ `Ma = "79"` là TP. Hồ Chí Minh. Đã đổi thành mã 29.
3. Thuộc tính `Dtich_km2` và `DanSo_ng` của Cà Mau sai (6.310,6 km² trong khi hình học và số liệu chính thức khoảng 7.942 km²). Mọi thuộc tính khác ngoài mã và tên đều bị bỏ, diện tích luôn tính lại từ hình học.
4. Trong nguồn, polygon quần đảo Hoàng Sa và Trường Sa là phạm vi rạn/đảo (cộng lại khoảng 3.570 km² cho Khánh Hòa), không phải diện tích đất. Vì vậy phần đối chiếu diện tích dưới đây không tính quần đảo.

## Đối chiếu diện tích

Diện tích tính từ hình học (phép chiếu trụ diện tích bằng nhau Lambert trên mặt cầu bán kính 6371,0072 km), không tính quần đảo Hoàng Sa và Trường Sa. Diện tích chính thức là bảng do script nhập (`OFFICIAL_AREAS_KM2`). Bảng này được đối chiếu chéo với trang [Provinces of Vietnam (Wikipedia)](https://en.wikipedia.org/wiki/Provinces_of_Vietnam): 12 tỉnh/thành có diện tích nêu riêng trên trang (Sơn La, Bắc Ninh, Hưng Yên, Ninh Bình, Hà Nội, Hải Phòng, Tây Ninh, TP. Hồ Chí Minh, An Giang, Cà Mau, Đồng Tháp, Vĩnh Long) đều khớp. Với các tỉnh còn lại, tổng diện tích theo vùng trên trang đó khớp tổng các giá trị trong bảng (sai khác dưới 1 km²) cho 6 vùng: Tây Bắc, Đông Bắc (trang tính cả Quảng Ninh vào tổng này), Bắc Trung Bộ, Nam Trung Bộ và Tây Nguyên, Đông Nam Bộ, Đồng bằng sông Cửu Long. Tổng vùng Đồng bằng sông Hồng trên trang đó không khớp với các giá trị tỉnh của chính trang, nên không dùng. Đây là đối chiếu với một nguồn tham khảo, chưa đối chiếu với văn bản pháp lý gốc. Cột cuối là độ lệch diện tích sau khi đơn giản hóa so với hình học nguồn (nhỏ hơn 2% ở mọi tỉnh).

| Mã | Tỉnh/thành | Tính được (km²) | Chính thức (km²) | Chênh lệch % | Sau đơn giản hóa so với nguồn % |
|---|---|---:|---:|---:|---:|
| 01 | Hà Nội | 3.366 | 3.360 | +0,2 | +0,0 |
| 02 | Bắc Ninh | 4.728 | 4.719 | +0,2 | +0,1 |
| 03 | Quảng Ninh | 6.013 | 6.208 | -3,1 | -1,6 |
| 04 | Hải Phòng | 3.080 | 3.195 | -3,6 | -0,6 |
| 05 | Hưng Yên | 2.546 | 2.515 | +1,3 | -0,3 |
| 06 | Ninh Bình | 3.805 | 3.943 | -3,5 | -0,0 |
| 07 | Cao Bằng | 6.716 | 6.700 | +0,2 | -0,1 |
| 08 | Tuyên Quang | 13.824 | 13.796 | +0,2 | +0,0 |
| 09 | Lào Cai | 13.291 | 13.257 | +0,3 | +0,0 |
| 10 | Thái Nguyên | 8.406 | 8.375 | +0,4 | +0,0 |
| 11 | Lạng Sơn | 8.327 | 8.310 | +0,2 | -0,0 |
| 12 | Phú Thọ | 9.374 | 9.361 | +0,1 | -0,0 |
| 13 | Điện Biên | 9.562 | 9.540 | +0,2 | -0,0 |
| 14 | Lai Châu | 9.084 | 9.069 | +0,2 | -0,1 |
| 15 | Sơn La | 14.153 | 14.110 | +0,3 | +0,0 |
| 16 | Thanh Hóa | 11.138 | 11.115 | +0,2 | -0,1 |
| 17 | Nghệ An | 16.534 | 16.486 | +0,3 | +0,0 |
| 18 | Hà Tĩnh | 6.003 | 5.994 | +0,1 | -0,2 |
| 19 | Quảng Trị | 12.637 | 12.700 | -0,5 | -0,0 |
| 20 | Huế | 5.041 | 4.947 | +1,9 | -0,2 |
| 21 | Đà Nẵng | 11.609 | 11.860 | -2,1 | -0,0 |
| 22 | Quảng Ngãi | 14.887 | 14.833 | +0,4 | -0,0 |
| 23 | Khánh Hòa | 8.265 | 8.556 | -3,4 | -0,3 |
| 24 | Gia Lai | 21.658 | 21.576 | +0,4 | -0,0 |
| 25 | Đắk Lắk | 18.126 | 18.096 | +0,2 | +0,0 |
| 26 | Lâm Đồng | 24.334 | 24.233 | +0,4 | +0,0 |
| 27 | Tây Ninh | 8.568 | 8.536 | +0,4 | -0,1 |
| 28 | Đồng Nai | 12.787 | 12.737 | +0,4 | +0,0 |
| 29 | TP. Hồ Chí Minh | 6.734 | 6.773 | -0,6 | +0,0 |
| 30 | Vĩnh Long | 6.216 | 6.296 | -1,3 | -0,0 |
| 31 | Đồng Tháp | 5.818 | 5.939 | -2,0 | -0,0 |
| 32 | An Giang | 9.858 | 9.889 | -0,3 | -0,3 |
| 33 | Cần Thơ | 6.371 | 6.361 | +0,2 | +0,0 |
| 34 | Cà Mau | 7.679 | 7.942 | -3,3 | -0,1 |

Ghi chú:

- Chênh lệch lớn nhất so với chính thức là -3,6% (Hải Phòng). Nguyên nhân chưa xác định; các tỉnh ven biển nhiều đảo (Quảng Ninh, Hải Phòng, Cà Mau, Khánh Hòa) đều lệch âm khoảng 3%, nên có thể do nguồn thiếu đảo hoặc vùng đất ven biển. Việc bỏ đảo dưới 5 km² chỉ làm giảm thêm tối đa 1,6% (Quảng Ninh 582 → 19 polygon, Hải Phòng 183 → 4, An Giang 135 → 5).
- Số polygon sau đơn giản hóa của Đà Nẵng là 23 và của Khánh Hòa là 202, gồm cả quần đảo Hoàng Sa và Trường Sa.
- Ánh xạ cuối: các feature nguồn đều khớp mã chuẩn theo thuộc tính `Ma` (chỉ đổi 79 → 29), cộng với đối chiếu diện tích và tên. Riêng `Ma = "31"` do thuộc tính tên sai nên xác định bằng hình học và diện tích.
