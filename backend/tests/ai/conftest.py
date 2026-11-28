"""Fixture chung cho test AI.

Mọi test trong `tests/ai` chạy ở chế độ stub và không có khóa provider thật,
để không có lời gọi mạng ngoài ý muốn. Test cần khóa phải tự đặt lại bằng monkeypatch.
"""

import pytest

_PROVIDER_CREDENTIAL_ENV = (
    "GEMINI_API_KEY",
    "GEMINI_EMBED_API_KEY",
    "BEDROCK_PROXY_URL",
    "BEDROCK_PROXY_SECRET",
)


@pytest.fixture(autouse=True)
def _ai_test_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in _PROVIDER_CREDENTIAL_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AI_MODE", "stub")
