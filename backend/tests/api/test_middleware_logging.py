"""Middleware: request_id, log không chứa body hay query, và lỗi không lộ ra ngoài."""

import logging
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from app.core.logging import request_id_var
from app.main import create_app


@pytest.fixture
def request_log(caplog: pytest.LogCaptureFixture) -> pytest.LogCaptureFixture:
    caplog.set_level(logging.INFO, logger="app")
    return caplog


def test_every_response_has_request_id_header() -> None:
    client = TestClient(create_app())
    first = client.get("/health")
    second = client.get("/health")
    assert first.headers["X-Request-ID"]
    assert second.headers["X-Request-ID"]
    assert first.headers["X-Request-ID"] != second.headers["X-Request-ID"]


def test_log_has_method_path_status_and_no_query_value(
    request_log: pytest.LogCaptureFixture,
) -> None:
    client = TestClient(create_app())
    client.get("/api/blocklist/lookup", params={"type": "phone", "value": "0912345678"})

    assert "method=GET path=/api/blocklist/lookup status=501" in request_log.text
    assert "duration_ms=" in request_log.text
    assert "0912345678" not in request_log.text


def test_log_never_contains_request_body(
    request_log: pytest.LogCaptureFixture, make_client: Callable[..., TestClient]
) -> None:
    # Dùng bản giả của DB và Storage (conftest), không đọc cấu hình thật trong backend/.env.
    client = make_client()
    response = client.post(
        "/api/reports/analyze",
        data={"text": "NOI-DUNG-NHAY-CAM-ABC123"},
    )

    assert response.status_code == 202
    assert "path=/api/reports/analyze status=202" in request_log.text
    assert "NOI-DUNG-NHAY-CAM-ABC123" not in request_log.text


class _RequestIdCapture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.seen: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.seen.append(request_id_var.get())


def test_request_log_line_carries_the_response_request_id() -> None:
    capture = _RequestIdCapture()
    logger = logging.getLogger("app.request")
    logger.addHandler(capture)
    try:
        client = TestClient(create_app())
        response = client.get("/health")
    finally:
        logger.removeHandler(capture)

    assert response.headers["X-Request-ID"] in capture.seen


def test_unhandled_error_returns_generic_500_without_leaking(
    request_log: pytest.LogCaptureFixture,
) -> None:
    app = create_app()

    async def explode() -> None:
        raise RuntimeError("SECRET-INTERNAL-DETAIL")

    app.add_api_route("/__test/explode", explode)
    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/__test/explode")

    assert response.status_code == 500
    body = response.json()
    assert body["error"]["code"] == "internal_error"
    assert "SECRET-INTERNAL-DETAIL" not in response.text
    assert "Traceback" not in response.text
    assert response.headers["X-Request-ID"]
    assert "exc_type=RuntimeError" in request_log.text
    assert "SECRET-INTERNAL-DETAIL" not in request_log.text
