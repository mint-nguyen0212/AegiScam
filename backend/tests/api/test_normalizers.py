"""Chuẩn hóa thực thể Blocklist (T-06): số điện thoại, tài khoản ngân hàng, URL/tên miền.

Hàm thuần, không I/O. Mỗi ca kiểm tra cả giá trị chuẩn hóa lẫn mã lỗi (`invalid_*`).
"""

from __future__ import annotations

import pytest

from app.schemas.ai_enums import EntityType
from app.services.normalizers import (
    EntityFormatError,
    normalize_bank_account,
    normalize_entity,
    normalize_phone,
    normalize_url_or_domain,
)

# --- Số điện thoại ---------------------------------------------------------

PHONE_OK: list[tuple[str, str]] = [
    ("0912345678", "0912345678"),
    ("+84 912 345 678", "0912345678"),
    ("0912.345.678", "0912345678"),
    ("84912345678", "0912345678"),
    ("0912-345-678", "0912345678"),
    ("0084912345678", "0912345678"),
    ("0084 912 345 678", "0912345678"),
    ("+84 (0) 912-345-678", "0912345678"),
    ("+840912345678", "0912345678"),
    ("+84 0912345678", "0912345678"),
    ("(091) 234-5678", "0912345678"),
    ("0331234567", "0331234567"),
    ("0512345678", "0512345678"),
    ("0712345678", "0712345678"),
    ("0812345678", "0812345678"),
    ("0212345678", "0212345678"),
    ("02812345678", "02812345678"),
    ("842812345678", "02812345678"),
    ("0084 2812345678", "02812345678"),
    ("\t0912345678\n", "0912345678"),
    ("  +84 912 345 678  ", "0912345678"),
    ("０９１２３４５６７８", "0912345678"),
]

PHONE_INVALID: list[str] = [
    "",
    "   ",
    "abc",
    "0912abc678",
    "091234567",  # 9 chữ số
    "09123456789",  # 11 chữ số, bắt đầu 09
    "0123456789",  # đầu số 01 không dùng
    "0412345678",  # đầu số 04 không dùng
    "0212345",  # số cố định quá ngắn
    "021234567890123",  # số cố định quá dài
    "+1 555 123 4567",  # không phải Việt Nam
    "+84",  # thiếu số nội hạt
    "+84 9a",
    "++84912345678",
    "0912345678 ext 12",
    "84912345",  # 8 chữ số, không bắt đầu đúng
    "0084",
    "8412345678",  # 10 chữ số, bắt đầu 84 nhưng không phải mã quốc gia
]


@pytest.mark.parametrize(("raw", "expected"), PHONE_OK)
def test_phone_accepts_common_formats(raw: str, expected: str) -> None:
    assert normalize_phone(raw) == expected


@pytest.mark.parametrize("raw", PHONE_INVALID)
def test_phone_rejects_invalid_with_code(raw: str) -> None:
    with pytest.raises(EntityFormatError) as info:
        normalize_phone(raw)
    assert info.value.code == "invalid_phone"
    assert str(info.value) == "invalid_phone"  # không lặp lại giá trị gốc


# --- Tài khoản ngân hàng ---------------------------------------------------

BANK_OK: list[tuple[str, str]] = [
    ("999912345678", "999912345678"),
    ("9999 1234 5678", "999912345678"),
    ("9999-1234-5678", "999912345678"),
    ("  9999 1234 5678  ", "999912345678"),
    ("123456", "123456"),  # đúng 6 chữ số
    ("1234567890123456789", "1234567890123456789"),  # đúng 19 chữ số
    ("0001234567", "0001234567"),  # giữ số 0 đứng đầu
    ("１２３４５６７８", "12345678"),  # chữ số toàn chiều rộng
]

BANK_INVALID: list[str] = [
    "",
    "   ",
    "12345",  # 5 chữ số
    "12345678901234567890",  # 20 chữ số
    "99991234567a",
    "9999.1234",
    "+999912345678",
    "9999 1234 5678 x",
    "----",
]


@pytest.mark.parametrize(("raw", "expected"), BANK_OK)
def test_bank_account_accepts_digits_with_separators(raw: str, expected: str) -> None:
    assert normalize_bank_account(raw) == expected


@pytest.mark.parametrize("raw", BANK_INVALID)
def test_bank_account_rejects_invalid_with_code(raw: str) -> None:
    with pytest.raises(EntityFormatError) as info:
        normalize_bank_account(raw)
    assert info.value.code == "invalid_bank_account"


