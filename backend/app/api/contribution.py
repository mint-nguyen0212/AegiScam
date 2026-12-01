"""API đóng góp dữ liệu có consent: POST /api/reports/{report_id}/contribute (B-11, Bro).

Quy tắc:
- Từ chối (consent=false) trả status=declined và không ghi gì. Phân tích cá nhân không đổi.
- Đồng ý ghi một bản ghi `received`. Bản ghi không công khai, không dùng cho thống kê và không
  tạo campaign. Router không gọi campaign, blocklist hay pipeline.
- Mỗi báo cáo chỉ đóng góp một lần. Lần sau trả 409 already_contributed (store ném
  DuplicateContributionError khi trùng report_id).
- Báo cáo phải `completed`, nếu không trả 409 report_not_ready.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.ai.interfaces import ContributionStore, ReportReader
from app.ai.privacy.contribution import (
    DuplicateContributionError,
    InvalidRegionCodeError,
    build_contribution,
)
from app.ai.privacy.pii import safe_log_fields
from app.core.deps import get_contribution_store, get_report_reader
from app.core.errors import AppError, error_responses
from app.schemas.ai_enums import ContributionStatus, ReportStatus
from app.schemas.contribution import ContributeRequest, ContributeResponse

router = APIRouter(tags=["contribution"])
logger = logging.getLogger("app.contribution")

RECEIVED_MESSAGE = (
    "Cảm ơn bạn đã đóng góp. Dữ liệu đã được hệ thống tiếp nhận. Đây chưa phải dữ liệu "
    "đã xác minh và chưa được dùng cho thống kê công khai."
)
DECLINED_MESSAGE = "Bạn đã chọn không đóng góp. Kết quả phân tích cá nhân vẫn được giữ nguyên."
_NOT_FOUND_MESSAGE = "Không tìm thấy báo cáo"


def _report_not_found() -> AppError:
    return AppError("report_not_found", _NOT_FOUND_MESSAGE, 404)


def _canonical_report_id(raw: str) -> str:
    """UUID sai định dạng trả cùng 404 với báo cáo không tồn tại (D7)."""
    try:
        return str(uuid.UUID(raw))
    except (ValueError, TypeError, AttributeError):
        raise _report_not_found() from None


def _log_outcome(report_id: str, status: ContributionStatus, started: float) -> None:
    # Chỉ ghi report_id, mã trạng thái và thời lượng. Không ghi nội dung đóng góp.
    fields = safe_log_fields(
        report_id=report_id,
        status=status.value,
        duration_ms=(time.perf_counter() - started) * 1000,
    )
    logger.info("contribution_outcome %s", fields)


@router.post(
    "/api/reports/{report_id}/contribute",
    response_model=ContributeResponse,
    responses=error_responses(404, 409, 422, 500, 503),
)
async def contribute(
    report_id: Annotated[str, Path()],
    body: ContributeRequest,
    reader: Annotated[ReportReader, Depends(get_report_reader)],
    store: Annotated[ContributionStore, Depends(get_contribution_store)],
) -> ContributeResponse:
    started = time.perf_counter()
    canonical = _canonical_report_id(report_id)

    report = await reader.get_report(canonical)
    if report is None:
        raise _report_not_found()
    if report.status != ReportStatus.COMPLETED or report.result is None:
        raise AppError(
            "report_not_ready",
            "Báo cáo chưa xử lý xong nên chưa thể đóng góp.",
            409,
        )

    try:
        record = build_contribution(report, body)
    except InvalidRegionCodeError as exc:
        raise AppError(
            "validation_error",
            "Mã tỉnh/thành không hợp lệ.",
            422,
            {"field": "region_code"},
        ) from exc

    if record is None:
        _log_outcome(canonical, ContributionStatus.DECLINED, started)
        return ContributeResponse(status=ContributionStatus.DECLINED, message=DECLINED_MESSAGE)

    try:
        await store.save_contribution(record)
    except DuplicateContributionError as exc:
        raise AppError(
            "already_contributed",
            "Báo cáo này đã được đóng góp trước đó",
            409,
        ) from exc

    _log_outcome(canonical, ContributionStatus.RECEIVED, started)
    return ContributeResponse(status=ContributionStatus.RECEIVED, message=RECEIVED_MESSAGE)
