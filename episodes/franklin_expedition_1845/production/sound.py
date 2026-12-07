"""Procedural score and sound effects (no third-party samples, so no licensing issues).

music_track(timeline, dur) and sfx_track(timeline, dur) return mono float32 arrays at SR.
timeline: list of dicts with start, end, music, sfx (from render.build_timeline).
"""
from __future__ import annotations

import numpy as np
from scipy import signal

SR = 48000
rng = np.random.default_rng(1845)


def t_(d: float) -> np.ndarray:
    return np.arange(int(d * SR)) / SR


def lp(x, f, o=2):
    return signal.sosfilt(signal.butter(o, f, "low", fs=SR, output="sos"), x)


def hp(x, f, o=2):
    return signal.sosfilt(signal.butter(o, f, "high", fs=SR, output="sos"), x)


def bp(x, a, b, o=2):
    return signal.sosfilt(signal.butter(o, [a, b], "band", fs=SR, output="sos"), x)


def noise(d):
    return rng.standard_normal(int(d * SR))


def fade(x, a=0.05, b=0.05):
    n = len(x); x = x.copy()
    na, nb = min(n, int(a * SR)), min(n, int(b * SR))
    if na: x[:na] *= np.linspace(0, 1, na)
    if nb: x[-nb:] *= np.linspace(1, 0, nb)
    return x


def norm(x, peak=1.0):
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


def place(buf, x, at):
    i = int(at * SR)
    if i >= len(buf) or i + len(x) <= 0:
        return
    if i < 0:
        x = x[-i:]; i = 0
    j = min(len(buf), i + len(x))
    buf[i:j] += x[: j - i]


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


# ------------------------------------------------------------------ instruments
def pad(notes, d, bright=900, det=0.004):
    t = t_(d); x = np.zeros_like(t)
    for n in notes:
        f = midi(n)
        for dd in (-det, 0, det):
            ph = rng.uniform(0, 2 * np.pi)
            x += signal.sawtooth(2 * np.pi * f * (1 + dd) * t + ph)
    x = lp(x, bright, 2)
    lfo = 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * t + rng.uniform(0, 6))
    return norm(x * lfo, 0.25)


def strings(notes, d, vib=5.0):
    t = t_(d); x = np.zeros_like(t)
    for n in notes:
        f = midi(n) * (1 + 0.004 * np.sin(2 * np.pi * vib * t))
        ph = np.cumsum(2 * np.pi * f / SR)
        x += signal.sawtooth(ph) + 0.5 * signal.sawtooth(ph * 1.003)
    x = bp(x, 180, 2600)
    return norm(x, 0.2)


def piano(n, d=3.0, vel=0.5):
    t = t_(d); f = midi(n)
    x = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (1.6 + k * 0.9)) for k, a in ((1, 1), (2, .45), (3, .22), (4, .1)))
    x *= np.minimum(1, t / 0.004)
    return x * vel * 0.35


def bell(f, d=5.0, vel=0.5):
    t = t_(d)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * dec) for r, a, dec in ((1, 1, .6), (2.76, .5, 1.2), (5.4, .25, 2), (8.9, .12, 3)))
    return x * vel * 0.3


def boom(d=2.5, f0=48, vel=0.8):
    t = t_(d); f = f0 * (1 + 0.6 * np.exp(-t * 6))
    x = np.sin(np.cumsum(2 * np.pi * f / SR)) * np.exp(-t * 2.2)
    x += lp(noise(d), 300) * np.exp(-t * 9) * 0.3
    return x * vel


def drum(vel=0.6):
    return boom(1.2, 62, vel) * 0.8


