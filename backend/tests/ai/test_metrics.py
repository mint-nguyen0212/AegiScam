"""Bảng test cho `eval/metrics.py` (B-06). Mỗi ca có kết quả biết trước, tính tay."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]


def _load_metrics() -> ModuleType:
    path = REPO_ROOT / "eval" / "metrics.py"
    spec = importlib.util.spec_from_file_location("aegis_eval_metrics", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["aegis_eval_metrics"] = module
    spec.loader.exec_module(module)
    return module


m = _load_metrics()


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        ([True, True, False, True], 0.75),
        ([True], 1.0),
        ([False, False], 0.0),
    ],
)
def test_json_valid_rate(flags: list[bool], expected: float) -> None:
    assert m.json_valid_rate(flags) == pytest.approx(expected)


def test_json_valid_rate_rejects_empty_input() -> None:
    with pytest.raises(ValueError):
        m.json_valid_rate([])


@pytest.mark.parametrize(
    ("pairs", "expected"),
    [
        ([("a", "a"), ("b", "b")], 1.0),
        ([("a", "a"), ("b", "c"), (None, "a")], 1 / 3),  # None là đầu ra sai schema, tính sai
        ([(True, False), (False, False)], 0.5),
    ],
)
def test_accuracy_counts_invalid_output_as_wrong(
    pairs: list[tuple[object, object]], expected: float
) -> None:
    assert m.accuracy(pairs) == pytest.approx(expected)


def test_accuracy_rejects_empty_input() -> None:
    with pytest.raises(ValueError):
        m.accuracy([])


@pytest.mark.parametrize(
    ("entity_type", "value", "normalized"),
    [
        ("phone", "0901 234 567", "0901234567"),
        ("phone", "0901.234.567", "0901234567"),
        ("phone", "0901-234-567", "0901234567"),
        ("bank_account", "999 912 345 678", "999912345678"),
        ("domain", "Example.COM", "example.com"),
        ("domain", "  fake-bank.example ", "fake-bank.example"),
        ("url", "https://Fake-Bank.example/Xac-Minh", "https://fake-bank.example/xac-minh"),
    ],
)
def test_normalize_entity_value(entity_type: str, value: str, normalized: str) -> None:
    assert m.normalize_entity_value(entity_type, value) == normalized


def test_domain_dots_are_significant() -> None:
    # Hai domain khác nhau chỉ bởi dấu chấm không được coi là một thực thể.
    assert m.normalize_entity_value("domain", "a.bc") != m.normalize_entity_value("domain", "ab.c")


def test_entity_pr_matches_after_normalization() -> None:
    predicted = [[("bank_account", "999 912 345 678")]]
    expected = [[("bank_account", "999912345678")]]
    result = m.entity_precision_recall(predicted, expected)
    assert (result.tp, result.fp, result.fn) == (1, 0, 0)
    assert result.precision == pytest.approx(1.0)
    assert result.recall == pytest.approx(1.0)


def test_entity_pr_penalizes_extra_and_missing_entities() -> None:
    predicted = [
        [("phone", "0901234567"), ("domain", "fake-bank.example")],  # 1 đúng, 1 thừa
    ]
    expected = [
        [("phone", "0901234567"), ("bank_account", "999912345678")],  # thiếu 1
    ]
    result = m.entity_precision_recall(predicted, expected)
    assert (result.tp, result.fp, result.fn) == (1, 1, 1)
    assert result.precision == pytest.approx(0.5)
    assert result.recall == pytest.approx(0.5)


def test_entity_pr_type_must_match() -> None:
    predicted = [[("phone", "0901234567")]]
    expected = [[("bank_account", "0901234567")]]
    result = m.entity_precision_recall(predicted, expected)
    assert (result.tp, result.fp, result.fn) == (0, 1, 1)


def test_entity_pr_is_undefined_without_predictions() -> None:
    result = m.entity_precision_recall([[]], [[("phone", "0901234567")]])
    assert result.precision is None
    assert result.recall == pytest.approx(0.0)


def test_entity_pr_rejects_mismatched_row_counts() -> None:
    with pytest.raises(ValueError):
        m.entity_precision_recall([[]], [[], []])


@pytest.mark.parametrize(
    ("values", "p", "expected"),
    [
        (list(range(1, 11)), 50, 5),
        (list(range(1, 11)), 95, 10),
        ([10, 20, 30, 40], 50, 20),
        ([10, 20, 30, 40], 95, 40),
        ([100], 95, 100),
        ([40, 10, 30, 20], 50, 20),  # không phụ thuộc thứ tự đầu vào
    ],
)
def test_percentile_nearest_rank(values: list[float], p: float, expected: float) -> None:
    assert m.percentile(values, p) == expected


def test_percentile_rejects_empty_input() -> None:
    with pytest.raises(ValueError):
        m.percentile([], 50)


@pytest.mark.parametrize(
    ("rankings", "gold", "k", "expected"),
    [
        ([["a", "b"], ["b", "a"]], ["a", "a"], 1, 0.5),
        ([["a", "b"], ["b", "a"]], ["a", "a"], 2, 1.0),
        ([["c", "a", "b"]], ["a"], 1, 0.0),
        ([["c", "a", "b"]], ["a"], 3, 1.0),
    ],
)
def test_topk_accuracy(rankings: list[list[str]], gold: list[str], k: int, expected: float) -> None:
    assert m.topk_accuracy(rankings, gold, k) == pytest.approx(expected)


def test_topk_accuracy_rejects_length_mismatch() -> None:
    with pytest.raises(ValueError):
        m.topk_accuracy([["a"]], ["a", "b"], 1)


def test_cosine_identical_orthogonal_and_zero_vectors() -> None:
    assert m.cosine([1.0, 2.0], [1.0, 2.0]) == pytest.approx(1.0)
    assert m.cosine([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    assert m.cosine([0.0, 0.0], [1.0, 1.0]) == 0.0


def test_cosine_rejects_dimension_mismatch() -> None:
    with pytest.raises(ValueError):
        m.cosine([1.0, 0.0], [1.0, 0.0, 0.0])


def test_rank_by_cosine_orders_closest_first() -> None:
    docs = {"x": [0.0, 1.0], "y": [1.0, 0.1], "z": [-1.0, 0.0]}
    assert m.rank_by_cosine([1.0, 0.0], docs) == ["y", "x", "z"]


def test_estimate_tokens_rounds_up() -> None:
    assert m.estimate_tokens(300, 3.0) == 100
    assert m.estimate_tokens(301, 3.0) == 101


def test_cost_usd_uses_price_per_million_tokens() -> None:
    assert m.cost_usd(1_000_000, 0.30) == pytest.approx(0.30)
    assert m.cost_usd(500_000, 0.02) == pytest.approx(0.01)


def test_cost_usd_is_none_without_verified_price() -> None:
    assert m.cost_usd(1_000_000, None) is None


def test_metrics_module_has_no_network_or_app_imports() -> None:
    source = (REPO_ROOT / "eval" / "metrics.py").read_text(encoding="utf-8")
    for forbidden in ("import httpx", "import requests", "from app", "import app", "urllib"):
        assert forbidden not in source, forbidden
