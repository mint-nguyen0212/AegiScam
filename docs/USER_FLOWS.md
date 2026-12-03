# User Flow AegiScam: MVP và Post-MVP

Tài liệu này mô tả luồng người dùng và đánh dấu từng bước thuộc MVP hay Post-MVP. Số trong ngoặc là ID task trong `docs/tasks/TASKS.md`. Khi có mâu thuẫn với `.kiro/steering/kiro.md`, `kiro.md` thắng.

Nhãn:
- **[MVP]**: làm trong MVP.
- **[MVP-P1]**: làm trong MVP, thuộc mức P1. Không cắt.
- **[Post-MVP]**: không triển khai trong MVP.

Tên "Kháng Thể" trong bản flow gốc chưa được xác nhận. Trong code và tài liệu, tính năng này gọi là "Trợ lý AI". Dùng "Trợ lý AI" cho đến khi có xác nhận khác.

---

## UF1: Phân tích bằng chứng

1. **[MVP]** Trang chủ → Phân tích (T-07, T-08).
2. **[MVP]** Nhập văn bản và/hoặc tải tối đa 6 ảnh. Xem trước, sắp xếp, xóa ảnh (T-08). Kiểm tra giới hạn D6 ở backend (T-05).
3. **[MVP]** Gửi → tạo một report, trả `report_id` (T-05). Mỗi lần gửi là một report, nhiều ảnh là nhiều evidence của cùng report.
4. **[MVP]** OCR và vision, trích xuất văn bản và thực thể, gom evidence của một report (B-08). Chỉ entity `suspect` được đưa vào Blocklist workflow (D2).
5. **[MVP]** AI phân tích kịch bản. Đối chiếu với campaign đã duyệt. Trả một trong bốn kết quả (B-09).
6. **[MVP]** Hiển thị kết quả: khớp chiến dịch đã biết, biến thể, kịch bản mới tiềm năng, hoặc chưa đủ bằng chứng (T-08). Khi không thấy dấu hiệu lừa đảo rõ ràng, trả `insufficient_evidence` và UI nói rõ điều đó (D1).
7. **[MVP]** Hỏi Trợ lý AI về kết quả (B-10, T-12).
8. **[MVP]** Đóng góp dữ liệu ẩn danh sau kết quả. Xem UF4-A.
9. **Đã bỏ khỏi MVP:** "Gửi báo cáo bổ sung". Không có endpoint. Kiến trúc chỉ cho một lần gửi là một report (`kiro.md` §4 mục 2).

Thay đổi so với bản gốc: "Liên kết nội dung và tái dựng ngữ cảnh" thu hẹp thành "gom evidence của một report" (bước 4). Liên kết giữa các report không có trong đặc tả.

---

## UF2: Tra cứu Blocklist

1. **[MVP]** Trang chủ → Tra cứu (T-09).
2. **[MVP]** Chọn loại: URL hoặc tên miền (`type=url`), số điện thoại, hoặc tài khoản ngân hàng (T-06, T-09).
3. **[MVP]** Chuẩn hóa và kiểm tra hợp lệ. Dữ liệu sai trả lỗi `invalid_*` (T-06).
4. **[MVP]** Tra Blocklist. Không gọi LLM, không tự mở URL (T-06).
5. **[MVP]** Kết quả: đã ghi nhận, đang xác minh, hoặc chưa ghi nhận. Trường hợp "chưa ghi nhận" luôn hiển thị disclaimer: không có nghĩa là an toàn (`kiro.md` §4 mục 4).
6. **[MVP]** Chi tiết, khuyến nghị, và liên kết sang Phân tích (T-09).
7. **Đã bỏ khỏi MVP:** "Gửi báo cáo bổ sung" (xem UF1 bước 9). Dữ liệu Blocklist chỉ nạp từ seed.

---

## UF3: Ổ dịch và kiến thức

1. **[MVP]** Chọn mục Ổ dịch (T-11).
2. **[MVP]** Danh sách chiến dịch đã duyệt. Lọc theo thời gian, kịch bản, nhóm đối tượng (T-10, T-11). Người dùng công khai chỉ thấy `approved`.
3. **[MVP]** Chi tiết chiến dịch: tổng quan, diễn biến, thủ thuật, dấu hiệu nhận biết, bằng chứng đã che, biến thể (T-10, T-11).
4. **[MVP]** Hỏi Trợ lý AI trong chi tiết chiến dịch (B-10, T-12).
5. **[MVP-P1]** Thư viện kiến thức: danh sách chủ đề và bài hướng dẫn (B-12, T-13).
6. **[Post-MVP]** Dashboard Ổ dịch và theo dõi cảnh báo. Bảng `alerts` được giữ nguyên trong schema nhưng chưa có API hay UI.
7. **[Post-MVP]** Bộ lọc theo trạng thái campaign cho người dùng. Người dùng công khai chỉ thấy `approved` nên bộ lọc này không có ý nghĩa trong MVP.

