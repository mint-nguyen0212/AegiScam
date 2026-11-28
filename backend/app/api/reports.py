"""Route báo cáo phân tích. Khung T-03: route trả 501 cho đến khi T-05 cài đặt."""

from typing import Annotated

from fastapi import APIRouter, File, Form, Path, UploadFile

from app.core.errors import error_responses, not_implemented
from app.schemas.reports import AnalyzeAccepted, ReportResponse

router = APIRouter(tags=["reports"])

CodePath = Annotated[str, Path()]


@router.post(
    "/api/reports/analyze",
    status_code=202,
    response_model=AnalyzeAccepted,
    responses=error_responses(404, 413, 415, 422, 501),
)
async def analyze(
    text: Annotated[str | None, Form(max_length=5000)] = None,
    images: Annotated[list[UploadFile] | None, File()] = None,
) -> AnalyzeAccepted:
    raise not_implemented()


@router.get(
    "/api/reports/{report_id}",
    response_model=ReportResponse,
    responses=error_responses(404, 422, 501),
)
async def get_report(report_id: CodePath) -> ReportResponse:
    raise not_implemented()
