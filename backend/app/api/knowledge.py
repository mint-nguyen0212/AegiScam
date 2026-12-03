"""Route Kiến thức (T-13G, P1). Nội dung đọc từ `data/sample/knowledge/`, không cần DB.

Mọi bài hiện là dữ liệu mẫu (`is_sample=true`, kiro.md D9). Slug lạ trả 404 `not_found`.
"""

from typing import Annotated, Final

from fastapi import APIRouter, Path

from app.core.errors import AppError, error_responses
from app.schemas.knowledge import SLUG_PATTERN, KnowledgeTopic, KnowledgeTopicSummary
from app.services import knowledge as knowledge_service
from app.services.knowledge import KnowledgeContentError

router = APIRouter(tags=["knowledge"])

SlugPath = Annotated[str, Path(pattern=SLUG_PATTERN, max_length=100)]

_NOT_FOUND_MESSAGE: Final = "Không tìm thấy chủ đề kiến thức."


def _unavailable() -> AppError:
    return AppError("service_not_configured", "Nội dung kiến thức hiện chưa sẵn sàng.", 503)


@router.get(
    "/api/knowledge/topics",
    response_model=list[KnowledgeTopicSummary],
    responses=error_responses(404, 422, 503),
)
async def list_topics() -> list[KnowledgeTopicSummary]:
    try:
        return knowledge_service.list_topic_summaries()
    except (KnowledgeContentError, OSError) as exc:
        raise _unavailable() from exc


@router.get(
    "/api/knowledge/topics/{slug}",
    response_model=KnowledgeTopic,
    responses=error_responses(404, 422, 503),
)
async def get_topic(slug: SlugPath) -> KnowledgeTopic:
    try:
        topic = knowledge_service.get_topic(slug)
    except (KnowledgeContentError, OSError) as exc:
        raise _unavailable() from exc
    if topic is None:
        raise AppError("not_found", _NOT_FOUND_MESSAGE, 404)
    return topic
