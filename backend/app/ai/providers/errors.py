"""Lỗi của lớp provider.

Thuộc tính `fallback_eligible` quyết định router có chuyển sang provider dự phòng hay không
(kiro.md D4). Thông điệp lỗi không chứa nội dung đầu vào, chỉ mô tả loại lỗi.
"""


class ProviderError(Exception):
    """Gốc của mọi lỗi provider."""

    fallback_eligible: bool = False


class ProviderThrottled(ProviderError):
    """Bị giới hạn tốc độ (HTTP 429 hoặc ThrottlingException). Chuyển dự phòng sau khi backoff."""

    fallback_eligible = True


class ProviderTimeout(ProviderError):
    """Quá thời gian chờ. Chuyển dự phòng."""

    fallback_eligible = True


class ProviderUnavailable(ProviderError):
    """Dịch vụ lỗi phía máy chủ hoặc không kết nối được (5xx, lỗi mạng). Chuyển dự phòng."""

    fallback_eligible = True


class ProviderBadOutput(ProviderError):
    """Đầu ra không đúng schema hoặc rỗng. Thử lại cùng provider, không chuyển dự phòng (D4)."""

    fallback_eligible = False


class ProviderConfigError(ProviderError):
    """Thiếu hoặc sai cấu hình, khóa bị từ chối (HTTP 401/403), yêu cầu bị từ chối (400/413).

    Không chuyển dự phòng, vì lặp lại lỗi cấu hình ở provider khác không giải quyết được.
    """

    fallback_eligible = False


class ProviderQuotaExceeded(ProviderError):
    """Đã hết hạn mức gọi Bedrock trong ngày hoặc Bedrock bị tắt bằng cờ `bedrock_enabled`.

    Không chuyển sang Gemini: nội dung thật không được gửi cho Google (kiro.md §12).
    """

    fallback_eligible = False