# chord progressions (MIDI). D minor world.
PROG = {
    "dark": [[38, 45, 50, 53], [34, 46, 50, 53], [41, 45, 48, 53], [36, 43, 48, 52]],      # Dm Bb F C
    "warm": [[41, 45, 48, 53], [36, 43, 48, 52], [38, 45, 50, 53], [34, 46, 50, 53]],      # F C Dm Bb
    "lament": [[38, 45, 50, 53], [43, 46, 50, 55], [45, 49, 52, 57], [38, 45, 50, 53]],    # Dm Gm A Dm
    "tense": [[38, 39, 45, 50], [37, 38, 44, 50]],
}
MOODS = {
    # mood: (progression, chord seconds, pad level, piano density/level, strings, pulse, brightness)
    "drone_low": ("tense", 12, 0.5, 0, False, 0, 500),
    "drone_rise": ("tense", 12, 0.6, 0, True, 0, 900),
    "theme_soft": ("dark", 8, 0.55, 0.35, False, 0, 900),
    "theme_warm": ("warm", 8, 0.55, 0.5, True, 0, 1400),
    "theme_sea": ("dark", 8, 0.55, 0.25, True, 1.6, 1100),
    "tension_soft": ("tense", 10, 0.6, 0.0, False, 0.9, 700),
    "tension_hit": ("tense", 10, 0.7, 0.0, True, 0.9, 900),
    "lament": ("lament", 9, 0.5, 0.3, True, 0, 900),
    "march": ("dark", 8, 0.5, 0.0, True, 1.25, 900),
    "reveal": ("warm", 8, 0.6, 0.45, True, 0, 1800),
    "theme_deep": ("dark", 10, 0.5, 0.0, False, 0, 500),
    "finale": ("warm", 8, 0.6, 0.55, True, 0, 1600),
    "rise_hit": ("tense", 8, 0.4, 0, False, 0, 900),
    "silence_hit": ("tense", 8, 0.15, 0, False, 0, 500),
    "hit_low": ("tense", 8, 0.45, 0, False, 0, 500),
}


