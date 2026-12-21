"""ProviderRouter: bộ định tuyến provider, triển khai `LLMProvider` (kiro.md D4).

- `extract_json` và `chat`: gọi provider chính. Lỗi throttle, timeout hoặc unavailable thì
  chuyển sang provider dự phòng (nếu có). Lỗi đầu ra sai schema thì thử lại cùng provider
  tối đa 2 lần, rồi ném lỗi để pipeline trả `insufficient_evidence`. Lỗi cấu hình không chuyển.
- `embed`: luôn dùng embedder (Voyage). Không có dự phòng, vì vector của hai model khác nhau
  không so sánh được. Lỗi được ném ra để pipeline bỏ bước so khớp.

Router chỉ ghi log tên provider, loại lỗi và thời lượng. Không ghi nội dung.
"""

import functools
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel

from app.ai.providers.base import CallBudget, Embedder, GenerationProvider
from app.ai.providers.bedrock_proxy import BedrockProxyProvider
from app.ai.providers.config import AIProviderSettings
from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderError,
    ProviderUnavailable,
)
from app.ai.providers.gemini import GeminiProvider
from app.ai.providers.openrouter import OpenRouterProvider
from app.ai.providers.voyage import VoyageEmbedder
from app.schemas.assistant import ChatMessage

logger = logging.getLogger(__name__)

MAX_BAD_OUTPUT_RETRIES = 2


class ProviderRouter:
    name = "router"

    def __init__(
        self,
        *,
        primary: GenerationProvider,
        fallback: GenerationProvider | None,
        embedder: Embedder,
    ) -> None:
        if fallback is not None and fallback.name == primary.name:
            raise ValueError("provider dự phòng không được trùng provider chính")
        self._primary = primary
        self._fallback = fallback
        self._embedder = embedder
        self.embedding_model = embedder.embedding_model
        self.embedding_dim = embedder.embedding_dim

    async def extract_json(
        self,
        *,
        system: str,
        text: str | None,
        images: list[bytes],
        schema: type[BaseModel],
    ) -> BaseModel:
        return await self._route(
            "extract_json",
            lambda provider: provider.extract_json(
                system=system, text=text, images=images, schema=schema
            ),
        )

    async def chat(self, *, system: str, messages: list[ChatMessage]) -> str:
        return await self._route(
            "chat",
            lambda provider: provider.chat(system=system, messages=messages),
        )

    async def embed_retrieval(self, texts: list[str], input_type: str) -> list[list[float]]:
        if not isinstance(self._embedder, VoyageEmbedder):
            raise ValueError("Voyage required for knowledge retrieval")
        return await self._embedder.embed_retrieval(texts, input_type)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        started = time.perf_counter()
        try:
            vectors = await self._embedder.embed(texts)
        except ProviderError as exc:
            logger.warning(
                "provider=embed model=%s loi=%s",
                self.embedding_model,
                type(exc).__name__,
            )
            raise
        logger.info(
            "provider=embed model=%s ok ms=%d",
            self.embedding_model,
            _elapsed_ms(started),
        )
        return vectors

    async def _route[T](
        self,
        operation: str,
        call: Callable[[GenerationProvider], Awaitable[T]],
    ) -> T:
        primary = self._primary
        try:
            return await _with_bad_output_retry(primary, operation, call)
        except ProviderError as exc:
            if not exc.fallback_eligible or self._fallback is None:
                raise
            primary_failure = exc
            fallback = self._fallback
            logger.warning(
                "chuyen_du_phong op=%s tu=%s sang=%s loi=%s",
                operation,
                primary.name,
                fallback.name,
                type(exc).__name__,
            )

        try:
            return await _with_bad_output_retry(fallback, operation, call)
        except ProviderBadOutput:
            raise
        except ProviderError:
            logger.warning("ca_hai_provider_loi op=%s", operation)
            raise ProviderUnavailable(
                "Cả provider chính và dự phòng đều không trả lời được"
            ) from primary_failure


async def _with_bad_output_retry[T](
    provider: GenerationProvider,
    operation: str,
    call: Callable[[GenerationProvider], Awaitable[T]],
) -> T:
    """Gọi provider. Thử lại khi đầu ra sai schema, tối đa `MAX_BAD_OUTPUT_RETRIES` lần."""
    retries = 0
    while True:
        started = time.perf_counter()
        try:
            result = await call(provider)
        except ProviderBadOutput:
            if retries >= MAX_BAD_OUTPUT_RETRIES:
                logger.warning(
                    "provider=%s op=%s loi=bad_output het_luot_thu", provider.name, operation
                )
                raise
            retries += 1
            logger.info(
                "provider=%s op=%s thu_lai_bad_output lan=%d", provider.name, operation, retries
            )
            continue
        except ProviderError as exc:
            logger.warning(
                "provider=%s op=%s loi=%s ms=%d",
                provider.name,
                operation,
                type(exc).__name__,
                _elapsed_ms(started),
            )
            raise
        logger.info("provider=%s op=%s ok ms=%d", provider.name, operation, _elapsed_ms(started))
        return result


