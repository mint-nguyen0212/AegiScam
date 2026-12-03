"""API đóng góp dữ liệu có consent: POST /api/reports/{report_id}/contribute (B-11, Bro).

Quy tắc:
- Từ chối (consent=false) trả status=declined và không ghi gì. Phân tích cá nhân không đổi.
- Đồng ý ghi một bản ghi `received`. Bản ghi không công khai và không tạo campaign. Router không
  gọi campaign, blocklist hay pipeline. Chỉ khi người dùng bật riêng `stats_consent` và bản ghi gắn
  được campaign đã duyệt (D12) thì mới được đếm vào thống kê tổng hợp chỉ-đọc, k >= 5.
- Token người báo cáo chỉ được băm (SHA-256 + pepper). Token thô không được ghi log hay lưu.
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
    is_countable,
)
from app.ai.privacy.pii import safe_log_fields
from app.core.config import Settings
from app.core.deps import get_contribution_store, get_report_reader, get_settings
from app.core.errors import AppError, error_responses
from app.schemas.ai_enums import ContributionStatus, ReportStatus
from app.schemas.contribution import ContributeRequest, ContributeResponse

router = APIRouter(tags=["contribution"])
logger = logging.getLogger("app.contribution")

RECEIVED_MESSAGE = (
    "Đã tiếp nhận đóng góp. Dữ liệu chưa được xác minh và không được dùng cho thống kê công khai."
)
RECEIVED_STATS_MESSAGE = (
    "Đã tiếp nhận đóng góp. Đóng góp này có thể được tính vào thống kê tổng hợp công khai theo "
    "chiến dịch và tỉnh/thành, chỉ hiển thị khi có ít nhất 5 người báo cáo khác nhau. "
    "Dữ liệu chưa được xác minh."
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
    settings: Annotated[Settings, Depends(get_settings)],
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
        pepper = (
            settings.REPORTER_HASH_PEPPER.get_secret_value()
            if settings.REPORTER_HASH_PEPPER is not None
            else None
        )
        record = build_contribution(report, body, reporter_pepper=pepper)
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
    message = RECEIVED_STATS_MESSAGE if is_countable(record) else RECEIVED_MESSAGE
    return ContributeResponse(status=ContributionStatus.RECEIVED, message=message)