---

## UF4: Đóng góp và bản đồ

### A. Đóng góp dữ liệu (MVP)

Luồng MVP: đồng ý → kiểm tra dữ liệu → ẩn danh → lưu → thông báo đã tiếp nhận. Không cần Operator.

1. **[MVP]** Khối đóng góp hiện sau kết quả phân tích, khi báo cáo đã `completed` và không phải stub (T-12).
2. **[MVP]** Người dùng đồng ý hoặc từ chối. Từ chối trả `declined` và không ghi gì. Từ chối không ảnh hưởng kết quả phân tích cá nhân (B-11).
3. **[MVP]** Người dùng tự chọn tỉnh/thành (tùy chọn) và nhóm đối tượng (tùy chọn). Không thu GPS, không tự lấy vị trí thiết bị, không thu phường/xã (D8). Có một ô đồng ý riêng, không bật sẵn: "Cho phép dùng đóng góp này vào thống kê tổng hợp công khai". Khi bật, trình duyệt gửi kèm một mã ngẫu nhiên (`reporter_token`) và server chỉ lưu giá trị băm của nó (D12).
4. **[MVP]** Kiểm tra dữ liệu: không chứa PII theo regex của B-07 (B-07, B-11).
5. **[MVP]** Ẩn danh: chỉ lưu tóm tắt đã che, scenario, thực thể kẻ lừa đảo đã chuẩn hóa, tỉnh/thành, nhóm đối tượng (B-11).
6. **[MVP]** Lưu với trạng thái `received` (B-11, migration `202611302345`).
7. **[MVP]** Thông báo theo lựa chọn: nếu không bật ô thống kê, "Đã tiếp nhận đóng góp. Dữ liệu chưa được xác minh và không dùng cho thống kê công khai"; nếu có bật, nêu rõ chỉ đóng góp gắn được với một chiến dịch đã biết, có chọn tỉnh/thành mới được tính, và số liệu chỉ hiện khi có ít nhất 5 người báo cáo khác nhau. Hai thông điệp cụ thể xem `docs/contracts/ai.md` §5; UI hiển thị nguyên văn `message` của server.

Đóng góp không làm gì thêm:
- Không chờ Operator để được tiếp nhận.
- Không tự tạo campaign hay dữ liệu blocklist đã xác minh.
- Không tự cập nhật `report_count`, `distinct_reporters`, hay `blocklist_entities.report_count`.
- Chỉ đóng góp có `stats_consent` mới vào thống kê bản đồ (D12). Đóng góp gửi trước khi có tính năng này không được đếm.

### B. Bản đồ Ổ dịch (MVP-P1)

8. **[MVP-P1]** Bản đồ tổng hợp ở cấp tỉnh/thành, theo MỘT chiến dịch được chọn (D12). Lọc theo kỳ: 7 ngày, 30 ngày, 90 ngày, tất cả (T-13).
9. **[MVP-P1]** Thống kê khu vực chỉ hiện khi có ít nhất 5 người báo cáo độc lập (k ≥ 5). Dưới ngưỡng thì ẩn số liệu (B-11, T-13).
10. **[MVP-P1]** Chọn một tỉnh/thành để xem danh sách ổ dịch liên quan (T-13).

### C. Post-MVP

11. **[Post-MVP]** AI phân cụm đóng góp.
12. **[Post-MVP]** Cập nhật lượt báo cáo của campaign từ đóng góp.
13. **[Post-MVP]** Hàng chờ xem xét (`pending_review`), duyệt và từ chối (`approved`, `rejected`), đưa ứng viên mới thành campaign công khai.

---

## Tóm tắt thay đổi so với bản flow gốc

| Mục | Thay đổi |
|---|---|
| Dashboard Ổ dịch, theo dõi cảnh báo | Chuyển sang Post-MVP |
| Gửi báo cáo bổ sung (UF1, UF2) | Bỏ khỏi MVP. Không có endpoint |
| Liên kết nội dung và tái dựng ngữ cảnh (UF1) | Thu hẹp thành gom evidence của một report |
| AI phân cụm đóng góp (UF4) | Chuyển sang Post-MVP |
| Cập nhật lượt báo cáo vào ổ dịch (UF4) | Chuyển sang Post-MVP |
| Hàng chờ xem xét và duyệt (UF4) | Chuyển sang Post-MVP |
| Lọc theo trạng thái (UF3) | Chuyển sang Post-MVP |
| Chọn khu vực (UF4) | Chỉ cấp tỉnh/thành, người dùng tự chọn (D8) |
| "Kháng Thể" (UF1, UF3) | Gọi là "Trợ lý AI" cho đến khi xác nhận |
