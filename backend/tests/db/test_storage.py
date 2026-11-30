"""EvidenceStorage và ensure_private_bucket với client Storage giả. Không gọi mạng."""

from __future__ import annotations

from typing import Any

import pytest
from storage3.exceptions import StorageApiError

from app.services.storage import EvidenceStorage, build_object_path, ensure_private_bucket

RID = "5f0c8e2d-1b6a-4d97-8e34-9a2c7d6b0f15"
EID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"


class FakeBucket:
    def __init__(self, parent: FakeStorageClient) -> None:
        self._parent = parent

    def upload(self, path: str, file: bytes, options: dict[str, str]) -> dict[str, Any]:
        self._parent.uploads.append((path, file, options))
        return {"path": path}

    def download(self, path: str) -> bytes:
        return self._parent.objects[path]

    def create_signed_url(self, path: str, expires_in: int) -> dict[str, Any]:
        self._parent.signed.append((path, expires_in))
        return self._parent.signed_response

    def remove(self, paths: list[str]) -> list[dict[str, Any]]:
        self._parent.removed.append(list(paths))
        return []


class FakeStorageApi:
    def __init__(self, parent: FakeStorageClient) -> None:
        self._parent = parent

    def from_(self, bucket: str) -> FakeBucket:
        self._parent.bucket_names.append(bucket)
        return FakeBucket(self._parent)


class FakeStorageClient:
    def __init__(self) -> None:
        self.uploads: list[tuple[str, bytes, dict[str, str]]] = []
        self.objects: dict[str, bytes] = {}
        self.signed: list[tuple[str, int]] = []
        self.signed_response: dict[str, Any] = {"signedURL": "https://x/signed?token=t"}
        self.removed: list[list[str]] = []
        self.bucket_names: list[str] = []
        self.storage = FakeStorageApi(self)


def test_object_path_uses_uuid_and_extension() -> None:
    assert build_object_path(RID, EID, "image/jpeg") == f"{RID}/{EID}.jpg"
    assert build_object_path(RID, EID, "image/png") == f"{RID}/{EID}.png"
    assert build_object_path(RID, EID, "image/webp") == f"{RID}/{EID}.webp"


@pytest.mark.parametrize("bad_id", ["../etc/passwd", "abc", "", RID + "/../x"])
def test_object_path_rejects_non_uuid_ids(bad_id: str) -> None:
    with pytest.raises(ValueError, match="UUID"):
        build_object_path(bad_id, EID, "image/png")


def test_object_path_rejects_unknown_mime() -> None:
    with pytest.raises(ValueError, match="MIME"):
        build_object_path(RID, EID, "application/pdf")


async def test_upload_uses_private_bucket_and_no_overwrite() -> None:
    client = FakeStorageClient()
    storage = EvidenceStorage(client, "evidence", 300)

    path = await storage.upload_evidence(RID, EID, b"\x89PNG-bytes", "image/png")

    assert path == f"{RID}/{EID}.png"
    assert client.bucket_names == ["evidence"]
    uploaded_path, data, options = client.uploads[0]
    assert uploaded_path == path
    assert data == b"\x89PNG-bytes"
    assert options == {"content-type": "image/png", "upsert": "false"}


async def test_upload_rejects_empty_data() -> None:
    storage = EvidenceStorage(FakeStorageClient(), "evidence", 300)
    with pytest.raises(ValueError, match="không có dữ liệu"):
        await storage.upload_evidence(RID, EID, b"", "image/png")


async def test_signed_url_uses_default_ttl() -> None:
    client = FakeStorageClient()
    storage = EvidenceStorage(client, "evidence", 300)

    url = await storage.signed_url(f"{RID}/{EID}.png")

    assert url == "https://x/signed?token=t"
    assert client.signed == [(f"{RID}/{EID}.png", 300)]


@pytest.mark.parametrize("key", ["signedURL", "signedUrl"])
async def test_signed_url_accepts_both_response_keys(key: str) -> None:
    client = FakeStorageClient()
    client.signed_response = {key: "https://x/s"}
    storage = EvidenceStorage(client, "evidence", 300)
    assert await storage.signed_url("p") == "https://x/s"


async def test_signed_url_without_key_raises() -> None:
    client = FakeStorageClient()
    client.signed_response = {}
    storage = EvidenceStorage(client, "evidence", 300)
    with pytest.raises(RuntimeError, match="signed URL"):
        await storage.signed_url("p")


async def test_delete_many_skips_empty_list() -> None:
    client = FakeStorageClient()
    storage = EvidenceStorage(client, "evidence", 300)
    await storage.delete_many([])
    await storage.delete_many(["a/b.png"])
    assert client.removed == [["a/b.png"]]


class _BucketInfo:
    def __init__(self, public: bool) -> None:
        self.public = public


class FakeBucketAdmin:
    def __init__(self, existing: _BucketInfo | None) -> None:
        self._existing = existing
        self.created: list[tuple[str, dict[str, Any]]] = []

    def get_bucket(self, bucket_id: str) -> _BucketInfo:
        if self._existing is None:
            raise StorageApiError("Bucket not found", "Bucket not found", 404)
        return self._existing

    def create_bucket(self, bucket_id: str, options: dict[str, Any] | None = None) -> dict:
        self.created.append((bucket_id, options or {}))
        return {"name": bucket_id}


class _Client:
    def __init__(self, admin: FakeBucketAdmin) -> None:
        self.storage = admin


def test_ensure_creates_private_bucket_when_missing() -> None:
    admin = FakeBucketAdmin(existing=None)
    assert ensure_private_bucket(_Client(admin), "evidence") == "created"
    assert admin.created == [("evidence", {"public": False})]


def test_ensure_keeps_existing_private_bucket() -> None:
    admin = FakeBucketAdmin(existing=_BucketInfo(public=False))
    assert ensure_private_bucket(_Client(admin), "evidence") == "exists"
    assert admin.created == []


def test_ensure_refuses_public_bucket() -> None:
    admin = FakeBucketAdmin(existing=_BucketInfo(public=True))
    with pytest.raises(RuntimeError, match="public"):
        ensure_private_bucket(_Client(admin), "evidence")
    assert admin.created == []
