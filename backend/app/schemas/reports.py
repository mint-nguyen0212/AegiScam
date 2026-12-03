"""Schema API báo cáo phân tích (Teammate sở hữu, kiro.md §8 và D6, D7).

`AnalysisResult` và enum do Bro định nghĩa ở analysis.py và ai_enums.py.
"""

from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.ai_enums import EvidenceKind, ReportStatus
from app.schemas.analysis import AnalysisResult
from app.schemas.errors import ErrorBody


class AnalyzeAccepted(BaseModel):
    """Phản hồi 202 của POST /api/reports/analyze."""

    model_config = ConfigDict(extra="forbid")

    report_id: str
    status: ReportStatus


class EvidenceView(BaseModel):
    """Một bằng chứng trong báo cáo. Ảnh chỉ truy cập qua signed URL (TTL 300 giây, D7)."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    kind: EvidenceKind
    order: int = Field(ge=0)
    signed_url: str | None = None
    text_preview_masked: str | None = None


class ReportResponse(BaseModel):
    """Phản hồi của GET /api/reports/{report_id}.

    Bất biến theo trạng thái:
    - processing: chưa có result, chưa có error.
    - completed: có result (cùng report_id), không có error.
    - failed: có error, không có result.
    """

    model_config = ConfigDict(extra="forbid")

    report_id: str
    status: ReportStatus
    created_at: datetime
    evidences: list[EvidenceView] = Field(default_factory=list)
    result: AnalysisResult | None = None
    error: ErrorBody | None = None

    @model_validator(mode="after")
    def _status_matches_payload(self) -> Self:
        if self.status == ReportStatus.PROCESSING:
            if self.result is not None or self.error is not None:
                raise ValueError("processing không được có result hoặc error")
        elif self.status == ReportStatus.COMPLETED:
            if self.result is None or self.error is not None:
                raise ValueError("completed cần result và không có error")
            if self.result.report_id != self.report_id:
                raise ValueError("result.report_id phải trùng report_id")
        elif self.status == ReportStatus.FAILED:
            if self.error is None or self.result is not None:
                raise ValueError("failed cần error và không có result")
        return self
