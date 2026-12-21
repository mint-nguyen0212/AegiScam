"""Getter dependency injection (kiro.md §6). Router lấy dịch vụ qua Depends(...).

Các getter chưa có bản cài thật trả 503 service_not_configured khi được gọi. Các task sau
(T-04, T-05, T-06, T-10, T-12) thay phần thân bằng bản thật. Test dùng app.dependency_overrides.
"""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from fastapi import Depends

from app.ai.interfaces import (
    AnalysisPipeline,
    ChatStore,
    ContributionStore,
    EntityLookup,
    LLMProvider,
    ReportReader,
)
from app.ai.pipeline import build_pipeline
from app.ai.providers.config import AIProviderSettings
from app.ai.providers.errors import ProviderError
from app.ai.providers.router import get_provider_router, primary_model_label
from app.ai.retrieval.service import Retriever, preload
from app.core.config import Settings
from app.core.db import ping_database
from app.core.errors import AppError
from app.repositories.blocklist import PgBlocklistRepository
from app.repositories.campaigns import PgCampaignRepository, read_stored_embedding_spec
from app.repositories.outbreak_stats import PgOutbreakStatsRepository
from app.schemas.analysis import ModelInfo
from app.services.analysis_runner import AllowCall, ReportStore
from app.services.entity_lookup import PgEntityLookup
from app.services.storage import EvidenceStorage

if TYPE_CHECKING:
    # Chỉ để kiểm tra kiểu. Không import lúc chạy: psycopg có thể không dùng được (core/db.py).
    from app.repositories.reports import PgReportRepository


@lru_cache
def get_settings() -> Settings:
    return Settings()


def _not_configured() -> AppError:
    return AppError("service_not_configured", "Dịch vụ này chưa được cấu hình trên máy chủ.", 503)


def get_pipeline(settings: Annotated[Settings, Depends(get_settings)]) -> AnalysisPipeline:
    if settings.AI_MODE == "stub":
        return build_pipeline(mode="stub")
    # Chế độ real cần provider router và Blocklist (DB). Thiếu cấu hình thì trả 503,
    # không bao giờ trả StubPipeline thay thế (kiro.md §4 mục 13).
    try:
        provider_name, model_id = primary_model_label(AIProviderSettings())
        return build_pipeline(
            mode="real",
            entity_lookup=get_entity_lookup(settings),
            campaigns=get_campaign_repository(settings),
            provider=get_provider_router(),
            model_info=ModelInfo(
                provider=provider_name, model_id=model_id, mode="real", is_stub=False
            ),
        )
    except (ProviderError, ValueError) as exc:
        raise _not_configured() from exc


def get_blocklist_repository(
    settings: Annotated[Settings, Depends(get_settings)],
) -> PgBlocklistRepository:
    if settings.DATABASE_URL is None:
        raise _not_configured()
    from app.core.db import get_sync_pool

    return PgBlocklistRepository(get_sync_pool(settings.DATABASE_URL.get_secret_value()))


def get_entity_lookup(
    settings: Annotated[Settings, Depends(get_settings)],
) -> EntityLookup:
    return PgEntityLookup(get_blocklist_repository(settings))


def get_campaign_repository(
    settings: Annotated[Settings, Depends(get_settings)],
) -> PgCampaignRepository:
    """Repository Ổ dịch. Đọc model và số chiều embedding đã lưu để matcher kiểm tra (D4)."""
    if settings.DATABASE_URL is None:
        raise _not_configured()
    from app.core.db import get_sync_pool

    pool = get_sync_pool(settings.DATABASE_URL.get_secret_value())
    model, dim = read_stored_embedding_spec(pool)
    return PgCampaignRepository(pool, embedding_model=model, embedding_dim=dim)


def get_outbreak_stats_repository(
    settings: Annotated[Settings, Depends(get_settings)],
) -> PgOutbreakStatsRepository:
    """Repository thống kê bản đồ Ổ dịch (D12). Không có DB thì 503, không trả số giả."""
    if settings.DATABASE_URL is None:
        raise _not_configured()
    from app.core.db import get_sync_pool

    return PgOutbreakStatsRepository(get_sync_pool(settings.DATABASE_URL.get_secret_value()))


def _report_repository(settings: Settings) -> "PgReportRepository":
    if settings.DATABASE_URL is None:
        raise _not_configured()
    # Import tại chỗ để deps không kéo repository (và psycopg) khi chưa cần.
    from app.core.db import get_sync_pool
    from app.repositories.reports import PgReportRepository

    return PgReportRepository(get_sync_pool(settings.DATABASE_URL.get_secret_value()))


