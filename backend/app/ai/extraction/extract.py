"""Gọi mô hình trích xuất cho một report (B-08).

Toàn bộ bằng chứng của một report đi trong MỘT lượt gọi: một đoạn văn bản và các ảnh theo thứ
tự. Không gọi riêng cho từng ảnh, vì các ảnh cùng một incident cần được đọc như một ngữ cảnh.

Văn bản người dùng được truyền thô. `OpenRouterProvider` và các provider khác tự bọc thẻ
`<untrusted_content>` khi gửi. Hàm này không bọc lần hai. Ảnh không có thẻ, nên chỉ dẫn bảo vệ
(guard_v1) được đặt trong system prompt.

Retry khi đầu ra sai schema (D4) nằm trong `ProviderRouter`. Nếu router đã thử hết mà vẫn sai,
`ProviderBadOutput` lọt đến đây và hàm trả None để pipeline ghi `insufficient_evidence`.
Các lỗi khác (throttle, timeout, unavailable, cấu hình) được ném lên cho runner.
"""

from collections.abc import Sequence
from functools import cache
from pathlib import Path

from app.ai.extraction.schema import ExtractionOutput
from app.ai.interfaces import LLMProvider
from app.ai.providers.errors import ProviderBadOutput

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
EXTRACT_PROMPT_VERSION = "extract_v1"
GUARD_PROMPT_VERSION = "guard_v1"


@cache
def _load(name: str) -> str:
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8").strip()


def build_system_prompt(image_ids: Sequence[str]) -> str:
    """System prompt = guard_v1 + extract_v1 + danh sách ảnh theo thứ tự gửi.

    Danh sách chỉ chứa `evidence_id` do hệ thống tạo, không chứa nội dung người dùng.
    """
    parts = [_load(GUARD_PROMPT_VERSION), _load(EXTRACT_PROMPT_VERSION)]
    if image_ids:
        manifest = "\n".join(
            f"- Ảnh {index}: evidence_id = {evidence_id}"
            for index, evidence_id in enumerate(image_ids, start=1)
        )
        parts.append(f"Danh sách ảnh theo thứ tự gửi:\n{manifest}")
    return "\n\n".join(parts)


async def extract(
    provider: LLMProvider,
    *,
    text: str | None,
    images: Sequence[tuple[str, bytes]],
) -> ExtractionOutput | None:
    """Trích xuất một report. Trả None khi đầu ra sai schema sau khi router đã thử lại."""
    system = build_system_prompt([evidence_id for evidence_id, _ in images])
    try:
        raw = await provider.extract_json(
            system=system,
            text=text,
            images=[data for _, data in images],
            schema=ExtractionOutput,
        )
    except ProviderBadOutput:
        return None
    return ExtractionOutput.model_validate(raw.model_dump())


__all__ = ["EXTRACT_PROMPT_VERSION", "GUARD_PROMPT_VERSION", "build_system_prompt", "extract"]
