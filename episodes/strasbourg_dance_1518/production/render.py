"""Timeline, VFX frames, audio mix, encode.  python render.py timeline|audio|depth|video [workers]|mux|preview T..."""
import json, math, os, re, subprocess, sys
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import episode as ep
cv2.setNumThreads(1)
HERE = Path(__file__).resolve().parent; EP = HERE.parent
B = Path(os.environ.get("BUILD", "/home/user/w/build")); B.mkdir(parents=True, exist_ok=True)
W, H, FPS, SR = 1920, 1080, 24, 48000
CW, CH = 2112, 1188
SERIF, SANS = str(HERE / "fonts/PlayfairDisplay.ttf"), str(HERE / "fonts/Poppins-Medium.ttf")
LEAD, GAP, GAP_Q, GAP_L, TAIL, CH_PAD, TITLE_D, END_D, XF = .45, .34, .55, .5, .7, .35, 4.6, 7.0, .4
SLOW = .92   # same pitch-preserving slow-down as the Franklin narrator
PAUSE = {("S01", 0): .1, ("S01", 1): .3, ("S01", 2): .3, ("S01", 3): .1, ("S01", 4): .5, ("S02", 0): .6, ("S02", 1): .9, ("S02", 3): .4, ("S02", 4): .6, ("S02", 6): 1.0, ("S03", 0): .3, ("S03", 2): .4, ("S03", 3): .4, ("S03", 4): 1.3, ("S03", 5): .5, ("S03", 6): .4, ("S03", 7): 1.2,
         ("S04", 2): .3, ("S04", 3): .7, ("S04", 4): .8, ("S04", 5): .6, ("S05", 1): .7, ("S05", 3): .5, ("S05", 5): 1.6, ("S05", 6): .4, ("S05", 8): .5, ("S05", 9): .8, ("S06", 1): .5, ("S06", 2): .4, ("S06", 3): .3,
         ("S07", 1): .4, ("S07", 3): .5, ("S07", 4): .9, ("S07", 5): .3, ("S07", 7): .7, ("S07", 8): .5, ("S08", 1): .3, ("S08", 2): .4, ("S08", 3): .6, ("S08", 4): .5, ("S08", 5): .4, ("S08", 6): .6, ("S08", 7): .3,
         ("S09", 0): .3, ("S09", 1): .1, ("S09", 2): .5, ("S09", 4): .7, ("S09", 5): .6, ("S09", 6): 1.6, ("S09", 7): 1.8, ("S09", 8): 1.0, ("S09", 9): 1.4, ("S09", 10): 1.8, ("S10", 1): .4, ("S10", 3): .5, ("S10", 4): .6, ("S10", 5): .6, ("S10", 6): 1.6,
         ("S11", 1): .3, ("S11", 3): .8, ("S11", 4): .4, ("S11", 5): .8, ("S12", 1): .3, ("S12", 2): .8, ("S12", 3): 1.4, ("S12", 4): .6, ("S12", 5): 1.0, ("S12", 6): .4, ("S12", 7): 1.8, ("S12", 8): .7, ("S12", 9): .9,
         ("S13", 0): .4, ("S13", 1): 2.2, ("S13", 2): 1.2, ("S13", 3): 1.4, ("S13", 4): .3, ("S13", 7): .5, ("S13", 8): .9, ("S13", 9): .5, ("S13", 10): .9, ("S13", 11): 1.0, ("S13", 12): 1.5, ("S13", 13): 2.4, ("S14", 1): .5, ("S14", 2): 1.0, ("S14", 3): .4, ("S14", 4): .8, ("S14", 5): .7, ("S14", 6): 1.0, ("S14", 7): .5, ("S15", 0): .8}
BIG = {("S10", 1, 0): "15 ?"}           # kinetic type during a line
SRC = {("S10", 0): "Kaynak: Strazburg şehir meclisi kayıtları, Temmuz 1518", ("S10", 1): "Ölümleri anlatan kroniklerden biri: Daniel Specklin, 1587 civarı", ("S10", 2): "Görüş: tarihçi John Waller", ("S14", 0): "Olay gerçek. Saat bizim hikâyemiz."}
CTA = [("sub", "S02", 6, "Yolculuğa katılın"), ("ask", "S08", 6, "Siz olsanız ne yapardınız?"), ("ask", "S15", 0, "Kâğıdın arkasında ne yazıyordu?"), ("sub", "S15", 1, "Cevabı kaçırmayın")]
NAMES = dict(P="APOLONIA", L="KLAUS", H="KOCASI", C="DİN ADAMI")
HARD_IN, HARD_OUT = {"S01", "S02", "S10", "S13", "S15"}, {"S01", "S09", "S12", "S14"}   # straight cuts; the rest dip or flash
num = {"Bin beş yüz on sekiz yılına": "1518 yılına", "Beş yüz yıllık": "500 yıllık", "Beş yüz yıldır": "500 yıldır", "on beş kişinin": "15 kişinin"}
COOL = lambda x, sc: x["id"][0] in "bdn" or x["id"] in ("j01", "j02", "j03", "j06", "j07", "m01", "m02", "m08") or (sc == "S13" and x["id"] == "i02")

def subt(t):
    for a, b in num.items(): t = t.replace(a, b)
    return t


