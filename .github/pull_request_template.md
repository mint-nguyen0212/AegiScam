## Task
<!-- ID task (ví dụ B-05, T-08) và mục đích ngắn gọn -->

## Thay đổi chính
-

## Cách kiểm tra
<!-- Lệnh đã chạy và kết quả (dán đầu ra hoặc ảnh chụp) -->

## Checklist
- [ ] Đã chạy lint và test cục bộ (xem `.kiro/steering/kiro.md` §14)
- [ ] PR chỉ đụng một vùng (không trộn frontend với AI)
- [ ] **Có đụng vùng chung không?** (`schemas/`, contract, `ai/interfaces.py`, migration, `.github/`, `.env.example`, `kiro.md`, bảo mật, consent, PII)
  - [ ] Không
  - [ ] Có: đã nhờ người còn lại review, và gắn label `contract` nếu đổi hợp đồng API
- [ ] Đã cập nhật `docs/contracts/` và ví dụ JSON (nếu đổi contract)
- [ ] Không chứa khóa, `.env`, ảnh người dùng thật hay dữ liệu nhạy cảm

## Bàn giao / Yêu cầu
<!-- Việc người còn lại cần làm tiếp, hoặc file họ sẽ dùng -->

## Mock / fake đang dùng
<!-- "Không có", hoặc liệt kê mock/fake dùng do thiếu artifact của người còn lại -->
