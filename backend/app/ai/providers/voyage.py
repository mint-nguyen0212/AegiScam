"""VoyageEmbedder: embedding qua Voyage AI (kiro.md D3).

Model mặc định `voyage-4-lite`, 1024 chiều. Không truyền `output_dimension`, để dùng số chiều
mặc định của model. Chỉ gửi văn bản đã che PII (`mask_text`), không gửi ảnh gốc (kiro.md §12).
Lỗi embedding không chuyển sang provider khác, vì vector của hai model không so sánh được.
"""

import json
import logging

import httpx

from app.ai.providers.base import ConcurrencyLimiter, call_with_backoff
from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderThrottled,
    ProviderTimeout,
    ProviderUnavailable,
)

logger = logging.getLogger(__name__)

VOYAGE_EMBEDDINGS_URL = "https://api.voyageai.com/v1/embeddings"
DEFAULT_EMBEDDING_DIM = 1024
_BATCH_SIZE = 64


class VoyageEmbedder:
    def __init__(
        self,
        *,
        api_key: str | None,
        model_id: str = "voyage-4-lite",
        dim: int = DEFAULT_EMBEDDING_DIM,
        timeout_seconds: float = 30.0,
        max_concurrency: int = 2,
        retry_base_seconds: float = 0.5,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.embedding_model = model_id
        self.embedding_dim = dim
        self._api_key = api_key or ""
        self._timeout = timeout_seconds
        self._retry_base = retry_base_seconds
        self._limiter = ConcurrencyLimiter(max_concurrency)
        self._client = httpx.AsyncClient(transport=transport, timeout=timeout_seconds)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not self._api_key:
            raise ProviderConfigError("Thiếu VOYAGE_API_KEY")
        vectors: list[list[float]] = []
        for start in range(0, len(texts), _BATCH_SIZE):
            batch = texts[start : start + _BATCH_SIZE]
            vectors.extend(await self._embed_batch(batch))
        return vectors

    async def embed_retrieval(self, texts: list[str], input_type: str) -> list[list[float]]:
        if input_type not in ("query", "document"):
            raise ValueError("invalid input_type")
        if not self._api_key:
            raise ProviderConfigError("Thiếu VOYAGE_API_KEY")
        result = []
        for start in range(0, len(texts), 64):
            result.extend(await self._embed_batch(texts[start : start + 64], input_type))
        return result

    async def _embed_batch(
        self, batch: list[str], input_type: str | None = None
    ) -> list[list[float]]:
        body = {"input": batch, "model": self.embedding_model}
        if input_type:
            body.update(input_type=input_type, truncation=False)
        headers = {"Authorization": f"Bearer {self._api_key}"}

        async def attempt() -> list[list[float]]:
            async def send() -> httpx.Response:
                try:
                    return await self._client.post(
                        VOYAGE_EMBEDDINGS_URL,
                        json=body,
                        headers=headers,
                        timeout=self._timeout,
                    )
                except httpx.TimeoutException as exc:
                    raise ProviderTimeout("Voyage quá thời gian chờ") from exc
                except httpx.TransportError as exc:
                    raise ProviderUnavailable("Không kết nối được Voyage") from exc

            response = await self._limiter.run(send)
            return self._parse(response, expected=len(batch))

        return await call_with_backoff(attempt, base_seconds=self._retry_base)

    def _parse(self, response: httpx.Response, *, expected: int) -> list[list[float]]:
        status = response.status_code
        if status in (401, 403):
            raise ProviderConfigError(f"Voyage từ chối khóa (HTTP {status})")
        if status == 429:
            raise ProviderThrottled("Voyage bị giới hạn tốc độ")
        if status == 504:
            raise ProviderTimeout("Voyage quá thời gian chờ")
        if status >= 500:
            raise ProviderUnavailable(f"Voyage lỗi (HTTP {status})")
        if status != 200:
            raise ProviderConfigError(f"Voyage từ chối yêu cầu (HTTP {status})")

        try:
            payload = response.json()
        except json.JSONDecodeError as exc:
            raise ProviderBadOutput("Phản hồi của Voyage không phải JSON") from exc
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list) or len(data) != expected:
            raise ProviderBadOutput("Số vector của Voyage không khớp số đầu vào")

        ordered = sorted(data, key=lambda item: int(item.get("index", -1)))
        vectors: list[list[float]] = []
        for item in ordered:
            vector = item.get("embedding")
            if not isinstance(vector, list) or len(vector) != self.embedding_dim:
                raise ProviderBadOutput(
                    f"Vector của Voyage có {len(vector) if isinstance(vector, list) else 'lỗi'}"
                    f" chiều, cần {self.embedding_dim}"
                )
            vectors.append([float(x) for x in vector])
        return vectors
