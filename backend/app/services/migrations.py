"""Áp dụng migration SQL theo thứ tự tên file, idempotent (kiro.md §9, T-04).

Tên file bắt buộc theo mẫu `YYYYMMDDHHMM_mo_ta.sql` (GITHUB_WORKFLOW.md mục 6). Thứ tự áp dụng
là thứ tự sắp xếp theo tên. Mỗi file chạy trong một transaction cùng với dòng ghi vào
`schema_migrations`, nên lỗi giữa chừng không để lại trạng thái nửa vời.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Protocol

MIGRATION_NAME_PATTERN = re.compile(r"^\d{12}_[a-z0-9]+(?:_[a-z0-9]+)*\.sql$")

# Khóa advisory để hai tiến trình migrate không chạy song song.
_ADVISORY_LOCK_KEY = "aegiscam_schema_migrations"

_CREATE_TRACKING_TABLE = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    filename    text PRIMARY KEY,
    applied_at  timestamptz NOT NULL DEFAULT now()
)
"""


class MigrationConnection(Protocol):
    """Tập con của psycopg.Connection mà runner dùng. Test có thể thay bằng bản giả."""

    def execute(self, query: str, params: Any = None) -> Any: ...

    def transaction(self) -> Any: ...


def discover_migrations(directory: Path) -> list[Path]:
    """Liệt kê file migration hợp lệ, sắp xếp theo tên.

    Tên sai mẫu hoặc trùng timestamp thì báo lỗi.
    """
    files = sorted(p for p in directory.glob("*.sql") if p.is_file())
    invalid = [p.name for p in files if not MIGRATION_NAME_PATTERN.match(p.name)]
    if invalid:
        raise ValueError(f"tên migration không đúng mẫu YYYYMMDDHHMM_mo_ta.sql: {invalid}")
    prefixes = [p.name.split("_", 1)[0] for p in files]
    duplicated = sorted({x for x in prefixes if prefixes.count(x) > 1})
    if duplicated:
        raise ValueError(f"trùng timestamp migration: {duplicated}")
    return files


def _applied_filenames(conn: MigrationConnection) -> set[str]:
    exists = conn.execute("SELECT to_regclass('public.schema_migrations') IS NOT NULL").fetchone()
    if not exists or not exists[0]:
        return set()
    rows = conn.execute("SELECT filename FROM schema_migrations").fetchall()
    return {row[0] for row in rows}


def pending_migrations(conn: MigrationConnection, files: Iterable[Path]) -> list[Path]:
    """Các file chưa có trong schema_migrations. Chỉ đọc, không ghi."""
    applied = _applied_filenames(conn)
    return [p for p in files if p.name not in applied]


def apply_migrations(
    conn: MigrationConnection,
    directory: Path,
    *,
    dry_run: bool = False,
) -> list[str]:
    """Áp dụng migration còn thiếu. Trả về danh sách tên file đã áp dụng (hoặc sẽ áp dụng).

    dry_run=True chỉ đọc trạng thái, không tạo bảng và không chạy SQL nào.
    """
    files = discover_migrations(directory)
    if dry_run:
        return [p.name for p in pending_migrations(conn, files)]

    with conn.transaction():
        conn.execute(_CREATE_TRACKING_TABLE)

    applied_now: list[str] = []
    for path in files:
        with conn.transaction():
            conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (_ADVISORY_LOCK_KEY,))
            already = conn.execute(
                "SELECT 1 FROM schema_migrations WHERE filename = %s", (path.name,)
            ).fetchone()
            if already:
                continue
            conn.execute(path.read_text(encoding="utf-8"))
            conn.execute("INSERT INTO schema_migrations (filename) VALUES (%s)", (path.name,))
        applied_now.append(path.name)
    return applied_now