def get_report_reader(settings: Annotated[Settings, Depends(get_settings)]) -> ReportReader:
    return _report_repository(settings)


def get_report_store(settings: Annotated[Settings, Depends(get_settings)]) -> ReportStore:
    """Kho báo cáo cho luồng phân tích (tạo, ghi kết quả, đọc GET). Cùng repository với reader."""
    return _report_repository(settings)


@lru_cache
def _supabase_client(url: str, service_key: str) -> Any:
    # Import tại chỗ: SDK chỉ cần khi có cấu hình Storage. Tạo client không gọi mạng.
    from supabase import create_client

    return create_client(url, service_key)


def get_evidence_storage(settings: Annotated[Settings, Depends(get_settings)]) -> EvidenceStorage:
    if settings.SUPABASE_URL is None or settings.SUPABASE_SERVICE_ROLE_KEY is None:
        raise _not_configured()
    client = _supabase_client(
        settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY.get_secret_value()
    )
    return EvidenceStorage(
        client,
        bucket=settings.SUPABASE_STORAGE_BUCKET,
        default_ttl_seconds=settings.SIGNED_URL_TTL_SECONDS,
    )


def get_budget_gate(settings: Annotated[Settings, Depends(get_settings)]) -> AllowCall:
    """Cổng hạn mức gọi Bedrock trong ngày (kiro.md §12). Đếm trong bảng `ai_usage_daily`."""
    if settings.DATABASE_URL is None:
        raise _not_configured()
    from app.ai.providers.config import AIProviderSettings
    from app.core.db import get_sync_pool
    from app.repositories.ai_budget import PgAiBudget

    limit = AIProviderSettings().BEDROCK_DAILY_CALL_LIMIT
    budget = PgAiBudget(get_sync_pool(settings.DATABASE_URL.get_secret_value()))

    async def allow_call() -> bool:
        return await budget.allow_call(limit)

    return allow_call


def get_chat_store() -> ChatStore:
    # Không khai báo Depends(get_settings): test_deps gọi getter này không tham số và kỳ vọng 503.
    settings = get_settings()
    if settings.DATABASE_URL is None:
        raise _not_configured()
    from app.core.db import get_sync_pool
    from app.repositories.chat import PgChatStore

    return PgChatStore(get_sync_pool(settings.DATABASE_URL.get_secret_value()))


def get_contribution_store() -> ContributionStore:
    # Không khai báo Depends(get_settings): giữ chữ ký không tham số như get_chat_store.
    settings = get_settings()
    if settings.DATABASE_URL is None:
        raise _not_configured()
    from app.core.db import get_sync_pool
    from app.repositories.contributions import PgContributionStore

    return PgContributionStore(get_sync_pool(settings.DATABASE_URL.get_secret_value()))


async def get_database_ok(settings: Annotated[Settings, Depends(get_settings)]) -> bool:
    database_url = settings.DATABASE_URL.get_secret_value() if settings.DATABASE_URL else None
    return await ping_database(database_url)


def get_chat_provider(settings: Annotated[Settings, Depends(get_settings)]) -> LLMProvider:
    """LLM cho trợ lý hỏi đáp (B-10). Dùng chung router provider với pipeline (kiro.md D4).

    Chế độ stub không gọi mô hình, nên trả 503 thay vì một câu trả lời giả.
    """
    if settings.AI_MODE == "stub":
        raise AppError(
            "service_not_configured",
            "Trợ lý hỏi đáp chưa bật ở chế độ giả lập.",
            503,
        )
    try:
        return get_provider_router()
    except (ProviderError, ValueError) as exc:
        raise _not_configured() from exc


def get_retriever(
    settings: Annotated[Settings, Depends(get_settings)],
    provider: Annotated[LLMProvider, Depends(get_chat_provider)],
) -> Retriever | None:
    if not settings.ASSISTANT_RAG_ENABLED or settings.AI_MODE != "real":
        return None
    return Retriever(
        preload(settings.KNOWLEDGE_INDEX_VERSION),
        provider,
        settings.ASSISTANT_RAG_MODE,
        settings.KNOWLEDGE_TOP_K,
        settings.KNOWLEDGE_CAMPAIGN_LAMBDA,
        settings.KNOWLEDGE_RETRIEVAL_TIMEOUT_SECONDS,
    )
