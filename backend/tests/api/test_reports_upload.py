"""POST /api/reports/analyze: kiểm tra đầu vào theo D6, tạo report, evidence, giới hạn tần suất."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.services.upload_validation import (
    MAX_IMAGE_BYTES,
    MAX_IMAGES,
    MAX_TEXT_CHARS,
    normalize_text,
    sniff_image_mime,
)
from tests.api.conftest import JPEG_BYTES, PNG_BYTES, WEBP_BYTES, Harness

ANALYZE = "/api/reports/analyze"


def _image(name: str, data: bytes, mime: str) -> tuple[str, tuple[str, bytes, str]]:
    return ("images", (name, data, mime))


def _post(client: TestClient, *, text: str | None = None, files: list[Any] | None = None):
    data = {"text": text} if text is not None else {}
    return client.post(ANALYZE, data=data, files=files or [])


# --- Kiểm tra thuần (không HTTP) ---


def test_text_at_limit_is_accepted() -> None:
    assert normalize_text("a" * MAX_TEXT_CHARS) == "a" * MAX_TEXT_CHARS


def test_text_over_limit_is_rejected_with_validation_error() -> None:
    from app.core.errors import AppError

    with pytest.raises(AppError) as info:
        normalize_text("a" * (MAX_TEXT_CHARS + 1))
    assert info.value.code == "validation_error"
    assert info.value.status == 422


def test_whitespace_only_text_is_treated_as_absent() -> None:
    assert normalize_text("   \n\t ") is None


@pytest.mark.parametrize(
    ("data", "mime"),
    [(JPEG_BYTES, "image/jpeg"), (PNG_BYTES, "image/png"), (WEBP_BYTES, "image/webp")],
)
def test_magic_bytes_identify_supported_images(data: bytes, mime: str) -> None:
    assert sniff_image_mime(data) == mime


def test_gif_signature_is_rejected() -> None:
    from app.core.errors import AppError

    with pytest.raises(AppError) as info:
        sniff_image_mime(b"GIF89a" + b"\x00" * 32)
    assert info.value.code == "unsupported_media_type"
    assert info.value.status == 415


# --- Route: thành công ---


def test_three_images_create_one_report_with_ordered_evidence(
    client: TestClient, harness: Harness
) -> None:
    first = JPEG_BYTES + b"1"
    second = PNG_BYTES + b"2"
    third = WEBP_BYTES + b"3"
    files = [
        _image("a.jpg", first, "image/jpeg"),
        _image("b.png", second, "image/png"),
        _image("c.webp", third, "image/webp"),
    ]

    response = _post(client, text="Nhắn tin xin việc #known", files=files)

    assert response.status_code == 202
    body = response.json()
    assert set(body) == {"report_id", "status"}
    assert body["status"] == "processing"
    report_id = body["report_id"]
    assert list(harness.store.reports) == [report_id]

    evidences = harness.store.evidences[report_id]
    assert [e.position for e in evidences] == [0, 1, 2, 3]
    assert [e.kind.value for e in evidences] == ["text", "image", "image", "image"]
    # Ảnh được lưu đúng thứ tự gửi lên: vị trí 1, 2, 3 ứng với byte đã gửi.
    stored = [harness.supabase.objects[e.storage_path] for e in evidences[1:]]
    assert stored == [first, second, third]
    assert all(e.storage_path.startswith(f"{report_id}/") for e in evidences[1:])


def test_text_evidence_does_not_store_raw_text(client: TestClient, harness: Harness) -> None:
    secret = "Chuyển 500000 đ cho tài khoản 999912345678 ngay #known"
    response = _post(client, text=secret)

    assert response.status_code == 202
    evidences = harness.store.evidences[response.json()["report_id"]]
    assert len(evidences) == 1
    # DATA_SCHEMA mục 6: text_content chỉ được chứa bản đã che PII. Bản che chưa có (B-07),
    # nên không lưu gì. Văn bản chỉ sống trong bộ nhớ để chạy nền.
    assert evidences[0].text_content is None
    assert secret not in repr(evidences[0])


def test_image_only_submission_is_accepted(client: TestClient, harness: Harness) -> None:
    response = _post(client, files=[_image("a.jpg", JPEG_BYTES, "image/jpeg")])
    assert response.status_code == 202
    evidences = harness.store.evidences[response.json()["report_id"]]
    assert [e.position for e in evidences] == [0]


def test_empty_file_part_is_rejected_by_framework_validation(client: TestClient) -> None:
    # Part có filename="" (trình duyệt gửi khi ô chọn ảnh trống) bị FastAPI từ chối trước khi vào
    # logic của ta, với 422 validation_error. Frontend không được gửi part này: nếu không có ảnh
    # thì bỏ hẳn field `images`. Ghi nhận cho T-08.
    files = [("images", ("", b"", "application/octet-stream"))]
    response = _post(client, text="có nội dung", files=files)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_six_images_are_the_maximum(client: TestClient, harness: Harness) -> None:
    files = [_image(f"{i}.jpg", JPEG_BYTES + bytes([i]), "image/jpeg") for i in range(MAX_IMAGES)]
    response = _post(client, files=files)
    assert response.status_code == 202
    assert len(harness.store.evidences[response.json()["report_id"]]) == MAX_IMAGES


# --- Route: lỗi đầu vào ---


def test_seven_images_are_rejected_before_anything_is_stored(
    client: TestClient, harness: Harness
) -> None:
    files = [_image(f"{i}.jpg", JPEG_BYTES, "image/jpeg") for i in range(MAX_IMAGES + 1)]
    response = _post(client, text="x", files=files)

    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == "too_many_images"
    assert body["details"] == {"max_images": MAX_IMAGES}
    assert harness.store.reports == {}
    assert harness.supabase.uploads == []


def test_image_over_five_mb_is_rejected_with_413(client: TestClient, harness: Harness) -> None:
    oversized = JPEG_BYTES + b"\x00" * (MAX_IMAGE_BYTES + 1 - len(JPEG_BYTES))
    response = _post(client, files=[_image("big.jpg", oversized, "image/jpeg")])

    assert response.status_code == 413
    body = response.json()["error"]
    assert body["code"] == "file_too_large"
    assert body["details"] == {"max_bytes": MAX_IMAGE_BYTES}
    assert harness.store.reports == {}


def test_image_exactly_five_mb_is_accepted(client: TestClient) -> None:
    exact = JPEG_BYTES + b"\x00" * (MAX_IMAGE_BYTES - len(JPEG_BYTES))
    response = _post(client, files=[_image("edge.jpg", exact, "image/jpeg")])
    assert response.status_code == 202


def test_fake_png_extension_with_text_content_is_rejected(
    client: TestClient, harness: Harness
) -> None:
    # Đuôi .png và Content-Type image/png nhưng nội dung là văn bản: magic bytes không khớp.
    response = _post(client, files=[_image("anh.png", b"day khong phai anh", "image/png")])

    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_media_type"
    assert harness.store.reports == {}


def test_no_text_and_no_images_is_empty_input(client: TestClient, harness: Harness) -> None:
    response = client.post(ANALYZE)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "empty_input"
    assert harness.store.reports == {}


def test_whitespace_text_without_images_is_empty_input(client: TestClient) -> None:
    response = _post(client, text="   \n  ")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "empty_input"


def test_text_over_limit_is_rejected_by_route(client: TestClient, harness: Harness) -> None:
    response = _post(client, text="a" * (MAX_TEXT_CHARS + 1))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert harness.store.reports == {}


def test_storage_failure_removes_report_and_returns_internal_error(
    client: TestClient, harness: Harness
) -> None:
    harness.supabase.fail_upload = True
    response = _post(client, files=[_image("a.jpg", JPEG_BYTES, "image/jpeg")])

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert harness.store.reports == {}
    assert len(harness.store.deleted) == 1


def test_real_mode_without_pipeline_returns_503_not_a_stub(
    make_client: Any, harness: Harness
) -> None:
    # AI_MODE=real chưa có pipeline thật (B-08). Không được trả StubPipeline thay thế.
    client = make_client(
        settings=Settings(_env_file=None, AI_MODE="real"), real_pipeline_factory=True
    )
    response = _post(client, text="#known")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_not_configured"
    assert harness.store.reports == {}


# --- Giới hạn tần suất ---


def test_eleventh_request_within_a_minute_is_rate_limited(client: TestClient) -> None:
    statuses = [_post(client, text="#known").status_code for _ in range(10)]
    assert statuses == [202] * 10

    response = _post(client, text="#known")
    assert response.status_code == 429
    body = response.json()["error"]
    assert body["code"] == "rate_limited"
    assert body["details"]["retry_after_seconds"] >= 1


def test_rate_limit_is_per_app_instance(make_client: Any) -> None:
    first = make_client()
    second = make_client()
    for _ in range(10):
        assert _post(first, text="#known").status_code == 202
    assert _post(first, text="#known").status_code == 429
    assert _post(second, text="#known").status_code == 202


def test_rate_limiter_releases_after_window() -> None:
    from app.api.reports import RateLimiter

    now = [0.0]
    limiter = RateLimiter(limit=2, window_seconds=60.0, clock=lambda: now[0])
    assert limiter.hit("ip") is None
    assert limiter.hit("ip") is None
    retry = limiter.hit("ip")
    assert retry is not None and 0 < retry <= 60
    now[0] = 61.0
    assert limiter.hit("ip") is None
