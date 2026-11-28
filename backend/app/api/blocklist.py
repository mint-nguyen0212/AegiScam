"""Route tra cứu Blocklist. Khung T-03: route trả 501 cho đến khi T-06 cài đặt."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.core.errors import error_responses, not_implemented
from app.schemas.blocklist import BlocklistLookupResponse, BlocklistLookupType

router = APIRouter(tags=["blocklist"])


@router.get(
    "/api/blocklist/lookup",
    response_model=BlocklistLookupResponse,
    responses=error_responses(404, 422, 429, 501),
)
async def blocklist_lookup(
    type: Annotated[BlocklistLookupType, Query()],
    value: Annotated[str, Query(min_length=1, max_length=500)],
) -> BlocklistLookupResponse:
    raise not_implemented()
