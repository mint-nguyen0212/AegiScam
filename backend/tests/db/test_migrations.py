"""Runner migration: thứ tự, tên file, idempotent, dry-run không ghi gì. Dùng kết nối giả."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

import pytest

from app.services.migrations import apply_migrations, discover_migrations

REPO_MIGRATIONS = Path(__file__).resolve().parents[2] / "sql" / "migrations"


class _Cursor:
    def __init__(self, rows: list[tuple]) -> None:
        self._rows = rows

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)


class FakeConn:
    def __init__(self, applied: set[str] | None = None, table_exists: bool = True) -> None:
        self.applied = set(applied or set())
        self.table_exists = table_exists
        self.calls: list[tuple[str, object]] = []

    def execute(self, query: str, params=None):
        self.calls.append((query, params))
        if "to_regclass" in query:
            return _Cursor([(self.table_exists,)])
        if query.strip().startswith("SELECT filename FROM schema_migrations"):
            return _Cursor([(name,) for name in sorted(self.applied)])
        if query.strip().startswith("SELECT 1 FROM schema_migrations"):
            return _Cursor([(1,)] if params and params[0] in self.applied else [])
        if query.strip().startswith("INSERT INTO schema_migrations"):
            self.applied.add(params[0])
            return _Cursor([])
        return _Cursor([])

    @contextmanager
    def transaction(self):
        yield self

    def ddl_statements(self) -> list[str]:
        """SQL không phải truy vấn kiểm tra trạng thái: đây là các câu thay đổi schema."""
        skip = ("to_regclass", "SELECT", "INSERT INTO schema_migrations", "CREATE TABLE IF NOT")
        return [
            q for q, _ in self.calls if not q.strip().startswith(skip) and "pg_advisory" not in q
        ]


def _write(directory: Path, name: str, body: str = "SELECT 1;") -> None:
    (directory / name).write_text(body, encoding="utf-8")


def test_discover_sorts_by_name(tmp_path: Path) -> None:
    _write(tmp_path, "202611301200_b.sql")
    _write(tmp_path, "202611271000_a.sql")
    names = [p.name for p in discover_migrations(tmp_path)]
    assert names == ["202611271000_a.sql", "202611301200_b.sql"]


@pytest.mark.parametrize(
    "bad_name",
    ["init.sql", "2026113012_init.sql", "202611301200-init.sql", "202611301200_Init.sql"],
)
def test_discover_rejects_invalid_names(tmp_path: Path, bad_name: str) -> None:
    _write(tmp_path, bad_name)
    with pytest.raises(ValueError, match="không đúng mẫu"):
        discover_migrations(tmp_path)


def test_discover_rejects_duplicate_timestamp(tmp_path: Path) -> None:
    _write(tmp_path, "202611301200_a.sql")
    _write(tmp_path, "202611301200_b.sql")
    with pytest.raises(ValueError, match="trùng timestamp"):
        discover_migrations(tmp_path)


def test_repo_migration_directory_is_valid_and_ordered() -> None:
    files = discover_migrations(REPO_MIGRATIONS)
    assert [p.name for p in files] == [
        "202611301200_init.sql",
        "202611301230_ai_controls.sql",
        "202611302345_contributions_received.sql",
        "202612011430_campaign_embeddings.sql",
        "202612021500_contributions_campaign_stats.sql",
    ]


def test_dry_run_reads_only_and_lists_pending(tmp_path: Path) -> None:
    _write(tmp_path, "202611271000_a.sql", "CREATE TABLE a (id int);")
    _write(tmp_path, "202611301200_b.sql", "CREATE TABLE b (id int);")
    conn = FakeConn(applied={"202611271000_a.sql"})

    names = apply_migrations(conn, tmp_path, dry_run=True)

    assert names == ["202611301200_b.sql"]
    assert conn.ddl_statements() == []
    assert conn.applied == {"202611271000_a.sql"}


def test_apply_runs_pending_and_records_them(tmp_path: Path) -> None:
    _write(tmp_path, "202611271000_a.sql", "CREATE TABLE a (id int);")
    _write(tmp_path, "202611301200_b.sql", "CREATE TABLE b (id int);")
    conn = FakeConn()

    names = apply_migrations(conn, tmp_path)

    assert names == ["202611271000_a.sql", "202611301200_b.sql"]
    ddl = conn.ddl_statements()
    assert "CREATE TABLE a (id int);" in ddl
    assert "CREATE TABLE b (id int);" in ddl
    assert conn.applied == {"202611271000_a.sql", "202611301200_b.sql"}


def test_apply_is_idempotent(tmp_path: Path) -> None:
    _write(tmp_path, "202611271000_a.sql", "CREATE TABLE a (id int);")
    conn = FakeConn(applied={"202611271000_a.sql"})

    names = apply_migrations(conn, tmp_path)

    assert names == []
    assert "CREATE TABLE a (id int);" not in conn.ddl_statements()


def test_apply_skips_already_applied_inside_transaction(tmp_path: Path) -> None:
    # Hai tiến trình có thể cùng qua bước kiểm tra. Kiểm tra lại trong transaction có khóa.
    _write(tmp_path, "202611271000_a.sql", "CREATE TABLE a (id int);")
    conn = FakeConn(applied=set())
    original = conn.execute

    def racing_execute(query: str, params=None):
        if query.strip().startswith("SELECT 1 FROM schema_migrations"):
            conn.applied.add("202611271000_a.sql")  # tiến trình khác vừa ghi xong
        return original(query, params)

    conn.execute = racing_execute  # type: ignore[method-assign]
    names = apply_migrations(conn, tmp_path)

    assert names == []
    assert "CREATE TABLE a (id int);" not in conn.ddl_statements()
