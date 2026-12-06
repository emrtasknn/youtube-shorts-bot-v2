"""Drawn frames (1080x1920) for the Vasa Short: stability test, distance, inquiry, Baltic map,
"sen olsan?" and the master/king split. Geometry + typography only; the map uses Natural Earth.

    python docs/longform/vasa/make_graphics.py <ne_50m_admin_0_countries.geojson>
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BOLD = str(REPO / "app/studio/assets/fonts/Poppins-Bold.ttf")
MED = str(REPO / "app/studio/assets/fonts/Poppins-Medium.ttf")
MONO = "/usr/share/fonts/truetype/freefont/FreeMono.ttf"
W, H = 1080, 1920
BG = (12, 14, 18)
SEA = (18, 40, 58)
WOOD = (122, 84, 50)
WOOD_D = (80, 52, 30)
YELLOW, WHITE, RED = (255, 205, 0), (236, 232, 224), (215, 38, 43)


def font(size: int, path: str = BOLD) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def grain(img: Image.Image, amt: float = 3.0) -> Image.Image:
    rng = np.random.default_rng(5)
    a = (
        np.asarray(img).astype(np.float32)
        + rng.standard_normal((img.height, img.width))[..., None] * amt
    )
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def rot(p, c, deg):
    a = math.radians(deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)


def stability(tilt: float, runners_side: float) -> Image.Image:
    """Cross-section of a tall, narrow hull; ``runners_side`` -1..1 moves the 30 dots."""
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    wl = 1150  # waterline
    c = (W / 2, wl - 40)
    hull = [
        (330, 560),
        (750, 560),
        (760, 800),
        (720, 1050),
        (640, 1230),
        (440, 1230),
        (360, 1050),
        (320, 800),
    ]
    hull = [rot(p, c, tilt) for p in hull]
    d.polygon(hull, fill=WOOD, outline=WOOD_D)
    for y in (700, 860):  # the two gun decks
        a, b = rot((335, y), c, tilt), rot((755, y), c, tilt)
        d.line((a, b), fill=WOOD_D, width=10)
        for x in range(380, 720, 70):  # gun ports
            p = rot((x, y + 40), c, tilt)
            d.rectangle((p[0] - 16, p[1] - 14, p[0] + 16, p[1] + 14), fill=(30, 20, 14))
    m0, m1 = rot((540, 560), c, tilt), rot((540, 260), c, tilt)
    d.line((m0, m1), fill=WOOD_D, width=18)  # mast stub
    # 30 sailors on the upper deck
    rng = np.random.default_rng(3)
    for i in range(30):
        x = 540 + runners_side * 150 + rng.uniform(-60, 60)
        y = 530 - rng.uniform(0, 30)
        p = rot((x, y), c, tilt)
        d.ellipse((p[0] - 11, p[1] - 11, p[0] + 11, p[1] + 11), fill=YELLOW)
    # sea in front of the hull
    sea = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sea)
    pts = [(x, wl + 10 * math.sin(x / 70)) for x in range(0, W + 20, 20)]
    sd.polygon([*pts, (W, H), (0, H)], fill=(*SEA, 215))
    img = Image.alpha_composite(img.convert("RGBA"), sea).convert("RGB")
    d = ImageDraw.Draw(img)
    d.text((W / 2, 200), "STABİLİTE TESTİ", font=font(70), fill=WHITE, anchor="mm")
    d.text((W / 2, 1600), "30 DENİZCİ", font=font(120), fill=YELLOW, anchor="mm")
    d.text(
        (W / 2, 1720),
        f"eğim ≈ {abs(tilt):.0f}°" if tilt else "bir uçtan öbür uca",
        font=font(54, MED),
        fill=WHITE,
        anchor="mm",
    )
    return grain(img)


def distance() -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    x0, x1, y = 140, 940, 900
    for x in range(x0, x1, 40):
        d.line((x, y, x + 22, y), fill=YELLOW, width=8)
    d.ellipse((x0 - 24, y - 24, x0 + 24, y + 24), fill=WHITE)
    d.text((x0, y + 70), "LİMAN", font=font(46), fill=WHITE, anchor="mm")
    d.line((x1 - 30, y - 30, x1 + 30, y + 30), fill=RED, width=14)
    d.line((x1 - 30, y + 30, x1 + 30, y - 30), fill=RED, width=14)
    d.text((x1, y + 70), "BATTI", font=font(46), fill=RED, anchor="mm")
    d.text((W / 2, 640), "~1.300 m", font=font(170), fill=YELLOW, anchor="mm")
    d.text((W / 2, 1120), "ilk seferinin tamamı", font=font(54, MED), fill=WHITE, anchor="mm")
    return grain(img)


def inquiry() -> Image.Image:
    rng = np.random.default_rng(9)
    base = np.ones((H, W, 3), np.float32) * np.array([0.89, 0.84, 0.74])
    base += rng.standard_normal((H, W, 1)).astype(np.float32) * 0.018
    img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    fm = font(56, MONO)
    y = 560
    for line in (
        "SORUŞTURMA — 1628",
        "",
        "Gemi: Vasa",
        "Kayıp: ~30 kişi",
        "Usta: ölü (1627)",
        "Suçlu: —",
    ):
        d.text((150, y), line, font=fm, fill=(30, 28, 26))
        y += 90
    st = Image.new("RGBA", (700, 260), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rectangle((10, 10, 690, 250), outline=RED + (255,), width=14)
    sd.text((350, 130), "CEZA YOK", font=font(130), fill=RED + (255,), anchor="mm")
    st = st.rotate(-9, expand=True, resample=Image.Resampling.BICUBIC)
    img.paste(st, (W // 2 - st.width // 2, 1180), st)
    return img


def baltic(geo: Path) -> Image.Image:
    data = json.loads(geo.read_text(encoding="utf-8"))
    lon0, lat0, bbox = 18.0, 59.0, (8.0, 53.5, 31.0, 66.5)

    def laea(lon, lat):
        lo, la, l0, a0 = map(math.radians, (lon, lat, lon0, lat0))
        k = math.sqrt(
            2 / (1 + math.sin(a0) * math.sin(la) + math.cos(a0) * math.cos(la) * math.cos(lo - l0))
        )
        return k * math.cos(la) * math.sin(lo - l0), k * (
            math.cos(a0) * math.sin(la) - math.sin(a0) * math.cos(la) * math.cos(lo - l0)
        )

    cs = [laea(lo, la) for lo in np.linspace(bbox[0], bbox[2], 20) for la in (bbox[1], bbox[3])]
    xs, ys = [c[0] for c in cs], [c[1] for c in cs]
    s = min(W / (max(xs) - min(xs)), 1150 / (max(ys) - min(ys)))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

    def proj(lon, lat):
        x, y = laea(lon, lat)
        return W / 2 + (x - cx) * s, 760 - (y - cy) * s

    img = Image.new("RGB", (W, H), SEA)
    d = ImageDraw.Draw(img)
    for f in data["features"]:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        fill = (70, 64, 56) if f["properties"].get("ADM0_A3") == "SWE" else (46, 44, 41)
        for poly in polys:
            ring = poly[0]
            if (
                max(p[0] for p in ring) < 0
                or min(p[0] for p in ring) > 40
                or max(p[1] for p in ring) < 48
            ):
                continue
            d.polygon([proj(p[0], p[1]) for p in ring], fill=fill, outline=(80, 76, 70))
    x, y = proj(18.07, 59.33)
    d.ellipse((x - 18, y - 18, x + 18, y + 18), fill=YELLOW, outline=(10, 10, 10), width=4)
    d.text((x - 30, y), "STOCKHOLM", font=font(40), fill=YELLOW, anchor="rm")
    d.text(
        (W / 2, 1180), "BALTIK DENİZİ · az tuzlu su", font=font(44, MED), fill=WHITE, anchor="mm"
    )
    fade = Image.new("L", (W, H), 0)
    ImageDraw.Draw(fade).rectangle((0, 150, W, 1250), fill=255)
    img = Image.composite(
        img, Image.new("RGB", (W, H), BG), fade.filter(ImageFilter.GaussianBlur(50))
    )
    d = ImageDraw.Draw(img)
    d.text((W / 2, 1620), "333 YIL", font=font(190), fill=YELLOW, anchor="mm")
    d.text((W / 2, 1760), "1628 – 1961", font=font(56, MED), fill=WHITE, anchor="mm")
    return grain(img)


def king_frames() -> None:
    king = HERE / "img" / "king.jpg"
    if not king.is_file():
        print("king.jpg yok; 'sen olsan' ve 'usta/kral' kareleri atlandı")
        return
    k = ImageOps.grayscale(Image.open(king)).convert("RGB")
    # "SEN OLSAN?"
    s = max(W / k.width, H / k.height)
    kk = k.resize((int(k.width * s), int(k.height * s)), Image.Resampling.LANCZOS)
    kk = kk.crop(((kk.width - W) // 2, 0, (kk.width - W) // 2 + W, H))
    arr = np.asarray(kk).astype(np.float32) * np.array([1.0, 0.92, 0.78]) * 0.75
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.text(
        (W / 2, 1620),
        "SEN OLSAN?",
        font=font(150),
        fill=YELLOW,
        anchor="mm",
        stroke_width=10,
        stroke_fill=(0, 0, 0),
    )
    img.save(HERE / "img" / "sen_olsan.png")
    # master / king split
    img = Image.new("RGB", (W, H), BG)
    half = k.resize((int(k.width * H / k.height), H), Image.Resampling.LANCZOS)
    half = half.crop(((half.width - W // 2) // 2, 0, (half.width - W // 2) // 2 + W // 2, H))
    img.paste(half, (W // 2, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((W // 2 - 4, 0, W // 2 + 4, H), fill=YELLOW)
    d.text((W // 4, 760), "?", font=font(420), fill=(60, 60, 60), anchor="mm")
    for x, a, b in ((W // 4, "ÖLMÜŞ", "USTA"), (3 * W // 4, "ÖLÇÜLERİ VEREN", "KRAL")):
        d.text(
            (x, 1560),
            a,
            font=font(46),
            fill=WHITE,
            anchor="mm",
            stroke_width=6,
            stroke_fill=(0, 0, 0),
        )
        d.text(
            (x, 1650),
            b,
            font=font(110),
            fill=YELLOW,
            anchor="mm",
            stroke_width=8,
            stroke_fill=(0, 0, 0),
        )
    grain(img).save(HERE / "img" / "usta_kral.png")


def main(geo: Path) -> None:
    out = HERE / "img"
    out.mkdir(exist_ok=True)
    stability(0, -1).save(out / "stab_0.png")
    stability(-6, -1).save(out / "stab_1.png")
    stability(14, 1).save(out / "stab_2.png")
    distance().save(out / "distance.png")
    inquiry().save(out / "inquiry.png")
    baltic(geo).save(out / "baltic.png")
    king_frames()
    print("ok")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
