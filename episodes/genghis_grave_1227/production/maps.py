"""Animated parchment maps from Natural Earth (world-atlas npm package, public domain data)."""
import json, math
from functools import lru_cache
from pathlib import Path
import cv2, numpy as np
A = "/home/user/w/atlas/package/land-50m.json"
SS = 2


@lru_cache(1)
def rings():
    d = json.load(open(A)); s, t = d["transform"]["scale"], d["transform"]["translate"]; arcs = []
    for a in d["arcs"]:
        p = np.cumsum(np.array(a, float), 0) * s + t; arcs.append(p)
    out = []
    for g in d["objects"]["land"]["geometries"]:
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        for poly in polys:
            for r in poly:
                out.append(np.concatenate([arcs[i] if i >= 0 else arcs[~i][::-1] for i in r]))
    return out


class Map:
    """Mercator-like map of lon/lat box drawn on a W x H canvas."""
    def __init__(self, W, H, lon0, lon1, latc):
        self.W, self.H, self.lon0, self.k = W, H, lon0, W / math.radians(lon1 - lon0)
        self.yc = self.m(latc)
    @staticmethod
    def m(lat): return math.log(math.tan(math.pi / 4 + math.radians(max(-80, min(82, lat))) / 2))
    def xy(self, lon, lat): return (math.radians(lon - self.lon0) * self.k, self.H / 2 - (self.m(lat) - self.yc) * self.k)
    def base(self, seed=3):
        W, H = self.W, self.H; r = np.random.default_rng(seed)
        mask = np.zeros((H, W), np.uint8)
        pts = []
        for ring in rings():
            if ring[:, 0].max() - ring[:, 0].min() > 359: pass
            p = np.array([self.xy(a, b) for a, b in ring]); 
            if p[:, 0].max() < 0 or p[:, 0].min() > W or p[:, 1].max() < 0 or p[:, 1].min() > H: continue
            pts.append(np.round(p * 8).astype(np.int32))
        cv2.fillPoly(mask, pts, 255, cv2.LINE_AA, 3)
        n = sum(cv2.resize(r.random((H // s + 2, W // s + 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * w for s, w in ((200, .5), (60, .3), (12, .12), (3, .08)))
        m = mask[..., None] / 255.0
        land = np.array([.50, .68, .80], np.float32) * (0.72 + .5 * n[..., None]); sea = np.array([.42, .47, .47], np.float32) * (0.62 + .45 * n[..., None])
        im = land * m + sea * (1 - m)
        edge = cv2.GaussianBlur(mask, (0, 0), 7).astype(np.float32) / 255
        im *= (1 - .55 * np.clip(1 - np.abs(edge - .5) * 2, 0, 1) ** 2)[..., None]
        for q in pts: cv2.polylines(im, [q], True, (.12, .18, .26), 2, cv2.LINE_AA, 3)
        yy, xx = np.mgrid[0:H, 0:W]; v = ((xx / W - .5) ** 2 + (yy / H - .5) ** 2) * 2
        return np.clip(im * (1.05 - .75 * v[..., None]), 0, 1).astype(np.float32)


def border(name="Mongolia"):
    d = json.load(open(A.replace("land-50m", "countries-50m"))); s, t = d["transform"]["scale"], d["transform"]["translate"]; arcs = [np.cumsum(np.array(a, float), 0) * s + t for a in d["arcs"]]
    g = next(g for g in d["objects"]["countries"]["geometries"] if g["properties"]["name"] == name); r = g["arcs"][0] if g["type"] == "Polygon" else max((p[0] for p in g["arcs"]), key=len)
    return np.concatenate([arcs[i] if i >= 0 else arcs[~i][::-1] for i in r])


XIA, BK = (106.2, 38.5), (109.0, 48.75)   # Zhongxing (Yinchuan), Burkhan Khaldun


def bez(a, b, bend, n=120):
    a, b = np.array(a), np.array(b); c = (a + b) / 2 + bend * np.array([-(b - a)[1], (b - a)[0]]); t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b
