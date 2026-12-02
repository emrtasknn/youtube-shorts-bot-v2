"""Drawn frames (1080x1920) for the 3 Aralık heart transplant Short.

    python docs/longform/kalp-nakli/make_graphics.py <ne_50m_admin_0_countries.geojson>

ECG lines and a name card are pure typography/geometry; the map uses Natural Earth
borders (public domain). No generated imagery.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BOLD = str(REPO / "app/studio/assets/fonts/Poppins-Bold.ttf")
MED = str(REPO / "app/studio/assets/fonts/Poppins-Medium.ttf")
W, H = 1080, 1920
BG = (12, 11, 11)
RED = (225, 45, 50)
YELLOW = (255, 205, 0)
WHITE = (236, 232, 224)
GREY = (120, 116, 110)


def grain(img: Image.Image, amt: float = 3.0) -> Image.Image:
    rng = np.random.default_rng(2)
    a = np.asarray(img).astype(np.float32) + rng.standard_normal((H, W))[..., None] * amt
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def glow_line(img: Image.Image, pts: list[tuple[float, float]], color, width: int) -> Image.Image:
    layer = Image.new("RGB", img.size, (0, 0, 0))
    ImageDraw.Draw(layer).line(pts, fill=color, width=width * 3, joint="curve")
    layer = layer.filter(ImageFilter.GaussianBlur(18))
    out = Image.fromarray(np.clip(np.asarray(img).astype(int) + np.asarray(layer).astype(int) * 0.8, 0, 255).astype(np.uint8))
    ImageDraw.Draw(out).line(pts, fill=color, width=width, joint="curve")
    return out


def monitor_grid(img: Image.Image) -> None:
    d = ImageDraw.Draw(img)
    for x in range(0, W, 60):
        d.line((x, 420, x, 1260), fill=(28, 26, 26), width=1)
    for y in range(420, 1261, 60):
        d.line((0, y, W, y), fill=(28, 26, 26), width=1)


def ecg(beat: bool) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    monitor_grid(img)
    y0 = 840
    pts: list[tuple[float, float]] = []
    if not beat:
        for x in range(0, W + 1, 6):
            pts.append((x, y0 + (6 * math.sin(x / 37) if x < 300 else 0)))
        color = (180, 60, 60)
    else:
        period = 360
        for x in range(0, W + 1, 3):
            t = x % period
            y = y0
            if 60 < t < 90:
                y -= 30 * math.sin((t - 60) / 30 * math.pi)  # P
            elif 120 <= t < 135:
                y += (t - 120) * 4  # Q
            elif 135 <= t < 160:
                y -= (t - 135) * 18 - 60  # R up
            elif 160 <= t < 185:
                y -= 390 - (t - 160) * 20  # R down
            elif 185 <= t < 200:
                y += 110 - (t - 185) * 7.3  # S
            elif 230 < t < 290:
                y -= 55 * math.sin((t - 230) / 60 * math.pi)  # T
            pts.append((x, y))
        color = RED
    img = glow_line(img, pts, color, 7)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(MED, 40)
    d.text((60, 470), "BPM", font=f, fill=GREY)
    d.text((60, 520), "72" if beat else "--", font=ImageFont.truetype(BOLD, 120), fill=color)
    return grain(img)


def name_card() -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((W / 2, 640), "DONÖR", font=ImageFont.truetype(MED, 48), fill=GREY, anchor="mm")
    d.text((W / 2, 760), "DENISE DARVALL", font=ImageFont.truetype(BOLD, 96), fill=WHITE, anchor="mm")
    d.rectangle((W / 2 - 80, 840, W / 2 + 80, 848), fill=RED)
    d.text((W / 2, 960), "25 YAŞINDA", font=ImageFont.truetype(BOLD, 72), fill=RED, anchor="mm")
    d.text((W / 2, 1060), "2 ARALIK 1967 · TRAFİK KAZASI", font=ImageFont.truetype(MED, 44), fill=WHITE, anchor="mm")
    return grain(img)


# ---------- map: Cape Town -> Ankara ----------
LON0, LAT0 = 22.0, 3.0
BBOX = (-8.0, -37.0, 50.0, 45.0)
MAP_TOP, MAP_BOTTOM = 180, 1320


def laea(lon: float, lat: float) -> tuple[float, float]:
    lo, la, lo0, la0 = map(math.radians, (lon, lat, LON0, LAT0))
    k = math.sqrt(2 / (1 + math.sin(la0) * math.sin(la) + math.cos(la0) * math.cos(la) * math.cos(lo - lo0)))
    return (
        k * math.cos(la) * math.sin(lo - lo0),
        k * (math.cos(la0) * math.sin(la) - math.sin(la0) * math.cos(la) * math.cos(lo - lo0)),
    )


def projector():
    c = [laea(lo, la) for lo in np.linspace(BBOX[0], BBOX[2], 30) for la in (BBOX[1], BBOX[3])]
    c += [laea(lo, la) for la in np.linspace(BBOX[1], BBOX[3], 30) for lo in (BBOX[0], BBOX[2])]
    xs, ys = [p[0] for p in c], [p[1] for p in c]
    s = min((W - 60) / (max(xs) - min(xs)), (MAP_BOTTOM - MAP_TOP) / (max(ys) - min(ys)))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

    def proj(lon: float, lat: float) -> tuple[float, float]:
        x, y = laea(lon, lat)
        return W / 2 + (x - cx) * s, (MAP_TOP + MAP_BOTTOM) / 2 - (y - cy) * s

    return proj


def route_map(geo: Path) -> Image.Image:
    proj = projector()
    data = json.loads(geo.read_text(encoding="utf-8"))
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for f in data["features"]:
        code = f["properties"].get("ADM0_A3", "")
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        fill = (44, 42, 39)
        if code == "ZAF":
            fill = (120, 40, 42)
        elif code == "TUR":
            fill = (150, 120, 20)
        for poly in polys:
            ring = poly[0]
            lons = [p[0] for p in ring]
            lats = [p[1] for p in ring]
            if max(lons) < BBOX[0] - 8 or min(lons) > BBOX[2] + 8 or max(lats) < BBOX[1] - 8 or min(lats) > BBOX[3] + 8:
                continue
            d.polygon([proj(p[0], p[1]) for p in ring], fill=fill, outline=(70, 66, 60))
    cape, ank = (18.42, -33.92), (32.85, 39.93)
    p0, p1 = proj(*cape), proj(*ank)
    # dashed great-circle-ish arc bulging west
    pts = []
    for i in range(101):
        t = i / 100
        x = p0[0] + (p1[0] - p0[0]) * t - math.sin(t * math.pi) * 260
        y = p0[1] + (p1[1] - p0[1]) * t
        pts.append((x, y))
    for i in range(0, 100, 4):
        d.line(pts[i : i + 2], fill=YELLOW, width=8)
    for (x, y), col in ((p0, RED), (p1, YELLOW)):
        d.ellipse((x - 20, y - 20, x + 20, y + 20), fill=col, outline=(10, 10, 10), width=4)
    fb, fm = ImageFont.truetype(BOLD, 44), ImageFont.truetype(MED, 34)

    def tag(x, y, a, b, col, left):
        w = max(fb.getlength(a), fm.getlength(b)) + 40
        x0 = x - w - 34 if left else x + 34
        d.rounded_rectangle((x0, y - 58, x0 + w, y + 58), 14, fill=(10, 10, 10))
        d.text((x0 + 20, y - 22), a, font=fb, fill=col, anchor="lm")
        d.text((x0 + 20, y + 26), b, font=fm, fill=WHITE, anchor="lm")

    tag(*p0, "CAPE TOWN", "3 Aralık 1967", RED, left=False)
    tag(*p1, "ANKARA", "Kasım 1968", YELLOW, left=True)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rectangle((0, MAP_TOP + 30, W, MAP_BOTTOM - 30), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(40))
    img = Image.composite(img, Image.new("RGB", (W, H), BG), mask)
    return grain(img)


def main(geo: Path) -> None:
    out = HERE / "img"
    out.mkdir(exist_ok=True)
    ecg(False).save(out / "ecg_flat.png")
    ecg(True).save(out / "ecg_beat.png")
    name_card().save(out / "darvall_card.png")
    route_map(geo).save(out / "route_map.png")
    print("ok")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
