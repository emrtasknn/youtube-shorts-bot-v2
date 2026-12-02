"""Thumbnails (vertical 1080x1920 + horizontal 1280x720) for the heart transplant Short."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BOLD = str(REPO / "app/studio/assets/fonts/Poppins-Bold.ttf")
IMG = REPO / "docs/longform/kalp-nakli/img"
YELLOW, WHITE, RED, BG = (255, 205, 0), (255, 255, 255), (226, 40, 46), (10, 9, 9)


def ecg_points(x0: float, x1: float, y0: float, scale: float) -> list[tuple[float, float]]:
    pts = []
    for x in np.arange(x0, x1, 2):
        t = (x - x0) % (360 * scale) / scale
        y = y0
        if 60 < t < 90:
            y -= 30 * math.sin((t - 60) / 30 * math.pi) * scale
        elif 120 <= t < 135:
            y += (t - 120) * 4 * scale
        elif 135 <= t < 160:
            y -= ((t - 135) * 18 - 60) * scale
        elif 160 <= t < 185:
            y -= (390 - (t - 160) * 20) * scale
        elif 185 <= t < 200:
            y += (110 - (t - 185) * 7.3) * scale
        elif 230 < t < 290:
            y -= 55 * math.sin((t - 230) / 60 * math.pi) * scale
        pts.append((float(x), y))
    return pts


def glow(img: Image.Image, pts, color, width: int) -> Image.Image:
    layer = Image.new("RGB", img.size, (0, 0, 0))
    ImageDraw.Draw(layer).line(pts, fill=color, width=width * 3, joint="curve")
    layer = layer.filter(ImageFilter.GaussianBlur(16))
    out = Image.fromarray(np.clip(np.asarray(img).astype(int) + np.asarray(layer).astype(int), 0, 255).astype(np.uint8))
    ImageDraw.Draw(out).line(pts, fill=color, width=width, joint="curve")
    return out


def heart(size: int) -> Image.Image:
    """The anatomy plate, slightly toned, faded into the dark background at its edges."""
    h = Image.open(IMG / "gray490.jpg").convert("RGB")
    s = size / h.width
    h = h.resize((size, int(h.height * s)), Image.Resampling.LANCZOS)
    a = np.asarray(h).astype(np.float32)
    a = a * 0.92  # take the paper white down a touch so it does not glare
    yy, xx = np.mgrid[0 : h.height, 0 : h.width].astype(np.float32)
    r = np.sqrt(((xx - h.width / 2) / (h.width * 0.5)) ** 2 + ((yy - h.height * 0.52) / (h.height * 0.52)) ** 2)
    alpha = np.clip((1.0 - r) / 0.22, 0, 1)
    return Image.fromarray(np.dstack([a, alpha * 255]).astype(np.uint8))


def text(d, xy, s, size, fill, anchor="mm", stroke=8):
    d.text(xy, s, font=ImageFont.truetype(BOLD, size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))


# vertical
W, H = 1080, 1920
v = Image.new("RGB", (W, H), BG).convert("RGBA")
hv = heart(1100)
v.alpha_composite(hv, ((W - hv.width) // 2, 520))
v = v.convert("RGB")
v = glow(v, ecg_points(0, W, 1450, 1.3), RED, 9)
d = ImageDraw.Draw(v)
text(d, (W / 2, 190), "BAŞKA BİRİNİN", 104, WHITE)
text(d, (W / 2, 320), "KALBİYLE", 130, WHITE)
text(d, (W / 2, 470), "18 GÜN", 170, YELLOW, stroke=10)
lab = "3 ARALIK 1967 · İLK KALP NAKLİ"
f = ImageFont.truetype(BOLD, 50)
lw = f.getlength(lab)
d.rounded_rectangle((W / 2 - lw / 2 - 30, 1720, W / 2 + lw / 2 + 30, 1815), 16, fill=RED)
d.text((W / 2, 1768), lab, font=f, fill=WHITE, anchor="mm")
v.save(HERE / "kalp_nakli_kapak_dikey.jpg", quality=92)

# horizontal
W, H = 1280, 720
h = Image.new("RGB", (W, H), BG).convert("RGBA")
hh = heart(560)
h.alpha_composite(hh, (20, (H - hh.height) // 2 + 20))
h = h.convert("RGB")
h = glow(h, ecg_points(0, W, 610, 0.55), RED, 6)
d = ImageDraw.Draw(h)
text(d, (600, 120), "BAŞKA BİRİNİN", 70, WHITE, anchor="lm", stroke=6)
text(d, (600, 215), "KALBİYLE", 90, WHITE, anchor="lm", stroke=6)
text(d, (600, 350), "18 GÜN", 150, YELLOW, anchor="lm", stroke=8)
f = ImageFont.truetype(BOLD, 36)
lw = f.getlength(lab)
d.rounded_rectangle((600, 455, 600 + lw + 44, 520), 12, fill=RED)
d.text((622, 488), lab, font=f, fill=WHITE, anchor="lm")
h.save(HERE / "kalp_nakli_kapak_yatay.jpg", quality=92)
print("ok")
