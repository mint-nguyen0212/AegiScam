"""Che PII theo regex tiếng Việt và bộ lọc log an toàn (B-07).

Quy tắc (kiro.md D2, §12, §13):
- Chỉ entity `suspect` được giữ nguyên, và chỉ khi giá trị chuẩn hóa nằm trong `keep_entities`.
  Giá trị chuẩn hóa: số điện thoại dạng `0xxxxxxxxx`, tài khoản chỉ gồm chữ số.
- Mọi PII khác bị thay bằng nhãn. CCCD (12 số) và CMND (9 số) cùng dùng nhãn `[CCCD]`.
- CCCD và CMND chỉ nhận chuỗi số liền, không có dấu phân cách, để không che nhầm số tiền
  kiểu `500.000.000`.
- Số tài khoản chỉ được che khi đứng sau từ khóa (tài khoản, STK, TK, CTK). Số trần không có
  từ khóa không được che.
"""

import math
import re
import unicodedata
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from app.services.normalizers import (
    EntityFormatError,
    normalize_bank_account,
)
from app.services.normalizers import (
    normalize_phone as _t6_normalize_phone,
)

PHONE_LABEL: Final = "[PHONE]"
EMAIL_LABEL: Final = "[EMAIL]"
CCCD_LABEL: Final = "[CCCD]"
ACCOUNT_LABEL: Final = "[ACCOUNT]"
CARD_LABEL: Final = "[CARD]"
OTP_LABEL: Final = "[OTP]"

_NON_DIGIT_RE: Final = re.compile(r"\D")

# Dấu phân cách được phép giữa các nhóm số điện thoại và tài khoản.
_SEP_OPT: Final = r"[ .\-]?"
# Số thẻ chỉ nhận dấu cách hoặc gạch ngang, không nhận dấu chấm (chấm là phân cách hàng nghìn).
_CARD_SEP_OPT: Final = r"[ \-]?"
# Chữ số toàn chiều rộng (U+FF10..U+FF19) đổi về ASCII theo từng ký tự, nên độ dài không đổi.
_FULLWIDTH_DIGITS: Final = str.maketrans({chr(0xFF10 + i): str(i) for i in range(10)})


def _digit_run(min_digits: int, max_digits: int, sep: str) -> str:
    """Regex cho chuỗi chữ số có độ dài trong [min_digits, max_digits]."""
    return rf"\d(?:{sep}\d){{{min_digits - 1},{max_digits - 1}}}"


_EMAIL_RE: Final = re.compile(
    r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}"
)
_OTP_RE: Final = re.compile(
    r"(?i)(?<!\w)(?:mã\s+otp|otp|mã\s+xác\s+(?:thực|nhận|minh))(?!\w)"
    r"(?:[\s:#=\-]|là|số|mã)*"
    r"(?P<num>\d{4,8})(?!\d)"
)
_ACCOUNT_RE: Final = re.compile(
    r"(?i)(?<!\w)(?:tài\s+khoản|stk|tk|ctk)(?!\w)"
    r"(?:[\s:#=\-]|là|số)*"
    rf"(?P<num>{_digit_run(6, 19, _SEP_OPT)})(?!{_SEP_OPT}\d)"
)
# Số điện thoại VN. `0` đứng trước 9–10 chữ số, `+84` đứng trước 9–10 chữ số.
# `84` không có dấu `+` chỉ khớp đúng 9 chữ số, để không nhận nhầm số tài khoản 12 chữ số.
_PHONE_RE: Final = re.compile(
    r"(?<![\d+])"
    rf"(?:\(?\+84\)?{_SEP_OPT}(?:\(0\){_SEP_OPT})?{_digit_run(9, 10, _SEP_OPT)}"
    rf"|0084{_SEP_OPT}{_digit_run(9, 10, _SEP_OPT)}"
    rf"|84{_SEP_OPT}{_digit_run(9, 9, _SEP_OPT)}"
    rf"|0{_SEP_OPT}{_digit_run(9, 10, _SEP_OPT)})"
    rf"(?!{_SEP_OPT}\d)"
)
_CCCD_RE: Final = re.compile(r"(?<!\d)\d{12}(?!\d)")
_CMND_RE: Final = re.compile(r"(?<!\d)\d{9}(?!\d)")
_CARD_RE: Final = re.compile(rf"(?<!\d)\d(?:{_CARD_SEP_OPT}\d){{12,18}}(?!{_CARD_SEP_OPT}\d)")

_LOG_STATUS_RE: Final = re.compile(r"[a-z][a-z_]{0,39}")
_LOG_PROVIDER_RE: Final = re.compile(r"[a-z][a-z0-9_.\-]{0,39}")


@dataclass(frozen=True)
class MaskedText:
    """Kết quả che PII. `redactions` liệt kê nhãn của từng đoạn đã che, theo thứ tự xuất hiện."""

    text: str
    redactions: tuple[str, ...] = ()


def normalize_phone(value: str) -> str:
    """Chuẩn hóa số điện thoại theo T-06 (`services/normalizers.py`), dạng `0xxxxxxxxx`.

    Trả chuỗi rỗng nếu sai định dạng. Chuỗi rỗng không bao giờ khớp `keep_entities`.
    """
    try:
        return _t6_normalize_phone(value)
    except EntityFormatError:
        return ""


def normalize_account(value: str) -> str:
    """Chuẩn hóa số tài khoản theo T-06. Với giá trị T-06 từ chối, trả chuỗi chữ số thô."""
    try:
        return normalize_bank_account(value)
    except EntityFormatError:
        return _NON_DIGIT_RE.sub("", value)


