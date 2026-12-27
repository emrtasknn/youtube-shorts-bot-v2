"""Ambience beds and one-shot effects, synthesised (no third-party samples). Builds on the Franklin episode's library."""
import numpy as np
from scipy import signal
import franklin_sound as F
from franklin_sound import SR, t_, lp, hp, bp, noise, fade, norm, place, rng, boom, bell, whoosh, riser, paper, midi


def ex(d, k): return np.exp(-t_(d) * k)


def crackle(d, rate=14, big=.12):
    x = lp(noise(d), 260) * .10 * (1 + .4 * np.sin(2 * np.pi * .4 * t_(d)))
    for _ in range(int(d * rate)):
        q = rng.uniform(.004, .03); a = rng.pareto(2.2) * .05
        place(x, hp(noise(q), rng.uniform(900, 4000)) * ex(q, 3 / q) * min(a, .6), rng.uniform(0, d))
    return x


def dig_one():
    d = .9; x = np.zeros(int(d * SR))
    place(x, bp(noise(.22), 900, 5200) * np.sin(np.pi * t_(.22) / .22) * .35, 0)          # blade in soil
    place(x, lp(noise(.12), 500) * ex(.12, 30) * .8, .17)
    for _ in range(26): place(x, bp(noise(.02), 600, 4000) * ex(.02, 150) * rng.uniform(.05, .25), rng.uniform(.45, .85))  # dirt falling
    return x


def dig(d):
    x = np.zeros(int(d * SR))
    for off, g in ((.4, 1), (1.5, .45), (2.3, .3)):
        b = off
        while b < d: place(x, dig_one() * g, b); b += rng.uniform(2.3, 3.1)
    return x


def hoof(v=1.0):
    d = .11; f = rng.uniform(70, 120)
    return (np.sin(2 * np.pi * f * t_(d)) * ex(d, 38) + bp(noise(d), 250, 1400) * ex(d, 55) * .6) * v


def hooves_slow(d):
    x = np.zeros(int(d * SR))
    for h in range(6):
        b = rng.uniform(0, .6); g = rng.uniform(.12, .4); p = rng.uniform(.27, .33)
        while b < d: place(x, hoof(g), b); b += p * rng.uniform(.93, 1.07)
    return x


def gallop(d=18.0):
    n = int(d * SR); x = np.zeros(n); t = t_(d)
    for h in range(26):
        b = rng.uniform(0, .5); p = rng.uniform(.40, .47); g = rng.uniform(.15, .6)
        while b < d:
            for o in (0, .09, .19): place(x, hoof(g * rng.uniform(.7, 1.1)), b + o + rng.normal(0, .008))
            b += p * rng.uniform(.97, 1.03)
    x += lp(noise(d), 90, 4) * 1.6 + lp(noise(d), 400) * .18
    env = np.interp(t, [0, 5, 8, 13, d], [.04, .55, 1, .8, 0]); return norm(x * env, 1.0)


def voiced(f, d, forms, breath=.1, rough=0.0):
    f = np.asarray(f) if np.ndim(f) else np.full(int(d * SR), f)
    ph = np.cumsum(f) / SR; src = signal.sawtooth(2 * np.pi * ph) * (1 + rough * np.sin(2 * np.pi * 31 * t_(d))) + noise(d) * breath
    return sum(bp(src, a, b) * g for a, b, g in forms)


def camel():
    d = 2.2; n = int(d * SR); u = np.linspace(0, 1, n); f = 150 + 70 * np.sin(np.pi * u) - 40 * u + 7 * np.sin(2 * np.pi * 6 * t_(d))
    return norm(voiced(f, d, [(280, 620, 1), (900, 1500, .5), (2100, 2900, .15)], .25, .5) * np.sin(np.pi * u) ** .6, .45)


