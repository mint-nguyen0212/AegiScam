"""Kiểm tra contract nền tảng của Teammate: schema, ví dụ JSON, mã lỗi, OpenAPI.

Chỉ kiểm tra file có tiền tố report_, blocklist_, outbreak_, knowledge_, error_.
File AI của Bro (analysis_, assistant_, contribute_) cùng thư mục thuộc test của Bro.
"""

import json
from pathlib import Path
from typing import get_args

import pytest
from pydantic import TypeAdapter, ValidationError

from app.schemas.ai_enums import BlocklistStatus, EntityType
from app.schemas.analysis import AnalysisResult
from app.schemas.blocklist import BlocklistLookupResponse
from app.schemas.common import Page, Period
from app.schemas.contribution import Period as BroPeriod
from app.schemas.errors import ERROR_CODES, ERROR_HTTP_STATUS, ErrorBody, ErrorResponse
from app.schemas.knowledge import KnowledgeTopic, KnowledgeTopicSummary
from app.schemas.outbreaks import (
    CampaignDetail,
    MapResponse,
    OutbreakListItem,
    RegionCampaigns,
    RegionStats,
)
from app.schemas.reports import AnalyzeAccepted, ReportResponse

EXAMPLES_DIR = Path(__file__).resolve().parents[3] / "docs" / "contracts" / "examples"
PLATFORM_PREFIXES = ("report_", "blocklist_", "outbreak_", "knowledge_", "error_")
DISCLAIMER_PHRASE = "chưa có báo cáo không có nghĩa là an toàn"

EXPECTED_ERROR_FILES = {f"error_{code}.json": ErrorResponse for code in ERROR_CODES}

EXPECTED_EXAMPLES: dict[str, object] = {
    "report_accepted.json": AnalyzeAccepted,
    "report_processing.json": ReportResponse,
    "report_completed_known_campaign.json": ReportResponse,
    "report_failed_timeout.json": ReportResponse,
    "blocklist_reported.json": BlocklistLookupResponse,
    "blocklist_pending_verification.json": BlocklistLookupResponse,
    "blocklist_no_report_found.json": BlocklistLookupResponse,
    "outbreak_list.json": Page[OutbreakListItem],
    "outbreak_campaign_detail.json": CampaignDetail,
    "outbreak_map.json": MapResponse,
    "outbreak_region_stats.json": RegionStats,
    "outbreak_region_stats_hidden.json": RegionStats,
    "outbreak_region_campaigns.json": RegionCampaigns,
    "knowledge_topics.json": TypeAdapter(list[KnowledgeTopicSummary]),
    "knowledge_topic.json": KnowledgeTopic,
    **EXPECTED_ERROR_FILES,
}


def _load(name: str) -> dict:
    return json.loads((EXAMPLES_DIR / name).read_text(encoding="utf-8"))


def _validate(model: object, payload: object) -> None:
    if isinstance(model, TypeAdapter):
        model.validate_python(payload)
    else:
        model.model_validate(payload)  # type: ignore[attr-defined]


# --- Tập file ví dụ ---


def test_platform_example_files_match_expected() -> None:
    present = sorted(
        p.name for p in EXAMPLES_DIR.glob("*.json") if p.name.startswith(PLATFORM_PREFIXES)
    )
    assert present == sorted(EXPECTED_EXAMPLES)


@pytest.mark.parametrize("name", list(EXPECTED_EXAMPLES))
def test_example_validates(name: str) -> None:
    _validate(EXPECTED_EXAMPLES[name], _load(name))


# --- Mã lỗi và định dạng D11 ---


def test_error_examples_cover_every_code_once() -> None:
    codes = [_load(name)["error"]["code"] for name in EXPECTED_ERROR_FILES]
    assert sorted(codes) == sorted(ERROR_CODES)


def test_error_codes_are_snake_case() -> None:
    for code in ERROR_CODES:
        assert code == code.lower() and " " not in code and "-" not in code


def test_error_http_status_table_covers_every_code() -> None:
    assert set(ERROR_HTTP_STATUS) == set(ERROR_CODES)


