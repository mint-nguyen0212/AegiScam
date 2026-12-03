"""Route tra cứu Blocklist (T-06, kiro.md §4 mục 9, §8).

Tra cứu theo khóa chuẩn hóa. Không gọi LLM, không mở URL, không gọi mạng ngoài, không ghi giá trị
tra cứu vào log. `no_report_found` không có nghĩa là an toàn: phản hồi luôn kèm `disclaimer`.
"""

from typing import Annotated, Final

from fastapi import APIRouter, Depends, Query

from app.core.deps import get_blocklist_repository
from app.core.errors import AppError, error_responses
from app.repositories.blocklist import BlocklistRecord, PgBlocklistRepository
from app.schemas.ai_enums import BlocklistStatus, EntityType
from app.schemas.blocklist import BlocklistLookupResponse, BlocklistLookupType
from app.services.normalizers import EntityFormatError, normalize_entity

router = APIRouter(tags=["blocklist"])

_LOOKUP_TYPE_TO_ENTITY: Final[dict[str, EntityType]] = {
    "url": EntityType.URL,
    "phone": EntityType.PHONE,
    "bank_account": EntityType.BANK_ACCOUNT,
}

_INVALID_MESSAGES: Final[dict[str, str]] = {
    "invalid_url": "URL hoặc tên miền không đúng định dạng.",
    "invalid_phone": "Số điện thoại không đúng định dạng.",
    "invalid_bank_account": "Số tài khoản không đúng định dạng.",
}

_DISCLAIMERS: Final[dict[BlocklistStatus, str]] = {
    BlocklistStatus.REPORTED: (
        "Giá trị này có trong dữ liệu báo cáo của hệ thống. Đây là kết quả từ các báo cáo "
        "đã ghi nhận, không phải kết luận chính thức."
    ),
    BlocklistStatus.PENDING_VERIFICATION: (
        "Giá trị này đang chờ xác minh. Chưa được xác nhận là lừa đảo."
    ),
    BlocklistStatus.NO_REPORT_FOUND: (
        "Chưa có báo cáo không có nghĩa là an toàn. Hệ thống chỉ kiểm tra trong dữ liệu hiện có, "
        "nên giá trị này vẫn có thể là lừa đảo."
    ),
}

_RECOMMENDATIONS: Final[dict[BlocklistStatus, list[str]]] = {
    BlocklistStatus.REPORTED: [
        "Không chuyển tiền và không cung cấp mã OTP hoặc mật khẩu cho bên này.",
        "Kiểm tra lại với tổ chức liên quan qua kênh chính thức.",
    ],
    BlocklistStatus.PENDING_VERIFICATION: [
        "Cân nhắc kỹ trước khi giao dịch hoặc cung cấp thông tin.",
        "Kiểm tra lại với tổ chức liên quan qua kênh chính thức.",
    ],
    BlocklistStatus.NO_REPORT_FOUND: [
        "Vẫn kiểm tra qua kênh chính thức trước khi giao dịch.",
        "Nếu thấy dấu hiệu lừa đảo, hãy gửi báo cáo để hệ thống xem xét.",
    ],
}


def _to_response(
    lookup_type: BlocklistLookupType,
    entity_type: EntityType,
    normalized: str,
    record: BlocklistRecord | None,
) -> BlocklistLookupResponse:
    if record is None:
        status = BlocklistStatus.NO_REPORT_FOUND
        return BlocklistLookupResponse(
            type=lookup_type,
            entity_type=entity_type,
            normalized_value=normalized,
            display_value=normalized,
            status=status,
            report_count=None,
            first_reported_at=None,
            last_reported_at=None,
            related_campaign_ids=[],
            is_sample=False,
            disclaimer=_DISCLAIMERS[status],
            recommendations=_RECOMMENDATIONS[status],
        )
    return BlocklistLookupResponse(
        type=lookup_type,
        entity_type=record.entity_type,
        normalized_value=record.normalized_value,
        display_value=record.display_value,
        status=record.status,
        report_count=record.report_count,
        first_reported_at=record.first_reported_at,
        last_reported_at=record.last_reported_at,
        related_campaign_ids=[record.campaign_id] if record.campaign_id else [],
        is_sample=record.is_sample,
        disclaimer=_DISCLAIMERS[record.status],
        recommendations=_RECOMMENDATIONS[record.status],
    )


@router.get(
    "/api/blocklist/lookup",
    response_model=BlocklistLookupResponse,
    responses=error_responses(404, 422, 429, 503),
)
async def blocklist_lookup(
    type: Annotated[BlocklistLookupType, Query()],
    value: Annotated[str, Query(min_length=1, max_length=500)],
    repository: Annotated[PgBlocklistRepository, Depends(get_blocklist_repository)],
) -> BlocklistLookupResponse:
    entity_type = _LOOKUP_TYPE_TO_ENTITY[type]
    try:
        entity_type, normalized = normalize_entity(entity_type, value)
    except EntityFormatError as exc:
        raise AppError(exc.code, _INVALID_MESSAGES[exc.code], 422) from exc
    record = await repository.get(entity_type, normalized)
    return _to_response(type, entity_type, normalized, record)