# --- URL và tên miền -------------------------------------------------------

URL_OK: list[tuple[str, str]] = [
    ("congtac-nhanh.example", "congtac-nhanh.example"),
    ("https://congtac-nhanh.example/login", "congtac-nhanh.example"),
    ("http://Congtac-Nhanh.Example:8080/x", "congtac-nhanh.example"),
    ("WWW.Example.COM/path?x=1#f", "example.com"),
    ("https://www.example.com.", "example.com"),
    ("example.com.", "example.com"),
    ("  https://example.com  ", "example.com"),
    ("https://user:pass@example.com/", "example.com"),
    ("https://example.com@evil.example", "evil.example"),
    ("HTTPS://EXAMPLE.COM", "example.com"),
    ("hTtP://example.com", "example.com"),
    ("example.com:8080/path", "example.com"),
    ("https://example.com:443", "example.com"),
    ("https://ngân-hàng.vn/", "xn--ngn-hng-dwao.vn"),
    ("ví-momo.vn", "xn--v-momo-3va.vn"),
    ("https://例子.测试", "xn--fsqu00a.xn--0zwm56d"),
    ("http://192.168.1.10/login", "192.168.1.10"),
    ("http://[::1]/", "::1"),
    ("https://www.www.example.com", "www.example.com"),
    ("www.example", "www.example"),
    ("https://example.com?redirect=javascript:alert(1)", "example.com"),
    ("https://example.com/#javascript:alert(1)", "example.com"),
]

URL_INVALID: list[str] = [
    "",
    "   ",
    "javascript:alert(1)",
    "JAVASCRIPT:alert(1)",
    "file:///etc/passwd",
    "data:text/html,<script>x</script>",
    "ftp://example.com",
    "mailto:a@example.com",
    "ftp:/example.com",
    "http:example.com",
    "http://",
    "https:///example.com",
    "http://exa mple.com",
    "example .com",
    "http://example.com/\x00",
    "https://exam\u200bple.com",  # ký tự định dạng vô hình
    "example..com",
    "-example.com",
    "example-.com",
    "localhost",
    "999.1.1.1",
    "192.168.1",
    "http://[::1",
    "http://example.com:99999",
    "http://example.com:abc",
    "a" * 64 + ".com",
    ".".join(["abcdefghi" * 6] * 5) + ".com",  # tổng quá 253 ký tự
    "https://%65xample.com",
    "https://exa'mple.com",
    "https://example.com\\evil.com",
    "example_site.com",
    "http://[fe80::1%25eth0]/",
    "http://a",
    "https://exa mple.com/",
]


@pytest.mark.parametrize(("raw", "expected"), URL_OK)
def test_url_or_domain_returns_host(raw: str, expected: str) -> None:
    assert normalize_url_or_domain(raw) == expected


@pytest.mark.parametrize("raw", URL_INVALID)
def test_url_or_domain_rejects_invalid_with_code(raw: str) -> None:
    with pytest.raises(EntityFormatError) as info:
        normalize_url_or_domain(raw)
    assert info.value.code == "invalid_url"


# --- Điều phối theo loại thực thể -----------------------------------------


@pytest.mark.parametrize("entity_type", [EntityType.URL, EntityType.DOMAIN])
def test_url_and_domain_both_normalize_to_domain_type(entity_type: EntityType) -> None:
    assert normalize_entity(entity_type, "https://Congtac-Nhanh.example/x") == (
        EntityType.DOMAIN,
        "congtac-nhanh.example",
    )


def test_normalize_entity_routes_phone_and_bank_account() -> None:
    assert normalize_entity(EntityType.PHONE, "+84 912 345 678") == (
        EntityType.PHONE,
        "0912345678",
    )
    assert normalize_entity(EntityType.BANK_ACCOUNT, "9999-1234-5678") == (
        EntityType.BANK_ACCOUNT,
        "999912345678",
    )


def test_normalize_entity_raises_code_matching_type() -> None:
    with pytest.raises(EntityFormatError) as info:
        normalize_entity(EntityType.BANK_ACCOUNT, "12")
    assert info.value.code == "invalid_bank_account"


def test_normalizers_are_deterministic() -> None:
    first = normalize_url_or_domain("https://Ví-MoMo.vn/a")
    second = normalize_url_or_domain("https://Ví-MoMo.vn/a")
    assert first == second == "xn--v-momo-3va.vn"
