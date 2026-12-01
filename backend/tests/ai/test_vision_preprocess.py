"""Tiền xử lý ảnh bằng chứng (B-08): resize, nén JPEG, phát hiện trùng, mờ và ảnh hỏng."""

from io import BytesIO

import numpy as np
import pytest
from PIL import Image, ImageFilter

from app.ai.vision.preprocess import MAX_LONG_SIDE, prepare_images, prepare_one


def _checkerboard(width: int, height: int, cell: int = 4) -> Image.Image:
    ys, xs = np.indices((height, width))
    board = (((xs // cell) + (ys // cell)) % 2 * 255).astype(np.uint8)
    return Image.fromarray(board, mode="L").convert("RGB")


def _encode(img: Image.Image, fmt: str = "PNG", **kwargs: object) -> bytes:
    buffer = BytesIO()
    img.save(buffer, format=fmt, **kwargs)
    return buffer.getvalue()


def _sharp_png(width: int = 400, height: int = 300, cell: int = 4) -> bytes:
    return _encode(_checkerboard(width, height, cell))


def test_sharp_image_is_good_quality_and_becomes_jpeg() -> None:
    quality, jpeg = prepare_one(_sharp_png())

    assert quality == "good"
    assert jpeg is not None
    assert jpeg.startswith(b"\xff\xd8\xff")


def test_large_image_is_resized_so_long_side_is_at_most_limit() -> None:
    assert MAX_LONG_SIDE == 1568

    _, jpeg = prepare_one(_encode(_checkerboard(3000, 1000)))

    assert jpeg is not None
    assert Image.open(BytesIO(jpeg)).size == (1568, 523)


def test_small_image_is_not_upscaled() -> None:
    _, jpeg = prepare_one(_sharp_png(200, 100))

    assert jpeg is not None
    assert Image.open(BytesIO(jpeg)).size == (200, 100)


def test_solid_color_image_is_low_quality() -> None:
    solid = _encode(Image.new("RGB", (400, 300), (200, 30, 30)))

    quality, jpeg = prepare_one(solid)

    assert quality == "low"
    assert jpeg is not None


def test_blurred_image_is_low_quality() -> None:
    blurred = _checkerboard(400, 300).filter(ImageFilter.GaussianBlur(6))

    quality, jpeg = prepare_one(_encode(blurred))

    assert quality == "low"
    assert jpeg is not None


def test_reencoding_drops_exif_metadata() -> None:
    exif = Image.Exif()
    exif[0x010F] = "may-chup-thu"  # Tag Make: thông tin thiết bị, không được phép đi tiếp.
    with_exif = _encode(_checkerboard(400, 300), exif=exif.tobytes())

    _, jpeg = prepare_one(with_exif)

    assert jpeg is not None
    assert Image.open(BytesIO(jpeg)).getexif().get(0x010F) is None


@pytest.mark.parametrize(
    "data",
    [
        b"khong phai anh",
        b"\xff\xd8\xff" + b"\x00" * 50,  # JPEG bị cắt cụt
        b"\x89PNG\r\n\x1a\n" + b"\x00" * 20,  # PNG bị cắt cụt
    ],
)
def test_broken_or_non_image_bytes_are_unreadable(data: bytes) -> None:
    assert prepare_one(data) == ("unreadable", None)


def test_gif_is_rejected_because_only_jpeg_png_webp_are_supported() -> None:
    gif = _encode(_checkerboard(100, 100), fmt="GIF")

    assert prepare_one(gif) == ("unreadable", None)


def test_tiny_image_is_unreadable() -> None:
    assert prepare_one(_encode(Image.new("RGB", (10, 10)))) == ("unreadable", None)


def test_transparent_png_is_flattened_onto_white_jpeg() -> None:
    transparent = Image.new("RGBA", (300, 300), (0, 0, 0, 0))

    quality, jpeg = prepare_one(_encode(transparent))

    assert jpeg is not None
    assert Image.open(BytesIO(jpeg)).mode == "RGB"
    assert quality in {"good", "low"}


def test_duplicate_images_are_detected_and_point_to_first_evidence() -> None:
    sharp = _sharp_png()
    other = _sharp_png(cell=6)

    prepared = prepare_images([("ev-1", sharp), ("ev-2", sharp), ("ev-3", other)])

    assert [p.duplicate_of for p in prepared] == [None, "ev-1", None]
    assert prepared[0].jpeg is not None
    assert prepared[1].jpeg is None
    assert prepared[1].quality == prepared[0].quality
    assert prepared[2].jpeg is not None


def test_missing_image_data_is_unreadable() -> None:
    (only,) = prepare_images([("ev-1", None)])

    assert only.quality == "unreadable"
    assert only.jpeg is None
    assert only.duplicate_of is None
