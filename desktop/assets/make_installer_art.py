"""Draw the installer artwork from the designs on the canvas's Installers page.

Windows (Inno Setup):
- wizard-<scale>.bmp: the ivory side panel on the final page, with the
  wordmark, clay mark and tagline.
- wizard-small-<scale>.bmp: the Vial tile in the header of the installing page.
Each comes at 100%, 150% and 200% so it stays sharp on high-DPI screens;
Inno Setup picks the closest.

macOS (create-dmg):
- dmg-background.png and dmg-background@2x.png: the disk image window's
  background, with the arrow and caption. The app and Applications icons are
  placed over it by create-dmg (see macos/make_dmg.sh).

Run from this folder: python make_installer_art.py [serif.ttf] [sans.ttf]
The outputs are committed; rerun only when the artwork changes.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

IVORY = (250, 249, 245)
SLATE = (20, 20, 19)
MUTED = (94, 93, 89)
CLAY = (217, 119, 87)
LINE = (226, 223, 214)
HERE = Path(__file__).parent

SERIF = sys.argv[1] if len(sys.argv) > 1 else "C:/Windows/Fonts/georgia.ttf"
SANS = sys.argv[2] if len(sys.argv) > 2 else "C:/Windows/Fonts/segoeui.ttf"

# Inno Setup's reference sizes at 100%.
SCALES = {"100": 1.0, "150": 1.5, "200": 2.0}
SIDE = (164, 314)
SMALL = (55, 55)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, width: float) -> list[str]:
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if current and draw.textlength(trial, font=font) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    return lines + [current] if current else lines


def side_panel(scale: float) -> Image.Image:
    w, h = round(SIDE[0] * scale), round(SIDE[1] * scale)
    img = Image.new("RGB", (w, h), IVORY)
    d = ImageDraw.Draw(img)
    pad = round(22 * scale)
    d.line([(w - 1, 0), (w - 1, h)], fill=LINE, width=max(1, round(scale)))
    d.text((pad, round(26 * scale)), "Vial", font=ImageFont.truetype(SERIF, round(34 * scale)), fill=SLATE)
    tagline = ImageFont.truetype(SANS, round(11 * scale))
    lines = _wrap(d, "Your lab results, as one history you can follow.", tagline, w - 2 * pad)
    line_h = round(16 * scale)
    y = h - pad - line_h * len(lines)
    d.rounded_rectangle((pad, y - round(14 * scale), pad + round(36 * scale), y - round(10 * scale)),
                        radius=round(2 * scale), fill=CLAY)
    for i, line in enumerate(lines):
        d.text((pad, y + i * line_h), line, font=tagline, fill=MUTED)
    return img


def small_tile(scale: float) -> Image.Image:
    # The header behind the tile is white, so the tile carries its own ivory.
    s = round(SMALL[0] * scale)
    img = Image.new("RGB", (s, s), (255, 255, 255))
    d = ImageDraw.Draw(img)
    inset = round(2 * scale)
    d.rounded_rectangle((inset, inset, s - inset - 1, s - inset - 1), radius=round(12 * scale), fill=IVORY,
                        outline=LINE, width=max(1, round(scale)))
    font = ImageFont.truetype(SERIF, round(30 * scale))
    box = d.textbbox((0, 0), "V", font=font)
    x = (s - (box[2] - box[0])) / 2 - box[0]
    y = (s - (box[3] - box[1])) / 2 - box[1] - round(4 * scale)
    d.text((x, y), "V", font=font, fill=SLATE)
    bar_w, bar_y = round(14 * scale), y + box[3] + round(4 * scale)
    d.rounded_rectangle(((s - bar_w) / 2, bar_y, (s + bar_w) / 2, bar_y + round(3 * scale)), radius=round(scale),
                        fill=CLAY)
    return img


def dmg_background(scale: int) -> Image.Image:
    """660x400 points. Icons are centred at (180, 170) and (480, 170)."""
    w, h = 660 * scale, 400 * scale
    img = Image.new("RGB", (w, h), IVORY)
    d = ImageDraw.Draw(img)
    # Dashed arrow between the two icons.
    y = 170 * scale
    x0, x1 = 262 * scale, 392 * scale
    dash, gap = 4 * scale, 10 * scale
    x = x0
    while x < x1 - 14 * scale:
        d.rounded_rectangle((x, y - 2 * scale, x + dash, y + 2 * scale), radius=2 * scale, fill=CLAY)
        x += dash + gap
    d.line([(x1 - 14 * scale, y - 10 * scale), (x1, y), (x1 - 14 * scale, y + 10 * scale)], fill=CLAY,
           width=3 * scale, joint="curve")
    caption = "Drag Vial to Applications to install"
    font = ImageFont.truetype(SERIF, 17 * scale)
    tw = d.textlength(caption, font=font)
    d.text(((w - tw) / 2, 318 * scale), caption, font=font, fill=MUTED)
    return img


def main() -> None:
    for name, scale in SCALES.items():
        side_panel(scale).save(HERE / f"wizard-{name}.bmp")
        small_tile(scale).save(HERE / f"wizard-small-{name}.bmp")
    dmg_background(1).save(HERE / "dmg-background.png")
    dmg_background(2).save(HERE / "dmg-background@2x.png")
    print("wrote wizard-*.bmp, wizard-small-*.bmp, dmg-background.png, dmg-background@2x.png")


if __name__ == "__main__":
    main()