def stime(t):
    ms = int(round(t * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def cues(text, a, b, mx=84):
    out, cur = [], []
    for w in text.split():
        if cur and len(" ".join(cur + [w])) > mx: out.append(cur); cur = []
        cur.append(w)
    out.append(cur); tot = sum(len(" ".join(c)) for c in out); res = []; t = a
    for c in out:
        s = " ".join(c); d = (b - a) * len(s) / tot
        if len(s) > 42:
            k = min(range(1, len(c)), key=lambda k: abs(len(" ".join(c[:k])) - len(" ".join(c[k:])))); s = " ".join(c[:k]) + "\n" + " ".join(c[k:])
        res.append((s, t, t + d)); t += d
    return res


def timeline():
    meta = json.loads((EP / "audio/lines.json").read_text()); t = 0.0; scenes, voice, subs, talk, big, srcs, chapters, title = [], [], [], [], [], [], [], None
    for si, s in enumerate(ep.SCENES):
        if si: t += {"S13": 1.3, "S15": 2.4}.get(s["id"], CH_PAD)
        start = t; chapters.append(dict(n=si + 1, title=s["chapter"], tag=s["tag"], place=s["place"], t=round(t, 3))); t += {"S01": .06, "S02": 1.0, "S13": .9}.get(s["id"], LEAD); ls = []
        for li, (spk, _) in enumerate(s["lines"]):
            ks = sorted((k for k, m in meta.items() if m["scene"] == s["id"] and m["line"] == li), key=lambda k: meta[k]["k"]); a = t
            for n, k in enumerate(ks):
                m = meta[k]; d = m["dur"] / (SLOW if spk == "N" else .96)
                voice.append(dict(key=k, spk=spk, at=round(t, 3), scene=s["id"])); subs += cues(subt(m["text"]), t, t + d)
                if spk != "N": talk.append(dict(spk=spk, text=subt(m["text"]), a=round(t, 3), b=round(t + d + .25, 3)))
                t += d
                if (s["id"], li, n) in BIG: q = BIG[(s["id"], li, n)]; big.append(dict(text=q, a=round(t - d * .75, 3), b=round(t + .3, 3)))
                if n + 1 < len(ks): t += GAP_Q if m["text"].endswith("?") else GAP
            ls.append((a, t))
            if (s["id"], li) in SRC: srcs.append(dict(text=SRC[(s["id"], li)], a=round(a + .4, 3), b=round(t, 3)))
            t += PAUSE.get((s["id"], li), 0) + (GAP_L if li + 1 < len(s["lines"]) else 0)
        t += TAIL if s["id"] not in HARD_OUT else .15; end = t
        at = lambda x: ls[int(x)][0] + (x - int(x)) * (ls[int(x)][1] - ls[int(x)][0]) - (.25 if x else 0)
        shots = [dict(x, start=round(start if i == 0 else at(x["at"]), 3)) for i, x in enumerate(s["shots"])]
        for i, x in enumerate(shots): x["end"] = shots[i + 1]["start"] if i + 1 < len(shots) else round(end, 3); x.pop("prompt")
        cut = []                                                 # long holds become two framings so the picture keeps moving
        for x in shots:
            if x["kind"] != "gen" or x["end"] - x["start"] < 8.6: cut.append(x); continue
            m = round(x["start"] + (x["end"] - x["start"]) * .54, 3); cut += [dict(x, end=m), dict(x, start=m, punch=1.2, move={"in": "right", "out": "left", "left": "in", "right": "in", "up": "in", "down": "in"}[x["move"]])]
        shots = cut
        scenes.append(dict(id=s["id"], start=round(start, 3), end=round(end, 3), beds=s["beds"], tick=s["tick"], tag=s["tag"], lines=[[round(a, 3), round(b, 3)] for a, b in ls],
                           ones=[(n, round(max(0, ls[l][0] + o), 3), g) for n, l, o, g in s["ones"]], shots=shots))
        if s["id"] == "S01": title = dict(start=round(t, 3), end=round(t + TITLE_D, 3)); t += TITLE_D - CH_PAD + .3
    endc = dict(start=round(t, 3), end=round(t + END_D, 3)); t += END_D
    L_ = {x["id"]: x["lines"] for x in scenes}
    cta = [dict(kind=k, text=x, a=round(L_[s][l][0] + .3, 3), b=round(max(L_[s][l][1], L_[s][l][0] + 4.6), 3)) for k, s, l, x in CTA]
    d = dict(cta=cta, duration=round(t, 3), scenes=scenes, voice=voice, subs=subs, talk=talk, big=big, src=srcs, chapters=chapters, title=title, end_card=endc)
    (B / "timeline.json").write_text(json.dumps(d, ensure_ascii=False, indent=1))
    (EP / "subtitles.srt").write_text("".join(f"{i}\n{stime(a)} --> {stime(b)}\n{x}\n\n" for i, (x, a, b) in enumerate(subs, 1)))
    L = [x["end"] - x["start"] for s in scenes for x in s["shots"]]
    print(f"{t:.1f}s {int(t // 60)}:{int(t % 60):02d} shots {len(L)} mean {np.mean(L):.1f} max {max(L):.1f}"); print([(x["id"], round(x["end"] - x["start"], 1)) for s in scenes for x in s["shots"] if x["end"] - x["start"] > 11])
    print(" ".join(f"{int(c['t'] // 60)}:{int(c['t'] % 60):02d} {c['title']};" for c in chapters))


# ------------------------------------------------------------------ images, depth, maps
def depth():
    import torch
    from transformers import pipeline
    torch.set_num_threads(4); p = pipeline("depth-estimation", "depth-anything/Depth-Anything-V2-Small-hf", device="cpu")
    for f in sorted((EP / "assets/generated").glob("*.png")):
        o = B / f"depth_{f.stem}.npy"
        if o.exists() and o.stat().st_mtime > f.stat().st_mtime: continue
        d = np.asarray(p(Image.open(f))["predicted_depth"], np.float32); d = cv2.resize(d.squeeze(), (CW // 4, CH // 4), interpolation=cv2.INTER_AREA)
        lo, hi = np.percentile(d, (2, 98)); np.save(o, cv2.GaussianBlur(np.clip((d - lo) / (hi - lo + 1e-6), 0, 1), (0, 0), 3))


@lru_cache(8)
def canvas(id):
    im = cv2.imread(str(EP / f"assets/generated/{id}.png")); h, w = im.shape[:2]; s = max(CW / w, CH / h)
    im = cv2.resize(im, (math.ceil(w * s), math.ceil(h * s)), interpolation=cv2.INTER_LANCZOS4)[:CH, :CW].astype(np.float32) / 255
    im = np.clip(im + (im - cv2.GaussianBlur(im, (0, 0), 1.6)) * .7, 0, 1)
    lum = im @ np.array([.114, .587, .299], np.float32); im = lum[..., None] + (im - lum[..., None]) * .9
    im = np.clip((im - .5) * 1.06 + .5, 0, 1) ** 1.05
    sh = (1 - lum)[..., None] ** 2; im = im * (1 + sh * np.array([.06, .01, -.05], np.float32))   # cool shadows, warm lights
    dp = np.load(B / f"depth_{id}.npy").astype(np.float32) if (B / f"depth_{id}.npy").exists() else np.zeros((CH // 4, CW // 4), np.float32)
    hot = np.clip((im[..., 2] - .45) * 2, 0, 1) * np.clip((im[..., 2] - im[..., 0]) * 2.5, 0, 1)
    return np.clip(im, 0, 1).astype(np.float32), dp, cv2.GaussianBlur(cv2.resize(hot, (CW // 4, CH // 4)), (0, 0), 6)


ease = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1., max(0., x)))
MOVES = {"in": (1.0, 1.10, 0, 0, 0, 0), "out": (1.10, 1.0, 0, 0, 0, 0), "left": (1.05, 1.06, .03, -.03, 0, 0), "right": (1.05, 1.06, -.03, .03, 0, 0), "up": (1.05, 1.07, 0, 0, -.025, .025), "down": (1.05, 1.07, 0, 0, .025, -.025)}
YY, XX = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32) * 2
rng = np.random.default_rng(7)
nz = lambda t, k: math.sin(t * 7.1 + k) * .5 + math.sin(t * 11.3 + 2 * k) * .3 + math.sin(t * 17.9 + 3 * k) * .2


def shot_img(x, t):
    im, dp, hot = canvas(x["id"]); p = (t - x["start"]) / max(.1, x["end"] - x["start"]); p = .75 * min(1.1, max(-.1, p)) + .25 * ease(p) if 1 else p
    z0, z1, a0, a1, b0, b1 = MOVES[x["move"]]; z = (z0 + (z1 - z0) * p) * x.get('punch', 1); dx, dy = (a0 + (a1 - a0) * p) * W, (b0 + (b1 - b0) * p) * H
    v = x["vfx"]
    bt = math.exp(-((t * 1.0) % 1) * 5.5) if "beat" in v else 0      # soft one-second pulse, no camera shake
    z *= 1 + .007 * bt
    sc = z * 1.03 * W / CW
    mx = (XX - W / 2 - dx) / sc + CW / 2; my = (YY - H / 2 - dy) / sc + CH / 2
    d = cv2.remap(dp, mx / 4, my / 4, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    k = x.get("depth", 1.0); near = d - .45                      # 2.5D: near pixels move more than far ones
    zz = (z / x.get('punch', 1) - 1.05) * .75 * k; sx = -(a0 + (a1 - a0) * p) * W * .55 * k; sy = -(b0 + (b1 - b0) * p) * H * .55 * k
    sway = 7 * k * math.sin(t * .5) + ((13 if "sway" in v else 9) * math.sin(math.pi * t) if "sway" in v or "beat" in v else 0)   # dancers lean with the beat
    mx2 = mx - near * ((XX - W / 2) * zz - sx + sway); my2 = my - near * ((YY - H / 2) * zz - sy)
    f = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)
    out = cv2.remap(im, f(mx2), f(my2), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if "flicker" in v:
        g = f(cv2.remap(hot, mx2 / 4, my2 / 4, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)); n = nz(t * 1.6, 2)
        out = out * (1 + .05 * n + (.22 * n)[..., None] * g[..., None] if isinstance(n, np.ndarray) else 1 + .05 * n + .24 * n * g[..., None]) + g[..., None] * np.array([.01, .05, .11], np.float32) * (1 + n)
    return out, d


FOG = cv2.GaussianBlur(rng.random((135, 960)).astype(np.float32), (0, 0), 11, borderType=cv2.BORDER_WRAP if False else cv2.BORDER_REFLECT); FOG = (FOG - FOG.min()) / (FOG.max() - FOG.min()); FOG = np.concatenate([FOG, FOG[:, ::-1]], 1)
PT = np.stack([rng.uniform(0, 1, 260), rng.uniform(0, 1, 260), rng.uniform(.4, 1, 260), rng.uniform(0, 6.28, 260)], 1)
_a = np.arctan2(YY + 200, XX + 300); RAY = sum(np.sin(_a * k + q) * g for k, q, g in ((23, 1, .5), (41, 2, .3), (67, .5, .2)))


def parts(n, t, vx, vy, amp, size, seed=0):
    p = PT[seed:seed + n]; s = p[:, 2]
    x = (p[:, 0] * W + vx * s * t + amp * np.sin(t * .9 * s + p[:, 3])) % (W + 40) - 20; y = (p[:, 1] * H + vy * s * t + amp * .4 * np.cos(t * .7 + p[:, 3])) % (H + 40) - 20
    return x, y, s * size, .55 + .45 * np.sin(t * 2.2 * s + p[:, 3] * 5)


def layer(pts, blur, streak=None):
    L = np.zeros((H // 2, W // 2), np.float32)
    for x, y, r, a in zip(*pts):
        if streak: cv2.line(L, (int(x / 2), int(y / 2)), (int((x + streak[0]) / 2), int((y + streak[1]) / 2)), float(a * .6), 1, cv2.LINE_AA)
        else: cv2.circle(L, (int(x * 8), int(y * 8)), max(4, int(r * 8)), float(a), -1, cv2.LINE_AA, 4)
    return cv2.resize(cv2.GaussianBlur(L, (0, 0), blur), (W, H))[..., None]


def vfx(im, d, x, t):
    v = x["vfx"]; c = lambda *a: np.array(a, np.float32)
    up = lambda a: cv2.resize(a, (W, H))[..., None]
    if "rays" in v: im = im + up(np.clip(RAY + .25 * math.sin(t * .4), 0, 1) * np.clip(1.1 - (XX + YY) / 1900, 0, 1) * (1 - .6 * d)) * c(.20, .30, .38)
    if "fog" in v:
        o = (t * 14) % 1900; F = cv2.remap(FOG, (XX / 2 * .9 + o) % 1919, YY / 8, cv2.INTER_LINEAR); lum = float(im[::16, ::16].mean())
        a = up(F * (1 - d) ** 1.5 * .34); im = im * (1 - a) + a * c(.92, .92, .90) * min(.85, lum * 1.6 + .04)
    if "dust" in v: im = im + layer(parts(70, t, 55, -6, 26, 2.6), 1.6) * c(.22, .32, .40) * .75
    if "dustlight" in v: im = im + layer(parts(55, t, 7, -7, 16, 2.0, 100), 1.3) * c(.30, .42, .50) * .7
    if "embers" in v:
        L = layer(parts(48, t, 22, -115, 34, 1.9, 60), .9); im = im + L * c(.10, .48, 1.0) + cv2.GaussianBlur(L[::4, ::4, 0], (0, 0), 4).repeat(4, 0).repeat(4, 1)[..., None] * c(.05, .22, .5)
    if "glow" in v:
        q = .55 + .45 * math.exp(-(t * 2 % 1) * 4); im = im + up(np.exp(-(((XX - W * .5) / 620) ** 2 + ((YY - H * .5) / 430) ** 2)).astype(np.float32)) * c(.34, .17, .03) * q * np.clip(im.max(2, keepdims=True) * 1.6 + .1, 0, 1)
    if "rainwin" in v: im = im * (1 + .03 * nz(t * .5, 3)) + layer(parts(60, t, -6, 520, 0, 1, 40), .8, (-1, 26)) * c(.30, .24, .20) * .35 * up((1 - d))
    if "rewind" in v:
        g = im @ np.array([.114, .587, .299], np.float32); im = im * .45 + g[..., None] * np.array([.62, .54, .48], np.float32); im = np.clip(im, 0, 1.2)
        q = np.random.default_rng(int(t * 12)); rows = np.zeros(H, np.float32)
        for _ in range(4): a = q.integers(0, H - 60); rows[a:a + q.integers(8, 60)] = q.uniform(-34, 34)
        im = np.take_along_axis(im, ((np.arange(W)[None] + rows[:, None].astype(int)) % W)[..., None].repeat(3, 2), 1).astype(np.float32); im[::4] *= .86
    if "rain" in v: im = im * .93 + layer(parts(240, t, -160, 2100, 0, 1), .6, (-5, 62)) * c(.75, .72, .68) * .5
    if "snow" in v: im = im + layer(parts(200, t, -70, 120, 30, 3.0), 1.2) * .75
    if "sparks" in v:
        u = (t - x["start"] - .7) % 1.2; q = rng_s = np.random.default_rng(int((t - x["start"] - .7) // 1.2) + 50); n = 70
        if t > x["start"] + .7 and u < .8:
            an = q.uniform(-2.9, -.2, n); sp = q.uniform(250, 1300, n); X = W * .52 + np.cos(an) * sp * u; Y = H * .62 + np.sin(an) * sp * u + 900 * u * u
            L = np.zeros((H // 2, W // 2), np.float32)
            for a, b_, an_, s_ in zip(X, Y, an, sp): cv2.line(L, (int(a / 2), int(b_ / 2)), (int((a - math.cos(an_) * s_ * .03) / 2), int((b_ - math.sin(an_) * s_ * .03 - 40 * u) / 2)), 1.0, 1, cv2.LINE_AA)
            L = up(L * (1 - u / .8)); im = im + L * c(.35, .75, 1.2) + up(np.exp(-(((XX - W * .52) / 260) ** 2 + ((YY - H * .62) / 200) ** 2)).astype(np.float32)) * c(.05, .3, .6) * max(0, 1 - u * 6)
    if "warp" in v:
        p = min(1, max(0, (t - x["start"]) / (x["end"] - x["start"]))); r = np.sqrt((XX - W / 2) ** 2 + (YY - H / 2) ** 2); g = up(np.exp(-(r / (260 + 700 * p ** 3)) ** 2).astype(np.float32))
        im = im + g * c(1.0, .55, .18) * (.10 + .10 * math.sin(t * 5) + .9 * p ** 4)
        if p > .55:
            q = (p - .55) / .45; acc = im.copy()
            for i in range(1, 6): acc += cv2.warpAffine(im, cv2.getRotationMatrix2D((W / 2, H / 2), 5 * q * q * i, 1 + .07 * q * q * i), (W, H), borderMode=cv2.BORDER_REFLECT)
            im = acc / 6
        im = im + layer(parts(80, t, 0, -260 * p, 90, 2.2, 20), 1.0) * c(1.0, .7, .35) * (.4 + .6 * p)
    return im


# ------------------------------------------------------------------ text
LN = ["lnum"]


@lru_cache(128)
def txt(s, size, font, col=(236, 238, 242), track=0, wt="", glow=0, sh=(0, 0, 0, 230)):
    f = ImageFont.truetype(font, size)
    if wt: f.set_variation_by_name(wt)
    q = ImageDraw.Draw(Image.new("L", (8, 8))); wd = sum(q.textlength(c, font=f, features=LN) + track for c in s) if track else q.textlength(s, font=f, features=LN); hh = q.textbbox((0, 0), "ÇĞİŞgjp", font=f)[3]; P = 24 + glow
    im = Image.new("RGBA", (int(wd) + 2 * P, hh + 2 * P), (0, 0, 0, 0))
    def dr(I, fill, o=0):
        g = ImageDraw.Draw(I); x = P + o
        for c in (s if track else [s]): g.text((x, P + o), c, font=f, fill=fill, features=LN); x += q.textlength(c, font=f, features=LN) + track
    shc = sh; shi = Image.new("RGBA", im.size, (0, 0, 0, 0)); dr(shi, shc, 3 if shc[0] == 0 else 0); im = Image.alpha_composite(im, shi.filter(ImageFilter.GaussianBlur(5)))
    if glow: g = Image.new("RGBA", im.size, (0, 0, 0, 0)); dr(g, (255, 120, 30, 190)); im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(glow / 2)))
    dr(im, (*col, 255)); a = np.asarray(im, np.float32) / 255; return np.concatenate([a[..., 2::-1], a[..., 3:]], 2)


def blit(im, r, x, y, a=1.0):
    h, w = r.shape[:2]; x, y = int(x), int(y); x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if a <= 0 or x1 <= x0 or y1 <= y0: return
    s = r[y0 - y:y1 - y, x0 - x:x1 - x]; k = s[..., 3:] * a; im[y0:y1, x0:x1] = im[y0:y1, x0:x1] * (1 - k) + s[..., :3] * k


mid = lambda im, r, y, a=1.0: blit(im, r, (W - r.shape[1]) // 2, y, a)
fio = lambda t, a, b, f=.5: max(0., min(1., (t - a) / f, (b - t) / f))


@lru_cache(4)
def mapbase(id):
    import maps
    m = maps.Map(W, H, -4, 24, 48.4); return m.base(), m


def map_frame(x, t):
    import maps
    im, m = mapbase(x["id"]); im = im.copy(); u = t - x["start"]; D = x["end"] - x["start"]; K = m.xy(*maps.STR); red = (.10, .10, .62)
    lab = lambda s, p, a, sz=40, dx=34, dy=-34: blit(im, txt(s, sz, SERIF, (50, 26, 16), 1, "Bold", 0, (238, 212, 168, 210)), p[0] + dx - 24, p[1] + dy - 24, a)
    for s, p in (("Paris", (2.35, 48.86)), ("Köln", (6.96, 50.94)), ("Viyana", (16.37, 48.2)), ("Venedik", (12.33, 45.44))): q = m.xy(*p); cv2.circle(im, (int(q[0]), int(q[1])), 6, (.12, .18, .26), -1, cv2.LINE_AA); lab(s, q, ease((u - .2) / .6) * .8, 30, 14, -34)
    a = ease((u - .5) / .6)
    if a > 0:
        cv2.circle(im, (int(K[0]), int(K[1])), int(13 * a), red, -1, cv2.LINE_AA)
        for k in (0, .5): r = (t * .7 + k) % 1; o = im.copy(); cv2.circle(o, (int(K[0]), int(K[1])), int(16 + 70 * r), red, 3, cv2.LINE_AA); im = im * r + o * (1 - r)
    lab("STRAZBURG", K, a, 74, 34, -56); lab("1518", K, ease((u - 1.4) / .6), 46, 40, 34)
    z = 1.02 + .16 * ease(u / max(D, 1)); return cv2.warpAffine(im.astype(np.float32), cv2.getRotationMatrix2D((float(K[0]), float(K[1])), 0, z), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)


@lru_cache(2)
def paper():
    """The note from the red shoe: creased paper, blue-black handwriting, on a blurred night desk."""
    q = np.random.default_rng(5); h, w = 560, 900; n = sum(cv2.resize(q.random((h // k + 2, w // k + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * a for k, a in ((160, .10), (40, .05), (5, .04)))
    p = np.ones((h, w, 3), np.float32) * np.array([.70, .83, .88], np.float32) * (.86 + n[..., None]); xx, yy = np.meshgrid(np.arange(w), np.arange(h))
    for c in (w // 2,): p *= (1 - .20 * np.exp(-((xx - c) / 3.0) ** 2) + .08 * np.exp(-((xx - c - 8) / 6.0) ** 2) - .05 * (xx > c))[..., None].astype(np.float32)
    p *= (1 - .18 * np.exp(-((yy - h // 2) / 3.0) ** 2) - .04 * (yy > h // 2))[..., None].astype(np.float32)
    im = Image.new("L", (w, h), 0); g = ImageDraw.Draw(im); f = ImageFont.truetype(str(HERE / "fonts/Caveat.ttf"), 132)
    for s, x, y in (("Sakın Galata'ya", 78, 110), ("gitme.", 318, 276)): g.text((x, y), s, font=f, fill=255)
    a = cv2.GaussianBlur(np.asarray(im.rotate(1.6, Image.BICUBIC), np.float32) / 255, (0, 0), .8)[..., None] * .9; p = p * (1 - a) + np.array([.34, .14, .10], np.float32) * a
    bg = canvas("n02")[0]; bg = cv2.GaussianBlur(cv2.resize(bg, (W, H)), (0, 0), 24) * .55; return np.clip(p, 0, 1), bg


def note_frame(x, t):
    p, bg = paper(); u = t - x["start"]; D = x["end"] - x["start"]; h, w = p.shape[:2]; flip = x["id"] == "note2"; z = 1.18 + .10 * u / D + (.12 if flip else 0)
    a = -.05 + .02 * math.sin(t * .6); th = (ease((u - D + 1.35) / 1.3) * math.pi / 2) if flip else 0     # turns edge-on, then the film cuts to black
    pts = []
    for X, Y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        X3, Z3 = X * math.cos(th), X * math.sin(th); k = 1500 / (1500 + Z3) * z; X3, Y3 = X3 * k, Y * k; pts.append((W / 2 + X3 * math.cos(a) - Y3 * math.sin(a), H / 2 + X3 * math.sin(a) + Y3 * math.cos(a)))
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (w, 0), (w, h), (0, h)]), np.float32(pts)); im = cv2.warpPerspective(p, M, (W, H), flags=cv2.INTER_LINEAR); mk = cv2.warpPerspective(np.ones((h, w), np.float32), M, (W, H))
    sh = cv2.resize(cv2.GaussianBlur(cv2.resize(np.roll(mk, (26, 18), (0, 1)), (W // 4, H // 4)), (0, 0), 7), (W, H))[..., None]; return (bg * (1 - .6 * sh)) * (1 - mk[..., None]) + im * (1 - .5 * math.sin(th)) * .92


VIG = (1 - .30 * (((np.mgrid[0:H, 0:W][1] - W / 2) / (W / 2)) ** 2 + ((np.mgrid[0:H, 0:W][0] - H / 2) / (H / 2)) ** 2) ** 1.4).clip(.35, 1)[..., None].astype(np.float32)
GR = [cv2.resize(rng.standard_normal((H // 2, W // 2)).astype(np.float32), (W, H))[..., None] * .014 for _ in range(5)]


_x, _y = np.meshgrid(np.linspace(0, 1, W, dtype=np.float32), np.linspace(0, 1, H, dtype=np.float32))
SH_BL = np.exp(-(((_x - .1) / .30) ** 2 + ((_y - .86) / .17) ** 2))[..., None] * .62      # soft scrims behind text
SH_TR = np.exp(-(((_x - .9) / .26) ** 2 + ((_y - .04) / .12) ** 2))[..., None] * .62
SH_BC = np.exp(-(((_x - .5) / .42) ** 2 + ((_y - .9) / .14) ** 2))[..., None] * .7


@lru_cache(8)
def card(kind, text, done):
    """Lower-left call-to-action: a subscribe button that gets pressed, or a comment prompt."""
    f1, f2 = ImageFont.truetype(SERIF, 46), ImageFont.truetype(SANS, 32); f1.set_variation_by_name("Medium"); im = Image.new("RGBA", (900, 170), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    lab = ("ABONE OLUNDU" if done else "ABONE OL") if kind == "sub" else "YORUMLARA YAZIN"; w = int(g.textlength(lab, font=f2)) + 104
    g.text((14, 0), text, font=f1, fill=(250, 244, 232, 255)); g.rounded_rectangle((12, 82, 12 + w, 148), 33, fill=((92, 94, 98, 255) if done else (214, 32, 38, 255)) if kind == "sub" else (226, 170, 92, 255))
    c = (255, 255, 255, 255) if kind == "sub" else (28, 20, 12, 255); g.text((84, 92), lab, font=f2, fill=c)
    if kind == "ask": g.rounded_rectangle((36, 100, 70, 124), 7, fill=c); g.polygon([(42, 122), (42, 134), (54, 122)], fill=c)
    elif done: g.line([(38, 115), (49, 126), (68, 104)], fill=c, width=6)
    else: g.pieslice((38, 98, 66, 130), 180, 360, fill=c); g.rectangle((38, 113, 66, 123), fill=c); g.rectangle((33, 122, 71, 126), fill=c); g.ellipse((47, 125, 57, 134), fill=c)
    a = np.asarray(im, np.float32) / 255; return np.concatenate([a[..., 2::-1], a[..., 3:]], 2)


class R:
    def __init__(s, tl):
        s.tl = tl; s.sh = [dict(x, scene=q["id"]) for q in tl["scenes"] for x in q["shots"]]; s.S = {q["id"]: q for q in tl["scenes"]}
    def frame(s, t):
        tl = s.tl; im = np.zeros((H, W, 3), np.float32); lab = None
        for i, x in enumerate(s.sh):
            sc = s.S[x["scene"]]; f0 = x["start"] == sc["start"]; f1 = x["end"] == sc["end"]; h = XF / 2
            if not (x["start"] - (0 if f0 else h) <= t < x["end"] + (0 if f1 else h)): continue
            a = 1.
            if not f0: a = min(a, (t - x["start"] + h) / XF)
            if not f1: a = min(a, (x["end"] + h - t) / XF)
            if x["kind"] == "map": g = map_frame(x, t)
            elif x["kind"] == "note": g = note_frame(x, t)
            elif x["kind"] == "black": g = np.zeros((H, W, 3), np.float32)
            else: g, d = shot_img(x, t); g = vfx(g, d, x, t)
            if x["kind"] in ("note", "gen"):
                l_ = (g @ np.array([.114, .587, .299], np.float32))[..., None]
                if COOL(x, x["scene"]) or x["kind"] == "note": g = (l_ + (g - l_) * (.62 if x["id"] not in ("b02", "n02", "m02") else .9)) * np.array([1.16, 1.0, .84], np.float32)     # today: cold night
                elif "rewind" not in x["vfx"]: g = (l_ + (g - l_) * 1.06) * np.array([.92, 1.0, 1.06], np.float32)      # 1518: warm
            im += g * max(0., min(1., a))
            if a > .5: lab = x["label"] + (f"  ·  {sc['tag']}" if sc["tag"] and t > 4.5 else "")
        for q in tl["scenes"]:                                  # chapter dips / time-travel flashes
            i = q["id"]; u, e = t - q["start"], q["end"] - t
            if 0 <= u < 1.2 and i not in HARD_IN: im = im * ease(u / .35) if i not in ("S03", "S06") else im + (1 - ease(u / 1.0)) * np.array([1, .95, .85], np.float32)
            if 0 <= e < .9 and i not in HARD_OUT:
                if i in ("S02", "S05"): im = im + ease(1 - e / .6) * np.array([1.0, .95, .85], np.float32)
                else: im = im * ease(e / .3)
        for a_, b_ in ((1, 2), (4, 5)):
            if tl["scenes"][a_]["end"] <= t < tl["scenes"][b_]["start"]: im[:] = (1, .95, .85)
        if lab: 
            r = txt(lab, 24, SANS, (225, 230, 236), 2); im[52:92, 62:62 + r.shape[1] - 36] *= .66; blit(im, r, 48, 34, .92)
        ti = tl["title"]; k = min(1, max(0, (t >= ti["start"]) * (ti["end"] - t) / .02)) * (t < ti["end"])
        if k > 0:
            u = t - ti["start"]; L = layer(parts(110, t, 30, -120, 40, 2.1), .9); im = im * (1 - k) + L * np.array([.55, .34, .16], np.float32) * k
            mid(im, txt("BİR GARİP TARİH", 30, SANS, (226, 190, 150), 10), 330, k); mid(im, txt(ep.TITLE, int(118), SERIF, (244, 232, 214), 5, "SemiBold", 26), 392 - int(10 * ease(u / 4)), k); mid(im, txt(ep.SUBTITLE, 44, SERIF, (228, 206, 176), 2, "Regular"), 590, k * ease((u - .8) / .9))
        for c in tl["chapters"][1:]:
            if not c["tag"]: continue
            a = c["t"] + .5; k = fio(t, a, a + 4.2, .45)
            if k > 0:
                im *= 1 - SH_BL * k; y = H - 262; now = c["tag"].startswith("BUGÜN"); col = (.92, .72, .45) if now else (.45, .68, .92); big = c["tag"].split()[-1] if now else c["tag"]
                cv2.line(im, (78, y + 6), (78 + int(230 * k), y + 6), col, 2, cv2.LINE_AA); blit(im, txt(c["place"].replace("i", "İ").upper() if not now else "BUGÜN", 26, SANS, (176, 206, 240) if now else (232, 196, 150), 6), 54, y, k); blit(im, txt(big, 84, SERIF, (244, 240, 232), 2, "Medium"), 54, y + 30, k)
        for b in tl["big"]:
            if b["a"] - .05 <= t < b["b"]:
                u = t - b["a"]; k = min(1, u / .12 if u > 0 else 0) * min(1, (b["b"] - t) / .4); side = True; r = txt(b["text"], 130 if "·" in b["text"] else 165 if side else 220, SERIF, (250, 236, 214), 6, "Bold", 40)
                z = 1 + .55 * math.exp(-u * 9) + .02 * u; r = cv2.resize(r, None, fx=z, fy=z); im *= 1 - (.12 if side else .35) * k; mid(im, r, 420 - r.shape[0] / 2, k) if not side else blit(im, r, 30, 400 - r.shape[0] / 2, k)
        for q in tl.get("cta", []):
            k = ease((t - q["a"]) / .45) * ease((q["b"] - t) / .4)
            if k > 0: im *= 1 - SH_BL * k * .8; blit(im, card(q["kind"], q["text"], t - q["a"] > 2.2), 60 - 60 * (1 - k), H - 236, k)
        for q in tl["src"]:
            h = max([c["t"] + 4.9 for c in tl["chapters"] if c["t"] <= q["a"]] or [0]); q = dict(q, a=max(q["a"], h), b=max(q["b"], h + 3.4))   # wait for the day/time heading to leave
            k = fio(t, q["a"], q["b"], .5); im *= 1 - SH_BL * k; blit(im, txt(q["text"], 28 if "Saat" not in q["text"] else 40, SANS, (232, 214, 186)), 54, H - 130, k)
        for q in tl["talk"]:
            k = fio(t, q["a"] - .05, q["b"], .15)
            if k > 0:
                ls = cues(q["text"], 0, 1, 90)[0][0].split("\n") if len(q["text"]) <= 90 else [c for x in cues(q["text"], q["a"], q["b"]) if x[1] <= t < x[2] + .01 for c in x[0].split("\n")]
                im *= 1 - SH_BC * k
                y = H - 128 - 58 * len(ls); mid(im, txt(NAMES[q["spk"]], 24, SANS, (240, 178, 96), 6), y - 46, k)
                for j, l in enumerate(ls): mid(im, txt("“" * (j == 0) + l + "”" * (j == len(ls) - 1), 50, SERIF, (250, 244, 232), 0, "Medium Italic" if False else "Medium"), y + 58 * j - 14, k)
        if 3.0 < t < 9: mid(im, txt("Canlandırma görüntüleri ve sesler yapay zekâ ile üretilmiştir.", 22, SANS, (205, 208, 212)), H - 84, fio(t, 3.2, 8.8, .7) * .85)
        e = tl["end_card"]
        if t >= e["start"]:
            k = ease((t - e["start"]) / 1); im[:] = layer(parts(80, t, 30, -100, 40, 2.0), .9) * np.array([.50, .30, .14], np.float32) * k
            mid(im, txt("BİR GARİP TARİH", 74, SERIF, (244, 232, 214), 8, "SemiBold", 20), 300, k); mid(im, txt("Sıradaki yolculuk: Galata?", 46, SERIF, (236, 206, 170), 1, "Medium"), 450, ease((t - e["start"] - .8))); mid(im, txt("Kâğıdın arkasında ne yazıyordu? Tahmininizi yorumlara yazın.", 32, SANS, (214, 216, 220)), 550, ease(t - e["start"] - 1.6)); mid(im, txt("Kaynakça ve görsel künyeleri açıklamada", 24, SANS, (170, 176, 186)), 900, ease(t - e["start"] - 2)); im *= min(1, max(0, (e["end"] - t) / 1))
        return im * VIG + GR[int(t * FPS) % 5]
    def u8(s, t): return (np.clip(s.frame(t), 0, 1) * 255 + .5).astype(np.uint8)


def chunk(a):
    i, f0, f1 = a; o = B / f"c{i:03d}.mp4"
    if o.exists(): return str(o)
    r = R(json.loads((B / "timeline.json").read_text())); tmp = B / f"tmp{i:03d}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p", "-g", "48", "-threads", "1", str(tmp)], stdin=subprocess.PIPE)
    for f in range(f0, f1): p.stdin.write(r.u8(f / FPS)[..., ::-1].tobytes())
    p.stdin.close(); assert p.wait() == 0; tmp.rename(o); print("chunk", i, flush=True); return str(o)


def video(w=4):
    n = int(json.loads((B / "timeline.json").read_text())["duration"] * FPS); k = 64
    bf = B / "bounds.json"; b = json.loads(bf.read_text()) if bf.exists() else [n * i // k for i in range(k + 1)]     # bounds.json lets a fix re-render only its own chunks
    assert b[-1] == n
    with Pool(w) as p: fs = p.map(chunk, [(i, b[i], b[i + 1]) for i in range(len(b) - 1)], chunksize=1)
    (B / "l.txt").write_text("".join(f"file '{f}'\n" for f in fs)); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(B / "l.txt"), "-c", "copy", str(B / "video.mp4")], check=True); print("video ok")


# ------------------------------------------------------------------ audio
def last0(x):
    c = SR // 2; z = [np.sqrt((x[i:i + c] ** 2).mean()) for i in range(0, len(x) - c, c)]; return (max(i for i, q in enumerate(z) if q > .12 * np.median(z)) + 1) * c


def master(x):
    """Tilt the cue so it survives phone speakers, then even out its level (about 3:1, 1.2 s window)."""
    from scipy.ndimage import gaussian_filter1d
    n = len(x); f = np.fft.rfftfreq(n, 1 / SR); lf = np.log2(np.maximum(f, 1)); sg = lambda c, w: 1 / (1 + np.exp(-(lf - np.log2(c)) / w))
    db = -9 * (1 - sg(150, .35)) + 9 * sg(700, .45) - 60 * (1 - sg(38, .12)); x = np.fft.irfft(np.fft.rfft(x, axis=0) * 10 ** (db / 20)[:, None], n, axis=0)
    e = np.sqrt(gaussian_filter1d((x ** 2).mean(1)[:: 480], 1.2 * 100 / 2.5)) + 1e-9; ref = np.percentile(e, 75); g = np.clip((ref / e) ** .67, .35, 5) * np.clip(e / (ref * .02), 0, 1)
    x = x * np.interp(np.arange(n), np.arange(len(e)) * 480, g)[:, None]; r = np.sqrt((x ** 2).mean()) + 1e-9; return (np.tanh(x / (r * 4)) * r * 4).astype(np.float32)


def audio():
    import sound as S
    from scipy.signal import fftconvolve, resample_poly
    tl = json.loads((B / "timeline.json").read_text()); n = int(tl["duration"] * SR) + SR; vo = np.zeros((n, 2), np.float32); rv = np.zeros((n, 2), np.float32); g = np.random.default_rng(3)
    def ir(d, k): t = np.arange(int(d * SR)) / SR; x = g.standard_normal((len(t), 2)) * np.exp(-t * k)[:, None]; x = S.lp(x.T, 4200).T; return (x / np.sqrt((x ** 2).sum(0))).astype(np.float32)
    pit, room = ir(1.6, 4.2), ir(.5, 12); (B / "slow").mkdir(exist_ok=True)
    for v in tl["voice"]:
        o = B / f"slow/{v['key']}.wav"; src = EP / f"audio/lines/{v['key']}.wav"
        if not o.exists() or o.stat().st_mtime < src.stat().st_mtime: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", f"atempo={SLOW if v['spk'] == 'N' else .96}", "-ar", str(SR), "-ac", "1", str(o)], check=True)
        x, _ = sf.read(o, dtype="float32"); x = S.hp(x, 70 if v["spk"] == "N" else 95); x = x / (np.sqrt((x[np.abs(x) > .01] ** 2).mean()) + 1e-9) * .125; x = np.tanh(x * 1.5) / 1.5
        pan = {"N": 0, "P": -.12, "L": .15, "H": .3, "C": -.2}[v["spk"]]; st = np.stack([x * (1 - max(0, pan)), x * (1 + min(0, pan))], 1).astype(np.float32); i = int(v["at"] * SR); vo[i:i + len(st)] += st
        if v["spk"] != "N" or v["scene"] in ("S06", "S12"):
            k, a = (pit, .18) if v["scene"] in ("S06", "S07", "S12") else (room, .10); w = np.stack([fftconvolve(x, k[:, c]) for c in (0, 1)], 1) * a * (1 if v["spk"] != "N" else .4); rv[i:i + len(w)] += w[: n - i].astype(np.float32)
    mu = np.zeros((n, 2), np.float32)
    def cue(m, a, b, fi=1.2, fo=1.8, gain=1.0):
        x, sr = sf.read(EP / f"audio/music/{m}.flac", dtype="float32", always_2d=True); x = np.repeat(x, 2, 1)[:, :2] if x.shape[1] == 1 else x[:, :2]
        if sr != SR: x = resample_poly(x, SR // math.gcd(sr, SR), sr // math.gcd(sr, SR), axis=0)
        x = x[int(.3 * SR):]; e = np.sqrt((x ** 2).mean(1)); c = int(.5 * SR); x = x[: max(c, last0(x))]; z = [np.sqrt((x[i:i + c] ** 2).mean()) for i in range(0, len(x) - c, c)]; x = master(x[max(0, next(i for i, q in enumerate(z) if q > .15 * np.median(z)) - 1) * c:]); z = [np.sqrt((x[i:i + c] ** 2).mean()) for i in range(0, len(x) - c, c)]; last = max(i for i, q in enumerate(z) if q > .25 * np.median(z)); x = x[: (last + 1) * c]
        L = int((b - a) * SR); ov = int(3 * SR)
        while len(x) < L: y = np.zeros((len(x) * 2 - ov, 2), np.float32); r = np.linspace(0, 1, ov)[:, None]; y[:len(x)] += x * np.concatenate([np.ones((len(x) - ov, 1)), np.sqrt(1 - r)]); q = x * np.concatenate([np.sqrt(r), np.ones((len(x) - ov, 1))]); y[len(x) - ov:] += q; x = y
        x = x[:L] / (np.sqrt((x ** 2).mean()) + 1e-9) * .1 * gain; f1, f2 = int(fi * SR), int(fo * SR); x[:f1] *= np.linspace(0, 1, f1)[:, None] ** .7; x[-f2:] *= np.linspace(1, 0, f2)[:, None]; i = max(0, int(a * SR)); mu[i:i + L] += x[: n - i].astype(np.float32)
    sc = {s["id"]: s for s in tl["scenes"]}
    L = {k: v["lines"] for k, v in sc.items()}; st = {k: v["start"] for k, v in sc.items()}; en = {k: v["end"] for k, v in sc.items()}; T0 = tl["title"]
    silent = L["S09"][7][1] - .15                                     # the band stops: every note ends here
    still = L["S12"][3][0] + (L["S12"][3][1] - L["S12"][3][0]) * .52          # the watch runs down just before the dancers stop
    cue("stage", 0, en["S01"], .02, .03, 1.2); cue("today", st["S02"] + 1.2, en["S02"], 2.5, .6, .9); cue("street", st["S03"], L["S03"][4][0] - .05, 2.0, .04); cue("street", L["S03"][5][0], en["S03"] + .3, 2.0, 1.2, .9)
    cue("today", st["S04"], en["S04"] + .2, 1.5, .8, .85); cue("spread", st["S05"], en["S05"], 1.5, .3, 1.1); cue("release", st["S06"], en["S06"], .3, .3, .9); cue("spread", st["S07"], L["S07"][4][0] - .05, 1.0, .04, .9)
    cue("medicine", L["S07"][5][0] - .6, st["S08"] + .6, .8, 1.2, 1.1); cue("swirl", st["S08"] - .3, st["S09"], 1.0, .8, 1.2); cue("stage", st["S09"] - .4, L["S09"][6][0] - .3, .5, .3, 1.15); cue("climax", L["S09"][6][0] - .4, silent, .3, .03, 1.5)
    cue("search", st["S10"] + .8, L["S10"][6][0] - .1, 2.0, .3); cue("ban", st["S11"], en["S11"] + .8, 1.5, 1.5); cue("ban", st["S12"], still, 1.5, 2.5, .8); cue("release", L["S12"][5][1] + .2, en["S12"], 2.2, .03, 1.35)
    cue("reveal", L["S13"][4][0] - .6, en["S13"] + .3, 1.2, 1.2, 1.45); cue("note", st["S14"] + .5, L["S14"][7][0], 2.0, .5, 1.0); cue("end", L["S15"][0][0] - .2, tl["end_card"]["end"], 1.0, 3.0, 1.1)
    fx = np.zeros((n, 2), np.float32)
    def put(x, at, gain, wide=.35):
        d = int(.011 * SR); r = np.concatenate([np.zeros(d), x])[: len(x)] * wide + x * (1 - wide); i = int(at * SR); m = min(len(x), n - i)
        if m > 0 and i >= 0: fx[i:i + m, 0] += x[:m] * gain; fx[i:i + m, 1] += r[:m] * gain
    # the clue: one watch, ticking under the whole 1518 score
    def ticks(a, b, lv, gap=lambda u: .5, dull=False):
        t, k = a, 0
        while t < b:
            x = S.tik(1.0, k % 2 == 1); x = S.lp(x, 1500) * 1.8 if dull else x; put(x, t, lv * .42, .15); t += gap((t - a) / (b - a)); k += 1
    for q in tl["scenes"]:
        i = q["id"]
        if q["tick"] and i not in ("S09", "S12", "S13"): ticks(math.ceil(q["start"] * 2) / 2, q["end"], q["tick"])
    ticks(math.ceil(T0["start"] * 2) / 2, T0["end"], 1.0); ticks(math.ceil(st["S09"] * 2) / 2, L["S09"][8][0] + 2.6, 1.0); ticks(math.ceil((L["S09"][8][0] + 2.6) * 2) / 2, en["S09"], 1.0, dull=True)
    ticks(math.ceil(st["S12"] * 2) / 2, still, .8, lambda u: .5 + 1.1 * u ** 2.2); ticks(L["S13"][1][1] + 2.1, en["S13"] - 1.6, 1.0)
    sp = {}
    for a, b, g_ in ((L["S08"][1][0], en["S08"], .05), (L["S09"][3][0], silent, .06), (L["S13"][8][0], L["S13"][13][0], .055)):
        x = S.shepard(b - a); x = x / np.sqrt((x ** 2).mean()); put(S.fade(x * np.linspace(.2, 1, len(x)), 3.0, .05), a, g_, .5)
    LV = dict(crowd=.022, feet=.030, street=.018, laughs=.02, rain_window=.012, hall=.014, cave=.012, wind_soft=.022, wind_mid=.03, torch=.022, fire=.034, dig=.03, room_tone=.006, clock_tick=.012, camp_far=.018, night_steppe=.018, cart=.022, hooves_slow=.03, rope=.02, fridge=.016)
    for s in tl["scenes"]:
        cutb = s["id"] in HARD_OUT; d = s["end"] - s["start"] + (0 if cutb else .5)
        for b in s["beds"]: x = S.bed(b, d); x = x / (np.sqrt((x ** 2).mean()) + 1e-9); x = S.fade(np.tanh(x / 7) * 7 * LV[b], .03 if s["id"] == "S01" else .5, .03 if cutb else .5); put(x, s["start"], 1, .6)
        for x in s["shots"]:
            if "rain" in x["vfx"]: r = S.bed("rain", x["end"] - x["start"] + .6); put(S.fade(r / np.sqrt((r ** 2).mean()) * .035, .5, .6), x["start"], 1, .7)
            if x["id"] == x["id"] and x["kind"] == "map": p = S.paper(); put(p / np.abs(p).max(), x["start"], .10)
        for nme, at, gn in s["ones"]: x = S.ONE[nme](); x = x / (np.abs(x).max() + 1e-9); put(x, at, gn * {"heart": .38, "swell": .2, "pageturn": .16, "paper": .16, "bell_soft": .14, "riser": .22, "whoosh_big": .3, "clap": .12, "steps": .26, "steps_soft": .14, "scratch": .14, "drips": .26, "tap": .10, "cartgo": .14, "pipe_pass": .17, "run": .2, "hammer": .16, "coins": .16, "pipe_drop": .24, "lid": .24, "planks": .18, "wind_up": .24, "rewind": .3, "drawer": .2, "onetick": .5, "fall": .35}.get(nme, .36))
    for q in tl["cta"]:
        x = S.pageturn() if q["kind"] == "ask" else S.ONE["bell_soft"](); put(x / np.abs(x).max(), q["a"] + (0 if q["kind"] == "ask" else 2.2), .09)
    ti = tl["title"]; x = S.ONE["hit_low"](); put(x, ti["start"] + .02, .6)
    env = np.abs(vo).max(1); k = int(.03 * SR); env = np.maximum.reduceat(env, np.arange(0, n, k)); w = np.ones(12) / 12; env = np.clip(np.convolve(np.convolve(np.clip(env / .08, 0, 1), np.ones(9), "same").clip(0, 1), w, "same"), 0, 1); env = np.interp(np.arange(n), np.arange(len(env)) * k + k / 2, env).astype(np.float32)[:, None]
    for a, b in ((T0["end"], st["S02"] + .02), (en["S09"], st["S10"]), (en["S12"], st["S13"]), (en["S14"], L["S15"][0][0] - 1.25)):                              # true silence at the hard cuts
        fx[int(a * SR):int(b * SR)] = 0; rv[int(a * SR):int(b * SR)] = 0; mu[int(a * SR):int(b * SR)] = 0
    mix = vo + rv + mu * .56 * (1 - .70 * env) + fx * (1 - .62 * env); mix = mix[: int(tl["duration"] * SR)]
    sf.write(B / "raw.wav", mix, SR, subtype="FLOAT"); sf.write(B / "bgd.wav", (mu * .56 * (1 - .70 * env) + fx * (1 - .62 * env))[: len(mix)], SR)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(B / "raw.wav"), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr; j = json.loads(r[r.rindex("{"):])
    finish(float(j["input_i"]))
    act = env[: len(mix), 0] > .9; rm = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9); bg = (mu * .56 * (1 - .70 * env) + fx * (1 - .62 * env))[: len(mix)]
    print("in", j["input_i"], "LRA", j["input_lra"]); [print(s["id"], "voice-bg dB", round(rm(vo[int(s["start"] * SR):int(s["end"] * SR)][act[int(s["start"] * SR):int(s["end"] * SR)]]) - rm(bg[int(s["start"] * SR):int(s["end"] * SR)][act[int(s["start"] * SR):int(s["end"] * SR)]]), 1)) for s in tl["scenes"]]


def finish(i0=None):
    """Bring raw.wav to -14 LUFS with a true-peak limiter (4x oversampled)."""
    lufs = lambda f: json.loads((lambda r: r[r.rindex("{"):])(subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr))
    g = -14 - (i0 if i0 is not None else float(lufs(B / "raw.wav")["input_i"]))
    for _ in range(3):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(B / "raw.wav"), "-af", f"volume={g:.3f}dB,aresample=192000,alimiter=limit=0.80:attack=4:release=90:level=false,aresample={SR}", "-c:a", "pcm_s24le", str(B / "mix.wav")], check=True)
        m = lufs(B / "mix.wav"); print("gain", round(g, 2), "I", m["input_i"], "TP", m["input_tp"])
        if abs(float(m["input_i"]) + 14) < .3: break
        g += -14 - float(m["input_i"])


def mux():
    out = os.environ.get("OUT", str(B / "final.mp4"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(B / "video.mp4"), "-i", str(B / "mix.wav"), "-i", str(EP / "subtitles.srt"), "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-c:s", "mov_text", "-metadata:s:s:0", "language=tur", "-metadata", "title=Duramayan Şehir: Strazburg 1518 — Bir Garip Tarih", "-movflags", "+faststart", out], check=True); print(out)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "preview":
        r = R(json.loads((B / "timeline.json").read_text()))
        for a in sys.argv[2:]: cv2.imwrite(str(B / f"p_{a}.jpg"), r.u8(float(a)), [1, 88])
    elif c == "video": video(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
    else: globals()[c]()
