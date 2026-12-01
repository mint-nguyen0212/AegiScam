"""Nạp seed campaign (bảng `campaigns` và `campaign_embeddings`) vào Postgres. Idempotent (T-10).

Nguồn: backend/sql/seeds/campaigns_seed.json (B-09 sinh). Kiểm tra toàn bộ file trước khi ghi.
Lỗi thì không ghi gì. Ghi trong một transaction:
- upsert `campaigns` theo `id`;
- upsert `campaign_embeddings` theo `(campaign_id, model)`;
- xóa vector của model khác đã lưu cho các campaign trong seed (đổi model thì không để lại vector
  cũ, nếu không `read_stored_embedding_spec` sẽ thấy hai model và tắt so khớp vector).

Quy tắc kiểm tra:
- Đúng một model embedding cho cả file (kiro.md D4), số chiều đúng EMBEDDING_DIM = 1024 khớp
  cột `vector(1024)` của migration 202612011430_campaign_embeddings.sql.
- Mọi campaign có `is_sample=true` (kiro.md D9). Thiếu trường thì báo tên trường, không tự điền.
- Mỗi campaign có đúng một vector. Thông điệp lỗi không echo giá trị nội dung.

Cách dùng (cwd là thư mục gốc repo):
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\load_campaign_seed.py --dry-run
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\load_campaign_seed.py
Ghi DB cần DATABASE_URL trong backend/.env, và migration đã áp dụng.
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import sys
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any, Final, Literal, Protocol

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.core.db import get_sync_pool  # noqa: E402
from app.schemas.ai_enums import AudienceGroup, CampaignStatus, ScenarioFamily  # noqa: E402
from app.schemas.outbreaks import TimelineEvent  # noqa: E402

logger = logging.getLogger("seed.campaigns")

SEED_PATH: Final = REPO_DIR / "backend" / "sql" / "seeds" / "campaigns_seed.json"
EMBEDDING_DIM: Final = 1024

_UPSERT_CAMPAIGN_SQL: Final = """
    INSERT INTO campaigns (
        id, title, scenario_family, summary, status, requested_actions,
        psychological_tactics, indicators, timeline, audience_groups,
        first_seen, last_seen, report_count, distinct_reporters, is_sample
    ) VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb, %s::jsonb,
              %s, %s, %s, %s, %s)
    ON CONFLICT (id) DO UPDATE SET
        title = EXCLUDED.title,
        scenario_family = EXCLUDED.scenario_family,
        summary = EXCLUDED.summary,
        status = EXCLUDED.status,
        requested_actions = EXCLUDED.requested_actions,
        psychological_tactics = EXCLUDED.psychological_tactics,
        indicators = EXCLUDED.indicators,
        timeline = EXCLUDED.timeline,
        audience_groups = EXCLUDED.audience_groups,
        first_seen = EXCLUDED.first_seen,
        last_seen = EXCLUDED.last_seen,
        report_count = EXCLUDED.report_count,
        distinct_reporters = EXCLUDED.distinct_reporters,
        is_sample = EXCLUDED.is_sample
"""

_DELETE_OTHER_MODELS_SQL: Final = (
    "DELETE FROM campaign_embeddings WHERE campaign_id = ANY(%s) AND model <> %s"
)

_UPSERT_EMBEDDING_SQL: Final = """
    INSERT INTO campaign_embeddings (campaign_id, model, dim, embedding)
    VALUES (%s, %s, %s, %s::vector)
    ON CONFLICT (campaign_id, model) DO UPDATE SET
        dim = EXCLUDED.dim,
        embedding = EXCLUDED.embedding