def sheep():
    x = np.zeros(int(3.2 * SR))
    for at, f0 in ((0, 420), (1.1, 520), (1.9, 390)):
        d = .75; u = t_(d) / d; f = f0 * (1 + .05 * np.sin(2 * np.pi * 9 * t_(d)))
        place(x, voiced(f, d, [(500, 1000, 1), (1500, 2300, .6)], .08) * np.sin(np.pi * u) ** .5 * (.7 + .3 * np.sin(2 * np.pi * 9 * t_(d))) * rng.uniform(.15, .3), at)
    return lp(x, 3000)


def horse_snort():
    d = .9; t = t_(d); return bp(noise(d), 180, 1800) * (.5 + .5 * signal.square(2 * np.pi * 27 * t)) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** .5 * np.exp(-t * 2.5) * .7


def heart():
    x = np.zeros(int(3.4 * SR))
    for b in (0, 1.0, 2.0): place(x, boom(.5, 46, .9) * ex(.5, 5), b); place(x, boom(.4, 52, .6) * ex(.4, 6), b + .27)
    return x


def drum_hit():
    d = 2.2; t = t_(d); return np.sin(np.cumsum(2 * np.pi * (58 + 40 * np.exp(-t * 18)) / SR)) * np.exp(-t * 3) + bp(noise(d), 150, 900) * np.exp(-t * 16) * .5


def bows():
    x = np.zeros(int(2.2 * SR))
    for _ in range(14):
        d = rng.uniform(.6, 1.2); u = t_(d) / d
        place(x, bp((signal.square(2 * np.pi * np.cumsum(60 + 140 * u) / SR, .06) + 1) * noise(d), 300, 2600) * np.sin(np.pi * u) * rng.uniform(.08, .25), rng.uniform(0, .8))
    return x


def rope(d): return F.scatter(lambda: F.creak(rng.uniform(.5, 1.1), rng.uniform(120, 240)) * .8, d, .55)
def cart(d): return F.scatter(lambda: F.creak(.7, rng.uniform(150, 210)) * .7, d, .8) + lp(noise(d), 160) * .25 * (1 + .5 * np.sin(2 * np.pi * 1.1 * t_(d)))


def thud(): return boom(1.6, 40, 1.0) + np.pad(lp(noise(.5), 500) * ex(.5, 12) * .6, (0, int(1.1 * SR)))


def kneel():
    x = np.zeros(int(1.8 * SR))
    for _ in range(140): place(x, (lp(noise(.12), 600) * ex(.12, 35) + bp(noise(.12), 2000, 6000) * ex(.12, 60) * .12) * rng.uniform(.05, .3), abs(rng.normal(.35, .18)))
    return x


def dirt():
    x = np.zeros(int(5 * SR))
    for b in (0, 1.6, 3.2):
        for _ in range(60): place(x, bp(noise(.05), 200, 3000) * ex(.05, 70) * rng.uniform(.05, .3), b + abs(rng.normal(.1, .15)))
        place(x, lp(noise(.25), 350) * ex(.25, 18) * .7, b + .05)
    return x


def spark():
    x = np.zeros(int(2.6 * SR))
    for b in (0, 1.2): place(x, sum(np.sin(2 * np.pi * f * t_(1.1)) * ex(1.1, k) * g for f, k, g in ((2350, 9, .3), (3710, 12, .2), (5230, 16, .15))) + np.pad(hp(noise(.05), 3000) * ex(.05, 80) * .6, (0, int(1.05 * SR))), b)
    return x


def thunder():
    d = 5.0; t = t_(d); return lp(noise(d), 140, 3) * np.exp(-t * .8) * 3 * (1 + .6 * np.sin(2 * np.pi * 1.7 * t) * np.sin(2 * np.pi * .6 * t)) + lp(noise(d), 900) * np.exp(-t * 6) * .5


def swell():
    d = 4.0; u = t_(d) / d; return (sum(signal.sawtooth(2 * np.pi * midi(n) * t_(d) * dt) for n in (41, 48, 53, 57) for dt in (.998, 1.003)) * .05) * np.sin(np.pi * u) ** 2


def horn_low():
    d = 3.6; t = t_(d); f = 73 * (1 + .01 * np.sin(2 * np.pi * 4.5 * t)); return fade(lp(signal.sawtooth(np.cumsum(2 * np.pi * f / SR)), 520) * .5, .5, 1.2)


