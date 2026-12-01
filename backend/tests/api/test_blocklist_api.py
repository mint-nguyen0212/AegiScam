"""GET /api/blocklist/lookup: ba trạng thái, mã 422 đúng tên, không gọi mạng, không gọi AI.

Test dùng repository giả qua `app.dependency_overrides`. Không kết nối DB thật.
"""

from __future__ import annotations

import logging
import socket
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.deps import get_blocklist_repository, get_settings
from app.main import create_app
from app.repositories.blocklist import BlocklistRecord
from app.schemas.ai_enums import BlocklistStatus, EntityType
from app.schemas.blocklist import DISCLAIMER_PHRASE, BlocklistLookupResponse
from app.schemas.errors import ErrorResponse

ROUTE = "/api/blocklist/lookup"
FIRST = datetime(2026, 9, 3, 8, 0, tzinfo=UTC)
LAST = datetime(2026, 10, 15, 14, 30, tzinfo=UTC)


class FakeRepo:
    def __init__(self, records: Iterable[BlocklistRecord] = ()) -> None:
        self._records = {(r.entity_type, r.normalized_value): r for r in records}
        self.calls: list[tuple[EntityType, str]] = []

    async def get(self, entity_type: EntityType, normalized_value: str) -> BlocklistRecord | None:
        self.calls.append((entity_type, normalized_value))
        return self._records.get((entity_type, normalized_value))


REPORTED_DOMAIN = BlocklistRecord(
    entity_type=EntityType.DOMAIN,
    normalized_value="congtac-nhanh.example",
    display_value="congtac-nhanh.example",
    status=BlocklistStatus.REPORTED,
    report_count=7,
    first_reported_at=FIRST,
    last_reported_at=LAST,
    campaign_id="cv-don-hang-nhanh",
    is_sample=True,
)

PENDING_PHONE = BlocklistRecord(
    entity_type=EntityType.PHONE,
    normalized_value="0900000301",
    display_value="0900000301",
    status=BlocklistStatus.PENDING_VERIFICATION,
    report_count=2,
    first_reported_at=FIRST,
    last_reported_at=LAST,
    campaign_id=None,
    is_sample=True,
)


@pytest.fixture
def repo() -> FakeRepo:
    return FakeRepo([REPORTED_DOMAIN, PENDING_PHONE])


@pytest.fixture
def client(repo: FakeRepo) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_blocklist_repository] = lambda: repo
    return TestClient(app)


def _lookup(client: TestClient, lookup_type: str, value: str) -> Any:
    return client.get(ROUTE, params={"type": lookup_type, "value": value})


# --- Ba trạng thái ---------------------------------------------------------


def test_reported_domain_from_url_input(client: TestClient, repo: FakeRepo) -> None:
    response = _lookup(client, "url", "https://Congtac-Nhanh.example/login?x=1")
    assert response.status_code == 200
    body = BlocklistLookupResponse.model_validate(response.json())
    assert body.status is BlocklistStatus.REPORTED
    assert body.type == "url"
    assert body.entity_type is EntityType.DOMAIN
    assert body.normalized_value == "congtac-nhanh.example"
    assert body.display_value == "congtac-nhanh.example"
    assert body.report_count == 7
    assert body.related_campaign_ids == ["cv-don-hang-nhanh"]
    assert body.is_sample is True
    assert repo.calls == [(EntityType.DOMAIN, "congtac-nhanh.example")]


def test_pending_verification_phone(client: TestClient) -> None:
    response = _lookup(client, "phone", "+84 900 000 301")
    assert response.status_code == 200
    body = BlocklistLookupResponse.model_validate(response.json())
    assert body.status is BlocklistStatus.PENDING_VERIFICATION
    assert body.entity_type is EntityType.PHONE
    assert body.normalized_value == "0900000301"
    assert body.related_campaign_ids == []
    assert body.is_sample is True


def test_no_report_found_carries_disclaimer(client: TestClient) -> None:
    response = _lookup(client, "bank_account", "9999 0000 1111")
    assert response.status_code == 200
    body = BlocklistLookupResponse.model_validate(response.json())
    assert body.status is BlocklistStatus.NO_REPORT_FOUND
    assert body.entity_type is EntityType.BANK_ACCOUNT
    assert body.normalized_value == "999900001111"
    assert body.display_value == "999900001111"
    assert DISCLAIMER_PHRASE in body.disclaimer.lower()
    assert body.report_count is None
    assert body.first_reported_at is None
    assert body.last_reported_at is None
    assert body.related_campaign_ids == []
    assert body.is_sample is False
    assert body.recommendations


