# Kịch bản demo AegiScam (3 đến 5 phút)

Kịch bản theo handoff mục 11, dùng dữ liệu mẫu cụ thể trên bản deploy. Địa chỉ: giao diện <https://aegiscam.vercel.app>, API <https://aegiscam-api.onrender.com>. Phần việc cần người thật đánh dấu `[HUMAN]`.

## Mục lục

1. [Chuẩn bị trước buổi demo](#1-chuẩn-bị-trước-buổi-demo)
2. [Dữ liệu mẫu dùng trong demo](#2-dữ-liệu-mẫu-dùng-trong-demo)
3. [Các bước](#3-các-bước)
4. [Những câu không được nói quá](#4-những-câu-không-được-nói-quá)
5. [Phương án dự phòng](#5-phương-án-dự-phòng)
6. [Danh sách kiểm tra 5 phút trước buổi demo](#6-danh-sách-kiểm-tra-5-phút-trước-buổi-demo)

## 1. Chuẩn bị trước buổi demo

- Render Free ngủ sau 15 phút không có truy cập, lần gọi đầu mất khoảng 30 giây đến 1 phút. Mở `https://aegiscam-api.onrender.com/health` (phải trả `{"status":"ok","ai_mode":"real","db":"ok"}`) và mở trang giao diện **ít nhất 5 phút trước** khi bắt đầu.
- Mở sẵn 3 tab: giao diện ở `/phan-tich`, `/tra-cuu`, `/o-dich/ban-do`. Có sẵn thư mục `data/sample/images/` để chọn ảnh.
- Chạy thử **một lần** mẫu `multi-001` (mục 2) trước giờ demo. Trên bản deploy, smoke test mới xác nhận mẫu văn bản `known-001`; các mẫu `multi-001`, `novel-001`, `legit-001` chưa được chạy trên bản deploy tại thời điểm viết tài liệu này.
- Mỗi lượt phân tích và mỗi câu hỏi trợ lý tính một lượt trong hạn mức 200 lượt gọi mô hình mỗi ngày (`docs/DEPLOY.md` mục 7). Một buổi demo đầy đủ dùng khoảng 4 lượt.
- Không bấm "Đồng ý đóng góp" trong buổi demo công khai, vì thao tác này ghi một bản đóng góp vào cơ sở dữ liệu. Chỉ trình diễn "Không, cảm ơn".

## 2. Dữ liệu mẫu dùng trong demo

Lấy từ `data/sample/eval/dev/dev.jsonl` (trường `text`, theo `sample_id`). Tất cả là dữ liệu giả lập tự tạo. Cột "Kỳ vọng" là nhãn do người soạn dữ liệu gán, **không phải** kết quả đã được chạy trên bản deploy, trừ dòng `known-001`.

| `sample_id` | Văn bản gõ vào ô "Nội dung văn bản" | Kỳ vọng theo nhãn dev |
|---|---|---|
| `known-001` | `Công ty đang tuyển cộng tác viên đẩy đơn. Muốn nhận việc hôm nay, nạp 500.000 đ vào tài khoản 999912345678 để kích hoạt. Chỉ còn hôm nay.` | `known_campaign`, chiến dịch `cv-don-hang-nhanh`. Đã khớp trên bản deploy trong smoke test 03/12/2026 |
| `multi-001` | `Em gửi kèm 2 ảnh chụp tin nhắn Zalo tuyển cộng tác viên đẩy đơn và ảnh hướng dẫn chuyển 1.500.000 đ vào STK 999912345678 để hoàn thành nhiệm vụ thứ ba.` kèm 2 ảnh `data/sample/images/multi-001_1.png`, `data/sample/images/multi-001_2.png` | `known_campaign`, `cv-don-hang-nhanh`, một báo cáo có 2 bằng chứng ảnh |
| `novel-001` | `Một tài khoản Facebook giống hệt anh họ gọi video chập chờn 5 giây rồi tắt máy, sau đó nhắn tin bảo đang kẹt ở sân bay cần vay gấp 12 triệu chuyển vào số tài khoản lạ 999999100001, dặn đừng gọi lại số cũ vì máy hết pin.` | `novel_candidate`, không khớp chiến dịch nào |
| `legit-001` | `Nhắc lịch họp nhóm lúc 9h sáng thứ Hai, phòng 302. Mang theo báo cáo tuần.` | `insufficient_evidence`, rủi ro thấp, không bị ép thành nhãn lừa đảo |

Tra cứu Blocklist (đã kiểm bằng GET trên API deploy ngày 03/12/2026):

| Chọn loại | Giá trị gõ | Kết quả đã thấy |
|---|---|---|
| Đường link | `congtac-nhanh.example` | `reported` (hệ thống ghi nhận 5 lượt báo cáo) |
| Số điện thoại | `0900000123` | `pending_verification` (2 lượt) |
| Số điện thoại | `0900000999` | `no_report_found` |

Bản đồ: chiến dịch `xac-minh-tai-khoan-online` ("Gửi đường link giả mạo xác minh tài khoản và hoàn tiền trực tuyến (dữ liệu mẫu)"), kỳ **30 ngày**. Lần kiểm 03/12/2026: Bắc Ninh hiện 28 người báo cáo, Hà Nội bị ẩn (`count_hidden=true`). Số trên màn hình mới là số đúng, vì dữ liệu mẫu tính theo `now()` và có thể đổi khi seed lại. Tỉnh/thành khác cùng hiện số ở lần kiểm: Hải Phòng, Tuyên Quang, Sơn La, Hà Tĩnh, Đà Nẵng, Khánh Hòa, Gia Lai, Vĩnh Long, Đồng Tháp, An Giang.

## 3. Các bước

Thời lượng tổng khoảng 5 phút. Bước đánh dấu *(tùy chọn)* bỏ đi nếu thiếu thời gian.

### Bước 1. Mở đầu (0:00 đến 0:30)

- **Thao tác:** mở trang chủ `/`. Chỉ vào ba mục trên thanh điều hướng: Phân tích, Tra cứu, Ổ dịch.
- **Lời thoại:** "Ai cũng từng nhận một tin nhắn, một đường link hay một cuộc gọi mà không biết có phải lừa đảo không. AegiScam giúp bạn kiểm tra ngay, không cần đăng nhập, và cho biết nên làm gì tiếp theo. Dữ liệu chiến dịch và Blocklist trong bản demo là dữ liệu mẫu, luôn có nhãn."

### Bước 2. Phân tích nhiều ảnh (0:30 đến 1:30)

- **Thao tác:** bấm "Kiểm tra ngay" hoặc vào `/phan-tich`. Dán văn bản `multi-001` vào ô "Nội dung văn bản". Bấm "Chọn ảnh", chọn `multi-001_1.png` và `multi-001_2.png` (có thể kéo thả; ảnh có nút "Chuyển ảnh 1 xuống sau" để đổi thứ tự). Bấm "Phân tích".
- **Chờ kết quả:** trang chuyển sang `/phan-tich/<report_id>` và hiện "Đang phân tích bằng chứng của bạn". Thường vài giây đến khoảng 10 giây (smoke test trên bản deploy: 5 giây với văn bản). Nói trong lúc chờ.
- **Lời thoại:** "Hai ảnh chụp tin nhắn và một đoạn mô tả là cùng một sự việc. Hệ thống gộp chúng thành một báo cáo gồm nhiều bằng chứng, rồi mới phân tích. Thông tin cá nhân trong nội dung được che trước khi lưu, ảnh gốc nằm trong kho riêng tư và chỉ lưu 30 ngày."

### Bước 3. Giải thích AI (1:30 đến 2:20)

- **Thao tác:** cuộn qua các mục của trang kết quả theo thứ tự: nhãn trạng thái ở đầu trang, "Nội dung này đang làm gì" (mục "Hành động bị yêu cầu" và "Thủ thuật tâm lý"), "Đoạn đáng ngờ trong bằng chứng" (đoạn được tô sáng, chỉ rõ nằm ở "Văn bản bạn gửi" hay "Chữ trong ảnh 1"), "Số điện thoại, tài khoản và đường dẫn đáng chú ý", "Bạn nên làm gì", và **"Giới hạn của kết quả này"**.
- *(Tùy chọn)* **Trợ lý:** bấm "Mở khung chat" ở mục "Hỏi trợ lý về kết quả này", chọn câu gợi ý "Tôi nên làm gì tiếp theo?". Câu trả lời có trích dẫn nguồn lấy từ báo cáo.
- **Lời thoại:** "Hệ thống không chỉ gắn nhãn đúng hay sai. Nó nói rõ nội dung đang yêu cầu bạn làm gì, dùng thủ thuật tâm lý nào, và đoạn nào trong bằng chứng đáng ngờ. Số tài khoản của đối tượng được đối chiếu với Blocklist bằng truy vấn chính xác, không dùng AI và không mở link. Kết quả luôn kèm phần giới hạn, vì AI hỗ trợ bạn quyết định chứ không thay bạn xác minh."

### Bước 4. Đối chiếu chiến dịch (2:20 đến 2:50)

- **Thao tác:** chỉ vào mục "Chiến dịch đã ghi nhận có liên quan": "Độ giống nội dung", "Căn cứ khớp", "Điểm giống", "Điểm khác".
- *(Tùy chọn)* Bấm "Phân tích nội dung mới", dán `novel-001`, bấm "Phân tích". Kết quả kỳ vọng là "Có dấu hiệu đáng ngờ, chưa khớp chiến dịch nào (cần xem xét)" kèm dòng nói hệ thống chưa công khai và chưa xác nhận đây là chiến dịch lừa đảo.
- **Lời thoại:** "Hệ thống so nội dung với các chiến dịch đã được duyệt. Độ giống chỉ là ước lượng, không phải xác suất lừa đảo. Với một kịch bản chưa từng thấy, hệ thống chỉ nói là ứng viên cần xem xét và không tự công khai. Một tin nhắn bình thường như lịch họp nhóm sẽ không bị ép thành lừa đảo." (Nói câu cuối chỉ khi đã chạy `legit-001`.)

### Bước 5. Tra cứu Blocklist (2:50 đến 3:30)

- **Thao tác:** vào `/tra-cuu`. Chọn "Đường link", gõ `congtac-nhanh.example`, bấm "Tra cứu": kết quả "Đã có báo cáo về mục này". Chọn "Số điện thoại", gõ `0900000123`: "Đang chờ xác minh". Gõ `0900000999`: "Hiện chưa ghi nhận báo cáo nào. Điều này không có nghĩa là an toàn."
- **Lời thoại:** "Tra cứu là khớp chính xác trong dữ liệu Blocklist, không dùng AI. Có ba trạng thái. Lưu ý trạng thái thứ ba: chưa ghi nhận báo cáo không có nghĩa là an toàn, và giao diện luôn nhắc điều này."

### Bước 6. Ổ dịch và Kiến thức (3:30 đến 4:20)

- **Thao tác:** vào `/o-dich` để thấy danh sách chiến dịch (tiêu đề mỗi chiến dịch ghi "(dữ liệu mẫu)", giao diện có nhãn "Dữ liệu mẫu"). Vào `/o-dich/ban-do`. Ở ô "Chiến dịch" chọn "Gửi đường link giả mạo xác minh tài khoản và hoàn tiền trực tuyến (dữ liệu mẫu)", ở "Khoảng thời gian" chọn "30 ngày". Bấm vào **Bắc Ninh**: thẻ thông tin hiện "Người báo cáo khác nhau (ước tính theo thiết bị)". Bấm vào **Hà Nội**: hiện "Chưa đủ dữ liệu để công bố số lượng." *(Tùy chọn)* mở `/kien-thuc` và một bài.
- **Lời thoại:** "Bản đồ trả lời câu hỏi: chiến dịch này đang được cộng đồng phát hiện tập trung ở tỉnh nào. Số liệu là người báo cáo khác nhau, ước tính theo thiết bị. Tỉnh nào có dưới 5 người thì hệ thống ẩn hoàn toàn, và việc ẩn xảy ra ở máy chủ, nên số thật không bao giờ gửi tới trình duyệt. Toàn bộ số liệu ở đây là dữ liệu mẫu để trình diễn, không phải số liệu thật."

### Bước 7. Quyền riêng tư và từ chối đóng góp (4:20 đến 4:50)

- **Thao tác:** quay lại tab kết quả phân tích ở bước 2, cuộn tới khối đóng góp. Đọc dòng "Từ chối không ảnh hưởng tới kết quả bạn đang xem". Bấm **"Không, cảm ơn"**: hiện "Đã ghi nhận lựa chọn của bạn. Kết quả phân tích không bị ảnh hưởng." và kết quả vẫn nguyên vẹn. *(Tùy chọn)* mở `/quyen-rieng-tu`.
- **Lời thoại:** "Đóng góp là tùy chọn. Từ chối thì không có gì được ghi lại và bạn vẫn giữ nguyên kết quả. Nếu đồng ý, hệ thống chỉ lưu bản tóm tắt đã che thông tin cá nhân, chỉ hỏi tỉnh hoặc thành phố, không thu vị trí hay địa chỉ. Muốn được tính vào thống kê công khai thì phải bật thêm một ô đồng ý riêng."

### Bước 8. Kết (4:50 đến 5:00)

- **Lời thoại:** "AegiScam hỗ trợ nhận diện và xác minh, không thay thế kết luận của con người. Bản demo dùng dữ liệu mẫu, chưa đánh giá trên dữ liệu thật. Chúng tôi nói rõ giới hạn của AI ngay trong từng kết quả. Cảm ơn quý vị."

## 4. Những câu không được nói quá

- **Không nói độ chính xác cao.** Số đo duy nhất là tập test 30 mẫu giả lập (`eval/results/final_test.md`): đúng analysis_status 83.3% (khoảng tin cậy 95% tự tính 66.4% đến 92.7%), nhóm biến thể campaign 0.0% vì nhánh này đang tắt. Nếu bị hỏi, nói con số kèm cỡ mẫu và "dữ liệu giả lập".
- **Không nói bản đồ là số liệu thật.** Mọi số trên bản đồ là đóng góp giả lập (`is_sample=true`).
- **Không nói "đã xác minh", "an toàn" hoặc "chắc chắn là lừa đảo".** Dùng "dấu hiệu đáng ngờ", "chưa ghi nhận", "ứng viên cần xem xét".
- **Không nói đóng góp tạo ra chiến dịch hay cập nhật số liệu Blocklist.** MVP không làm vậy. Không nhắc Operator Dashboard hay hàng chờ duyệt như đã có (Post-MVP).
- **Không nói hệ thống dùng AWS.** Bản deploy dùng OpenRouter và Voyage. AWS Bedrock là phương án thay thế đã xây, không nằm trong chuỗi mặc định.
- **Không nói dữ liệu gửi tới AI đã được che toàn bộ.** Văn bản và ảnh gửi tới mô hình chưa che, chỉ đi tới endpoint không lưu dữ liệu (ZDR). Phần che PII áp dụng cho kết quả lưu và hiển thị.
- **Không nói trợ lý có thể hỏi ở trang chiến dịch.** Khung chat hiện chỉ có ở trang kết quả phân tích.
- Dùng "hệ thống ghi nhận lượt báo cáo". Không dùng "ca" hay "vụ" cho số liệu.

## 5. Phương án dự phòng

| Tình huống | Dấu hiệu | Cách xử lý |
|---|---|---|
| Render ngủ | Trang tải được nhưng danh sách trống hoặc báo lỗi, lần gọi đầu chậm | Mở `https://aegiscam-api.onrender.com/health`, đợi tới khi trả `ok` (tới khoảng 1 phút), tải lại trang. Phòng ngừa: mở trang trước 5 phút. Workflow `keepalive` chưa được kích hoạt (`[HUMAN]` đặt `BACKEND_URL`) nên đừng dựa vào nó |
| Hết hạn mức AI hoặc provider lỗi | Phân tích báo "Dịch vụ phân tích tạm thời không khả dụng" (`provider_unavailable`), hoặc báo cáo `failed` | Đọc bảng `ai_usage_daily` và cờ `ai_controls.bedrock_enabled` (`docs/DEPLOY.md` mục 7 và 10). Nâng `BEDROCK_DAILY_CALL_LIMIT` trên Render (cần redeploy) hoặc bật lại cờ `enabled = true`. Trong lúc đó chuyển sang các bước không dùng AI: Tra cứu, Ổ dịch, bản đồ, Kiến thức, rồi mở một báo cáo đã có sẵn từ lần chạy thử (đường dẫn `/phan-tich/<report_id>`, lưu 30 ngày) |
| Quá 90 giây không có kết quả | Giao diện báo mất quá 90 giây, hoặc "Phân tích đang mất nhiều thời gian hơn dự kiến" | Bấm "Kiểm tra lại", hoặc thử văn bản ngắn hơn (`known-001`, không kèm ảnh). Nếu vẫn lỗi, dùng báo cáo đã chạy thử |
| Mất mạng hoặc bản deploy hỏng | Không mở được trang | Phát video demo quay sẵn `[HUMAN]` (chưa quay tại thời điểm viết). Phương án cuối: chạy backend cục bộ với `AI_MODE=stub` (README mục 5), giao diện hiển thị nhãn "chế độ mô phỏng"; nói rõ với người xem đây là kết quả mô phỏng, không phải AI thật |
| Kết quả AI khác kỳ vọng | Ví dụ `multi-001` ra `novel_candidate` hoặc `insufficient_evidence` | Không sửa kết quả, không chạy lại nhiều lần để chọn kết quả đẹp. Nói: "AI hỗ trợ và có giới hạn, kết quả này cho thấy vì sao hệ thống luôn kèm phần giới hạn và khuyến nghị xác minh." Trỏ số liệu eval ở mục 4. Chuyển sang `known-001` (đã khớp ở smoke test) nếu cần minh họa trạng thái khớp |
| Bản đồ không có số | Mọi tỉnh "Chưa đủ dữ liệu" | Kiểm tra đang chọn đúng chiến dịch và kỳ 30 ngày. Dữ liệu mẫu tính theo `now()`: nạp lại bằng `python backend/scripts/seed_sample_contributions.py --anchor now` (chạy từ máy có `backend/.env`, chỉ ghi hàng `is_sample=true`) |

## 6. Danh sách kiểm tra 5 phút trước buổi demo

- [ ] `GET https://aegiscam-api.onrender.com/health` trả `status: ok`, `ai_mode: real`, `db: ok`.
- [ ] Trang `https://aegiscam.vercel.app` mở được từ thiết bị trình chiếu, không có lỗi CORS ở bảng điều khiển trình duyệt.
- [ ] Đã chạy thử `multi-001` đúng một lần và kết quả đọc được. Không dùng lại báo cáo này để bấm "Đồng ý đóng góp".
- [ ] Hạn mức AI trong ngày còn đủ (dưới 200 lượt, `ai_usage_daily`) và cờ `bedrock_enabled` đang bật.
- [ ] Tra cứu `congtac-nhanh.example`, `0900000123`, `0900000999` ra đúng ba trạng thái.
- [ ] Bản đồ: chiến dịch `xac-minh-tai-khoan-online`, kỳ 30 ngày, Bắc Ninh hiện số và Hà Nội bị ẩn.
- [ ] Thư mục ảnh `data/sample/images/` mở sẵn, biết rõ 2 file `multi-001_1.png` và `multi-001_2.png`.
- [ ] Video demo quay sẵn đã lưu trên máy trình chiếu `[HUMAN]`.
- [ ] Trình duyệt phóng to đủ đọc, tắt thông báo, mở sẵn các tab ở mục 1.
- [ ] Người trình bày đã đọc mục 4 (những câu không được nói quá).
