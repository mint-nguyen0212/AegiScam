"""Tạo báo cáo, lưu bằng chứng và chạy phân tích nền (T-05, D5, D6, D2).

Luồng: `create_submission` ghi report `processing` và các evidence trước khi trả 202. Sau đó
`run_analysis` chạy trong BackgroundTasks, gọi pipeline với timeout và ghi kết quả hoặc lỗi.

Văn bản người dùng chỉ giữ trong bộ nhớ của tiến trình. Chưa lưu vào DB, vì cột
`evidences.text_content` chỉ được chứa bản đã che PII (DATA_SCHEMA mục 6) và bước che PII
(`mask_text`, B-07) chưa có trên dev. Log không ghi nội dung, chỉ ghi report_id, mã kết quả và
thời lượng.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Protocol

from app.ai.interfaces import AnalysisPipeline
from app.ai.providers.errors import ProviderBadOutput, ProviderError
from app.core.errors import AppError
from app.schemas.ai_enums import EvidenceKind
from app.schemas.analysis import AnalysisResult, EvidenceInput, ReportInput
from app.schemas.errors import ErrorBody
from app.services.upload_validation import ValidatedSubmission

if TYPE_CHECKING:
    # Chỉ để kiểm tra kiểu. Repository kéo psycopg, nên không import lúc chạy (xem core/db.py).
    from app.repositories.reports import EvidenceRecord, ReportDetail

logger = logging.getLogger("app.analysis")

ANALYSIS_TIMEOUT_SECONDS = 90

# Thông điệp tiếng Việt cho từng mã lỗi (D10). Không chứa nội dung người dùng.
_FAILURE_MESSAGES: dict[str, str] = {
    "analysis_timeout": "Phân tích quá 90 giây. Vui lòng thử lại.",
    "provider_unavailable": "Dịch vụ phân tích tạm thời không khả dụng. Vui lòng thử lại sau.",
    "internal_error": "Lỗi hệ thống, vui lòng thử lại sau.",
}

AllowCall = Callable[[], Awaitable[bool]]


class ReportStore(Protocol):
    """Các thao tác DB mà luồng báo cáo cần. `PgReportRepository` thỏa mãn Protocol này."""

    async def create_report(self) -> str: ...

    async def add_evidence(
        self,
        report_id: str,
        *,
        kind: EvidenceKind,
        position: int,
        storage_path: str | None = None,
        mime: str | None = None,
        text_content: str | None = None,
        quality: str | None = None,
        evidence_id: str | None = None,
    ) -> str: ...

    async def list_evidences(self, report_id: str) -> list[EvidenceRecord]: ...

    async def complete_report(self, report_id: str, result: AnalysisResult) -> None: ...

    async def set_failed(self, report_id: str, error: ErrorBody) -> None: ...

    async def get_report_detail(self, report_id: str) -> ReportDetail | None: ...

    async def delete_report(self, report_id: str) -> None: ...


class EvidenceBlobs(Protocol):
    """Ảnh bằng chứng trong bucket private. `EvidenceStorage` thỏa mãn Protocol này."""

    async def upload_evidence(
        self, report_id: str, evidence_id: str, data: bytes, mime: str
    ) -> str: ...

    async def download(self, path: str) -> bytes: ...

    async def signed_url(self, path: str, ttl_seconds: int | None = None) -> str: ...

    async def delete_many(self, paths: list[str]) -> None: ...


async def create_submission(
    store: ReportStore, blobs: EvidenceBlobs, submission: ValidatedSubmission
) -> str:
    """Tạo report `processing`, lưu ảnh và dòng evidence theo thứ tự. Trả về report_id.

    Thứ tự position: text (nếu có) là 0, sau đó là các ảnh theo đúng thứ tự gửi lên.
    Nếu bước nào lỗi, xóa ảnh đã tải lên và xóa report, rồi báo `internal_error`.
    """
    report_id = await store.create_report()
    uploaded_paths: list[str] = []
    try:
        position = 0
        if submission.text is not None:
            await store.add_evidence(report_id, kind=EvidenceKind.TEXT, position=position)
            position += 1
        for image in submission.images:
            evidence_id = str(uuid.uuid4())
            path = await blobs.upload_evidence(report_id, evidence_id, image.data, image.mime)
            uploaded_paths.append(path)
            await store.add_evidence(
                report_id,
                kind=EvidenceKind.IMAGE,
                position=position,
                storage_path=path,
                mime=image.mime,
                evidence_id=evidence_id,
            )
            position += 1
    except Exception as exc:
        logger.error("submission_failed report_id=%s exc_type=%s", report_id, type(exc).__name__)
        await _cleanup_submission(store, blobs, report_id, uploaded_paths)
        raise AppError("internal_error", _FAILURE_MESSAGES["internal_error"], 500) from exc
    logger.info("submission_created report_id=%s evidences=%d", report_id, position)
    return report_id


async def _cleanup_submission(
    store: ReportStore, blobs: EvidenceBlobs, report_id: str, uploaded_paths: list[str]
) -> None:
    try:
        if uploaded_paths:
            await blobs.delete_many(uploaded_paths)
    except Exception as exc:
        logger.error(
            "cleanup_storage_failed report_id=%s exc_type=%s", report_id, type(exc).__name__
        )
    try:
        await store.delete_report(report_id)
    except Exception as exc:
        logger.error(
            "cleanup_report_failed report_id=%s exc_type=%s", report_id, type(exc).__name__
        )


async def run_analysis(
    report_id: str,
    *,
    store: ReportStore,
    blobs: EvidenceBlobs,
    pipeline: AnalysisPipeline,
    text: str | None,
    allow_call: AllowCall | None = None,
    timeout_seconds: float = ANALYSIS_TIMEOUT_SECONDS,
) -> None:
    """Chạy phân tích và ghi kết quả hoặc lỗi vào report. Không ném lỗi ra ngoài.

    `allow_call` là cổng hạn mức (chỉ truyền khi AI_MODE=real). Trả False thì báo
    `provider_unavailable` và không gọi pipeline. Không chuyển sang provider khác (kiro.md §12).
    """
    started = time.perf_counter()
    try:
        if allow_call is not None and not await allow_call():
            await _mark_failed(store, report_id, "provider_unavailable", reason="budget")
            return
        result = await asyncio.wait_for(
            _prepare_and_run(report_id, store=store, blobs=blobs, pipeline=pipeline, text=text),
            timeout=timeout_seconds,
        )
    except TimeoutError:
        await _mark_failed(store, report_id, "analysis_timeout")
        return
    except ProviderBadOutput as exc:
        # D4: lỗi schema đã được retry trong provider. Nếu vẫn lọt đến đây là lỗi của pipeline.
        await _mark_failed(store, report_id, "internal_error", reason=type(exc).__name__)
        return
    except ProviderError as exc:
        await _mark_failed(store, report_id, "provider_unavailable", reason=type(exc).__name__)
        return
    except Exception as exc:
        await _mark_failed(store, report_id, "internal_error", reason=type(exc).__name__)
        return

    if result.report_id != report_id:
        await _mark_failed(store, report_id, "internal_error", reason="report_id_mismatch")
        return

    # D2: chỉ thực thể `suspect` được giữ lại. Thực thể `other` (ví dụ số điện thoại của nạn nhân)
    # không được lưu thô trong kết quả.
    stored = result.model_copy(
        update={"entities": [e for e in result.entities if e.role == "suspect"]}
    )
    try:
        await store.complete_report(report_id, stored)
    except Exception as exc:
        await _mark_failed(store, report_id, "internal_error", reason=type(exc).__name__)
        return
    logger.info(
        "analysis_completed report_id=%s status=%s duration_ms=%.0f",
        report_id,
        stored.analysis_status.value,
        (time.perf_counter() - started) * 1000,
    )


async def _prepare_and_run(
    report_id: str,
    *,
    store: ReportStore,
    blobs: EvidenceBlobs,
    pipeline: AnalysisPipeline,
    text: str | None,
) -> AnalysisResult:
    """Đọc evidence, tải ảnh, chạy pipeline. Nằm trong `wait_for` nên tính cả thời gian tải."""
    records = await store.list_evidences(report_id)
    evidences = [await _to_evidence_input(record, blobs, text) for record in records]
    report_input = ReportInput(report_id=report_id, text=text, evidences=evidences)
    return await pipeline.run(report_input)


async def _to_evidence_input(
    record: EvidenceRecord, blobs: EvidenceBlobs, text: str | None
) -> EvidenceInput:
    if record.kind == EvidenceKind.TEXT:
        return EvidenceInput(
            evidence_id=record.evidence_id,
            kind=EvidenceKind.TEXT,
            order=record.position,
            text=text,
        )
    if not record.storage_path or not record.mime:
        raise ValueError("bằng chứng ảnh thiếu storage_path hoặc mime")
    data = await blobs.download(record.storage_path)
    return EvidenceInput(
        evidence_id=record.evidence_id,
        kind=EvidenceKind.IMAGE,
        order=record.position,
        data=data,
        mime=record.mime,
    )


async def _mark_failed(
    store: ReportStore,
    report_id: str,
    code: str,
    *,
    reason: str | None = None,
) -> None:
    """Ghi lỗi vào report. `reason` chỉ là tên loại exception, không phải nội dung lỗi."""
    logger.warning("analysis_failed report_id=%s code=%s reason=%s", report_id, code, reason or "-")
    error = ErrorBody(code=code, message=_FAILURE_MESSAGES[code], details=None)
    try:
        await store.set_failed(report_id, error)
    except Exception as exc:
        logger.error("mark_failed_error report_id=%s exc_type=%s", report_id, type(exc).__name__)
