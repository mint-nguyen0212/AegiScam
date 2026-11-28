"""GeminiProvider với client giả: đọc kết quả, validate schema, ánh xạ lỗi SDK."""

from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import BaseModel

from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderThrottled,
    ProviderUnavailable,
)
from app.ai.providers.gemini import GeminiProvider, map_gemini_error
from app.schemas.assistant import ChatMessage

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32


class Answer(BaseModel):
    answer: str


class FakeSdkError(Exception):
    def __init__(self, code: int) -> None:
        super().__init__("thông điệp SDK có thể chứa nội dung")
        self.code = code


class FakeModels:
    def __init__(self, script: list[Any]) -> None:
        self._script = list(script)
        self.calls: list[dict[str, Any]] = []

    async def generate_content(self, *, model: str, contents: Any, config: Any) -> Any:
        self.calls.append({"model": model, "contents": contents, "config": config})
        item = self._script.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


def _provider(script: list[Any]) -> tuple[GeminiProvider, FakeModels]:
    models = FakeModels(script)
    client = SimpleNamespace(aio=SimpleNamespace(models=models))
    provider = GeminiProvider(
        api_key="khoa-test", model_id="gemini-test", retry_base_seconds=0.0, client=client
    )
    return provider, models


async def test_extract_json_validates_and_wraps_text() -> None:
    provider, models = _provider([SimpleNamespace(text='{"answer": "xong"}')])
    result = await provider.extract_json(system="sys", text="nội dung", images=[], schema=Answer)
    assert result == Answer(answer="xong")
    parts = models.calls[0]["contents"][0].parts
    assert "<untrusted_content>" in parts[0].text


async def test_extract_json_sends_image_with_sniffed_mime() -> None:
    provider, models = _provider([SimpleNamespace(text='{"answer": "ok"}')])
    await provider.extract_json(system="sys", text=None, images=[JPEG], schema=Answer)
    part = models.calls[0]["contents"][0].parts[0]
    assert part.inline_data.mime_type == "image/jpeg"


async def test_extract_json_schema_mismatch_is_bad_output() -> None:
    provider, _ = _provider([SimpleNamespace(text='{"khac": 1}')])
    with pytest.raises(ProviderBadOutput):
        await provider.extract_json(system="s", text="t", images=[], schema=Answer)


async def test_extract_json_empty_response_is_bad_output() -> None:
    provider, _ = _provider([SimpleNamespace(text="")])
    with pytest.raises(ProviderBadOutput):
        await provider.extract_json(system="s", text="t", images=[], schema=Answer)


async def test_extract_json_requires_some_input() -> None:
    provider, models = _provider([])
    with pytest.raises(ProviderBadOutput):
        await provider.extract_json(system="s", text=None, images=[], schema=Answer)
    assert models.calls == []


async def test_chat_maps_roles_and_returns_text() -> None:
    provider, models = _provider([SimpleNamespace(text="đáp lời")])
    reply = await provider.chat(
        system="sys",
        messages=[
            ChatMessage(role="user", content="xin chào"),
            ChatMessage(role="assistant", content="chào bạn"),
        ],
    )
    assert reply == "đáp lời"
    roles = [content.role for content in models.calls[0]["contents"]]
    assert roles == ["user", "model"]


async def test_throttle_is_retried_then_succeeds() -> None:
    provider, models = _provider(
        [FakeSdkError(429), SimpleNamespace(text='{"answer": "sau khi thử lại"}')]
    )
    result = await provider.extract_json(system="s", text="t", images=[], schema=Answer)
    assert result.answer == "sau khi thử lại"
    assert len(models.calls) == 2


async def test_persistent_throttle_raises_throttled() -> None:
    provider, models = _provider([FakeSdkError(429), FakeSdkError(429), FakeSdkError(429)])
    with pytest.raises(ProviderThrottled):
        await provider.extract_json(system="s", text="t", images=[], schema=Answer)
    assert len(models.calls) == 3


async def test_auth_error_is_config_error_without_retry() -> None:
    provider, models = _provider([FakeSdkError(403)])
    with pytest.raises(ProviderConfigError):
        await provider.chat(system="s", messages=[ChatMessage(role="user", content="hi")])
    assert len(models.calls) == 1


def test_map_gemini_error_hides_sdk_message() -> None:
    mapped = map_gemini_error(FakeSdkError(500))
    assert isinstance(mapped, ProviderUnavailable)
    assert "thông điệp SDK" not in str(mapped)


def test_missing_api_key_is_config_error() -> None:
    with pytest.raises(ProviderConfigError):
        GeminiProvider(api_key="", model_id="gemini-test")
