"""GeminiProvider: sinh nội dung qua Gemini API (`google-genai`).

Gói Free của Gemini dùng nội dung gửi đi để cải thiện sản phẩm của Google.
Chỉ dùng provider này với dữ liệu giả lập (kiro.md §12). Không đưa nội dung người dùng thật vào.
Gemini không dùng để embedding (kiro.md D4), nên lớp này không có `embed`.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.ai.providers.base import (
    ConcurrencyLimiter,
    call_with_backoff,
    sniff_image_mime,
    wrap_untrusted_text,
)
from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderError,
    ProviderThrottled,
    ProviderTimeout,
    ProviderUnavailable,
)
from app.schemas.assistant import ChatMessage

logger = logging.getLogger(__name__)

_CONFIG_CODES = frozenset({400, 401, 403})


def map_gemini_error(exc: Exception) -> ProviderError:
    """Ánh xạ lỗi SDK sang lỗi provider. Không giữ thông điệp gốc, vì có thể chứa nội dung."""
    if isinstance(exc, ProviderError):
        return exc
    code = getattr(exc, "code", None)
    if code == 429:
        return ProviderThrottled("Gemini bị giới hạn tốc độ")
    if code in _CONFIG_CODES:
        return ProviderConfigError(f"Gemini từ chối yêu cầu hoặc khóa (HTTP {code})")
    return ProviderUnavailable(f"Gemini lỗi (HTTP {code})")


class GeminiProvider:
    name = "gemini"

    def __init__(
        self,
        *,
        api_key: str,
        model_id: str,
        timeout_seconds: float = 60.0,
        max_concurrency: int = 4,
        retry_base_seconds: float = 0.5,
        client: Any | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("Thiếu GEMINI_API_KEY")
        self._model_id = model_id
        self._timeout = timeout_seconds
        self._retry_base = retry_base_seconds
        self._limiter = ConcurrencyLimiter(max_concurrency)
        self._client = client if client is not None else genai.Client(api_key=api_key)

    async def extract_json(
        self,
        *,
        system: str,
        text: str | None,
        images: list[bytes],
        schema: type[BaseModel],
    ) -> BaseModel:
        parts: list[types.Part] = []
        if text:
            parts.append(types.Part.from_text(text=wrap_untrusted_text(text)))
        for image in images:
            parts.append(types.Part.from_bytes(data=image, mime_type=sniff_image_mime(image)))
        if not parts:
            raise ProviderBadOutput("không có nội dung đầu vào")

        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=0.0,
        )
        contents = [types.Content(role="user", parts=parts)]
        response = await self._invoke(
            lambda: self._client.aio.models.generate_content(
                model=self._model_id, contents=contents, config=config
            )
        )
        raw = response.text
        if not raw:
            raise ProviderBadOutput("Gemini trả về rỗng")
        try:
            return schema.model_validate_json(raw)
        except ValidationError as exc:
            raise ProviderBadOutput("JSON của Gemini không khớp schema") from exc

    async def chat(self, *, system: str, messages: list[ChatMessage]) -> str:
        contents = [
            types.Content(
                role="model" if message.role == "assistant" else "user",
                parts=[types.Part.from_text(text=message.content)],
            )
            for message in messages
        ]
        config = types.GenerateContentConfig(system_instruction=system, temperature=0.2)
        response = await self._invoke(
            lambda: self._client.aio.models.generate_content(
                model=self._model_id, contents=contents, config=config
            )
        )
        reply = response.text
        if not reply:
            raise ProviderBadOutput("Gemini trả về rỗng")
        return reply

    async def _invoke(self, operation: Callable[[], Awaitable[Any]]) -> Any:
        """Chạy lệnh gọi có giới hạn đồng thời, timeout, và backoff khi bị throttle."""

        async def attempt() -> Any:
            try:
                return await self._limiter.run(
                    lambda: asyncio.wait_for(operation(), timeout=self._timeout)
                )
            except TimeoutError as exc:
                raise ProviderTimeout("Gemini quá thời gian chờ") from exc
            except ProviderError:
                raise
            except Exception as exc:
                raise map_gemini_error(exc) from exc

        return await call_with_backoff(attempt, base_seconds=self._retry_base)
