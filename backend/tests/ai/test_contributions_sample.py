"""Kiểm tra đóng góp giả lập cho bản đồ Ổ dịch (T-13D, D12).

- Bộ sinh `eval/gen/generate_contributions_sample.py`: xác định, hàng hợp lệ, phân bố thử được mọi
  tình huống của bản đồ (tính lại bằng đúng quy tắc đếm của API).
- Seeder `backend/scripts/seed_sample_contributions.py`: `--dry-run` không ghi, một transaction,
  một câu DELETE có điều kiện `is_sample = true`, INSERT tham số hóa, bỏ qua campaign thiếu.
Không cần DB thật: seeder được thử bằng kết nối giả.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from pydantic import SecretStr

from app.schemas.ai_enums import AudienceGroup, ScenarioFamily

REPO_ROOT = Path(__file__).resolve().parents[3]
GENERATOR_FILE = REPO_ROOT / "eval" / "gen" / "generate_contributions_sample.py"
SEEDER_FILE = REPO_ROOT / "backend" / "scripts" / "seed_sample_contributions.py"
SAMPLE_FILE = REPO_ROOT / "data" / "sample" / "outbreaks" / "contributions.sample.json"
CAMPAIGNS_FILE = REPO_ROOT / "data" / "sample" / "campaigns" / "campaigns.sample.json"
REGIONS_FILE = REPO_ROOT / "data" / "sample" / "geo" / "regions.json"

K = 5
PERIOD_DAYS: dict[str, int | None] = {"7d": 7, "30d": 30, "90d": 90, "all": None}
FIXED_NOW = datetime(2026, 12, 3, 9, 30, tzinfo=UTC)
ANCHOR_DAY = datetime(2026, 12, 3, tzinfo=UTC)


def _load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


gen = _load_module("generate_contributions_sample", GENERATOR_FILE)
seeder = _load_module("seed_sample_contributions", SEEDER_FILE)

CAMPAIGNS = json.loads(CAMPAIGNS_FILE.read_text(encoding="utf-8"))
CAMPAIGN_BY_ID = {c["id"]: c for c in CAMPAIGNS}
REGION_CODES = {r["code"] for r in json.loads(REGIONS_FILE.read_text(encoding="utf-8"))["regions"]}


def _generate(anchor: str = "now") -> list[dict[str, Any]]:
    return gen.generate_rows(
        gen.load_campaigns(CAMPAIGNS_FILE),
        gen.load_region_codes(REGIONS_FILE),
        anchor=anchor,
        now=FIXED_NOW,
    )


def _created(row: dict[str, Any]) -> datetime:
    return datetime.fromisoformat(row["created_at"])


def _distinct(
    rows: list[dict[str, Any]], campaign: str, region: str, period: str, ref: datetime
) -> int:
    """Số người báo cáo khác nhau theo đúng quy tắc đếm của API (D12)."""
    days = PERIOD_DAYS[period]
    since = None if days is None else ref - timedelta(days=days)
    return len(
        {
            r["reporter_hash"]
            for r in rows
            if r["campaign_id"] == campaign
            and r["region_code"] == region
            and r["status"] == "received"
            and r["stats_consent"]
            and r["is_sample"]
            and (since is None or _created(r) >= since)
        }
    )


def _cells(rows: list[dict[str, Any]]) -> set[tuple[str, str]]:
    return {(r["campaign_id"], r["region_code"]) for r in rows}


# --- Bộ sinh -------------------------------------------------------------------------------


def test_generator_is_deterministic() -> None:
    first = gen.render(_generate())
    second = gen.render(_generate())
    assert hashlib.sha256(first.encode()).hexdigest() == hashlib.sha256(second.encode()).hexdigest()


def test_generator_seed_changes_output() -> None:
    campaigns = gen.load_campaigns(CAMPAIGNS_FILE)
    regions = gen.load_region_codes(REGIONS_FILE)
    a = gen.generate_rows(campaigns, regions, seed=1)
    b = gen.generate_rows(campaigns, regions, seed=2)
    assert gen.render(a) != gen.render(b)


def test_main_writes_identical_bytes_twice(tmp_path: Path) -> None:
    out_a, out_b = tmp_path / "a.json", tmp_path / "b.json"
    assert gen.main(["--out", str(out_a), "--anchor", "campaign"]) == 0
    assert gen.main(["--out", str(out_b), "--anchor", "campaign"]) == 0
    assert out_a.read_bytes() == out_b.read_bytes()


def test_committed_file_matches_generator_default() -> None:
    expected = gen.render(
        gen.generate_rows(gen.load_campaigns(CAMPAIGNS_FILE), gen.load_region_codes(REGIONS_FILE))
    )
    assert SAMPLE_FILE.read_text(encoding="utf-8") == expected, (
        "contributions.sample.json lệch bộ sinh: chạy lại eval/gen/generate_contributions_sample.py"
    )


@pytest.mark.parametrize("anchor", ["now", "campaign"])
def test_every_row_is_valid(anchor: str) -> None:
    rows = _generate(anchor)
    assert rows
    valid_hashes = {
        hashlib.sha256(f"sample-reporter-{n}".encode()).hexdigest() for n in range(1, len(rows) + 1)
    }
    for row in rows:
        assert set(row) == {
            "campaign_id",
            "region_code",
            "reporter_hash",
            "created_at",
            "audience_group",
            "scenario_family",
            "masked_summary",
            "status",
            "stats_consent",
            "is_sample",
        }, "không được có report_id hay trường lạ"
        assert row["region_code"] in REGION_CODES
        assert row["campaign_id"] in CAMPAIGN_BY_ID
        assert re.fullmatch(r"[0-9a-f]{64}", row["reporter_hash"])
        assert row["reporter_hash"] in valid_hashes
        assert row["audience_group"] in {g.value for g in AudienceGroup}
        assert row["scenario_family"] in {f.value for f in ScenarioFamily}
        assert row["scenario_family"] == CAMPAIGN_BY_ID[row["campaign_id"]]["scenario_family"]
        assert row["status"] == "received"
        assert row["stats_consent"] is True
        assert row["is_sample"] is True
        assert _created(row).tzinfo is not None


def test_masked_summary_has_no_pii_and_is_marked_sample() -> None:
    for row in _generate():
        text = row["masked_summary"]
        assert "Dữ liệu mẫu" in text
        assert not re.search(r"\d", text), "không chứa chữ số (số điện thoại, tài khoản)"
        assert "@" not in text and "http" not in text.lower()
        assert len(text) <= 500


def test_each_reporter_belongs_to_one_cell_and_one_audience_set() -> None:
    cell_of: dict[str, tuple[str, str]] = {}
    for row in _generate():
        cell = (row["campaign_id"], row["region_code"])
        assert cell_of.setdefault(row["reporter_hash"], cell) == cell


def test_rows_are_sorted_and_within_expected_span() -> None:
    rows = _generate("now")
    keys = [(r["campaign_id"], r["region_code"], r["created_at"], r["reporter_hash"]) for r in rows]
    assert keys == sorted(keys)
    for row in rows:
        age = ANCHOR_DAY - _created(row)
        assert timedelta(0) < age <= timedelta(days=170)


def test_campaign_anchor_never_puts_rows_after_campaign_last_seen() -> None:
    for row in _generate("campaign"):
        assert _created(row) <= gen.campaign_anchor(CAMPAIGN_BY_ID[row["campaign_id"]])


def test_campaign_anchor_uses_last_timeline_day_in_vietnam_time() -> None:
    campaign = {"id": "x", "timeline": [{"date": "2026-11-10"}, {"date": "2026-10-01"}]}
    assert gen.campaign_anchor(campaign) == datetime(2026, 11, 9, 17, tzinfo=UTC)
    assert gen.campaign_anchor({"id": "x", "last_seen": "2026-11-20T00:00:00+07:00"}) == datetime(
        2026, 11, 19, 17, tzinfo=UTC
    )


def test_now_anchor_rounds_to_start_of_day() -> None:
    assert gen.now_anchor(FIXED_NOW) == ANCHOR_DAY


def test_now_anchor_shifts_dataset_by_translation_only() -> None:
    campaigns = gen.load_campaigns(CAMPAIGNS_FILE)
    regions = gen.load_region_codes(REGIONS_FILE)
    a = gen.generate_rows(campaigns, regions, anchor="now", now=FIXED_NOW)
    shift = timedelta(days=9)
    b = gen.generate_rows(campaigns, regions, anchor="now", now=FIXED_NOW + shift)
    assert len(a) == len(b)
    assert sorted(r["reporter_hash"] for r in a) == sorted(r["reporter_hash"] for r in b)
    by_key_a = sorted((r["reporter_hash"], _created(r)) for r in a)
    by_key_b = sorted((r["reporter_hash"], _created(r) - shift) for r in b)
    assert by_key_a == by_key_b


# --- Phân bố: thử được mọi tình huống của bản đồ ---------------------------------------------


@pytest.mark.parametrize("late_days", [0, 1, 2])
def test_distribution_covers_every_map_scenario(late_days: int) -> None:
    """Các tình huống phải đúng cả khi API chạy muộn hơn mốc neo tới hai ngày."""
    rows = _generate("now")
    ref = ANCHOR_DAY + timedelta(days=late_days)
    cells = _cells(rows)

    def counts(cell: tuple[str, str]) -> dict[str, int]:
        return {p: _distinct(rows, cell[0], cell[1], p, ref) for p in PERIOD_DAYS}

    table = {cell: counts(cell) for cell in cells}

    visible_everywhere = [c for c, n in table.items() if all(v >= K for v in n.values())]
    assert visible_everywhere, "cần ô hiện ở cả bốn kỳ"
    assert any(table[c]["7d"] >= 30 or table[c]["all"] >= 30 for c in visible_everywhere)

    hidden_never = [c for c, n in table.items() if 1 <= n["all"] < K]
    assert hidden_never, "cần ô ẩn có 1 đến 4 người báo cáo khác nhau"

    not_in_7d = [c for c, n in table.items() if n["7d"] < K and n["30d"] >= K and n["90d"] >= K]
    assert not_in_7d, "cần ô đủ ngưỡng ở 30d và 90d nhưng chưa đủ ở 7d"

    only_all = [c for c, n in table.items() if n["90d"] < K <= n["all"]]
    assert only_all, "cần ô chỉ đủ ngưỡng ở kỳ all"

    not_in_30d = [c for c, n in table.items() if n["30d"] < K <= n["90d"]]
    assert not_in_30d, "cần ô đủ ở 90d nhưng chưa đủ ở 30d"

    # Sát ngưỡng: đúng 5 người hiện, đúng 4 người ẩn.
    assert any(n["all"] == K for n in table.values())
    assert any(n["all"] == K - 1 for n in table.values())

    visible_by_campaign: dict[str, dict[str, int]] = defaultdict(
        lambda: dict.fromkeys(PERIOD_DAYS, 0)
    )
    for (campaign, _), n in table.items():
        for period, value in n.items():
            if value >= K:
                visible_by_campaign[campaign][period] += 1
    assert any(v["90d"] >= 10 for v in visible_by_campaign.values()), "cần campaign nhiều tỉnh hiện"

    near_empty = [
        campaign
        for campaign in CAMPAIGN_BY_ID
        if all(visible_by_campaign[campaign][p] == 0 for p in ("7d", "30d", "90d"))
        and sum(1 for c in cells if c[0] == campaign) >= 5
    ]
    assert near_empty, "cần campaign gần như toàn ô ẩn"
    assert all(visible_by_campaign[c]["all"] <= 1 for c in near_empty)


def test_hidden_cells_have_more_reports_than_reporters() -> None:
    rows = _generate("now")
    hidden_cells = 0
    for campaign, region in sorted(_cells(rows)):
        cell_rows = [r for r in rows if (r["campaign_id"], r["region_code"]) == (campaign, region)]
        reporters = {r["reporter_hash"] for r in cell_rows}
        if len(reporters) < K:
            hidden_cells += 1
            assert 1 <= len(reporters) <= K - 1
            assert len(cell_rows) > len(reporters)
    assert hidden_cells >= 8


def test_visible_cells_have_one_to_three_reports_per_reporter() -> None:
    rows = _generate("now")
    per_reporter: dict[str, int] = defaultdict(int)
    cell_size: dict[tuple[str, str], set[str]] = defaultdict(set)
    for r in rows:
        per_reporter[r["reporter_hash"]] += 1
        cell_size[(r["campaign_id"], r["region_code"])].add(r["reporter_hash"])
    visible = {h for people in cell_size.values() if len(people) >= K for h in people}
    assert visible
    assert max(per_reporter[h] for h in visible) <= 3
    assert any(per_reporter[h] >= 2 for h in visible), "cần người có nhiều lượt trong ô hiện"


def test_most_provinces_have_no_data() -> None:
    rows = _generate("now")
    cells = _cells(rows)
    assert len(cells) < 0.5 * len(CAMPAIGNS) * len(REGION_CODES)
    for campaign in CAMPAIGN_BY_ID:
        assert sum(1 for c in cells if c[0] == campaign) < len(REGION_CODES)


def test_all_campaigns_are_covered() -> None:
    assert {r["campaign_id"] for r in _generate("now")} == set(CAMPAIGN_BY_ID)


# --- Seeder ----------------------------------------------------------------------------------


class FakeCursor:
    def __init__(self, conn: FakeConn) -> None:
        self._conn = conn
        self.rowcount = -1
        self._result: list[tuple[Any, ...]] = []

    def __enter__(self) -> FakeCursor:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def execute(self, query: str, params: Any = None) -> None:
        self._conn.calls.append(("execute", query, params))
        if "FROM campaigns" in query:
            wanted = set(params[0])
            self._result = [(c,) for c in sorted(wanted & self._conn.known_campaigns)]
        elif query.startswith("DELETE"):
            self.rowcount = 7

    def executemany(self, query: str, params_seq: Any) -> None:
        self._conn.calls.append(("executemany", query, list(params_seq)))

    def fetchall(self) -> list[tuple[Any, ...]]:
        return self._result


class FakeConn:
    def __init__(self, known_campaigns: set[str]) -> None:
        self.known_campaigns = known_campaigns
        self.calls: list[tuple[str, str, Any]] = []

    def cursor(self) -> FakeCursor:
        return FakeCursor(self)


class FakePool:
    def __init__(self, known_campaigns: set[str]) -> None:
        self.conn = FakeConn(known_campaigns)
        self.opened = 0
        self.committed = 0
        self.rolled_back = 0

    def connection(self) -> FakePool:
        self.opened += 1
        return self

    def __enter__(self) -> FakeConn:
        return self.conn

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        if exc_type is None:
            self.committed += 1
        else:
            self.rolled_back += 1


@pytest.fixture(scope="module")
def sample_rows() -> list[Any]:
    return seeder.load_rows(SAMPLE_FILE)


def test_seeder_loads_committed_file(sample_rows: list[Any]) -> None:
    payload = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
    assert len(sample_rows) == len(payload) > 0
    assert all(row.is_sample and row.status == "received" for row in sample_rows)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("is_sample", False),
        ("stats_consent", False),
        ("status", "declined"),
        ("reporter_hash", "A" * 64),
        ("reporter_hash", "abc"),
        ("region_code", "99"),
        ("audience_group", "alien"),
        ("report_id", "00000000-0000-4000-8000-000000000000"),
    ],
)
def test_seeder_rejects_bad_rows(field: str, value: Any) -> None:
    payload = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))[:3]
    payload[1][field] = value
    with pytest.raises(seeder.SeedError, match="dòng 1"):
        seeder.parse_rows(payload, known_regions=REGION_CODES)


def test_seeder_rejects_empty_and_non_list() -> None:
    for bad in ([], {}, "x", None):
        with pytest.raises(seeder.SeedError):
            seeder.parse_rows(bad)


def test_dry_run_never_touches_database(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def _boom(*_a: object, **_k: object) -> None:
        raise AssertionError("dry-run không được mở kết nối DB")

    monkeypatch.setattr("app.core.db.get_sync_pool", _boom)
    monkeypatch.setattr("app.core.config.Settings", _boom)

    assert seeder.main(["--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "[dry-run]" in out and "Không ghi DB" in out
    assert "xac-minh-tai-khoan-online" in out and "7d:" in out and "all:" in out

    assert seeder.main(["--dry-run", "--anchor", "now"]) == 0
    assert "anchor=now" in capsys.readouterr().out


def test_file_and_anchor_are_mutually_exclusive() -> None:
    with pytest.raises(SystemExit):
        seeder.main(["--dry-run", "--file", str(SAMPLE_FILE), "--anchor", "now"])


def test_summary_matches_independent_count(sample_rows: list[Any]) -> None:
    ref = datetime(2026, 12, 3, tzinfo=UTC)
    summary = seeder.summarize(sample_rows, now=ref)
    raw = json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))
    cells = _cells(raw)
    assert summary["rows"] == len(raw)
    assert summary["cells"] == len(cells)
    for period in PERIOD_DAYS:
        visible = sum(1 for c in cells if _distinct(raw, c[0], c[1], period, ref) >= K)
        hidden = sum(1 for c in cells if 1 <= _distinct(raw, c[0], c[1], period, ref) < K)
        assert summary["totals"][period]["visible"] == visible
        assert summary["totals"][period]["hidden"] == hidden
        assert summary["totals"][period]["empty"] == len(cells) - visible - hidden


def test_core_issues_one_scoped_delete_and_parameterized_inserts(sample_rows: list[Any]) -> None:
    pool = FakePool({c["id"] for c in CAMPAIGNS})
    result = seeder.run_seed(pool, sample_rows)

    assert pool.opened == 1 and pool.committed == 1 and pool.rolled_back == 0
    calls = pool.conn.calls
    assert [c[0] for c in calls] == ["execute", "execute", "executemany"]

    select, delete, insert = calls
    assert select[1] == seeder.SELECT_CAMPAIGNS_SQL and "%s" in select[1]
    assert delete[1] == seeder.DELETE_SAMPLE_SQL
    assert re.fullmatch(r"DELETE FROM contributions WHERE is_sample = true", delete[1])
    assert delete[2] is None
    assert insert[1] == seeder.INSERT_SQL
    assert "INSERT INTO contributions" in insert[1]
    assert insert[1].count("%s") == 10
    params = insert[2]
    assert len(params) == len(sample_rows) == result.inserted
    for item in params:
        assert len(item) == 10
        assert item[0] == "received" and item[8] is True and item[9] is True
        assert isinstance(item[5], datetime)
    # Giá trị không được nhúng vào câu SQL.
    assert not any(row.reporter_hash in insert[1] for row in sample_rows[:20])
    assert result.deleted == 7 and result.skipped_campaigns == () and result.skipped_rows == 0

    statements = " ".join(c[1] for c in calls).upper()
    assert statements.count("DELETE") == 1
    assert "TRUNCATE" not in statements and "UPDATE" not in statements
    assert "IS_SAMPLE = FALSE" not in statements


def test_core_skips_campaigns_missing_from_database(sample_rows: list[Any]) -> None:
    missing = "ho-tro-hoan-tien-gia"
    pool = FakePool({c["id"] for c in CAMPAIGNS} - {missing})
    result = seeder.run_seed(pool, sample_rows)

    expected = sum(1 for row in sample_rows if row.campaign_id != missing)
    assert result.skipped_campaigns == (missing,)
    assert result.inserted == expected
    assert result.skipped_rows == len(sample_rows) - expected > 0
    inserted = pool.conn.calls[-1][2]
    assert all(item[6] != missing for item in inserted)


def test_core_deletes_nothing_when_no_campaign_exists(sample_rows: list[Any]) -> None:
    pool = FakePool(set())
    with pytest.raises(seeder.SeedError, match="load_campaign_seed"):
        seeder.run_seed(pool, sample_rows)
    assert pool.rolled_back == 1 and pool.committed == 0
    assert not any("DELETE" in c[1] for c in pool.conn.calls)
    assert not any(c[0] == "executemany" for c in pool.conn.calls)


def test_main_writes_through_pool_and_reports_skipped(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = "ho-tro-hoan-tien-gia"
    pool = FakePool({c["id"] for c in CAMPAIGNS} - {missing})
    monkeypatch.setattr(
        "app.core.config.Settings",
        lambda: SimpleNamespace(DATABASE_URL=SecretStr("postgresql://user:pw@db.example/x")),
    )
    monkeypatch.setattr("app.core.db.get_sync_pool", lambda _url: pool)

    assert seeder.main([]) == 0
    captured = capsys.readouterr()
    assert "Đã xóa 7 hàng mẫu cũ" in captured.out
    assert missing in captured.err
    assert "pw@" not in captured.out + captured.err
    assert pool.committed == 1


def test_main_fails_cleanly_without_database_url(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("app.core.config.Settings", lambda: SimpleNamespace(DATABASE_URL=None))
    assert seeder.main([]) == 2
    assert "DATABASE_URL" in capsys.readouterr().err