# --- Lỗi định dạng: 422 với mã invalid_* ----------------------------------


@pytest.mark.parametrize(
    ("lookup_type", "value", "code"),
    [
        ("url", "javascript:alert(1)", "invalid_url"),
        ("url", "file:///etc/passwd", "invalid_url"),
        ("url", "localhost", "invalid_url"),
        ("phone", "abc", "invalid_phone"),
        ("phone", "+1 555 123 4567", "invalid_phone"),
        ("bank_account", "12", "invalid_bank_account"),
        ("bank_account", "99991234abc", "invalid_bank_account"),
    ],
)
def test_invalid_value_returns_422_with_specific_code(
    client: TestClient, repo: FakeRepo, lookup_type: str, value: str, code: str
) -> None:
    response = _lookup(client, lookup_type, value)
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == code
    ErrorResponse.model_validate(body)
    assert value not in response.text
    assert repo.calls == []


def test_unknown_lookup_type_returns_422_validation_error(client: TestClient) -> None:
    response = _lookup(client, "domain", "congtac-nhanh.example")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_missing_value_returns_422_validation_error(client: TestClient) -> None:
    response = client.get(ROUTE, params={"type": "phone"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_value_longer_than_500_characters_is_rejected(client: TestClient, repo: FakeRepo) -> None:
    response = _lookup(client, "url", "a" * 501)
    assert response.status_code == 422
    assert repo.calls == []


# --- Không gọi mạng, không gọi AI, không log giá trị -----------------------


def test_endpoint_makes_no_network_calls(
    monkeypatch: pytest.MonkeyPatch, client: TestClient
) -> None:
    original_connect = socket.socket.connect

    def _guarded_connect(self: socket.socket, address: Any) -> None:
        host = address[0] if isinstance(address, tuple) else address
        # Cho phép loopback để event loop tự tạo socket nội bộ. Mọi địa chỉ khác là lỗi.
        if host in {"127.0.0.1", "::1"}:
            original_connect(self, address)
            return
        raise AssertionError("endpoint Blocklist không được kết nối ra ngoài")

    def _blocked_dns(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("endpoint Blocklist không được phân giải DNS")

    monkeypatch.setattr(socket.socket, "connect", _guarded_connect)
    monkeypatch.setattr(socket, "getaddrinfo", _blocked_dns)

    response = _lookup(client, "url", "https://congtac-nhanh.example/")
    assert response.status_code == 200


def _dependency_calls(dependant: Dependant) -> set[Callable[..., Any]]:
    calls: set[Callable[..., Any]] = set()
    for dependency in dependant.dependencies:
        if dependency.call is not None:
            calls.add(dependency.call)
        calls |= _dependency_calls(dependency)
    return calls


def _find_route(app: Any, path: str) -> APIRoute:
    """FastAPI mới bọc router đã include trong `_IncludedRouter`. Duyệt cả router gốc."""
    for entry in app.routes:
        original = getattr(entry, "original_router", None)
        candidates = original.routes if original is not None else [entry]
        for candidate in candidates:
            if isinstance(candidate, APIRoute) and candidate.path == path:
                return candidate
    raise AssertionError(f"không tìm thấy route {path}")


def test_endpoint_dependency_graph_has_no_ai_component() -> None:
    app = create_app()
    route = _find_route(app, ROUTE)
    calls = _dependency_calls(route.dependant)
    assert get_blocklist_repository in calls
    ai_calls = [c for c in calls if getattr(c, "__module__", "").startswith("app.ai")]
    assert ai_calls == []


def test_request_log_never_contains_lookup_value(
    caplog: pytest.LogCaptureFixture, client: TestClient
) -> None:
    caplog.set_level(logging.DEBUG)
    response = _lookup(client, "phone", "0900000301")
    assert response.status_code == 200
    # Chỉ kiểm tra log của app. Log của httpx là từ test client, không phải từ server.
    app_messages = [r.getMessage() for r in caplog.records if r.name.startswith("app")]
    assert app_messages, "phải có log từ app để kiểm tra"
    assert all("0900000301" not in m for m in app_messages)


def test_lookup_without_database_returns_503() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, DATABASE_URL=None)
    response = _lookup(TestClient(app), "phone", "0900000301")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_not_configured"
