"""Getter dependency injection (kiro.md §6). Router lấy dịch vụ qua Depends(...).

Các getter chưa có bản cài thật trả 503 service_not_configured khi được gọi. Các task sau
(T-04, T-05, T-06, T-10, T-12) thay phần thân bằng bản thật. Test dùng app.dependency_overrides.
"""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.ai.interfaces import (
    AnalysisPipeline,
    CampaignRepository,
    ChatStore,
    ContributionStore,
    EntityLookup,
    ReportReader,
)
from app.ai.pipeline import build_pipeline
from app.core.config import Settings
from app.core.db import ping_database
from app.core.errors import AppError
from app.repositories.blocklist import PgBlocklistRepository
from app.services.entity_lookup import PgEntityLookup


@lru_cache
def get_settings() -> Settings:
    return Settings()


def _not_configured() -> AppError:
    return AppError("service_not_configured", "Dịch vụ này chưa được cấu hình trên máy chủ.", 503)


def get_pipeline(settings: Annotated[Settings, Depends(get_settings)]) -> AnalysisPipeline:
    try:
        return build_pipeline(mode=settings.AI_MODE)
    except NotImplementedError as exc:
        # Chế độ real chưa có pipeline thật (B-08). Không trả StubPipeline thay thế.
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


def get_campaign_repository() -> CampaignRepository:
    raise _not_configured()


def get_report_reader(settings: Annotated[Settings, Depends(get_settings)]) -> ReportReader:
    if settings.DATABASE_URL is None:
        raise _not_configured()
    # Import tại chỗ để deps không kéo repository (và psycopg) khi chưa cần.
    from app.core.db import get_sync_pool
    from app.repositories.reports import PgReportRepository

    return PgReportRepository(get_sync_pool(settings.DATABASE_URL.get_secret_value()))


def get_chat_store() -> ChatStore:
    raise _not_configured()


def get_contribution_store() -> ContributionStore:
    raise _not_configured()


async def get_database_ok(settings: Annotated[Settings, Depends(get_settings)]) -> bool:
    database_url = settings.DATABASE_URL.get_secret_value() if settings.DATABASE_URL else None
    return await ping_database(database_url)
