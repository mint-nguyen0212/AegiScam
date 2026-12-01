"""Test che PII theo regex tiếng Việt (B-07, kiro.md D2, §13).

Dữ liệu trong test là giả lập: số điện thoại, tài khoản và email tự bịa,
domain dùng TLD `.example` (kiro.md §13).
"""

import pytest

from app.ai.privacy.pii import (
    mask_for_contribution,
    mask_text,
    normalize_account,
    normalize_phone,
)

# (đầu vào, tập giá trị giữ lại, đầu ra kỳ vọng, nhãn đã che theo thứ tự xuất hiện)
MASK_CASES = [
    pytest.param("Gọi 0912345678 ngay", set(), "Gọi [PHONE] ngay", ["[PHONE]"], id="phone-plain"),
    pytest.param(
        "Gọi 0912 345 678 ngay", set(), "Gọi [PHONE] ngay", ["[PHONE]"], id="phone-spaces"
    ),
    pytest.param("SĐT: 0912.345.678", set(), "SĐT: [PHONE]", ["[PHONE]"], id="phone-dots"),
    pytest.param(
        "Liên hệ 0912-345-678.", set(), "Liên hệ [PHONE].", ["[PHONE]"], id="phone-dashes"
    ),
    pytest.param(
        "Liên hệ +84 912 345 678.", set(), "Liên hệ [PHONE].", ["[PHONE]"], id="phone-plus84-spaces"
    ),
    pytest.param(
        "Liên hệ +84912345678.", set(), "Liên hệ [PHONE].", ["[PHONE]"], id="phone-plus84-plain"
    ),
    pytest.param(
        "Liên hệ 84912345678.", set(), "Liên hệ [PHONE].", ["[PHONE]"], id="phone-84-bare"
    ),
    pytest.param(
        "Gọi +84-912-345-678", set(), "Gọi [PHONE]", ["[PHONE]"], id="phone-plus84-dashes"
    ),
    pytest.param(
        "Đường dây 0243 123 4567", set(), "Đường dây [PHONE]", ["[PHONE]"], id="phone-landline"
    ),
    pytest.param(
        "0912345678 hoặc 0988777666",
        set(),
        "[PHONE] hoặc [PHONE]",
        ["[PHONE]", "[PHONE]"],
        id="phone-two-numbers",
    ),
    pytest.param("Số tiền 500.000 đ", set(), "Số tiền 500.000 đ", [], id="amount-not-phone"),
    pytest.param(
        "Gửi tới nguoi.lua@mail.example nhé",
        set(),
        "Gửi tới [EMAIL] nhé",
        ["[EMAIL]"],
        id="email-plain",
    ),
    pytest.param(
        "Email: NGUOI+LUA@Mail.EXAMPLE", set(), "Email: [EMAIL]", ["[EMAIL]"], id="email-upper"
    ),
    pytest.param(
        "CCCD 012345678901 của tôi", set(), "CCCD [CCCD] của tôi", ["[CCCD]"], id="cccd-12"
    ),
    pytest.param("CMND: 123456789", set(), "CMND: [CCCD]", ["[CCCD]"], id="cmnd-9"),
    pytest.param(
        "Mã 12345678901 không phải CCCD",
        set(),
        "Mã 12345678901 không phải CCCD",
        [],
        id="eleven-digits-untouched",
    ),
    pytest.param(
        "Thẻ 4111111111111111 bị khóa", set(), "Thẻ [CARD] bị khóa", ["[CARD]"], id="card-luhn-16"
    ),
    pytest.param(
        "Thẻ 4111 1111 1111 1111 bị khóa",
        set(),
        "Thẻ [CARD] bị khóa",
        ["[CARD]"],
        id="card-luhn-spaces",
    ),
    pytest.param("Thẻ 4111-1111-1111-1111", set(), "Thẻ [CARD]", ["[CARD]"], id="card-luhn-dashes"),
    pytest.param(
        "Thẻ 4222222222222 hết hạn", set(), "Thẻ [CARD] hết hạn", ["[CARD]"], id="card-luhn-13"
    ),
    pytest.param(
        "Thẻ 4111 1111 1111 1112",
        set(),
        "Thẻ 4111 1111 1111 1112",
        [],
        id="card-fails-luhn-untouched",
    ),
    pytest.param("Mã OTP: 123456", set(), "Mã OTP: [OTP]", ["[OTP]"], id="otp-colon"),
    pytest.param(
        "Nhập OTP 123456 để xác nhận",
        set(),
        "Nhập OTP [OTP] để xác nhận",
        ["[OTP]"],
        id="otp-inline",
    ),
    pytest.param(
        "Mã xác thực là 8765", set(), "Mã xác thực là [OTP]", ["[OTP]"], id="otp-verify-4-digits"
    ),
    pytest.param(
        "mã xác nhận: 12345678",
        set(),
        "mã xác nhận: [OTP]",
        ["[OTP]"],
        id="otp-confirm-8-digits",
    ),
    pytest.param("OTP 1234567890", set(), "OTP 1234567890", [], id="otp-10-digits-untouched"),
    pytest.param(
        "Chuyển vào STK 999912345678",
        set(),
        "Chuyển vào STK [ACCOUNT]",
        ["[ACCOUNT]"],
        id="account-stk",
    ),
    pytest.param(
        "Số tài khoản 1234 5678 9012",
        set(),
        "Số tài khoản [ACCOUNT]",
        ["[ACCOUNT]"],
        id="account-spaces",
    ),
    pytest.param("TK: 12345678", set(), "TK: [ACCOUNT]", ["[ACCOUNT]"], id="account-tk"),
    pytest.param(
        "tài khoản là 999912345678.",
        set(),
        "tài khoản là [ACCOUNT].",
        ["[ACCOUNT]"],
        id="account-with-la",
    ),
    pytest.param(
        "tài khoản: 999912345678",
        {"999912345678"},
        "tài khoản: 999912345678",
        [],
        id="keep-account-suspect",
    ),
    pytest.param(
        "Chuyển vào 999999100001 ngay",
        {"999999100001"},
        "Chuyển vào 999999100001 ngay",
        [],
        id="keep-bare-12-digit-suspect-account",
    ),
    pytest.param(
        "Chuyển vào 999999100001 ngay",
        set(),
        "Chuyển vào [CCCD] ngay",
        ["[CCCD]"],
        id="bare-12-digit-without-keep-is-cccd",
    ),
    pytest.param(
        "Chuyển vào 841234567890 ngay",
        {"841234567890"},
        "Chuyển vào 841234567890 ngay",
        [],
        id="keep-suspect-account-starting-84",
    ),
    pytest.param(
        "Chuyển vào 841234567890 ngay",
        set(),
        "Chuyển vào [CCCD] ngay",
        ["[CCCD]"],
        id="account-starting-84-with-12-digits-is-not-phone",
    ),
    pytest.param(
        "Gọi +84 912 345 678",
        {"0912345678"},
        "Gọi +84 912 345 678",
        [],
        id="keep-phone-suspect-plus84-form",
    ),
    pytest.param(
        "Gọi 0912345678 và 0988777666",
        {"0912345678"},
        "Gọi 0912345678 và [PHONE]",
        ["[PHONE]"],
        id="keep-one-of-two-phones",
    ),
    pytest.param(
        "Gửi 0912345678, email a@b.example, CCCD 012345678901, OTP: 123456",
        set(),
        "Gửi [PHONE], email [EMAIL], CCCD [CCCD], OTP: [OTP]",
        ["[PHONE]", "[EMAIL]", "[CCCD]", "[OTP]"],
        id="combined-pii",
    ),
    pytest.param(
        "Bạn đã trúng thưởng 500.000 đ, nhấn link để nhận.",
        set(),
        "Bạn đã trúng thưởng 500.000 đ, nhấn link để nhận.",
        [],
        id="no-pii-unchanged",
    ),
    pytest.param(
        "Truy cập https://vi-momo-xac-nhan.example/login",
        set(),
        "Truy cập https://vi-momo-xac-nhan.example/login",
        [],
        id="url-untouched",
    ),
    pytest.param(
        "Mã đơn 12345678901234567890",
        set(),
        "Mã đơn 12345678901234567890",
        [],
        id="twenty-digits-untouched",
    ),
]


