"""Cấu hình provider, cờ chuyển dự phòng của từng loại lỗi, và việc dựng router."""

import pytest
from pydantic import ValidationError

from app.ai.providers.bedrock_proxy import BedrockProxyProvider
from app.ai.providers.config import AIProviderSettings
from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderThrottled,
    ProviderTimeout,
    ProviderUnavailable,
)
from app.ai.providers.router import build_provider_router
from app.ai.providers.stub_provider import StubCallBudget


@pytest.fixture(autouse=True)
def _clear_provider_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("AI_PROVIDER", "AI_FALLBACK_PROVIDER", "BEDROCK_PROXY_URL", "GEMINI_API_KEY"):
        monkeypatch.delenv(name, raising=False)


def test_fallback_flags_match_d4() -> None:
    # D4: chỉ throttle, timeout, unavailable được chuyển dự phòng.
    assert ProviderThrottled.fallback_eligible is True
    assert ProviderTimeout.fallback_eligible is True
    assert ProviderUnavailable.fallback_eligible is True
    assert ProviderBadOutput.fallback_eligible is False
    assert ProviderConfigError.fallback_eligible is False


def test_settings_defaults_when_env_is_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("AI_PROVIDER", "AI_FALLBACK_PROVIDER", "VOYAGE_MODEL_ID", "GEMINI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    settings = AIProviderSettings(_env_file=None)
    assert settings.AI_PROVIDER == "bedrock"
    assert settings.AI_FALLBACK_PROVIDER == ""
    assert settings.VOYAGE_MODEL_ID == "voyage-4-lite"
    assert settings.GEMINI_API_KEY is None
    assert settings.BEDROCK_DAILY_CALL_LIMIT == 200


def test_settings_reads_names_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("AI_FALLBACK_PROVIDER", "bedrock")
    monkeypatch.setenv("GEMINI_API_KEY", "khoa-gia-cho-test")
    settings = AIProviderSettings(_env_file=None)
    assert settings.AI_PROVIDER == "gemini"
    assert settings.AI_FALLBACK_PROVIDER == "bedrock"
    assert settings.GEMINI_API_KEY is not None
    # Khóa không được lộ khi in đối tượng cấu hình.
    assert "khoa-gia-cho-test" not in repr(settings)


def test_settings_rejects_unknown_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "openai")
    with pytest.raises(ValidationError):
        AIProviderSettings(_env_file=None)


def test_settings_rejects_unknown_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_FALLBACK_PROVIDER", "claude")
    with pytest.raises(ValidationError):
        AIProviderSettings(_env_file=None)


def test_build_router_without_fallback_when_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "bedrock")
    monkeypatch.setenv("BEDROCK_PROXY_URL", "https://example.invalid/proxy")
    monkeypatch.setenv("BEDROCK_PROXY_SECRET", "secret-test")
    monkeypatch.setenv("VOYAGE_MODEL_ID", "voyage-4-lite")
    router = build_provider_router(AIProviderSettings(_env_file=None), budget=StubCallBudget())
    assert router.embedding_model == "voyage-4-lite"
    assert router.embedding_dim == 1024
    assert router._fallback is None  # noqa: SLF001 - kiểm tra cấu hình dựng


def test_build_router_rejects_same_primary_and_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("AI_FALLBACK_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "khoa-gia-cho-test")
    with pytest.raises(ValueError):
        build_provider_router(AIProviderSettings(_env_file=None))


def test_build_router_fails_fast_when_bedrock_url_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "bedrock")
    monkeypatch.delenv("BEDROCK_PROXY_URL", raising=False)
    monkeypatch.setenv("BEDROCK_PROXY_SECRET", "secret-test")
    with pytest.raises(ProviderConfigError):
        build_provider_router(AIProviderSettings(_env_file=None), budget=StubCallBudget())


def test_build_router_bedrock_requires_budget_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Fail-closed: thiếu bộ đếm hạn mức thì không dựng được Bedrock.
    monkeypatch.setenv("AI_PROVIDER", "bedrock")
    monkeypatch.setenv("BEDROCK_PROXY_URL", "https://example.invalid/proxy")
    monkeypatch.setenv("BEDROCK_PROXY_SECRET", "secret-test")
    with pytest.raises(ProviderConfigError):
        build_provider_router(AIProviderSettings(_env_file=None))


def test_build_router_fails_fast_when_gemini_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ProviderConfigError):
        build_provider_router(AIProviderSettings(_env_file=None))


def test_bedrock_provider_requires_url_and_secret() -> None:
    with pytest.raises(ProviderConfigError):
        BedrockProxyProvider(url="", secret="x", budget=StubCallBudget())
    with pytest.raises(ProviderConfigError):
        BedrockProxyProvider(url="https://example.invalid", secret="", budget=StubCallBudget())
