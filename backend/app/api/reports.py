"""API báo cáo phân tích: POST /api/reports/analyze và GET /api/reports/{report_id} (T-05).

Quy tắc: `report_id` là UUID4 do DB sinh, đóng vai trò capability (D7). UUID sai hoặc không có
báo cáo đều trả 404 cùng một thông điệp. Không có endpoint liệt kê.
"""

import math
import time
import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Path, Request, UploadFile

from app.ai.interfaces import AnalysisPipeline
from app.core.config import Settings
from app.core.deps import (
    get_budget_gate,
    get_evidence_storage,
    get_pipeline,
    get_report_store,
    get_settings,
)
from app.core.errors import AppError, error_responses
from app.schemas.ai_enums import EvidenceKind, ReportStatus
from app.schemas.reports import AnalyzeAccepted, EvidenceView, ReportResponse
from app.services.analysis_runner import (
    AllowCall,
    EvidenceBlobs,
    ReportStore,
    create_submission,
    run_analysis,
)
from app.services.upload_validation import MAX_TEXT_CHARS, validate_submission

router = APIRouter(tags=["reports"])

CodePath = Annotated[str, Path()]

ANALYZE_RATE_LIMIT = 10
ANALYZE_RATE_WINDOW_SECONDS = 60.0
_MAX_TRACKED_CLIENTS = 10_000
_NOT_FOUND_MESSAGE = "Không tìm thấy báo cáo"


class RateLimiter:
    """Giới hạn số lượt theo khóa (IP) trong cửa sổ trượt, giữ trong bộ nhớ tiến trình.

    Chỉ đúng khi chạy một instance. Nhiều instance thì mỗi instance đếm riêng (kiro.md T-05 mục 5).
    """

    def __init__(
        self,
        *,
        limit: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._limit = limit
        self._window = window_seconds
        self._clock = clock
        self._hits: dict[str, list[float]] = {}

    def hit(self, key: str) -> float | None:
        """Ghi nhận một lượt. Trả None nếu được phép, hoặc số giây phải chờ nếu bị chặn."""
        now = self._clock()
        cutoff = now - self._window
        recent = [t for t in self._hits.get(key, []) if t > cutoff]
        if len(recent) >= self._limit:
            self._hits[key] = recent
            return max(0.0, recent[0] + self._window - now)
        recent.append(now)
        self._hits[key] = recent
        if len(self._hits) > _MAX_TRACKED_CLIENTS:
            self._sweep(cutoff)
        return None

    def _sweep(self, cutoff: float) -> None:
        for key in [k for k, times in self._hits.items() if not times or times[-1] <= cutoff]:
            del self._hits[key]


def get_analyze_rate_limiter(request: Request) -> RateLimiter:
    """Một limiter cho mỗi app instance, lưu trên app.state. Test tạo app mới nên không chung."""
    limiter: RateLimiter | None = getattr(request.app.state, "analyze_rate_limiter", None)
    if limiter is None:
        limiter = RateLimiter(limit=ANALYZE_RATE_LIMIT, window_seconds=ANALYZE_RATE_WINDOW_SECONDS)
        request.app.state.analyze_rate_limiter = limiter
    return limiter


def _client_key(request: Request) -> str:
    # Dùng IP do ASGI server cung cấp. Khi chạy sau proxy (Render), uvicorn phải được cấu hình
    # --forwarded-allow-ips để IP này là IP khách thật (xem ghi chú T-14).
    return request.client.host if request.client else "unknown"


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
    except (ValueError, TypeError, AttributeError):
        return False
    return True


def _report_not_found() -> AppError:
    return AppError("report_not_found", _NOT_FOUND_MESSAGE, 404)


@router.post(
    "/api/reports/analyze",
    status_code=202,
    response_model=AnalyzeAccepted,
    responses=error_responses(413, 415, 422, 429, 500, 503),
)
async def analyze(
    request: Request,
    background_tasks: BackgroundTasks,
    settings: Annotated[Settings, Depends(get_settings)],
    store: Annotated[ReportStore, Depends(get_report_store)],
    blobs: Annotated[EvidenceBlobs, Depends(get_evidence_storage)],
    pipeline: Annotated[AnalysisPipeline, Depends(get_pipeline)],
    budget: Annotated[AllowCall, Depends(get_budget_gate)],
    limiter: Annotated[RateLimiter, Depends(get_analyze_rate_limiter)],
    text: Annotated[str | None, Form(max_length=MAX_TEXT_CHARS)] = None,
    images: Annotated[list[UploadFile] | None, File()] = None,
) -> AnalyzeAccepted:
    retry_after = limiter.hit(_client_key(request))
    if retry_after is not None:
        raise AppError(
            "rate_limited",
            "Bạn gửi quá nhiều yêu cầu. Thử lại sau ít phút.",
            429,
            {"retry_after_seconds": max(1, math.ceil(retry_after))},
        )

    submission = await validate_submission(text, images)
    report_id = await create_submission(store, blobs, submission)

    # Cổng hạn mức chỉ áp dụng khi AI_MODE=real, tức là khi có lượt gọi Bedrock. Stub không gọi
    # provider nên không đếm vào hạn mức và không phụ thuộc cờ bedrock_enabled.
    gate = budget if settings.AI_MODE == "real" else None
    background_tasks.add_task(
        run_analysis,
        report_id,
        store=store,
        blobs=blobs,
        pipeline=pipeline,
        text=submission.text,
        allow_call=gate,
    )
    return AnalyzeAccepted(report_id=report_id, status=ReportStatus.PROCESSING)


@router.get(
    "/api/reports/{report_id}",
    response_model=ReportResponse,
    responses=error_responses(404, 500, 503),
)
async def get_report(
    report_id: CodePath,
    store: Annotated[ReportStore, Depends(get_report_store)],
    blobs: Annotated[EvidenceBlobs, Depends(get_evidence_storage)],
) -> ReportResponse:
    if not _is_uuid(report_id):
        raise _report_not_found()
    detail = await store.get_report_detail(report_id)
    if detail is None:
        raise _report_not_found()

    views: list[EvidenceView] = []
    for record in await store.list_evidences(report_id):
        signed: str | None = None
        if record.kind == EvidenceKind.IMAGE and record.storage_path:
            # TTL lấy từ cấu hình của EvidenceStorage (mặc định 300 giây, D7).
            signed = await blobs.signed_url(record.storage_path)
        views.append(
            EvidenceView(
                evidence_id=record.evidence_id,
                kind=record.kind,
                order=record.position,
                signed_url=signed,
                # Bản xem trước văn bản đã che PII cần B-07 (mask_text). Chưa có nên để trống.
                text_preview_masked=None,
            )
        )
    return ReportResponse(
        report_id=detail.report_id,
        status=detail.status,
        created_at=detail.created_at,
        evidences=views,
        result=detail.result,
        error=detail.error,
    )