@pytest.mark.parametrize(("text", "keep", "expected", "labels"), MASK_CASES)
def test_mask_text_cases(text: str, keep: set[str], expected: str, labels: list[str]) -> None:
    result = mask_text(text, keep)
    assert result.text == expected
    assert list(result.redactions) == labels


@pytest.mark.parametrize(("text", "keep", "expected", "labels"), MASK_CASES)
def test_mask_text_is_idempotent(
    text: str, keep: set[str], expected: str, labels: list[str]
) -> None:
    once = mask_text(text, keep)
    twice = mask_text(once.text, keep)
    assert twice.text == once.text
    assert twice.redactions == ()


def test_mask_for_contribution_masks_suspect_entities_too() -> None:
    result = mask_for_contribution("Gọi 0912345678, STK 999912345678")
    assert result.text == "Gọi [PHONE], STK [ACCOUNT]"
    assert list(result.redactions) == ["[PHONE]", "[ACCOUNT]"]


def test_keep_only_applies_to_exact_normalized_value() -> None:
    # Giữ đúng giá trị chuẩn hóa, không giữ số khác có cùng tiền tố.
    result = mask_text("Gọi 0912345678 hoặc 0912345679", {"0912345678"})
    assert result.text == "Gọi 0912345678 hoặc [PHONE]"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param("+84 912 345 678", "0912345678", id="plus84-spaces"),
        pytest.param("0912.345.678", "0912345678", id="zero-dots"),
        pytest.param("84912345678", "0912345678", id="84-bare"),
        pytest.param("0243-123-4567", "02431234567", id="landline-dashes"),
    ],
)
def test_normalize_phone(raw: str, expected: str) -> None:
    assert normalize_phone(raw) == expected


def test_normalize_account_keeps_digits_only() -> None:
    assert normalize_account("999 912-345.678") == "999912345678"


def test_mask_text_keeps_text_without_pii() -> None:
    assert mask_text("Xin chào", set()).text == "Xin chào"
