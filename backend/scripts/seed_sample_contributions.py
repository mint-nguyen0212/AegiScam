"""Nạp đóng góp giả lập cho bản đồ Ổ dịch vào bảng `contributions` (T-13D, D12). Idempotent.

Hàng mẫu có `is_sample = true` và đi qua CÙNG đường tổng hợp với dữ liệu thật. Mỗi lần chạy, trong
MỘT transaction: xóa mọi hàng `is_sample = true` rồi chèn lại toàn bộ. Không bao giờ đụng hàng
`is_sample = false`. Campaign chưa có trong bảng `campaigns` bị bỏ qua và được báo (tránh lỗi khóa
ngoại). Nếu không campaign nào có trong bảng thì không xóa gì và báo lỗi.

Nguồn mặc định: data/sample/outbreaks/contributions.sample.json (do
eval/gen/generate_contributions_sample.py sinh). `--anchor now|campaign` sinh lại trong bộ nhớ
(không ghi file) rồi nạp. Dùng `--anchor now` trước Techday để các kỳ 7d/30d/90d có số liệu.

Cách dùng (cwd là thư mục `backend`):
    .venv\\Scripts\\python.exe scripts\\seed_sample_contributions.py --dry-run
    .venv\\Scripts\\python.exe scripts\\seed_sample_contributions.py
    .venv\\Scripts\\python.exe scripts\\seed_sample_contributions.py --anchor now
Ghi DB cần `DATABASE_URL` (cấu hình sẵn của backend) và đã áp migration
202612021500_contributions_campaign_stats.sql cùng nạp campaign (load_campaign_seed.py).
`--dry-run` không mở kết nối DB.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Final, Literal, Protocol

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from pydantic import BaseModel, ConfigDict, Field, ValidationError  # noqa: E402

from app.ai.privacy.thresholds import MIN_REPORTERS  # noqa: E402
from app.schemas.ai_enums import AudienceGroup, ScenarioFamily  # noqa: E402

DEFAULT_FILE: Final = REPO_DIR / "data" / "sample" / "outbreaks" / "contributions.sample.json"
REGIONS_FILE: Final = REPO_DIR / "data" / "sample" / "geo" / "regions.json"
GENERATOR_FILE: Final = REPO_DIR / "eval" / "gen" / "generate_contributions_sample.py"

# Các kỳ của API tổng hợp: (tên, số ngày). `all` không giới hạn thời gian.
PERIODS: Final[tuple[tuple[str, int | None], ...]] = (
    ("7d", 7),
    ("30d", 30),
    ("90d", 90),
    ("all", None),
)

DELETE_SAMPLE_SQL: Final = "DELETE FROM contributions WHERE is_sample = true"
SELECT_CAMPAIGNS_SQL: Final = "SELECT id FROM campaigns WHERE id = ANY(%s)"
INSERT_SQL: Final = """
    INSERT INTO contributions (
        status, region_code, audience_group, masked_summary, scenario_family,
        created_at, campaign_id, reporter_hash, stats_consent, is_sample
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""


class SeedError(ValueError):
    """Dữ liệu nguồn hoặc môi trường sai. Thông điệp không echo nội dung các dòng."""


class SampleContribution(BaseModel):
    """Một hàng đóng góp mẫu. Chỉ nhận đúng hình dạng mà bộ sinh tạo ra."""

    model_config = ConfigDict(extra="forbid")

    campaign_id: str = Field(min_length=1)
    region_code: str = Field(pattern=r"^\d{2}$")
    reporter_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    created_at: datetime
    audience_group: AudienceGroup
    scenario_family: ScenarioFamily
    masked_summary: str = Field(min_length=1, max_length=500)
    status: Literal["received"]
    stats_consent: Literal[True]
    is_sample: Literal[True]


class _Cursor(Protocol):
    rowcount: int

    def execute(self, query: str, params: Any = None) -> Any: ...
    def executemany(self, query: str, params_seq: Sequence[Any]) -> Any: ...
    def fetchall(self) -> list[Any]: ...
    def __enter__(self) -> _Cursor: ...
    def __exit__(self, *exc: object) -> Any: ...


class _Connection(Protocol):
    def cursor(self) -> _Cursor: ...


class _Pool(Protocol):
    def connection(self) -> Any: ...


@dataclass(frozen=True)
class SeedResult:
    deleted: int
    inserted: int
    skipped_campaigns: tuple[str, ...]
    skipped_rows: int


def parse_rows(
    payload: object, *, known_regions: set[str] | None = None
) -> list[SampleContribution]:
    """Kiểm tra toàn bộ nội dung trước khi ghi. Lỗi chỉ ghi vị trí dòng và tên trường."""
    if not isinstance(payload, list) or not payload:
        raise SeedError("File đóng góp mẫu phải là một mảng JSON không rỗng.")
    rows: list[SampleContribution] = []
    for index, item in enumerate(payload):
        try:
            row = SampleContribution.model_validate(item)
        except ValidationError as exc:
            fields = sorted({".".join(str(p) for p in e["loc"]) or "dòng" for e in exc.errors()})
            raise SeedError(f"dòng {index}: không hợp lệ ở trường {', '.join(fields)}") from exc
        if row.created_at.tzinfo is None:
            raise SeedError(f"dòng {index}: created_at thiếu múi giờ")
        if known_regions is not None and row.region_code not in known_regions:
            raise SeedError(f"dòng {index}: region_code không có trong regions.json")
        rows.append(row)
    return rows


def _region_codes() -> set[str]:
    try:
        data = json.loads(REGIONS_FILE.read_text(encoding="utf-8"))
        return {item["code"] for item in data["regions"]}
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise SeedError("Không đọc được data/sample/geo/regions.json.") from exc


def load_rows(path: Path) -> list[SampleContribution]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SeedError(f"Không đọc được {path.name} dưới dạng JSON hợp lệ.") from exc
    return parse_rows(payload, known_regions=_region_codes())


def regenerate_rows(anchor: str) -> list[SampleContribution]:
    """Sinh lại trong bộ nhớ bằng bộ sinh (cùng seed mặc định). Không ghi file."""
    spec = importlib.util.spec_from_file_location("generate_contributions_sample", GENERATOR_FILE)
    if spec is None or spec.loader is None or not GENERATOR_FILE.is_file():
        raise SeedError("Không tìm thấy eval/gen/generate_contributions_sample.py.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        payload = module.generate_rows(
            module.load_campaigns(module.DEFAULT_CAMPAIGNS),
            module.load_region_codes(module.DEFAULT_REGIONS),
            anchor=anchor,
        )
    except (OSError, ValueError) as exc:
        raise SeedError(f"Không sinh lại được dữ liệu mẫu: {exc}") from exc
    return parse_rows(payload, known_regions=_region_codes())


def summarize(rows: Sequence[SampleContribution], *, now: datetime) -> dict[str, Any]:
    """Thống kê theo cùng quy tắc API: ô (campaign, tỉnh) có >= 5 người khác nhau thì hiện.

    Với mỗi kỳ, ô đã có dữ liệu ở đâu đó nhưng không có hàng nào trong kỳ tính là `empty`.
    """
    cells: dict[tuple[str, str], list[SampleContribution]] = {}
    for row in rows:
        cells.setdefault((row.campaign_id, row.region_code), []).append(row)

    per_campaign: dict[str, dict[str, dict[str, int]]] = {}
    for (campaign_id, _region), items in sorted(cells.items()):
        periods = per_campaign.setdefault(
            campaign_id, {name: {"visible": 0, "hidden": 0, "empty": 0} for name, _ in PERIODS}
        )
        for name, days in PERIODS:
            since = None if days is None else now - timedelta(days=days)
            people = {
                item.reporter_hash for item in items if since is None or item.created_at >= since
            }
            if len(people) >= MIN_REPORTERS:
                periods[name]["visible"] += 1
            elif people:
                periods[name]["hidden"] += 1
            else:
                periods[name]["empty"] += 1
    totals = {name: {"visible": 0, "hidden": 0, "empty": 0} for name, _ in PERIODS}
    for periods in per_campaign.values():
        for name, counts in periods.items():
            for key, value in counts.items():
                totals[name][key] += value
    return {
        "rows": len(rows),
        "campaigns": len(per_campaign),
        "regions": len({row.region_code for row in rows}),
        "cells": len(cells),
        "per_campaign": per_campaign,
        "totals": totals,
    }


def format_summary(summary: dict[str, Any]) -> list[str]:
    def line(counts: dict[str, dict[str, int]]) -> str:
        return " | ".join(
            f"{name}: hiện {c['visible']}, ẩn {c['hidden']}, trống {c['empty']}"
            for name, c in counts.items()
        )

    lines = [
        f"{summary['rows']} dòng, {summary['campaigns']} campaign, "
        f"{summary['regions']} tỉnh/thành, {summary['cells']} ô (campaign x tỉnh/thành).",
        f"Tổng các ô theo kỳ: {line(summary['totals'])}",
    ]
    for campaign_id, counts in summary["per_campaign"].items():
        lines.append(f"  {campaign_id}: {line(counts)}")
    return lines


def replace_sample_contributions(
    conn: _Connection, rows: Sequence[SampleContribution]
) -> SeedResult:
    """Thay toàn bộ hàng mẫu. Gọi trong một transaction do bên ngoài mở và commit.

    Chỉ có một câu DELETE, điều kiện cố định `is_sample = true`. Mọi giá trị đi qua tham số.
    """
    campaign_ids = sorted({row.campaign_id for row in rows})
    with conn.cursor() as cur:
        cur.execute(SELECT_CAMPAIGNS_SQL, (campaign_ids,))
        known = {record[0] for record in cur.fetchall()}
        usable = [row for row in rows if row.campaign_id in known]
        skipped = tuple(campaign_id for campaign_id in campaign_ids if campaign_id not in known)
        if not usable:
            raise SeedError(
                "Không campaign nào của dữ liệu mẫu có trong bảng campaigns. "
                "Chạy scripts/load_campaign_seed.py trước. Chưa xóa gì."
            )
        cur.execute(DELETE_SAMPLE_SQL)
        deleted = max(cur.rowcount, 0)
        cur.executemany(
            INSERT_SQL,
            [
                (
                    row.status,
                    row.region_code,
                    row.audience_group.value,
                    row.masked_summary,
                    row.scenario_family.value,
                    row.created_at,
                    row.campaign_id,
                    row.reporter_hash,
                    row.stats_consent,
                    row.is_sample,
                )
                for row in usable
            ],
        )
    return SeedResult(
        deleted=deleted,
        inserted=len(usable),
        skipped_campaigns=skipped,
        skipped_rows=len(rows) - len(usable),
    )


def run_seed(pool: _Pool, rows: Sequence[SampleContribution]) -> SeedResult:
    """Một kết nối, một transaction: commit khi thoát khối, rollback khi có lỗi."""
    with pool.connection() as conn:
        return replace_sample_contributions(conn, rows)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Nạp đóng góp giả lập cho bản đồ (idempotent).")
    parser.add_argument("--dry-run", action="store_true", help="Không ghi DB, chỉ in thống kê.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--file", type=Path, default=DEFAULT_FILE, help="File JSON nguồn.")
    source.add_argument(
        "--anchor",
        choices=("now", "campaign"),
        help="Sinh lại trong bộ nhớ theo mốc neo này thay vì đọc file.",
    )
    args = parser.parse_args(argv)

    try:
        if args.anchor is not None:
            rows = regenerate_rows(args.anchor)
            origin = f"sinh lại (anchor={args.anchor})"
        else:
            rows = load_rows(args.file)
            origin = args.file.name
        now = datetime.now(UTC)
        print(f"Nguồn: {origin}. Mốc đếm: {now:%Y-%m-%d %H:%M} UTC (như API tính theo now()).")
        for text in format_summary(summarize(rows, now=now)):
            print(text)
        if args.dry_run:
            print("[dry-run] Không ghi DB.")
            return 0

        from app.core.config import Settings
        from app.core.db import get_sync_pool

        settings = Settings()
        if settings.DATABASE_URL is None:
            print("Thiếu DATABASE_URL (cấu hình backend).", file=sys.stderr)
            return 2
        result = run_seed(get_sync_pool(settings.DATABASE_URL.get_secret_value()), rows)
    except SeedError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    print(f"Đã xóa {result.deleted} hàng mẫu cũ, chèn {result.inserted} hàng mẫu mới.")
    if result.skipped_campaigns:
        print(
            f"Cảnh báo: bỏ qua {result.skipped_rows} dòng của {len(result.skipped_campaigns)} "
            f"campaign chưa có trong bảng campaigns: {', '.join(result.skipped_campaigns)}.",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
