"""BedrockProxyProvider: gọi Bedrock qua Lambda Function URL `aegis-bedrock-proxy`.

Render không có khóa AWS nên không gọi Bedrock trực tiếp (kiro.md §12). Mỗi lệnh gọi gửi
header `x-aegis-key`. Lambda kiểm khóa trước khi gọi Bedrock. Hợp đồng HTTP nằm trong
`aws/lambda_proxy/README.md`.
"""

import base64
import logging
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError

from app.ai.providers.base import (
    CallBudget,
    ConcurrencyLimiter,
    call_with_backoff,
    sniff_image_mime,
)
from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderQuotaExceeded,
    ProviderThrottled,
    ProviderTimeout,
    ProviderUnavailable,
)
from app.schemas.assistant import ChatMessage

logger = logging.getLogger(__name__)

_CONFIG_STATUSES = frozenset({400, 401, 403, 404, 405, 413})


def _map_response(response: httpx.Response) -> dict[str, Any]:
    """Trả phần JSON của phản hồi thành công, hoặc ném lỗi provider theo mã HTTP."""
    status = response.status_code
    if status == 200:
        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderBadOutput("Phản hồi của Lambda không phải JSON") from exc
        if not isinstance(payload, dict):
            raise ProviderBadOutput("Phản hồi của Lambda không đúng dạng")
        return payload
    if status == 401:
        raise ProviderConfigError("Lambda từ chối x-aegis-key (kiểm tra BEDROCK_PROXY_SECRET)")
    if status == 422:
        raise ProviderBadOutput("Bedrock không trả về kết quả đúng định dạng")
    if status == 429:
        raise ProviderThrottled("Bedrock bị giới hạn tốc độ")
    if status == 504:
        raise ProviderTimeout("Bedrock quá thời gian chờ")
    if status in _CONFIG_STATUSES:
        raise ProviderConfigError(f"Lambda từ chối yêu cầu (HTTP {status})")
    raise ProviderUnavailable(f"Lambda hoặc Bedrock lỗi (HTTP {status})")


class BedrockProxyProvider:
    name = "bedrock"

    def __init__(
        self,
        *,
        url: str,
        secret: str,
        budget: CallBudget,
        timeout_seconds: float = 60.0,
        max_concurrency: int = 2,
        retry_base_seconds: float = 0.5,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not url:
            raise ProviderConfigError("Thiếu BEDROCK_PROXY_URL")
        if not secret:
            raise ProviderConfigError("Thiếu BEDROCK_PROXY_SECRET")
        if budget is None:
            raise ProviderConfigError("Thiếu bộ đếm hạn mức (CallBudget)")
        self._url = url
        self._secret = secret
        self._budget = budget
        self._timeout = timeout_seconds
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
        body = {
            "operation": "extract_json",
            "system": system,
            "text": text,
            "images": [
                {
                    "mime": sniff_image_mime(image),
                    "data": base64.b64encode(image).decode("ascii"),
                }
                for image in images
            ],
            "schema": schema.model_json_schema(),
        }
        payload = await self._post(body)
        result = payload.get("result")
        if not isinstance(result, dict):
            raise ProviderBadOutput("Lambda không trả về JSON có cấu trúc")
        try:
            return schema.model_validate(result)
        except ValidationError as exc:
            raise ProviderBadOutput("JSON của Bedrock không khớp schema") from exc

    async def chat(self, *, system: str, messages: list[ChatMessage]) -> str:
        body = {
            "operation": "chat",
            "system": system,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
        }
        payload = await self._post(body)
        reply = payload.get("result")
        if not isinstance(reply, str) or not reply:
            raise ProviderBadOutput("Lambda không trả về nội dung chat")
        return reply

    async def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        headers = {"x-aegis-key": self._secret, "content-type": "application/json"}

        async def send() -> httpx.Response:
            try:
                return await self._client.post(self._url, json=body, headers=headers)
            except httpx.TimeoutException as exc:
                raise ProviderTimeout("Lambda quá thời gian chờ") from exc
            except httpx.TransportError as exc:
                raise ProviderUnavailable("Không kết nối được Lambda") from exc

        async def attempt() -> dict[str, Any]:
            # Kiểm tra trước mỗi lần thử, kể cả lần thử lại sau throttle: mỗi lượt là một lần gọi
            # Bedrock và tính vào hạn mức.
            if not await self._budget.allow_call():
                raise ProviderQuotaExceeded("Đã hết hạn mức gọi Bedrock hoặc Bedrock đang tắt")
            response = await self._limiter.run(send)
            return _map_response(response)

        return await call_with_backoff(attempt, base_seconds=self._retry_base)
