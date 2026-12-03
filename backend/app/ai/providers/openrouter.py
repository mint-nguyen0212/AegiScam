"""OpenRouterProvider: sinh nội dung qua OpenRouter (API tương thích OpenAI).

Mọi request bật `provider.zdr=true`, `provider.data_collection="deny"` và
`provider.require_parameters=true`. Nhờ vậy OpenRouter chỉ định tuyến tới endpoint không lưu dữ
liệu và hỗ trợ `response_format`. Nếu không có endpoint nào đáp ứng, OpenRouter trả lỗi và lớp
này ném lỗi cấu hình. Nội dung không được gửi tới nơi lưu dữ liệu (kiro.md §12).

Lớp này không có `embed`. Embedding dùng Voyage (kiro.md D3).
Thông điệp lỗi và log không chứa nội dung đầu vào.
"""

import base64
import logging
from typing import Any

import httpx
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
    ProviderThrottled,
    ProviderTimeout,
    ProviderUnavailable,
)
from app.schemas.assistant import ChatMessage

logger = logging.getLogger(__name__)

OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
APP_TITLE = "AegiScam"

# Chính sách dữ liệu áp cho mọi request (kiro.md §12). Không được bỏ.
_PROVIDER_POLICY: dict[str, Any] = {
    "zdr": True,
    "data_collection": "deny",
    "require_parameters": True,
}


def _content_of(response: httpx.Response) -> str:
    """Lấy nội dung tin nhắn trả về. Ném lỗi provider theo mã HTTP và cấu trúc phản hồi."""
    status = response.status_code
    if status == 200:
        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderBadOutput("Phản hồi của OpenRouter không phải JSON") from exc
        if not isinstance(payload, dict):
            raise ProviderBadOutput("Phản hồi của OpenRouter không đúng dạng")
        if "error" in payload:
            # OpenRouter đôi khi trả lỗi trong body với HTTP 200.
            raise ProviderUnavailable("OpenRouter trả lỗi trong nội dung phản hồi")
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise ProviderBadOutput("Phản hồi của OpenRouter thiếu choices")
        message = choices[0].get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise ProviderBadOutput("OpenRouter trả về nội dung rỗng")
        return content
    if status in (401, 403):
        raise ProviderConfigError(f"OpenRouter từ chối khóa (HTTP {status})")
    if status == 402:
        raise ProviderConfigError("Tài khoản OpenRouter hết credit (HTTP 402)")
    if status == 429:
        raise ProviderThrottled("OpenRouter bị giới hạn tốc độ")
    if status in (408, 504):
        raise ProviderTimeout("OpenRouter quá thời gian chờ")
    if status >= 500:
        raise ProviderUnavailable(f"OpenRouter lỗi (HTTP {status})")
    # Các mã 4xx còn lại, gồm lỗi chính sách dữ liệu khi không có endpoint ZDR, không chuyển
    # dự phòng: lặp lại ở provider khác không giải quyết được.
    raise ProviderConfigError(f"OpenRouter từ chối yêu cầu (HTTP {status})")


class OpenRouterProvider:
    def __init__(
        self,
        *,
        api_key: str,
        model_id: str,
        timeout_seconds: float = 60.0,
        max_concurrency: int = 2,
        retry_base_seconds: float = 0.5,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("Thiếu OPENROUTER_API_KEY")
        if not model_id:
            raise ProviderConfigError("Thiếu OPENROUTER_MODEL_ID")
        self._api_key = api_key
        self._model_id = model_id
        # Tên gồm model id, để router phân biệt hai model OpenRouter (chính và dự phòng).
        self.name = f"openrouter:{model_id}"
        self._retry_base = retry_base_seconds
        self._limiter = ConcurrencyLimiter(max_concurrency)
        self._client = httpx.AsyncClient(
            transport=transport, timeout=httpx.Timeout(timeout_seconds)
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def extract_json(
        self,
        *,
        system: str,
        text: str | None,
        images: list[bytes],
        schema: type[BaseModel],
    ) -> BaseModel:
        parts: list[dict[str, Any]] = []
        if text:
            parts.append({"type": "text", "text": wrap_untrusted_text(text)})
        for image in images:
            mime = sniff_image_mime(image)
            encoded = base64.b64encode(image).decode("ascii")
            parts.append(
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{encoded}"}}
            )
        if not parts:
            raise ProviderBadOutput("không có nội dung đầu vào")

        body = self._body(
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": parts},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "structured_output", "schema": schema.model_json_schema()},
            },
        )
        content = await self._complete(body)
        try:
            return schema.model_validate_json(content)
        except ValidationError as exc:
            raise ProviderBadOutput("JSON của OpenRouter không khớp schema") from exc

    async def chat(self, *, system: str, messages: list[ChatMessage]) -> str:
        body = self._body(
            messages=[{"role": "system", "content": system}]
            + [{"role": m.role, "content": m.content} for m in messages],
            temperature=0.2,
        )
        return await self._complete(body)

    def _body(
        self,
        *,
        messages: list[dict[str, Any]],
        response_format: dict[str, Any] | None = None,
        temperature: float = 0.0,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": self._model_id,
            "messages": messages,
            "temperature": temperature,
            "provider": dict(_PROVIDER_POLICY),
        }
        if response_format is not None:
            body["response_format"] = response_format
        return body

    async def _complete(self, body: dict[str, Any]) -> str:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "X-OpenRouter-Title": APP_TITLE,
        }

        async def send() -> httpx.Response:
            try:
                return await self._client.post(OPENROUTER_CHAT_URL, json=body, headers=headers)
            except httpx.TimeoutException as exc:
                raise ProviderTimeout("OpenRouter quá thời gian chờ") from exc
            except httpx.TransportError as exc:
                raise ProviderUnavailable("Không kết nối được OpenRouter") from exc

        async def attempt() -> str:
            response = await self._limiter.run(send)
            return _content_of(response)

        return await call_with_backoff(attempt, base_seconds=self._retry_base)
