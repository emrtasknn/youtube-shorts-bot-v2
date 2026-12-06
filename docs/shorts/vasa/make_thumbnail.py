"""Thumbnails (vertical 1080x1920 + horizontal 1280x720) for the Vasa Short.

Photo: "Regalskeppet Vasa akter babord.jpg", Peulle, CC BY-SA 4.0 (credited in the
description). The ship is tilted a few degrees and a dark water line rises over it to
suggest the capsize; nothing is generated.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BOLD = str(REPO / "app/studio/assets/fonts/Poppins-Bold.ttf")
IMG = REPO / "docs/longform/vasa/img"
YELLOW, WHITE, RED = (255, 205, 0), (255, 255, 255), (226, 40, 46)
WATER = np.array([8, 30, 40], np.float32)
TILT = 9  # degrees, ship heeling to port


def graded(src: Image.Image) -> Image.Image:
    src = ImageEnhance.Contrast(src).enhance(1.15)
    a = np.asarray(src).astype(np.float32)
    lum = a.mean(axis=2, keepdims=True)
    a = lum + (a - lum) * 0.8  # slightly muted, warm wood stays
    a *= np.array([1.04, 1.0, 0.92])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def ship_plate(W: int, H: int, cx: float, cy: float, zoom: float) -> Image.Image:
    """Crop of the stern photo, rotated by TILT, filling W x H around (cx, cy) in source fractions."""
    src = graded(Image.open(IMG / "stern.jpg").convert("RGB"))
    s = max(W, H) * zoom / min(src.size)
    src = src.resize((int(src.width * s), int(src.height * s)), Image.Resampling.LANCZOS)
    rot = src.rotate(TILT, resample=Image.Resampling.BICUBIC, expand=False,
                     center=(src.width * cx, src.height * cy))
    x0 = int(src.width * cx - W / 2)
    y0 = int(src.height * cy - H / 2)
    return rot.crop((x0, y0, x0 + W, y0 + H))


def water(img: Image.Image, top: float, slope: float, strength: float = 0.9) -> Image.Image:
    """Dark water rising from the bottom with a slanted surface line + vignette."""
    W, H = img.size
    a = np.asarray(img).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    surface = top * H + (xx - W / 2) * slope
    m = np.clip((yy - surface) / (0.12 * H), 0, 1) * strength
    a = a * (1 - m[..., None]) + WATER * m[..., None]
    line = np.exp(-((yy - surface) / 3.0) ** 2) * 0.35  # thin bright surface glint
    a += line[..., None] * np.array([150, 190, 200])
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.45) / (H * 0.62)) ** 2)
    a *= np.clip(1.2 - r * 0.45, 0.5, 1.1)[..., None]
    rng = np.random.default_rng(5)
    a += rng.standard_normal((H, W))[..., None] * 3
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def text(d, xy, s, size, fill, anchor="mm", stroke=8, max_w=None):
    while max_w and ImageFont.truetype(BOLD, size).getlength(s) + 2 * stroke > max_w:
        size -= 2
    d.text(xy, s, font=ImageFont.truetype(BOLD, size), fill=fill, anchor=anchor,
           stroke_width=stroke, stroke_fill=(0, 0, 0))


def shadow_band(img: Image.Image, y0: int, y1: int, alpha: int = 150) -> Image.Image:
    W, _ = img.size
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rectangle((0, y0, W, y1), fill=alpha)
    m = m.filter(ImageFilter.GaussianBlur(60))
    return Image.composite(Image.new("RGB", img.size, (0, 0, 0)), img, m)


LAB = "10 AĞUSTOS 1628 · İLK SEFER"

# vertical
W, H = 1080, 1920
v = ship_plate(W, H, cx=0.40, cy=0.44, zoom=1.1)
v = ImageEnhance.Brightness(v).enhance(1.25)
v = water(v, top=0.80, slope=-0.16)
v = shadow_band(v, 60, 560)
d = ImageDraw.Draw(v)
text(d, (W / 2, 175), "KRALIN GEMİSİ", 96, WHITE)
text(d, (W / 2, 350), "20 DAKİKA", 190, YELLOW, stroke=11)
text(d, (W / 2, 505), "DAYANDI", 120, WHITE, stroke=9)
f = ImageFont.truetype(BOLD, 52)
lw = f.getlength(LAB)
d.rounded_rectangle((W / 2 - lw / 2 - 30, 1720, W / 2 + lw / 2 + 30, 1818), 16, fill=RED)
d.text((W / 2, 1769), LAB, font=f, fill=WHITE, anchor="mm")
v.save(HERE / "vasa_kapak_dikey.jpg", quality=92)

# horizontal
W, H = 1280, 720
h = ship_plate(W, H, cx=0.42, cy=0.47, zoom=1.05)
h = ImageEnhance.Brightness(h).enhance(1.2)
h = water(h, top=0.82, slope=-0.12)
m = Image.new("L", (W, H), 0)
ImageDraw.Draw(m).rectangle((700, 0, W, H), fill=175)
h = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), h, m.filter(ImageFilter.GaussianBlur(90)))
d = ImageDraw.Draw(h)
text(d, (720, 150), "KRALIN GEMİSİ", 64, WHITE, anchor="lm", stroke=6, max_w=530)
text(d, (720, 270), "20 DAKİKA", 128, YELLOW, anchor="lm", stroke=8, max_w=530)
text(d, (720, 385), "DAYANDI", 92, WHITE, anchor="lm", stroke=7, max_w=530)
f = ImageFont.truetype(BOLD, 30)
lw = f.getlength(LAB)
d.rounded_rectangle((720, 470, 720 + lw + 44, 534), 12, fill=RED)
d.text((742, 502), LAB, font=f, fill=WHITE, anchor="lm")
h.save(HERE / "vasa_kapak_yatay.jpg", quality=92)
print("ok")
