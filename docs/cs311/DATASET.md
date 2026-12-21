# Phạm vi dữ liệu

Nguồn trực tiếp là sáu Markdown trong data/sample/knowledge. Registry [sources.json](../../data/rag/sources.json) khôi phục tham khảo từ README mẫu. Các liên kết bên dưới hỗ trợ chủ đề cụ thể. Chưa có bước người duyệt xác thực từng nhận định. Không suy ra tác giả chiến dịch hoặc thực thể lừa đảo từ nội dung bài báo.

| Bài | Chunk | Nguồn tìm thấy | Phạm vi |
|---|---:|---|---|
| tuyen-dung-gia | 5 | [Công an TP. Hải Phòng](https://congan.haiphong.gov.vn/Tin-An-ninh-trat-tu/Canh-bao-thu-doan-lua-dao-bang-hinh-thuc-tuyen-cong-tac-vien-xu-ly-don-hang-cho-cac-trang-thuong-mai-dien-tu-171717.html?lang=1) | Tuyển cộng tác viên giả mạo sàn |
| mao-danh-ngan-hang-co-quan | 6 | [Công an tỉnh Gia Lai](https://congan.gialai.gov.vn/vi/news/canh-giac-canh-bao/canh-bao-thu-doan-tan-cong-be-khoa-sinh-trac-hoc-tai-khoan-ngan-hang-16328.html) | Không quét mặt, đọc OTP theo yêu cầu qua mạng |
| dau-tu | 5 | [Bộ Công an](https://www.bocongan.gov.vn/bai-viet/canh-bao-thu-doan-du-do-tham-gia-dau-tu-tai-chinh-san-chung-khoan-tien-ao-tren-khong-gian-mang-d22-t44828) | Dụ đầu tư tài chính qua mạng |
| vay-ung-tien | 6 | [Công an tỉnh Lâm Đồng](https://congan.lamdong.gov.vn/canh-bao-thu-doan-lua-dao-vay-tien-online-tren-mang-xa-hoi--nguoi-dan-tuyet-doi-khong-chu-quan-N5502.aspx) | Yêu cầu phí vay và dựng lỗi chuyển khoản |
| phi-truoc | 5 | [Công an TP. Cần Thơ](https://congan.cantho.gov.vn/tuyen-truyen-pho-bien-giao-duc-phap-luat/canh-giac-voi-tin-nhan-trung-thuong-gia-tri-cao-11047.html) | Trúng thưởng không đăng ký |
| phishing | 5 | [Báo Điện tử Chính phủ](https://cms.baochinhphu.vn/canh-bao-tin-nhan-sms-mao-danh-napas-de-danh-cap-tai-khoan-ngan-hang-102261125190833346.htm) | SMS mạo danh NAPAS để lấy thông tin thẻ |

17 mục located, S5 và S15 conflicting vì ngày hoặc ấn bản chưa khớp, S12 unverified. Cần đối chiếu văn bản pháp lý trước khi dùng nhận định về Thông tư 50. Bài vay gốc có suy luận về cùng đường dây. Hai đoạn đó đã bị loại khi lập index. Mở bài gốc vẫn thấy nội dung cũ. Tất cả bài và chiến dịch vẫn là dữ liệu mẫu.

Mapping 8 campaign được duyệt theo mục 5.2. primary 1, related và response 0,5, none 0. Override chunk ưu tiên hơn section rồi đến bài. Hai nhánh sinh trắc học và đe dọa pháp lý loại boost chéo. Hoàn tiền qua chat chưa có bài riêng.

## QA

24 snapshot tạo có kiểm soát, mỗi snapshot hai câu, không dùng raw chat hay test Analysis. model_info.provider là controlled_fixture. mode real chỉ mô phỏng đường xử lý report đủ điều kiện, không hàm ý đã chạy extraction. Chia 16 dev và 32 test. Tám nhóm gồm kiến thức chung, phụ thuộc báo cáo, mơ hồ, đặc thù campaign, đa chủ đề, hành động, thiếu dữ kiện và ngoài phạm vi. Ba cặp câu giống nhau với vụ việc khác nhau nằm cùng split. Có match sai chủ ý và matching unavailable. Chỉ có câu đơn, chưa đánh giá lịch sử nhiều lượt.

[Bản rà soát v2](QA_REVIEW.md) lưu nguồn theo từng ý và tách phần tham chiếu chỉ dành cho K. JSONL v1 lưu ở data/rag/eval/archive/v1. pilot01 và retrieval01 chỉ dùng v1. Dev v2 và Test v2.1 đã khóa sau khi đối chiếu chữ ký, ghi YES theo ủy quyền và kiểm tra tập hỗ trợ từng fact. Mỗi fact K có thể có nhiều nguồn thay thế. Gold là hợp các ID hợp lệ. E và policy không thêm vào gold retrieval. Chia theo hồ sơ, 8 dev và 16 test. Xem [SHA-256](results/freeze.json).

[Mapping](../../data/rag/campaign_knowledge.json) bao gồm cv-don-hang-nhanh, bank-xac-minh-tai-khoan, bank-canh-bao-giao-dich, dau-tu-sinh-loi-24h, vay-nhanh-khong-the-chap, nhan-qua-trung-thuong, xac-minh-tai-khoan-online và ho-tro-hoan-tien-gia. Quan hệ nhiều–nhiều có chủ đích. [Thống kê](../../data/rag/indexes/kb-v1/statistics.json) ghi 20.419 ký tự. Bài ngân hàng và vay mỗi bài 6 chunk, bốn bài còn lại mỗi bài 5. Câu hỏi và corpus cùng miền hẹp nên không suy rộng sang tài liệu chưa thấy, ca thực hoặc ảnh đầu vào.
