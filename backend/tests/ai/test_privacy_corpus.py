"""Chạy `mask_text` trên toàn bộ tập dev và test giả lập (B-07 tiêu chí hoàn thành).

Với mỗi mẫu:
- Entity `suspect` (phone, bank_account) phải còn nguyên trong đầu ra, để tra cứu Blocklist chạy.
- Tập giả lập chỉ chứa PII là entity `suspect`, nên không span nào được che (`redactions` rỗng).
  Nghĩa là mọi chuỗi khớp regex PII đều là entity được giữ.
- Entity `other` không được lọt ra đầu ra (hiện tập giả lập không có entity `other` loại PII).
- Đầu ra đã che chạy lại không sinh nhãn nào (idempotent).
"""

import json
from pathlib import Path

import pytest

from app.ai.privacy.pii import mask_text, normalize_account, normalize_phone

EVAL_DIR = Path(__file__).resolve().parents[3] / "data" / "sample" / "eval"
PII_TYPES = {"phone", "bank_account"}


def _load_rows() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for split in ("dev", "test"):
        path = EVAL_DIR / split / f"{split}.jsonl"
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _normalize(entity_type: str, value: str) -> str:
    return normalize_phone(value) if entity_type == "phone" else normalize_account(value)


ROWS = _load_rows()


@pytest.mark.parametrize("row", ROWS, ids=[str(r["sample_id"]) for r in ROWS])
def test_mask_text_on_sample_corpus(row: dict[str, object]) -> None:
    text = row.get("text")
    if not isinstance(text, str) or not text:
        pytest.skip("mẫu không có văn bản")

    entities = row.get("expected_entities") or []
    assert isinstance(entities, list)
    keep: set[str] = set()
    suspect_raw: list[str] = []
    other_raw: list[str] = []
    for entity in entities:
        assert isinstance(entity, dict)
        entity_type = str(entity["type"])
        if entity_type not in PII_TYPES:
            continue
        value = str(entity["value"])
        if entity["role"] == "suspect":
            keep.add(_normalize(entity_type, value))
            suspect_raw.append(value)
        else:
            other_raw.append(value)

    result = mask_text(text, keep)

    for raw in suspect_raw:
        assert raw in result.text, f"entity suspect bị che nhầm: {raw}"
    for raw in other_raw:
        assert raw not in result.text, f"entity other lọt ra đầu ra: {raw}"
    assert result.redactions == (), f"span bị che ngoài dự kiến: {result.redactions}"

    again = mask_text(result.text, keep)
    assert again.redactions == ()
    assert again.text == result.text
