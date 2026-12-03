"""B-13 mục 3: kiểm tra chuyển provider (chạy tay, không chạy trong CI).

Dựng pipeline thật như `eval/run_eval.py`, nhưng thay provider chính bằng lỗi giả lập hoặc
cấu hình sai thật, còn provider dự phòng là OpenRouter thật. Với mỗi tình huống ghi lại: provider
chính bị gọi mấy lần, provider dự phòng có tiếp quản không, và kết quả cuối có hợp lệ không.

    python eval/check_provider_failover.py --env-file "<đường dẫn backend/.env>"

Dùng đúng một mẫu của tập `dev` (không dùng `test`). File kết quả không chứa nội dung mẫu, chỉ có
mã tình huống, số lượt gọi, trạng thái và tên lỗi.
"""

from __future__ import annotations

# Các import app.* nằm sau sys.path.insert để script chạy được từ thư mục gốc repo.
# ruff: noqa: E402
import argparse
import asyncio
import importlib.util
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from pydantic import SecretStr

from app.ai.matching.repository_memory import InMemoryCampaignRepository
from app.ai.pipeline import RealPipeline
from app.ai.providers.config import AIProviderSettings
from app.ai.providers.errors import (
    ProviderBadOutput,
    ProviderError,
    ProviderThrottled,
    ProviderTimeout,
    ProviderUnavailable,
)
from app.ai.providers.router import ProviderRouter, make_generation_provider
from app.ai.providers.voyage import VoyageEmbedder
from app.schemas.analysis import ModelInfo
from app.services.entity_lookup import PgEntityLookup

DEFAULT_OUTPUT = REPO_ROOT / "eval" / "results" / "provider_failover.md"
SAMPLE_ID = "known-001"
GMT7 = timezone(timedelta(hours=7))
BAD_MODEL_ID = "google/khong-ton-tai-b13"
BAD_KEY = "sk-or-v1-khoa-sai-b13"


def _load_run_eval() -> ModuleType:
    path = REPO_ROOT / "eval" / "run_eval.py"
    spec = importlib.util.spec_from_file_location("aegis_run_eval_failover", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"không nạp được {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ev = _load_run_eval()


class _FaultyProvider:
    """Provider chính giả lập: luôn ném lỗi đã chọn và đếm số lượt bị gọi."""

    name = "primary-gia-lap"

    def __init__(self, error_factory: Callable[[], ProviderError]) -> None:
        self._error_factory = error_factory
        self.calls = 0

    async def extract_json(self, **_kwargs: Any) -> Any:
        self.calls += 1
        raise self._error_factory()

    async def chat(self, **_kwargs: Any) -> str:
        self.calls += 1
        raise self._error_factory()

    async def aclose(self) -> None:
        return None


@dataclass
class Scenario:
    code: str
    description: str
    expect_fallback: bool
    build_primary: Callable[[AIProviderSettings, list[str]], Any]


def _faulty(factory: Callable[[], ProviderError]) -> Callable[[AIProviderSettings, list[str]], Any]:
    return lambda _settings, _log: _FaultyProvider(factory)


def _real_primary(
    *, model_id: str | None = None, api_key: str | None = None
) -> Callable[[AIProviderSettings, list[str]], Any]:
    def build(settings: AIProviderSettings, log: list[str]) -> Any:
        used = settings
        if api_key is not None:
            used = settings.model_copy(update={"OPENROUTER_API_KEY": SecretStr(api_key)})
        provider = make_generation_provider("openrouter", used, openrouter_model_id=model_id)
        return ev._AttemptRecorder(provider, log)

    return build


SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        "S1",
        "Provider chính trả 503 (ProviderUnavailable, giả lập)",
        True,
        _faulty(lambda: ProviderUnavailable("giả lập 503")),
    ),
    Scenario(
        "S2",
        "Provider chính bị giới hạn tốc độ 429 (ProviderThrottled, giả lập)",
        True,
        _faulty(lambda: ProviderThrottled("giả lập 429")),
    ),
    Scenario(
        "S3",
        "Provider chính quá thời gian (ProviderTimeout, giả lập)",
        True,
        _faulty(lambda: ProviderTimeout("giả lập timeout")),
    ),
    Scenario(
        "S4",
        "Provider chính trả đầu ra sai schema (ProviderBadOutput, giả lập)",
        False,
        _faulty(lambda: ProviderBadOutput("giả lập đầu ra sai schema")),
    ),
    Scenario(
        "S5",
        "Khóa API của provider chính sai (OpenRouter thật)",
        True,
        _real_primary(api_key=BAD_KEY),
    ),
    Scenario(
        "S6",
        "Model của provider chính không tồn tại (OpenRouter thật)",
        True,
        _real_primary(model_id=BAD_MODEL_ID),
    ),
)


@dataclass
class Outcome:
    scenario: Scenario
    primary_calls: int
    primary_log: list[str]
    fallback_log: list[str]
    status: str
    is_stub: str
    flags: str
    error: str

    @property
    def fallback_took_over(self) -> bool:
        return bool(self.fallback_log)

    @property
    def fallback_answered(self) -> bool:
        return "ok" in self.fallback_log

    @property
    def as_expected(self) -> bool:
        if self.scenario.expect_fallback:
            return self.fallback_answered and not self.error
        return not self.fallback_took_over


