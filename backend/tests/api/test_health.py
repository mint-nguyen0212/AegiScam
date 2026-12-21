"""GET /health và kết nối DB."""

import logging

import pytest
from fastapi.testclient import TestClient

from app.core import db
from app.core.config import Settings
from app.core.deps import get_database_ok, get_settings
from app.main import create_app


def _client_with_db(db_ok: bool) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, AI_MODE="stub")
    app.dependency_overrides[get_database_ok] = lambda: db_ok
    return TestClient(app)


def test_health_is_ok_when_db_reachable() -> None:
    response = _client_with_db(True).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "ai_mode": "stub", "db": "ok"}


def test_health_is_503_with_db_down_when_db_unreachable() -> None:
    response = _client_with_db(False).get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "error", "ai_mode": "stub", "db": "down"}


def test_health_reports_ai_mode_from_settings() -> None:
    app = create_app()
    app.dependency_overrides[get_database_ok] = lambda: True
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, AI_MODE="real")
    response = TestClient(app).get("/health")
    assert response.json()["ai_mode"] == "real"


async def test_ping_without_database_url_is_down_without_connecting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_if_called(*_: object) -> bool:
        raise AssertionError("không được kết nối khi chưa có DATABASE_URL")

    monkeypatch.setattr(db, "_select_one", fail_if_called)
    assert await db.ping_database(None) is False
    assert await db.ping_database("") is False


async def test_ping_returns_true_when_select_one_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "_select_one", lambda url: True)
    assert await db.ping_database("postgresql://ok") is True


async def test_ping_failure_is_false_and_does_not_log_host(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def refuse(url: str) -> bool:
        raise RuntimeError("could not connect to secret-db-host.internal")

    monkeypatch.setattr(db, "_select_one", refuse)
    caplog.set_level(logging.WARNING, logger="app.db")

    assert await db.ping_database("postgresql://u:p@secret-db-host.internal/x") is False
    assert "secret-db-host" not in caplog.text
    assert "exc_type=RuntimeError" in caplog.text
