"""Kiểm tra đầu vào upload của POST /api/reports/analyze theo D6 (kiro.md §7).

Mọi kiểm tra đều chạy trước khi ghi DB hoặc Storage. Kiểu file được xác định bằng magic bytes
(thư viện `filetype`), không dựa vào Content-Type hay đuôi file. Nội dung file không bao giờ
được đưa vào thông báo lỗi hay log.
"""

from __future__ import annotations

from dataclasses import dataclass

import filetype
from fastapi import UploadFile

from app.core.errors import AppError

MAX_IMAGES = 6
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_TEXT_CHARS = 5000
ALLOWED_IMAGE_MIMES: frozenset[str] = frozenset({"image/jpeg", "image/png", "image/webp"})


@dataclass(frozen=True)
class ValidatedImage:
    data: bytes
    mime: str


@dataclass(frozen=True)
class ValidatedSubmission:
    """Đầu vào đã kiểm tra. `images` giữ đúng thứ tự người dùng đã gửi."""

    text: str | None
    images: tuple[ValidatedImage, ...]


def normalize_text(text: str | None) -> str | None:
    """Kiểm tra độ dài (tính trên chuỗi gốc) rồi cắt khoảng trắng. Chuỗi rỗng coi như không có."""
    if text is None:
        return None
    if len(text) > MAX_TEXT_CHARS:
        raise AppError(
            "validation_error",
            f"Nội dung tối đa {MAX_TEXT_CHARS} ký tự.",
            422,
            {"field": "text", "max_chars": MAX_TEXT_CHARS},
        )
    stripped = text.strip()
    return stripped or None


def ensure_image_count(count: int) -> None:
    if count > MAX_IMAGES:
        raise AppError(
            "too_many_images",
            f"Tối đa {MAX_IMAGES} ảnh cho mỗi lần gửi",
            422,
            {"max_images": MAX_IMAGES},
        )


def ensure_has_input(text: str | None, image_count: int) -> None:
    if text is None and image_count == 0:
        raise AppError(
            "empty_input",
            "Cần nhập nội dung hoặc tải lên ít nhất một ảnh",
            422,
        )


async def read_image_limited(file: UploadFile) -> bytes:
    """Đọc tối đa MAX_IMAGE_BYTES + 1 byte để biết file vượt giới hạn mà không đọc hết file lớn."""
    data = await file.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise AppError(
            "file_too_large",
            "Ảnh vượt quá 5 MB",
            413,
            {"max_bytes": MAX_IMAGE_BYTES},
        )
    return data


def sniff_image_mime(data: bytes) -> str:
    """Trả MIME ảnh theo magic bytes. Báo 415 nếu không phải JPEG, PNG hoặc WEBP."""
    kind = filetype.guess(data)
    mime = kind.mime if kind is not None else None
    if mime not in ALLOWED_IMAGE_MIMES:
        raise AppError(
            "unsupported_media_type",
            "Chỉ chấp nhận ảnh JPEG, PNG hoặc WEBP",
            415,
        )
    return mime


async def validate_submission(
    text: str | None, files: list[UploadFile] | None
) -> ValidatedSubmission:
    """Kiểm tra toàn bộ đầu vào. Số lượng được kiểm tra trước khi đọc nội dung file."""
    clean_text = normalize_text(text)
    uploads = list(files or [])
    ensure_image_count(len(uploads))
    ensure_has_input(clean_text, len(uploads))
    images: list[ValidatedImage] = []
    for upload in uploads:
        data = await read_image_limited(upload)
        images.append(ValidatedImage(data=data, mime=sniff_image_mime(data)))
    return ValidatedSubmission(text=clean_text, images=tuple(images))
