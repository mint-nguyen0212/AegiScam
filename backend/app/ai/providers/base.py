"""Tiện ích và Protocol dùng chung cho các provider.

- `GenerationProvider`: phần sinh nội dung (trích JSON, chat). Provider chính và dự phòng
  đều thuộc loại này. Embedding tách riêng, xem `Embedder`.
- `ConcurrencyLimiter`: giới hạn số lệnh gọi đồng thời bằng semaphore.
- `call_with_backoff`: thử lại khi bị throttle, backoff mũ có jitter.
- `sniff_image_mime`: nhận diện ảnh theo magic bytes, không tin đuôi file (kiro.md D6).
- `wrap_untrusted_text`: bọc nội dung người dùng trong thẻ phân tách (kiro.md §12).
"""

import asyncio
import re
from collections.abc import Awaitable, Callable
from typing import Protocol

from pydantic import BaseModel
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)

from app.ai.providers.errors import ProviderThrottled
from app.schemas.assistant import ChatMessage


class GenerationProvider(Protocol):
    name: str

    async def extract_json(
        self,
        *,
        system: str,
        text: str | None,
        images: list[bytes],
        schema: type[BaseModel],
    ) -> BaseModel: ...

    async def chat(self, *, system: str, messages: list[ChatMessage]) -> str: ...


class Embedder(Protocol):
    embedding_model: str
    embedding_dim: int

    async def embed(self, texts: list[str]) -> list[list[float]]: ...


class CallBudget(Protocol):
    """Bộ đếm hạn mức gọi Bedrock. `allow_call()` trả False khi đã hết hạn mức trong ngày
    hoặc khi Bedrock đang bị tắt. Triển khai bằng bảng đếm trong Supabase (kiro.md §12)."""

    async def allow_call(self) -> bool: ...


class ConcurrencyLimiter:
    """Giới hạn số lệnh gọi đồng thời tới một provider."""

    def __init__(self, limit: int) -> None:
        if limit < 1:
            raise ValueError("limit phải >= 1")
        self._semaphore = asyncio.Semaphore(limit)

    async def run[T](self, call: Callable[[], Awaitable[T]]) -> T:
        async with self._semaphore:
            return await call()


async def call_with_backoff[T](
    call: Callable[[], Awaitable[T]],
    *,
    attempts: int = 3,
    base_seconds: float = 0.5,
    max_seconds: float = 8.0,
) -> T:
    """Gọi lại khi gặp `ProviderThrottled`, chờ theo backoff mũ có jitter.

    Các lỗi khác không được thử lại ở đây. Hết số lần thử thì ném lại lỗi gốc.
    """
    retrying = AsyncRetrying(
        stop=stop_after_attempt(attempts),
        wait=wait_random_exponential(multiplier=base_seconds, max=max_seconds),
        retry=retry_if_exception_type(ProviderThrottled),
        reraise=True,
    )
    return await retrying(call)


_IMAGE_MIMES = frozenset({"image/jpeg", "image/png", "image/webp"})


def sniff_image_mime(data: bytes) -> str:
    """Trả MIME của ảnh theo magic bytes. Ném `ValueError` nếu không phải jpeg, png hoặc webp."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    raise ValueError("ảnh không phải jpeg, png hoặc webp")


_CLOSING_TAG = re.compile(r"</?\s*untrusted_content\s*>", re.IGNORECASE)


def wrap_untrusted_text(text: str) -> str:
    """Bọc nội dung không tin cậy. Thẻ giả bên trong bị đổi để không đóng khối sớm."""
    neutral = _CLOSING_TAG.sub("[untrusted_content]", text)
    return f"<untrusted_content>\n{neutral}\n</untrusted_content>"


__all__ = [
    "ConcurrencyLimiter",
    "Embedder",
    "GenerationProvider",
    "call_with_backoff",
    "sniff_image_mime",
    "wrap_untrusted_text",
]