def build_pipeline(settings: AIProviderSettings, primary: Any, fallback: Any) -> RealPipeline:
    embedder = VoyageEmbedder(
        api_key=settings.VOYAGE_API_KEY.get_secret_value() if settings.VOYAGE_API_KEY else "",
        model_id=settings.VOYAGE_MODEL_ID,
    )
    router = ProviderRouter(primary=primary, fallback=fallback, embedder=embedder)
    repository = InMemoryCampaignRepository.from_seed(ev.SEED_PATH)
    pipeline = RealPipeline(
        provider=router,
        entity_lookup=PgEntityLookup(ev._FileBlocklist(ev.BLOCKLIST_PATH)),
        model_info=ModelInfo(
            provider="openrouter", model_id=settings.OPENROUTER_MODEL_ID, mode="real", is_stub=False
        ),
        campaigns=repository,
    )
    pipeline._failover_embedder = embedder  # type: ignore[attr-defined]
    return pipeline


async def run_scenario(settings: AIProviderSettings, scenario: Scenario, row: dict) -> Outcome:
    primary_log: list[str] = []
    fallback_log: list[str] = []
    primary = scenario.build_primary(settings, primary_log)
    fallback = ev._AttemptRecorder(
        make_generation_provider(
            "openrouter", settings, openrouter_model_id=settings.OPENROUTER_FALLBACK_MODEL_ID
        ),
        fallback_log,
    )
    pipeline = build_pipeline(settings, primary, fallback)
    status = is_stub = flags = error = "-"
    try:
        result = await pipeline.run(ev.report_from_row(row))
        status = result.analysis_status.value
        is_stub = str(result.model_info.is_stub)
        flags = ",".join(result.flags) or "-"
        error = ""
    except Exception as exc:  # noqa: BLE001 - ghi lại tên lỗi để báo cáo, không in nội dung
        error = type(exc).__name__
    finally:
        await pipeline._failover_embedder.aclose()  # type: ignore[attr-defined]
        for provider in (primary, fallback):
            close = getattr(provider, "aclose", None)
            if close is not None:
                await close()
    calls = primary.calls if isinstance(primary, _FaultyProvider) else len(primary_log)
    return Outcome(scenario, calls, primary_log, fallback_log, status, is_stub, flags, error)


def render(outcomes: list[Outcome], settings: AIProviderSettings, now: datetime) -> str:
    lines = [
        f"# Kiểm tra chuyển provider (B-13, {now.strftime('%Y-%m-%d %H:%M')})",
        "",
        "Mục đích: xác nhận provider dự phòng tiếp quản đúng khi provider chính lỗi, và không tiếp "
        "quản khi lỗi thuộc loại không nên chuyển (đầu ra sai schema, theo D4).",
        f"Provider dự phòng (thật): `openrouter:{settings.OPENROUTER_FALLBACK_MODEL_ID}`. "
        f"Mẫu: một mẫu tập `dev` (`{SAMPLE_ID}`), không dùng `test`.",
        "Tình huống S1 đến S4 giả lập lỗi ở provider chính (không gọi mạng cho phần chính); "
        "S5 và S6 là cấu hình sai thật gọi OpenRouter. Dự phòng luôn là lời gọi thật.",
        "Tên lỗi mà router coi là đủ điều kiện chuyển: "
        "`ProviderThrottled`, `ProviderTimeout`, `ProviderUnavailable` (`providers/errors.py`).",
        "",
        "| Mã | Tình huống | Chính (số lượt) | Lượt của dự phòng | Trạng thái cuối | "
        "is_stub | Lỗi cuối | Đúng kỳ vọng |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for item in outcomes:
        fallback = ",".join(item.fallback_log) or "không được gọi"
        primary = ",".join(item.primary_log) if item.primary_log else str(item.primary_calls)
        lines.append(
            f"| {item.scenario.code} | {item.scenario.description} | {primary} | {fallback} | "
            f"{item.status} | {item.is_stub} | {item.error or 'không'} | "
            f"{'ĐẠT' if item.as_expected else 'KHÔNG ĐẠT'} |"
        )
    passed = sum(1 for item in outcomes if item.as_expected)
    lines += ["", f"Tổng: {passed}/{len(outcomes)} tình huống đúng kỳ vọng.", "", "## Ghi chú", ""]
    for item in outcomes:
        expected = (
            "dự phòng phải trả lời được"
            if item.scenario.expect_fallback
            else "dự phòng KHÔNG được gọi"
        )
        lines.append(f"- {item.scenario.code}: kỳ vọng {expected}; cờ kết quả: `{item.flags}`.")
    lines += [
        "",
        "Giới hạn: chỉ kiểm một mẫu mỗi tình huống; chỉ phần dự phòng gọi mạng thật ở S1 đến S4; "
        "chưa kiểm trên bản deploy; chưa kiểm chuyển ngược về provider chính khi nó hồi phục "
        "(router không có cơ chế ghi nhớ lỗi, mỗi lời gọi thử provider chính trước).",
    ]
    return "\n".join(lines) + "\n"


async def main_async(args: argparse.Namespace) -> int:
    settings = AIProviderSettings(
        _env_file=Path(args.env_file) if args.env_file else BACKEND_DIR / ".env",
        AI_PROVIDER="openrouter",
        AI_FALLBACK_PROVIDER="openrouter",
    )
    row = next(r for r in ev.load_rows("dev", 0) if r["sample_id"] == args.sample)
    outcomes = []
    for scenario in SCENARIOS:
        outcomes.append(await run_scenario(settings, scenario, row))
    report = render(outcomes, settings, datetime.now(GMT7))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(report)
    print(f"Đã ghi {output}")
    return 0 if all(item.as_expected for item in outcomes) else 1


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Kiểm tra chuyển provider (B-13, chạy tay).")
    parser.add_argument("--env-file", default="", help="File .env. Mặc định backend/.env.")
    parser.add_argument("--sample", default=SAMPLE_ID, help="sample_id của tập dev.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    return asyncio.run(main_async(parser.parse_args(argv)))


if __name__ == "__main__":
    raise SystemExit(main())
