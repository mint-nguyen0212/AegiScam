"""Vẽ ảnh chụp màn hình giả cho kiểm thử phân tích đa phương thức.

Mọi nội dung là dữ liệu tổng hợp. Mỗi ảnh có chú thích "Dữ liệu mẫu" ở góc (DATA_MAU §8.3).
Font: Noto Sans (OFL), nằm trong `eval/assets/fonts/`.

Mỗi `title` có một kiểu giao diện trừu tượng (màu, hình dạng bong bóng). Không dùng logo hay
màu thương hiệu thật. `Trình duyệt` dùng bố cục trang web (thẻ nội dung), không phải bong bóng.

Cách dùng (từ thư mục gốc repo):
    python data/sample/eval/gen/render_chat_image.py \
        --spec data/sample/eval/gen/image_specs.json --out-dir data/sample/images

File spec là một JSON array. Mỗi phần tử:
    {
      "file": "known-001_1.png",
      "title": "SMS",
      "transform": null | "blur" | "crop" | "lowres",
      "messages": [{"sender": "...", "text": "...", "outgoing": false}]
    }
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

WATERMARK = "Dữ liệu mẫu"
REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_FONT = REPO_ROOT / "eval" / "assets" / "fonts" / "NotoSans-VariableFont.ttf"
TRANSFORMS = (None, "blur", "crop", "lowres")

WIDTH = 720
MARGIN = 24
HEADER_H = 64
BUBBLE_PAD = 12
LINE_GAP = 6
BODY_SIZE = 24
SENDER_SIZE = 16
HEADER_SIZE = 26
WATERMARK_SIZE = 16
MIN_HEIGHT = 320
GAP = 12

Color = tuple[int, int, int]

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Style:
    """Kiểu giao diện trừu tượng cho một `title`. Không mô phỏng logo hay màu thương hiệu."""

    header_bg: Color
    header_fg: Color
    canvas: Color
    out_bg: Color
    out_fg: Color
    in_bg: Color
    in_fg: Color
    in_outline: Color | None
    radius: int
    layout: str  # "bubble" hoặc "page"


STYLES: dict[str, Style] = {
    "Zalo": Style(
        header_bg=(16, 96, 200),
        header_fg=(255, 255, 255),
        canvas=(235, 240, 247),
        out_bg=(205, 235, 255),
        out_fg=(20, 20, 20),
        in_bg=(255, 255, 255),
        in_fg=(20, 20, 20),
        in_outline=None,
        radius=16,
        layout="bubble",
    ),
    "Messenger": Style(
        header_bg=(255, 255, 255),
        header_fg=(30, 30, 30),
        canvas=(255, 255, 255),
        out_bg=(120, 70, 230),
        out_fg=(255, 255, 255),
        in_bg=(232, 232, 236),
        in_fg=(20, 20, 20),
        in_outline=None,
        radius=26,
        layout="bubble",
    ),
    "SMS": Style(
        header_bg=(40, 120, 80),
        header_fg=(255, 255, 255),
        canvas=(245, 245, 245),
        out_bg=(218, 247, 200),
        out_fg=(20, 20, 20),
        in_bg=(255, 255, 255),
        in_fg=(20, 20, 20),
        in_outline=(200, 200, 200),
        radius=6,
        layout="bubble",
    ),
    "Telegram": Style(
        header_bg=(60, 140, 190),
        header_fg=(255, 255, 255),
        canvas=(232, 240, 245),
        out_bg=(224, 245, 255),
        out_fg=(20, 20, 20),
        in_bg=(255, 255, 255),
        in_fg=(20, 20, 20),
        in_outline=None,
        radius=14,
        layout="bubble",
    ),
    "Trình duyệt": Style(
        header_bg=(226, 226, 226),
        header_fg=(40, 40, 40),
        canvas=(255, 255, 255),
        out_bg=(255, 255, 255),
        out_fg=(20, 20, 20),
        in_bg=(255, 255, 255),
        in_fg=(20, 20, 20),
        in_outline=(190, 190, 190),
        radius=4,
        layout="page",
    ),
}
DEFAULT_STYLE = STYLES["Zalo"]


def style_for(title: str) -> Style:
    """Kiểu giao diện theo `title`. Title lạ dùng kiểu mặc định."""
    return STYLES.get(title, DEFAULT_STYLE)


@dataclass(frozen=True)
class ChatMessage:
    sender: str
    text: str
    outgoing: bool = False


def _wrap(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int
) -> list[str]:
    """Ngắt dòng theo từ. Một từ quá dài sẽ nằm riêng một dòng."""
    lines: list[str] = []
    for paragraph in text.split("\n"):
        current = ""
        for word in paragraph.split():
            candidate = f"{current} {word}".strip()
            if not current or draw.textlength(candidate, font=font) <= max_w:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def _layout(
    draw: ImageDraw.ImageDraw,
    messages: list[ChatMessage],
    fonts: dict[str, ImageFont.FreeTypeFont],
    style: Style,
) -> tuple[list[dict[str, Any]], int]:
    body = fonts["body"]
    line_h = body.getbbox("Ag")[3] + LINE_GAP
    sender_h = fonts["sender"].getbbox("Ag")[3] + 4
    y = HEADER_H + MARGIN
    items: list[dict[str, Any]] = []
    if style.layout == "page":
        content_w = WIDTH - 2 * MARGIN - 2 * BUBBLE_PAD
        for msg in messages:
            lines = _wrap(draw, msg.text, body, content_w)
            label_h = sender_h if msg.sender else 0
            card_h = label_h + len(lines) * line_h + 2 * BUBBLE_PAD
            items.append(
                {
                    "msg": msg,
                    "lines": lines,
                    "x": MARGIN,
                    "y": y,
                    "w": WIDTH - 2 * MARGIN,
                    "h": card_h,
                    "line_h": line_h,
                    "label_h": label_h,
                }
            )
            y += card_h + GAP
        return items, max(MIN_HEIGHT, y + MARGIN)

    bubble_max = int(WIDTH * 0.7)
    for msg in messages:
        lines = _wrap(draw, msg.text, body, bubble_max - 2 * BUBBLE_PAD)
        text_w = max((draw.textlength(line, font=body) for line in lines), default=0)
        bubble_w = int(min(bubble_max, text_w + 2 * BUBBLE_PAD))
        bubble_h = len(lines) * line_h + 2 * BUBBLE_PAD
        label_h = 0 if msg.outgoing or not msg.sender else sender_h
        x = WIDTH - MARGIN - bubble_w if msg.outgoing else MARGIN
        items.append(
            {
                "msg": msg,
                "lines": lines,
                "x": x,
                "y": y + label_h,
                "w": bubble_w,
                "h": bubble_h,
                "line_h": line_h,
                "sender_y": y,
                "label_h": label_h,
            }
        )
        y += label_h + bubble_h + GAP
    return items, max(MIN_HEIGHT, y + MARGIN)


def _load_fonts(font_path: Path) -> dict[str, ImageFont.FreeTypeFont]:
    return {
        "body": ImageFont.truetype(str(font_path), BODY_SIZE),
        "sender": ImageFont.truetype(str(font_path), SENDER_SIZE),
        "header": ImageFont.truetype(str(font_path), HEADER_SIZE),
        "watermark": ImageFont.truetype(str(font_path), WATERMARK_SIZE),
    }


def _draw_header(draw: ImageDraw.ImageDraw, title: str, style: Style, fonts: dict) -> None:
    draw.rectangle([0, 0, WIDTH, HEADER_H], fill=style.header_bg)
    if style.layout == "page":
        # Thanh địa chỉ: tiêu đề hiển thị trong ô trắng bo góc.
        draw.rounded_rectangle(
            [MARGIN, 14, WIDTH - MARGIN, HEADER_H - 14],
            radius=10,
            fill=(255, 255, 255),
            outline=(190, 190, 190),
        )
        draw.text((MARGIN + 12, 20), title, font=fonts["sender"], fill=style.header_fg)
        return
    draw.text(
        (MARGIN, (HEADER_H - HEADER_SIZE) // 2),
        title,
        font=fonts["header"],
        fill=style.header_fg,
    )


def _draw_bubble(draw: ImageDraw.ImageDraw, item: dict, style: Style, fonts: dict) -> None:
    msg: ChatMessage = item["msg"]
    if item["label_h"]:
        draw.text(
            (item["x"], item["sender_y"]), msg.sender, font=fonts["sender"], fill=(90, 90, 90)
        )
    fill = style.out_bg if msg.outgoing else style.in_bg
    text_fill = style.out_fg if msg.outgoing else style.in_fg
    outline = None if msg.outgoing else style.in_outline
    box = [item["x"], item["y"], item["x"] + item["w"], item["y"] + item["h"]]
    draw.rounded_rectangle(box, radius=style.radius, fill=fill, outline=outline)
    for i, line in enumerate(item["lines"]):
        draw.text(
            (item["x"] + BUBBLE_PAD, item["y"] + BUBBLE_PAD + i * item["line_h"]),
            line,
            font=fonts["body"],
            fill=text_fill,
        )


def _draw_card(draw: ImageDraw.ImageDraw, item: dict, style: Style, fonts: dict) -> None:
    msg: ChatMessage = item["msg"]
    box = [item["x"], item["y"], item["x"] + item["w"], item["y"] + item["h"]]
    draw.rounded_rectangle(box, radius=style.radius, fill=style.in_bg, outline=style.in_outline)
    y = item["y"] + BUBBLE_PAD
    if item["label_h"]:
        draw.text((item["x"] + BUBBLE_PAD, y), msg.sender, font=fonts["sender"], fill=(90, 90, 90))
        y += item["label_h"]
    for i, line in enumerate(item["lines"]):
        draw.text(
            (item["x"] + BUBBLE_PAD, y + i * item["line_h"]),
            line,
            font=fonts["body"],
            fill=style.in_fg,
        )


def render_chat_image(
    messages: list[ChatMessage],
    out_path: Path,
    *,
    title: str = "SMS",
    transform: str | None = None,
    watermark: bool = True,
    font_path: Path = DEFAULT_FONT,
) -> Path:
    """Vẽ một ảnh màn hình giả và lưu PNG. Trả về đường dẫn file đã lưu."""
    if transform not in TRANSFORMS:
        raise ValueError(f"transform không hợp lệ: {transform!r}")
    if not font_path.exists():
        raise FileNotFoundError(f"Thiếu font: {font_path}")

    style = style_for(title)
    fonts = _load_fonts(font_path)
    probe = Image.new("RGB", (WIDTH, 10), "white")
    items, height = _layout(ImageDraw.Draw(probe), messages, fonts, style)

    img = Image.new("RGB", (WIDTH, height), style.canvas)
    draw = ImageDraw.Draw(img)
    _draw_header(draw, title, style, fonts)
    for item in items:
        if style.layout == "page":
            _draw_card(draw, item, style, fonts)
        else:
            _draw_bubble(draw, item, style, fonts)

    if transform == "blur":
        img = img.filter(ImageFilter.GaussianBlur(radius=2.5))
    elif transform == "crop":
        img = img.crop((0, 0, int(WIDTH * 0.82), int(height * 0.88)))
    elif transform == "lowres":
        small = img.resize((max(1, WIDTH // 3), max(1, height // 3)), Image.Resampling.BILINEAR)
        img = small.resize((WIDTH, height), Image.Resampling.NEAREST)

    if watermark:
        draw = ImageDraw.Draw(img)
        bbox = draw.textbbox((0, 0), WATERMARK, font=fonts["watermark"])
        text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pos = (img.width - text_w - 10, img.height - text_h - 10)
        draw.text(pos, WATERMARK, font=fonts["watermark"], fill=(110, 110, 110))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path


def _messages_from_spec(raw: list[dict[str, Any]]) -> list[ChatMessage]:
    return [
        ChatMessage(
            sender=str(m.get("sender", "")),
            text=str(m["text"]),
            outgoing=bool(m.get("outgoing", False)),
        )
        for m in raw
    ]


def render_from_spec(spec_path: Path, out_dir: Path, font_path: Path = DEFAULT_FONT) -> list[Path]:
    """Đọc file spec JSON và vẽ tất cả ảnh trong đó."""
    entries = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    if not isinstance(entries, list):
        raise ValueError("file spec phải là một JSON array")
    written: list[Path] = []
    for entry in entries:
        out = render_chat_image(
            _messages_from_spec(entry["messages"]),
            out_dir / entry["file"],
            title=str(entry.get("title", "SMS")),
            transform=entry.get("transform"),
            font_path=font_path,
        )
        logger.info("đã vẽ %s", out.name)
        written.append(out)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Vẽ ảnh màn hình giả (dữ liệu mẫu).")
    parser.add_argument("--spec", type=Path, required=True, help="File spec JSON.")
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "data/sample/images")
    parser.add_argument("--font", type=Path, default=DEFAULT_FONT)
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    render_from_spec(args.spec, args.out_dir, args.font)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