def whistle():
    x = np.zeros(int(2.4 * SR))
    for b, n, d in ((0, 81, .3), (.33, 84, .3), (.66, 86, .55), (1.3, 84, .25), (1.58, 81, .7)):
        t = t_(d); place(x, (np.sin(2 * np.pi * midi(n) * t + .3 * np.sin(2 * np.pi * 5.5 * t)) + bp(noise(d), 900, 1800) * .06) * np.sin(np.pi * t / d) ** .4 * .18, b)
    return x


def cloth(): d = 1.1; t = t_(d); return bp(noise(d), 500, 5000) * np.abs(np.sin(2 * np.pi * 1.4 * t)) ** 2 * .22
def pageturn(): d = .55; u = t_(d) / d; return hp(noise(d), 1800) * np.sin(np.pi * u) ** 3 * .35 + np.pad(bp(noise(.05), 500, 3000) * ex(.05, 60) * .3, (int(.5 * SR), 0))[:len(u)]
def count(n): return lambda: drum_hit() * (.7 + .2 * n) + np.pad(bell(midi(50 - 5 * n), 2.0, .5), (0, int(.2 * SR)))


def folk_far():
    d = 9.0; x = np.zeros(int(d * SR)); mel = [74, 77, 76, 74, 72, 74, 69, 72, 74, 77, 79, 77, 76, 72, 74, 74]
    for i, n in enumerate(mel * 2):
        b = i * .28
        if b > 8.5: break
        t = t_(.32); place(x, (signal.square(2 * np.pi * midi(n) * t, .3) * .12 + np.sin(2 * np.pi * midi(n) * t) * .2) * np.exp(-t * 4), b)
        if i % 2 == 0: place(x, boom(.25, 95, .6) * ex(.25, 12), b)
    return fade(lp(x, 1800), 1.5, 2.0)


def tik(v=1.0, tak=False):
    """One stroke of the traveller's pocket watch: a bright click with a small brass body."""
    d = .16; t = t_(d); f = 2100 if tak else 2750
    return (hp(noise(d), 2500) * ex(d, 260) * .5 + np.sin(2 * np.pi * f * t) * ex(d, 95) * .45 + np.sin(2 * np.pi * f * .37 * t) * ex(d, 55) * .35 + np.sin(2 * np.pi * 190 * t) * ex(d, 45) * .4) * v


def bagpipe(d, seed=1):
    t = t_(d); r = np.random.default_rng(seed); x = sum(signal.square(2 * np.pi * f * t, .22) * g for f, g in ((110, .10), (110.5, .08), (220.3, .09), (165, .06)))
    mel = [69, 71, 72, 74, 76, 74, 72, 71, 69, 72, 76, 77, 76, 74, 72, 74]; b = 0.0; i = 0; y = np.zeros(len(t))
    while b < d:
        q = .25 if i % 4 else .5; n = midi(mel[(i * 3 + r.integers(0, 3)) % len(mel)]); u = t_(q); place(y, fade(signal.square(2 * np.pi * n * u, .16) * .2 + signal.sawtooth(2 * np.pi * n * 2 * u) * .05, .008, .01), b); b += q; i += 1
    return lp(hp(x + y, 120), 4200)


def pipe_pass():
    d = 9.0; u = t_(d) / d; return bagpipe(d) * np.sin(np.pi * u) ** 1.4


def pipe_drop():
    d = 1.6; t = t_(d); f = 220 * np.exp(-t * .55); x = lp(signal.square(np.cumsum(2 * np.pi * f / SR), .22), 1800) * np.exp(-t * 2.2) * .5; place(x, thud()[: int(.6 * SR)] * .7, .9); return x


def stomp(v=1.0):
    d = .16; t = t_(d); return (np.sin(2 * np.pi * rng.uniform(75, 125) * t) * ex(d, 32) + bp(noise(d), 200, 1500) * ex(d, 48) * .5) * v


