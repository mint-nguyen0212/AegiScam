"""Ngữ cảnh mà trợ lý được phép dùng để trả lời (B-10).

Ngữ cảnh chỉ gồm dữ liệu đã che PII: kết quả phân tích của một báo cáo, hoặc một campaign đã
`approved` (kiro.md §4 mục 6). Mỗi mục có nhãn ngắn (E1, C1, ...) để mô hình trích dẫn. Nhãn chỉ
dùng trong prompt. Khi trả về client, trích dẫn dùng id thật (`source_id`).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from app.ai.interfaces import CampaignCandidate
from app.ai.privacy.pii import mask_text, normalize_account, normalize_phone
from app.schemas.ai_enums import CampaignStatus
from app.schemas.analysis import AnalysisResult

MAX_ITEM_CHARS = 600
SNIPPET_CHARS = 200
FIXED_BLOCKLIST_NOTE = "Không có trong Blocklist không có nghĩa là an toàn."

ItemKind = Literal["evidence_span", "campaign", "knowledge"]
Scope = Literal["report", "campaign"]


@dataclass(frozen=True)
class ContextItem:
    """Một mục ngữ cảnh. `ref` là nhãn trong prompt, `source_id` là id trả về client."""

    ref: str
    kind: ItemKind
    source_id: str
    text: str

    def snippet(self) -> str:
        if self.kind == "knowledge":
            heading, _, body = self.text.partition("\n")
            # A shared introduction can fill the whole snippet before the branch starts.
            branch = body.find("- **")
            if branch >= 0 and "#muc-kich-ban-thuong-gap" in self.source_id:
                detail = body[branch + 2 :].replace("**", "")
                return f"{heading}\n{detail}"[:SNIPPET_CHARS]
        return self.text[:SNIPPET_CHARS]


@dataclass(frozen=True)
class ChatContext:
    scope: Scope
    scope_id: str
    items: tuple[ContextItem, ...]
    scenario: str = ""
    summary: str = ""
    actions: tuple[str, ...] = ()
    candidate: str | None = None
    v2: bool = False

    def render(self) -> str:
        return "\n".join(f"[{item.ref}] {item.text}" for item in self.items)

    def item_by_ref(self, ref: str) -> ContextItem | None:
        for item in self.items:
            if item.ref == ref:
                return item
        return None


class _Builder:
    """Gán nhãn E1, E2, ... và C1, C2, ... theo thứ tự thêm vào."""

    def __init__(self) -> None:
        self._items: list[ContextItem] = []
        self._counts: dict[str, int] = {"E": 0, "C": 0}

    def add(self, prefix: str, kind: ItemKind, source_id: str, text: str) -> None:
        cleaned = text.strip()
        if not cleaned:
            return
        self._counts[prefix] += 1
        ref = f"{prefix}{self._counts[prefix]}"
        self._items.append(
            ContextItem(ref=ref, kind=kind, source_id=source_id, text=_clip(cleaned))
        )

    def build(self, scope: Scope, scope_id: str) -> ChatContext:
        return ChatContext(scope=scope, scope_id=scope_id, items=tuple(self._items))


def _clip(text: str) -> str:
    return text if len(text) <= MAX_ITEM_CHARS else text[:MAX_ITEM_CHARS]


def _mask(text: str, keep: frozenset[str]) -> str:
    # Pipeline đã che PII. Che lại ở đây là lớp phòng thủ thứ hai, phòng khi có chỗ sót.
    return mask_text(text, keep).text


def _join(values: Iterable[str]) -> str:
    joined = "; ".join(v for v in values if v.strip())
    return joined or "không có"


def build_report_context(result: AnalysisResult) -> ChatContext:
    """Ngữ cảnh của một báo cáo, lấy từ `AnalysisResult` đã lưu."""
    suspects = [e for e in result.entities if e.role == "suspect"]
    keep = frozenset(e.normalized_value for e in suspects)
    builder = _Builder()
    report_id = result.report_id

    builder.add(
        "E",
        "evidence_span",
        report_id,
        f"Kết quả: trạng thái {result.analysis_status}, mức rủi ro {result.risk_level}, "
        f"kịch bản {result.scenario_family}.",
    )
    builder.add("E", "evidence_span", report_id, f"Tóm tắt: {_mask(result.summary, keep)}")
    builder.add("E", "evidence_span", report_id, f"Giải thích: {_mask(result.explanation, keep)}")
    for tactic in result.psychological_tactics:
        builder.add("E", "evidence_span", report_id, f"Thủ đoạn tâm lý: {_mask(tactic, keep)}")
    for action in result.requested_actions:
        builder.add(
            "E", "evidence_span", report_id, f"Hành động được yêu cầu: {_mask(action, keep)}"
        )
    if result.urgency:
        builder.add("E", "evidence_span", report_id, f"Mức khẩn cấp: {_mask(result.urgency, keep)}")
    for span in result.suspicious_spans:
        source = span.evidence_id or report_id
        builder.add(
            "E",
            "evidence_span",
            source,
            f"Đoạn đáng ngờ: {_mask(span.text, keep)} (lý do: {_mask(span.reason, keep)})",
        )
    for entity in suspects:
        valid = "có" if entity.valid else "không"
        builder.add(
            "E",
            "evidence_span",
            report_id,
            f"Thực thể đáng ngờ: {entity.type} {entity.normalized_value}; "
            f"Blocklist: {entity.blocklist_status}; hợp lệ: {valid}.",
        )
    for limitation in result.limitations:
        builder.add("E", "evidence_span", report_id, f"Giới hạn: {_mask(limitation, keep)}")
    for recommendation in result.recommendations:
        builder.add("E", "evidence_span", report_id, f"Khuyến nghị: {_mask(recommendation, keep)}")
    for match in result.matched_campaigns:
        builder.add(
            "C",
            "campaign",
            match.campaign_id,
            f"Chiến dịch khớp: {_mask(match.title, keep)}. "
            f"Điểm giống: {_mask(_join(match.shared_points), keep)}. "
            f"Điểm khác: {_mask(_join(match.different_points), keep)}.",
        )
    builder.add("E", "evidence_span", report_id, FIXED_BLOCKLIST_NOTE)
    context = builder.build("report", report_id)
    if result.analysis_status == "insufficient_evidence" or result.model_info.is_stub:
        return context
    candidate = None
    if (
        result.analysis_status in ("known_campaign", "known_campaign_variant")
        and "matching_unavailable" not in result.flags
        and result.matched_campaigns
    ):
        candidate = result.matched_campaigns[0].campaign_id
    return ChatContext(
        "report",
        report_id,
        context.items,
        str(result.scenario_family),
        _mask(result.summary, frozenset()),
        tuple(_mask(a, frozenset()) for a in result.requested_actions),
        candidate,
    )


def _campaign_keep(values: Iterable[str]) -> frozenset[str]:
    keep: set[str] = set()
    for value in values:
        phone = normalize_phone(value)
        if phone:
            keep.add(phone)
        account = normalize_account(value)
        if account:
            keep.add(account)
    return frozenset(keep)


def build_campaign_context(campaign: CampaignCandidate) -> ChatContext:
    """Ngữ cảnh của một campaign đã duyệt. Campaign khác trạng thái `approved` bị từ chối."""
    if campaign.status != CampaignStatus.APPROVED:
        raise ValueError("chỉ campaign đã duyệt mới được đưa vào ngữ cảnh trợ lý")
    keep = _campaign_keep(campaign.entity_values)
    campaign_id = campaign.campaign_id
    builder = _Builder()

    builder.add(
        "C",
        "campaign",
        campaign_id,
        f"Chiến dịch: {_mask(campaign.title, keep)}. "
        f"Kịch bản: {campaign.scenario_family}. "
        f"Mô tả: {_mask(campaign.summary, keep)}",
    )
    for tactic in campaign.psychological_tactics:
        builder.add("C", "campaign", campaign_id, f"Thủ đoạn tâm lý: {_mask(tactic, keep)}")
    for action in campaign.requested_actions:
        builder.add("C", "campaign", campaign_id, f"Hành động được yêu cầu: {_mask(action, keep)}")
    # Thực thể của campaign đã duyệt là dữ liệu công khai về kẻ lừa đảo, nên không che.
    if campaign.entity_values:
        builder.add(
            "C",
            "campaign",
            campaign_id,
            f"Thực thể liên quan (dữ liệu đã duyệt): {', '.join(campaign.entity_values)}",
        )
    context = builder.build("campaign", campaign_id)
    return ChatContext(
        "campaign",
        campaign_id,
        context.items,
        str(campaign.scenario_family),
        _mask(campaign.summary, frozenset()),
        tuple(campaign.requested_actions),
        campaign_id,
    )


__all__ = [
    "FIXED_BLOCKLIST_NOTE",
    "MAX_ITEM_CHARS",
    "SNIPPET_CHARS",
    "ChatContext",
    "ContextItem",
    "build_campaign_context",
    "build_report_context",
]
