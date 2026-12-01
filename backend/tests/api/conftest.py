"""Bản giả cho test API báo cáo (T-05). Không kết nối Postgres hay Supabase thật.

- `FakeReportStore` thỏa mãn Protocol `ReportStore` bằng dict trong bộ nhớ.
- `FakeSupabaseClient` thay client Supabase. `EvidenceStorage` thật đứng trên nó, nên đường
  upload, tải, ký URL và xóa chạy đúng code sản xuất.
- `Harness` gom các phần trên và pipeline để route dùng qua `app.dependency_overrides`.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.ai.interfaces import AnalysisPipeline
from app.ai.stub import StubPipeline
from app.core.config import Settings
from app.core.deps import (
    get_budget_gate,
    get_evidence_storage,
    get_pipeline,
    get_report_store,
    get_settings,
)
from app.main import create_app
from app.repositories.reports import EvidenceRecord, ReportDetail
from app.schemas.ai_enums import EvidenceKind, ReportStatus
from app.schemas.analysis import AnalysisResult, ReportInput
from app.schemas.errors import ErrorBody
from app.services.storage import EvidenceStorage

JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 64
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
WEBP_BYTES = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 64
SUPABASE_URL = "https://project.supabase.example"
SUPABASE_KEY = "test-service-key"


class FakeReportStore:
    """Bản giả của `ReportStore`. Giữ đủ trạng thái để test kiểm tra những gì đã được ghi."""

    def __init__(self) -> None:
        self.reports: dict[str, dict[str, Any]] = {}
        self.evidences: dict[str, list[EvidenceRecord]] = {}
        self.stored_entities: dict[str, list[Any]] = {}
        self.campaign_matches: dict[str, list[Any]] = {}
        self.deleted: list[str] = []

    async def create_report(self) -> str:
        report_id = str(uuid4())
        self.reports[report_id] = {
            "status": ReportStatus.PROCESSING,
            "created_at": datetime(2026, 11, 28, 10, 0, tzinfo=UTC),
            "result": None,
            "error": None,
        }
        self.evidences[report_id] = []
        return report_id

    async def add_evidence(
        self,
        report_id: str,
        *,
        kind: EvidenceKind,
        position: int,
        storage_path: str | None = None,
        mime: str | None = None,
        text_content: str | None = None,
        quality: str | None = None,
        evidence_id: str | None = None,
    ) -> str:
        new_id = evidence_id or str(uuid4())
        self.evidences[report_id].append(
            EvidenceRecord(
                evidence_id=new_id,
                report_id=report_id,
                kind=kind,
                position=position,
                storage_path=storage_path,
                mime=mime,
                text_content=text_content,
                quality=quality,
            )
        )
        return new_id

    async def list_evidences(self, report_id: str) -> list[EvidenceRecord]:
        return sorted(self.evidences.get(report_id, []), key=lambda r: r.position)

    async def complete_report(self, report_id: str, result: AnalysisResult) -> None:
        if result.report_id != report_id:
            raise ValueError("result.report_id phải trùng report_id")
        self.reports[report_id].update(status=ReportStatus.COMPLETED, result=result, error=None)
        # Giống PgReportRepository.complete_report: chỉ suspect vào bảng thực thể.
        self.stored_entities[report_id] = [e for e in result.entities if e.role == "suspect"]
        self.campaign_matches[report_id] = list(result.matched_campaigns)

    async def set_failed(self, report_id: str, error: ErrorBody) -> None:
        self.reports[report_id].update(status=ReportStatus.FAILED, result=None, error=error)

    async def get_report_detail(self, report_id: str) -> ReportDetail | None:
        row = self.reports.get(report_id)
        if row is None:
            return None
        return ReportDetail(
            report_id=report_id,
            status=row["status"],
            created_at=row["created_at"],
            result=row["result"],
            error=row["error"],
        )

    async def delete_report(self, report_id: str) -> None:
        self.deleted.append(report_id)
        self.reports.pop(report_id, None)
        self.evidences.pop(report_id, None)


class _FakeBucket:
    def __init__(self, client: FakeSupabaseClient) -> None:
        self._client = client

    def upload(self, path: str, file: bytes, options: dict[str, str]) -> dict[str, str]:
        if self._client.fail_upload:
            raise RuntimeError("storage tạm lỗi")
        self._client.objects[path] = file
        self._client.uploads.append((path, options))
        return {"path": path}

    def download(self, path: str) -> bytes:
        return self._client.objects[path]

    def create_signed_url(self, path: str, expires_in: int) -> dict[str, str]:
        self._client.signed_calls.append((path, expires_in))
        return {"signedURL": f"{SUPABASE_URL}/storage/v1/object/sign/evidence/{path}?token=t"}

    def remove(self, paths: list[str]) -> list[dict[str, str]]:
        for path in paths:
            self._client.objects.pop(path, None)
        self._client.removed.extend(paths)
        return []


class _FakeStorageApi:
    def __init__(self, client: FakeSupabaseClient) -> None:
        self._client = client

    def from_(self, bucket: str) -> _FakeBucket:
        self._client.buckets.append(bucket)
        return _FakeBucket(self._client)


class FakeSupabaseClient:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.uploads: list[tuple[str, dict[str, str]]] = []
        self.signed_calls: list[tuple[str, int]] = []
        self.removed: list[str] = []
        self.buckets: list[str] = []
        self.fail_upload = False
        self.storage = _FakeStorageApi(self)


class FakePipeline:
    """Pipeline giả có thể cài trước kết quả, độ trễ hoặc lỗi. Ghi lại đầu vào nhận được."""

    def __init__(
        self,
        *,
        result: AnalysisResult | None = None,
        delay_seconds: float = 0.0,
        error: BaseException | None = None,
    ) -> None:
        self.result = result
        self.delay_seconds = delay_seconds
        self.error = error
        self.received: list[ReportInput] = []

    async def run(self, report: ReportInput) -> AnalysisResult:
        self.received.append(report)
        if self.delay_seconds:
            await asyncio.sleep(self.delay_seconds)
        if self.error is not None:
            raise self.error
        if self.result is not None:
            return self.result
        return await StubPipeline().run(report)


@dataclass
class Harness:
    store: FakeReportStore = field(default_factory=FakeReportStore)
    supabase: FakeSupabaseClient = field(default_factory=FakeSupabaseClient)
    pipeline: FakePipeline = field(default_factory=FakePipeline)
    budget_allows: bool = True
    budget_calls: int = 0
    settings: Settings = field(
        default_factory=lambda: Settings(
            _env_file=None,
            AI_MODE="stub",
            SUPABASE_URL=SUPABASE_URL,
            SUPABASE_SERVICE_ROLE_KEY=SUPABASE_KEY,
        )
    )

    @property
    def blobs(self) -> EvidenceStorage:
        return EvidenceStorage(self.supabase, bucket="evidence", default_ttl_seconds=300)

    async def allow_call(self) -> bool:
        self.budget_calls += 1
        return self.budget_allows


@pytest.fixture
def harness() -> Harness:
    return Harness()


@pytest.fixture
def make_client(harness: Harness) -> Callable[..., TestClient]:
    """Dựng app với dependency thay bằng bản giả. Có thể ghi đè `settings` hoặc `pipeline`."""

    def _make(
        *,
        settings: Settings | None = None,
        pipeline: AnalysisPipeline | None = None,
        real_pipeline_factory: bool = False,
    ) -> TestClient:
        """`real_pipeline_factory=True` giữ nguyên get_pipeline thật, để kiểm tra cấu hình thật."""
        app = create_app()
        chosen_settings = settings if settings is not None else harness.settings
        chosen_pipeline = pipeline if pipeline is not None else harness.pipeline
        app.dependency_overrides[get_settings] = lambda: chosen_settings
        app.dependency_overrides[get_report_store] = lambda: harness.store
        app.dependency_overrides[get_evidence_storage] = lambda: harness.blobs
        app.dependency_overrides[get_budget_gate] = lambda: harness.allow_call
        if not real_pipeline_factory:
            app.dependency_overrides[get_pipeline] = lambda: chosen_pipeline
        return TestClient(app)

    return _make


@pytest.fixture
def client(make_client: Callable[..., TestClient]) -> TestClient:
    return make_client()
