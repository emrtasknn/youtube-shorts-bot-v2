"""Timeline, frames, audio mix and final encode for the episode.

  python render.py timeline   -> build/timeline.json + ../subtitles.srt
  python render.py audio      -> ../audio/{voice,music,sfx,mix}.wav
  python render.py video      -> build/video.mp4 (4 parallel chunks)
  python render.py mux        -> ../final.mp4
  python render.py preview T  -> build/preview_T.png (single frame at time T)
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
EP = HERE.parent
BUILD = HERE / "build"
W, H, FPS = 1920, 1080, 24
CW, CH = 2112, 1188  # canvas with 10% margin for camera moves
SR = 48000
FONT_SERIF = str(HERE / "fonts/PlayfairDisplay.ttf")
FONT_SANS = str(HERE / "fonts/Poppins-Medium.ttf")
FONT_SANS_B = str(HERE / "fonts/Poppins-Bold.ttf")

LEAD = 0.5          # silence before the first line of a scene
GAP = 0.38          # between sentences
GAP_Q = 0.6         # after a question
TAIL = 0.55         # after the last line of a scene
CHAPTER_PAD = 1.4   # extra air at the start of a chapter
TITLE_CARD = 5.0    # title card after S03
XFADE = 0.7

# --------------------------------------------------------------------------- timeline

ONES = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9}
TENS = {"on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50, "altmış": 60, "yetmiş": 70, "seksen": 80, "doksan": 90}
NUMW = {**ONES, **TENS, "yüz": 100, "bin": 1000}


CASE_SUFFIX = {"de", "da", "te", "ta", "den", "dan", "ten", "tan", "e", "a", "ye", "ya", "i", "ı", "u", "ü",
               "yi", "yı", "yu", "yü", "in", "ın", "un", "ün", "nin", "nın", "nun", "nün"}


def _lower(w: str) -> str:
    return w.replace("İ", "i").replace("I", "ı").lower()


def _split_suffix(w: str) -> tuple[str, str]:
    for base in sorted(NUMW, key=len, reverse=True):
        if w.startswith(base) and w != base and w[len(base):] in CASE_SUFFIX:
            return base, w[len(base):]
    return w, ""


def digits(text: str) -> str:
    """Turn spelled Turkish numbers >= 10 into digits for subtitles: 'bin sekiz yüz kırk yedide' -> 1847'de."""
    toks = text.split(" ")
    out: list[str] = []
    i = 0
    while i < len(toks):
        j, total, cur, suffix, punct = i, 0, 0, "", ""
        words = []
        while j < len(toks):
            raw = toks[j]
            m = re.match(r"^(.*?)([.,!?:;]*)$", raw)
            w, p = m.group(1), m.group(2)
            lw = _lower(w)
            base, suf = (lw, "") if lw in NUMW else _split_suffix(lw)
            if base not in NUMW or (words and suffix) or (lw == "bir" and not words and j + 1 < len(toks) and _lower(toks[j + 1]).rstrip(".,") not in NUMW):
                break
            if suf and not words and base in ("on", "yüz", "bin"):
                break
            v = NUMW[base]
            if v == 1000:
                total += (cur or 1) * 1000; cur = 0
            elif v == 100:
                cur = (cur or 1) * 100
            else:
                cur += v
            words.append(w); suffix, punct = suf, p
            j += 1
            if p or suf:
                break
        val = total + cur
        sval = str(val) if (val < 1000 or 1800 <= val <= 2100) else f"{val:,}".replace(",", ".")
        if words and val >= 10 and not (len(words) == 1 and words[0].lower() in ("yüz", "on") and not suffix):
            if suffix:
                # apostrophe + suffix, softening handled by keeping the spoken suffix
                out.append(f"{sval}'{suffix}{punct}")
            else:
                out.append(f"{sval}{punct}")
            i = j
        else:
            out.append(toks[i]); i += 1
    return " ".join(out)


