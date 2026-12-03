"""Lỗi ứng dụng và handler trả ErrorResponse đúng format D11 (kiro.md §7, schemas/errors.py)."""

import logging
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas.errors import ERROR_HTTP_STATUS, ErrorBody, ErrorResponse

logger = logging.getLogger("app.errors")

# Mã lỗi cho HTTP 404 và 405 của framework. "method_not_allowed" chưa có trong contract,
# nên 405 tạm dùng "not_found". Đổi mã cần PR contract riêng.
_FRAMEWORK_CODES: dict[int, tuple[str, str]] = {
    404: ("not_found", "Không tìm thấy đường dẫn."),
    405: ("not_found", "Phương thức HTTP không được hỗ trợ cho đường dẫn này."),
}


class AppError(Exception):
    """Lỗi nghiệp vụ có mã chuẩn. Handler toàn cục đổi thành ErrorResponse."""

    def __init__(
        self,
        code: str,
        message: str,
        status: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        if code not in ERROR_HTTP_STATUS:
            raise ValueError(f"mã lỗi chưa có trong danh sách chuẩn: {code}")
        resolved = status if status is not None else ERROR_HTTP_STATUS[code]
        if resolved is None:
            raise ValueError(f"mã {code} không có HTTP status mặc định, cần truyền status")
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = resolved
        self.details = details


def error_json(
    code: str, message: str, status: int, details: dict[str, Any] | None = None
) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code=code, message=message, details=details))
    return JSONResponse(status_code=status, content=body.model_dump(mode="json"))


def internal_error_json() -> JSONResponse:
    # Không đưa stack trace hay nội dung exception ra ngoài.
    return error_json("internal_error", "Lỗi hệ thống, vui lòng thử lại sau.", 500)


def not_implemented() -> AppError:
    return AppError("not_implemented", "Chức năng này chưa được triển khai.", 501)


def error_responses(*statuses: int) -> dict[int, dict[str, Any]]:
    """Khai báo response lỗi trong OpenAPI, dùng ErrorResponse cho mọi status."""
    return {status: {"model": ErrorResponse} for status in statuses}


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return error_json(exc.code, exc.message, exc.status, exc.details)


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    if exc.status_code in _FRAMEWORK_CODES:
        code, message = _FRAMEWORK_CODES[exc.status_code]
    elif exc.status_code >= 500:
        code, message = "internal_error", "Lỗi hệ thống, vui lòng thử lại sau."
    else:
        code, message = "validation_error", "Yêu cầu không hợp lệ."
    return error_json(code, message, exc.status_code)


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Chỉ trả vị trí và loại lỗi, không trả giá trị người dùng gửi (tránh lặp lại PII).
    fields = [{"loc": list(err["loc"]), "type": err["type"]} for err in exc.errors()]
    return error_json(
        "validation_error",
        "Dữ liệu gửi lên không hợp lệ.",
        422,
        {"fields": fields},
    )
