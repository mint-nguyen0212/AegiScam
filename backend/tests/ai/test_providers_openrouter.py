"""OpenRouterProvider với httpx.MockTransport: chính sách ZDR, cấu trúc request, ánh xạ lỗi."""

import json

import httpx
import pytest
from pydantic import BaseModel

from app.ai.providers.config import AIProviderSettings
from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderThrottled,
    ProviderTimeout,
    ProviderUnavailable,
)
from app.ai.providers.openrouter import OPENROUTER_CHAT_URL, OpenRouterProvider
from app.ai.providers.router import build_provider_router, make_generation_provider
from app.schemas.assistant import ChatMessage

KEY = "khoa-openrouter-test"
MODEL = "mistralai/mistral-small-3.2-24b-instruct"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16


class Sample(BaseModel):
    scenario: str
    score: int


def _provider(handler) -> OpenRouterProvider:
    return OpenRouterProvider(
        api_key=KEY,
        model_id=MODEL,
        retry_base_seconds=0.0,
        transport=httpx.MockTransport(handler),
    )


def _ok(content: str) -> httpx.Response:
    return httpx.Response(
        200,
        json={"id": "gen-1", "choices": [{"message": {"role": "assistant", "content": content}}]},
    )


async def test_extract_json_returns_validated_model() -> None:
    provider = _provider(lambda request: _ok('{"scenario": "phishing_link", "score": 3}'))

    result = await provider.extract_json(system="s", text="xin chào", images=[], schema=Sample)

    assert result == Sample(scenario="phishing_link", score=3)


async def test_request_enforces_zdr_policy_model_and_auth() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return _ok('{"scenario": "x", "score": 1}')

    await _provider(handler).extract_json(system="s", text="a", images=[], schema=Sample)

    body = seen["body"]
    assert seen["url"] == OPENROUTER_CHAT_URL
    assert seen["auth"] == f"Bearer {KEY}"
    assert body["model"] == MODEL  # type: ignore[index]
    # kiro.md §12: không được gửi nội dung tới endpoint lưu dữ liệu.
    assert body["provider"] == {  # type: ignore[index]
        "zdr": True,
        "data_collection": "deny",
        "require_parameters": True,
    }
    response_format = body["response_format"]  # type: ignore[index]
    assert response_format["type"] == "json_schema"
    assert "scenario" in response_format["json_schema"]["schema"]["properties"]


async def test_text_is_wrapped_and_images_sent_as_data_urls() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content)
        return _ok('{"scenario": "x", "score": 1}')

    await _provider(handler).extract_json(
        system="hệ thống", text="nội dung người dùng", images=[PNG], schema=Sample
    )

    messages = seen["body"]["messages"]  # type: ignore[index]
    assert messages[0] == {"role": "system", "content": "hệ thống"}
    assert messages[1]["role"] == "user"
    text_part, image_part = messages[1]["content"]
    assert text_part["type"] == "text"
    assert text_part["text"].startswith("<untrusted_content>")
    assert "nội dung người dùng" in text_part["text"]
    assert image_part["type"] == "image_url"
    assert image_part["image_url"]["url"].startswith("data:image/png;base64,")


async def test_non_image_bytes_are_rejected_before_any_request() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return _ok('{"scenario": "x", "score": 1}')

    with pytest.raises(ValueError):
        await _provider(handler).extract_json(
            system="s", text=None, images=[b"khong phai anh"], schema=Sample
        )
    assert calls == 0


async def test_no_input_is_bad_output() -> None:
    provider = _provider(lambda request: _ok("{}"))

    with pytest.raises(ProviderBadOutput):
        await provider.extract_json(system="s", text=None, images=[], schema=Sample)


async def test_invalid_json_is_bad_output() -> None:
    provider = _provider(lambda request: _ok("không phải json"))

    with pytest.raises(ProviderBadOutput):
        await provider.extract_json(system="s", text="a", images=[], schema=Sample)


async def test_schema_mismatch_is_bad_output() -> None:
    provider = _provider(lambda request: _ok('{"scenario": "x"}'))

    with pytest.raises(ProviderBadOutput):
        await provider.extract_json(system="s", text="a", images=[], schema=Sample)


async def test_empty_content_is_bad_output() -> None:
    provider = _provider(lambda request: _ok("   "))

    with pytest.raises(ProviderBadOutput):
        await provider.extract_json(system="s", text="a", images=[], schema=Sample)


async def test_missing_choices_is_bad_output() -> None:
    provider = _provider(lambda request: httpx.Response(200, json={"id": "gen-2"}))

    with pytest.raises(ProviderBadOutput):
        await provider.extract_json(system="s", text="a", images=[], schema=Sample)


