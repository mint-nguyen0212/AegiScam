---
slug: mao-danh-ngan-hang-co-quan
title: Mạo danh ngân hàng hoặc cơ quan chức năng
scenario_family: bank_or_authority_impersonation
summary: Kẻ gian giả danh nhân viên ngân hàng hoặc cán bộ công an, cơ quan nhà nước để khai thác nỗi lo lỗi sinh trắc học, VNeID hoặc vụ án, nhằm chiếm đoạt OTP, quyền điều khiển máy và tiền trong tài khoản.
is_sample: true
---

## Kịch bản thường gặp

Kẻ gian gọi điện, nhắn tin Zalo hoặc gọi video dàn dựng trụ sở giả và tự xưng là nhân viên ngân hàng, cán bộ công an, viện kiểm sát, tòa án hay cơ quan thuế, bảo hiểm. Thủ đoạn thường chia thành hai nhánh chính:

- **Hỗ trợ kỹ thuật và định danh:** Báo tài khoản chưa đồng bộ sinh trắc học, sai dữ liệu CCCD gắn chip/VNeID, hoặc cố tình chuyển nhầm một khoản tiền nhỏ rồi lấy cớ "tài khoản chưa liên kết VNeID" để hướng dẫn nạn nhân bấm đường dẫn lạ, quay khuôn mặt qua cuộc gọi video hoặc cài tệp `.apk` giả mạo có yêu cầu cấp quyền Trợ năng (Accessibility) nhằm chiếm quyền điều khiển điện thoại từ xa.
- **Cảnh báo và đe dọa pháp lý:** Thông báo tài khoản phát sinh giao dịch bất thường hoặc đứng tên trong đường dây rửa tiền, kèm lệnh triệu tập giả; đe dọa phong tỏa tài sản, bắt tạm giam và ép nạn nhân giữ bí mật với gia đình, chuyển toàn bộ tiền tiết kiệm sang "tài khoản tạm giữ" để chứng minh trong sạch.

Tin nhắn mẫu (giả lập):

> "Dạ chào anh/chị, em là nhân viên ngân hàng vừa gọi từ số 0900000201 ạ. Do tài khoản mình chưa đồng bộ sinh trắc học CCCD gắn chip nên từ ngày mai sẽ bị tạm khóa chuyển khoản. Anh/chị không cần ra quầy đâu, bấm vào https://sinhtrac-nganhang.example/verify rồi quay khuôn mặt và gửi mã OTP giúp em để bên em cập nhật luôn trong chiều nay ạ."

## Dấu hiệu nhận biết

- Tự xưng là nhân viên ngân hàng hoặc cán bộ cơ quan nhà nước nhưng liên hệ từ số di động lạ, tài khoản mạng xã hội cá nhân hoặc gọi video qua ứng dụng nhắn tin.
- Thông báo khẩn về lỗi sinh trắc học, sai thông tin VNeID, nợ cước, giao dịch rửa tiền hoặc vụ án hình sự và thúc giục xử lý ngay lập tức.
- Yêu cầu cung cấp mật khẩu ngân hàng số, mã OTP, thông tin thẻ hoặc quay khuôn mặt theo hướng dẫn qua cuộc gọi video.
- Gửi tệp cài đặt `.apk` ngoài CH Play/App Store và hướng dẫn bật quyền Trợ năng (Accessibility) hoặc chia sẻ màn hình điện thoại.
- Yêu cầu giữ bí mật tuyệt đối với người thân, nhân viên ngân hàng và chuyển tiền vào tài khoản chỉ định để "kiểm tra nguồn tiền".

## Nguyên tắc cần nhớ

- Ngân hàng và cơ quan chức năng thường không làm việc qua Zalo/Telegram, và không yêu cầu chuyển tiền để chứng minh trong sạch hay mở khóa tài khoản.
- Tuyệt đối không đọc mã OTP, mật khẩu đăng nhập cho bất kỳ ai và không cài đặt tệp `.apk` gửi qua tin nhắn.
- Nếu bỗng nhiên nhận được tiền chuyển nhầm từ tài khoản lạ kèm người lạ gọi điện viện cớ liên kết VNeID, hãy giữ nguyên số tiền và làm việc trực tiếp với ngân hàng, không làm theo hướng dẫn của người gọi.

## Cách xác minh

1. Ngắt cuộc gọi ngay lập tức. Tự gọi số tổng đài chính thức in trên thẻ ngân hàng, trong ứng dụng Mobile Banking hoặc đến trực tiếp quầy giao dịch để kiểm tra.
2. Với cuộc gọi xưng danh công an, tòa án hay cơ quan nhà nước, liên hệ trực tiếp công an xã/phường nơi cư trú; cơ quan tố tụng làm việc bằng văn bản chính thức, và bạn có thể xác minh qua công an địa phương nơi cư trú.
3. Kiểm tra số điện thoại, đường dẫn hoặc tài khoản liên quan tại [Tra cứu](/tra-cuu). Không có báo cáo không có nghĩa là an toàn.
4. Dán nội dung cuộc trao đổi hoặc ảnh chụp tin nhắn vào [Phân tích](/phan-tich) để nhận cảnh báo ban đầu, nhưng vẫn luôn xác minh qua kênh chính thức.

## Nếu bạn đã làm theo

1. Gọi ngay tổng đài ngân hàng để khóa khẩn cấp thẻ, tài khoản ngân hàng số và đổi toàn bộ mật khẩu trên một thiết bị sạch khác.
2. Nếu đã cài tệp `.apk` lạ hoặc cấp quyền điều khiển từ xa, lập tức ngắt Wi-Fi/4G, rút SIM (nếu cần), gỡ ứng dụng lạ hoặc khôi phục cài đặt gốc thiết bị sau khi sao lưu dữ liệu cần thiết.
3. Giữ lại lịch sử cuộc gọi, ảnh chụp màn hình tin nhắn, đường dẫn, biên lai giao dịch và số tài khoản nhận tiền.
4. Trình báo ngay tại cơ quan công an gần nhất hoặc gửi tố giác tội phạm trực tuyến qua ứng dụng VNeID chính thức.

## Nguồn tham khảo

- Bộ Công an — Nâng cao cảnh giác trước 25 kịch bản lừa đảo trên không gian mạng năm 2026 và hướng dẫn phòng tránh cài ứng dụng VNeID giả mạo.
- Công an tỉnh Gia Lai và Báo Nhân Dân — Cảnh báo thủ đoạn tấn công sinh trắc học ngân hàng và chiêu chuyển nhầm tiền lấy cớ chưa liên kết VNeID (11/2026).

Nội dung giáo dục. Ví dụ, số điện thoại và đường dẫn trong bài là dữ liệu mẫu giả lập.
