"""Map frames (1080x1920) for the 5 Aralık women's suffrage Short.

    python docs/longform/kadin-oy-hakki/make_maps.py <ne_50m_admin_0_countries.geojson>

Borders: Natural Earth 1:50m admin-0 (public domain). Lambert azimuthal equal-area
projection centred on Europe. Each frame is one state of the animation; the Studio
renderer cuts between them with its usual camera move.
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
LON0, LAT0 = 20.0, 49.0
BBOX = (-5.5, 35.0, 45.5, 66.0)  # lon/lat window
MAP_TOP, MAP_BOTTOM = 170, 1300

BG = (14, 13, 12)
LAND = (44, 42, 39)
EDGE = (70, 66, 60)
YELLOW = (255, 205, 0)
WHITE = (236, 232, 224)
RED = (215, 38, 43)

YEARS = {"TUR": 1934, "FIN": 1906, "FRA": 1944, "ITA": 1945, "BEL": 1948, "GRC": 1952, "CHE": 1971}
LABEL_AT = {  # lon/lat of each year label
    "TUR": (34.5, 39.2), "FIN": (26.0, 63.0), "FRA": (0.8, 46.2), "ITA": (14.2, 41.8),
    "BEL": (2.0, 52.3), "GRC": (22.2, 39.4), "CHE": (8.2, 51.3),
}
APPENZELL = (9.41, 47.33)


def laea(lon: float, lat: float) -> tuple[float, float]:
    lo, la, lo0, la0 = map(math.radians, (lon, lat, LON0, LAT0))
    k = math.sqrt(2 / (1 + math.sin(la0) * math.sin(la) + math.cos(la0) * math.cos(la) * math.cos(lo - lo0)))
    x = k * math.cos(la) * math.sin(lo - lo0)
    y = k * (math.cos(la0) * math.sin(la) - math.sin(la0) * math.cos(la) * math.cos(lo - lo0))
    return x, y


def make_projector() -> tuple:
    corners = [laea(lo, la) for lo in np.linspace(BBOX[0], BBOX[2], 30) for la in (BBOX[1], BBOX[3])]
    corners += [laea(lo, la) for la in np.linspace(BBOX[1], BBOX[3], 30) for lo in (BBOX[0], BBOX[2])]
    xs, ys = [c[0] for c in corners], [c[1] for c in corners]
    sx = (W - 40) / (max(xs) - min(xs))
    sy = (MAP_BOTTOM - MAP_TOP) / (max(ys) - min(ys))
    s = min(sx, sy) * 0.98
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

    def proj(lon: float, lat: float) -> tuple[float, float]:
        x, y = laea(lon, lat)
        return W / 2 + (x - cx) * s, (MAP_TOP + MAP_BOTTOM) / 2 - (y - cy) * s

    return proj


def load(geo: Path) -> list[tuple[str, list[list[tuple[float, float]]]]]:
    data = json.loads(geo.read_text(encoding="utf-8"))
    out = []
    for f in data["features"]:
        code = f["properties"].get("ADM0_A3", "")
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        rings = []
        for poly in polys:
            ring = poly[0]
            lons = [p[0] for p in ring]
            lats = [p[1] for p in ring]
            if max(lons) < BBOX[0] - 5 or min(lons) > BBOX[2] + 5 or max(lats) < BBOX[1] - 5 or min(lats) > BBOX[3] + 5:
                continue
            rings.append([(p[0], p[1]) for p in ring])
        if rings:
            out.append((code, rings))
    return out


def grain(img: Image.Image) -> Image.Image:
    rng = np.random.default_rng(1)
    a = np.asarray(img).astype(np.float32)
    a += rng.standard_normal(a.shape[:2])[..., None] * 3.0
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def frame(countries, proj, lit: dict[str, tuple], labels: list[str], counter: str,
          counter_color=WHITE, question: bool = False, appenzell: bool = False) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for code, rings in countries:
        fill = lit.get(code, LAND)
        for ring in rings:
            pts = [proj(lo, la) for lo, la in ring]
            d.polygon(pts, fill=fill, outline=EDGE)
    f = ImageFont.truetype(BOLD, 40)
    for code in labels:
        x, y = proj(*LABEL_AT[code])
        t = str(YEARS[code])
        tw = f.getlength(t)
        col = YELLOW if code == "TUR" else (RED if code == "CHE" else WHITE)
        d.rounded_rectangle((x - tw / 2 - 14, y - 30, x + tw / 2 + 14, y + 30), 12, fill=(10, 10, 10))
        d.text((x, y), t, font=f, fill=col, anchor="mm")
    if lit.get("CHE") == RED:
        x, y = proj(8.2, 46.8)
        d.ellipse((x - 70, y - 70, x + 70, y + 70), outline=RED, width=8)
    if question:
        x, y = proj(8.2, 46.8)
        d.ellipse((x - 46, y - 46, x + 46, y + 46), fill=RED)
        d.text((x, y + 2), "?", font=ImageFont.truetype(BOLD, 64), fill=WHITE, anchor="mm")
    if appenzell:
        x, y = proj(*APPENZELL)
        d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=YELLOW, outline=(10, 10, 10), width=3)
        lab = "APPENZELL · 1990"
        fl = ImageFont.truetype(BOLD, 34)
        tw = fl.getlength(lab)
        d.rounded_rectangle((x + 24, y - 26, x + 24 + tw + 24, y + 26), 10, fill=(10, 10, 10))
        d.text((x + 36, y), lab, font=fl, fill=YELLOW, anchor="lm")
    # soft fade of the map edges into the background
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rectangle((0, MAP_TOP + 30, W, MAP_BOTTOM - 30), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(40))
    img = Image.composite(img, Image.new("RGB", (W, H), BG), mask)
    d = ImageDraw.Draw(img)
    if counter:
        d.text((W / 2, 1555), "YIL", font=ImageFont.truetype(MED, 40), fill=(150, 145, 135), anchor="mm")
        d.text((W / 2, 1680), counter, font=ImageFont.truetype(BOLD, 190), fill=counter_color, anchor="mm")
    return grain(img)


def main(geo: Path) -> None:
    countries = load(geo)
    proj = make_projector()
    out = HERE / "img"
    out.mkdir(exist_ok=True)
    T = {"TUR": YELLOW}
    states = {
        "map_q": frame(countries, proj, {}, [], "", question=True),
        "map_1934": frame(countries, proj, T, ["TUR"], "1934", YELLOW),
        "map_1906": frame(countries, proj, {**T, "FIN": WHITE}, ["TUR", "FIN"], "1906"),
        "map_1944": frame(countries, proj, {**T, "FIN": WHITE, "FRA": WHITE}, ["TUR", "FIN", "FRA"], "1944"),
        "map_1945": frame(countries, proj, {**T, "FIN": WHITE, "FRA": WHITE, "ITA": WHITE}, ["TUR", "FIN", "FRA", "ITA"], "1945"),
        "map_1948": frame(countries, proj, {**T, "FIN": WHITE, "FRA": WHITE, "ITA": WHITE, "BEL": WHITE}, ["TUR", "FIN", "FRA", "ITA", "BEL"], "1948"),
        "map_1952": frame(countries, proj, {**T, "FIN": WHITE, "FRA": WHITE, "ITA": WHITE, "BEL": WHITE, "GRC": WHITE}, ["TUR", "FIN", "FRA", "ITA", "BEL", "GRC"], "1952"),
    }
    every = {**T, "FIN": WHITE, "FRA": WHITE, "ITA": WHITE, "BEL": WHITE, "GRC": WHITE}
    states["map_che_q"] = frame(countries, proj, {**every, "CHE": RED}, ["TUR", "FIN", "FRA", "ITA", "BEL", "GRC"], "1952", question=True)
    states["map_1971"] = frame(countries, proj, {**every, "CHE": RED}, list(YEARS), "1971", RED)
    states["map_1990"] = frame(countries, proj, {**every, "CHE": RED}, ["TUR"], "1990", YELLOW, appenzell=True)
    for name, im in states.items():
        im.save(out / f"{name}.png")
    print(", ".join(states))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
