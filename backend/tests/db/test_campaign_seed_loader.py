"""Loader seed campaign: kiểm tra file trước khi ghi, upsert idempotent, không chạm DB thật.

Mọi test ghi DB đều dùng FakePool. File seed thật chỉ được đọc, không sửa.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from app.core.config import Settings
from scripts import load_campaign_seed as loader

BACKEND_DIR = Path(__file__).resolve().parents[2]
REAL_SEED = BACKEND_DIR / "sql" / "seeds" / "campaigns_seed.json"


class _Cursor:
    def fetchall(self) -> list[tuple[Any, ...]]:
        return []


class FakeConn:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []

    def execute(self, query: str, params: Any = None) -> _Cursor:
        self.calls.append((query, params))
        return _Cursor()


class FakePool:
    def __init__(self) -> None:
        self.conn = FakeConn()
        self.opened = 0

    @contextmanager
    def connection(self) -> Iterator[FakeConn]:
        self.opened += 1
        yield self.conn


def _real_payload() -> dict[str, Any]:
    return json.loads(REAL_SEED.read_text(encoding="utf-8"))


def _write(tmp_path: Path, payload: dict[str, Any]) -> Path:
    path = tmp_path / "seed.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, allow_nan=True), encoding="utf-8")
    return path


# --- File seed thật ---


def test_real_seed_file_passes_validation() -> None:
    seed = loader.load_seed(REAL_SEED)
    assert seed.model == "voyage-4-lite"
    assert seed.dim == 1024
    assert len(seed.campaigns) == 8
    assert len(seed.embeddings) == 8
    assert all(c.is_sample for c in seed.campaigns)


def test_real_seed_has_a_campaign_below_k5_for_hiding_tests() -> None:
    seed = loader.load_seed(REAL_SEED)
    assert any(c.distinct_reporters < 5 for c in seed.campaigns)


# --- Từ chối file sai ---


def test_rejects_vector_dimension_other_than_1024(tmp_path: Path) -> None:
    payload = _real_payload()
    for item in payload["embeddings"]:
        item["dim"] = 768
        item["vector"] = item["vector"][:768]
    with pytest.raises(loader.SeedError, match="1024"):
        loader.load_seed(_write(tmp_path, payload))


def test_rejects_vector_length_that_disagrees_with_dim(tmp_path: Path) -> None:
    payload = _real_payload()
    payload["embeddings"][0]["vector"] = payload["embeddings"][0]["vector"][:-1]
    with pytest.raises(loader.SeedError, match="số chiều"):
        loader.load_seed(_write(tmp_path, payload))


def test_rejects_non_finite_vector_value(tmp_path: Path) -> None:
    payload = _real_payload()
    payload["embeddings"][0]["vector"][3] = math.nan
    with pytest.raises(loader.SeedError, match="không hữu hạn"):
        loader.load_seed(_write(tmp_path, payload))


def test_rejects_two_embedding_models_in_one_seed(tmp_path: Path) -> None:
    payload = _real_payload()
    payload["embeddings"][0]["model"] = "voyage-4"
    with pytest.raises(loader.SeedError, match="đúng một model"):
        loader.load_seed(_write(tmp_path, payload))


def test_rejects_missing_required_field_and_names_it(tmp_path: Path) -> None:
    payload = _real_payload()
    del payload["campaigns"][0]["distinct_reporters"]
    with pytest.raises(loader.SeedError, match="distinct_reporters"):
        loader.load_seed(_write(tmp_path, payload))


def test_rejects_campaign_that_is_not_sample(tmp_path: Path) -> None:
    payload = _real_payload()
    payload["campaigns"][0]["is_sample"] = False
    with pytest.raises(loader.SeedError, match="is_sample"):
        loader.load_seed(_write(tmp_path, payload))


def test_rejects_unknown_scenario_family(tmp_path: Path) -> None:
    payload = _real_payload()
    payload["campaigns"][0]["scenario_family"] = "khong_co"
    with pytest.raises(loader.SeedError, match="scenario_family"):
        loader.load_seed(_write(tmp_path, payload))


def test_rejects_first_seen_after_last_seen(tmp_path: Path) -> None:
    payload = _real_payload()
    campaign = payload["campaigns"][0]
    campaign["first_seen"], campaign["last_seen"] = campaign["last_seen"], campaign["first_seen"]
    with pytest.raises(loader.SeedError, match="first_seen"):
        loader.load_seed(_write(tmp_path, payload))


def test_rejects_campaign_without_embedding(tmp_path: Path) -> None:
    payload = _real_payload()
    payload["embeddings"] = payload["embeddings"][1:]
    with pytest.raises(loader.SeedError, match="chưa có vector"):
        loader.load_seed(_write(tmp_path, payload))


def test_rejects_embedding_for_unknown_campaign(tmp_path: Path) -> None:
    payload = _real_payload()
    payload["embeddings"][0]["campaign_id"] = "khong-co-trong-file"
    with pytest.raises(loader.SeedError, match="không có trong campaigns"):
        loader.load_seed(_write(tmp_path, payload))


def test_rejects_duplicate_campaign_id(tmp_path: Path) -> None:
    payload = _real_payload()
    payload["campaigns"][1]["id"] = payload["campaigns"][0]["id"]
    with pytest.raises(loader.SeedError, match="trùng"):
        loader.load_seed(_write(tmp_path, payload))


def test_rejects_missing_top_level_lists(tmp_path: Path) -> None:
    with pytest.raises(loader.SeedError, match="campaigns"):
        loader.load_seed(_write(tmp_path, {"embeddings": []}))


def test_error_message_does_not_echo_bad_value(tmp_path: Path) -> None:
    # title sai kiểu (list thay vì chuỗi). Thông điệp chỉ được nêu tên trường, không echo giá trị.
    payload = _real_payload()
    sensitive_value = "SO-DIEN-THOAI-KHONG-DUOC-IN-0900000999"
    payload["campaigns"][0]["title"] = [sensitive_value]
    with pytest.raises(loader.SeedError) as info:
        loader.load_seed(_write(tmp_path, payload))
    assert "title" in str(info.value)
    assert sensitive_value not in str(info.value)


# --- Cấp câu lệnh ghi DB ---


def test_write_seed_upserts_campaigns_and_embeddings_in_one_transaction() -> None:
    seed = loader.load_seed(REAL_SEED)
    pool = FakePool()
    loader.write_seed(pool, seed)

    assert pool.opened == 1
    queries = [q for q, _ in pool.conn.calls]
    campaign_sql = [q for q in queries if "INSERT INTO campaigns" in q]
    embedding_sql = [q for q in queries if "INSERT INTO campaign_embeddings" in q]
    assert len(campaign_sql) == 8
    assert len(embedding_sql) == 8
    assert all("ON CONFLICT (id) DO UPDATE" in q for q in campaign_sql)
    assert all("ON CONFLICT (campaign_id, model) DO UPDATE" in q for q in embedding_sql)


def test_write_seed_removes_vectors_of_other_models_for_seed_campaigns() -> None:
    seed = loader.load_seed(REAL_SEED)
    pool = FakePool()
    loader.write_seed(pool, seed)

    deletes = [
        (q, p) for q, p in pool.conn.calls if q.startswith("DELETE FROM campaign_embeddings")
    ]
    assert len(deletes) == 1
    _, params = deletes[0]
    assert params[1] == "voyage-4-lite"
    assert sorted(params[0]) == sorted(c.id for c in seed.campaigns)


def test_write_seed_sends_vector_as_text_literal_with_dim_check() -> None:
    seed = loader.load_seed(REAL_SEED)
    pool = FakePool()
    loader.write_seed(pool, seed)
    embedding_params = [p for q, p in pool.conn.calls if "INSERT INTO campaign_embeddings" in q]
    campaign_id, model, dim, literal = embedding_params[0]
    assert campaign_id == seed.embeddings[0].campaign_id
    assert model == "voyage-4-lite"
    assert dim == 1024
    assert literal.startswith("[") and literal.endswith("]")
    assert literal.count(",") == 1023


def test_write_seed_is_repeatable_with_identical_statements() -> None:
    seed = loader.load_seed(REAL_SEED)
    first, second = FakePool(), FakePool()
    loader.write_seed(first, seed)
    loader.write_seed(second, seed)
    assert first.conn.calls == second.conn.calls


def test_write_seed_keeps_jsonb_fields_as_json_text() -> None:
    seed = loader.load_seed(REAL_SEED)
    pool = FakePool()
    loader.write_seed(pool, seed)
    campaign_params = next(p for q, p in pool.conn.calls if "INSERT INTO campaigns" in q)
    assert isinstance(campaign_params[5], str)
    assert json.loads(campaign_params[5]) == seed.campaigns[0].requested_actions


# --- Dòng lệnh ---


def test_dry_run_validates_without_touching_database(monkeypatch: pytest.MonkeyPatch) -> None:
    def _no_db(*_: object, **__: object) -> None:
        raise AssertionError("dry-run không được mở kết nối DB")

    monkeypatch.setattr(loader, "get_sync_pool", _no_db)
    monkeypatch.setattr(loader, "SEED_PATH", REAL_SEED)
    assert loader.main(["--dry-run"]) == 0


def test_dry_run_reports_failure_for_bad_seed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _real_payload()
    payload["embeddings"][0]["vector"] = payload["embeddings"][0]["vector"][:10]
    monkeypatch.setattr(loader, "SEED_PATH", _write(tmp_path, payload))
    assert loader.main(["--dry-run"]) == 2


def test_real_run_without_database_url_exits_2(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(loader, "SEED_PATH", REAL_SEED)
    monkeypatch.setattr(loader, "Settings", lambda: Settings(_env_file=None, DATABASE_URL=None))
    assert loader.main([]) == 2


def test_real_run_writes_through_pool(monkeypatch: pytest.MonkeyPatch) -> None:
    pool = FakePool()
    monkeypatch.setattr(loader, "SEED_PATH", REAL_SEED)
    monkeypatch.setattr(
        loader,
        "Settings",
        lambda: Settings(_env_file=None, DATABASE_URL="postgresql://u:p@localhost:5432/db"),
    )
    monkeypatch.setattr(loader, "get_sync_pool", lambda url: pool)
    assert loader.main([]) == 0
    assert pool.opened == 1
    assert any("INSERT INTO campaigns" in q for q, _ in pool.conn.calls)
