"""Nhà máy dựng pipeline phân tích. Teammate gọi `build_pipeline` trong deps (kiro.md §6)."""

from app.ai.interfaces import AnalysisPipeline, CampaignRepository, EntityLookup
from app.ai.stub import StubPipeline


def build_pipeline(
    *,
    mode: str,
    entity_lookup: EntityLookup | None = None,
    campaigns: CampaignRepository | None = None,
) -> AnalysisPipeline:
    """Trả pipeline theo `mode`: `stub` cho StubPipeline, `real` cho pipeline thật.

    Chế độ `stub` bỏ qua `entity_lookup` và `campaigns`. Chế độ `real` chưa có
    (B-08), nên ném NotImplementedError và không bao giờ trả StubPipeline thay thế.
    """
    if mode == "stub":
        return StubPipeline()
    if mode == "real":
        raise NotImplementedError("real pipeline: B-08")
    raise ValueError(f"mode không hợp lệ: {mode!r} (chỉ nhận 'stub' hoặc 'real')")