def feet(d):
    """A crowd dancing on planks: many feet around a one-second pulse."""
    x = np.zeros(int(d * SR)); b = 0.0
    while b < d:
        for _ in range(9): place(x, stomp(rng.uniform(.08, .4)), max(0, b + rng.normal(0, .045)))
        for _ in range(3): place(x, stomp(rng.uniform(.03, .14)), b + rng.uniform(.1, .45))
        b += .5
    return x + lp(noise(d), 200) * .05


def crowd(d): return F.murmur(d, 1.0) + bp(noise(d), 300, 1100) * .05 * (1 + .5 * np.sin(2 * np.pi * .23 * t_(d)))


def bird():
    x = np.zeros(int(.9 * SR)); b = 0
    for _ in range(rng.integers(2, 6)): q = .09; t = t_(q); f = rng.uniform(3200, 5200); place(x, np.sin(2 * np.pi * (f * t + 900 * np.sin(22 * t) * t)) * np.sin(np.pi * t / q) * .06, b); b += rng.uniform(.1, .17)
    return x


def clap():
    x = np.zeros(int(4 * SR))
    for k in range(8):
        for _ in range(16): q = .03; place(x, bp(noise(q), 900, 3800) * ex(q, 130) * rng.uniform(.1, .5), max(0, .2 + k * .45 + rng.normal(0, .03)))
    return fade(x, .05, 1.0)


def laughs(d):
    def one():
        x = np.zeros(int(1.2 * SR)); f0 = rng.choice([170, 210, 300, 340]); 
        for k in range(rng.integers(3, 6)): q = .11; t = t_(q); place(x, voiced(f0 * (1.15 - .05 * k), q, [(600, 1100, 1), (1200, 1900, .5)], .3) * np.sin(np.pi * t / q) * .12, k * .17)
        return x
    return F.scatter(one, d, .5)


def steps(n=8, gap=.5, wet=True):
    x = np.zeros(int((n * gap + .5) * SR))
    for k in range(n): place(x, stomp(.7) + np.pad(hp(noise(.05), 2500) * ex(.05, 90) * .35, (0, int(.16 * SR) - int(.05 * SR))), k * gap)
    return x


def water_drop(v=1.0):
    d = .28; t = t_(d); f = 780 + 900 * t / d; return np.sin(np.cumsum(2 * np.pi * f / SR)) * ex(d, 19) * v + np.pad(hp(noise(.01), 3000) * .3, (0, int(d * SR) - int(.01 * SR)))


def drips():
    x = np.zeros(int(8 * SR))
    for k in range(15): place(x, water_drop(.6 if k % 2 else .8), k * .5)
    return x


def rain_window(d):
    x = lp(hp(noise(d), 500), 5200) * .10
    for _ in range(int(d * 22)): q = .012; place(x, bp(noise(q), 1500, 6000) * ex(q, 320) * rng.uniform(.05, .35), rng.uniform(0, d))
    return x


def hammer():
    x = np.zeros(int(6 * SR))
    for k, b in enumerate(np.arange(0, 5.5, .5)):
        for o, g in ((0, 1), (.21, .35)): t = t_(.2); place(x, (np.sin(2 * np.pi * 310 * t) * ex(.2, 40) + np.sin(2 * np.pi * 1240 * t) * ex(.2, 70) * .4 + noise(.2) * ex(.2, 120) * .5) * g * rng.uniform(.7, 1), b + o)
    return x


def coins():
    x = np.zeros(int(1.4 * SR))
    for b in (0, .13, .22, .4): place(x, sum(np.sin(2 * np.pi * f * rng.uniform(.96, 1.04) * t_(.5)) * ex(.5, k) * g for f, k, g in ((4100, 14, .3), (6300, 20, .2), (2900, 11, .15))), b)
    return x


def lid():
    x = np.zeros(int(.6 * SR)); place(x, hp(noise(.03), 1800) * ex(.03, 160), 0); place(x, np.sin(2 * np.pi * 3300 * t_(.4)) * ex(.4, 16) * .3 + np.sin(2 * np.pi * 420 * t_(.4)) * ex(.4, 40) * .6, .01); return x


