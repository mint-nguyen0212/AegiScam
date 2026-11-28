"""Thiết lập app: CORS theo CORS_ORIGINS và router của Bro được tự gắn khi có."""

import pytest
from fastapi.testclient import TestClient

from app.core.deps import get_settings
from app.main import create_app


@pytest.fixture(autouse=True)
def _fresh_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "https://frontend.example.test")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_cors_allows_configured_origin_only() -> None:
    client = TestClient(create_app())
    allowed = client.options(
        "/health",
        headers={
            "Origin": "https://frontend.example.test",
            "Access-Control-Request-Method": "GET",
        },
    )
    blocked = client.options(
        "/health",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert allowed.headers.get("access-control-allow-origin") == "https://frontend.example.test"
    assert "access-control-allow-origin" not in blocked.headers
