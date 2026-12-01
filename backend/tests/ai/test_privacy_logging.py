"""Test bộ lọc log an toàn `safe_log_fields` (B-07, kiro.md §13).

Log chỉ được chứa report_id, mã trạng thái, thời lượng và tên provider.
Không log nội dung người dùng, OCR hay giá trị tra cứu.
"""

import pytest

from app.ai.privacy.pii import safe_log_fields

REPORT_ID = "3f2b8c1e-6a4d-4f5e-9b7a-1c2d3e4f5a6b"


def test_safe_log_fields_returns_only_listed_keys() -> None:
    fields = safe_log_fields(
        report_id=REPORT_ID,
        status="completed",
        duration_ms=123.4,
        provider="openrouter",
    )
    assert fields == {
        "report_id": REPORT_ID,
        "status": "completed",
        "duration_ms": 123,
        "provider": "openrouter",
    }


def test_safe_log_fields_omits_missing_values() -> None:
    assert safe_log_fields(report_id=REPORT_ID) == {"report_id": REPORT_ID}
    assert safe_log_fields() == {}


def test_safe_log_fields_rejects_unlisted_argument() -> None:
    with pytest.raises(TypeError):
        safe_log_fields(text="Gọi 0912345678")  # type: ignore[call-arg]


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("0912345678", id="phone-as-report-id"),
        pytest.param("Gọi 0912345678", id="sentence-as-report-id"),
        pytest.param(REPORT_ID.upper(), id="uppercase-uuid"),
    ],
)
def test_report_id_must_be_canonical_uuid(value: str) -> None:
    with pytest.raises(ValueError):
        safe_log_fields(report_id=value)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("bad status", id="space"),
        pytest.param("Gọi 0912345678", id="vietnamese-sentence"),
        pytest.param("completed;DROP", id="symbols"),
    ],
)
def test_status_must_be_plain_token(value: str) -> None:
    with pytest.raises(ValueError):
        safe_log_fields(status=value)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("0912345678", id="phone-as-provider"),
        pytest.param("a@b.example", id="email-as-provider"),
        pytest.param("Open Router", id="space"),
    ],
)
def test_provider_must_be_plain_name(value: str) -> None:
    with pytest.raises(ValueError):
        safe_log_fields(provider=value)


@pytest.mark.parametrize(
    "value",
    [
        pytest.param(-1.0, id="negative"),
        pytest.param(float("nan"), id="nan"),
        pytest.param(float("inf"), id="infinite"),
    ],
)
def test_duration_must_be_finite_and_non_negative(value: float) -> None:
    with pytest.raises(ValueError):
        safe_log_fields(duration_ms=value)


def test_output_contains_no_free_text_values() -> None:
    fields = safe_log_fields(report_id=REPORT_ID, status="failed", duration_ms=5, provider="stub")
    assert all(isinstance(v, str | int) for v in fields.values())
    assert set(fields) <= {"report_id", "status", "duration_ms", "provider"}
