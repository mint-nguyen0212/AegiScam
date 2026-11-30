"""Xóa report hết hạn và ảnh của chúng (retention 30 ngày, D7, DATA_SCHEMA.md mục 5.1).

Thứ tự xử lý cho mỗi report: xóa file trong Storage trước, rồi mới xóa dòng trong DB. Nếu xóa
file lỗi, dòng DB còn nguyên và lần chạy sau thử lại. Bản ghi `contributions` không bị xóa vì
đã chứa dữ liệu che PII (DB đặt report_id = NULL).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from app.repositories.reports import ExpiredReport


class ExpiredReportStore(Protocol):
    async def list_expired(self, now: datetime, limit: int) -> list[ExpiredReport]: ...

    async def delete_report(self, report_id: str) -> None: ...


class ObjectRemover(Protocol):
    async def delete_many(self, paths: list[str]) -> None: ...


@dataclass(frozen=True)
class PurgeResult:
    reports: int
    files: int
    dry_run: bool


async def purge_expired_reports(
    store: ExpiredReportStore,
    storage: ObjectRemover,
    *,
    now: datetime,
    batch_size: int = 100,
    dry_run: bool = False,
) -> PurgeResult:
    """Xóa mọi report có expires_at < now. dry_run chỉ đếm lô đầu tiên, không xóa gì."""
    if batch_size < 1:
        raise ValueError("batch_size phải lớn hơn 0")

    if dry_run:
        batch = await store.list_expired(now, batch_size)
        return PurgeResult(
            reports=len(batch),
            files=sum(len(item.storage_paths) for item in batch),
            dry_run=True,
        )

    reports = 0
    files = 0
    seen: set[str] = set()
    while True:
        batch = await store.list_expired(now, batch_size)
        if not batch:
            break
        for item in batch:
            # Nếu cùng một report quay lại sau khi đã xóa, việc xóa DB không có tác dụng.
            # Dừng để tránh vòng lặp vô hạn.
            if item.report_id in seen:
                raise RuntimeError("report đã xóa vẫn còn trong danh sách hết hạn")
            seen.add(item.report_id)
            await storage.delete_many(item.storage_paths)
            await store.delete_report(item.report_id)
            reports += 1
            files += len(item.storage_paths)
    return PurgeResult(reports=reports, files=files, dry_run=False)
