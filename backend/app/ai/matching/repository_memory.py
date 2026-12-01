"""InMemoryCampaignRepository: cài Protocol `CampaignRepository` trên bộ nhớ (B-09 bước 1).

Chỉ giữ campaign `approved` (kiro.md §4 mục 6). Campaign `draft` hay `retired` bị loại ngay khi
nạp, nên không bao giờ được trả ra. Tìm kiếm là cosine bằng numpy trên toàn bộ campaign đã duyệt.

Repository khai báo `embedding_model` và `embedding_dim` của dữ liệu đã lưu. Matcher so với
model đang cấu hình để quyết định có được so khớp vector hay không (kiro.md D4).
"""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Self

import numpy as np
from pydantic import Field

from app.ai.interfaces import CampaignCandidate
from app.schemas.ai_enums import CampaignStatus, ScenarioFamily


class CampaignRecord(CampaignCandidate):
    """Campaign đã duyệt kèm các trường để so sánh điểm giống và khác.

    `CampaignCandidate` trong Protocol không có thủ thuật và hành động. Các trường này chỉ có
    trong bản bộ nhớ, nên matcher nêu điểm khác chi tiết khi có dữ liệu.
    """

    psychological_tactics: list[str] = Field(default_factory=list)
    requested_actions: list[str] = Field(default_factory=list)


def _normalize_rows(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0.0] = 1.0
    return matrix / norms


class InMemoryCampaignRepository:
    def __init__(
        self,
        records: Sequence[CampaignRecord],
        vectors: Mapping[str, Sequence[float]],
        *,
        embedding_model: str,
        embedding_dim: int,
    ) -> None:
        if embedding_dim <= 0:
            raise ValueError("embedding_dim phải > 0")
        ids = [record.campaign_id for record in records]
        if len(set(ids)) != len(ids):
            raise ValueError("campaign_id bị trùng")
        for record in records:
            if record.status != CampaignStatus.APPROVED:
                raise ValueError("chỉ nạp campaign đã duyệt (approved)")

        rows: list[list[float]] = []
        for campaign_id in ids:
            vector = vectors.get(campaign_id)
            if vector is None or len(vector) != embedding_dim:
                raise ValueError("thiếu vector hoặc sai số chiều embedding")
            rows.append([float(x) for x in vector])

        self.embedding_model = embedding_model
        self.embedding_dim = embedding_dim
        self._order = ids
        self._records = {record.campaign_id: record for record in records}
        if rows:
            self._matrix = _normalize_rows(np.asarray(rows, dtype=np.float64))
        else:
            self._matrix = np.zeros((0, embedding_dim), dtype=np.float64)

    def __len__(self) -> int:
        return len(self._order)

    @classmethod
    def from_seed(cls, path: Path) -> Self:
        """Nạp từ `campaigns_seed.json`. Bỏ qua campaign không approved, kể cả vector của chúng."""
        payload = json.loads(path.read_text(encoding="utf-8"))
        embeddings = payload.get("embeddings", [])
        models = {str(item["model"]) for item in embeddings}
        dims = {int(item["dim"]) for item in embeddings}
        if len(models) != 1 or len(dims) != 1:
            raise ValueError("seed phải có đúng một model và một số chiều embedding")
        model = next(iter(models))
        dim = next(iter(dims))

        records: list[CampaignRecord] = []
        for item in payload.get("campaigns", []):
            if item.get("status") != CampaignStatus.APPROVED.value:
                continue
            records.append(
                CampaignRecord(
                    campaign_id=item["id"],
                    title=item["title"],
                    scenario_family=ScenarioFamily(item["scenario_family"]),
                    summary=item["summary"],
                    status=CampaignStatus.APPROVED,
                    psychological_tactics=list(item.get("psychological_tactics", [])),
                    requested_actions=list(item.get("requested_actions", [])),
                )
            )
        vectors = {str(item["campaign_id"]): item["vector"] for item in embeddings}
        return cls(records, vectors, embedding_model=model, embedding_dim=dim)

    async def search_similar(
        self,
        embedding: list[float],
        scenario_family: str | None,
        limit: int,
    ) -> list[CampaignCandidate]:
        """Trả tối đa `limit` campaign theo cosine giảm dần.

        Với `scenario_family`, campaign cùng nhóm được đưa lên trước (xếp hạng ổn định), rồi
        mới đến các nhóm khác. Điều này giữ cơ hội tìm biến thể khác nhóm, nhưng ưu tiên cùng nhóm.
        """
        if len(embedding) != self.embedding_dim:
            raise ValueError("sai số chiều embedding")
        if limit <= 0 or not self._order:
            return []

        query = np.asarray(embedding, dtype=np.float64)
        norm = float(np.linalg.norm(query))
        if norm == 0.0:
            return []
        sims = self._matrix @ (query / norm)

        ranked = sorted(
            range(len(self._order)),
            key=lambda i: (-float(sims[i]), self._order[i]),
        )
        if scenario_family:
            ranked = sorted(
                ranked,
                key=lambda i: (
                    self._records[self._order[i]].scenario_family.value != scenario_family
                ),
            )

        results: list[CampaignCandidate] = []
        for index in ranked[:limit]:
            record = self._records[self._order[index]]
            results.append(record.model_copy(update={"similarity": float(sims[index])}))
        return results

    async def get_campaigns(self, ids: list[str]) -> list[CampaignCandidate]:
        results: list[CampaignCandidate] = []
        seen: set[str] = set()
        for campaign_id in ids:
            record = self._records.get(campaign_id)
            if record is None or campaign_id in seen:
                continue
            seen.add(campaign_id)
            results.append(record.model_copy(update={"similarity": None}))
        return results
