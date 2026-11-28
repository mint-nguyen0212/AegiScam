"""VoyageEmbedder với httpx.MockTransport: số chiều, thứ tự vector, ánh xạ lỗi, không dự phòng."""

import json

import httpx
import pytest

from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderThrottled,
    ProviderTimeout,
    ProviderUnavailable,
)
from app.ai.providers.voyage import VOYAGE_EMBEDDINGS_URL, VoyageEmbedder

KEY = "khoa-voyage-test"


def _embedder(handler, *, dim: int = 4) -> VoyageEmbedder:
    return VoyageEmbedder(
        api_key=KEY,
        model_id="voyage-4-lite",
        dim=dim,
        retry_base_seconds=0.0,
        transport=httpx.MockTransport(handler),
    )


def _vectors_response(count: int, dim: int, *, reverse: bool = False) -> httpx.Response:
    data = [
        {"object": "embedding", "embedding": [float(i)] * dim, "index": i} for i in range(count)
    ]
    if reverse:
        data.reverse()
    return httpx.Response(200, json={"object": "list", "data": data, "model": "voyage-4-lite"})


async def test_embed_returns_one_vector_per_input_in_order() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _vectors_response(3, 4, reverse=True)

    vectors = await _embedder(handler).embed(["a", "b", "c"])
    assert vectors == [[0.0] * 4, [1.0] * 4, [2.0] * 4]


async def test_request_has_auth_model_and_no_output_dimension() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return _vectors_response(1, 4)

    await _embedder(handler).embed(["văn bản đã che"])
    assert seen["url"] == VOYAGE_EMBEDDINGS_URL
    assert seen["auth"] == f"Bearer {KEY}"
    body = seen["body"]
    assert body["model"] == "voyage-4-lite"  # type: ignore[index]
    assert body["input"] == ["văn bản đã che"]  # type: ignore[index]
    # D3: không truyền output_dimension, dùng số chiều mặc định của model.
    assert "output_dimension" not in body  # type: ignore[operator]


async def test_wrong_dimension_is_bad_output() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _vectors_response(1, 3)

    with pytest.raises(ProviderBadOutput):
        await _embedder(handler, dim=4).embed(["a"])


async def test_count_mismatch_is_bad_output() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _vectors_response(1, 4)

    with pytest.raises(ProviderBadOutput):
        await _embedder(handler).embed(["a", "b"])


async def test_empty_input_makes_no_request() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return _vectors_response(0, 4)

    assert await _embedder(handler).embed([]) == []
    assert calls == 0


async def test_missing_key_is_config_error_without_request() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return _vectors_response(1, 4)

    embedder = VoyageEmbedder(api_key=None, transport=httpx.MockTransport(handler))
    with pytest.raises(ProviderConfigError):
        await embedder.embed(["a"])
    assert calls == 0


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, ProviderConfigError),
        (400, ProviderConfigError),
        (429, ProviderThrottled),
        (500, ProviderUnavailable),
        (503, ProviderUnavailable),
        (504, ProviderTimeout),
    ],
)
async def test_status_mapping(status: int, error: type[Exception]) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"detail": "x"})

    with pytest.raises(error):
        await _embedder(handler).embed(["a"])


async def test_timeout_maps_to_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("hết giờ", request=request)

    with pytest.raises(ProviderTimeout):
        await _embedder(handler).embed(["a"])


def test_default_model_and_dimension_match_decisions() -> None:
    embedder = VoyageEmbedder(api_key=KEY)
    assert embedder.embedding_model == "voyage-4-lite"
    assert embedder.embedding_dim == 1024