"""


class SeedError(ValueError):
    """File seed sai. Thông điệp chỉ nêu vị trí và tên trường, không echo giá trị."""


class _Connection(Protocol):
    def execute(self, query: str, params: Any = None) -> Any: ...


class ConnectionPool(Protocol):
    def connection(self) -> Any: ...


class SeedCampaign(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1)
    scenario_family: ScenarioFamily
    summary: str = Field(min_length=1)
    status: CampaignStatus
    requested_actions: list[str]
    psychological_tactics: list[str]
    indicators: list[str]
    timeline: list[TimelineEvent]
    audience_groups: list[AudienceGroup]
    first_seen: datetime
    last_seen: datetime
    report_count: int = Field(ge=0)
    distinct_reporters: int = Field(ge=0)
    is_sample: Literal[True]

    @model_validator(mode="after")
    def _seen_range(self) -> SeedCampaign:
        if self.first_seen > self.last_seen:
            raise ValueError("first_seen phải trước hoặc bằng last_seen")
        return self


class SeedEmbedding(BaseModel):
    model_config = ConfigDict(extra="ignore")

    campaign_id: str = Field(min_length=1)
    model: str = Field(min_length=1)
    dim: int
    vector: list[float]


class CampaignSeed(BaseModel):
    """Seed đã kiểm tra. Mọi campaign và vector đều đã qua `parse_seed`."""

    model: str
    dim: int
    campaigns: list[SeedCampaign]
    embeddings: list[SeedEmbedding]


def _describe(exc: ValidationError) -> str:
    parts: list[str] = []
    for error in exc.errors():
        location = ".".join(str(step) for step in error["loc"]) or "dữ liệu"
        parts.append(f"trường `{location}`: {error['msg']}")
    return "; ".join(parts)


def _parse_item(model_cls: type[BaseModel], item: Any, where: str) -> Any:
    if not isinstance(item, dict):
        raise SeedError(f"{where}: không phải object JSON")
    try:
        return model_cls.model_validate(item)
    except ValidationError as exc:
        raise SeedError(f"{where}: {_describe(exc)}") from exc


def parse_seed(payload: object) -> CampaignSeed:
    """Kiểm tra cấu trúc, enum, thời gian, số chiều và tham chiếu. Không chạm DB."""
    if not isinstance(payload, dict):
        raise SeedError("File seed phải là object JSON.")
    raw_campaigns = payload.get("campaigns")
    raw_embeddings = payload.get("embeddings")
    if not isinstance(raw_campaigns, list) or not raw_campaigns:
        raise SeedError("Thiếu danh sách campaigns hoặc danh sách rỗng.")
    if not isinstance(raw_embeddings, list) or not raw_embeddings:
        raise SeedError("Thiếu danh sách embeddings hoặc danh sách rỗng.")

    campaigns = [
        _parse_item(SeedCampaign, item, f"campaigns[{index}]")
        for index, item in enumerate(raw_campaigns)
    ]
    embeddings = [
        _parse_item(SeedEmbedding, item, f"embeddings[{index}]")
        for index, item in enumerate(raw_embeddings)
    ]

    campaign_ids = [campaign.id for campaign in campaigns]
    for index, campaign_id in enumerate(campaign_ids):
        if campaign_ids.index(campaign_id) != index:
            raise SeedError(f"campaigns[{index}]: id bị trùng")

    models = {embedding.model for embedding in embeddings}
    if len(models) != 1:
        raise SeedError("seed phải dùng đúng một model embedding")
    dims = {embedding.dim for embedding in embeddings}
    if len(dims) != 1:
        raise SeedError("seed phải dùng đúng một số chiều embedding")
    (dim,) = dims
    if dim != EMBEDDING_DIM:
        raise SeedError(
            f"dim phải là {EMBEDDING_DIM} theo cột vector({EMBEDDING_DIM}), đang là {dim}"
        )

    known_ids = set(campaign_ids)
    seen_embedding_ids: set[str] = set()
    for index, embedding in enumerate(embeddings):
        where = f"embeddings[{index}]"
        if embedding.campaign_id not in known_ids:
            raise SeedError(f"{where}: campaign_id không có trong campaigns")
        if embedding.campaign_id in seen_embedding_ids:
            raise SeedError(f"{where}: campaign_id bị trùng, mỗi campaign chỉ có một vector")
        seen_embedding_ids.add(embedding.campaign_id)
        if len(embedding.vector) != dim:
            raise SeedError(
                f"{where}: số chiều vector ({len(embedding.vector)}) không khớp dim ({dim})"
            )
        if not all(math.isfinite(value) for value in embedding.vector):
            raise SeedError(f"{where}: vector chứa giá trị không hữu hạn")

    for campaign_id in campaign_ids:
        if campaign_id not in seen_embedding_ids:
            raise SeedError(f"campaign {campaign_id} chưa có vector embedding")

    (model,) = models
    return CampaignSeed(model=model, dim=dim, campaigns=campaigns, embeddings=embeddings)


def load_seed(path: Path) -> CampaignSeed:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SeedError(f"Không đọc được {path.name} dưới dạng JSON hợp lệ.") from exc
    return parse_seed(payload)


def _vector_literal(vector: Sequence[float]) -> str:
    return "[" + ",".join(repr(float(value)) for value in vector) + "]"


def _campaign_params(campaign: SeedCampaign) -> tuple[Any, ...]:
    def dump(values: Sequence[object]) -> str:
        return json.dumps(list(values), ensure_ascii=False)

    return (
        campaign.id,
        campaign.title,
        campaign.scenario_family.value,
        campaign.summary,
        campaign.status.value,
        dump(campaign.requested_actions),
        dump(campaign.psychological_tactics),
        dump(campaign.indicators),
        dump([event.model_dump(mode="json") for event in campaign.timeline]),
        dump([group.value for group in campaign.audience_groups]),
        campaign.first_seen,
        campaign.last_seen,
        campaign.report_count,
        campaign.distinct_reporters,
        campaign.is_sample,
    )


def write_seed(pool: ConnectionPool, seed: CampaignSeed) -> None:
    """Ghi seed trong một transaction. Chạy lại cho kết quả giống hệt (idempotent)."""
    campaign_ids = [campaign.id for campaign in seed.campaigns]
    with pool.connection() as conn:
        for campaign in seed.campaigns:
            conn.execute(_UPSERT_CAMPAIGN_SQL, _campaign_params(campaign))
        conn.execute(_DELETE_OTHER_MODELS_SQL, (campaign_ids, seed.model))
        for embedding in seed.embeddings:
            conn.execute(
                _UPSERT_EMBEDDING_SQL,
                (
                    embedding.campaign_id,
                    seed.model,
                    seed.dim,
                    _vector_literal(embedding.vector),
                ),
            )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Nạp seed campaign vào Postgres (idempotent).")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ kiểm tra file, không ghi DB.")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    try:
        seed = load_seed(SEED_PATH)
    except SeedError as exc:
        logger.error("%s", exc)
        return 2

    summary = (
        f"{len(seed.campaigns)} campaign, {len(seed.embeddings)} vector, "
        f"model={seed.model}, dim={seed.dim}"
    )
    if args.dry_run:
        logger.info("[dry-run] Seed hợp lệ: %s. Không ghi DB.", summary)
        return 0

    settings = Settings()
    if settings.DATABASE_URL is None:
        logger.error("Thiếu DATABASE_URL trong backend/.env")
        return 2
    pool = get_sync_pool(settings.DATABASE_URL.get_secret_value())
    write_seed(pool, seed)
    logger.info("Đã nạp seed: %s.", summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
