"""Xuất OpenAPI của nền tảng ra docs/contracts/openapi.json.

Chạy từ thư mục gốc repo:
    python backend/scripts/export_openapi.py

Hiện tại dựng app khung (T-02): chỉ khai báo route và schema, mọi route trả 501 `not_implemented`.
Không trả dữ liệu giả. T-03 thay bằng app thật (`app.main`) và sửa `build_app()`.
"""

import json
import sys
from pathlib import Path
from typing import Annotated

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_PATH = REPO_ROOT / "docs" / "contracts" / "openapi.json"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import (  # noqa: E402
    APIRouter,
    FastAPI,
    File,
    Form,
    Path,
    Query,
    UploadFile,
)
from fastapi.responses import JSONResponse  # noqa: E402

from app.schemas.ai_enums import AudienceGroup, ScenarioFamily  # noqa: E402
from app.schemas.blocklist import BlocklistLookupResponse, BlocklistLookupType  # noqa: E402
from app.schemas.common import Page, Period  # noqa: E402
from app.schemas.errors import ErrorBody, ErrorResponse  # noqa: E402
from app.schemas.knowledge import KnowledgeTopic, KnowledgeTopicSummary  # noqa: E402
from app.schemas.outbreaks import (  # noqa: E402
    CampaignDetail,
    MapResponse,
    OutbreakListItem,
    RegionCampaigns,
    RegionStats,
)
from app.schemas.reports import AnalyzeAccepted, ReportResponse  # noqa: E402

ERROR_RESPONSES = {
    404: {"model": ErrorResponse},
    422: {"model": ErrorResponse},
    501: {"model": ErrorResponse},
}

PeriodQuery = Annotated[Period, Query()]
ScenarioQuery = Annotated[ScenarioFamily | None, Query()]
GroupQuery = Annotated[AudienceGroup | None, Query()]
PageQuery = Annotated[int, Query(ge=1)]
PageSizeQuery = Annotated[int, Query(ge=1, le=100)]
CodePath = Annotated[str, Path()]


def _not_implemented() -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code="not_implemented", message="Chức năng chưa được cài"))
    return JSONResponse(status_code=501, content=body.model_dump(mode="json"))


router = APIRouter()


@router.post(
    "/api/reports/analyze",
    status_code=202,
    response_model=AnalyzeAccepted,
    responses={**ERROR_RESPONSES, 413: {"model": ErrorResponse}, 415: {"model": ErrorResponse}},
    tags=["reports"],
)
async def analyze(
    text: Annotated[str | None, Form(max_length=5000)] = None,
    images: Annotated[list[UploadFile] | None, File()] = None,
) -> JSONResponse:
    return _not_implemented()


@router.get(
    "/api/reports/{report_id}",
    response_model=ReportResponse,
    responses=ERROR_RESPONSES,
    tags=["reports"],
)
async def get_report(report_id: CodePath) -> JSONResponse:
    return _not_implemented()


@router.get(
    "/api/blocklist/lookup",
    response_model=BlocklistLookupResponse,
    responses={**ERROR_RESPONSES, 429: {"model": ErrorResponse}},
    tags=["blocklist"],
)
async def blocklist_lookup(
    type: Annotated[BlocklistLookupType, Query()],
    value: Annotated[str, Query(min_length=1, max_length=500)],
) -> JSONResponse:
    return _not_implemented()


@router.get(
    "/api/outbreaks",
    response_model=Page[OutbreakListItem],
    responses=ERROR_RESPONSES,
    tags=["outbreaks"],
)
async def list_outbreaks(
    period: PeriodQuery = "30d",
    scenario: ScenarioQuery = None,
    group: GroupQuery = None,
    page: PageQuery = 1,
    page_size: PageSizeQuery = 20,
) -> JSONResponse:
    return _not_implemented()


@router.get(
    "/api/outbreaks/map",
    response_model=MapResponse,
    responses=ERROR_RESPONSES,
    tags=["outbreaks"],
)
async def outbreak_map(
    period: PeriodQuery = "30d",
    scenario: ScenarioQuery = None,
    group: GroupQuery = None,
) -> JSONResponse:
    return _not_implemented()


@router.get(
    "/api/outbreaks/campaigns/{campaign_id}",
    response_model=CampaignDetail,
    responses=ERROR_RESPONSES,
    tags=["outbreaks"],
)
async def campaign_detail(campaign_id: CodePath) -> JSONResponse:
    return _not_implemented()


@router.get(
    "/api/outbreaks/regions/{code}",
    response_model=RegionStats,
    responses=ERROR_RESPONSES,
    tags=["outbreaks"],
)
async def region_stats(code: CodePath, period: PeriodQuery = "30d") -> JSONResponse:
    return _not_implemented()


@router.get(
    "/api/outbreaks/regions/{code}/campaigns",
    response_model=RegionCampaigns,
    responses=ERROR_RESPONSES,
    tags=["outbreaks"],
)
async def region_campaigns(
    code: CodePath,
    period: PeriodQuery = "30d",
    page: PageQuery = 1,
    page_size: PageSizeQuery = 20,
) -> JSONResponse:
    return _not_implemented()


@router.get(
    "/api/knowledge/topics",
    response_model=list[KnowledgeTopicSummary],
    responses=ERROR_RESPONSES,
    tags=["knowledge"],
)
async def list_topics() -> JSONResponse:
    return _not_implemented()


@router.get(
    "/api/knowledge/topics/{slug}",
    response_model=KnowledgeTopic,
    responses=ERROR_RESPONSES,
    tags=["knowledge"],
)
async def get_topic(slug: CodePath) -> JSONResponse:
    return _not_implemented()


@router.get("/health", responses={501: {"model": ErrorResponse}}, tags=["platform"])
async def health() -> JSONResponse:
    return _not_implemented()


def build_app() -> FastAPI:
    """Dựng app khung chỉ để xuất OpenAPI."""
    app = FastAPI(title="AegiScam API", version="0.1.0")
    app.include_router(router)
    return app


def main() -> None:
    schema = build_app().openapi()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(schema, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Exported {OUTPUT_PATH.relative_to(REPO_ROOT)} with {len(schema['paths'])} paths")


if __name__ == "__main__":
    main()
