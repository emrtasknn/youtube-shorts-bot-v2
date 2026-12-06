"""Synthesised, licence-free sound design for the Vasa Short, placed per narration line.

    python docs/shorts/vasa/sfx.py <studio workdir>   # needs voice.wav, timeline.json, final.mp4

Every effect is generated here (filtered noise + oscillators); no stock sounds. The
voice track is kept, Studio's generic cut whooshes are replaced by these effects, and
the result is muxed back as final_sfx.mp4.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000
rng = np.random.default_rng(11)


def t(sec: float) -> np.ndarray:
    return np.arange(int(sec * SR)) / SR


def bp(x, a, b, order=2):
    return sosfilt(butter(order, [a, b], "band", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def env(n, a=0.01, r=0.3):
    e = np.ones(n)
    ia, ir = max(int(a * SR), 1), max(int(r * SR), 1)
    e[:ia] = np.linspace(0, 1, ia)
    e[-ir:] *= np.linspace(1, 0, ir)
    return e


def norm(x, peak=1.0):
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


# ---------------------------------------------------------------- effects
def creak(sec=1.6):
    """A hull groaning under strain: a low, slowly bending tone with soft wood ticks.

    (The earlier stick-slip pulse train sat at ~20 Hz and read as a buzz/rattle.)
    """
    n = int(sec * SR)
    tt = t(sec)
    f0 = 72 - 14 * np.sin(np.pi * tt / sec) + 2.5 * np.sin(2 * np.pi * 0.7 * tt)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    tone = sum(np.sin(k * ph) / k**1.3 for k in range(1, 9))
    tone = lp(tone, 700, 4) * (0.6 + 0.4 * np.sin(np.pi * tt / sec))
    breath = bp(rng.standard_normal(n), 150, 900, 2) * 0.25
    ticks_ = np.zeros(n)
    for at in np.sort(rng.uniform(0.2, sec - 0.2, 4)):  # a few sparse wood ticks, not a buzz
        m = int(0.08 * SR)
        tk = bp(rng.standard_normal(m), 700, 2500) * np.exp(-t(0.08) * 60)
        i = int(at * SR)
        ticks_[i : i + m] += tk * rng.uniform(0.4, 0.8)
    return norm((tone + breath + ticks_) * env(n, 0.35, 0.5))


def waves(sec):
    n = int(sec * SR)
    x = lp(rng.standard_normal(n), 700)
    am = 0.55 + 0.45 * np.sin(2 * np.pi * 0.22 * t(sec) + 1) ** 2
    return norm(x * am * env(n, 0.6, 0.8))


def crowd(sec):
    n = int(sec * SR)
    x = bp(rng.standard_normal(n), 300, 1400, 2)
    am = lp(np.abs(rng.standard_normal(n)), 3)
    return norm(x * (0.4 + am / (am.max() or 1)) * env(n, 0.8, 0.8))


def knock():
    n = int(0.35 * SR)
    tt = t(0.35)
    body = np.sin(2 * np.pi * 170 * tt) * np.exp(-tt * 22)
    click = hp(rng.standard_normal(n), 2000) * np.exp(-tt * 120) * 0.4
    return norm(body + click)


def footsteps(sec):
    out = np.zeros(int(sec * SR))
    for i, at in enumerate(np.arange(0, sec - 0.3, 1 / 6.5)):
        n = int(0.12 * SR)
        tt = t(0.12)
        s = lp(rng.standard_normal(n), 900) * np.exp(-tt * 45) + np.sin(
            2 * np.pi * 90 * tt
        ) * np.exp(-tt * 40)
        j = int((at + rng.uniform(-0.015, 0.015)) * SR)
        out[j : j + n] += s * (0.8 + 0.2 * (i % 2))
    return norm(out)


def chain(sec=1.2):
    out = np.zeros(int(sec * SR))
    for at in np.sort(rng.uniform(0, sec - 0.2, 14)):
        n = int(0.15 * SR)
        tt = t(0.15)
        f = rng.uniform(2200, 4800)
        s = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.52 * tt)) * np.exp(
            -tt * 35
        )
        j = int(at * SR)
        out[j : j + n] += s * rng.uniform(0.4, 1)
    return norm(out)


def drum():
    tt = t(0.9)
    f = 95 * np.exp(-tt * 3) + 45
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 5)
    s += lp(rng.standard_normal(len(tt)), 400) * np.exp(-tt * 18) * 0.5
    return norm(s)


def ticks(sec):
    out = np.zeros(int(sec * SR))
    for k, at in enumerate(np.arange(0.1, sec - 0.05, 0.5)):
        n = int(0.02 * SR)
        s = hp(rng.standard_normal(n), 3000) * np.exp(-t(0.02) * 300) * (1.0 if k % 2 else 0.7)
        j = int(at * SR)
        out[j : j + n] += s
    return norm(out)


def whoosh(sec=1.4):
    n = int(sec * SR)
    x = rng.standard_normal(n)
    out = np.zeros(n)
    seg = 2048
    for i in range(0, n, seg):
        c = 300 + 2200 * np.sin(np.pi * i / n)
        out[i : i + seg] = bp(x[i : i + seg], c * 0.6, c * 1.4, 2)
    return norm(out * np.sin(np.pi * np.linspace(0, 1, n)) ** 2)


def water_rush(sec=2.5):
    n = int(sec * SR)
    x = lp(rng.standard_normal(n), 2500) * np.linspace(0.2, 1, n)
    bubbles = np.zeros(n)
    for at in rng.uniform(0, sec - 0.1, 60):
        m = int(0.05 * SR)
        f = rng.uniform(300, 1200)
        bubbles[int(at * SR) : int(at * SR) + m] += np.sin(
            2 * np.pi * f * (1 + 2 * t(0.05)) * t(0.05)
        ) * np.exp(-t(0.05) * 60)
    return norm((x + 0.6 * bubbles) * env(n, 0.3, 0.6))


def boom(sec=2.5):
    tt = t(sec)
    s = np.sin(2 * np.pi * (38 + 10 * np.exp(-tt * 2)) * tt) * np.exp(-tt * 1.4)
    s += lp(rng.standard_normal(len(tt)), 150) * np.exp(-tt * 2) * 0.8
    return norm(s)


def underwater(sec):
    n = int(sec * SR)
    x = lp(np.cumsum(rng.standard_normal(n)) * 0.02, 220)
    x = x - lp(x, 20)
    lfo = 0.7 + 0.3 * np.sin(2 * np.pi * 0.15 * t(sec))
    return norm(x * lfo * env(n, 0.8, 1.0))


def stamp():
    tt = t(0.5)
    s = np.sin(2 * np.pi * 110 * tt) * np.exp(-tt * 25)
    s += bp(rng.standard_normal(len(tt)), 800, 4000) * np.exp(-tt * 40) * 0.7
    return norm(s)


def riser(sec=1.6):
    """A noise swell (reverse-wind feel) instead of a synthetic sine sweep."""
    n = int(sec * SR)
    x = rng.standard_normal(n)
    out = np.zeros(n)
    seg = 2048
    for i in range(0, n, seg):
        c = 400 + 3200 * (i / n) ** 1.5
        out[i : i + seg] = bp(x[i : i + seg], c * 0.7, c * 1.3, 2)
    return norm(out * (np.linspace(0, 1, n) ** 2.2) * env(n, 0.02, 0.06))


def bubbles(sec):
    out = np.zeros(int(sec * SR))
    for at in rng.uniform(0, sec - 0.1, int(sec * 6)):
        m = int(0.06 * SR)
        f = rng.uniform(400, 1500)
        out[int(at * SR) : int(at * SR) + m] += np.sin(
            2 * np.pi * f * (1 + 3 * t(0.06)) * t(0.06)
        ) * np.exp(-t(0.06) * 50)
    return norm(out)


def splash(sec=1.5):
    tt = t(sec)
    s = hp(rng.standard_normal(len(tt)), 600) * np.exp(-tt * 4)
    s += np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 12) * 0.8
    return norm(s)


# ---------------------------------------------------------------- placement
def line_spans(timeline: dict, total: float) -> dict[int, tuple[float, float]]:
    starts: dict[int, float] = {}
    for sh in timeline["shots"]:
        starts.setdefault(sh["line"], sh["start"])
    order = sorted(starts)
    return {
        ln: (starts[ln], starts[order[i + 1]] if i + 1 < len(order) else total)
        for i, ln in enumerate(order)
    }


def main(workdir: Path) -> None:
    voice, sr = sf.read(workdir / "voice.wav", dtype="float64")
    if voice.ndim > 1:
        voice = voice.mean(axis=1)
    assert sr == SR
    timeline = json.loads((workdir / "timeline.json").read_text(encoding="utf-8"))
    total = len(voice) / SR
    span = line_spans(timeline, total)
    fx = np.zeros(len(voice) + SR * 3)

    def put(at: float, x: np.ndarray, gain: float) -> None:
        i = int(max(at, 0) * SR)
        fx[i : i + len(x)] += x[: len(fx) - i] * gain

    def dur(ln: int) -> float:
        return span[ln][1] - span[ln][0]

    s = {ln: a for ln, (a, b) in span.items()}
    put(s[0], creak(1.8), 0.22)  # hook: wood strain
    put(s[1], waves(dur(1)), 0.10)
    put(s[1], crowd(dur(1)), 0.07)  # harbour
    for k in range(3):  # 64 guns / carvings / problem
        put(s[2] + 0.15 + k * 0.85, knock(), 0.20)
    put(s[3], footsteps(dur(3)), 0.16)  # 30 sailors running
    put(s[4], creak(dur(4)), 0.18)
    put(s[5] + 0.05, drum(), 0.30)  # the king
    put(s[6], ticks(dur(6)), 0.14)  # "sen olsan?"
    put(s[7] + 0.2, whoosh(1.6), 0.16)
    put(s[7] + dur(7) * 0.55, water_rush(2.6), 0.16)
    put(s[8], boom(2.6), 0.40)  # 20 DAKİKA card
    put(s[9], underwater(dur(9)), 0.18)  # sinking
    put(s[10] + 0.1, stamp(), 0.30)  # inquiry
    put(s[11] + dur(11) - 1.7, riser(1.6), 0.10)  # who was guilty?
    put(s[12], underwater(dur(12)) * 0.6, 0.12)
    put(s[12], bubbles(dur(12)), 0.08)
    put(s[12], ticks(dur(12)), 0.06)
    put(s[13] + 0.1, splash(1.6), 0.24)  # raised in 1961
    put(s[14] + max(dur(14) - 1.9, 0), creak(1.8), 0.18)  # same creak as the hook: loop glue

    mix = voice + fx[: len(voice)]
    mix = mix / max(np.max(np.abs(mix)), 1.0)
    raw = workdir / "mix_sfx_raw.wav"
    sf.write(raw, mix.astype(np.float32), SR)
    out = workdir / "final_sfx.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(workdir / "final.mp4"),
            "-i",
            str(raw),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-af",
            "loudnorm=I=-14:TP=-1.5:LRA=9",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
    )
    print(out)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
