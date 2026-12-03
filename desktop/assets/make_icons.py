"""Draw Vial's app icon and write it in each platform's format.

A serif "V" in slate on an ivory rounded square, with a short clay bar: the
wordmark's letter, in the app's colours. Run from this folder:

    python make_icons.py [path/to/serif-font.ttf]

The font defaults to Georgia (Windows). The outputs are committed, so this
only needs running when the icon changes.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

IVORY = (250, 249, 245, 255)
SLATE = (20, 20, 19, 255)
CLAY = (217, 119, 87, 255)
SIZE = 1024
HERE = Path(__file__).parent


def draw(font_path: str) -> Image.Image:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = 64  # macOS icons sit inside a margin
    d.rounded_rectangle((pad, pad, SIZE - pad, SIZE - pad), radius=200, fill=IVORY, outline=(20, 20, 19, 40), width=6)
    font = ImageFont.truetype(font_path, 640)
    box = d.textbbox((0, 0), "V", font=font)
    w, h = box[2] - box[0], box[3] - box[1]
    x = (SIZE - w) / 2 - box[0]
    y = (SIZE - h) / 2 - box[1] - 40
    d.text((x, y), "V", font=font, fill=SLATE)
    bar_w, bar_h = 180, 30
    top = y + box[3] + 56
    d.rounded_rectangle(((SIZE - bar_w) / 2, top, (SIZE + bar_w) / 2, top + bar_h), radius=15, fill=CLAY)
    return img


def main() -> None:
    font = sys.argv[1] if len(sys.argv) > 1 else "C:/Windows/Fonts/georgia.ttf"
    img = draw(font)
    img.save(HERE / "icon.png")
    img.save(HERE / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    img.save(HERE / "icon.icns")
    print("wrote icon.png, icon.ico, icon.icns")


if __name__ == "__main__":
    main()