def test_error_response_serializes_to_d11_format() -> None:
    body = ErrorResponse(error=ErrorBody(code="report_not_found", message="Không tìm thấy báo cáo"))
    dumped = body.model_dump(mode="json")
    assert set(dumped) == {"error"}
    assert set(dumped["error"]) == {"code", "message", "details"}
    assert dumped["error"]["details"] is None


def test_error_response_rejects_extra_fields() -> None:
    with pytest.raises(ValidationError):
        ErrorBody(code="not_found", message="x", extra="y")  # type: ignore[call-arg]


def test_error_code_must_be_known() -> None:
    with pytest.raises(ValidationError):
        ErrorBody(code="made_up_code", message="x")


# --- Period dùng chung với Bro ---


def test_period_matches_bro_aggregate_key() -> None:
    assert get_args(Period) == get_args(BroPeriod) == ("7d", "30d", "90d", "all")


# --- Report: bất biến trạng thái ---


def test_report_completed_requires_result_and_no_error() -> None:
    payload = _load("report_completed_known_campaign.json")
    payload["result"] = None
    with pytest.raises(ValidationError):
        ReportResponse.model_validate(payload)


def test_report_failed_requires_error_and_no_result() -> None:
    payload = _load("report_failed_timeout.json")
    payload["error"] = None
    with pytest.raises(ValidationError):
        ReportResponse.model_validate(payload)


def test_report_processing_must_not_carry_result() -> None:
    payload = _load("report_processing.json")
    payload["result"] = _load("report_completed_known_campaign.json")["result"]
    with pytest.raises(ValidationError):
        ReportResponse.model_validate(payload)


def test_report_result_must_belong_to_same_report() -> None:
    payload = _load("report_completed_known_campaign.json")
    payload["report_id"] = "00000000-0000-4000-8000-000000000000"
    with pytest.raises(ValidationError):
        ReportResponse.model_validate(payload)


def test_report_completed_example_reuses_bro_analysis_example() -> None:
    result = AnalysisResult.model_validate(_load("analysis_known_campaign.json"))
    report = ReportResponse.model_validate(_load("report_completed_known_campaign.json"))
    assert report.result == result


def test_report_examples_use_stub_labelled_results() -> None:
    report = ReportResponse.model_validate(_load("report_completed_known_campaign.json"))
    assert report.result is not None
    assert report.result.model_info.is_stub is True


def test_report_extra_fields_rejected() -> None:
    payload = _load("report_processing.json")
    payload["unexpected"] = 1
    with pytest.raises(ValidationError):
        ReportResponse.model_validate(payload)


# --- Blocklist: ba trạng thái và disclaimer ---


def test_blocklist_examples_cover_all_three_statuses() -> None:
    statuses = {
        BlocklistLookupResponse.model_validate(_load(name)).status
        for name in (
            "blocklist_reported.json",
            "blocklist_pending_verification.json",
            "blocklist_no_report_found.json",
        )
    }
    assert statuses == set(BlocklistStatus)


def test_no_report_found_requires_disclaimer_phrase() -> None:
    payload = _load("blocklist_no_report_found.json")
    payload["disclaimer"] = "Không có dữ liệu."
    with pytest.raises(ValidationError):
        BlocklistLookupResponse.model_validate(payload)


def test_blocklist_type_must_match_entity_type() -> None:
    payload = _load("blocklist_reported.json")
    assert payload["type"] == "url"
    payload["entity_type"] = EntityType.PHONE.value
    with pytest.raises(ValidationError):
        BlocklistLookupResponse.model_validate(payload)


def test_blocklist_examples_are_marked_sample() -> None:
    for name in ("blocklist_reported.json", "blocklist_pending_verification.json"):
        assert _load(name)["is_sample"] is True
    assert DISCLAIMER_PHRASE in _load("blocklist_no_report_found.json")["disclaimer"].lower()


# --- Ổ dịch: chỉ approved, ẩn số liệu khi k < 5 ---


def test_outbreak_status_only_approved_is_public() -> None:
    payload = _load("outbreak_list.json")["items"][0]
    payload["status"] = "draft"
    with pytest.raises(ValidationError):
        OutbreakListItem.model_validate(payload)


def test_count_hidden_requires_null_count() -> None:
    payload = _load("outbreak_list.json")["items"][1]
    assert payload["count_hidden"] is True
    payload["report_count"] = 5
    with pytest.raises(ValidationError):
        OutbreakListItem.model_validate(payload)


