"""Format lỗi chung (kiro.md D11) và danh sách mã lỗi chuẩn (Teammate sở hữu).

Mã lỗi viết snake_case tiếng Anh. Thông điệp `message` viết tiếng Việt (kiro.md D10).

`ERROR_HTTP_STATUS` ghi status HTTP khi mã lỗi trả trực tiếp trong response.
Mã có `None` không trả HTTP riêng: lỗi nằm trong `ReportResponse.error` của báo cáo đã xử lý xong.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

ERROR_HTTP_STATUS: dict[str, int | None] = {
    "validation_error": 422,
    "empty_input": 422,
    "too_many_images": 422,
    "file_too_large": 413,
    "unsupported_media_type": 415,
    "report_not_found": 404,
    "analysis_timeout": None,
    "provider_unavailable": None,
    "rate_limited": 429,
    "invalid_phone": 422,
    "invalid_bank_account": 422,
    "invalid_url": 422,
    "service_not_configured": 503,
    "already_contributed": 409,
    "report_not_ready": 409,
    "session_scope_mismatch": 409,
    "not_found": 404,
    "not_implemented": 501,
    "internal_error": 500,
}

# Mã lỗi chuẩn. `not_implemented` và `internal_error` do T-03 thêm vào (không có trong T-02 gốc).
ERROR_CODES: tuple[str, ...] = tuple(ERROR_HTTP_STATUS)


class ErrorBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: dict[str, Any] | None = None

    @field_validator("code")
    @classmethod
    def _code_is_known(cls, value: str) -> str:
        if value not in ERROR_HTTP_STATUS:
            raise ValueError(f"mã lỗi chưa có trong danh sách chuẩn: {value}")
        return value


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    error: ErrorBody = Field(...)
