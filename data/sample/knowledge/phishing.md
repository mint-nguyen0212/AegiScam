---
slug: phishing
title: Tin nhắn và đường dẫn giả mạo (phishing)
scenario_family: phishing_link
summary: Kẻ gian gửi SMS Brandname giả, email hoặc tin nhắn chứa đường dẫn mạo danh ngân hàng, NAPAS, sàn thương mại điện tử để đánh cắp mật khẩu, thông tin thẻ và mã OTP.
is_sample: true
---

## Kịch bản thường gặp

Kẻ gian phát tán tin nhắn SMS, email hoặc tin nhắn trên ứng dụng chat mạo danh ngân hàng, tổ chức chuyển mạch tài chính (như NAPAS), sàn thương mại điện tử, nhà mạng hoặc đơn vị vận chuyển. Nội dung thường đánh vào tâm lý gấp gáp hoặc ham ưu đãi: thông báo điểm thưởng sắp hết hạn, cảnh báo tài khoản sắp bị khóa, yêu cầu hủy gói hội viên tự động trừ tiền hoặc mời truy cập cổng xử lý hoàn tiền đơn hàng.

Đáng chú ý, bằng cách sử dụng thiết bị phát sóng trạm BTS giả, kẻ gian có thể giả mạo tên hiển thị thương hiệu (SMS Brandname) để tin nhắn lừa đảo **chen thẳng vào chung luồng hội thoại SMS thật** mà bạn vẫn nhận thông báo biến động số dư hằng ngày. Khi bạn bấm đường dẫn đi kèm, trang web giả có giao diện giống hệt trang thật sẽ yêu cầu nhập tên đăng nhập, mật khẩu, số thẻ, ngày hết hạn, mã CVV và mã OTP. Chỉ cần một lần nhập mã OTP, thẻ của bạn có thể bị liên kết vào thiết bị thanh toán của kẻ gian hoặc tài khoản bị rút tiền ngay lập tức.

Tin nhắn mẫu (giả lập):

> "Thong bao: Quy khach co 12.500 diem thuong sap het han luc 23h59 hom nay. Vui long truy cap https://doidiem-thuong-nhanh.example/claim de xac nhan doi qua mien phi truoc khi diem bi huy."

## Dấu hiệu nhận biết

- Tin nhắn SMS hoặc email xưng danh ngân hàng, tổ chức tài chính nhưng **có kèm đường dẫn truy cập website** để đăng nhập, đổi điểm thưởng hoặc xác minh tài khoản.
- Tên miền lạ, dùng đường dẫn rút gọn, viết sai chính tả tên thương hiệu hoặc thêm hậu tố không thuộc hệ thống chính thức.
- Nội dung tạo áp lực thời gian rất ngắn ("hết hạn lúc 23h59 hôm nay", "xác nhận trong 15 phút") để ngăn bạn kiểm tra lại.
- Trang đích yêu cầu nhập đồng thời mật khẩu đăng nhập, số thẻ, mã CVV và mã OTP, hoặc mời tải tệp `.apk` ngoài kho ứng dụng.
- Có biểu tượng ổ khóa (HTTPS) vẫn không bảo đảm là trang thật, vì trang giả mạo hoàn toàn có thể đăng ký chứng chỉ HTTPS.

## Nguyên tắc và checklist trước khi bấm đường dẫn

- **Căn cứ quan trọng cần nhớ:** Theo khoản 3 Điều 17 Thông tư 50/2024/TT-NHNN của Ngân hàng Nhà nước, ngân hàng và tổ chức tín dụng **không gửi tin nhắn SMS hoặc email có chứa đường dẫn liên kết** truy cập trang thông tin điện tử cho khách hàng (trừ trường hợp khách hàng chủ động yêu cầu).
- Tin nhắn nằm chung luồng SMS cũ của ngân hàng vẫn có thể là tin giả do trạm BTS giả phát tán.
- Bạn có thể tự mở ứng dụng ngân hàng hoặc sàn mua sắm chính thức trên điện thoại để kiểm tra thay vì bấm vào đường dẫn trong tin nhắn không?

## Cách xác minh

1. Tuyệt đối không bấm vào đường dẫn trong tin nhắn nghi ngờ. Tự mở ứng dụng chính thức trên điện thoại hoặc tự gõ địa chỉ website quen thuộc để kiểm tra thông báo và điểm thưởng.
2. Gọi số tổng đài chính thức in trên thẻ ngân hàng hoặc website chính thống để xác thực nội dung tin nhắn.
3. Kiểm tra đường dẫn, tên miền và số điện thoại tại [Tra cứu](/tra-cuu). Không có báo cáo không có nghĩa là an toàn.
4. Dán nội dung tin nhắn vào [Phân tích](/phan-tich) để nhận gợi ý nhận diện ban đầu.

## Nếu bạn đã nhập thông tin

1. Gọi ngay tổng đài ngân hàng để khóa khẩn cấp thẻ hoặc tài khoản thanh toán nếu đã lỡ nhập số thẻ, mã CVV hoặc mã OTP.
2. Đổi ngay mật khẩu đăng nhập trên ứng dụng chính thức, đăng xuất khỏi toàn bộ thiết bị lạ và kiểm tra danh sách thiết bị đang liên kết thẻ.
3. Rà soát lịch sử giao dịch gần nhất; nếu phát hiện giao dịch trái phép, lập tức đề nghị ngân hàng ghi nhận khiếu nại.
4. Nếu đã lỡ tải và cài tệp `.apk`, ngắt kết nối mạng, gỡ ứng dụng đó và kiểm tra các quyền truy cập đã cấp.
5. Lưu lại ảnh chụp tin nhắn, đường dẫn giả mạo và trình báo cơ quan công an nơi cư trú hoặc qua ứng dụng VNeID.

## Nguồn tham khảo

- Ngân hàng Nhà nước Việt Nam — Thông tư số 50/2024/TT-NHNN về an toàn, bảo mật cho việc cung cấp dịch vụ trực tuyến trong ngành Ngân hàng.
- Báo Điện tử Chính phủ, Báo Gia Lai và Báo Tin tức (TTXVN) — Cảnh báo tin nhắn SMS giả chen ngang luồng thông báo thật của ngân hàng và SMS mạo danh NAPAS (2026).

Nội dung giáo dục. Ví dụ, tên miền và đường dẫn trong bài là dữ liệu mẫu giả lập.
