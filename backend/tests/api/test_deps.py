"""Getter DI: bản chưa cài trả 503 service_not_configured, pipeline theo AI_MODE."""

from collections.abc import Callable
from typing import Annotated

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from app.ai.stub import StubPipeline
from app.core.config import Settings
from app.core.deps import (
    get_campaign_repository,
    get_chat_store,
    get_contribution_store,
    get_entity_lookup,
    get_pipeline,
    get_report_reader,
    get_settings,
)
from app.core.errors import AppError
from app.main import create_app
from app.schemas.errors import ErrorResponse

_UNCONFIGURED_GETTERS = (
    get_entity_lookup,
    get_campaign_repository,
    get_report_reader,
    get_chat_store,
    get_contribution_store,
)


@pytest.mark.parametrize("getter", _UNCONFIGURED_GETTERS)
def test_unconfigured_getter_raises_503(getter: Callable[..., object]) -> None:
    with pytest.raises(AppError) as info:
        if getter in (get_report_reader, get_entity_lookup, get_campaign_repository):
            # Hai getter này nhận Settings. Không có DATABASE_URL thì phải báo 503.
            getter(Settings(_env_file=None, DATABASE_URL=None))
        else:
            getter()
    assert info.value.status == 503
    assert info.value.code == "service_not_configured"


def test_report_reader_is_wired_when_database_url_is_set(monkeypatch) -> None:
    from app.repositories.reports import PgReportRepository

    class _FakePool:
        def connection(self):  # pragma: no cover - không được gọi trong test này
            raise AssertionError("không mở kết nối khi chỉ dựng repository")

    monkeypatch.setattr("app.core.db.get_sync_pool", lambda url: _FakePool())
    settings = Settings(_env_file=None, DATABASE_URL="postgresql://u:p@localhost:5432/db")
    reader = get_report_reader(settings)
    assert isinstance(reader, PgReportRepository)


def test_campaign_repository_is_wired_with_stored_embedding_spec(monkeypatch) -> None:
    from contextlib import contextmanager

    from app.repositories.campaigns import PgCampaignRepository

    class _Cursor:
        def fetchall(self):
            return [("voyage-4-lite", 1024)]

    class _Conn:
        def execute(self, query, params=None):
            return _Cursor()

    class _Pool:
        @contextmanager
        def connection(self):
            yield _Conn()

    monkeypatch.setattr("app.core.db.get_sync_pool", lambda url: _Pool())
    settings = Settings(_env_file=None, DATABASE_URL="postgresql://u:p@localhost:5432/db")
    repo = get_campaign_repository(settings)
    assert isinstance(repo, PgCampaignRepository)
    assert repo.embedding_model == "voyage-4-lite"
    assert repo.embedding_dim == 1024


def test_entity_lookup_is_wired_when_database_url_is_set(monkeypatch) -> None:
    from app.repositories.blocklist import PgBlocklistRepository
    from app.services.entity_lookup import PgEntityLookup

    class _FakePool:
        def connection(self):  # pragma: no cover - không được gọi khi chỉ dựng đối tượng
            raise AssertionError("không mở kết nối khi chỉ dựng repository")

    monkeypatch.setattr("app.core.db.get_sync_pool", lambda url: _FakePool())
    settings = Settings(_env_file=None, DATABASE_URL="postgresql://u:p@localhost:5432/db")
    lookup = get_entity_lookup(settings)
    assert isinstance(lookup, PgEntityLookup)
    assert isinstance(lookup._repository, PgBlocklistRepository)


def test_unconfigured_dependency_returns_503_in_d11_format() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, DATABASE_URL=None)

    async def needs_reader(
        _reader: Annotated[object, Depends(get_report_reader)],
    ) -> dict[str, str]:
        return {"ok": "yes"}

    app.add_api_route("/__test/needs-reader", needs_reader)
    response = TestClient(app).get("/__test/needs-reader")

    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "service_not_configured"
    ErrorResponse.model_validate(body)


def test_pipeline_in_stub_mode_is_stub_pipeline() -> None:
    pipeline = get_pipeline(Settings(_env_file=None, AI_MODE="stub"))
    assert isinstance(pipeline, StubPipeline)


def test_pipeline_in_real_mode_is_503_not_a_silent_stub() -> None:
    with pytest.raises(AppError) as info:
        get_pipeline(Settings(_env_file=None, AI_MODE="real"))
    assert info.value.status == 503
    assert info.value.code == "service_not_configured"
