"""Lưu và đọc ảnh bằng chứng trong bucket Supabase Storage (private, kiro.md §13).

Đường dẫn object: `{report_id}/{evidence_id}.{ext}`. Cả hai thành phần đều là UUID, nên không
có ký tự lạ hay đường dẫn tương đối. SDK `supabase` chạy đồng bộ, nên mọi lời gọi được đẩy sang
thread để không chặn event loop.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Sequence
from typing import Any

# Chỉ chấp nhận các MIME đã duyệt (D6). Kiểm tra magic bytes là việc của T-05.
EVIDENCE_EXTENSIONS: dict[str, str] = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}


def build_object_path(report_id: str, evidence_id: str, mime: str) -> str:
    """Tạo đường dẫn object an toàn. Báo lỗi nếu id không phải UUID hoặc MIME không được hỗ trợ."""
    try:
        report_uuid = uuid.UUID(report_id)
        evidence_uuid = uuid.UUID(evidence_id)
    except (ValueError, TypeError) as exc:
        raise ValueError("report_id và evidence_id phải là UUID") from exc
    ext = EVIDENCE_EXTENSIONS.get(mime)
    if ext is None:
        raise ValueError(f"MIME không được hỗ trợ cho bằng chứng: {mime}")
    return f"{report_uuid}/{evidence_uuid}.{ext}"


def ensure_private_bucket(client: Any, bucket: str) -> str:
    """Tạo bucket private nếu chưa có. Trả "created" hoặc "exists". Idempotent.

    Báo lỗi nếu bucket đã tồn tại nhưng đang public, vì ảnh bằng chứng không được công khai.
    Hàm này đồng bộ, dùng trong scripts/ensure_bucket.py.
    """
    from storage3.exceptions import StorageApiError

    storage = client.storage
    try:
        existing = storage.get_bucket(bucket)
    except StorageApiError:
        storage.create_bucket(bucket, options={"public": False})
        return "created"
    if existing.public:
        raise RuntimeError(f"bucket {bucket} đang ở chế độ public, phải đặt private")
    return "exists"


def _signed_url_from(response: Any) -> str:
    # storage3 trả khóa `signedURL` ở bản cũ và `signedUrl` ở bản mới. Nhận cả hai.
    url = response.get("signedURL") or response.get("signedUrl")
    if not url:
        raise RuntimeError("Storage không trả signed URL")
    return str(url)


class EvidenceStorage:
    """Bọc client Supabase Storage cho ảnh bằng chứng.

    `client` là đối tượng có `storage.from_(bucket)` (client của supabase-py). Test truyền bản giả.
    """

    def __init__(self, client: Any, bucket: str, default_ttl_seconds: int) -> None:
        self._client = client
        self._bucket_name = bucket
        self._default_ttl = default_ttl_seconds

    def _bucket(self) -> Any:
        return self._client.storage.from_(self._bucket_name)

    async def upload_evidence(
        self, report_id: str, evidence_id: str, data: bytes, mime: str
    ) -> str:
        if not data:
            raise ValueError("không có dữ liệu để tải lên")
        path = build_object_path(report_id, evidence_id, mime)
        # upsert=false: không ghi đè object đã có, tránh thay ảnh của report khác.
        options = {"content-type": mime, "upsert": "false"}
        await asyncio.to_thread(self._bucket().upload, path, data, options)
        return path

    async def download(self, path: str) -> bytes:
        return await asyncio.to_thread(self._bucket().download, path)

    async def signed_url(self, path: str, ttl_seconds: int | None = None) -> str:
        ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
        if ttl < 1:
            raise ValueError("ttl phải lớn hơn 0")
        response = await asyncio.to_thread(self._bucket().create_signed_url, path, ttl)
        return _signed_url_from(response)

    async def delete_many(self, paths: Sequence[str]) -> None:
        if not paths:
            return
        await asyncio.to_thread(self._bucket().remove, list(paths))
