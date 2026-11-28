"""Route Kiến thức. Khung T-03: route trả 501 cho đến khi T-13 cài đặt (P1)."""

from typing import Annotated

from fastapi import APIRouter, Path

from app.core.errors import error_responses, not_implemented
from app.schemas.knowledge import KnowledgeTopic, KnowledgeTopicSummary

router = APIRouter(tags=["knowledge"])

CodePath = Annotated[str, Path()]


@router.get(
    "/api/knowledge/topics",
    response_model=list[KnowledgeTopicSummary],
    responses=error_responses(404, 422, 501),
)
async def list_topics() -> list[KnowledgeTopicSummary]:
    raise not_implemented()


@router.get(
    "/api/knowledge/topics/{slug}",
    response_model=KnowledgeTopic,
    responses=error_responses(404, 422, 501),
)
async def get_topic(slug: CodePath) -> KnowledgeTopic:
    raise not_implemented()
