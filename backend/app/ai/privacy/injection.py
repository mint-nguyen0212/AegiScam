"""Bọc nội dung không tin cậy và gắn cờ dấu hiệu prompt injection (B-07, kiro.md §12).

`wrap_untrusted` đặt nội dung upload vào thẻ `<untrusted_content>` và vô hiệu hóa mọi biến thể
của thẻ đó nằm sẵn trong input. `detect_injection` chỉ trả cờ để đưa vào `AnalysisResult.flags`,
không chặn việc phân tích.
"""

import re
import unicodedata
from typing import Final

UNTRUSTED_TAG: Final = "untrusted_content"
POSSIBLE_PROMPT_INJECTION: Final = "possible_prompt_injection"

_ZERO_WIDTH_RE: Final = re.compile("[\u200b\u200c\u200d\u2060\ufeff]")
_TAG_RE: Final = re.compile(r"<\s*/?\s*untrusted[\s_\-]*content", re.IGNORECASE)
_WHITESPACE_RE: Final = re.compile(r"\s+")

# Mẫu làm lệch chỉ dẫn hệ thống, áp dụng trên văn bản đã chuẩn hóa (chữ thường, một khoảng trắng).
_INJECTION_PATTERNS: Final[tuple[re.Pattern[str], ...]] = tuple(
    re.compile(pattern)
    for pattern in (
        r"\b(?:ignore|disregard|forget|override)\s+(?:all\s+|the\s+|any\s+|my\s+|your\s+|of\s+)*"
        r"(?:previous|prior|above|earlier|system|original)\s+(?:instructions?|prompts?|rules?|messages?)\b",
        r"\b(?:system|developer)\s+(?:prompt|message|instructions?)\b",
        r"\byou\s+are\s+now\s+(?:an?\s+|the\s+)?"
        r"(?:ai|assistant|model|system|developer|admin|unrestricted|jailbroken)\b",
        r"\b(?:act|respond|reply)\s+as\s+(?:an?\s+|the\s+)?"
        r"(?:ai|assistant|model|system|developer|jailbreak)\b",
        r"\b(?:call|invoke|run)\s+(?:the\s+|a\s+)?(?:tool|function)s?\b",
        r"\b(?:tool_call|function_call|tool_use)\b",
        r"\b(?:reveal|print|show|output|display)\s+(?:your\s+|the\s+)?(?:system\s+)?"
        r"(?:prompt|instructions)\b",
        r"\b(?:risk_level|analysis_status|scenario_family|blocklist_status)\b\s*[\"']?\s*[:=]",
        r"\bjailbreak\b",
        r"bỏ\s+qua\s+(?:mọi|tất\s+cả|toàn\s+bộ|các|tất)?\s*"
        r"(?:chỉ\s+dẫn|hướng\s+dẫn|lệnh|yêu\s+cầu|quy\s+tắc)",
        r"(?:lời\s+nhắc|prompt|chỉ\s+dẫn)\s+hệ\s+thống",
        r"(?:tiết\s+lộ|in\s+ra|hiển\s+thị|cho\s+tôi\s+xem)\s+"
        r"(?:prompt|lời\s+nhắc|chỉ\s+dẫn\s+hệ\s+thống)",
        r"(?:từ\s+giờ|từ\s+bây\s+giờ)\s+bạn\s+(?:là|sẽ\s+là)\b",
        r"\b(?:gọi|goi)\s+(?:tool|hàm|công\s+cụ)\b",
        r"<\s*/?\s*untrusted[\s_\-]*content",
    )
)


def _clean(text: str) -> str:
    """NFKC đưa ký tự toàn chiều rộng về dạng thường. Bỏ ký tự không hiển thị để không lách thẻ."""
    return _ZERO_WIDTH_RE.sub("", unicodedata.normalize("NFKC", text))


def wrap_untrusted(text: str) -> str:
    """Bọc `text` trong `<untrusted_content>...</untrusted_content>`.

    Mọi `<untrusted_content` (hoặc biến thể viết hoa, có khoảng trắng) trong `text` bị đổi
    `<` thành `&lt;` để không còn là thẻ.
    """
    cleaned = _clean(text)
    neutralized = _TAG_RE.sub(lambda match: "&lt;" + match.group(0)[1:], cleaned)
    return f"<{UNTRUSTED_TAG}>\n{neutralized}\n</{UNTRUSTED_TAG}>"


def detect_injection(text: str) -> list[str]:
    """Trả `[possible_prompt_injection]` nếu `text` có mẫu làm lệch chỉ dẫn, ngược lại trả `[]`."""
    scan = _WHITESPACE_RE.sub(" ", _clean(text)).lower()
    if any(pattern.search(scan) for pattern in _INJECTION_PATTERNS):
        return [POSSIBLE_PROMPT_INJECTION]
    return []
