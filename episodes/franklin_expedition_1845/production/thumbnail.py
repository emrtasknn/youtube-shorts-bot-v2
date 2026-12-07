"""Compose ../thumbnail.png (1280x720) from a generated background + bold text."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
EP = HERE.parent
BOLD = str(HERE / "fonts/Poppins-Bold.ttf")
SERIF = str(HERE / "fonts/PlayfairDisplay.ttf")


def text_block(img, xy, text, size, fill, stroke=8, font=BOLD, weight=None):
    f = ImageFont.truetype(font, size)
    if weight:
        f.set_variation_by_name(weight)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + 6, xy[1] + 8), text, font=f, fill=(0, 0, 0, 200), stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(img).text(xy, text, font=f, fill=fill, stroke_width=stroke, stroke_fill=(10, 14, 20, 255))
    return ImageDraw.Draw(img).textbbox(xy, text, font=f, stroke_width=stroke)


def main(bg_path: str) -> None:
    bg = Image.open(bg_path).convert("RGB")
    s = max(1280 / bg.width, 720 / bg.height)
    bg = bg.resize((int(bg.width * s) + 1, int(bg.height * s) + 1), Image.LANCZOS)
    bg = bg.crop(((bg.width - 1280) // 2, (bg.height - 720) // 2, (bg.width - 1280) // 2 + 1280, (bg.height - 720) // 2 + 720))
    bg = ImageEnhance.Contrast(bg).enhance(1.25)
    bg = ImageEnhance.Color(bg).enhance(0.85)
    img = bg.convert("RGBA")
    # darken the left side for the text
    grad = Image.linear_gradient("L").rotate(90).resize((1280, 720))
    shade = Image.new("RGBA", (1280, 720), (4, 10, 20, 0)); shade.putalpha(grad.point(lambda v: int((255 - v) * 0.8)))
    img.alpha_composite(shade)
    text_block(img, (52, 70), "129 GİTTİ", 150, (245, 247, 250, 255))
    text_block(img, (52, 250), "0 DÖNDÜ", 150, (255, 92, 48, 255))
    text_block(img, (58, 470), "FRANKLİN SEFERİ · 1845", 46, (200, 222, 240, 255), stroke=4)
    img.convert("RGB").save(EP / "thumbnail.png", optimize=True)
    small = img.convert("RGB").resize((320, 180), Image.LANCZOS)
    small.save(HERE / "build/thumbnail_mobile_preview.png")
    print("thumbnail ok")


if __name__ == "__main__":
    main(sys.argv[1])