def _elapsed_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)


def _secret(value: Any) -> str | None:
    """Lấy giá trị từ SecretStr. Trả None nếu chưa đặt."""
    if value is None:
        return None
    return value.get_secret_value()


def make_generation_provider(
    name: str,
    settings: AIProviderSettings,
    budget: CallBudget | None = None,
    *,
    openrouter_model_id: str | None = None,
) -> GenerationProvider:
    """Dựng provider sinh nội dung theo tên: `bedrock`, `gemini` hoặc `openrouter`.

    Bedrock bắt buộc có `budget` (fail-closed). Không có bộ đếm thì không dựng được.
    """
    if name == "bedrock":
        if budget is None:
            raise ProviderConfigError(
                "Bedrock cần bộ đếm hạn mức (CallBudget). Không có bộ đếm thì không dựng được."
            )
        return BedrockProxyProvider(
            url=settings.BEDROCK_PROXY_URL,
            secret=_secret(settings.BEDROCK_PROXY_SECRET) or "",
            budget=budget,
        )
    if name == "gemini":
        api_key = _secret(settings.GEMINI_API_KEY)
        if not api_key:
            raise ProviderConfigError("Thiếu GEMINI_API_KEY")
        return GeminiProvider(api_key=api_key, model_id=settings.GEMINI_MODEL_ID)
    if name == "openrouter":
        api_key = _secret(settings.OPENROUTER_API_KEY)
        if not api_key:
            raise ProviderConfigError("Thiếu OPENROUTER_API_KEY")
        return OpenRouterProvider(
            api_key=api_key,
            model_id=openrouter_model_id or settings.OPENROUTER_MODEL_ID,
        )
    raise ValueError(
        f"provider không hợp lệ: {name!r} (chỉ nhận 'bedrock', 'gemini' hoặc 'openrouter')"
    )


def build_provider_router(
    settings: AIProviderSettings,
    *,
    budget: CallBudget | None = None,
) -> ProviderRouter:
    """Dựng router từ cấu hình. Lỗi cấu hình được ném ngay khi dựng, không đợi lúc gọi."""
    primary_name = settings.AI_PROVIDER
    fallback_name = settings.AI_FALLBACK_PROVIDER or None
    same_kind = fallback_name == primary_name
    same_openrouter_model = settings.OPENROUTER_FALLBACK_MODEL_ID == settings.OPENROUTER_MODEL_ID
    if same_kind and (primary_name != "openrouter" or same_openrouter_model):
        raise ValueError("AI_FALLBACK_PROVIDER không được trùng AI_PROVIDER")
    primary = make_generation_provider(primary_name, settings, budget)
    fallback = (
        make_generation_provider(
            fallback_name,
            settings,
            budget,
            openrouter_model_id=settings.OPENROUTER_FALLBACK_MODEL_ID,
        )
        if fallback_name
        else None
    )
    embedder = VoyageEmbedder(
        api_key=_secret(settings.VOYAGE_API_KEY),
        model_id=settings.VOYAGE_MODEL_ID,
    )
    return ProviderRouter(primary=primary, fallback=fallback, embedder=embedder)


def primary_model_label(settings: AIProviderSettings) -> tuple[str, str]:
    """(provider, model_id) của provider chính, dùng để ghi vào `model_info`. Không chứa khóa.

    Khi chuyển sang dự phòng, kết quả vẫn ghi nhãn provider chính. Log của router ghi provider
    thực tế đã trả lời.
    """
    if settings.AI_PROVIDER == "openrouter":
        return "openrouter", settings.OPENROUTER_MODEL_ID
    if settings.AI_PROVIDER == "gemini":
        return "gemini", settings.GEMINI_MODEL_ID
    return "bedrock", "lambda-proxy"


@functools.cache
def get_provider_router() -> ProviderRouter:
    """Router dùng chung, đọc cấu hình từ `backend/.env` và biến môi trường.

    Chưa truyền `budget`. Với `AI_PROVIDER=bedrock` hàm này ném lỗi cấu hình cho đến khi
    T-04 nối `PgAiBudget` vào `core/deps.py` (fail-closed, xem K1 trong AI_DESIGN.md).
    """
    return build_provider_router(AIProviderSettings())


__all__ = [
    "MAX_BAD_OUTPUT_RETRIES",
    "ProviderRouter",
    "build_provider_router",
    "get_provider_router",
    "make_generation_provider",
    "primary_model_label",
]
