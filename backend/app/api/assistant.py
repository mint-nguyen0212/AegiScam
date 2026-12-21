"""API trợ lý hỏi đáp có grounding: POST /api/assistant/chat (B-10, Bro).

Quy tắc:
- Đúng một phạm vi: `report_id` (báo cáo đã xử lý xong) hoặc `campaign_id` (campaign đã duyệt).
  Schema `ChatRequest` kiểm việc này và trả 422 khi sai.
- Báo cáo không tồn tại hoặc UUID sai trả 404 `report_not_found`. Báo cáo chưa `completed` trả 409
  `report_not_ready`. Campaign không tồn tại hoặc chưa `approved` trả 404 `not_found`.
- Không ghi nội dung tin nhắn, câu trả lời hay session_id vào log. Chỉ ghi phạm vi, kết quả
  có căn cứ hay không, số trích dẫn và thời lượng.
- Hạn mức gọi mô hình (`BEDROCK_DAILY_CALL_LIMIT`) áp dụng như với phân tích, khi `AI_MODE=real`.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.ai.assistant.context import (
    ChatContext,
    build_campaign_context,
    build_report_context,
)
from app.ai.assistant.service import AssistantService
from app.ai.interfaces import CampaignRepository, ChatStore, LLMProvider, ReportReader
from app.ai.privacy.pii import safe_log_fields
from app.ai.providers.errors import ProviderConfigError, ProviderError
from app.ai.retrieval.service import Retriever
from app.core.config import Settings
from app.core.deps import (
    get_budget_gate,
    get_campaign_repository,
    get_chat_provider,
    get_chat_store,
    get_report_reader,
    get_retriever,
    get_settings,
)
from app.core.errors import AppError, error_responses
from app.repositories.chat import ChatSessionScopeError
from app.schemas.ai_enums import CampaignStatus, ReportStatus
from app.schemas.assistant import ChatRequest, ChatResponse
from app.services.analysis_runner import AllowCall

router = APIRouter(tags=["assistant"])
logger = logging.getLogger("app.assistant")

SESSION_ID_MAX_LENGTH = 64
_REPORT_NOT_FOUND_MESSAGE = "Không tìm thấy báo cáo"


def _report_not_found() -> AppError:
    return AppError("report_not_found", _REPORT_NOT_FOUND_MESSAGE, 404)


def _canonical_report_id(raw: str) -> str:
    """UUID sai định dạng trả cùng 404 với báo cáo không tồn tại (D7)."""
    try:
        return str(uuid.UUID(raw))
    except (ValueError, TypeError, AttributeError):
        raise _report_not_found() from None


async def _report_context(report_id: str, reader: ReportReader) -> ChatContext:
    canonical = _canonical_report_id(report_id)
    stored = await reader.get_report(canonical)
    if stored is None:
        raise _report_not_found()
    if stored.status != ReportStatus.COMPLETED or stored.result is None:
        raise AppError(
            "report_not_ready",
            "Báo cáo chưa xử lý xong nên chưa thể hỏi đáp.",
            409,
        )
    return build_report_context(stored.result)


async def _campaign_context(campaign_id: str, campaigns: CampaignRepository) -> ChatContext:
    found = await campaigns.get_campaigns([campaign_id])
    match = next(
        (c for c in found if c.campaign_id == campaign_id and c.status == CampaignStatus.APPROVED),
        None,
    )
    if match is None:
        raise AppError("not_found", "Không tìm thấy chiến dịch đã duyệt.", 404)
    return build_campaign_context(match)


def _check_session_id(session_id: str | None) -> str | None:
    if session_id is None:
        return None
    if not 1 <= len(session_id) <= SESSION_ID_MAX_LENGTH:
        raise AppError(
            "validation_error",
            "Dữ liệu gửi lên không hợp lệ.",
            422,
            {"fields": [{"loc": ["body", "session_id"], "type": "string_length"}]},
        )
    return session_id


def _log_outcome(context: ChatContext, response: ChatResponse, started: float) -> None:
    # Không ghi tin nhắn, câu trả lời hay session_id. Chỉ ghi các trường an toàn.
    fields = safe_log_fields(
        report_id=context.scope_id if context.scope == "report" else None,
        status="grounded" if response.is_grounded else "not_grounded",
        duration_ms=(time.perf_counter() - started) * 1000,
    )
    logger.info(
        "assistant_outcome scope=%s citations=%d %s",
        context.scope,
        len(response.citations),
        fields,
    )


@router.post(
    "/api/assistant/chat",
    response_model=ChatResponse,
    responses=error_responses(404, 409, 422, 500, 503),
)
async def chat(
    body: ChatRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    reader: Annotated[ReportReader, Depends(get_report_reader)],
    campaigns: Annotated[CampaignRepository, Depends(get_campaign_repository)],
    store: Annotated[ChatStore, Depends(get_chat_store)],
    provider: Annotated[LLMProvider, Depends(get_chat_provider)],
    budget: Annotated[AllowCall, Depends(get_budget_gate)],
    retriever: Annotated[Retriever | None, Depends(get_retriever)],
) -> ChatResponse:
    started = time.perf_counter()
    session_id = _check_session_id(body.session_id)

    if body.report_id is not None:
        context = await _report_context(body.report_id, reader)
    elif body.campaign_id is not None:
        context = await _campaign_context(body.campaign_id, campaigns)
    else:  # pragma: no cover - ChatRequest đã từ chối trường hợp này
        raise AppError("validation_error", "Dữ liệu gửi lên không hợp lệ.", 422)

    if settings.AI_MODE == "real" and not await budget():
        raise AppError(
            "provider_unavailable",
            "Trợ lý tạm không khả dụng vì đã đạt hạn mức gọi mô hình trong ngày. Thử lại sau.",
            503,
        )

    if retriever is not None:
        context = await retriever.augment(context, body.message, campaigns)
    service = AssistantService(provider=provider, chat_store=store)
    try:
        response = await service.answer(
            context=context,
            session_id=session_id,
            message=body.message,
        )
    except ChatSessionScopeError as exc:
        raise AppError(
            "session_scope_mismatch",
            "Phiên trò chuyện này thuộc báo cáo hoặc chiến dịch khác.",
            409,
        ) from exc
    except ProviderConfigError as exc:
        raise AppError(
            "service_not_configured",
            "Trợ lý hỏi đáp chưa được cấu hình trên máy chủ.",
            503,
        ) from exc
    except ProviderError as exc:
        raise AppError(
            "provider_unavailable",
            "Trợ lý tạm thời không trả lời được. Thử lại sau.",
            503,
        ) from exc

    _log_outcome(context, response, started)
    return response
