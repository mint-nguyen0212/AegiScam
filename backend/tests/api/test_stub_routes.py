"""Route khung trả 501 có mã chuẩn, và OpenAPI của app phủ đủ endpoint của Teammate (kiro.md §8)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.deps import get_settings
from app.main import create_app
from app.schemas.errors import ErrorResponse

_UUID = "3f1c6a2e-8d4b-4e7a-9a5e-2b7f1d9c0a11"

# Route ổ dịch danh sách và chi tiết đã cài (T-10), nên không còn ở đây. Test của chúng nằm ở
# test_outbreaks_api.py. Route kiến thức (T-13G) cũng đã cài, test ở test_knowledge_api.py.
# Bản đồ và thống kê khu vực (T-13E) cũng đã cài, test ở test_outbreak_map_api.py. Chỉ còn
# danh sách campaign theo khu vực (ngoài phạm vi T-13) trả 501.
STUB_REQUESTS: list[tuple[str, str, dict[str, Any]]] = [
    ("get", "/api/outbreaks/regions/29/campaigns", {}),
]

EXPECTED_PATHS = {
    "/health",
    "/api/reports/analyze",
    "/api/reports/{report_id}",
    "/api/reports/{report_id}/contribute",
    "/api/blocklist/lookup",
    "/api/outbreaks",
    "/api/outbreaks/map",
    "/api/outbreaks/campaigns/{campaign_id}",
    "/api/outbreaks/regions/{code}",
    "/api/outbreaks/regions/{code}/campaigns",
    "/api/assistant/chat",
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
    # Không có DATABASE_URL thì route ổ dịch phải báo 503, không trả dữ liệu giả.
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, DATABASE_URL=None)
    client = TestClient(app)
    for url in ("/api/outbreaks/map", "/api/outbreaks/regions/29"):
        response = client.get(url, params={"campaign_id": "cv-don-hang-nhanh"})
        assert response.status_code == 503
        body = response.json()
        assert body["error"]["code"] == "service_not_configured"
        assert "regions" not in body
        assert "reporter_count" not in body
    response = TestClient(app).get("/api/outbreaks")
    assert response.status_code == 503
    assert "items" not in response.json()


def test_openapi_covers_every_platform_endpoint() -> None:
    paths = set(create_app().openapi()["paths"])
    assert paths == EXPECTED_PATHS


def test_analyze_documents_upload_error_codes() -> None:
    schema = create_app().openapi()
    responses = schema["paths"]["/api/reports/analyze"]["post"]["responses"]
    assert {"202", "413", "415", "422", "429"} <= set(responses)
