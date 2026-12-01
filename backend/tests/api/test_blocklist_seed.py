"""scripts/seed_blocklist.py: đọc và kiểm tra dữ liệu mẫu, từ chối dòng sai, nối campaign đã có."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from app.repositories.blocklist import SeedBlocklistRow
from app.schemas.ai_enums import BlocklistStatus, EntityType
from scripts.seed_blocklist import (
    SeedError,
    attach_known_campaigns,
    find_source,
    load_seed_rows,
)

REPO = Path(__file__).resolve().parents[3]
SAMPLE = REPO / "data" / "sample" / "campaigns" / "blocklist_entities.sample.json"


def _write(tmp_path: Path, items: Any) -> Path:
    path = tmp_path / "seed.json"
    path.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return path


def _item(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "type": "phone",
        "value": "0900000301",
        "status": "pending_verification",
        "campaign_id": None,
        "report_count": 2,
        "first_reported_at": "2026-10-01T07:45:00Z",
        "last_reported_at": "2026-10-05T16:20:00Z",
        "is_sample": True,
    }
    base.update(overrides)
    return base


def _row(value: str, campaign_id: str | None = None) -> SeedBlocklistRow:
    return SeedBlocklistRow(
        entity_type=EntityType.DOMAIN,
        normalized_value=value,
        display_value=value,
        status=BlocklistStatus.REPORTED,
        report_count=5,
        first_reported_at=None,
        last_reported_at=None,
        campaign_id=campaign_id,
        is_sample=True,
    )


# --- Dữ liệu mẫu thật (data/sample) ---------------------------------------


def test_sample_file_loads_every_row_marked_as_sample() -> None:
    raw = json.loads(SAMPLE.read_text(encoding="utf-8"))
    rows = load_seed_rows(SAMPLE)
    assert len(rows) == len(raw)
    assert all(row.is_sample is True for row in rows)


def test_sample_file_contains_only_loadable_statuses_and_types() -> None:
    rows = load_seed_rows(SAMPLE)
    statuses = {row.status for row in rows}
    assert statuses == {BlocklistStatus.REPORTED, BlocklistStatus.PENDING_VERIFICATION}
    assert {row.entity_type for row in rows} <= {
        EntityType.DOMAIN,
        EntityType.PHONE,
        EntityType.BANK_ACCOUNT,
    }


def test_sample_file_has_no_duplicate_keys() -> None:
    rows = load_seed_rows(SAMPLE)
    keys = [(row.entity_type, row.normalized_value) for row in rows]
    assert len(keys) == len(set(keys))


# --- Kiểm tra từng dòng ----------------------------------------------------


def test_invalid_value_stops_load_and_message_hides_raw_value(tmp_path: Path) -> None:
    path = _write(tmp_path, [_item(value="abc")])
    with pytest.raises(SeedError) as info:
        load_seed_rows(path)
    message = str(info.value)
    assert "dòng 0" in message
    assert "invalid_phone" in message
    assert "abc" not in message


def test_url_type_is_stored_as_normalized_domain(tmp_path: Path) -> None:
    path = _write(tmp_path, [_item(type="url", value="https://Congtac.example/x")])
    [row] = load_seed_rows(path)
    assert row.entity_type is EntityType.DOMAIN
    assert row.normalized_value == "congtac.example"
    assert row.display_value == "congtac.example"


def test_timestamps_are_parsed(tmp_path: Path) -> None:
    path = _write(tmp_path, [_item()])
    [row] = load_seed_rows(path)
    assert row.first_reported_at == datetime(2026, 10, 1, 7, 45, tzinfo=UTC)
    assert row.last_reported_at == datetime(2026, 10, 5, 16, 20, tzinfo=UTC)


@pytest.mark.parametrize(
    "overrides",
    [
        {"is_sample": False},
        {"is_sample": "true"},
        {"status": "no_report_found"},
        {"status": "approved"},
        {"type": "email"},
        {"value": None},
        {"report_count": -1},
        {"first_reported_at": "không phải ngày"},
        {"first_reported_at": 20261001},
    ],
)
def test_rejects_rows_that_break_seed_rules(tmp_path: Path, overrides: dict[str, Any]) -> None:
    path = _write(tmp_path, [_item(**overrides)])
    with pytest.raises(SeedError):
        load_seed_rows(path)


def test_rejects_item_that_is_not_an_object(tmp_path: Path) -> None:
    path = _write(tmp_path, [["0900000301"]])
    with pytest.raises(SeedError, match="không phải object"):
        load_seed_rows(path)


def test_rejects_file_that_is_not_a_list(tmp_path: Path) -> None:
    path = _write(tmp_path, {"items": []})
    with pytest.raises(SeedError, match="danh sách"):
        load_seed_rows(path)


def test_rejects_malformed_json(tmp_path: Path) -> None:
    path = tmp_path / "seed.json"
    path.write_text("[{", encoding="utf-8")
    with pytest.raises(SeedError):
        load_seed_rows(path)


def test_rejects_duplicate_key_across_url_and_domain(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        [
            _item(type="domain", value="congtac.example"),
            _item(type="url", value="https://CONGTAC.example/login"),
        ],
    )
    with pytest.raises(SeedError, match="trùng"):
        load_seed_rows(path)


# --- Nối campaign và chọn nguồn --------------------------------------------


def test_missing_campaign_link_is_cleared_and_reported() -> None:
    rows = [_row("a.example", "cv-a"), _row("b.example", None), _row("c.example", "cv-missing")]
    updated, missing = attach_known_campaigns(rows, known={"cv-a"})
    assert [row.campaign_id for row in updated] == ["cv-a", None, None]
    assert missing == ["cv-missing"]
    assert rows[2].campaign_id == "cv-missing"  # bản gốc không bị đổi


def test_no_missing_campaign_keeps_rows_unchanged() -> None:
    rows = [_row("a.example", "cv-a")]
    updated, missing = attach_known_campaigns(rows, known={"cv-a"})
    assert updated == rows
    assert missing == []


def test_find_source_returns_first_existing_candidate(tmp_path: Path) -> None:
    second = tmp_path / "min_seed.json"
    second.write_text("[]", encoding="utf-8")
    missing_first = tmp_path / "không-có.json"
    assert find_source([missing_first, second]) == second


def test_find_source_fails_when_no_candidate_exists(tmp_path: Path) -> None:
    with pytest.raises(SeedError):
        find_source([tmp_path / "a.json", tmp_path / "b.json"])
