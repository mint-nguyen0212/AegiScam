"""Kiểm tra câu trả lời của mô hình trước khi trả cho người dùng (B-10).

Quy tắc:
- Trích dẫn viết dạng [E1] hoặc [C1], có thể gộp [E1, C2]. Nhãn không có trong ngữ cảnh bị bỏ
  khỏi câu trả lời và không tạo trích dẫn.
- Không có nhãn hợp lệ nào thì câu trả lời không có căn cứ (`is_grounded=false`).
- Số dài từ 9 chữ số trở lên (ngưỡng của số điện thoại và tài khoản) phải xuất hiện trong ngữ
  cảnh. Số không có trong ngữ cảnh được coi là bịa, nên câu trả lời bị thay bằng thông điệp
  không có căn cứ.
- Đúng `REFUSAL_TOKEN` (câu hỏi ngoài phạm vi) thì trả thông điệp từ chối, không có trích dẫn.
- Mọi câu trả lời đều kèm `DISCLAIMER`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.ai.assistant.context import ChatContext
from app.schemas.assistant import ChatCitation

REFUSAL_TOKEN = "[NGOAI_PHAM_VI]"
REFUSAL_MESSAGE = (
    "Câu hỏi này nằm ngoài phạm vi của báo cáo hoặc chiến dịch đang xem, nên tôi không có "
    "căn cứ để trả lời. Bạn có thể hỏi về nội dung, thủ đoạn, thực thể đáng ngờ hoặc giới hạn "
    "của kết quả."
)
NO_BASIS_MESSAGE = (
    "Chưa đủ căn cứ trong kết quả đang xem để trả lời chắc chắn. Hãy đối chiếu với nguồn chính "
    "thức hoặc báo cho cơ quan chức năng."
)
DISCLAIMER = (
    "Lưu ý: AI chỉ hỗ trợ bạn tự đánh giá và không thay thế việc xác minh của con người. "
    "Không có trong Blocklist không có nghĩa là an toàn."
)
MIN_CHECKED_DIGITS = 9

_REF_BRACKET_RE = re.compile(r"\[([^\[\]\n]{1,80})\]")
_REF_LABEL_RE = re.compile(r"^[ECK]\d{1,3}$")
_VERDICT = re.compile(
    r"(?:số điện thoại|tài khoản|người này|đối tượng này|tên miền|trang này|đường dẫn này)"
    r".{0,60}(?:là lừa đảo|chắc chắn|an toàn|đã bị báo cáo|trong blocklist)",
    re.I,
)
_NUMBER_RE = re.compile(r"\d(?:[ .\-]?\d)*")
_NON_DIGIT_RE = re.compile(r"\D")


@dataclass(frozen=True)
class GroundedReply:
    reply: str
    citations: list[ChatCitation] = field(default_factory=list)
    is_grounded: bool = False


def ground_reply(raw: str, context: ChatContext) -> GroundedReply:
    text = raw.strip()
    if REFUSAL_TOKEN in text:
        return _not_grounded(REFUSAL_MESSAGE)
    if not text:
        return _not_grounded(NO_BASIS_MESSAGE)

    cleaned, labels = _strip_unknown_refs(text, context)
    if not labels:
        return _not_grounded(NO_BASIS_MESSAGE)
    if context.v2:
        for sentence in re.split(r"\n|(?<=[.!?])\s+(?!\[)", cleaned):
            if _VERDICT.search(sentence):
                return _not_grounded(NO_BASIS_MESSAGE)
        if not _REF_BRACKET_RE.sub("", cleaned).strip(" .,!?:"):
            return _not_grounded(NO_BASIS_MESSAGE)
    if _has_unknown_number(cleaned, context):
        return _not_grounded(NO_BASIS_MESSAGE)

    citations = []
    for label in labels:
        item = context.item_by_ref(label)
        if item is None:  # pragma: no cover - _strip_unknown_refs đã lọc
            continue
        citations.append(ChatCitation(kind=item.kind, ref=item.source_id, snippet=item.snippet()))
    return GroundedReply(
        reply=f"{cleaned}\n\n{DISCLAIMER}",
        citations=citations,
        is_grounded=True,
    )


def _not_grounded(message: str) -> GroundedReply:
    return GroundedReply(reply=f"{message}\n\n{DISCLAIMER}", citations=[], is_grounded=False)


def _strip_unknown_refs(text: str, context: ChatContext) -> tuple[str, list[str]]:
    """Bỏ nhãn không có trong ngữ cảnh khỏi câu trả lời. Trả về câu đã làm sạch và các nhãn hợp lệ
    theo thứ tự xuất hiện, không trùng lặp."""
    labels: list[str] = []

    def replace(match: re.Match[str]) -> str:
        parts = [p.strip() for p in match.group(1).split(",")]
        if not context.v2 and any(p.startswith("K") for p in parts):
            return match.group(0)
        if context.v2 and any(re.fullmatch(r"[A-Z]\d+", p) for p in parts):
            parts = [p for p in parts if _REF_LABEL_RE.fullmatch(p)]
        if not all(_REF_LABEL_RE.match(p) for p in parts if p):
            return match.group(0)
        valid = list(dict.fromkeys(p for p in parts if p and context.item_by_ref(p) is not None))
        for label in valid:
            if label not in labels:
                labels.append(label)
        return f"[{', '.join(valid)}]" if valid else ""

    cleaned = _REF_BRACKET_RE.sub(replace, text)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned).strip()
    return cleaned, labels


def _has_unknown_number(text: str, context: ChatContext) -> bool:
    known = _NON_DIGIT_RE.sub("", " ".join(item.text for item in context.items))
    for match in _NUMBER_RE.finditer(text):
        digits = _NON_DIGIT_RE.sub("", match.group(0))
        if len(digits) < MIN_CHECKED_DIGITS:
            continue
        candidates = {digits}
        if digits.startswith("84"):
            # Số viết dạng +84 đối chiếu với dạng 0xxxxxxxxx trong ngữ cảnh.
            candidates.add("0" + digits[2:])
        if not any(candidate in known for candidate in candidates):
            return True
    return False


__all__ = [
    "DISCLAIMER",
    "MIN_CHECKED_DIGITS",
    "NO_BASIS_MESSAGE",
    "REFUSAL_MESSAGE",
    "REFUSAL_TOKEN",
    "GroundedReply",
    "ground_reply",
]
