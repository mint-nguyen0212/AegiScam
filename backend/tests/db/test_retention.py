"""Dọn report hết hạn: thứ tự xóa Storage trước DB, dry-run, lặp theo lô, chặn vòng lặp."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.repositories.reports import ExpiredReport
from app.services.retention import purge_expired_reports

NOW = datetime(2026, 12, 1, tzinfo=UTC)


class FakeStore:
    def __init__(self, items: list[ExpiredReport], log: list[str]) -> None:
        self._items = list(items)
        self._log = log

    async def list_expired(self, now: datetime, limit: int) -> list[ExpiredReport]:
        assert now == NOW
        return self._items[:limit]

    async def delete_report(self, report_id: str) -> None:
        self._log.append(f"db:{report_id}")
        self._items = [i for i in self._items if i.report_id != report_id]


class FakeStorage:
    def __init__(self, log: list[str], fail: bool = False) -> None:
        self._log = log
        self._fail = fail
        self.deleted: list[str] = []

    async def delete_many(self, paths: list[str]) -> None:
        if self._fail:
            raise OSError("storage down")
        self._log.append(f"storage:{','.join(paths)}")
        self.deleted.extend(paths)


def _item(rid: str, paths: list[str]) -> ExpiredReport:
    return ExpiredReport(report_id=rid, storage_paths=paths)


async def test_storage_is_deleted_before_database_row() -> None:
    log: list[str] = []
    store = FakeStore([_item("r1", ["r1/a.png"])], log)
    storage = FakeStorage(log)

    result = await purge_expired_reports(store, storage, now=NOW)

    assert log == ["storage:r1/a.png", "db:r1"]
    assert result.reports == 1
    assert result.files == 1
    assert result.dry_run is False


async def test_storage_failure_keeps_database_row_for_retry() -> None:
    log: list[str] = []
    store = FakeStore([_item("r1", ["r1/a.png"])], log)
    storage = FakeStorage(log, fail=True)

    with pytest.raises(OSError):
        await purge_expired_reports(store, storage, now=NOW)

    assert not any(entry.startswith("db:") for entry in log)


async def test_dry_run_deletes_nothing() -> None:
    log: list[str] = []
    store = FakeStore([_item("r1", ["r1/a.png", "r1/b.png"]), _item("r2", [])], log)
    storage = FakeStorage(log)

    result = await purge_expired_reports(store, storage, now=NOW, dry_run=True)

    assert log == []
    assert storage.deleted == []
    assert result.reports == 2
    assert result.files == 2
    assert result.dry_run is True


async def test_processes_all_batches_until_empty() -> None:
    log: list[str] = []
    items = [_item(f"r{i}", [f"r{i}/a.png"]) for i in range(5)]
    store = FakeStore(items, log)
    storage = FakeStorage(log)

    result = await purge_expired_reports(store, storage, now=NOW, batch_size=2)

    assert result.reports == 5
    assert sorted(storage.deleted) == [f"r{i}/a.png" for i in range(5)]


async def test_report_without_images_only_deletes_row() -> None:
    log: list[str] = []
    store = FakeStore([_item("r1", [])], log)
    storage = FakeStorage(log)

    result = await purge_expired_reports(store, storage, now=NOW)

    assert log == ["storage:", "db:r1"]
    assert result.files == 0


async def test_stuck_report_raises_instead_of_looping() -> None:
    class StuckStore(FakeStore):
        async def delete_report(self, report_id: str) -> None:
            return None  # DB không xóa được dòng nào

    log: list[str] = []
    store = StuckStore([_item("r1", ["r1/a.png"])], log)
    with pytest.raises(RuntimeError, match="vẫn còn"):
        await purge_expired_reports(store, FakeStorage(log), now=NOW)


async def test_batch_size_must_be_positive() -> None:
    with pytest.raises(ValueError):
        await purge_expired_reports(FakeStore([], []), FakeStorage([]), now=NOW, batch_size=0)
