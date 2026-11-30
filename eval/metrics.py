"""Hàm tính chỉ số cho benchmark B-06.

Thuần Python: không gọi mạng, không import `app`. Các hàm nhận dữ liệu đã chuẩn bị sẵn,
nên test được bằng bảng ca nhỏ (backend/tests/ai/test_metrics.py).

Quy ước: đầu ra sai schema được tính là sai ở mọi chỉ số độ chính xác (không bỏ qua mẫu).
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

_SEPARATORS = re.compile(r"[\s.\-]+")


def json_valid_rate(valid_flags: Sequence[bool]) -> float:
    """Tỉ lệ lượt gọi cho JSON đúng schema ngay lần thử đầu (không tính thử lại)."""
    if not valid_flags:
        raise ValueError("cần ít nhất một kết quả")
    return sum(1 for flag in valid_flags if flag) / len(valid_flags)


def accuracy(pairs: Sequence[tuple[object, object]]) -> float:
    """Tỉ lệ cặp (dự đoán, nhãn) khớp nhau. Dự đoán `None` (đầu ra lỗi) luôn tính là sai."""
    if not pairs:
        raise ValueError("cần ít nhất một cặp")
    correct = sum(
        1 for predicted, expected in pairs if predicted is not None and predicted == expected
    )
    return correct / len(pairs)


_NUMERIC_TYPES = frozenset({"phone", "bank_account"})


def normalize_entity_value(entity_type: str, value: str) -> str:
    """Chuẩn hóa để so khớp theo loại thực thể.

    Số điện thoại và số tài khoản: bỏ khoảng trắng, dấu chấm, dấu gạch ngang.
    Domain và URL: giữ nguyên dấu chấm (là một phần của tên),
    chỉ bỏ khoảng trắng hai đầu và viết thường.
    """
    if entity_type in _NUMERIC_TYPES:
        return _SEPARATORS.sub("", value)
    return value.strip().lower()


@dataclass(frozen=True)
class PrecisionRecall:
    tp: int
    fp: int
    fn: int
    precision: float | None
    recall: float | None


def entity_precision_recall(
    predicted: Sequence[Sequence[tuple[str, str]]],
    expected: Sequence[Sequence[tuple[str, str]]],
) -> PrecisionRecall:
    """Precision và recall vi mô trên thực thể `(type, value)` của mọi mẫu.

    Mỗi phần tử của `predicted` và `expected` là danh sách thực thể của một mẫu.
    Hai thực thể khớp khi `type` giống nhau và `value` giống nhau sau chuẩn hóa.
    Precision là `None` khi không có dự đoán nào (mẫu số bằng 0).
    """
    if len(predicted) != len(expected):
        raise ValueError("số mẫu của dự đoán và nhãn phải bằng nhau")
    tp = fp = fn = 0
    for pred_row, gold_row in zip(predicted, expected, strict=True):
        pred_set = {(t, normalize_entity_value(t, v)) for t, v in pred_row}
        gold_set = {(t, normalize_entity_value(t, v)) for t, v in gold_row}
        tp += len(pred_set & gold_set)
        fp += len(pred_set - gold_set)
        fn += len(gold_set - pred_set)
    precision = tp / (tp + fp) if tp + fp > 0 else None
    recall = tp / (tp + fn) if tp + fn > 0 else None
    return PrecisionRecall(tp=tp, fp=fp, fn=fn, precision=precision, recall=recall)


def percentile(values: Sequence[float], p: float) -> float:
    """Phân vị theo phương pháp nearest-rank. `p` nằm trong (0, 100]."""
    if not values:
        raise ValueError("cần ít nhất một giá trị")
    if not 0 < p <= 100:
        raise ValueError("p phải nằm trong (0, 100]")
    ordered = sorted(values)
    rank = math.ceil(p / 100 * len(ordered))
    return ordered[rank - 1]


def topk_accuracy(rankings: Sequence[Sequence[str]], gold: Sequence[str], k: int) -> float:
    """Tỉ lệ truy vấn có campaign đúng nằm trong `k` kết quả đầu."""
    if len(rankings) != len(gold):
        raise ValueError("số truy vấn và số nhãn phải bằng nhau")
    if not rankings:
        raise ValueError("cần ít nhất một truy vấn")
    hits = sum(1 for ranking, label in zip(rankings, gold, strict=True) if label in ranking[:k])
    return hits / len(rankings)


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """Độ tương đồng cosine. Vector không có độ dài trả 0.0."""
    if len(a) != len(b):
        raise ValueError("hai vector phải cùng số chiều")
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def rank_by_cosine(query: Sequence[float], docs: Mapping[str, Sequence[float]]) -> list[str]:
    """Trả id tài liệu sắp theo độ tương đồng giảm dần với truy vấn."""
    scored = [(cosine(query, vector), doc_id) for doc_id, vector in docs.items()]
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [doc_id for _, doc_id in scored]


def estimate_tokens(chars: int, chars_per_token: float) -> int:
    """Ước lượng số token từ số ký tự. Không phải số đo, chỉ dùng cho ước tính chi phí."""
    if chars_per_token <= 0:
        raise ValueError("chars_per_token phải > 0")
    return math.ceil(chars / chars_per_token)


def cost_usd(tokens: int, price_per_million: float | None) -> float | None:
    """Chi phí theo đơn giá trên một triệu token. Trả `None` nếu chưa có đơn giá đã kiểm chứng."""
    if price_per_million is None:
        return None
    return tokens / 1_000_000 * price_per_million
