"""Route Ổ dịch (T-10 cài danh sách và chi tiết; bản đồ và khu vực là P1, T-13, vẫn trả 501).

Chỉ campaign `approved` được công khai (kiro.md §4 mục 6). Campaign không công khai trả 404
`not_found`. Số đếm dưới 5 người báo cáo bị ẩn (kiro.md §4 mục 10).
"""

from typing import Annotated, Final

from fastapi import APIRouter, Depends, Path, Query

from app.core.deps import get_campaign_repository
from app.core.errors import AppError, error_responses, not_implemented
from app.repositories.campaigns import PgCampaignRepository
from app.schemas.ai_enums import AudienceGroup, ScenarioFamily
from app.schemas.common import Page, Period
from app.schemas.outbreaks import (
    CampaignDetail,
    MapResponse,
    OutbreakListItem,
    RegionCampaigns,
    RegionStats,
)
from app.services.outbreaks import to_campaign_detail, to_list_item

router = APIRouter(tags=["outbreaks"])

PeriodQuery = Annotated[Period, Query()]
ScenarioQuery = Annotated[ScenarioFamily | None, Query()]
GroupQuery = Annotated[AudienceGroup | None, Query()]
PageQuery = Annotated[int, Query(ge=1)]
PageSizeQuery = Annotated[int, Query(ge=1, le=100)]
CodePath = Annotated[str, Path()]
CampaignIdPath = Annotated[str, Path(min_length=1, max_length=100)]
CampaignIdQuery = Annotated[str, Query(min_length=1, max_length=100)]
RepositoryDep = Annotated[PgCampaignRepository, Depends(get_campaign_repository)]

_DEFAULT_PERIOD: Final = "30d"
_NOT_FOUND_MESSAGE: Final = "Không tìm thấy chiến dịch."


@router.get(
    "/api/outbreaks",
    response_model=Page[OutbreakListItem],
    responses=error_responses(404, 422, 503),
)
async def list_outbreaks(
    repository: RepositoryDep,
    period: PeriodQuery = _DEFAULT_PERIOD,
    scenario: ScenarioQuery = None,
    group: GroupQuery = None,
    page: PageQuery = 1,
    page_size: PageSizeQuery = 20,
) -> Page[OutbreakListItem]:
    result = await repository.list_public(
        period=period,
        scenario=scenario,
        group=group,
        page=page,
        page_size=page_size,
    )
    return Page[OutbreakListItem](
        items=[to_list_item(campaign) for campaign in result.items],
        total=result.total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/api/outbreaks/map",
    response_model=MapResponse,
    responses=error_responses(404, 422, 501),
)
async def outbreak_map(
    campaign_id: CampaignIdQuery,
    period: PeriodQuery = _DEFAULT_PERIOD,
) -> MapResponse:
    raise not_implemented()


@router.get(
    "/api/outbreaks/campaigns/{campaign_id}",
    response_model=CampaignDetail,
    responses=error_responses(404, 422, 503),
)
async def campaign_detail(campaign_id: CampaignIdPath, repository: RepositoryDep) -> CampaignDetail:
    record = await repository.get_public_detail(campaign_id, entity_limit=10)
    if record is None:
        raise AppError("not_found", _NOT_FOUND_MESSAGE, 404)
    return to_campaign_detail(record)


@router.get(
    "/api/outbreaks/regions/{code}",
    response_model=RegionStats,
    responses=error_responses(404, 422, 501),
)
async def region_stats(
    code: CodePath,
    campaign_id: CampaignIdQuery,
    period: PeriodQuery = _DEFAULT_PERIOD,
) -> RegionStats:
    raise not_implemented()


@router.get(
    "/api/outbreaks/regions/{code}/campaigns",
    response_model=RegionCampaigns,
    responses=error_responses(404, 422, 501),
)
async def region_campaigns(
    code: CodePath,
    period: PeriodQuery = _DEFAULT_PERIOD,
    page: PageQuery = 1,
    page_size: PageSizeQuery = 20,
) -> RegionCampaigns:
    raise not_implemented()
