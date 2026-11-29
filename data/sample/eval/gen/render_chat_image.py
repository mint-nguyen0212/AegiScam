"""Vẽ ảnh chụp hội thoại giả (SMS, Zalo, Messenger) cho kiểm thử phân tích đa phương thức.

Mọi nội dung là dữ liệu tổng hợp. Mỗi ảnh có chú thích "Dữ liệu mẫu" ở góc (DATA_MAU §8.3).
Font: Noto Sans (OFL), nằm trong `eval/assets/fonts/`.

Cách dùng (từ thư mục gốc repo):
    python data/sample/eval/gen/render_chat_image.py --spec <file_spec.json> \
        --out-dir data/sample/images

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

logger = logging.getLogger(__name__)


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
) -> tuple[list[dict[str, Any]], int]:
    bubble_max = int(WIDTH * 0.7)
    y = HEADER_H + MARGIN
    items: list[dict[str, Any]] = []
    for msg in messages:
        lines = _wrap(draw, msg.text, fonts["body"], bubble_max - 2 * BUBBLE_PAD)
        line_h = fonts["body"].getbbox("Ag")[3] + LINE_GAP
        text_w = max((draw.textlength(line, font=fonts["body"]) for line in lines), default=0)
        bubble_w = int(min(bubble_max, text_w + 2 * BUBBLE_PAD))
        bubble_h = len(lines) * line_h + 2 * BUBBLE_PAD
        sender_h = 0 if msg.outgoing else fonts["sender"].getbbox("Ag")[3] + 4
        x = WIDTH - MARGIN - bubble_w if msg.outgoing else MARGIN
        items.append(
            {
                "msg": msg,
                "lines": lines,
                "x": x,
                "y": y + sender_h,
                "w": bubble_w,
                "h": bubble_h,
                "line_h": line_h,
                "sender_y": y,
            }
        )
        y += sender_h + bubble_h + 12
    return items, max(MIN_HEIGHT, y + MARGIN)


def _load_fonts(font_path: Path) -> dict[str, ImageFont.FreeTypeFont]:
    return {
        "body": ImageFont.truetype(str(font_path), BODY_SIZE),
        "sender": ImageFont.truetype(str(font_path), SENDER_SIZE),
        "header": ImageFont.truetype(str(font_path), HEADER_SIZE),
        "watermark": ImageFont.truetype(str(font_path), WATERMARK_SIZE),
    }


def render_chat_image(
    messages: list[ChatMessage],
    out_path: Path,
    *,
    title: str = "SMS",
    transform: str | None = None,
    watermark: bool = True,
    font_path: Path = DEFAULT_FONT,
) -> Path:
    """Vẽ một ảnh hội thoại và lưu PNG. Trả về đường dẫn file đã lưu."""
    if transform not in TRANSFORMS:
        raise ValueError(f"transform không hợp lệ: {transform!r}")
    if not font_path.exists():
        raise FileNotFoundError(f"Thiếu font: {font_path}")

    fonts = _load_fonts(font_path)
    probe = Image.new("RGB", (WIDTH, 10), "white")
    items, height = _layout(ImageDraw.Draw(probe), messages, fonts)

    img = Image.new("RGB", (WIDTH, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, WIDTH, HEADER_H], fill=(0, 132, 255))
    draw.text((MARGIN, (HEADER_H - HEADER_SIZE) // 2), title, font=fonts["header"], fill="white")

    for item in items:
        msg: ChatMessage = item["msg"]
        if not msg.outgoing:
            draw.text(
                (item["x"], item["sender_y"]), msg.sender, font=fonts["sender"], fill=(90, 90, 90)
            )
        fill = (0, 132, 255) if msg.outgoing else (236, 236, 236)
        text_fill = "white" if msg.outgoing else (20, 20, 20)
        draw.rounded_rectangle(
            [item["x"], item["y"], item["x"] + item["w"], item["y"] + item["h"]],
            radius=14,
            fill=fill,
        )
        for i, line in enumerate(item["lines"]):
            draw.text(
                (item["x"] + BUBBLE_PAD, item["y"] + BUBBLE_PAD + i * item["line_h"]),
                line,
                font=fonts["body"],
                fill=text_fill,
            )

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
    parser = argparse.ArgumentParser(description="Vẽ ảnh hội thoại giả (dữ liệu mẫu).")
    parser.add_argument("--spec", type=Path, required=True, help="File spec JSON.")
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "data/sample/images")
    parser.add_argument("--font", type=Path, default=DEFAULT_FONT)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    render_from_spec(args.spec, args.out_dir, args.font)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
