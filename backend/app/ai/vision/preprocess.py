"""Tiền xử lý ảnh bằng chứng trước khi gửi cho mô hình (B-08).

Các bước cho mỗi ảnh:
1. Nhận dạng định dạng theo magic bytes (jpeg, png, webp). Không tin đuôi file (kiro.md D6).
2. Giải mã đầy đủ. Ảnh hỏng, bị cắt cụt, quá nhỏ hoặc quá lớn thì đánh dấu `unreadable`.
3. Phẳng hóa nền trong suốt lên nền trắng. Resize để cạnh dài không quá 1568 px, không phóng to.
4. Nén JPEG. Bước nén tạo lại ảnh từ điểm ảnh, nên EXIF và GPS của ảnh gốc không đi tiếp.
5. Đo độ mờ bằng phương sai của bộ lọc Laplacian trên ảnh xám. Dưới ngưỡng thì đánh dấu `low`.
6. Hash SHA-256 của JPEG đã nén. Ảnh trùng chỉ gửi một lần, các bằng chứng sau trỏ về bản đầu.

Hàm trong module này là thuần CPU, không gọi mạng. Gọi từ async code qua `asyncio.to_thread`.
"""

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from io import BytesIO
from typing import Literal

import numpy as np
from PIL import Image

from app.ai.providers.base import sniff_image_mime

Quality = Literal["good", "low", "unreadable"]

MAX_LONG_SIDE = 1568
JPEG_QUALITY = 85
# Phương sai Laplacian dưới ngưỡng này thì ảnh bị coi là mờ (đo trên ảnh xám, tối đa 1024 px).
BLUR_VARIANCE_MIN = 50.0
MEASURE_MAX_SIDE = 1024
MIN_SIDE_PX = 32
MAX_PIXELS = 40_000_000


@dataclass(frozen=True)
class PreparedImage:
    evidence_id: str
    quality: Quality
    # JPEG đã nén để gửi cho mô hình. None nếu ảnh không đọc được hoặc là bản trùng.
    jpeg: bytes | None
    # Evidence đầu tiên có cùng nội dung. None nếu ảnh không trùng.
    duplicate_of: str | None


def _laplacian_variance(gray: np.ndarray) -> float:
    if gray.shape[0] < 3 or gray.shape[1] < 3:
        return 0.0
    centre = gray[1:-1, 1:-1]
    laplacian = -4.0 * centre + gray[:-2, 1:-1] + gray[2:, 1:-1] + gray[1:-1, :-2] + gray[1:-1, 2:]
    return float(laplacian.var())


def _flatten_to_rgb(image: Image.Image) -> Image.Image:
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background
    return image.convert("RGB")


def _scaled(size: tuple[int, int], max_side: int) -> tuple[int, int]:
    width, height = size
    longest = max(width, height)
    if longest <= max_side:
        return width, height
    scale = max_side / longest
    return max(1, round(width * scale)), max(1, round(height * scale))


def prepare_one(data: bytes) -> tuple[Quality, bytes | None]:
    """Xử lý một ảnh, không kiểm tra trùng. Trả (chất lượng, JPEG hoặc None)."""
    try:
        sniff_image_mime(data)
    except ValueError:
        return "unreadable", None

    try:
        with Image.open(BytesIO(data)) as opened:
            width, height = opened.size
            if min(width, height) < MIN_SIDE_PX or width * height > MAX_PIXELS:
                return "unreadable", None
            opened.load()
            rgb = _flatten_to_rgb(opened)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return "unreadable", None

    target = _scaled(rgb.size, MAX_LONG_SIDE)
    if target != rgb.size:
        rgb = rgb.resize(target, Image.Resampling.LANCZOS)

    measure_size = _scaled(rgb.size, MEASURE_MAX_SIDE)
    gray = rgb.convert("L")
    if measure_size != gray.size:
        gray = gray.resize(measure_size, Image.Resampling.LANCZOS)
    quality: Quality = (
        "low"
        if _laplacian_variance(np.asarray(gray, dtype=np.float64)) < BLUR_VARIANCE_MIN
        else "good"
    )

    buffer = BytesIO()
    rgb.save(buffer, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    return quality, buffer.getvalue()


def prepare_images(items: Sequence[tuple[str, bytes | None]]) -> list[PreparedImage]:
    """Xử lý các ảnh của một report theo thứ tự. Giữ nguyên thứ tự và số lượng bằng chứng."""
    first_by_digest: dict[str, tuple[str, Quality]] = {}
    prepared: list[PreparedImage] = []
    for evidence_id, data in items:
        if data is None:
            prepared.append(PreparedImage(evidence_id, "unreadable", None, None))
            continue
        quality, jpeg = prepare_one(data)
        if jpeg is None:
            prepared.append(PreparedImage(evidence_id, "unreadable", None, None))
            continue
        digest = hashlib.sha256(jpeg).hexdigest()
        if digest in first_by_digest:
            original_id, original_quality = first_by_digest[digest]
            prepared.append(PreparedImage(evidence_id, original_quality, None, original_id))
            continue
        first_by_digest[digest] = (evidence_id, quality)
        prepared.append(PreparedImage(evidence_id, quality, jpeg, None))
    return prepared


__all__ = [
    "BLUR_VARIANCE_MIN",
    "MAX_LONG_SIDE",
    "PreparedImage",
    "Quality",
    "prepare_images",
    "prepare_one",
]
