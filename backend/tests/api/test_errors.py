"""Format lỗi D11 và các handler toàn cục."""

import pytest
from fastapi.testclient import TestClient

from app.core.errors import AppError
from app.main import create_app
from app.schemas.errors import ErrorResponse


def _client() -> TestClient:
    return TestClient(create_app())


def test_app_error_uses_default_status_from_contract() -> None:
    error = AppError("rate_limited", "Quá nhiều lượt gửi.")
    assert error.status == 429


def test_app_error_rejects_code_outside_contract() -> None:
    with pytest.raises(ValueError, match="danh sách chuẩn"):
        AppError("made_up_code", "x")


def test_app_error_needs_explicit_status_when_contract_has_none() -> None:
    with pytest.raises(ValueError, match="cần truyền status"):
        AppError("analysis_timeout", "Phân tích quá thời gian.")


def test_app_error_is_rendered_in_d11_format() -> None:
    app = create_app()

    async def boom_app_error() -> None:
        raise AppError(
            "already_contributed",
            "Báo cáo này đã được đóng góp.",
            details={"report_id": "r-1"},
        )

    app.add_api_route("/__test/app-error", boom_app_error)
    response = TestClient(app).get("/__test/app-error")

    assert response.status_code == 409
    body = response.json()
    assert body == {
        "error": {
            "code": "already_contributed",
            "message": "Báo cáo này đã được đóng góp.",
            "details": {"report_id": "r-1"},
        }
    }
    ErrorResponse.model_validate(body)


def test_unknown_path_returns_404_in_d11_format() -> None:
    response = _client().get("/khong-co-route")
    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "not_found"
    ErrorResponse.model_validate(body)


def test_method_not_allowed_returns_405_in_d11_format() -> None:
    response = _client().post("/health")
    assert response.status_code == 405
    body = response.json()
    assert body["error"]["code"] == "not_found"
    ErrorResponse.model_validate(body)


def test_validation_error_is_422_and_does_not_echo_input(make_client) -> None:
    # Dùng bản giả của DB và Storage (conftest) để không phụ thuộc cấu hình trong backend/.env.
    too_long = "x" * 5001
    response = make_client().post("/api/reports/analyze", data={"text": too_long})

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["message"] == "Dữ liệu gửi lên không hợp lệ."
    fields = body["error"]["details"]["fields"]
    assert any("text" in field["loc"] for field in fields)
    assert too_long not in response.text
    ErrorResponse.model_validate(body)
