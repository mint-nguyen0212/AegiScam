"""GET /api/reports/{report_id}: 404 thống nhất, ReportResponse theo trạng thái, TTL 300 giây."""

from __future__ import annotations

import logging
import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.schemas.ai_enums import EvidenceKind
from app.services.analysis_runner import create_submission, run_analysis
from app.services.upload_validation import ValidatedSubmission
from tests.api.conftest import JPEG_BYTES, FakePipeline, Harness

NOT_FOUND_BODY = {
    "error": {
        "code": "report_not_found",
        "message": "Không tìm thấy báo cáo",
        "details": None,
    }
}


def _get(client: TestClient, report_id: str):
    return client.get(f"/api/reports/{report_id}")


def test_unknown_uuid_returns_404_with_contract_body(client: TestClient) -> None:
    response = _get(client, str(uuid.uuid4()))
    assert response.status_code == 404
    assert response.json() == NOT_FOUND_BODY


@pytest.mark.parametrize(
    "bad_id",
    ["abc", "x'; DROP TABLE reports; --", "00000000-0000-0000-0000-00000000000Z", "%20"],
)
def test_malformed_id_returns_same_404_as_missing_report(client: TestClient, bad_id: str) -> None:
    response = _get(client, bad_id)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND_BODY


async def test_processing_report_has_no_result_and_no_error(
    client: TestClient, harness: Harness
) -> None:
    report_id = await harness.store.create_report()
    response = _get(client, report_id)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "processing"
    assert body["result"] is None
    assert body["error"] is None
    assert body["evidences"] == []
    assert body["created_at"].startswith("2026-11-28T10:00:00")


def test_completed_report_returns_result_and_signed_image_urls(
    client: TestClient, harness: Harness
) -> None:
    response = client.post(
        "/api/reports/analyze",
        data={"text": "Nội dung có #known"},
        files=[("images", ("a.jpg", JPEG_BYTES, "image/jpeg"))],
    )
    report_id = response.json()["report_id"]

    body = _get(client, report_id).json()
    assert body["status"] == "completed"
    assert body["error"] is None
    assert body["result"]["report_id"] == report_id
    assert body["result"]["model_info"]["is_stub"] is True

    text_views = [e for e in body["evidences"] if e["kind"] == "text"]
    image_views = [e for e in body["evidences"] if e["kind"] == "image"]
    assert len(text_views) == 1 and text_views[0]["signed_url"] is None
    assert text_views[0]["text_preview_masked"] is None
    assert len(image_views) == 1 and image_views[0]["signed_url"].startswith("https://")
    assert [e["order"] for e in body["evidences"]] == [0, 1]


def test_signed_url_uses_300_second_ttl(client: TestClient, harness: Harness) -> None:
    response = client.post(
        "/api/reports/analyze",
        files=[("images", ("a.jpg", JPEG_BYTES, "image/jpeg"))],
    )
    _get(client, response.json()["report_id"])

    assert harness.supabase.signed_calls
    assert all(ttl == 300 for _, ttl in harness.supabase.signed_calls)


def test_response_never_exposes_storage_path_or_bucket(client: TestClient) -> None:
    response = client.post(
        "/api/reports/analyze",
        files=[("images", ("a.jpg", JPEG_BYTES, "image/jpeg"))],
    )
    raw = _get(client, response.json()["report_id"]).text

    assert "storage_path" not in raw
    assert "/evidence/" not in raw.replace("/storage/v1/object/sign/evidence/", "")


async def test_failed_report_returns_error_and_no_result(
    client: TestClient, harness: Harness
) -> None:
    harness.pipeline = FakePipeline(delay_seconds=1)
    submission = ValidatedSubmission(text="#known", images=())
    report_id = await create_submission(harness.store, harness.blobs, submission)
    await run_analysis(
        report_id,
        store=harness.store,
        blobs=harness.blobs,
        pipeline=harness.pipeline,
        text="#known",
        timeout_seconds=0.01,
    )

    body = _get(client, report_id).json()
    assert body["status"] == "failed"
    assert body["result"] is None
    assert body["error"]["code"] == "analysis_timeout"
    assert body["error"]["message"] == "Phân tích quá 90 giây. Vui lòng thử lại."


def test_get_does_not_log_report_content(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    response = client.post(
        "/api/reports/analyze",
        data={"text": "số 0912345678 #known"},
        files=[("images", ("a.jpg", JPEG_BYTES, "image/jpeg"))],
    )
    _get(client, response.json()["report_id"])
    assert "0912345678" not in caplog.text


def test_evidence_kinds_are_text_or_image_only(client: TestClient) -> None:
    response = client.post(
        "/api/reports/analyze",
        data={"text": "#known"},
        files=[("images", ("a.jpg", JPEG_BYTES, "image/jpeg"))],
    )
    body: dict[str, Any] = _get(client, response.json()["report_id"]).json()
    assert {e["kind"] for e in body["evidences"]} == {
        EvidenceKind.TEXT.value,
        EvidenceKind.IMAGE.value,
    }
