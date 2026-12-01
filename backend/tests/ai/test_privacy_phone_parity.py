"""Đối chiếu chuẩn hóa điện thoại và tài khoản của B-07 với T-06, và che số theo nhiều định dạng."""

import pytest

from app.ai.privacy.pii import mask_text, normalize_account, normalize_phone
from app.services.normalizers import EntityFormatError
from app.services.normalizers import normalize_bank_account as t6_account
from app.services.normalizers import normalize_phone as t6_phone

VALID_PHONE_FORMS = [
    "+84 912 345 678",
    "0084 912 345 678",
    "+84 (0) 912 345 678",
    "(+84) 912345678",
    "0912.345.678",
    "0912-345-678",
    "84912345678",
    "+84 912345678",
    "0912345678",
    "０９１２３４５６７８",
]


@pytest.mark.parametrize("raw", VALID_PHONE_FORMS)
def test_normalize_phone_matches_t06(raw: str) -> None:
    assert normalize_phone(raw) == t6_phone(raw) == "0912345678"


def test_invalid_phone_returns_empty_string() -> None:
    assert normalize_phone("0912a345678") == ""
    with pytest.raises(EntityFormatError):
        t6_phone("0912a345678")


@pytest.mark.parametrize("raw", ["999912345678", "9999 1234 5678", "9999-1234-5678"])
def test_normalize_account_matches_t06_for_valid_values(raw: str) -> None:
    assert normalize_account(raw) == t6_account(raw) == "999912345678"


@pytest.mark.parametrize("raw", VALID_PHONE_FORMS)
def test_phone_is_masked_when_not_suspect(raw: str) -> None:
    out = mask_text(f"Gọi {raw} ngay", frozenset())
    assert out.redactions == ("[PHONE]",)
    assert out.text == "Gọi [PHONE] ngay"


@pytest.mark.parametrize("raw", VALID_PHONE_FORMS[:4])
def test_suspect_phone_is_kept_in_every_format(raw: str) -> None:
    out = mask_text(f"Số lừa đảo {raw} gọi tới", frozenset({"0912345678"}))
    assert raw in out.text
    assert out.redactions == ()


def test_keep_empty_string_never_matches() -> None:
    out = mask_text("Gọi 0912a345678 ngay", frozenset({""}))
    assert out.redactions == ()
