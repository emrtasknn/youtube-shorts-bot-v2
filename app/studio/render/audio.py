"""Procedural, licence-free music bed + sound design, and the final mix."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import numpy.typing as npt
from scipy.signal import butter, sosfilt

from app.studio.render.planner import Shot

SR = 48000
F64 = npt.NDArray[np.float64]
# music bed level going into the mix (the bed arrives levelled at about -20 dBFS RMS)
MUSIC_GAIN = 0.55


def _lp(x: F64, f: float) -> F64:
    return np.asarray(sosfilt(butter(4, f, "low", fs=SR, output="sos"), x), np.float64)


def _hp(x: F64, f: float) -> F64:
    return np.asarray(sosfilt(butter(4, f, "high", fs=SR, output="sos"), x), np.float64)


def _bp(x: F64, a: float, b: float) -> F64:
    b = min(b, SR / 2 - 100)
    return np.asarray(sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x), np.float64)


def _place(buf: F64, x: F64, at: float) -> None:
    i = int(at * SR)
    j = min(i + len(x), len(buf))
    if j > i >= 0:
        buf[i:j] += x[: j - i]


class SoundDesigner:
    def __init__(self, seed: int = 7) -> None:
        self.rng = np.random.default_rng(seed)

    def thump(self, f0: float = 55, dur: float = 0.35) -> F64:
        tt = np.arange(int(dur * SR)) / SR
        return np.sin(2 * np.pi * (f0 + 60 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)

    def whoosh(self, dur: float = 0.45) -> F64:
        n = int(dur * SR)
        x = self.rng.standard_normal(n)
        out = np.zeros(n)
        for k in range(24):
            a, b = k * n // 24, (k + 1) * n // 24
            fr = 300 + (k / 24) * 4000
            out[a:b] = _bp(x[a:b], fr, fr * 1.8)
        return _lp(out * np.sin(np.linspace(0, np.pi, n)) ** 2, 7000) * 1.4

    def boom(self, dur: float = 1.6, f0: float = 42) -> F64:
        n = int(dur * SR)
        tt = np.arange(n) / SR
        b = np.sin(2 * np.pi * (f0 + 90 * np.exp(-tt * 18)) * tt) * np.exp(-tt * 2.8)
        crack = _hp(self.rng.standard_normal(n), 1500) * np.exp(-tt * 40) * 0.5
        return b + crack

    def riser(self, dur: float = 1.4) -> F64:
        n = int(dur * SR)
        tt = np.arange(n) / SR
        x = self.rng.standard_normal(n)
        out = np.zeros(n)
        for k in range(30):
            a, b = k * n // 30, (k + 1) * n // 30
            fr = 400 + (k / 30) ** 2 * 7000
            out[a:b] = _bp(x[a:b], fr, fr * 1.5)
        tone = np.sin(2 * np.pi * (200 + 600 * (tt / dur) ** 2) * tt) * 0.25
        return (out + tone) * (tt / dur) ** 2

    def zap(self, dur: float = 1.0) -> F64:
        n = int(dur * SR)
        tt = np.arange(n) / SR
        hum = np.sign(np.sin(2 * np.pi * 100 * tt)) * 0.3 + np.sin(2 * np.pi * 50 * tt) * 0.4
        sparks = _hp(self.rng.standard_normal(n), 3000) * (self.rng.random(n) < 0.004) * 3
        env = np.minimum(tt / 0.15, 1) * np.exp(-tt * 1.2)
        return np.asarray(_lp(hum, 2500) * env * 0.6 + sparks * np.exp(-tt * 2), np.float64)

    def melodic_bed(self, duration: float) -> F64:
        """A light, curious music bed that phone speakers can actually play.

        The old ``music`` bed lives below 300 Hz (drone + heartbeat), which a phone
        speaker barely reproduces. This one puts a soft pad, a plucked arpeggio and
        a bass with harmonics in the 110 Hz - 2 kHz band, in a minor key that leans
        towards wonder rather than gloom. Key, tempo and progression vary by seed.
        """
        n = int(duration * SR)
        t = np.arange(n) / SR
        rng = self.rng
        root = float(rng.choice([57, 55, 60, 62]))  # A3, G3, C4, D4 (MIDI)
        bpm = float(rng.choice([84, 90, 96]))
        progressions = [
            [(0, "m"), (8, "M"), (3, "M"), (10, "M")],  # i  VI  III VII
            [(0, "m"), (5, "m"), (8, "M"), (10, "M")],  # i  iv  VI  VII
            [(8, "M"), (3, "M"), (10, "M"), (0, "m")],  # VI III VII i
        ]
        prog = progressions[int(rng.integers(len(progressions)))]
        beat = 60.0 / bpm
        bar = 4 * beat

        def hz(midi: float) -> float:
            return float(440.0 * 2 ** ((midi - 69) / 12))

        def chord(i: int) -> tuple[float, list[float]]:
            off, q = prog[i % len(prog)]
            r = root + off
            third = 3 if q == "m" else 4
            return r, [r, r + third, r + 7]

        pad = np.zeros(n)
        bass = np.zeros(n)
        bars = int(np.ceil(duration / bar)) + 1
        fade = int(0.35 * SR)
        for b in range(bars):
            a = int(b * bar * SR)
            if a >= n:
                break
            e = min(int((b + 1) * bar * SR) + fade, n)
            seg_t = t[a:e]
            r, notes = chord(b)
            env = np.ones(e - a)
            k = min(fade, (e - a) // 2)
            env[:k] = np.linspace(0, 1, k)
            env[-k:] = np.minimum(env[-k:], np.linspace(1, 0, k))
            voice = np.zeros(e - a)
            for m in notes:
                f = hz(m)
                for det in (-0.12, 0.12):
                    ph = 2 * np.pi * (f + det) * seg_t
                    voice += np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
            pad[a:e] += voice * env
            fb = hz(r - 12)
            ph = 2 * np.pi * fb * seg_t
            bass[a:e] += (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)) * env
        pad = _lp(pad, 2200) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.11 * t))

        # plucked eighth-note arpeggio an octave up; enters after the hook
        pluck = np.zeros(n)
        step = beat / 2
        pattern = [0, 1, 2, 1, 2, 0, 1, 2]
        start = min(2 * bar, duration * 0.15)
        i = 0
        at = start
        pl_len = int(0.6 * SR)
        pt = np.arange(pl_len) / SR
        while at < duration:
            _, notes = chord(int(at / bar))
            m = notes[pattern[i % len(pattern)]] + 12
            f = hz(m)
            tone = np.sin(2 * np.pi * f * pt) + 0.35 * np.sin(4 * np.pi * f * pt)
            accent = 1.0 if i % 2 == 0 else 0.7
            _place(pluck, tone * np.exp(-pt * 7) * accent, at)
            at += step
            i += 1

        # soft pulse (felt more than heard) builds through the second half
        pulse = np.zeros(n)
        at = max(duration * 0.45, start)
        while at < duration:
            _place(pulse, self.thump(70, 0.25) * 0.8, at)
            hat = _hp(self.rng.standard_normal(int(0.04 * SR)), 6000)
            _place(pulse, hat * np.exp(-np.arange(len(hat)) / SR * 90) * 0.25, at + beat / 2)
            at += beat
        build = np.clip((t - duration * 0.45) / max(duration * 0.3, 1e-3), 0, 1)

        bed = 0.32 * pad + 0.28 * bass + 0.22 * pluck + 0.18 * pulse * build
        return np.asarray(bed / (np.max(np.abs(bed)) + 1e-9), np.float64)

    def sfx(self, duration: float, shots: list[Shot]) -> F64:
        n = int(duration * SR)
        buf = np.zeros(n)
        _place(buf, self.boom() * 0.9, 0.0)
        _place(buf, self.zap(1.0) * 0.4, 0.05)
        prev_vis = None
        for sh in shots[1:]:
            if sh.mode == "title":
                _place(buf, self.riser(1.3) * 0.7, sh.start - 1.3)
                _place(buf, self.boom(2.0, 36), sh.start)
            elif sh.visual != prev_vis:
                _place(buf, self.whoosh() * 0.55, max(sh.start - 0.3, 0))
            elif sh.era.value == "gold":
                _place(buf, self.boom(1.2, 70) * 0.35, sh.start)
            prev_vis = sh.visual
        _place(buf, self.riser(1.6) * 0.45, duration - 1.6)
        return np.asarray(buf / (np.max(np.abs(buf)) + 1e-9), np.float64)


def write_wav(path: Path, x: npt.NDArray[np.floating], sr: int = SR) -> None:
    import soundfile as sf

    sf.write(str(path), np.asarray(x, np.float32), sr, subtype="PCM_16")


def mix(voice: Path, music: Path, sfx: Path, out: Path, music_gain: float = MUSIC_GAIN) -> None:
    """Voice on top, music ducked under it (sidechain), effects, then -14 LUFS."""
    graph = (
        "[0:a]aresample=48000,highpass=f=70,"
        "acompressor=threshold=-18dB:ratio=3:attack=5:release=80,"
        "equalizer=f=3500:t=q:w=1.2:g=2,equalizer=f=200:t=q:w=1:g=1.5,asplit=2[v][vsc];"
        f"[1:a]volume={music_gain}[m];[m][vsc]sidechaincompress=threshold=0.05:ratio=4:"
        "attack=15:release=400[md];[2:a]volume=0.6[s];"
        "[v][md][s]amix=inputs=3:normalize=0:duration=longest,"
        "loudnorm=I=-14:TP=-1.5:LRA=9[out]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(voice),
            "-i",
            str(music),
            "-i",
            str(sfx),
            "-filter_complex",
            graph,
            "-map",
            "[out]",
            "-ar",
            "48000",
            "-c:a",
            "pcm_s16le",
            str(out),
        ],
        check=True,
    )