def wind_up():
    x = np.zeros(int(2.2 * SR))
    for r_ in range(3):
        for k in range(11): place(x, hp(noise(.015), 1700) * ex(.015, 260) * rng.uniform(.4, .8) + np.sin(2 * np.pi * 1900 * t_(.015)) * .2, r_ * .68 + k * .038)
    return x


def rewind():
    d = 3.2; t = t_(d); f = 500 + 1500 * (t / d) + 220 * np.sin(2 * np.pi * 9 * t); x = bp(noise(d), 700, 5000) * .3 * (1 + .8 * signal.square(2 * np.pi * 13 * t)) + np.sin(np.cumsum(2 * np.pi * f / SR)) * .10
    y = np.zeros(len(t))
    for k in range(18): place(y, stomp(.7)[::-1], .1 + k * .165)
    return fade((x + y) * (t / d) ** .6, .1, .15)


def planks():
    x = np.zeros(int(4 * SR))
    for b in (0, .9, 1.5, 2.6, 3.0): place(x, bp(noise(.5), 150, 1600) * ex(.5, 14) * rng.uniform(.4, .9) + np.pad(F.creak(.35, 170), (0, int(.5 * SR) - int(.35 * SR))), b)
    return x


def scratch():
    x = np.zeros(int(.9 * SR))
    for b in (0, .34): d = .3; t = t_(d); place(x, bp(noise(d), 1800, 6500) * np.sin(np.pi * t / d) * .5, b)
    return x


def drawer():
    d = .8; t = t_(d); x = np.zeros(int(1.6 * SR)); place(x, bp(noise(d), 120, 1400) * np.sin(np.pi * t / d) * .5, 0); place(x, thud()[: int(.7 * SR)], .78); return x


def shepard(d, step=.055, lo=40, n=8):
    """Endlessly rising tone (Shepard-Risset): octave-spaced partials glide up under a fixed bell curve."""
    t = t_(d); x = np.zeros(len(t))
    for k in range(n):
        p = (k + t * step) % n; f = lo * 2 ** p; a = np.exp(-((p - n * .42) / (n * .19)) ** 2); ph = np.cumsum(2 * np.pi * f / SR); x += (np.sin(ph) + .35 * np.sin(2 * ph) + .15 * np.sin(3.01 * ph)) * a
    return x * (.8 + .2 * np.sin(2 * np.pi * 2 * t))


def cave(d):
    x = lp(noise(d), 180) * .12 + crackle(d, 3) * .25
    for b in np.arange(1.1, d, 3.7): place(x, water_drop(.12), b)
    return x


def bed(n, d):
    B = dict(cart=lambda: cart(d), crowd=lambda: crowd(d), feet=lambda: feet(d), street=lambda: F.murmur(d, .5) + F.scatter(bird, d, .35), laughs=lambda: laughs(d), rain_window=lambda: rain_window(d),
             hall=lambda: lp(F.murmur(d, .5), 1200) + lp(noise(d), 200) * .05, cave=lambda: cave(d))
    return B[n]() if n in B else F.bed(n, d)


ONE = dict(heart=heart, hit_low=lambda: boom(2.5, 45, .9), riser=lambda: riser(3.0), whoosh_big=lambda: whoosh(1.8), paper=paper, drum_hit=drum_hit, swell=swell, thud=thud, pageturn=pageturn, bell_soft=lambda: bell(midi(67), 6, .6),
           fall=lambda: thud(), clap=clap, steps=lambda: steps(9), steps_soft=lambda: lp(steps(10, 1.0), 900), scratch=scratch, drips=drips, tap=lambda: F.creak(.5, 420), cartgo=lambda: fade(cart(6.0) + hooves_slow(6.0) * .5, .5, 2.0),
           pipe_pass=pipe_pass, run=lambda: fade(steps(10, .28), .01, .9), hammer=hammer, coins=coins, pipe_drop=pipe_drop, lid=lid, planks=planks, wind_up=wind_up, rewind=rewind, drawer=drawer, onetick=lambda: tik(1.0))