def test_map_region_hidden_requires_null_count() -> None:
    payload = _load("outbreak_map.json")
    hidden = next(r for r in payload["regions"] if r["count_hidden"])
    hidden["reporter_count"] = 3
    with pytest.raises(ValidationError):
        MapResponse.model_validate(payload)


def test_map_region_visible_requires_count() -> None:
    payload = _load("outbreak_map.json")
    visible = next(r for r in payload["regions"] if not r["count_hidden"])
    visible["reporter_count"] = None
    with pytest.raises(ValidationError):
        MapResponse.model_validate(payload)


@pytest.mark.parametrize("field", ["reporter_count", "report_total", "last_reported_on"])
def test_region_stats_hidden_forbids_any_number(field: str) -> None:
    payload = _load("outbreak_region_stats_hidden.json")
    assert payload["count_hidden"] is True
    payload[field] = "2026-11-27" if field == "last_reported_on" else 3
    with pytest.raises(ValidationError):
        RegionStats.model_validate(payload)


@pytest.mark.parametrize("field", ["reporter_count", "report_total", "last_reported_on"])
def test_region_stats_visible_requires_every_value(field: str) -> None:
    payload = _load("outbreak_region_stats.json")
    assert payload["count_hidden"] is False
    payload[field] = None
    with pytest.raises(ValidationError):
        RegionStats.model_validate(payload)


def test_map_and_region_examples_use_official_region_codes() -> None:
    regions = json.loads(
        (EXAMPLES_DIR.parents[2] / "data" / "sample" / "geo" / "regions.json").read_text(
            encoding="utf-8"
        )
    )["regions"]
    valid = {r["code"] for r in regions}
    codes = [r["code"] for r in _load("outbreak_map.json")["regions"]]
    codes.append(_load("outbreak_region_stats.json")["code"])
    codes.append(_load("outbreak_region_stats_hidden.json")["code"])
    assert set(codes) <= valid


def test_map_requires_campaign_and_sample_flag() -> None:
    payload = _load("outbreak_map.json")
    del payload["campaign_id"]
    with pytest.raises(ValidationError):
        MapResponse.model_validate(payload)


def test_related_entities_capped_at_ten() -> None:
    payload = _load("outbreak_campaign_detail.json")
    entity = payload["related_entities"][0]
    payload["related_entities"] = [entity] * 11
    with pytest.raises(ValidationError):
        CampaignDetail.model_validate(payload)


def test_outbreak_and_knowledge_examples_are_marked_sample() -> None:
    for name in ("outbreak_list.json", "outbreak_campaign_detail.json"):
        payload = _load(name)
        items = payload.get("items", [payload])
        assert all(item["is_sample"] is True for item in items)
    assert _load("knowledge_topic.json")["is_sample"] is True


# --- Kiến thức ---


def test_knowledge_slug_must_be_url_safe() -> None:
    payload = _load("knowledge_topic.json")
    payload["slug"] = "Ma Mạo/Xấu"
    with pytest.raises(ValidationError):
        KnowledgeTopic.model_validate(payload)


# --- Tiêu chí kiểm tra bằng export OpenAPI ---


TEAMMATE_PATHS = {
    "/api/reports/analyze",
    "/api/reports/{report_id}",
    "/api/blocklist/lookup",
    "/api/outbreaks",
    "/api/outbreaks/map",
    "/api/outbreaks/campaigns/{campaign_id}",
    "/api/outbreaks/regions/{code}",
    "/api/outbreaks/regions/{code}/campaigns",
    "/api/knowledge/topics",
    "/api/knowledge/topics/{slug}",
    "/health",
}


def test_export_openapi_contains_every_teammate_endpoint() -> None:
    from scripts.export_openapi import build_app

    paths = set(build_app().openapi()["paths"])
    assert TEAMMATE_PATHS <= paths


def test_export_openapi_schemas_include_error_response() -> None:
    from scripts.export_openapi import build_app

    schemas = build_app().openapi()["components"]["schemas"]
    assert "ErrorResponse" in schemas
    assert "ReportResponse" in schemas
    assert "BlocklistLookupResponse" in schemas
