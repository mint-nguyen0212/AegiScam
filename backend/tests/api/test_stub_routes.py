"""Route khung trả 501 có mã chuẩn, và OpenAPI của app phủ đủ endpoint của Teammate (kiro.md §8)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas.errors import ErrorResponse

_UUID = "3f1c6a2e-8d4b-4e7a-9a5e-2b7f1d9c0a11"

STUB_REQUESTS: list[tuple[str, str, dict[str, Any]]] = [
    ("post", "/api/reports/analyze", {"data": {"text": "thử"}}),
    ("get", f"/api/reports/{_UUID}", {}),
    ("get", "/api/blocklist/lookup", {"params": {"type": "phone", "value": "0912345678"}}),
    ("get", "/api/outbreaks", {}),
    ("get", "/api/outbreaks/map", {}),
    ("get", "/api/outbreaks/campaigns/cmp-001", {}),
    ("get", "/api/outbreaks/regions/VN-HN", {}),
    ("get", "/api/outbreaks/regions/VN-HN/campaigns", {}),
    ("get", "/api/knowledge/topics", {}),
    ("get", "/api/knowledge/topics/lua-dao-tuyen-dung", {}),
]

EXPECTED_PATHS = {
    "/health",
    "/api/reports/analyze",
    "/api/reports/{report_id}",
    "/api/blocklist/lookup",
    "/api/outbreaks",
    "/api/outbreaks/map",
    "/api/outbreaks/campaigns/{campaign_id}",
    "/api/outbreaks/regions/{code}",
    "/api/outbreaks/regions/{code}/campaigns",
    "/api/knowledge/topics",
    "/api/knowledge/topics/{slug}",
}


@pytest.mark.parametrize(("method", "url", "kwargs"), STUB_REQUESTS)
def test_unimplemented_route_returns_501_not_implemented(
    method: str, url: str, kwargs: dict[str, Any]
) -> None:
    client = TestClient(create_app())
    response = client.request(method.upper(), url, **kwargs)

    assert response.status_code == 501
    body = response.json()
    assert body["error"]["code"] == "not_implemented"
    ErrorResponse.model_validate(body)


def test_stub_routes_never_return_fake_data() -> None:
    client = TestClient(create_app())
    response = client.get("/api/outbreaks")
    assert "items" not in response.json()


def test_openapi_covers_every_platform_endpoint() -> None:
    paths = set(create_app().openapi()["paths"])
    assert paths == EXPECTED_PATHS


def test_analyze_documents_upload_error_codes() -> None:
    schema = create_app().openapi()
    responses = schema["paths"]["/api/reports/analyze"]["post"]["responses"]
    assert {"202", "413", "415", "422", "501"} <= set(responses)
