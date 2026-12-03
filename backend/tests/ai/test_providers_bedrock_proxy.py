"""BedrockProxyProvider với httpx.MockTransport: ánh xạ mã HTTP, header khóa, giới hạn đồng thời."""

import asyncio
import json
import logging

import httpx
import pytest
from pydantic import BaseModel

from app.ai.providers.bedrock_proxy import BedrockProxyProvider
from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderThrottled,
    ProviderTimeout,
    ProviderUnavailable,
)
from app.ai.providers.stub_provider import StubCallBudget
from app.schemas.assistant import ChatMessage

URL = "https://proxy.example.invalid/"
SECRET = "khoa-test-khong-that"
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32


class Answer(BaseModel):
    answer: str


def _provider(handler, *, max_concurrency: int = 4) -> BedrockProxyProvider:
    return BedrockProxyProvider(
        url=URL,
        secret=SECRET,
        budget=StubCallBudget(),
        max_concurrency=max_concurrency,
        retry_base_seconds=0.0,
        transport=httpx.MockTransport(handler),
    )


def _reply(status: int, body: object = None) -> httpx.Response:
    if body is None:
        return httpx.Response(status)
    return httpx.Response(status, json=body)


async def test_extract_json_success_validates_schema() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["headers"] = request.headers
        seen["body"] = json.loads(request.content)
        return _reply(200, {"result": {"answer": "xong"}})

    provider = _provider(handler)
    result = await provider.extract_json(
        system="sys", text="nội dung", images=[JPEG], schema=Answer
    )
    assert result == Answer(answer="xong")

    headers = seen["headers"]
    assert headers["x-aegis-key"] == SECRET  # type: ignore[index]
    body = seen["body"]
    assert body["operation"] == "extract_json"  # type: ignore[index]
    assert body["images"][0]["mime"] == "image/jpeg"  # type: ignore[index]
    assert "schema" in body  # type: ignore[operator]


async def test_chat_success_returns_text() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["operation"] == "chat"
        return _reply(200, {"result": "chào bạn"})

    reply = await _provider(handler).chat(
        system="sys", messages=[ChatMessage(role="user", content="hi")]
    )
    assert reply == "chào bạn"


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, ProviderConfigError),
        (403, ProviderConfigError),
        (413, ProviderConfigError),
        (422, ProviderBadOutput),
        (429, ProviderThrottled),
        (502, ProviderUnavailable),
        (503, ProviderUnavailable),
        (504, ProviderTimeout),
    ],
)
async def test_status_mapping(status: int, error: type[Exception]) -> None:
    provider = _provider(lambda request: _reply(status, {"error": {"code": "x"}}))
    with pytest.raises(error):
        await provider.chat(system="s", messages=[ChatMessage(role="user", content="hi")])


async def test_401_is_not_retried() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return _reply(401)

    with pytest.raises(ProviderConfigError):
        await _provider(handler).chat(system="s", messages=[ChatMessage(role="user", content="hi")])
    assert calls == 1


async def test_throttle_is_retried_with_backoff_before_failing() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return _reply(429)

    with pytest.raises(ProviderThrottled):
        await _provider(handler).chat(system="s", messages=[ChatMessage(role="user", content="hi")])
    assert calls == 3


async def test_transport_timeout_maps_to_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("hết giờ", request=request)

    with pytest.raises(ProviderTimeout):
        await _provider(handler).chat(system="s", messages=[ChatMessage(role="user", content="hi")])


async def test_connection_error_maps_to_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("không kết nối", request=request)

    with pytest.raises(ProviderUnavailable):
        await _provider(handler).chat(system="s", messages=[ChatMessage(role="user", content="hi")])


async def test_non_json_success_is_bad_output() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"<html>not json</html>")

    with pytest.raises(ProviderBadOutput):
        await _provider(handler).chat(system="s", messages=[ChatMessage(role="user", content="hi")])


async def test_schema_mismatch_is_bad_output() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _reply(200, {"result": {"khac_truong": 1}})

    with pytest.raises(ProviderBadOutput):
        await _provider(handler).extract_json(system="s", text="t", images=[], schema=Answer)


async def test_concurrency_is_capped_by_semaphore() -> None:
    active = 0
    peak = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.01)
        active -= 1
        return _reply(200, {"result": "ok"})

    provider = _provider(handler, max_concurrency=2)
    replies = await asyncio.gather(
        *(
            provider.chat(system="s", messages=[ChatMessage(role="user", content="hi")])
            for _ in range(8)
        )
    )
    assert replies == ["ok"] * 8
    assert peak == 2


async def test_request_content_is_not_logged(caplog: pytest.LogCaptureFixture) -> None:
    secret_text = "NOI-DUNG-NHAY-CAM-KHONG-DUOC-LOG"

    def handler(request: httpx.Request) -> httpx.Response:
        return _reply(503)

    caplog.set_level(logging.DEBUG)
    with pytest.raises(ProviderUnavailable):
        await _provider(handler).extract_json(
            system="s", text=secret_text, images=[], schema=Answer
        )
    assert secret_text not in caplog.text
    assert SECRET not in caplog.text


async def test_rejects_non_image_bytes_before_sending() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return _reply(200, {"result": {"answer": "x"}})

    with pytest.raises(ValueError):
        await _provider(handler).extract_json(
            system="s", text=None, images=[b"GIF89a" + b"\x00" * 8], schema=Answer
        )
    assert calls == 0