def mood_segment(mood: str, t0: float, d: float) -> np.ndarray:
    prog, cs, padl, pianol, use_str, pulse, bright = MOODS[mood]
    chords = PROG[prog]
    out = np.zeros(int(d * SR))
    # align chords to global time so neighbouring segments agree harmonically
    k0 = int(t0 // cs); tt = k0 * cs
    while tt < t0 + d:
        ch = chords[k0 % len(chords)]
        seg = pad(ch, cs + 2, bright) * padl
        if use_str:
            seg += strings([n + 12 for n in ch[1:3]], cs + 2) * 0.5
        seg = fade(seg, 1.5, 2.0)
        place(out, seg, tt - t0)
        if pianol:
            for b in range(int(cs / 2)):
                if rng.random() < 0.75:
                    n = rng.choice(ch[1:]) + 24
                    place(out, piano(int(n), 3.5, pianol), tt - t0 + b * 2 + rng.uniform(0, 0.3))
        k0 += 1; tt += cs
    if pulse:
        b = 0.0
        while b < d:
            place(out, drum(0.35), b); b += pulse
    sub = np.sin(2 * np.pi * midi(26) * t_(d)) * 0.06  # low D sub
    out += fade(sub, 2, 2)
    if mood in ("drone_rise", "rise_hit"):
        r = lp(noise(d), 600 + 0 * d) * np.linspace(0, 0.25, len(out)) ** 2
        out += r
    if mood in ("theme_deep", "reveal"):
        for b in np.arange(0, d, 3.0):
            place(out, bell(midi(rng.choice([74, 77, 81, 69])), 4, 0.25), b + 0.5)
    return out


def music_track(timeline, dur: float) -> np.ndarray:
    buf = np.zeros(int((dur + 4) * SR))
    for s in timeline:
        d = s["end"] - s["start"] + 2.5
        seg = mood_segment(s["music"], s["start"], d)
        place(buf, fade(seg, 1.2, 2.5), s["start"] - 0.4)
        if s["music"] in ("rise_hit", "hit_low", "tension_hit"):
            place(buf, boom(3.0, 42, 0.9), s["start"] + (0.2 if s["music"] != "rise_hit" else s["end"] - s["start"] - 0.3))
        if s["music"] == "silence_hit":
            place(buf, boom(2.5, 40, 0.6), s["start"])
    return norm(buf[: int(dur * SR)], 0.9).astype(np.float32)


# ------------------------------------------------------------------ effects
def wind(d, level=1.0):
    t = t_(d)
    x = bp(noise(d), 200, 1600)
    gust = 0.55 + 0.45 * np.sin(2 * np.pi * 0.09 * t + rng.uniform(0, 6)) * np.sin(2 * np.pi * 0.023 * t + 1)
    howl = np.sin(np.cumsum(2 * np.pi * (380 + 120 * np.sin(2 * np.pi * 0.05 * t)) / SR)) * 0.04
    return (x * gust * 0.25 + howl * gust) * level


def waves(d, level=1.0):
    t = t_(d)
    x = lp(noise(d), 900)
    env = 0.35 + 0.65 * np.clip(np.sin(2 * np.pi * t / 6.5 + rng.uniform(0, 6)), 0, 1) ** 2
    return x * env * 0.3 * level


def underwater(d):
    x = lp(noise(d), 280, 4) * 0.6
    return x + lp(noise(d), 80) * 0.4


def bubbles(d):
    out = np.zeros(int(d * SR))
    for _ in range(int(d * 6)):
        dur = rng.uniform(0.03, 0.09); tt = t_(dur)
        f = rng.uniform(400, 1400) * (1 + tt * 8)
        b = np.sin(np.cumsum(2 * np.pi * f / SR)) * np.exp(-tt * 40) * 0.15
        place(out, b, rng.uniform(0, d))
    return out


def creak(dur=0.8, f0=None):
    f0 = f0 or rng.uniform(90, 220); tt = t_(dur)
    pulses = (signal.square(2 * np.pi * (f0 + 30 * np.sin(2 * np.pi * 2 * tt)) * tt, duty=0.08) + 1) / 2
    x = bp(pulses * noise(dur) * 0.3 + pulses * 0.5, 120, 1800)
    return fade(x * np.sin(np.pi * tt / dur) * 0.35, 0.05, 0.1)


def scatter(fn, d, rate, level=1.0):
    out = np.zeros(int(d * SR))
    k = max(1, int(d * rate))
    for _ in range(k):
        place(out, fn() * level, rng.uniform(0, max(0.1, d - 1)))
    return out


def ice_crack():
    dur = rng.uniform(0.6, 1.4); tt = t_(dur)
    x = hp(noise(dur), 1500) * np.exp(-tt * 25) * 0.8
    x += bp(noise(dur), 200, 1200) * np.exp(-tt * 5) * 0.5
    x += np.sin(2 * np.pi * rng.uniform(300, 900) * tt) * np.exp(-tt * 12) * 0.3
    return x


def ice_creak():
    return creak(rng.uniform(1.0, 2.5), rng.uniform(40, 90)) * 1.4


def footsteps(d, interval=0.62, wood=False):
    out = np.zeros(int(d * SR)); b = 0.2
    while b < d:
        dur = 0.18; tt = t_(dur)
        if wood:
            s = (bp(noise(dur), 100, 900) * np.exp(-tt * 40) + np.sin(2 * np.pi * 110 * tt) * np.exp(-tt * 30)) * 0.5
        else:
            s = sum(bp(noise(dur), 1500, 6000) * np.exp(-(tt - o) ** 2 * 3000) for o in (0.02, 0.06, 0.1)) * 0.35
            s += lp(noise(dur), 400) * np.exp(-tt * 30) * 0.4
        place(out, s * rng.uniform(0.7, 1), b); b += interval * rng.uniform(0.94, 1.06)
    return out


def tick(d):
    out = np.zeros(int(d * SR)); b = 0.1
    while b < d:
        c = hp(noise(0.02), 2500) * np.exp(-t_(0.02) * 300) * 0.5
        place(out, c, b); b += 0.5
    return out


def whoosh(dur=1.6):
    tt = t_(dur); env = np.sin(np.pi * tt / dur) ** 2
    x = noise(dur)
    f = np.linspace(300, 3500, len(x))
    y = np.zeros_like(x)
    for i in range(0, len(x), 2400):
        j = min(len(x), i + 2400)
        y[i:j] = bp(x[i:j], max(100, f[i] * 0.6), min(20000, f[i] * 1.4))
    return y * env * 0.5


def riser(dur=3.0):
    tt = t_(dur)
    return lp(noise(dur), 2500) * (tt / dur) ** 3 * 0.5 + np.sin(np.cumsum(2 * np.pi * np.linspace(80, 400, len(tt)) / SR)) * (tt / dur) ** 2 * 0.15


def paper():
    dur = 0.7; tt = t_(dur)
    return hp(noise(dur), 2000) * (np.abs(np.sin(2 * np.pi * 9 * tt)) ** 4) * np.exp(-tt * 3) * 0.3


def quill(d):
    out = np.zeros(int(d * SR)); b = 0.3
    while b < d - 0.5:
        dur = rng.uniform(0.15, 0.4)
        place(out, bp(noise(dur), 3000, 8000) * 0.12 * np.sin(np.pi * t_(dur) / dur), b); b += dur + rng.uniform(0.05, 0.4)
    return out


def steam_engine(d):
    out = np.zeros(int(d * SR)); b = 0
    while b < d:
        dur = 0.35; tt = t_(dur)
        place(out, lp(noise(dur), 1200) * np.exp(-tt * 8) * 0.4, b); b += 0.45
    t = t_(d)
    return out + np.sin(2 * np.pi * 55 * t) * 0.05


def murmur(d, level=1.0):
    t = t_(d); x = np.zeros(int(d * SR))
    for f1 in (500, 900, 1400):
        x += bp(noise(d), f1 * 0.8, f1 * 1.2) * (0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(2, 5) * t + rng.uniform(0, 6)))
    return x * 0.12 * level


def rain(d):
    return hp(noise(d), 1500) * 0.15 + lp(noise(d), 400) * 0.1