def _luhn_ok(digits: str) -> bool:
    total = 0
    for index, char in enumerate(reversed(digits)):
        digit = int(char)
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def _is_card_number(raw: str) -> bool:
    digits = _NON_DIGIT_RE.sub("", raw)
    return 13 <= len(digits) <= 19 and _luhn_ok(digits)


@dataclass(frozen=True)
class _Rule:
    label: str
    pattern: re.Pattern[str]
    # Tên nhóm cần che. None nghĩa là che toàn bộ match.
    group: str | None
    # Có mặt nghĩa là đây là entity có thể giữ lại nếu nằm trong keep_entities.
    normalize: Callable[[str], str] | None
    validate: Callable[[str], bool] | None = None


# Thứ tự ưu tiên: rule đứng trước giành span trước. Email trước để số trong email không bị che lẻ.
# Rule số (CCCD, CMND, thẻ) cũng so với keep_entities. Số tài khoản kẻ lừa đảo không có từ khóa
# vẫn có thể dài 9 hoặc 12 chữ số, và phải được giữ để tra cứu Blocklist.
_RULES: Final[tuple[_Rule, ...]] = (
    _Rule(EMAIL_LABEL, _EMAIL_RE, None, None),
    _Rule(OTP_LABEL, _OTP_RE, "num", None),
    _Rule(ACCOUNT_LABEL, _ACCOUNT_RE, "num", normalize_account),
    _Rule(PHONE_LABEL, _PHONE_RE, None, normalize_phone),
    _Rule(CCCD_LABEL, _CCCD_RE, None, normalize_account),
    _Rule(CCCD_LABEL, _CMND_RE, None, normalize_account),
    _Rule(CARD_LABEL, _CARD_RE, None, normalize_account, _is_card_number),
)


def _is_kept(raw: str, normalize: Callable[[str], str], keep: set[str] | frozenset[str]) -> bool:
    """Span được giữ khi dạng chuẩn hóa (theo T-06) nằm trong `keep`. Chuỗi rỗng không được giữ."""
    value = normalize(raw)
    return bool(value) and value in keep


def _find_masked_spans(text: str, keep: set[str] | frozenset[str]) -> list[tuple[int, int, str]]:
    """Trả về các span cần che, đã sắp xếp.

    Span được giữ lại vẫn chiếm chỗ, để rule sau không che nó.
    """
    taken: list[tuple[int, int]] = []
    masked: list[tuple[int, int, str]] = []
    for rule in _RULES:
        for match in rule.pattern.finditer(text):
            start, end = match.span(rule.group) if rule.group else match.span()
            if start < 0:
                continue
            raw = text[start:end]
            if rule.validate is not None and not rule.validate(raw):
                continue
            if any(start < taken_end and taken_start < end for taken_start, taken_end in taken):
                continue
            taken.append((start, end))
            if rule.normalize is not None and _is_kept(raw, rule.normalize, keep):
                continue
            masked.append((start, end, rule.label))
    return sorted(masked)


def mask_text(text: str, keep_entities: set[str] | frozenset[str]) -> MaskedText:
    """Che PII trong `text`, giữ lại các giá trị `suspect` có trong `keep_entities`.

    `keep_entities` chứa giá trị đã chuẩn hóa: số điện thoại dạng `0xxxxxxxxx`, tài khoản
    chỉ gồm chữ số. Văn bản được đưa về NFC trước khi xử lý.
    """
    normalized = unicodedata.normalize("NFC", text)
    # Tìm kiếm trên bản đã đổi chữ số toàn chiều rộng. Văn bản xuất ra lấy từ bản gốc.
    spans = _find_masked_spans(normalized.translate(_FULLWIDTH_DIGITS), keep_entities)
    parts: list[str] = []
    labels: list[str] = []
    cursor = 0
    for start, end, label in spans:
        parts.append(normalized[cursor:start])
        parts.append(label)
        labels.append(label)
        cursor = end
    parts.append(normalized[cursor:])
    return MaskedText(text="".join(parts), redactions=tuple(labels))


def mask_for_contribution(text: str) -> MaskedText:
    """Che toàn bộ PII, kể cả entity của kẻ lừa đảo. Dùng cho đóng góp và thống kê (kiro.md D2)."""
    return mask_text(text, frozenset())


def safe_log_fields(
    *,
    report_id: str | None = None,
    status: str | None = None,
    duration_ms: float | None = None,
    provider: str | None = None,
) -> dict[str, str | int]:
    """Trả về các trường log được phép: report_id, mã trạng thái, thời lượng (ms), tên provider.

    Giá trị không đúng định dạng gây `ValueError`. Chuỗi tự do không bao giờ đi vào log.
    """
    fields: dict[str, str | int] = {}
    if report_id is not None:
        try:
            canonical = str(uuid.UUID(report_id))
        except ValueError as exc:
            raise ValueError("report_id phải là UUID chuẩn") from exc
        if canonical != report_id:
            raise ValueError("report_id phải là UUID chuẩn")
        fields["report_id"] = canonical
    if status is not None:
        if not _LOG_STATUS_RE.fullmatch(status):
            raise ValueError("status phải là mã chữ thường, không chứa khoảng trắng")
        fields["status"] = status
    if duration_ms is not None:
        if not math.isfinite(duration_ms) or duration_ms < 0:
            raise ValueError("duration_ms phải là số hữu hạn, không âm")
        fields["duration_ms"] = round(duration_ms)
    if provider is not None:
        if not _LOG_PROVIDER_RE.fullmatch(provider):
            raise ValueError("provider phải là tên ngắn, chữ thường")
        fields["provider"] = provider
    return fields
