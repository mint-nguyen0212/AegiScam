"""Chốt bảo vệ của `eval/run_eval.py --split test` (B-13): chỉ chạy một lần, không ghi đè."""

import argparse
import importlib.util
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest

RUN_EVAL = Path(__file__).resolve().parents[3] / "eval" / "run_eval.py"


@pytest.fixture(scope="module")
def run_eval() -> Iterator[ModuleType]:
    spec = importlib.util.spec_from_file_location("aegis_run_eval", RUN_EVAL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclass trong run_eval cần module đã đăng ký
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop(spec.name, None)


def _args(split: str = "test", limit: int = 0, output: str = "") -> argparse.Namespace:
    return argparse.Namespace(split=split, limit=limit, output=output)


def test_dev_runs_are_never_blocked(run_eval: ModuleType, tmp_path: Path) -> None:
    run_eval.FINAL_TEST_PATH = tmp_path / "final_test.md"
    run_eval.FINAL_TEST_PATH.write_text("x", encoding="utf-8")
    assert run_eval.check_final_run_allowed(_args("dev", limit=5, output="x.md")) is None


def test_first_test_run_is_allowed(run_eval: ModuleType, tmp_path: Path) -> None:
    run_eval.FINAL_TEST_PATH = tmp_path / "final_test.md"
    assert run_eval.check_final_run_allowed(_args()) is None


def test_second_test_run_is_refused(run_eval: ModuleType, tmp_path: Path) -> None:
    run_eval.FINAL_TEST_PATH = tmp_path / "final_test.md"
    run_eval.FINAL_TEST_PATH.write_text("kết quả cuối", encoding="utf-8")
    assert "một lần" in (run_eval.check_final_run_allowed(_args()) or "")


def test_test_split_refuses_partial_runs(run_eval: ModuleType, tmp_path: Path) -> None:
    run_eval.FINAL_TEST_PATH = tmp_path / "final_test.md"
    assert run_eval.check_final_run_allowed(_args(limit=3)) is not None


def test_test_split_refuses_other_output_path(run_eval: ModuleType, tmp_path: Path) -> None:
    run_eval.FINAL_TEST_PATH = tmp_path / "final_test.md"
    assert run_eval.check_final_run_allowed(_args(output=str(tmp_path / "khac.md"))) is not None
    assert run_eval.check_final_run_allowed(_args(output=str(run_eval.FINAL_TEST_PATH))) is None


def test_load_rows_checks_split(run_eval: ModuleType) -> None:
    dev = run_eval.load_rows("dev", 0)
    test = run_eval.load_rows("test", 0)
    assert dev and test
    assert {row["split"] for row in dev} == {"dev"}
    assert {row["split"] for row in test} == {"test"}
    assert not {row["sample_id"] for row in dev} & {row["sample_id"] for row in test}


def test_load_rows_rejects_wrong_split_file(
    run_eval: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wrong = tmp_path / "test.jsonl"
    wrong.write_text('{"sample_id": "a", "split": "dev"}\n', encoding="utf-8")
    monkeypatch.setattr(run_eval, "TEST_PATH", wrong)
    with pytest.raises(ValueError):
        run_eval.load_rows("test", 0)