def srt_time(t: float) -> str:
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def chunk_sub(text: str, start: float, end: float, maxc: int = 84) -> list[tuple[str, float, float]]:
    """Split a sentence into <= 2-line cues of ~42 chars, timed by character share."""
    words = text.split()
    cues, cur = [], []
    for w in words:
        if cur and len(" ".join(cur + [w])) > maxc:
            cues.append(cur); cur = []
        cur.append(w)
    if cur:
        cues.append(cur)
    total = sum(len(" ".join(c)) for c in cues)
    out, t = [], start
    for c in cues:
        s = " ".join(c); d = (end - start) * len(s) / total
        # two lines, balanced
        if len(s) > 42:
            best = min(range(1, len(c)), key=lambda k: abs(len(" ".join(c[:k])) - len(" ".join(c[k:]))))
            s = " ".join(c[:best]) + "\n" + " ".join(c[best:])
        out.append((s, t, t + d)); t += d
    return out


def build_timeline() -> dict:
    scenes = json.loads((EP / "scenes.json").read_text())["scenes"]
    lines = json.loads((EP / "audio/lines.json").read_text())
    t = 0.0
    tl, voice, subs, chapters = [], [], [], []
    title = None
    last_ch = 0
    for s in scenes:
        if s["chapter"] != last_ch:
            if last_ch:
                t += CHAPTER_PAD
            chapters.append(dict(n=s["chapter"], title=s["chapter_title"], t=t))
            last_ch = s["chapter"]
        start = t
        t += LEAD
        keys = sorted((k for k in lines if lines[k]["scene"] == s["id"]), key=lambda k: lines[k]["index"])
        for n, k in enumerate(keys):
            L = lines[k]
            voice.append(dict(file=L["file"], at=round(t, 3)))
            subs += chunk_sub(digits(L["text"]), t, t + L["duration"])
            t += L["duration"]
            if n + 1 < len(keys):
                t += GAP_Q if L["text"].rstrip().endswith("?") else GAP
        t += TAIL
        end = t
        # shot split weighted equally, first shot a bit longer
        k = len(s["shots"]); dur = end - start
        weights = [1.15] + [1.0] * (k - 1)
        acc = start
        shots = []
        for sh, w in zip(s["shots"], weights):
            d = dur * w / sum(weights)
            shots.append(dict(sh, start=round(acc, 3), end=round(acc + d, 3))); acc += d
        tl.append(dict(id=s["id"], chapter=s["chapter"], start=round(start, 3), end=round(end, 3), music=s["music"],
                       sfx=s["sfx"], transition=s["transition"], shots=shots))
        if s["id"] == "S03":
            title = dict(start=round(t, 3), end=round(t + TITLE_CARD, 3))
            tl.append(dict(id="TITLE", chapter=1, start=title["start"], end=title["end"], music="rise_hit",
                           sfx=["wind_strong", "hit_low"], transition="dip_black", shots=[]))
            t += TITLE_CARD
    end_card = dict(start=round(t, 3), end=round(t + 6.0, 3))
    tl.append(dict(id="END", chapter=10, start=end_card["start"], end=end_card["end"], music="finale", sfx=["wind_soft"],
                   transition="fade_out", shots=[]))
    t += 6.0
    BUILD.mkdir(exist_ok=True)
    data = dict(duration=round(t, 3), scenes=tl, voice=voice, subs=subs, chapters=chapters, title=title, end_card=end_card)
    (BUILD / "timeline.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
    with open(EP / "subtitles.srt", "w") as f:
        for i, (txt, a, b) in enumerate(subs, 1):
            f.write(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{txt}\n\n")
    print("duration", round(t, 1), "s =", f"{int(t // 60)}:{int(t % 60):02d}", "| cues", len(subs))
    return data


# --------------------------------------------------------------------------- images

def resolve(file: str) -> Path:
    p = EP / file
    if p.exists():
        return p
    for ext in (".jpg", ".jpeg", ".png", ".JPG"):
        if (EP / (file + ext)).exists():
            return EP / (file + ext)
    raise FileNotFoundError(file)


def grade(img: np.ndarray, kind: str) -> np.ndarray:
    """img float32 0..1 BGR. Cold, slightly desaturated cinematic grade."""
    lum = img @ np.array([0.114, 0.587, 0.299], np.float32)
    sat = 0.78 if kind == "generated" else 0.85
    img = lum[..., None] + (img - lum[..., None]) * sat
    if kind in ("generated", "user"):
        img = img * np.array([1.06, 1.0, 0.94], np.float32)           # push blue, pull red
        img = np.clip((img - 0.5) * 1.08 + 0.5, 0, 1)                  # contrast
        img = img ** 1.05
    else:
        img = img * np.array([1.02, 1.0, 0.98], np.float32)
    return np.clip(img, 0, 1)


@lru_cache(maxsize=6)
def canvas(file: str, kind: str) -> np.ndarray:
    """Prepared CW x CH float32 canvas for a shot."""
    im = Image.open(resolve(file)).convert("RGB")
    w, h = im.size
    ar = w / h
    if kind != "generated" and (ar < 1.45 or w < 1100):
        # framed presentation: blurred backdrop + the whole image, never cropped
        bg = im.resize((CW, int(CW / ar)) if ar < CW / CH else (int(CH * ar), CH), Image.LANCZOS)
        bg = bg.crop(((bg.width - CW) // 2, (bg.height - CH) // 2, (bg.width - CW) // 2 + CW, (bg.height - CH) // 2 + CH))
        bg = bg.filter(ImageFilter.GaussianBlur(40))
        bga = np.asarray(bg, np.float32) / 255 * 0.35
        th = int(CH * 0.80); tw = int(th * ar)
        if tw > CW * 0.86:
            tw = int(CW * 0.86); th = int(tw / ar)
        fg = np.asarray(im.resize((tw, th), Image.LANCZOS), np.float32) / 255
        out = bga.copy()
        y0, x0 = (CH - th) // 2, (CW - tw) // 2
        sh = np.zeros((CH, CW), np.float32); sh[y0 + 14:y0 + th + 14, x0 + 10:x0 + tw + 10] = 1
        sh = cv2.GaussianBlur(sh, (0, 0), 18)
        out *= (1 - 0.6 * sh[..., None])
        out[y0:y0 + th, x0:x0 + tw] = fg
        arr = out
    else:
        s = max(CW / w, CH / h)
        im2 = im.resize((math.ceil(w * s), math.ceil(h * s)), Image.LANCZOS)
        l, tp = (im2.width - CW) // 2, (im2.height - CH) // 2
        arr = np.asarray(im2.crop((l, tp, l + CW, tp + CH)), np.float32) / 255
        if kind == "generated":
            blur = cv2.GaussianBlur(arr, (0, 0), 1.2)
            arr = np.clip(arr + (arr - blur) * 0.6, 0, 1)   # unsharp after upscale
    arr = arr[..., ::-1].copy()  # RGB -> BGR
    return grade(arr, kind)


def ease(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


MOVES = {  # (zoom0, zoom1, dx0, dx1, dy0, dy1) in canvas-relative units
    "in": (1.00, 1.09, 0, 0, 0, 0), "out": (1.09, 1.00, 0, 0, 0, 0),
    "left": (1.05, 1.05, 0.035, -0.035, 0, 0), "right": (1.05, 1.05, -0.035, 0.035, 0, 0),
    "up": (1.05, 1.07, 0, 0, 0.03, -0.03), "down": (1.05, 1.07, 0, 0, -0.03, 0.03),
    "drift": (1.02, 1.06, -0.015, 0.015, 0.01, -0.01),
}


def shot_frame(sh: dict, t: float) -> np.ndarray:
    kind = sh["source"]
    can = canvas(sh["file"], kind)
    p = ease((t - sh["start"]) / max(0.1, sh["end"] - sh["start"]))
    z0, z1, dx0, dx1, dy0, dy1 = MOVES.get(sh["move"], MOVES["in"])
    z = z0 + (z1 - z0) * p
    dx = (dx0 + (dx1 - dx0) * p) * W; dy = (dy0 + (dy1 - dy0) * p) * H
    # map canvas centre to output centre with zoom so that zoom 1.0 shows CW/1.1 wide region
    scale = z * 1.1 * W / CW
    M = np.array([[scale, 0, W / 2 - scale * CW / 2 + dx], [0, scale, H / 2 - scale * CH / 2 + dy]], np.float32)
    return cv2.warpAffine(can, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# --------------------------------------------------------------------------- overlays

rng = np.random.default_rng(7)
_YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIGNETTE = (1 - 0.32 * (((_XX - W / 2) / (W / 2)) ** 2 + ((_YY - H / 2) / (H / 2)) ** 2) ** 1.4).clip(0.35, 1)[..., None].astype(np.float32)
GRAIN = [(rng.standard_normal((H // 2, W // 2)).astype(np.float32)) for _ in range(6)]
FOG = cv2.resize(cv2.GaussianBlur(rng.random((270, 960)).astype(np.float32), (0, 0), 18), (W * 2, H))
FOG = (FOG - FOG.min()) / (FOG.max() - FOG.min())
N_SNOW = 260
SNOW = np.stack([rng.uniform(0, W, N_SNOW), rng.uniform(0, H, N_SNOW), rng.uniform(0.5, 2.6, N_SNOW),
                 rng.uniform(40, 160, N_SNOW), rng.uniform(-40, 40, N_SNOW)], 1)

OUTDOOR = {"wind_strong", "wind_mid", "footsteps_snow", "sledge", "ice_crack", "ice_creak"}


def snow(img: np.ndarray, t: float, amount: float) -> None:
    layer = np.zeros((H, W), np.float32)
    x = (SNOW[:, 0] + SNOW[:, 4] * t + 30 * np.sin(t * 0.7 + SNOW[:, 1])) % W
    y = (SNOW[:, 1] + SNOW[:, 3] * t) % H
    for xi, yi, r in zip(x.astype(int), y.astype(int), SNOW[:, 2]):
        cv2.circle(layer, (int(xi), int(yi)), max(1, int(r)), 0.8 if r > 1.5 else 0.5, -1, cv2.LINE_AA)
    layer = cv2.GaussianBlur(layer, (0, 0), 1.0)
    img += layer[..., None] * amount


@lru_cache(maxsize=64)
def text_rgba(text: str, size: int, font: str, color=(235, 238, 242), shadow=True, track: int = 0, weight: str = "") -> np.ndarray:
    f = ImageFont.truetype(font, size)
    if weight:
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    tmp = ImageDraw.Draw(Image.new("L", (10, 10)))
    if track:
        text_w = sum(tmp.textlength(c, font=f) + track for c in text)
    else:
        text_w = tmp.textlength(text, font=f)
    bb = tmp.textbbox((0, 0), "ÇĞİÖŞÜgjpqy", font=f)
    wpx, hpx = int(text_w) + 40, bb[3] + 30
    im = Image.new("RGBA", (wpx, hpx), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def draw(dd, fill, off=(0, 0)):
        x = 20 + off[0]
        if track:
            for c in text:
                dd.text((x, 10 + off[1]), c, font=f, fill=fill); x += tmp.textlength(c, font=f) + track
        else:
            dd.text((x, 10 + off[1]), text, font=f, fill=fill)
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); draw(ImageDraw.Draw(sh), (0, 0, 0, 200), (2, 3))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(4)))
        d = ImageDraw.Draw(im)
    draw(d, (*color, 255))
    a = np.asarray(im, np.float32) / 255
    return np.concatenate([a[..., 2::-1], a[..., 3:4]], 2)  # BGRA


def blit(img: np.ndarray, rgba: np.ndarray, x: int, y: int, alpha: float = 1.0) -> None:
    h, w = rgba.shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = src[..., 3:4] * alpha
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + src[..., :3] * a


def label(img: np.ndarray, text: str, alpha: float) -> None:
    rgba = text_rgba(text, 24, FONT_SANS, (225, 230, 236), True, 2)
    # small dark plate for legibility
    h, w = rgba.shape[:2]
    x, y = 54, 40
    img[y + 6:y + h - 6, x + 8:x + w - 8] *= (1 - 0.35 * alpha)
    blit(img, rgba, x, y, alpha * 0.92)


def fade_in_out(t: float, a: float, b: float, f: float = 0.6) -> float:
    return max(0.0, min(1.0, (t - a) / f, (b - t) / f))


# --------------------------------------------------------------------------- frame

class Renderer:
    def __init__(self, tl: dict):
        self.tl = tl
        self.shots = []
        for s in tl["scenes"]:
            for sh in s["shots"]:
                self.shots.append(dict(sh, scene=s["id"], transition=s["transition"], sfx=s["sfx"]))
        self.scene_by_id = {s["id"]: s for s in tl["scenes"]}

    def active(self, t: float):
        res = []
        for i, sh in enumerate(self.shots):
            if sh["start"] - XFADE / 2 <= t < sh["end"] + XFADE / 2:
                res.append((i, sh))
        return res

    def frame(self, t: float) -> np.ndarray:
        tl = self.tl
        img = np.zeros((H, W, 3), np.float32)
        act = self.active(t)
        lab = []
        for i, sh in act:
            # crossfade weight
            a = 1.0
            if t < sh["start"] + XFADE / 2 and i > 0:
                a = (t - (sh["start"] - XFADE / 2)) / XFADE
            if t > sh["end"] - XFADE / 2 and i + 1 < len(self.shots):
                a = min(a, ((sh["end"] + XFADE / 2) - t) / XFADE)
            a = max(0.0, min(1.0, a))
            if a <= 0:
                continue
            f = shot_frame(sh, t)
            if set(sh["sfx"]) & OUTDOOR and "underwater" not in sh["sfx"] and sh["source"] in ("generated", "user"):
                snow(f, t, 0.55 if "wind_strong" in sh["sfx"] else 0.3)
                fo = FOG[:, int((t * 25) % W):int((t * 25) % W) + W][..., None]
                f = f * (1 - 0.10 * fo) + 0.10 * fo * np.array([0.92, 0.88, 0.85], np.float32)
            img += f * a
            lab.append((sh["label"], a * fade_in_out(t, sh["start"], sh["end"], 0.8)))
        # scene-level transitions: dips to black at chapter boundaries
        for s in tl["scenes"]:
            if s["transition"] in ("dip_black", "fade_out") and s["end"] - 0.6 <= t < s["end"] + 0.6:
                img *= min(1.0, abs(t - s["end"]) / 0.6) ** 1.5
            if s["transition"] == "flash_white" and s["end"] - 0.25 <= t < s["end"] + 0.5:
                k = 1 - min(1.0, abs(t - s["end"]) / (0.25 if t < s["end"] else 0.5))
                img = img * (1 - k) + k * 0.97
            if s["transition"] == "fade_in" and t < s["start"] + 1.5:
                img *= ease(t / 1.5)
        # title card
        ti = tl["title"]
        if ti and ti["start"] - 0.3 <= t < ti["end"] + 0.3:
            k = fade_in_out(t, ti["start"], ti["end"], 0.8)
            img *= (1 - k)
            snow(img, t, 0.5 * k)
            sub = text_rgba("BİR GARİP TARİH", 30, FONT_SANS, (180, 200, 220), False, 10)
            big = text_rgba("FRANKLİN SEFERİ", 128, FONT_SERIF, (236, 240, 245), True, 6, "SemiBold")
            low = text_rgba("1845 · Buzun Yuttuğu Gemiler", 44, FONT_SERIF, (200, 214, 228), True, 2, "Regular")
            p = ease((t - ti["start"]) / (ti["end"] - ti["start"]))
            blit(img, sub, (W - sub.shape[1]) // 2, 360, k)
            blit(img, big, (W - big.shape[1]) // 2, 420 - int(10 * p), k)
            blit(img, low, (W - low.shape[1]) // 2, 600, k * ease((t - ti["start"] - 0.8) / 1.0))
        else:
            for text, a in lab:
                if a > 0.02:
                    label(img, text, a)
        # chapter card
        for c in tl["chapters"]:
            if c["n"] == 1:
                continue
            a0 = c["t"] + 0.9
            if a0 <= t < a0 + 4.2:
                k = fade_in_out(t, a0, a0 + 4.2, 0.7)
                n = text_rgba(f"BÖLÜM {c['n']}", 26, FONT_SANS, (170, 196, 222), True, 8)
                tt = text_rgba(c["title"], 60, FONT_SERIF, (240, 242, 246), True, 1, "Medium")
                y = H - 250
                cv2.line(img, (78, y + 2), (78 + int(220 * k), y + 2), (0.85, 0.78, 0.67), 2, cv2.LINE_AA)
                blit(img, n, 58, y + 12, k)
                blit(img, tt, 58, y + 50, k)
        # disclosure at the very start and end card
        if t < 7.0:
            d = text_rgba("Canlandırma görüntüleri ve anlatıcı sesi yapay zekâ ile üretilmiştir.", 22, FONT_SANS, (200, 205, 212), True)
            blit(img, d, (W - d.shape[1]) // 2, H - 70, fade_in_out(t, 1.0, 7.0, 0.8) * 0.85)
        ec = tl["end_card"]
        if t >= ec["start"] - 0.5:
            k = ease((t - ec["start"] + 0.5) / 1.2)
            img *= (1 - 0.85 * k)
            snow(img, t, 0.35 * k)
            ch = text_rgba("BİR GARİP TARİH", 72, FONT_SERIF, (236, 240, 245), True, 8, "SemiBold")
            nx = text_rgba("Kaynakça ve görsel künyeleri açıklamada", 28, FONT_SANS, (180, 196, 214), True, 1)
            blit(img, ch, (W - ch.shape[1]) // 2, 440, k)
            blit(img, nx, (W - nx.shape[1]) // 2, 570, k * ease((t - ec["start"] - 0.6) / 1.0))
            img *= min(1.0, max(0.0, (ec["end"] - t) / 1.2))
        # finishing: vignette, grain
        img *= VIGNETTE
        g = cv2.resize(GRAIN[int(t * FPS) % len(GRAIN)], (W, H), interpolation=cv2.INTER_LINEAR)
        img += g[..., None] * 0.016
        return img

    def frame_u8(self, t: float) -> np.ndarray:
        return (np.clip(self.frame(t), 0, 1) * 255 + 0.5).astype(np.uint8)


def _render_chunk(args):
    idx, f0, f1 = args
    tl = json.loads((BUILD / "timeline.json").read_text())
    r = Renderer(tl)
    out = BUILD / f"chunk{idx:02d}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                          "-maxrate", "8M", "-bufsize", "16M", "-profile:v", "high", "-pix_fmt", "yuv420p", "-g", "48", "-threads", "1", str(out)], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(r.frame_u8(fi / FPS).tobytes())
        if fi % 500 == 0:
            print(f"chunk {idx}: {fi - f0}/{f1 - f0}", flush=True)
    p.stdin.close(); p.wait()
    return str(out)


def render_video(workers: int = 4) -> None:
    tl = json.loads((BUILD / "timeline.json").read_text())
    n = int(round(tl["duration"] * FPS))
    k = workers * 3
    bounds = [(i, n * i // k, n * (i + 1) // k) for i in range(k)]
    with Pool(workers) as pool:
        files = pool.map(_render_chunk, bounds, chunksize=1)
    lst = BUILD / "chunks.txt"
    lst.write_text("".join(f"file '{f}'\n" for f in files))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    str(BUILD / "video.mp4")], check=True)
    print("video ok")


# --------------------------------------------------------------------------- audio

def load_mono(path: Path) -> np.ndarray:
    x, sr = sf.read(path, dtype="float32")
    if x.ndim > 1:
        x = x.mean(1)
    if sr != SR:
        from scipy.signal import resample_poly
        g = math.gcd(sr, SR); x = resample_poly(x, SR // g, sr // g).astype(np.float32)
    return x


def build_audio() -> None:
    import sound
    tl = json.loads((BUILD / "timeline.json").read_text())
    dur = tl["duration"]; n = int(dur * SR)
    voice = np.zeros(n + SR, np.float32)
    for v in tl["voice"]:
        x = load_mono(EP / v["file"])
        x = x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * 0.1   # level each line to the same RMS
        i = int(v["at"] * SR); voice[i:i + len(x)] += x[: len(voice) - i]
    voice = voice[:n]
    # gentle voice EQ: low-cut and a touch of warmth
    voice = sound.hp(voice, 70).astype(np.float32)
    music = sound.music_track(tl["scenes"], dur)
    sfx = sound.sfx_track(tl["scenes"], dur)
    # ducking: envelope of the voice
    env = np.abs(voice)
    k = int(0.25 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    env = np.clip(env / (env.max() + 1e-9) * 3, 0, 1)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    duck = 1 - 0.55 * env
    mix = voice * 1.0 + music * 0.20 * duck + sfx * 0.16 * (1 - 0.35 * env)
    AUD = EP / "audio"
    sf.write(AUD / "voice.wav", voice, SR, subtype="PCM_16")
    sf.write(AUD / "music.wav", music, SR, subtype="PCM_16")
    sf.write(AUD / "sfx.wav", sfx, SR, subtype="PCM_16")
    sf.write(BUILD / "mix_raw.wav", mix.astype(np.float32), SR, subtype="FLOAT")
    # loudness normalisation to YouTube's -14 LUFS, true peak -1.5 dBTP (two-pass loudnorm)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(BUILD / "mix_raw.wav"), "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    js = json.loads(r.stderr[r.stderr.rindex("{"):])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(BUILD / "mix_raw.wav"), "-af", af, "-ar", str(SR),
                    str(AUD / "mix.wav")], check=True)
    print("audio ok", js["input_i"])


def mux() -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(BUILD / "video.mp4"), "-i", str(EP / "audio/mix.wav"),
                    "-i", str(EP / "subtitles.srt"), "-map", "0:v", "-map", "1:a", "-map", "2:s",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-af", "volume=1.2dB", "-c:s", "mov_text",
                    "-metadata:s:s:0", "language=tur", "-metadata:s:a:0", "language=tur",
                    "-metadata", "title=Franklin Seferi (1845) — Bir Garip Tarih", "-movflags", "+faststart",
                    str(EP / "final.mp4")], check=True)
    print("final ok")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "timeline":
        build_timeline()
    elif cmd == "audio":
        build_audio()
    elif cmd == "video":
        render_video(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
    elif cmd == "mux":
        mux()
    elif cmd == "preview":
        tl = json.loads((BUILD / "timeline.json").read_text())
        r = Renderer(tl)
        for ts in sys.argv[2:]:
            cv2.imwrite(str(BUILD / f"preview_{ts}.png"), r.frame_u8(float(ts)))
            print("preview", ts)
