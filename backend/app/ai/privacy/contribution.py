"""Dựng bản ghi đóng góp từ báo cáo đã phân tích (B-11, kiro.md D2, D8, §4 mục 11 và 14).

Chỉ giữ tóm tắt đã che PII, nhãn kịch bản, thực thể `suspect` đã chuẩn hóa, mã tỉnh/thành và
nhóm đối tượng do người dùng chọn. Không có GPS, địa chỉ, tên trường, phường/xã.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Final

from app.ai.interfaces import StoredReport
from app.ai.privacy.pii import mask_for_contribution
from app.schemas.contribution import ContributeRequest, ContributionRecord

# Chỉ kiểm tra độ dài và ký tự. Danh sách mã hợp lệ (data/sample/geo/regions.json, T-13) chưa có.
_REGION_CODE_RE: Final = re.compile(r"[A-Z0-9][A-Z0-9-]{0,9}")


class InvalidRegionCodeError(ValueError):
    """Mã tỉnh/thành sai định dạng: quá 10 ký tự, hoặc có ký tự ngoài A-Z, 0-9 và dấu gạch."""


class DuplicateContributionError(Exception):
    """Store ném lỗi này khi báo cáo đã có đóng góp (unique theo report_id).

    Router đổi lỗi này thành 409 already_contributed.
    """

    def __init__(self, report_id: str) -> None:
        super().__init__("báo cáo đã có đóng góp")
        self.report_id = report_id


def validate_region_code(code: str | None) -> str | None:
    """Trả về mã đã kiểm tra, hoặc None nếu không có. Sai định dạng thì ném lỗi."""
    if code is None:
        return None
    if not _REGION_CODE_RE.fullmatch(code):
        raise InvalidRegionCodeError("mã tỉnh/thành sai định dạng")
    return code


def build_contribution(
    report: StoredReport, request: ContributeRequest
) -> ContributionRecord | None:
    """Trả về bản ghi đóng góp, hoặc None khi người dùng từ chối (consent=false).

    Ném `ValueError` nếu báo cáo chưa có kết quả, và `InvalidRegionCodeError` nếu mã tỉnh/thành
    sai định dạng. Router phải kiểm tra trạng thái báo cáo trước khi gọi hàm này.
    """
    if not request.consent:
        return None
    region_code = validate_region_code(request.region_code)
    if report.result is None:
        raise ValueError("báo cáo chưa có kết quả phân tích")

    result = report.result
    # Chỉ thực thể của kẻ lừa đảo (role=suspect) đi vào đóng góp. Giữ thứ tự, bỏ trùng.
    suspects = [e.normalized_value for e in result.entities if e.role == "suspect"]
    return ContributionRecord(
        report_id=report.report_id,
        consent=True,
        region_code=region_code,
        audience_group=request.audience_group,
        masked_summary=mask_for_contribution(result.summary).text,
        scenario_family=result.scenario_family,
        suspect_entities_normalized=list(dict.fromkeys(suspects)),
        created_at=datetime.now(UTC),
    )
