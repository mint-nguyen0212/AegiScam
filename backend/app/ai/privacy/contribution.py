"""Dựng bản ghi đóng góp từ báo cáo đã phân tích (B-11, kiro.md D2, D8, §4 mục 11 và 14).

Chỉ giữ tóm tắt đã che PII, nhãn kịch bản, thực thể `suspect` đã chuẩn hóa, mã tỉnh/thành và
nhóm đối tượng do người dùng chọn. Không có GPS, địa chỉ, tên trường, phường/xã.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Final

from app.ai.decision.config import MIN_CONFIDENCE
from app.ai.interfaces import StoredReport
from app.ai.privacy.pii import mask_for_contribution
from app.ai.privacy.reporter import hash_reporter_token
from app.schemas.ai_enums import AnalysisStatus
from app.schemas.analysis import AnalysisResult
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


_CAMPAIGN_STATUSES: Final = frozenset(
    {AnalysisStatus.KNOWN_CAMPAIGN, AnalysisStatus.KNOWN_CAMPAIGN_VARIANT}
)


def resolve_campaign_id(result: AnalysisResult) -> str | None:
    """Campaign để gắn snapshot vào đóng góp (D12), hoặc None nếu không đủ điều kiện.

    Cần đồng thời: không phải kết quả stub, `analysis_status` là known_campaign hoặc
    known_campaign_variant, `confidence >= MIN_CONFIDENCE` và có campaign khớp. Lấy campaign khớp
    đầu tiên. Việc campaign còn `approved` hay không do câu INSERT kiểm tra (repository).
    """
    if result.model_info.is_stub:
        return None
    if result.analysis_status not in _CAMPAIGN_STATUSES:
        return None
    if result.confidence < MIN_CONFIDENCE:
        return None
    if not result.matched_campaigns:
        return None
    return result.matched_campaigns[0].campaign_id


def is_countable(record: ContributionRecord) -> bool:
    """True khi bản ghi đủ điều kiện được đếm vào thống kê tổng hợp (D12).

    Khớp phần điều kiện của truy vấn đếm, trừ `status` và `is_sample` do store và nguồn dữ liệu
    quyết định. Dùng để chọn thông báo phản hồi, không dùng để quyết định hiển thị số liệu.
    """
    return (
        record.stats_consent
        and record.reporter_hash is not None
        and record.region_code is not None
        and record.campaign_id is not None
    )


def build_contribution(
    report: StoredReport,
    request: ContributeRequest,
    *,
    reporter_pepper: str | None = None,
) -> ContributionRecord | None:
    """Trả về bản ghi đóng góp, hoặc None khi người dùng từ chối (consent=false).

    Ném `ValueError` nếu báo cáo chưa có kết quả, và `InvalidRegionCodeError` nếu mã tỉnh/thành
    sai định dạng. Router phải kiểm tra trạng thái báo cáo trước khi gọi hàm này.

    Thống kê (D12): `stats_consent` của bản ghi chỉ đúng khi người dùng đồng ý đóng góp và đồng ý
    riêng cho thống kê. `reporter_hash` chỉ được tạo khi `stats_consent` đúng và có
    `reporter_token`; token thô không đi vào bản ghi. `is_sample` luôn False (hàng mẫu do seeder
    tạo).
    """
    if not request.consent:
        return None
    region_code = validate_region_code(request.region_code)
    if report.result is None:
        raise ValueError("báo cáo chưa có kết quả phân tích")

    result = report.result
    # Chỉ thực thể của kẻ lừa đảo (role=suspect) đi vào đóng góp. Giữ thứ tự, bỏ trùng.
    suspects = [e.normalized_value for e in result.entities if e.role == "suspect"]
    stats_consent = request.stats_consent
    reporter_hash = (
        hash_reporter_token(request.reporter_token, reporter_pepper)
        if stats_consent and request.reporter_token
        else None
    )
    return ContributionRecord(
        report_id=report.report_id,
        consent=True,
        region_code=region_code,
        audience_group=request.audience_group,
        masked_summary=mask_for_contribution(result.summary).text,
        scenario_family=result.scenario_family,
        suspect_entities_normalized=list(dict.fromkeys(suspects)),
        created_at=datetime.now(UTC),
        campaign_id=resolve_campaign_id(result),
        reporter_hash=reporter_hash,
        stats_consent=stats_consent,
        is_sample=False,
    )
