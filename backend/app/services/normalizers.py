"""Chuẩn hóa thực thể để tra Blocklist (kiro.md §4 mục 9, D2).

Hàm thuần: không I/O, không gọi mạng, không gọi LLM. Giá trị sai định dạng raise
`EntityFormatError` với mã chuẩn `invalid_*`. Exception không mang giá trị gốc, để tránh
đưa dữ liệu người dùng (có thể là PII của nạn nhân) vào log hoặc thông báo lỗi.
"""

from __future__ import annotations

import ipaddress
import re
import unicodedata
from typing import Literal
from urllib.parse import urlsplit

from app.schemas.ai_enums import EntityType

EntityErrorCode = Literal["invalid_phone", "invalid_bank_account", "invalid_url"]


class EntityFormatError(ValueError):
    """Giá trị không đúng định dạng. Chỉ mang mã lỗi, không mang giá trị gốc."""

    def __init__(self, code: EntityErrorCode) -> None:
        super().__init__(code)
        self.code = code


_PHONE_SEPARATORS = re.compile(r"[\s.\-()]")
_BANK_SEPARATORS = re.compile(r"[\s\-]")
_MOBILE = re.compile(r"0(?:3|5|7|8|9)[0-9]{8}")
_LANDLINE = re.compile(r"02[0-9]{8,9}")
_BANK_DIGITS = re.compile(r"[0-9]{6,19}")

_SCHEME_SEPARATOR = "://"
# Chuỗi "xxx:" không theo sau bởi chữ số là scheme (javascript:, mailto:, file:...).
# "host:port" (theo sau bởi chữ số) thì không bị coi là scheme.
_SCHEME_LIKE = re.compile(r"[A-Za-z][A-Za-z0-9+.\-]*:(?!\d)")
_DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_TLD = re.compile(r"[a-z]{2,63}|xn--[a-z0-9-]{1,59}")
_MAX_HOST_LENGTH = 253


def _clean(raw: str) -> str:
    """Chuẩn hóa Unicode NFKC (chữ số toàn chiều rộng thành chữ số ASCII) và cắt khoảng trắng."""
    return unicodedata.normalize("NFKC", raw).strip()


def normalize_phone(raw: str) -> str:
    """Trả số điện thoại dạng `0xxxxxxxxx`. Chấp nhận di động (03,05,07,08,09) và cố định (02)."""
    text = _PHONE_SEPARATORS.sub("", _clean(raw))
    national: str | None = None
    if text.startswith("+"):
        if not text.startswith("+84"):
            raise EntityFormatError("invalid_phone")
        national = text[3:]
    elif text.startswith("0084"):
        national = text[4:]
    elif text.startswith("84") and len(text) in (11, 12):
        national = text[2:]
    if national is not None:
        # Nhiều người viết "+84 (0) 912..." nên bỏ một số 0 sau mã quốc gia trước khi thêm lại.
        if national.startswith("0"):
            national = national[1:]
        text = "0" + national
    if _MOBILE.fullmatch(text) or _LANDLINE.fullmatch(text):
        return text
    raise EntityFormatError("invalid_phone")


def normalize_bank_account(raw: str) -> str:
    """Trả số tài khoản chỉ gồm chữ số, dài 6 đến 19 ký tự. Giữ số 0 đứng đầu."""
    text = _BANK_SEPARATORS.sub("", _clean(raw))
    if _BANK_DIGITS.fullmatch(text):
        return text
    raise EntityFormatError("invalid_bank_account")


def normalize_url_or_domain(raw: str) -> str:
    """Trả host đã chuẩn hóa từ URL hoặc tên miền. Kết quả là tên miền (hoặc IP).

    Quy tắc: chỉ `http`/`https` hoặc không có scheme. Bỏ userinfo, cổng, đường dẫn, fragment,
    `www.` đầu tên, dấu chấm cuối. Chữ thường, mã hóa IDNA (punycode). Không mở URL.
    """
    text = _clean(raw)
    if not text or any(ch.isspace() or unicodedata.category(ch).startswith("C") for ch in text):
        raise EntityFormatError("invalid_url")

    if _SCHEME_SEPARATOR in text:
        scheme = text.split(_SCHEME_SEPARATOR, 1)[0]
        if scheme.lower() not in ("http", "https"):
            raise EntityFormatError("invalid_url")
        candidate = text
    else:
        if _SCHEME_LIKE.match(text):
            raise EntityFormatError("invalid_url")
        candidate = "http://" + text

    try:
        parts = urlsplit(candidate)
        host = parts.hostname
        # Đọc `.port` để kiểm tra cổng. Python ném ValueError nếu cổng sai định dạng.
        port = parts.port
        if port is not None and not 0 <= port <= 65535:
            raise EntityFormatError("invalid_url")
    except ValueError as exc:
        raise EntityFormatError("invalid_url") from exc
    if not host or "%" in host:
        raise EntityFormatError("invalid_url")

    host = host.rstrip(".")
    if host.startswith("www.") and "." in host[4:]:
        host = host[4:]

    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass

    try:
        ascii_host = host.encode("idna").decode("ascii").lower()
    except UnicodeError as exc:
        raise EntityFormatError("invalid_url") from exc
    if len(ascii_host) > _MAX_HOST_LENGTH:
        raise EntityFormatError("invalid_url")
    labels = ascii_host.split(".")
    if (
        len(labels) < 2
        or not all(_DNS_LABEL.fullmatch(label) for label in labels)
        or not _TLD.fullmatch(labels[-1])
    ):
        raise EntityFormatError("invalid_url")
    return ascii_host


def normalize_entity(entity_type: EntityType, raw: str) -> tuple[EntityType, str]:
    """Chuẩn hóa theo loại thực thể. `url` và `domain` đều cho ra `domain` (đã chuẩn hóa host)."""
    if entity_type in (EntityType.URL, EntityType.DOMAIN):
        return EntityType.DOMAIN, normalize_url_or_domain(raw)
    if entity_type == EntityType.PHONE:
        return EntityType.PHONE, normalize_phone(raw)
    return EntityType.BANK_ACCOUNT, normalize_bank_account(raw)
