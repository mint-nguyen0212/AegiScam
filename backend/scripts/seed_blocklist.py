"""Nạp dữ liệu mẫu Blocklist vào Postgres (T-06). Idempotent: chạy lại chỉ cập nhật dòng đã có.

Cách dùng (cwd là thư mục repo):
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\seed_blocklist.py --dry-run
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\seed_blocklist.py

Nguồn: data/sample/campaigns/blocklist_entities.sample.json. Nếu không có thì dùng
data/sample/blocklist/min_seed.json. Mỗi dòng có is_sample=true, được chuẩn hóa trước khi ghi.
Campaign chưa có trong bảng campaigns thì campaign_id đặt NULL và có cảnh báo. Chạy lại sau khi
nạp campaign để nối lại liên kết. Chạy có ghi DB cần `DATABASE_URL` trong backend/.env.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections.abc import Iterable, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from pydantic import ValidationError  # noqa: E402

from app.repositories.blocklist import SeedBlocklistRow  # noqa: E402
from app.schemas.ai_enums import BlocklistStatus, EntityType  # noqa: E402
from app.services.normalizers import EntityFormatError, normalize_entity  # noqa: E402

SAMPLE_CANDIDATES = (
    REPO_DIR / "data" / "sample" / "campaigns" / "blocklist_entities.sample.json",
    REPO_DIR / "data" / "sample" / "blocklist" / "min_seed.json",
)
_LOADABLE_STATUSES = frozenset({BlocklistStatus.REPORTED, BlocklistStatus.PENDING_VERIFICATION})


class SeedError(ValueError):
    """Dữ liệu nguồn sai. Thông báo chỉ ghi vị trí dòng và mã lỗi, không ghi giá trị."""


def find_source(candidates: Sequence[Path]) -> Path:
    for path in candidates:
        if path.is_file():
            return path
    raise SeedError("Không tìm thấy file dữ liệu mẫu Blocklist.")


def _parse_time(value: Any, index: int, field: str) -> datetime | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise SeedError(f"dòng {index}: {field} phải là chuỗi thời gian ISO 8601")
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise SeedError(f"dòng {index}: {field} sai định dạng thời gian") from exc


def _row_from_item(item: Any, index: int) -> SeedBlocklistRow:
    if not isinstance(item, dict):
        raise SeedError(f"dòng {index}: không phải object")
    if item.get("is_sample") is not True:
        raise SeedError(f"dòng {index}: thiếu is_sample=true")
    try:
        status = BlocklistStatus(item.get("status"))
    except ValueError as exc:
        raise SeedError(f"dòng {index}: status không hợp lệ") from exc
    if status not in _LOADABLE_STATUSES:
        raise SeedError(f"dòng {index}: chỉ nạp reported hoặc pending_verification")
    try:
        source_type = EntityType(item.get("type"))
    except ValueError as exc:
        raise SeedError(f"dòng {index}: type không hợp lệ") from exc
    raw_value = item.get("value")
    if not isinstance(raw_value, str):
        raise SeedError(f"dòng {index}: value phải là chuỗi")
    try:
        entity_type, normalized = normalize_entity(source_type, raw_value)
    except EntityFormatError as exc:
        raise SeedError(f"dòng {index}: {exc.code}") from exc

    campaign_id = item.get("campaign_id")
    if campaign_id is not None and not isinstance(campaign_id, str):
        raise SeedError(f"dòng {index}: campaign_id phải là chuỗi hoặc null")
    try:
        return SeedBlocklistRow(
            entity_type=entity_type,
            normalized_value=normalized,
            display_value=normalized,
            status=status,
            report_count=item.get("report_count", 0),
            first_reported_at=_parse_time(
                item.get("first_reported_at"), index, "first_reported_at"
            ),
            last_reported_at=_parse_time(item.get("last_reported_at"), index, "last_reported_at"),
            campaign_id=campaign_id,
            is_sample=True,
        )
    except ValidationError as exc:
        raise SeedError(f"dòng {index}: dữ liệu không hợp lệ ({exc.error_count()} lỗi)") from exc


def load_seed_rows(path: Path) -> list[SeedBlocklistRow]:
    """Đọc và kiểm tra toàn bộ file. Chỉ trả danh sách khi mọi dòng hợp lệ và không trùng khóa."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SeedError(f"Không đọc được {path.name} dưới dạng JSON hợp lệ.") from exc
    if not isinstance(data, list):
        raise SeedError(f"{path.name} phải là danh sách JSON.")

    rows: list[SeedBlocklistRow] = []
    seen: set[tuple[EntityType, str]] = set()
    for index, item in enumerate(data):
        row = _row_from_item(item, index)
        key = (row.entity_type, row.normalized_value)
        if key in seen:
            raise SeedError(f"dòng {index}: trùng khóa với một dòng trước đó")
        seen.add(key)
        rows.append(row)
    return rows


def attach_known_campaigns(
    rows: Sequence[SeedBlocklistRow], known: Iterable[str]
) -> tuple[list[SeedBlocklistRow], list[str]]:
    """Đặt campaign_id về NULL với các campaign chưa có trong DB (tránh vi phạm khóa ngoại).

    Trả về danh sách dòng đã sửa và danh sách campaign bị bỏ qua, đã sắp xếp.
    """
    known_set = set(known)
    missing = sorted({row.campaign_id for row in rows if row.campaign_id} - known_set)
    missing_set = set(missing)
    updated = [
        row.model_copy(update={"campaign_id": None}) if row.campaign_id in missing_set else row
        for row in rows
    ]
    return updated, missing


async def _seed(path: Path, dry_run: bool) -> int:
    rows = load_seed_rows(path)
    if dry_run:
        print(f"[dry-run] {len(rows)} dòng hợp lệ trong {path.name}. Không ghi DB.")
        return 0

    from app.core.config import Settings
    from app.core.db import get_sync_pool
    from app.repositories.blocklist import PgBlocklistRepository

    settings = Settings()
    if settings.DATABASE_URL is None:
        print("Thiếu DATABASE_URL trong backend/.env", file=sys.stderr)
        return 2
    repo = PgBlocklistRepository(get_sync_pool(settings.DATABASE_URL.get_secret_value()))
    known = await repo.existing_campaign_ids(row.campaign_id for row in rows if row.campaign_id)
    rows, missing = attach_known_campaigns(rows, known)
    count = await repo.upsert_entities(rows)
    print(f"Đã nạp {count} dòng Blocklist mẫu từ {path.name}.")
    if missing:
        print(
            f"Cảnh báo: {len(missing)} campaign chưa có trong bảng campaigns, "
            f"liên kết tạm để trống: {', '.join(missing)}. Chạy lại sau khi nạp campaign.",
            file=sys.stderr,
        )
    return 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Nạp dữ liệu mẫu Blocklist.")
    parser.add_argument("--dry-run", action="store_true", help="Kiểm tra file, không ghi DB.")
    args = parser.parse_args(argv)
    try:
        path = find_source(SAMPLE_CANDIDATES)
        return asyncio.run(_seed(path, args.dry_run))
    except SeedError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
