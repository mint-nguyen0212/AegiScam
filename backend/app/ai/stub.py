"""StubPipeline: trả kết quả giả lập chọn theo marker trong nội dung. Chỉ dùng khi AI_MODE=stub.

Mọi kết quả gắn nhãn `model_info.is_stub=true` và có "stub" trong `flags` (kiro.md §4 mục 13).
Dữ liệu lấy từ `stub_fixtures/`, là bản sao của `docs/contracts/examples/analysis_*.json`.
Test `tests/ai/test_stub_pipeline.py` kiểm tra hai bản luôn khớp nhau.

Marker không phân biệt hoa thường. Khi có nhiều marker, thứ tự dưới đây quyết định:
    #known         -> known_campaign
    #variant       -> known_campaign_variant
    #novel         -> novel_candidate
    #insufficient  -> insufficient_evidence
    #legit         -> insufficient_evidence (D1: không thấy dấu hiệu lừa đảo rõ ràng)
Không có marker nào thì trả novel_candidate.
"""

import json
from functools import cache
from pathlib import Path

from app.schemas.analysis import AnalysisResult, ReportInput

_FIXTURE_DIR = Path(__file__).resolve().parent / "stub_fixtures"

_MARKERS: tuple[tuple[str, str], ...] = (
    ("#known", "analysis_known_campaign.json"),
    ("#variant", "analysis_known_variant.json"),
    ("#novel", "analysis_novel_candidate.json"),
    ("#insufficient", "analysis_insufficient_evidence.json"),
    ("#legit", "analysis_legitimate.json"),
)
_DEFAULT_FIXTURE = "analysis_novel_candidate.json"


@cache
def load_fixture(name: str) -> dict:
    """Đọc một fixture. Kết quả được cache, không sửa dict trả về."""
    return json.loads((_FIXTURE_DIR / name).read_text(encoding="utf-8"))


def select_fixture(report: ReportInput) -> str:
    """Chọn tên fixture theo marker có trong text hoặc text của evidence."""
    texts = [report.text or ""]
    texts.extend(evidence.text or "" for evidence in report.evidences)
    haystack = "\n".join(texts).casefold()
    for marker, fixture in _MARKERS:
        if marker in haystack:
            return fixture
    return _DEFAULT_FIXTURE


class StubPipeline:
    """Triển khai AnalysisPipeline. Không gọi LLM, không gọi mạng, không log nội dung."""

    async def run(self, report: ReportInput) -> AnalysisResult:
        payload = {**load_fixture(select_fixture(report)), "report_id": report.report_id}
        return AnalysisResult.model_validate(payload)
