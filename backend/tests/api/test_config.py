"""Cấu hình nền tảng (kiro.md §15)."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings

_ENV_KEYS = (
    "APP_ENV",
    "AI_MODE",
    "DATABASE_URL",
    "SUPABASE_URL",
    "SUPABASE_SERVICE_ROLE_KEY",
    "SUPABASE_STORAGE_BUCKET",
    "SIGNED_URL_TTL_SECONDS",
    "CORS_ORIGINS",
    "OUTBREAK_STATS_SOURCE",
    "REPORTER_HASH_PEPPER",
)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


def test_defaults_are_safe() -> None:
    settings = Settings(_env_file=None)
    assert settings.AI_MODE == "stub"
    assert settings.DATABASE_URL is None
    assert settings.SUPABASE_STORAGE_BUCKET == "evidence"
    assert settings.SIGNED_URL_TTL_SECONDS == 300
    assert settings.cors_origin_list == ["http://localhost:5173"]
    assert settings.OUTBREAK_STATS_SOURCE == "sample"
    assert settings.REPORTER_HASH_PEPPER is None


def test_outbreak_stats_source_rejects_unknown_value(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OUTBREAK_STATS_SOURCE", "mixed")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_blank_values_from_env_example_become_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("SUPABASE_URL", "   ")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "")
    settings = Settings(_env_file=None)
    assert settings.DATABASE_URL is None
    assert settings.SUPABASE_URL is None
    assert settings.SUPABASE_SERVICE_ROLE_KEY is None


def test_cors_origins_are_split_by_comma(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://a.test, https://b.test ,")
    assert Settings(_env_file=None).cors_origin_list == ["http://a.test", "https://b.test"]


def test_ai_mode_rejects_unknown_value(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_MODE", "gemini")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_secrets_are_masked_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:hunter2pw@db.example/aegis")
    settings = Settings(_env_file=None)
    assert "hunter2pw" not in repr(settings)
    assert "hunter2pw" not in str(settings)
    assert settings.DATABASE_URL is not None
    assert settings.DATABASE_URL.get_secret_value().endswith("db.example/aegis")
