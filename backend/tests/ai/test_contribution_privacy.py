"""build_contribution: chỉ giữ tóm tắt đã che, không PII, không GPS, địa chỉ, trường học (B-11)."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from app.ai.interfaces import StoredReport
from app.ai.privacy.contribution import InvalidRegionCodeError, build_contribution
from app.ai.privacy.pii import mask_for_contribution
from app.schemas.ai_enums import AudienceGroup, ReportStatus, ScenarioFamily
from app.schemas.analysis import AnalysisResult
from app.schemas.contribution import ContributeRequest

EXAMPLE = (
    Path(__file__).resolve().parents[3]
    / "docs"
    / "contracts"
    / "examples"
    / "analysis_known_campaign.json"
)
ALLOWED_RECORD_FIELDS = {
    "report_id",
    "consent",
    "region_code",
    "audience_group",
    "masked_summary",
    "scenario_family",
    "suspect_entities_normalized",
    "created_at",
    "campaign_id",
    "reporter_hash",
    "stats_consent",
    "is_sample",
}


def _stored(report_id: str | None = None, **result_updates: Any) -> StoredReport:
    """Báo cáo đã completed, lấy từ ví dụ contract và ghi đè các trường cần thử."""
    rid = report_id or str(uuid.uuid4())
    data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    data["report_id"] = rid
    data.update(result_updates)
    return StoredReport(
        report_id=rid,
        status=ReportStatus.COMPLETED,
        result=AnalysisResult.model_validate(data),
        created_at=datetime(2026, 11, 28, 10, 0, tzinfo=UTC),
    )


def test_decline_creates_no_record() -> None:
    assert build_contribution(_stored(), ContributeRequest(consent=False)) is None


def test_accept_record_has_only_allowed_fields() -> None:
    report = _stored()
    record = build_contribution(
        report,
        ContributeRequest(consent=True, region_code="HN", audience_group=AudienceGroup.JOBSEEKER),
    )
    assert record is not None
    assert set(record.model_dump()) == ALLOWED_RECORD_FIELDS
    assert record.report_id == report.report_id
    assert record.consent is True
    assert record.region_code == "HN"
    assert record.audience_group == AudienceGroup.JOBSEEKER
    assert record.scenario_family == ScenarioFamily.FAKE_RECRUITMENT


def test_masked_summary_contains_no_pii() -> None:
    raw_phone = "0912 345 678"
    raw_cccd = "012345678912"
    raw_email = "tuyen.dung@example.com"
    raw_account = "123456789012"
    summary = (
        f"Liên hệ {raw_phone}, CCCD {raw_cccd}, email {raw_email}, "
        f"tài khoản {raw_account} của chị Lan."
    )
    record = build_contribution(_stored(summary=summary), ContributeRequest(consent=True))
    assert record is not None
    for raw in (raw_phone, raw_cccd, raw_email, raw_account):
        assert raw not in record.masked_summary
    # Chạy lại bộ che PII trên bản đã che: không còn đoạn nào để che.
    assert mask_for_contribution(record.masked_summary).redactions == ()


def test_suspect_entities_are_normalized_deduplicated_and_filtered() -> None:
    suspect = {
        "type": "bank_account",
        "normalized_value": "999912345678",
        "valid": True,
        "role": "suspect",
        "blocklist_status": "reported",
        "campaign_ids": [],
    }
    other = {**suspect, "type": "phone", "normalized_value": "0901234567", "role": "other"}
    report = _stored(entities=[suspect, other, suspect])
    record = build_contribution(report, ContributeRequest(consent=True))
    assert record is not None
    assert record.suspect_entities_normalized == ["999912345678"]


@pytest.mark.parametrize("code", ["HN", "01", "VN-HN"])
def test_valid_region_code_formats_are_accepted(code: str) -> None:
    record = build_contribution(_stored(), ContributeRequest(consent=True, region_code=code))
    assert record is not None
    assert record.region_code == code


@pytest.mark.parametrize("code", ["hn", "HN ", "HN;DROP", "", "X" * 11, "Hà Nội"])
def test_invalid_region_code_is_rejected(code: str) -> None:
    with pytest.raises(InvalidRegionCodeError):
        build_contribution(_stored(), ContributeRequest(consent=True, region_code=code))