async def test_error_inside_200_body_is_unavailable() -> None:
    provider = _provider(
        lambda request: httpx.Response(200, json={"error": {"code": 500, "message": "x"}})
    )

    with pytest.raises(ProviderUnavailable) as info:
        await provider.extract_json(system="s", text="a", images=[], schema=Sample)
    assert info.value.fallback_eligible is True


@pytest.mark.parametrize("status", [401, 403, 402, 400, 404, 413])
async def test_client_errors_are_config_errors_without_fallback(status: int) -> None:
    provider = _provider(lambda request: httpx.Response(status, json={"error": {}}))

    with pytest.raises(ProviderConfigError) as info:
        await provider.extract_json(system="s", text="a", images=[], schema=Sample)
    assert info.value.fallback_eligible is False


async def test_throttle_is_retried_then_raised() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(429, json={"error": {}})

    with pytest.raises(ProviderThrottled):
        await _provider(handler).extract_json(system="s", text="a", images=[], schema=Sample)
    assert calls == 3


async def test_server_error_is_unavailable_and_fallback_eligible() -> None:
    provider = _provider(lambda request: httpx.Response(503, json={"error": {}}))

    with pytest.raises(ProviderUnavailable) as info:
        await provider.extract_json(system="s", text="a", images=[], schema=Sample)
    assert info.value.fallback_eligible is True


async def test_timeout_maps_to_timeout_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("quá giờ", request=request)

    with pytest.raises(ProviderTimeout):
        await _provider(handler).extract_json(system="s", text="a", images=[], schema=Sample)


async def test_transport_error_maps_to_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("không kết nối", request=request)

    with pytest.raises(ProviderUnavailable):
        await _provider(handler).extract_json(system="s", text="a", images=[], schema=Sample)


async def test_chat_sends_history_and_returns_reply() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content)
        return _ok("trả lời")

    messages = [
        ChatMessage(role="user", content="hỏi"),
        ChatMessage(role="assistant", content="đáp"),
    ]
    reply = await _provider(handler).chat(system="s", messages=messages)

    assert reply == "trả lời"
    body = seen["body"]
    assert body["messages"] == [  # type: ignore[index]
        {"role": "system", "content": "s"},
        {"role": "user", "content": "hỏi"},
        {"role": "assistant", "content": "đáp"},
    ]
    assert body["provider"]["zdr"] is True  # type: ignore[index]


def test_missing_api_key_is_config_error() -> None:
    with pytest.raises(ProviderConfigError):
        OpenRouterProvider(api_key="", model_id=MODEL)


def test_missing_model_id_is_config_error() -> None:
    with pytest.raises(ProviderConfigError):
        OpenRouterProvider(api_key=KEY, model_id="")


def test_factory_builds_openrouter_from_settings() -> None:
    settings = AIProviderSettings(
        _env_file=None, AI_PROVIDER="openrouter", OPENROUTER_API_KEY=KEY, OPENROUTER_MODEL_ID=MODEL
    )

    provider = make_generation_provider("openrouter", settings)

    assert provider.name == f"openrouter:{MODEL}"


def test_factory_without_key_fails_at_build_time() -> None:
    settings = AIProviderSettings(_env_file=None, AI_PROVIDER="openrouter")

    with pytest.raises(ProviderConfigError):
        make_generation_provider("openrouter", settings)


def test_router_accepts_openrouter_as_fallback() -> None:
    settings = AIProviderSettings(
        _env_file=None,
        AI_PROVIDER="gemini",
        AI_FALLBACK_PROVIDER="openrouter",
        GEMINI_API_KEY="khoa-gemini-test",
        OPENROUTER_API_KEY=KEY,
    )

    assert build_provider_router(settings) is not None


def test_router_rejects_same_primary_and_fallback() -> None:
    settings = AIProviderSettings(
        _env_file=None,
        AI_PROVIDER="openrouter",
        AI_FALLBACK_PROVIDER="openrouter",
        OPENROUTER_API_KEY=KEY,
        OPENROUTER_MODEL_ID=MODEL,
        OPENROUTER_FALLBACK_MODEL_ID=MODEL,
    )

    with pytest.raises(ValueError):
        build_provider_router(settings)


def test_router_allows_openrouter_primary_and_fallback_with_different_models() -> None:
    settings = AIProviderSettings(
        _env_file=None,
        AI_PROVIDER="openrouter",
        AI_FALLBACK_PROVIDER="openrouter",
        OPENROUTER_API_KEY=KEY,
        OPENROUTER_MODEL_ID="google/gemini-3.1-flash-lite",
        OPENROUTER_FALLBACK_MODEL_ID=MODEL,
    )

    router = build_provider_router(settings)

    assert router._primary.name == "openrouter:google/gemini-3.1-flash-lite"
    assert router._fallback is not None
    assert router._fallback.name == f"openrouter:{MODEL}"
