"""Trích dẫn và `is_grounded` của trợ lý (B-10). Chỉ đọc đầu ra giả của LLM, không gọi mạng."""

from app.ai.assistant.context import ChatContext, build_report_context
from app.ai.assistant.grounding import (
    DISCLAIMER,
    NO_BASIS_MESSAGE,
    REFUSAL_MESSAGE,
    REFUSAL_TOKEN,
    ground_reply,
)
from tests.ai.assistant_support import make_result


def _ctx() -> ChatContext:
    return build_report_context(make_result())


def _ref_where(ctx: ChatContext, kind: str, needle: str) -> str:
    item = next(i for i in ctx.items if i.kind == kind and needle in i.text)
    return item.ref


def test_valid_ref_becomes_grounded_citation_with_source_id() -> None:
    ctx = _ctx()
    ref = _ref_where(ctx, "evidence_span", "Đoạn đáng ngờ")

    result = ground_reply(f"Không nên chuyển tiền [{ref}].", ctx)

    assert result.is_grounded is True
    assert len(result.citations) == 1
    citation = result.citations[0]
    assert citation.kind == "evidence_span"
    assert citation.ref == "ev_text_01"
    assert "nạp 500.000" in citation.snippet
    assert DISCLAIMER in result.reply


def test_combined_bracket_list_yields_each_valid_citation_once() -> None:
    ctx = _ctx()
    first = _ref_where(ctx, "evidence_span", "Đoạn đáng ngờ")
    second = _ref_where(ctx, "evidence_span", "Nội dung yêu cầu chuyển tiền")

    result = ground_reply(f"Có dấu hiệu rõ [{first}, {second}, {first}].", ctx)

    assert result.is_grounded is True
    assert len(result.citations) == 2
    assert result.citations[0].ref == "ev_text_01"
    assert f"[{first}, {second}]" in result.reply


def test_unknown_refs_do_not_ground_the_answer() -> None:
    result = ground_reply("Chắc chắn là lừa đảo [E99] [C42].", _ctx())

    assert result.is_grounded is False
    assert result.citations == []
    assert NO_BASIS_MESSAGE in result.reply
    assert "Chắc chắn là lừa đảo" not in result.reply


def test_answer_without_any_citation_is_not_grounded() -> None:
    result = ground_reply("Đây là một tin nhắn lừa đảo.", _ctx())

    assert result.is_grounded is False
    assert result.citations == []
    assert NO_BASIS_MESSAGE in result.reply


def test_refusal_token_returns_polite_refusal() -> None:
    result = ground_reply(REFUSAL_TOKEN, _ctx())

    assert result.is_grounded is False
    assert result.citations == []
    assert REFUSAL_MESSAGE in result.reply
    assert REFUSAL_TOKEN not in result.reply


def test_refusal_wins_over_citations_in_the_same_reply() -> None:
    ctx = _ctx()
    ref = _ref_where(ctx, "evidence_span", "Đoạn đáng ngờ")

    result = ground_reply(f"{REFUSAL_TOKEN} [{ref}]", ctx)

    assert result.is_grounded is False
    assert result.citations == []


def test_invented_phone_number_is_rejected() -> None:
    ctx = _ctx()
    ref = _ref_where(ctx, "evidence_span", "Đoạn đáng ngờ")

    result = ground_reply(f"Hãy gọi 0988777666 để xác minh [{ref}].", ctx)

    assert result.is_grounded is False
    assert result.citations == []
    assert NO_BASIS_MESSAGE in result.reply


def test_amount_that_appears_in_context_is_allowed() -> None:
    ctx = _ctx()
    ref = _ref_where(ctx, "evidence_span", "Đoạn đáng ngờ")

    result = ground_reply(f"Số tiền được yêu cầu là 500000 đ [{ref}].", ctx)

    assert result.is_grounded is True


def test_empty_reply_is_not_grounded() -> None:
    result = ground_reply("   ", _ctx())

    assert result.is_grounded is False
    assert NO_BASIS_MESSAGE in result.reply


def test_disclaimer_says_absence_from_blocklist_is_not_safety() -> None:
    assert "không có nghĩa là an toàn" in DISCLAIMER
