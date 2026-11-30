import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1]
REPO = str(__import__("pathlib").Path(__file__).resolve().parents[2])
POP = f"{REPO}/app/studio/assets/fonts/Poppins-Bold.ttf"
SERIF_B = "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf"
SERIF = "/usr/share/fonts/truetype/freefont/FreeSerif.ttf"
S = 1000
rng = np.random.default_rng(7)

def noise(size, sigma, amp):
    n = rng.standard_normal((size // 4, size // 4)).astype(np.float32)
    n = np.asarray(Image.fromarray(n).resize((size, size), Image.Resampling.BICUBIC))
    fine = rng.standard_normal((size, size)).astype(np.float32)
    return amp * (n / (n.std() + 1e-6)) * sigma + amp * 0.35 * fine

def paper(rgb, amp=0.035):
    base = np.ones((S, S, 3), np.float32) * np.array(rgb, np.float32) / 255
    base += noise(S, 1.0, amp)[..., None]
    yy, xx = np.mgrid[0:S, 0:S]
    r = np.sqrt((xx - S / 2) ** 2 + (yy - S / 2) ** 2) / (S * 0.72)
    base *= (1 - 0.25 * np.clip(r - 0.35, 0, 1))[..., None]
    return Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))

def curved_text(layer, text, font, radius, center, start_deg, fill, top=True, spacing=1.0):
    """Place text on a circle: top=True reads clockwise over the top, False along the bottom."""
    widths = [font.getlength(ch) * spacing for ch in text]
    arc = math.degrees(sum(widths) / radius)
    pos = start_deg - arc / 2 if top else start_deg + arc / 2
    for ch, w in zip(text, widths):
        step = math.degrees(w / radius)
        a = pos + step / 2 if top else pos - step / 2
        x = center[0] + radius * math.sin(math.radians(a))
        y = center[1] - radius * math.cos(math.radians(a))
        g = Image.new("RGBA", (int(w) + 60, font.size + 60), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((g.width / 2, g.height / 2), ch, font=font, fill=fill, anchor="mm")
        rot = -a if top else 180 - a
        g = g.rotate(rot, resample=Image.Resampling.BICUBIC, expand=True)
        layer.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
        pos = pos + step if top else pos - step


def distress(layer, keep=0.78):
    a = np.asarray(layer).astype(np.float32)
    n = noise(S, 1.0, 1.0)
    n = (n - n.min()) / (n.max() - n.min())
    speck = rng.random((S, S))
    m = np.clip((n - (1 - keep)) * 4, 0.25, 1.0) * np.where(speck < 0.03, 0.2, 1.0)
    a[..., 3] *= m
    return Image.fromarray(a.astype(np.uint8))

# ---------- 1. Arşiv damgası ----------
img = paper((236, 224, 200))
st = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(st)
RED = (178, 30, 34, 255)
c = (S / 2, S / 2)
d.ellipse((70, 70, S - 70, S - 70), outline=RED, width=26)
d.ellipse((115, 115, S - 115, S - 115), outline=RED, width=8)
d.ellipse((255, 255, S - 255, S - 255), outline=RED, width=8)
f = ImageFont.truetype(SERIF_B, 92)
curved_text(st, "BİR GARİP", f, 318, c, 0, RED, top=True, spacing=1.12)
curved_text(st, "TARİH", f, 318, c, 180, RED, top=False, spacing=1.3)
for a in (90, 270):
    x = c[0] + 318 * math.sin(math.radians(a)); y = c[1] - 318 * math.cos(math.radians(a))
    d.regular_polygon((x, y, 22), 5, rotation=a, fill=RED)
q = ImageFont.truetype(SERIF_B, 400)
d.text((c[0], c[1] + 10), "?", font=q, fill=RED, anchor="mm")
st = distress(st.rotate(-9, resample=Image.Resampling.BICUBIC), 0.8)
img = img.convert("RGBA"); img.alpha_composite(st)
img.convert("RGB").save(f"{OUT}/logo1_damga.png")

# ---------- 2. Anahtar-soru işareti ----------
img = Image.new("RGB", (S, S), (14, 13, 12))
arr = np.asarray(img).astype(np.float32) / 255 + noise(S, 1.0, 0.012)[..., None]
img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
k = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(k)
Y = (255, 205, 0, 255)
W = 62
# question-mark hook = the key's bow, drawn as a thick arc
d.arc((290, 150, 710, 570), start=165, end=90 + 360 - 360 + 0, fill=Y, width=W)  # placeholder, replaced below
k = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(k)
d.arc((290, 150, 710, 570), start=180, end=450, fill=Y, width=W)   # 180°→90° clockwise through top/right
d.line((500, 540, 500, 700), fill=Y, width=W)                       # shaft
d.ellipse((500 - W / 2, 540 - W / 2, 500 + W / 2, 540 + W / 2), fill=Y)
d.ellipse((290 - 2, 330, 290 + W + 2, 330 + W + 4), fill=Y)          # round start of hook
# key teeth on the shaft
d.rectangle((500, 600, 585, 630), fill=Y)
d.rectangle((500, 660, 560, 690), fill=Y)
# the dot of the question mark = the key bow (ring)
d.ellipse((430, 760, 570, 900), outline=Y, width=34)
d.ellipse((488, 818, 512, 842), fill=Y)
glow = k.filter(ImageFilter.GaussianBlur(18))
ga = np.asarray(glow).astype(np.float32); ga[..., 3] *= 0.35
img.alpha_composite(Image.fromarray(ga.astype(np.uint8))); img.alpha_composite(k)
img.convert("RGB").save(f"{OUT}/logo2_anahtar.png")

# ---------- 3. Monogram ----------
img = paper((206, 176, 132), amp=0.04).convert("RGBA")
m = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(m)
BR = (52, 34, 22, 255)
d.ellipse((60, 60, S - 60, S - 60), outline=BR, width=14)
d.ellipse((92, 92, S - 92, S - 92), outline=BR, width=4)
fb = ImageFont.truetype(SERIF_B, 470)
d.text((S / 2 - 105, S / 2 - 30), "B", font=fb, fill=BR, anchor="mm")
d.text((S / 2 + 110, S / 2 + 10), "G", font=fb, fill=(140, 28, 24, 235), anchor="mm")
small = ImageFont.truetype(SERIF, 54)
curved_text(m, "BİR GARİP TARİH", small, 375, c, 180, BR, top=False, spacing=1.15)
img.alpha_composite(distress(m, 0.92))
img.convert("RGB").save(f"{OUT}/logo3_monogram.png")

# ---------- preview: how each looks as an avatar ----------
names = ["logo1_damga", "logo2_anahtar", "logo3_monogram", "mevcut"]
srcs = [Image.open(f"{OUT}/{n}.png") for n in names[:3]] + [Image.open(f"{OUT}/../bir_garip_tarih_profil.png")]
sheet = Image.new("RGB", (4 * 300, 2 * 300 + 60), (15, 15, 15))
light = Image.new("RGB", (4 * 300, 300), (245, 245, 245))
sheet.paste(light, (0, 300 + 60))
dd = ImageDraw.Draw(sheet)
lab = ImageFont.truetype(POP, 22)
for i, (n, im) in enumerate(zip(names, srcs)):
    for row, y0 in ((0, 0), (1, 360)):
        for size, (x, y) in ((180, (60, 40)), (64, (20, 230)), (40, (110, 242))):
            a = im.resize((size, size), Image.Resampling.LANCZOS)
            mask = Image.new("L", (size, size), 0); ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
            sheet.paste(a, (i * 300 + x, y0 + y), mask)
    dd.text((i * 300 + 150, 320), n.replace("logo1_", "1 ").replace("logo2_", "2 ").replace("logo3_", "3 "), font=lab, fill=(230, 230, 230), anchor="mm")
sheet.save(f"{OUT}/onizleme.png")
print("ok")
