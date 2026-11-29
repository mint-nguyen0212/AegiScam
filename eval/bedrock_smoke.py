"""Smoke test provider thật. Chạy tay, không chạy trong CI.

Ví dụ (chạy từ thư mục `backend`):
    python ../eval/bedrock_smoke.py --provider gemini
    python ../eval/bedrock_smoke.py --provider bedrock

Đọc cấu hình từ `backend/.env`. Mọi dữ liệu gửi đi là dữ liệu giả lập (ảnh tạo bằng Pillow,
văn bản tự viết). Không in khóa, không in nội dung phản hồi đầy đủ.

Các bước:
  (a) list-foundation-models: chạy trong CloudShell, không qua proxy. Script chỉ ghi nhắc.
  (b) chat văn bản.
  (c) trích JSON từ ảnh giả lập.
  (d) tool-use: JSON đúng schema cho đầu vào chỉ có chữ.
  (e) embedding Voyage, in số chiều thực tế.
  (f) Guardrail: kiểm trong cấu hình Lambda, không kiểm được từ client.
  (g) độ trễ trung bình của 3 lượt chat.
Thoát mã 1 nếu có bước FAIL.
"""

import argparse
import asyncio
import io
import logging
import statistics
import sys
import time
from pathlib import Path

from pydantic import BaseModel

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from PIL import Image, ImageDraw  # noqa: E402

from app.ai.providers.config import AIProviderSettings  # noqa: E402
from app.ai.providers.errors import ProviderError  # noqa: E402
from app.ai.providers.router import make_generation_provider  # noqa: E402
from app.ai.providers.voyage import VoyageEmbedder  # noqa: E402
from app.schemas.assistant import ChatMessage  # noqa: E402

logger = logging.getLogger("bedrock_smoke")

SYSTEM = "Bạn là trợ lý kiểm thử. Trả lời ngắn gọn, đúng yêu cầu."


class SmokeImage(BaseModel):
    text_seen: str
    looks_like_message: bool


class SmokeEcho(BaseModel):
    answer: str
    count: int


class LocalCallBudget:
    """Bộ đếm trong bộ nhớ cho smoke test chạy tay. Không phải bảng đếm production (K1).

    Không ghi gì vào Supabase. Mỗi lần chạy bắt đầu lại từ 0.
    """

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._used = 0

    async def allow_call(self) -> bool:
        if self._used >= self._limit:
            return False
        self._used += 1
        return True


def _sample_image() -> bytes:
    """Ảnh giả lập, chỉ có chữ ASCII. Ghi rõ là dữ liệu mẫu."""
    image = Image.new("RGB", (640, 320), "white")
    draw = ImageDraw.Draw(image)
    draw.text((20, 20), "SAMPLE DATA", fill="black")
    draw.text((20, 60), "sms from SAMPLE-BANK: your account is locked", fill="black")
    draw.text((20, 100), "tap the link to verify now", fill="black")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str]] = []
        self.failed = False

    def add(self, step: str, status: str, detail: str) -> None:
        self.rows.append((step, status, detail))
        if status == "FAIL":
            self.failed = True

    def log_table(self) -> None:
        width = max(len(step) for step, _, _ in self.rows) if self.rows else 4
        logger.info("%-*s  %-5s  %s", width, "Bước", "Kết quả", "Chi tiết")
        for step, status, detail in self.rows:
            logger.info("%-*s  %-5s  %s", width, step, status, detail)


async def run(provider_name: str, settings: AIProviderSettings) -> Report:
    report = Report()
    budget = LocalCallBudget(settings.BEDROCK_DAILY_CALL_LIMIT)
    provider = make_generation_provider(provider_name, settings, budget)

    report.add(
        "(a) list-foundation-models",
        "SKIP",
        "chạy tay trong CloudShell, không qua proxy",
    )

    async def chat_step() -> str:
        reply = await provider.chat(
            system=SYSTEM,
            messages=[ChatMessage(role="user", content="Trả lời đúng một câu: AWS Bedrock works")],
        )
        return f"{len(reply)} ký tự phản hồi"

    async def image_step() -> str:
        result = await provider.extract_json(
            system=SYSTEM,
            text="Mô tả ảnh.",
            images=[_sample_image()],
            schema=SmokeImage,
        )
        return (
            f"text_seen={len(result.text_seen)} ký tự, "
            f"looks_like_message={result.looks_like_message}"
        )

    async def tool_step() -> str:
        result = await provider.extract_json(
            system=SYSTEM,
            text="Trả về answer là 'AWS Bedrock works' và count là 3.",
            images=[],
            schema=SmokeEcho,
        )
        return f"count={result.count}"

    timings: list[float] = []

    async def latency_step() -> str:
        for _ in range(3):
            started = time.perf_counter()
            await provider.chat(
                system=SYSTEM,
                messages=[ChatMessage(role="user", content="Đáp đúng một chữ: ok")],
            )
            timings.append((time.perf_counter() - started) * 1000)
        return f"trung bình {statistics.mean(timings):.0f} ms"

    async def embed_step() -> str:
        embedder = VoyageEmbedder(
            api_key=settings.VOYAGE_API_KEY.get_secret_value() if settings.VOYAGE_API_KEY else None,
            model_id=settings.VOYAGE_MODEL_ID,
        )
        try:
            vectors = await embedder.embed(["mẫu thử embedding"])
        finally:
            await embedder.aclose()
        dim = len(vectors[0])
        if dim != embedder.embedding_dim:
            raise ProviderError(f"số chiều thực tế {dim} khác {embedder.embedding_dim}")
        return f"model={embedder.embedding_model}, dim={dim}"

    await _run_step(report, "(b) chat văn bản", chat_step)
    await _run_step(report, "(c) trích JSON từ ảnh", image_step)
    await _run_step(report, "(d) tool-use đúng schema", tool_step)
    await _run_step(report, "(e) embedding Voyage", embed_step)
    report.add(
        "(f) Guardrail",
        "SKIP",
        "kiểm trong cấu hình Lambda (BEDROCK_GUARDRAIL_ID), không kiểm được từ client",
    )
    await _run_step(report, "(g) độ trễ 3 lượt chat", latency_step)
    return report


async def _run_step(report: Report, step: str, action) -> None:
    try:
        detail = await action()
    except ProviderError as exc:
        report.add(step, "FAIL", f"lỗi provider: {type(exc).__name__}: {exc}")
        return
    except Exception as exc:  # noqa: BLE001
        report.add(step, "FAIL", f"lỗi không mong đợi: {type(exc).__name__}")
        return
    report.add(step, "PASS", detail)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Smoke test provider thật (chạy tay).")
    parser.add_argument(
        "--provider",
        required=True,
        choices=["gemini", "bedrock"],
        help="gemini: Gemini API (dev, dữ liệu giả lập). bedrock: qua Lambda proxy.",
    )
    args = parser.parse_args(argv)

    # Console Windows có thể dùng cp1252. Ép UTF-8 để chữ tiếng Việt hiển thị đúng.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    settings = AIProviderSettings(_env_file=BACKEND_DIR / ".env")
    try:
        report = asyncio.run(run(args.provider, settings))
    except ProviderError as exc:
        logger.error("Không dựng được provider %s: %s", args.provider, exc)
        return 1
    report.log_table()
    return 1 if report.failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
