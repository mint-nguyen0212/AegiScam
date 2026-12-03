"""Văn bản mô tả kịch bản dùng để tạo embedding (B-09).

Campaign và report dùng cùng một khuôn để vector của hai bên so sánh được với nhau. Văn bản
luôn đi qua `mask_text` với tập giữ rỗng, nên không số điện thoại, tài khoản hay thực thể nào
rời khỏi backend. Thực thể đi qua Blocklist riêng, không đi qua embedding (kiro.md §12).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from app.ai.privacy.pii import mask_text
from app.schemas.ai_enums import ScenarioFamily

SCENARIO_LABELS: Final[dict[ScenarioFamily, str]] = {
    ScenarioFamily.FAKE_RECRUITMENT: "tuyển dụng giả",
    ScenarioFamily.BANK_OR_AUTHORITY_IMPERSONATION: "giả danh ngân hàng hoặc cơ quan",
    ScenarioFamily.INVESTMENT_SCAM: "lừa đầu tư",
    ScenarioFamily.LOAN_SCAM: "lừa vay tiền",
    ScenarioFamily.ADVANCE_FEE: "yêu cầu đóng phí trước",
    ScenarioFamily.PHISHING_LINK: "đường link giả mạo",
    ScenarioFamily.OTHER_SCAM: "lừa đảo khác",
    ScenarioFamily.NONE_DETECTED: "không thấy dấu hiệu",
}


@dataclass(frozen=True)
class ReportProfile:
    """Phần nội dung của report đưa vào đối chiếu. Mọi chuỗi đã được che PII ở pipeline."""

    scenario: ScenarioFamily
    summary: str
    tactics: tuple[str, ...]
    actions: tuple[str, ...]
    has_suspect_entity: bool


def scenario_label(family: ScenarioFamily | str) -> str:
    return SCENARIO_LABELS[ScenarioFamily(family)]


def mask_for_embedding(text: str) -> str:
    """Che mọi số nhạy cảm. Không giữ thực thể nào, kể cả thực thể `suspect`."""
    return mask_text(text, frozenset()).text


def compose_text(
    *,
    scenario: ScenarioFamily | str,
    summary: str,
    tactics: Sequence[str],
    actions: Sequence[str],
) -> str:
    lines = [f"Kịch bản: {scenario_label(scenario)}.", f"Tóm tắt: {summary.strip()}"]
    tactic_items = [item.strip() for item in tactics if item.strip()]
    action_items = [item.strip() for item in actions if item.strip()]
    if tactic_items:
        lines.append("Thủ thuật: " + "; ".join(tactic_items))
    if action_items:
        lines.append("Hành động bị yêu cầu: " + "; ".join(action_items))
    return mask_for_embedding("\n".join(lines))


def report_embedding_text(profile: ReportProfile) -> str:
    return compose_text(
        scenario=profile.scenario,
        summary=profile.summary,
        tactics=profile.tactics,
        actions=profile.actions,
    )


def campaign_embedding_text(
    *,
    scenario: ScenarioFamily | str,
    summary: str,
    tactics: Sequence[str],
    actions: Sequence[str],
) -> str:
    return compose_text(scenario=scenario, summary=summary, tactics=tactics, actions=actions)
