"""Ngưỡng và câu thông báo của quy tắc quyết định (B-08, kiro.md D1, D4, D5).

Ngưỡng được chọn trước khi chạy eval trên tập dev. Đổi ngưỡng cần ghi lý do vào docs/AI_DESIGN.md.
"""

from typing import Final

# Nội dung dưới số ký tự này, và không có ảnh đọc được, thì không gọi mô hình.
MIN_TEXT_CHARS: Final = 12

# Mức tin cậy tối thiểu để coi kết quả là có dấu hiệu. Dưới ngưỡng thì chỉ trả
# `insufficient_evidence`.
MIN_CONFIDENCE: Final = 0.5

# "Có chỉ báo" là một trong bốn điều kiện sau. Cần ít nhất MIN_INDICATORS điều kiện đúng:
#   1. Có hành động bị yêu cầu (chuyển tiền, gửi OTP, bấm liên kết, cài ứng dụng...).
#   2. Có thủ thuật tâm lý (thúc ép thời gian, lợi nhuận cao bất thường, giả danh cơ quan...).
#   3. Có ít nhất một thực thể `suspect` hợp lệ (số điện thoại, tài khoản, tên miền).
#   4. Có ít nhất một đoạn văn bản đáng ngờ được trích ra.
MIN_INDICATORS: Final = 2

# Từ HIGH_RISK_INDICATORS chỉ báo trở lên thì risk_level là `high`, dưới đó là `medium`.
HIGH_RISK_INDICATORS: Final = 3

# Giới hạn của B-08, không phải lỗi. Bước đối chiếu với campaign đã duyệt là B-09.
NOT_MATCHED_LIMITATION: Final = (
    "Chưa đối chiếu với chiến dịch đã biết. Đây chỉ là ứng viên cần người xác minh, "
    "không phải chiến dịch đã được xác nhận."
)
BLOCKLIST_ABSENCE_LIMITATION: Final = "Không có trong Blocklist không đồng nghĩa với an toàn."
BLOCKLIST_HIT_LIMITATION: Final = (
    "Có thực thể đã có trong Blocklist. Bước đối chiếu với chiến dịch đã biết chưa được bật "
    "ở bản này, nên kết quả chưa phản ánh đầy đủ."
)
MODEL_ASSIST_LIMITATION: Final = (
    "Kết quả do AI tạo ra để hỗ trợ người xác minh, không thay thế việc xác minh của con người."
)
SKIPPED_LIMITATION: Final = (
    "Nội dung quá ngắn hoặc không có ảnh đọc được, nên chưa gọi mô hình phân tích."
)
EXTRACTION_FAILED_LIMITATION: Final = (
    "Hệ thống chưa phân tích được nội dung sau nhiều lần thử. Hãy thử lại hoặc gửi nội dung rõ hơn."
)
UNREADABLE_IMAGE_LIMITATION: Final = "Có {count} ảnh không đọc được nên không đưa vào phân tích."
LOW_QUALITY_IMAGE_LIMITATION: Final = "Một số ảnh bị mờ, chữ đọc được có thể sai."

SAFETY_RECOMMENDATION: Final = (
    "Không chuyển tiền, không cung cấp mã OTP hay mật khẩu cho người gửi yêu cầu. "
    "Hãy xác minh qua kênh chính thức trước khi làm theo."
)

# Câu mô tả cho từng kết quả quyết định (tiếng Việt, không chứa nội dung người dùng).
NO_CONTENT_REASON: Final = "Chưa có đủ nội dung để phân tích."
EXTRACTION_FAILED_REASON: Final = "Hệ thống chưa phân tích được nội dung này."
NONE_DETECTED_REASON: Final = "Không thấy dấu hiệu lừa đảo rõ ràng trong nội dung đã gửi."
LOW_CONFIDENCE_REASON: Final = "Có một số dấu hiệu nhưng mức tin cậy thấp, chưa đủ để kết luận."
FEW_INDICATORS_REASON: Final = (
    "Chỉ thấy {count} dấu hiệu, chưa đủ ngưỡng {minimum} để xem xét như ứng viên chiến dịch mới."
)
NOVEL_REASON: Final = (
    "Nội dung có nhiều dấu hiệu lừa đảo nhưng chưa đối chiếu được với chiến dịch đã biết. "
    "Đây là ứng viên cần người xác minh xem xét."
)
