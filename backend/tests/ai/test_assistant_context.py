"""Ngữ cảnh trợ lý chỉ chứa dữ liệu đã che PII, và có nhãn trích dẫn ổn định (B-10)."""

import pytest

from app.ai.assistant.context import (
    MAX_ITEM_CHARS,
    build_campaign_context,
    build_report_context,
)
from app.schemas.ai_enums import AnalysisStatus, CampaignStatus
from tests.ai.assistant_support import (
    CAMPAIGN_ID,
    REPORT_ID,
    SUSPECT_ACCOUNT,
    make_campaign,
    make_match,
    make_result,
)

VICTIM_PHONE = "0901234567"


def test_victim_phone_in_result_text_is_masked_in_context() -> None:
    # Kết quả do pipeline đã che, nhưng ngữ cảnh vẫn che lại để không lộ PII nếu có sót.
    result = make_result(summary=f"Nạn nhân gọi lại số {VICTIM_PHONE} để hỏi về việc làm.")

    ctx = build_report_context(result)

    rendered = ctx.render()
    assert VICTIM_PHONE not in rendered
    assert "[PHONE]" in rendered


def test_suspect_entity_is_kept_for_blocklist_questions() -> None:
    ctx = build_report_context(make_result())

    entity_items = [i for i in ctx.items if "Thực thể đáng ngờ" in i.text]
    assert len(entity_items) == 1
    assert SUSPECT_ACCOUNT in entity_items[0].text
    assert "no_report_found" in entity_items[0].text


def test_report_items_use_sequential_refs_and_source_ids() -> None:
    ctx = build_report_context(make_result())

    refs = [i.ref for i in ctx.items]
    assert refs == [f"E{n}" for n in range(1, len(refs) + 1)]
    span = next(i for i in ctx.items if "Đoạn đáng ngờ" in i.text)
    assert span.kind == "evidence_span"
    assert span.source_id == "ev_text_01"
    summary = next(i for i in ctx.items if "Tin nhắn mời" in i.text)
    assert summary.source_id == REPORT_ID


def test_matched_campaign_becomes_campaign_item() -> None:
    result = make_result(
        analysis_status=AnalysisStatus.KNOWN_CAMPAIGN,
        matched_campaigns=[make_match()],
    )

    ctx = build_report_context(result)

    campaign_items = [i for i in ctx.items if i.kind == "campaign"]
    assert len(campaign_items) == 1
    assert campaign_items[0].ref.startswith("C")
    assert campaign_items[0].source_id == CAMPAIGN_ID
    assert "Cùng yêu cầu nạp tiền trước" in campaign_items[0].text


def test_item_text_is_capped() -> None:
    long_summary = "Tin nhắn lừa đảo. " * 200
    ctx = build_report_context(make_result(summary=long_summary))

    assert all(len(i.text) <= MAX_ITEM_CHARS for i in ctx.items)


def test_campaign_context_has_only_campaign_kind_items() -> None:
    ctx = build_campaign_context(make_campaign())

    assert ctx.scope == "campaign"
    assert ctx.scope_id == CAMPAIGN_ID
    assert ctx.items
    assert all(i.kind == "campaign" for i in ctx.items)
    assert all(i.source_id == CAMPAIGN_ID for i in ctx.items)
    assert all(i.ref.startswith("C") for i in ctx.items)


def test_campaign_context_keeps_scam_entity_value() -> None:
    ctx = build_campaign_context(make_campaign())

    assert any(SUSPECT_ACCOUNT in i.text for i in ctx.items)


def test_campaign_context_refuses_non_approved_status() -> None:
    # Chỉ campaign đã duyệt mới được đưa vào ngữ cảnh (kiro.md §4 mục 6).
    campaign = make_campaign(status=CampaignStatus.RETIRED)

    with pytest.raises(ValueError):
        build_campaign_context(campaign)


def test_render_lists_each_item_with_its_ref() -> None:
    ctx = build_report_context(make_result())

    lines = ctx.render().splitlines()
    assert len(lines) == len(ctx.items)
    assert all(line.startswith(f"[{i.ref}] ") for line, i in zip(lines, ctx.items, strict=True))
