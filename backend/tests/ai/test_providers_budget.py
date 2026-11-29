"""Hạn mức gọi Bedrock (K1, phương án A): kiểm tra trước mỗi lượt, không chuyển Gemini,
và giới hạn đồng thời mặc định 2."""

import asyncio

import httpx

from app.ai.providers.bedrock_proxy import BedrockProxyProvider
from app.ai.providers.errors import ProviderQuotaExceeded, ProviderThrottled
from app.ai.providers.router import ProviderRouter
from app.ai.providers.stub_provider import (
    StubCallBudget,
    StubEmbedder,
    StubGenerationProvider,
)
from app.schemas.assistant import ChatMessage

URL = "https://proxy.example.invalid/"
SECRET = "khoa-test-khong-that"
MESSAGES = [ChatMessage(role="user", content="hi")]


def _reply(status: int) -> httpx.Response:
    if status == 200:
        return httpx.Response(200, json={"result": "ok"})
    return httpx.Response(status, json={"error": {"code": "x"}})


def _provider(handler, budget: StubCallBudget, **kwargs) -> BedrockProxyProvider:
    return BedrockProxyProvider(
        url=URL,
        secret=SECRET,
        budget=budget,
        retry_base_seconds=0.0,
        transport=httpx.MockTransport(handler),
        **kwargs,
    )


def test_quota_exceeded_is_not_fallback_eligible() -> None:
    assert ProviderQuotaExceeded.fallback_eligible is False


async def test_exhausted_budget_blocks_request_before_network() -> None:
    sent = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal sent
        sent += 1
        return _reply(200)

    budget = StubCallBudget(allow=False)
    provider = _provider(handler, budget)
    try:
        await provider.chat(system="s", messages=MESSAGES)
    except ProviderQuotaExceeded:
        pass
    else:
        raise AssertionError("cần ProviderQuotaExceeded")
    assert budget.calls == 1
    assert sent == 0


async def test_budget_is_checked_on_every_retry_attempt() -> None:
    # Throttle 3 lần liên tiếp: mỗi lượt thử là một lần gọi Bedrock, nên mỗi lượt được kiểm.
    budget = StubCallBudget(allow=True)
    sent = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal sent
        sent += 1
        return _reply(429)

    provider = _provider(handler, budget)
    try:
        await provider.chat(system="s", messages=MESSAGES)
    except ProviderThrottled:
        pass
    else:
        raise AssertionError("cần ProviderThrottled")
    assert budget.calls == 3
    assert sent == 3


async def test_budget_denial_mid_retry_stops_further_calls() -> None:
    # Lượt đầu bị throttle, sau đó hạn mức cạn: không được gửi lượt thứ hai.
    budget = StubCallBudget(allow=True)
    sent = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal sent
        sent += 1
        budget.allow = False
        return _reply(429)

    provider = _provider(handler, budget)
    try:
        await provider.chat(system="s", messages=MESSAGES)
    except ProviderQuotaExceeded:
        pass
    else:
        raise AssertionError("cần ProviderQuotaExceeded sau lượt throttle")
    assert sent == 1


async def test_default_concurrency_is_two() -> None:
    active = 0
    peak = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.01)
        active -= 1
        return _reply(200)

    provider = _provider(handler, StubCallBudget())
    replies = await asyncio.gather(
        *(provider.chat(system="s", messages=MESSAGES) for _ in range(6))
    )
    assert replies == ["ok"] * 6
    assert peak == 2


async def test_router_does_not_fall_back_on_quota_exceeded() -> None:
    primary = StubGenerationProvider(name="bedrock", errors=[ProviderQuotaExceeded("hết hạn mức")])
    fallback = StubGenerationProvider(name="gemini", reply="không được gọi")
    router = ProviderRouter(
        primary=primary,
        fallback=fallback,
        embedder=StubEmbedder(),
    )
    try:
        await router.chat(system="s", messages=MESSAGES)
    except ProviderQuotaExceeded:
        pass
    else:
        raise AssertionError("cần ProviderQuotaExceeded")
    assert fallback.calls == 0
