"""Provider giả, chỉ dùng trong test. Không gọi mạng và không cần khóa.

Mỗi lần gọi lấy một lỗi trong danh sách `errors` nếu còn, rồi mới trả kết quả cố định.
Có thể đặt độ trễ và giới hạn đồng thời để kiểm tra semaphore.
"""

import asyncio
from typing import Any

from pydantic import BaseModel

from app.ai.providers.base import ConcurrencyLimiter
from app.ai.providers.errors import ProviderError
from app.schemas.assistant import ChatMessage


class StubGenerationProvider:
    def __init__(
        self,
        *,
        name: str = "stub",
        payload: dict[str, Any] | None = None,
        reply: str = "trả lời giả",
        errors: list[ProviderError] | None = None,
        delay_seconds: float = 0.0,
        max_concurrency: int = 4,
    ) -> None:
        self.name = name
        self.calls = 0
        self.peak_concurrency = 0
        self._payload = payload or {}
        self._reply = reply
        self._errors = list(errors or [])
        self._delay = delay_seconds
        self._limiter = ConcurrencyLimiter(max_concurrency)
        self._active = 0

    async def extract_json(
        self,
        *,
        system: str,
        text: str | None,
        images: list[bytes],
        schema: type[BaseModel],
    ) -> BaseModel:
        return await self._run(lambda: schema.model_validate(self._payload))

    async def chat(self, *, system: str, messages: list[ChatMessage]) -> str:
        return await self._run(lambda: self._reply)

    async def _run(self, produce: Any) -> Any:
        self.calls += 1

        async def call() -> Any:
            self._active += 1
            self.peak_concurrency = max(self.peak_concurrency, self._active)
            try:
                if self._delay:
                    await asyncio.sleep(self._delay)
                if self._errors:
                    raise self._errors.pop(0)
                return produce()
            finally:
                self._active -= 1

        return await self._limiter.run(call)


class StubCallBudget:
    """Bộ đếm giả cho test. Đếm số lần được hỏi. Đặt `allow = False` để từ chối mọi lượt."""

    def __init__(self, *, allow: bool = True) -> None:
        self.allow = allow
        self.calls = 0

    async def allow_call(self) -> bool:
        self.calls += 1
        return self.allow


class StubEmbedder:
    """Embedder giả: trả vector toàn số 0 với số chiều cố định. Có thể ép lỗi."""

    def __init__(
        self,
        *,
        model_id: str = "stub-embed",
        dim: int = 1024,
        error: ProviderError | None = None,
    ) -> None:
        self.embedding_model = model_id
        self.embedding_dim = dim
        self.calls = 0
        self._error = error

    async def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        if self._error is not None:
            raise self._error
        return [[0.0] * self.embedding_dim for _ in texts]
