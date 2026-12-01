"""Ngưỡng, trọng số và câu thông báo của quy tắc quyết định (B-08, B-09; kiro.md D1, D4, D5).

Ngưỡng đối chiếu (T_KNOWN, T_STRONG, T_VARIANT) được chọn bằng `eval/calibrate_thresholds.py`
trên tập dev, chưa chạm tập test. Đổi giá trị cần ghi lý do và bảng calibrate vào
docs/AI_DESIGN.md.
"""

from dataclasses import dataclass
from typing import Final

# Nội dung dưới số ký tự này, và không có ảnh đọc được, thì không gọi mô hình.
MIN_TEXT_CHARS: Final = 12

# Mức tin cậy tối thiểu để coi kết quả là có dấu hiệu. Dưới ngưỡng thì chỉ trả
# `insufficient_evidence`.
MIN_CONFIDENCE: Final = 0.5

# "Có chỉ báo" là một trong bốn điều kiện sau:
#   1. Có hành động bị yêu cầu (chuyển tiền, gửi OTP, bấm liên kết, cài ứng dụng...).
#   2. Có thủ thuật tâm lý (thúc ép thời gian, lợi nhuận cao bất thường, giả danh cơ quan...).
#   3. Có ít nhất một thực thể `suspect` hợp lệ (số điện thoại, tài khoản, tên miền).
#   4. Có ít nhất một đoạn văn bản đáng ngờ được trích ra.
# Không có chỉ báo nào thì luôn `insufficient_evidence`. Ứng viên `novel_candidate` cần
# ít nhất MIN_INDICATORS chỉ báo.
MIN_INDICATORS: Final = 2

# Từ HIGH_RISK_INDICATORS chỉ báo trở lên thì risk_level là `high`.
HIGH_RISK_INDICATORS: Final = 3


@dataclass(frozen=True)
class Thresholds:
    """Ngưỡng đối chiếu. `known` và `variant` áp dụng cho điểm tổng hợp của ứng viên.

    `variant_enabled` mặc định False: nhánh variant tạm tắt (quyết định 4B). Khi tắt, mọi ứng
    viên trong khoảng [variant, known) không được gắn nhãn variant.
    """

    known: float
    strong: float
    variant: float
    variant_enabled: bool = False


# Trọng số điểm tổng hợp: score = W_SIMILARITY*sim + W_ENTITY*trùng_thực_thể + W_SCENARIO*cùng_nhóm.
# Tổng bằng 1. Trọng số chọn trước, không calibrate, để ngưỡng là phần duy nhất được chỉnh.
W_SIMILARITY: Final = 0.6
W_ENTITY: Final = 0.25
W_SCENARIO: Final = 0.15

# Ngưỡng tương đồng từ khóa (Jaccard trên tập từ) để coi hai thủ thuật/hành động là giống nhau.
PHRASE_SIMILARITY_MIN: Final = 0.4

# Số điểm giống và điểm khác tối đa được nêu cho mỗi campaign khớp.
MAX_POINTS: Final = 3

# Giá trị đã calibrate trên dev bằng eval/calibrate_thresholds.py (ràng buộc: không nhận nhầm
# known). Trên dev, variant = known nên khoảng [variant, known) rỗng: nhánh variant không kích
# hoạt ở cấu hình này. Đừng sửa tay mà không chạy lại calibrate và ghi lý do vào AI_DESIGN.md.
DEFAULT_THRESHOLDS: Final = Thresholds(known=0.65, strong=0.90, variant=0.65)

# Giới hạn của B-08, không phải lỗi. Đây là kết quả khi không khớp campaign đã duyệt nào.
NOT_MATCHED_LIMITATION: Final = (
    "Chưa đối chiếu với chiến dịch đã biết. Đây chỉ là ứng viên cần người xác minh, "
    "không phải chiến dịch đã được xác nhận."
)
MATCHING_UNAVAILABLE_LIMITATION: Final = (
    "Chưa đối chiếu được với chiến dịch đã biết. Kết quả chỉ dựa trên thực thể và chỉ báo "
    "trong nội dung."
)
MATCHED_LIMITATION: Final = (
    "Kết quả đối chiếu dựa trên độ tương đồng nội dung và thực thể trùng với chiến dịch đã "
    "duyệt. Cần người xác minh trước khi kết luận."
)
BLOCKLIST_ABSENCE_LIMITATION: Final = "Không có trong Blocklist không đồng nghĩa với an toàn."
BLOCKLIST_HIT_LIMITATION: Final = (
    "Có thực thể đã có trong Blocklist. Kiểm tra mối liên hệ với chiến dịch trước khi kết luận."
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
NO_INDICATOR_REASON: Final = "Không thấy chỉ báo lừa đảo nào trong nội dung đã gửi."
FEW_INDICATORS_REASON: Final = (
    "Chỉ thấy {count} dấu hiệu, chưa đủ ngưỡng {minimum} để xem xét như ứng viên chiến dịch mới."
)
NOVEL_REASON: Final = (
    "Nội dung có nhiều dấu hiệu lừa đảo nhưng chưa đối chiếu được với chiến dịch đã biết. "
    "Đây là ứng viên cần người xác minh xem xét."
)
KNOWN_REASON: Final = (
    "Nội dung khớp với một chiến dịch đã được duyệt, dựa trên độ tương đồng và thực thể trùng. "
    "Cần người xác minh trước khi kết luận."
)
VARIANT_REASON: Final = (
    "Nội dung giống một chiến dịch đã được duyệt nhưng có điểm khác. "
    "Đây là biến thể cần người xác minh."
)
