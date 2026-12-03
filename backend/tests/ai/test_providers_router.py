"""ProviderRouter: chuyển dự phòng theo D4, retry khi sai schema, embedding không dự phòng."""

import pytest
from pydantic import BaseModel

from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderThrottled,
    ProviderTimeout,
    ProviderUnavailable,
)
from app.ai.providers.router import MAX_BAD_OUTPUT_RETRIES, ProviderRouter
from app.ai.providers.stub_provider import StubEmbedder, StubGenerationProvider
from app.schemas.assistant import ChatMessage


class Answer(BaseModel):
    answer: str


OK = {"answer": "đáp án"}


def _router(
    primary: StubGenerationProvider,
    fallback: StubGenerationProvider | None = None,
    embedder: StubEmbedder | None = None,
) -> ProviderRouter:
    return ProviderRouter(
        primary=primary,
        fallback=fallback,
        embedder=embedder or StubEmbedder(model_id="voyage-4-lite", dim=1024),
    )


async def _extract(router: ProviderRouter) -> Answer:
    result = await router.extract_json(system="s", text="t", images=[], schema=Answer)
    assert isinstance(result, Answer)
    return result


async def test_primary_success_skips_fallback() -> None:
    primary = StubGenerationProvider(name="bedrock", payload=OK)
    fallback = StubGenerationProvider(name="gemini", payload=OK)
    result = await _extract(_router(primary, fallback))
    assert result.answer == "đáp án"
    assert primary.calls == 1
    assert fallback.calls == 0


@pytest.mark.parametrize(
    "error",
    [ProviderThrottled("x"), ProviderTimeout("x"), ProviderUnavailable("x")],
)
async def test_fallback_on_throttle_timeout_unavailable(error: Exception) -> None:
    primary = StubGenerationProvider(name="bedrock", payload=OK, errors=[error])
    fallback = StubGenerationProvider(name="gemini", payload=OK)
    result = await _extract(_router(primary, fallback))
    assert result.answer == "đáp án"
    assert primary.calls == 1
    assert fallback.calls == 1


async def test_bad_output_retries_same_provider_then_succeeds() -> None:
    primary = StubGenerationProvider(
        name="bedrock",
        payload=OK,
        errors=[ProviderBadOutput("sai schema"), ProviderBadOutput("sai schema")],
    )
    fallback = StubGenerationProvider(name="gemini", payload=OK)
    result = await _extract(_router(primary, fallback))
    assert result.answer == "đáp án"
    assert primary.calls == MAX_BAD_OUTPUT_RETRIES + 1
    assert fallback.calls == 0


async def test_bad_output_gives_up_after_retries_without_fallback() -> None:
    errors = [ProviderBadOutput("sai schema") for _ in range(MAX_BAD_OUTPUT_RETRIES + 1)]
    primary = StubGenerationProvider(name="bedrock", payload=OK, errors=errors)
    fallback = StubGenerationProvider(name="gemini", payload=OK)
    with pytest.raises(ProviderBadOutput):
        await _extract(_router(primary, fallback))
    assert primary.calls == MAX_BAD_OUTPUT_RETRIES + 1
    assert fallback.calls == 0


async def test_config_error_is_raised_without_fallback() -> None:
    primary = StubGenerationProvider(
        name="bedrock", payload=OK, errors=[ProviderConfigError("khóa sai")]
    )
    fallback = StubGenerationProvider(name="gemini", payload=OK)
    with pytest.raises(ProviderConfigError):
        await _extract(_router(primary, fallback))
    assert fallback.calls == 0


async def test_fallback_error_when_no_fallback_configured() -> None:
    primary = StubGenerationProvider(name="bedrock", payload=OK, errors=[ProviderUnavailable("x")])
    with pytest.raises(ProviderUnavailable):
        await _extract(_router(primary, None))


async def test_both_providers_unavailable_raises_with_cause() -> None:
    primary_error = ProviderUnavailable("chính lỗi")
    primary = StubGenerationProvider(name="bedrock", payload=OK, errors=[primary_error])
    fallback = StubGenerationProvider(
        name="gemini", payload=OK, errors=[ProviderTimeout("dự phòng lỗi")]
    )
    with pytest.raises(ProviderUnavailable) as info:
        await _extract(_router(primary, fallback))
    assert info.value.__cause__ is primary_error


async def test_fallback_bad_output_is_raised_as_is() -> None:
    primary = StubGenerationProvider(name="bedrock", payload=OK, errors=[ProviderUnavailable("x")])
    fallback_errors = [ProviderBadOutput("sai") for _ in range(MAX_BAD_OUTPUT_RETRIES + 1)]
    fallback = StubGenerationProvider(name="gemini", payload=OK, errors=fallback_errors)
    with pytest.raises(ProviderBadOutput):
        await _extract(_router(primary, fallback))


async def test_chat_routes_through_same_policy() -> None:
    primary = StubGenerationProvider(name="bedrock", reply="chính", errors=[ProviderThrottled("x")])
    fallback = StubGenerationProvider(name="gemini", reply="dự phòng")
    reply = await _router(primary, fallback).chat(
        system="s", messages=[ChatMessage(role="user", content="hi")]
    )
    assert reply == "dự phòng"


async def test_embed_uses_embedder_and_never_falls_back() -> None:
    embedder = StubEmbedder(model_id="voyage-4-lite", dim=1024)
    fallback = StubGenerationProvider(name="gemini", payload=OK)
    router = _router(StubGenerationProvider(name="bedrock", payload=OK), fallback, embedder)
    vectors = await router.embed(["a", "b"])
    assert len(vectors) == 2
    assert all(len(v) == 1024 for v in vectors)
    assert embedder.calls == 1
    assert router.embedding_model == "voyage-4-lite"
    assert router.embedding_dim == 1024


async def test_embed_failure_is_raised_for_pipeline_to_handle() -> None:
    embedder = StubEmbedder(error=ProviderUnavailable("voyage lỗi"))
    router = _router(StubGenerationProvider(name="bedrock", payload=OK), None, embedder)
    with pytest.raises(ProviderUnavailable):
        await router.embed(["a"])


def test_router_rejects_same_name_for_primary_and_fallback() -> None:
    with pytest.raises(ValueError):
        ProviderRouter(
            primary=StubGenerationProvider(name="gemini"),
            fallback=StubGenerationProvider(name="gemini"),
            embedder=StubEmbedder(),
        )