def horn():
    dur = 4.0; tt = t_(dur)
    x = lp(signal.sawtooth(2 * np.pi * 98 * tt) + signal.sawtooth(2 * np.pi * 98.7 * tt), 500)
    return fade(x * 0.15, 0.6, 1.5)


def gulls():
    dur = 0.5; tt = t_(dur)
    f = 1800 - 900 * tt / dur
    return np.sin(np.cumsum(2 * np.pi * f / SR)) * np.sin(np.pi * tt / dur) * 0.05


def splash():
    dur = 1.5; tt = t_(dur)
    return (hp(noise(dur), 800) * np.exp(-tt * 4) * 0.5 + lp(noise(dur), 300) * np.exp(-tt * 3) * 0.4)


def tin():
    return sum(np.sin(2 * np.pi * f * t_(1.0)) * np.exp(-t_(1.0) * 8) * 0.12 for f in (1850, 2930, 4410))


def sledge(d):
    t = t_(d)
    return bp(noise(d), 300, 3000) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.8 * t) ** 2) * 0.12


def bed(name: str, d: float) -> np.ndarray | None:
    z = None
    if name == "wind_strong": z = wind(d, 1.0)
    elif name == "wind_mid": z = wind(d, 0.6)
    elif name == "wind_soft": z = wind(d, 0.35)
    elif name == "waves_soft": z = waves(d, 0.5)
    elif name == "waves_mid": z = waves(d, 0.9)
    elif name == "water_lap": z = waves(d, 0.35)
    elif name == "underwater": z = underwater(d) * 0.7
    elif name == "bubbles": z = bubbles(d)
    elif name == "room_tone": z = lp(noise(d), 200) * 0.04
    elif name == "rain_city": z = rain(d)
    elif name in ("crowd_harbor", "crew_murmur", "crowd_far"): z = murmur(d, {"crowd_harbor": 1.0, "crew_murmur": 0.5, "crowd_far": 0.4}[name])
    elif name == "footsteps_snow": z = footsteps(d)
    elif name == "footsteps_wood": z = footsteps(d, 0.7, True)
    elif name == "clock_tick": z = tick(d)
    elif name == "ship_creak": z = scatter(creak, d, 0.25)
    elif name == "ship_groan": z = scatter(lambda: creak(2.5, 45) * 1.5, d, 0.3)
    elif name == "rope_creak": z = scatter(lambda: creak(0.6, 260) * 0.6, d, 0.3)
    elif name == "ice_creak": z = scatter(ice_creak, d, 0.2)
    elif name == "ice_light": z = scatter(lambda: ice_crack() * 0.3, d, 0.15)
    elif name == "ice_crack": z = scatter(ice_crack, d, 0.25, 1.0)
    elif name == "engine_steam": z = steam_engine(d)
    elif name == "engine_boat": z = lp(noise(d), 150) * 0.2 + np.sin(2 * np.pi * 42 * t_(d)) * 0.05
    elif name == "quill": z = quill(d)
    elif name == "sledge": z = sledge(d)
    elif name == "gulls": z = scatter(gulls, d, 0.3)
    elif name == "oars": z = scatter(lambda: splash() * 0.25, d, 0.4)
    return z


ONESHOT = {
    "riser": lambda: riser(3.0), "whoosh_big": lambda: whoosh(1.8), "hit_low": lambda: boom(2.5, 45, 0.6),
    "paper": paper, "metal_tin": tin, "bell_toll": lambda: bell(midi(50), 7, 0.9) + np.pad(bell(midi(62), 6, 0.3), (0, SR)),
    "bell_soft": lambda: bell(midi(67), 6, 0.6), "fog_horn_far": horn, "splash": splash,
    "cough_far": lambda: np.zeros(1),
}
SFX_LEVEL = {"wind_strong": 0.9, "underwater": 0.8}


def sfx_track(timeline, dur: float) -> np.ndarray:
    buf = np.zeros(int((dur + 6) * SR))
    for s in timeline:
        d = s["end"] - s["start"] + 1.5
        for name in s["sfx"]:
            z = bed(name, d)
            if z is not None:
                place(buf, fade(z, 0.8, 1.2) * SFX_LEVEL.get(name, 0.7), s["start"] - 0.3)
            elif name in ONESHOT:
                at = s["start"] + (max(0.0, s["end"] - s["start"] - 3.2) if name == "riser" else
                                   (s["end"] - s["start"] - 0.9 if name == "whoosh_big" else 0.3))
                place(buf, ONESHOT[name](), at)
    return norm(buf[: int(dur * SR)], 0.9).astype(np.float32)
