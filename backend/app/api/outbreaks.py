"""Route Ổ dịch. Khung T-03: route trả 501 cho đến khi T-10 và T-13 cài đặt."""

from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.core.errors import error_responses, not_implemented
from app.schemas.ai_enums import AudienceGroup, ScenarioFamily
from app.schemas.common import Page, Period
from app.schemas.outbreaks import (
    CampaignDetail,
    MapResponse,
    OutbreakListItem,
    RegionCampaigns,
    RegionStats,
)

router = APIRouter(tags=["outbreaks"])

PeriodQuery = Annotated[Period, Query()]
ScenarioQuery = Annotated[ScenarioFamily | None, Query()]
GroupQuery = Annotated[AudienceGroup | None, Query()]
PageQuery = Annotated[int, Query(ge=1)]
PageSizeQuery = Annotated[int, Query(ge=1, le=100)]
CodePath = Annotated[str, Path()]


@router.get(
    "/api/outbreaks",
    response_model=Page[OutbreakListItem],
    responses=error_responses(404, 422, 501),
)
async def list_outbreaks(
    period: PeriodQuery = "30d",
    scenario: ScenarioQuery = None,
    group: GroupQuery = None,
    page: PageQuery = 1,
    page_size: PageSizeQuery = 20,
) -> Page[OutbreakListItem]:
    raise not_implemented()


@router.get(
    "/api/outbreaks/map",
    response_model=MapResponse,
    responses=error_responses(404, 422, 501),
)
async def outbreak_map(
    period: PeriodQuery = "30d",
    scenario: ScenarioQuery = None,
    group: GroupQuery = None,
) -> MapResponse:
    raise not_implemented()


@router.get(
    "/api/outbreaks/campaigns/{campaign_id}",
    response_model=CampaignDetail,
    responses=error_responses(404, 422, 501),
)
async def campaign_detail(campaign_id: CodePath) -> CampaignDetail:
    raise not_implemented()


@router.get(
    "/api/outbreaks/regions/{code}",
    response_model=RegionStats,
    responses=error_responses(404, 422, 501),
)
async def region_stats(code: CodePath, period: PeriodQuery = "30d") -> RegionStats:
    raise not_implemented()


@router.get(
    "/api/outbreaks/regions/{code}/campaigns",
    response_model=RegionCampaigns,
    responses=error_responses(404, 422, 501),
)
async def region_campaigns(
    code: CodePath,
    period: PeriodQuery = "30d",
    page: PageQuery = 1,
    page_size: PageSizeQuery = 20,
) -> RegionCampaigns:
    raise not_implemented()
