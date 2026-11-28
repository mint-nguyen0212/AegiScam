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
def test_unconfigured_getter_raises_503(getter: Callable[[], object]) -> None:
    with pytest.raises(AppError) as info:
        getter()
    assert info.value.status == 503
    assert info.value.code == "service_not_configured"


def test_unconfigured_dependency_returns_503_in_d11_format() -> None:
    app = create_app()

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
