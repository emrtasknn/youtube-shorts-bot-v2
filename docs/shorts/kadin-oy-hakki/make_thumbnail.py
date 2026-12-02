"""Thumbnails (vertical 1080x1920 + horizontal 1280x720) for the 5 Aralık Short."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BOLD = str(REPO / "app/studio/assets/fonts/Poppins-Bold.ttf")
MED = str(REPO / "app/studio/assets/fonts/Poppins-Medium.ttf")
MAP = REPO / "docs/longform/kadin-oy-hakki/img/map_1971.png"
YELLOW, WHITE, RED, BG = (255, 205, 0), (255, 255, 255), (215, 38, 43), (14, 13, 12)


def text(d, xy, s, size, fill, anchor="mm", stroke=8, font=BOLD):
    d.text(xy, s, font=ImageFont.truetype(font, size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))


def vs_bar(d, cx, y, scale=1.0):
    f = ImageFont.truetype(BOLD, int(54 * scale))
    a, b = "TÜRKİYE 1934", "İSVİÇRE 1971"
    wa, wb = f.getlength(a) + 50 * scale, f.getlength(b) + 50 * scale
    h = 96 * scale
    gap = 24 * scale
    x0 = cx - (wa + wb + gap) / 2
    d.rounded_rectangle((x0, y, x0 + wa, y + h), int(16 * scale), fill=YELLOW)
    d.text((x0 + wa / 2, y + h / 2), a, font=f, fill=(15, 15, 15), anchor="mm")
    x1 = x0 + wa + gap
    d.rounded_rectangle((x1, y, x1 + wb, y + h), int(16 * scale), fill=RED)
    d.text((x1 + wb / 2, y + h / 2), b, font=f, fill=WHITE, anchor="mm")


m = Image.open(MAP).convert("RGB")
crop = m.crop((0, 150, 1080, 1320))  # the map only, without the year counter

# vertical
W, H = 1080, 1920
v = Image.new("RGB", (W, H), BG)
v.paste(crop, (0, 560))
d = ImageDraw.Draw(v)
text(d, (W / 2, 150), "KADINLARA OY HAKKI", 78, WHITE, stroke=6)
text(d, (W / 2, 300), "37 YIL", 200, YELLOW, stroke=10)
text(d, (W / 2, 450), "SONRA VERDİ", 104, WHITE, stroke=8)
vs_bar(d, W / 2, 1760)
v.save(HERE / "kadin_oy_kapak_dikey.jpg", quality=92)

# horizontal
W, H = 1280, 720
h = Image.new("RGB", (W, H), BG)
mc = crop.resize((int(crop.width * 720 / crop.height), 720), Image.Resampling.LANCZOS)
h.paste(mc, (-40, 0))
d = ImageDraw.Draw(h)
text(d, (640, 110), "KADINLARA OY HAKKI", 52, WHITE, anchor="lm", stroke=5)
text(d, (640, 245), "37 YIL", 150, YELLOW, anchor="lm", stroke=8)
text(d, (640, 375), "SONRA VERDİ", 76, WHITE, anchor="lm", stroke=6)
vs_bar(d, 940, 470, 0.78)
h.save(HERE / "kadin_oy_kapak_yatay.jpg", quality=92)
print("ok")
