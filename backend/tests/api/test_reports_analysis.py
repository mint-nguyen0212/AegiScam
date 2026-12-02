"""run_analysis và create_submission: chạy nền, ghi kết quả hoặc lỗi, lọc thực thể, log sạch."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderConfigError,
    ProviderQuotaExceeded,
    ProviderUnavailable,
)
from app.core.errors import AppError
from app.schemas.ai_enums import EvidenceKind, ReportStatus
from app.schemas.analysis import AnalysisResult
from app.services.analysis_runner import create_submission, run_analysis
from app.services.upload_validation import ValidatedImage, ValidatedSubmission
from tests.api.conftest import JPEG_BYTES, PNG_BYTES, FakePipeline, Harness

EXAMPLES = Path(__file__).resolve().parents[3] / "docs" / "contracts" / "examples"
PHONE_OTHER = "0912345678"
TIMEOUT_MESSAGE = "Phân tích quá 90 giây. Vui lòng thử lại."


async def _submit(
    harness: Harness,
    text: str | None,
    images: tuple[tuple[bytes, str], ...] = (),
) -> str:
    submission = ValidatedSubmission(
        text=text,
        images=tuple(ValidatedImage(data=d, mime=m) for d, m in images),
    )
    return await create_submission(harness.store, harness.blobs, submission)


def _known_result(
    report_id: str, *, extra_entities: list[dict[str, Any]] | None = None
) -> AnalysisResult:
    data = json.loads((EXAMPLES / "analysis_known_campaign.json").read_text(encoding="utf-8"))
    data["report_id"] = report_id
    data["entities"] = data["entities"] + (extra_entities or [])
    return AnalysisResult.model_validate(data)


def _other_phone_entity() -> dict[str, Any]:
    return {
        "type": "phone",
        "normalized_value": PHONE_OTHER,
        "valid": True,
        "role": "other",
        "blocklist_status": "no_report_found",
        "campaign_ids": [],
    }


async def _run(harness: Harness, report_id: str, text: str | None, **kwargs: Any) -> None:
    await run_analysis(
        report_id,
        store=harness.store,
        blobs=harness.blobs,
        pipeline=harness.pipeline,
        text=text,
        **kwargs,
    )


# --- Thành công ---


async def test_successful_run_marks_report_completed_with_stub_label(harness: Harness) -> None:
    report_id = await _submit(harness, "Tin nhắn có #known")
    await _run(harness, report_id, "Tin nhắn có #known")

    row = harness.store.reports[report_id]
    assert row["status"] == ReportStatus.COMPLETED
    assert row["error"] is None
    assert row["result"].model_info.is_stub is True
    assert row["result"].report_id == report_id


async def test_text_reaches_pipeline_in_memory_but_not_database(harness: Harness) -> None:
    text = "Chuyển khoản gấp #known"
    report_id = await _submit(harness, text)
    await _run(harness, report_id, text)

    received = harness.pipeline.received[0]
    assert received.text == text
    text_evidence = harness.store.evidences[report_id][0]
    assert text_evidence.kind == EvidenceKind.TEXT
    assert text_evidence.text_content is None


async def test_images_reach_pipeline_with_bytes_in_position_order(harness: Harness) -> None:
    report_id = await _submit(harness, None, ((JPEG_BYTES, "image/jpeg"), (PNG_BYTES, "image/png")))
    await _run(harness, report_id, None)

    evidences = harness.pipeline.received[0].evidences
    assert [e.order for e in evidences] == [0, 1]
    assert [e.data for e in evidences] == [JPEG_BYTES, PNG_BYTES]
    assert [e.mime for e in evidences] == ["image/jpeg", "image/png"]


# --- Timeout và lỗi ---


async def test_pipeline_timeout_marks_failed_with_analysis_timeout(harness: Harness) -> None:
    harness.pipeline = FakePipeline(delay_seconds=5)
    report_id = await _submit(harness, "#known")
    await _run(harness, report_id, "#known", timeout_seconds=0.05)

    row = harness.store.reports[report_id]
    assert row["status"] == ReportStatus.FAILED
    assert row["result"] is None
    assert row["error"].code == "analysis_timeout"
    assert row["error"].message == TIMEOUT_MESSAGE
    assert row["error"].details is None


async def test_default_timeout_is_ninety_seconds() -> None:
    from app.services.analysis_runner import ANALYSIS_TIMEOUT_SECONDS

    assert ANALYSIS_TIMEOUT_SECONDS == 90


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (ProviderUnavailable("máy chủ lỗi"), "provider_unavailable"),
        (ProviderQuotaExceeded("hết hạn mức"), "provider_unavailable"),
        (ProviderConfigError("khóa bị từ chối"), "provider_unavailable"),
        (ProviderBadOutput("sai schema"), "internal_error"),
        (RuntimeError("lỗi bất ngờ"), "internal_error"),
    ],
)
async def test_provider_and_unexpected_errors_map_to_contract_codes(
    harness: Harness, error: BaseException, code: str
) -> None:
    harness.pipeline = FakePipeline(error=error)
    report_id = await _submit(harness, "#known")
    await _run(harness, report_id, "#known")

    row = harness.store.reports[report_id]
    assert row["status"] == ReportStatus.FAILED
    assert row["error"].code == code


async def test_unexpected_error_message_never_leaks_into_stored_error(harness: Harness) -> None:
    harness.pipeline = FakePipeline(error=RuntimeError(f"rò rỉ {PHONE_OTHER}"))
    report_id = await _submit(harness, "#known")
    await _run(harness, report_id, "#known")

    stored = harness.store.reports[report_id]["error"]
    assert PHONE_OTHER not in stored.message
    assert stored.details is None
    assert PHONE_OTHER not in json.dumps(stored.model_dump())


async def test_report_id_mismatch_is_internal_error(harness: Harness) -> None:
    report_id = await _submit(harness, "#known")
    harness.pipeline = FakePipeline(result=_known_result("11111111-1111-4111-8111-111111111111"))
    await _run(harness, report_id, "#known")

    assert harness.store.reports[report_id]["error"].code == "internal_error"


async def test_storage_failure_during_download_marks_failed(harness: Harness) -> None:
    report_id = await _submit(harness, None, ((JPEG_BYTES, "image/jpeg"),))
    harness.supabase.objects.clear()  # ảnh đã mất khỏi bucket
    await _run(harness, report_id, None)

    assert harness.store.reports[report_id]["error"].code == "internal_error"
    assert harness.pipeline.received == []


# --- Hạn mức và cổng Bedrock ---


async def test_budget_denied_marks_provider_unavailable_without_calling_pipeline(
    harness: Harness,
) -> None:
    harness.budget_allows = False
    report_id = await _submit(harness, "#known")
    await _run(harness, report_id, "#known", allow_call=harness.allow_call)

    assert harness.store.reports[report_id]["error"].code == "provider_unavailable"
    assert harness.pipeline.received == []
    assert harness.budget_calls == 1


async def test_budget_allowed_runs_pipeline(harness: Harness) -> None:
    report_id = await _submit(harness, "#known")
    await _run(harness, report_id, "#known", allow_call=harness.allow_call)

    assert harness.store.reports[report_id]["status"] == ReportStatus.COMPLETED
    assert harness.budget_calls == 1


# --- Lọc thực thể (D2) ---


async def test_other_role_entities_are_not_stored(harness: Harness) -> None:
    report_id = await _submit(harness, "#known")
    harness.pipeline = FakePipeline(
        result=_known_result(report_id, extra_entities=[_other_phone_entity()])
    )
    await _run(harness, report_id, "#known")

    stored_entities = harness.store.stored_entities[report_id]
    assert [e.role for e in stored_entities] == ["suspect", "suspect"]
    assert all(e.normalized_value != PHONE_OTHER for e in stored_entities)

    result = harness.store.reports[report_id]["result"]
    assert all(e.role == "suspect" for e in result.entities)
    # Số của nạn nhân không được lưu thô trong JSON kết quả.
    assert PHONE_OTHER not in json.dumps(result.model_dump(mode="json"))


async def test_suspect_entities_are_stored_for_blocklist(harness: Harness) -> None:
    report_id = await _submit(harness, "#known")
    await _run(harness, report_id, "#known")

    values = sorted(e.normalized_value for e in harness.store.stored_entities[report_id])
    assert values == ["999912345678", "congtac-nhanh.example"]


# --- Ghi tệp và dọn dẹp ---


async def test_database_failure_at_submission_cleans_up_report_and_storage(
    harness: Harness,
) -> None:
    original_add = harness.store.add_evidence

    async def failing_add(*args: Any, **kwargs: Any) -> str:
        if kwargs.get("kind") == EvidenceKind.IMAGE:
            raise RuntimeError("db tạm lỗi")
        return await original_add(*args, **kwargs)

    harness.store.add_evidence = failing_add  # type: ignore[method-assign]
    submission = ValidatedSubmission(
        text=None, images=(ValidatedImage(data=JPEG_BYTES, mime="image/jpeg"),)
    )
    with pytest.raises(AppError) as info:
        await create_submission(harness.store, harness.blobs, submission)

    assert info.value.code == "internal_error"
    assert harness.store.reports == {}
    assert harness.supabase.objects == {}


# --- Log ---


def test_logs_never_contain_submitted_content(
    make_client: Any, harness: Harness, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    secret_text = f"Gửi về số {PHONE_OTHER} và đường link bí mật #known"
    client: TestClient = make_client(
        pipeline=FakePipeline(error=RuntimeError(f"lỗi kèm {secret_text}"))
    )

    response = client.post(
        "/api/reports/analyze",
        data={"text": secret_text},
        files=[("images", ("anh.jpg", JPEG_BYTES, "image/jpeg"))],
    )

    assert response.status_code == 202
    report_id = response.json()["report_id"]
    assert harness.store.reports[report_id]["error"].code == "internal_error"
    assert "analysis_failed" in caplog.text
    assert report_id in caplog.text
    assert PHONE_OTHER not in caplog.text
    assert "bí mật" not in caplog.text
    assert "#known" not in caplog.text


async def test_successful_run_logs_only_report_id_and_status(
    harness: Harness, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    report_id = await _submit(harness, f"Số {PHONE_OTHER} #known")
    await _run(harness, report_id, f"Số {PHONE_OTHER} #known")

    assert "analysis_completed" in caplog.text
    assert report_id in caplog.text
    assert PHONE_OTHER not in caplog.text
