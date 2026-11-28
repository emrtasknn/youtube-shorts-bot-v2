import sys
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

REPO = str(__import__("pathlib").Path(__file__).resolve().parents[3])
BOLD = f"{REPO}/app/studio/assets/fonts/Poppins-Bold.ttf"
MED = f"{REPO}/app/studio/assets/fonts/Poppins-Medium.ttf"
SERIF_I = "/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf"
YELLOW, WHITE, RED = (255, 214, 0), (255, 255, 255), (214, 40, 40)
out_dir = sys.argv[1]


def grade(img):
    g = ImageOps.grayscale(img).convert("RGB")
    g = ImageEnhance.Contrast(g).enhance(1.35)
    arr = np.asarray(g).astype(np.float32) / 255
    arr = arr * np.array([1.0, 0.9, 0.74])  # warm sepia
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))


def cover(img, w, h, cx, cy):
    s = max(w / img.width, h / img.height)
    img = img.resize((int(img.width * s) + 1, int(img.height * s) + 1), Image.Resampling.LANCZOS)
    x = int(min(max(cx * img.width - w / 2, 0), img.width - w))
    y = int(min(max(cy * img.height - h / 2, 0), img.height - h))
    return img.crop((x, y, x + w, y + h))


def shade(img, top, bottom):
    w, h = img.size
    a = np.zeros((h, 1), np.float32)
    ys = np.arange(h) / h
    a[:, 0] = np.maximum(
        np.clip((top - ys) / top, 0, 1) if top else 0, np.clip((ys - bottom) / (1 - bottom), 0, 1)
    )
    a = (a**1.2) * 0.92
    dark = Image.new("RGB", img.size, (8, 8, 10))
    mask = Image.fromarray((np.repeat(a, w, axis=1) * 255).astype(np.uint8))
    return Image.composite(dark, img, mask)


def text(d, xy, s, font, fill, anchor="mm", stroke=0):
    d.text(xy, s, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))


def fit(s, path, size, maxw):
    f = ImageFont.truetype(path, size)
    while f.getlength(s) > maxw and size > 20:
        size -= 4
        f = ImageFont.truetype(path, size)
    return f


src = Image.open(f"{REPO}/docs/longform/cengiz-topel/img/topel.jpg").convert("RGB")

# ---------- vertical 1080x1920 (Shorts cover) ----------
W, H = 1080, 1920
v = Image.new("RGB", (W, H), (8, 8, 10))
pic = grade(src.resize((W, int(src.height * W / src.width)), Image.Resampling.LANCZOS))
top = 600
ph = min(pic.height, H - top)
pic = pic.crop((0, 0, W, ph))
ramp = np.clip(np.arange(ph) / 260.0, 0, 1)[:, None]
mask = Image.fromarray((np.repeat(ramp, W, axis=1) * 255).astype(np.uint8))
v.paste(pic, (0, top), mask)
v = shade(v, 0, 0.84)
d = ImageDraw.Draw(v)
q = "“Uçuyorum sanki Cengiz Topel”"
fq = fit(q, SERIF_I, 64, W - 140)
qw = fq.getlength(q)
d.rounded_rectangle(
    (W / 2 - qw / 2 - 34, 120, W / 2 + qw / 2 + 34, 232), 22, outline=WHITE, width=3
)
text(d, (W / 2, 176), q, fq, WHITE)
text(d, (W / 2, 370), "BU İSİM", ImageFont.truetype(BOLD, 150), WHITE, stroke=8)
text(d, (W / 2, 535), "KİMDİ?", ImageFont.truetype(BOLD, 190), YELLOW, stroke=9)
lab = "İLK HAVA HARP ŞEHİDİ · 1964"
fl = ImageFont.truetype(BOLD, 56)
lw = fl.getlength(lab)
d.rounded_rectangle((W / 2 - lw / 2 - 30, 1730, W / 2 + lw / 2 + 30, 1830), 16, fill=RED)
text(d, (W / 2, 1780), lab, fl, WHITE)
v.save(f"{out_dir}/cengiz_topel_kapak_dikey.jpg", quality=92)

# ---------- horizontal 1280x720 ----------
W, H = 1280, 720
bg = Image.new("RGB", (W, H), (10, 10, 12))
p = grade(cover(src, 560, H, 0.36, 0.35))
fade = np.clip((np.arange(560) - 420) / 140, 0, 1)
mask = Image.fromarray((np.tile(1 - fade, (H, 1)) * 255).astype(np.uint8))
bg.paste(p, (0, 0), mask)
d = ImageDraw.Draw(bg)
fq = fit(q, SERIF_I, 46, 660)
text(d, (560, 150), q, fq, WHITE, anchor="lm")
text(d, (560, 290), "BU İSİM", ImageFont.truetype(BOLD, 112), WHITE, anchor="lm", stroke=6)
text(d, (560, 430), "KİMDİ?", ImageFont.truetype(BOLD, 140), YELLOW, anchor="lm", stroke=7)
fl = ImageFont.truetype(BOLD, 40)
lw = fl.getlength(lab)
d.rounded_rectangle((560, 545, 560 + lw + 44, 615), 12, fill=RED)
text(d, (582, 580), lab, fl, WHITE, anchor="lm")
bg.save(f"{out_dir}/cengiz_topel_kapak_yatay.jpg", quality=92)
print("ok")
