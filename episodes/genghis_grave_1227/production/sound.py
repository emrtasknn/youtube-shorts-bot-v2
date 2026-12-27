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


def bed(n, d):
    B = dict(torch=lambda: crackle(d, 7) * .7, fire=lambda: crackle(d, 18) * 1.1, dig=lambda: dig(d) * .8, camp_far=lambda: F.murmur(d, .35) + F.scatter(horse_snort, d, .05, .25) + crackle(d, 4) * .3,
             night_steppe=lambda: F.wind(d, .4) + hp(np.sin(2 * np.pi * 4100 * t_(d)) * (signal.square(2 * np.pi * 14 * t_(d), .4) > 0) * (np.sin(2 * np.pi * .7 * t_(d)) > .2) * .012, 2000),
             cart=lambda: cart(d), hooves_slow=lambda: hooves_slow(d) * .8, rope=lambda: rope(d) * .8, rain=lambda: F.rain(d) * 1.4,
             fridge=lambda: (np.sin(2 * np.pi * 50 * t_(d)) + .5 * np.sin(2 * np.pi * 100 * t_(d)) + .2 * np.sin(2 * np.pi * 150 * t_(d))) * .07 + lp(noise(d), 300) * .03)
    return B[n]() if n in B else F.bed(n, d)


ONE = dict(heart=heart, hit_low=lambda: boom(2.5, 45, .9), riser=lambda: riser(3.0), whoosh_big=lambda: whoosh(1.8), paper=paper, horse_snort=horse_snort, drum_hit=drum_hit, horn_low=horn_low,
           sheep=sheep, count1=count(1), count2=count(2), count3=count(3), swell=swell, dismount=lambda: kneel() * .8, thunder=thunder, spark=spark, thud=thud, kneel=kneel, dirt=dirt, gallop=gallop, camel=camel,
           whistle=whistle, bows=bows, pageturn=pageturn, bell_soft=lambda: bell(midi(67), 6, .6), cloth=cloth, folk_far=folk_far)
