"""GOLD OVER WATER - original 62 second score and location sound.
48 kHz / stereo / 80 BPM, moving into free time after the ski descent.
All oscillators, impulse responses and foley are synthesized here.
Run with python score.py. Requires NumPy and SciPy.
"""

from pathlib import Path

import numpy as np
from scipy.io.wavfile import write
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, lfilter, oaconvolve, sosfilt

sr = 48000
end = 62
N = sr * end
tau = np.pi * 2
sin, exp = np.sin, np.exp
rng = np.random.default_rng(89710)
rand = rng.uniform


def timeline(d):
    return np.arange(round(d * sr)) / sr


def phase(f):
    return np.cumsum(f) * (tau / sr)


def note(m):
    return 440 * 2 ** ((m - 69) / 12)


def smooth(x):
    y = np.clip(x, 0, 1)
    return y * y * (3 - 2 * y)


def env(t, a=0.003, b=0.03):
    return smooth(t / a) * smooth((t[-1] - t) / b)


def wob(t, f):
    u = np.linspace(0, t[-1], max(3, int(t[-1] * f) + 2))
    return np.interp(t, u, rng.normal(size=len(u)))


def unit(x):
    return x / np.sqrt(np.mean(x * x) + 1e-10)


def bp(x, lo, hi, order=2):
    kind = "bandpass" if lo and hi else ("highpass" if lo else "lowpass")
    band = (lo, hi) if lo and hi else lo or hi
    return sosfilt(butter(order, band, btype=kind, fs=sr, output="sos"), x, axis=0)


def air(t, lo, hi):
    return unit(bp(rng.standard_normal(len(t)), lo, hi))


music, foley, hall, drums = [np.zeros((N, 2), np.float32) for _ in range(4)]


def put(bus, start, x, pan=0, send=0.0):
    i = round(start * sr)
    a, b = max(0, i), min(N, i + len(x))
    if a >= b:
        return
    angle = (1 + np.clip(pan, -1, 1)) * np.pi / 4
    out = (x[:, None] * np.stack([np.cos(angle), sin(angle)], -1))[a - i : b - i]
    bus[a:b] += out
    if send:
        hall[a:b] += send * out


# Phase-warped additive wavetables with instrument resonances.
# Four desks of strings and two French horn players, all independently bowed or breathed.
def ensemble(at, m, d, g, pan=0, horn=False):
    f = note(m)
    t = timeline(d)
    p = np.arange(4096) * tau / 4096
    wave = 0.0
    for h in range(1, min(int(10600 / f), 52)):
        hz = h * f
        if horn:
            body = 1 + 1.64 * exp(-(((hz - 505) / 240) ** 2))
            val = h ** (-0.65) * body * exp(-hz / 1190)
        else:
            body = 1 + 0.63 * exp(-(((hz - 420) / 170) ** 2)) + 0.41 * exp(-(((hz - 1940) / 515) ** 2))
            val = h ** (-1.126) * body * exp(-hz / 3490)
        wave += val * sin(h * p + rand(-0.51, 0.51))
    wave = unit(np.r_[wave, wave[0]])
    count = 2 if horn else 4
    a = 0.29 if horn else min(0.51, d * 0.29)
    for i in range(count):
        stereo = pan + 0.42 * (2 * i / (count - 1) - 1)
        vib = sin(tau * rand(4.48, 5.53) * t + rand(0, tau)) * 0.0025 * smooth(t / 0.44)
        bend = 1 + vib + (0.0048 * (i - (count - 1) / 2) + rand(-0.0015, 0.0015))
        bend += 0.00176 * wob(t, 11) + 0.012 * wob(t, 490) - 0.022 * exp(-29 * t)
        idx = (np.cumsum(f * bend / sr) + rand()) % 1 * 4096
        x = np.interp(idx, np.arange(4097), wave)
        soft = bp(x, 0, f * 2.15)
        swell = smooth(t / (d * 0.97))
        x = (0.36 + 0.65 * swell) * x + 0.56 * (1 - swell) * soft
        x += 0.048 * air(t, 310, 2860) if horn else 0.032 * air(t, 1750, 4180)
        x *= env(t, a * rand(0.67, 1.18), min(0.81, 0.35 * d)) ** 0.57 * (
            0.64 + 0.57 * swell + 0.091 * wob(t, 4)
        )
        put(music, at + rand(-0.026, 0.021), g * x / np.sqrt(count), stereo, 0.53)


def foundation(at, m, d, g):
    t = timeline(d)
    p = phase(note(m) * (1 + 0.31 * exp(-33 * t) + 0.0013 * wob(t, 4)))
    x = sin(p) + 0.46 * sin(2 * p) + 0.23 * sin(3 * p - 0.08) + 0.098 * sin(4 * p - 0.2)
    x *= env(t, 0.045, min(0.62, 0.24 * d)) * (0.88 + 0.12 * sin(tau * t / 0.75 + 0.1))
    put(music, at, g * x)


def wire(at, m, g, pan=0, d=2.55):
    # Softly hammered strings. Slightly stretched partials and a diffuse echo.
    t = timeline(d)
    p = tau * t * note(m)
    y = np.zeros_like(t)
    for j, a in ((1, 0.86), (2, 0.37), (3, 0.233), (4, 0.156), (5, 0.073), (7, 0.052), (9, 0.019)):
        q = p * j * (1 + 0.00021 * j * j)
        y += a * exp(-t * (1.33 + 0.61 * j)) * (0.77 * sin(q) + 0.58 * sin(q * 1.00271))
    y += 0.139 * air(t, 420, 3090) * exp(-t * 80.0)
    y *= g * env(t, 0.00245, 0.27)
    put(music, at, y, pan, 0.72)
    put(music, at + 0.5625, bp(y, 0, 2350) * 0.221, -pan * 0.9, 0.75)


def spiccato(at, m, g, pan):
    t = timeline(0.334)
    y = 0
    for i in (-1, 1):
        q = phase(note(m) * (1 + 0.005 * i - 0.018 * exp(-42 * t) + 0.0031 * wob(t, 12)))
        y += (
            0.75 * sin(q)
            + 0.41 * sin(2 * q + 0.22)
            + 0.17 * sin(3 * q)
            + 0.082 * sin(4 * q)
            + 0.07 * sin(6 * q + 0.5)
        )
    y += 0.21 * air(t, 1240, 3560) * exp(-t * 17)
    put(music, at, env(t, 0.017, 0.08) * exp(-t * 9) * y * g, pan, 0.41)


def hit(at, g, hz=54, pan=0, room=0.34):
    # Pitched membrane with snare rattle on the upper mids.
    t = timeline(1.3)
    p = phase(hz * (0.93 + 0.21 * exp(-18 * t) + 0.63 * exp(-57 * t) + 2.94 * exp(-236 * t)))
    x = (sin(p) + 0.41 * sin(1.59 * p + 0.1) + 0.23 * sin(2.145 * p) + 0.194 * sin(2.66 * p)) * exp(
        -5.87 * t
    )
    x += 0.52 * air(t, 124, 562) * exp(-23 * t) + 0.47 * air(t, 770, 3390) * exp(-78 * t)
    x += 0.21 * air(t, 41, 165) * exp(-4.7 * t)
    x = env(t, 0.0012, 0.21) * np.tanh(x * 1.64)
    put(drums, at, x * g, pan, room)
    if hz < 80:
        for side in (-1, 1):
            y = air(t, 750, 3150) * exp(-14 * t) + air(t, 192, 506) * exp(-6.2 * t)
            put(drums, at + rand(0.01, 0.028), env(t, 0.003, 0.11) * y * g * 0.19, 0.67 * side, 0.33)


def pulse(at, g):
    t = timeline(0.36)
    for i in range(2):
        x = sin(phase(54 + 41 * exp(-38 * t))) + 0.33 * air(t, 46, 133)
        put(drums, at + 0.18 * i, x * env(t, 0.019, 0.071) * g * (1 - 0.28 * i) * exp(-13 * t))


def compose():
    # One harmony every four beats. E minor opens up into G major at the last jump.
    bars = [
        (28, (47, 52, 59, 66)),
        (36, (43, 52, 59, 64)),
        (31, (47, 50, 57, 67)),
        (30, (45, 54, 62, 69)),
        (33, (45, 52, 60, 71)),
        (36, (43, 52, 59, 67)),
        (28, (47, 55, 64, 66)),
        (31, (47, 50, 59, 69)),
        (36, (43, 52, 62, 67)),
        (28, (47, 55, 64, 71)),
        (38, (45, 54, 62, 69)),
        (35, (47, 54, 63, 69)),
    ]
    for bar, (bass, voicing) in enumerate(bars):
        at = bar * 3 + (9 if bar >= 4 else 0)
        for i, m in enumerate(voicing):
            ensemble(
                at - 0.226, m, 3.51, [0.062, 0.069, 0.053, 0.045][i], [-0.47, 0.32, 0.15, -0.29][i]
            )
        foundation(at, bass, 3.16, 0.274 if bar != 3 else 0.211)
        if bar in (0, 2, 4, 6, 8, 9, 10, 11):
            ensemble(at - 0.12, voicing[0], 3.07, 0.103, 0.09, True)
        if bar in (2, 3, 6, 8, 9, 10, 11):
            ensemble(at - 0.17, voicing[1], 3.33, 0.066, -0.19, True)
        # Accelerating string motor underneath the held harmony.
        if bar not in (2, 3, 4):
            for j in range(8):
                m = voicing[[0, 1, 0, 2, 0, 1, 0, 1][j]]
                spiccato(
                    at + 0.375 * j + rand(-0.012, 0.012), m, 0.094 if j % 3 else 0.142, (-1) ** j * 0.39
                )
                if bar > 7 and j % 2 == 0:
                    spiccato(at + 0.1875 + 0.375 * j, m + 12, 0.071, -0.3)
        hit(at, 0.71 if bar % 2 == 0 else 0.477, 47 if bar % 2 == 0 else 69)
        if bar not in (2, 3):
            for j, g in ((3, 0.28), (4, 0.394), (7, 0.17)):
                hit(
                    at + j * 0.375 + rand(-0.009, 0.009),
                    g,
                    rand(87, 124) if j % 2 else 66,
                    (-1) ** bar * 0.39,
                )
        if bar in (5, 7, 9, 10, 11):
            for j in (1, 5, 6):
                hit(at + j * 0.375, 0.157, rand(124, 179), rand(-0.6, 0.6), 0.59)
    for at, tones in (
        (0, (59, 64, 66, 67)),
        (6, (71, 69, 66, 62)),
        (21, (64, 72, 71, 67)),
        (27, (59, 64, 66, 67)),
        (33, (67, 71, 74, 76)),
        (39, (74, 69, 67, 66)),
    ):
        for j, (off, m) in enumerate(zip((0.04, 1.13, 1.88, 3.02), tones)):
            wire(at + off, m, 0.194 if j != 3 else 0.23, 0.28 * (-1) ** j)
    # Two bars carrying the fall into the opening canopy, one at the platform.
    for at, bass, notes in (
        (12, 28, (47, 52, 59, 66)),
        (15, 36, (43, 52, 59, 67)),
        (18, 35, (47, 54, 59, 62)),
    ):
        for i, m in enumerate(notes):
            ensemble(at - 0.181, m, 3.405, 0.043 if i > 1 else 0.059, (-1) ** i * 0.39)
        foundation(at, bass, 3.117, 0.191 if at != 18 else 0.143)
    for at, m, g in (
        (12.028, 59, 0.179),
        (13.135, 64, 0.195),
        (13.895, 66, 0.213),
        (15.744, 67, 0.217),
        (18.096, 66, 0.134),
        (19.222, 62, 0.149),
    ):
        wire(at, m, g, 0.33 * sin(2.19 * at))
    ensemble(12.114, 47, 3.565, 0.081, 0.18, True)
    ensemble(12.246, 52, 3.386, 0.058, -0.29, True)
    for at in (12.011, 12.762, 13.514, 14.258, 15.017, 18.527, 19.363, 20.064):
        pulse(at, 0.356)
    hit(12.003, 0.673, 47)
    hit(20.163, 0.524, 53)
    # The pulse falls away on the climb. The first two notes return in isolation.
    for at, m, g in (
        (45.08, 64, 0.116),
        (46.23, 71, 0.13),
        (48.59, 67, 0.197),
        (50.53, 64, 0.174),
        (52.11, 59, 0.126),
        (53.22, 66, 0.124),
        (54.49, 71, 0.197),
        (55.44, 74, 0.25),
        (57.83, 76, 0.21),
        (58.95, 79, 0.194),
        (59.71, 78, 0.138),
    ):
        wire(at, m, g, 0.28 * sin(at * 5))
    for at, d, notes, level in [
        (44.8, 4.02, (43, 52, 59, 64), 0.042),
        (48.26, 4.95, (45, 52, 59, 67), 0.057),
        (52.89, 2.95, (47, 54, 64, 66), 0.042),
        (54.91, 5.69, (43, 50, 59, 62, 69, 71, 79), 0.072),
    ]:
        for j, m in enumerate(notes):
            ensemble(at, m, d, level * (0.62 if m > 67 else 1), 0.42 * (-1) ** j)
    foundation(48.5, 33, 4.4, 0.214)
    foundation(55.19, 31, 5.41, 0.278)
    for m in (43, 50, 55):
        ensemble(55.16, m, 5.43, 0.092, 0.15, True)
    for at in (45.15, 46.08, 46.95, 47.78, 48.52, 52.43, 53.26, 54.01, 54.69):
        pulse(at, 0.47)
    hit(48.55, 0.517, 43)
    hit(54.58, 0.642, 57)
    hit(55.46, 0.796, 48)
    hit(58.61, 0.418, 61)
    hit(59.69, 0.53, 68)
    # Underwater resonance, sustained open fifth.
    for m in (28, 40, 47, 59, 66):
        t = timeline(1.55)
        put(
            music,
            60.51,
            sin(tau * t * note(m)) * env(t, 0.035, 0.49) * (0.098 if m > 47 else 0.154),
            0.21 * sin(m),
        )


# Foley. Rates and spectral balance change with speed, surface and weather.
def atmosphere(at, d, g, bands, attack=0.09, release=0.16, spin=0, send=0.1):
    t = timeline(d)
    for i in (-1, 0, 1):
        x = 0.0
        for lo, hi, level in bands:
            x += air(t, lo, hi) * level * np.clip(1 + 0.24 * wob(t, 6) + 0.19 * wob(t, 28), 0.12, 2.0)
        p = 0.86 * i if i else np.tanh((t / d - 0.5) * 6) * spin
        put(foley, at, x * g * (0.64 if i else 1) * env(t, attack, release), p, send)


def sweep(at, d, g, pan=1, fast=False):
    t = timeline(d)
    q = t / d - 0.56
    bend = np.tanh(8.71 * q)
    v = exp(-np.abs(q) * 5.6) * env(t, 0.22 * d, 0.31 * d)
    x = 0.61 * air(t, 61, 234) + 0.386 * air(t, 235, 684) + 0.21 * air(t, 891, 3170) * (1 - 0.61 * bend)
    x += 0.13 * sin(phase(rand(147, 211) * (1 - 0.42 * bend) + wob(t, 22) * 4.0))
    if fast:
        x += 0.18 * air(t, 450, 1350) * sin(tau * 36 * t + 2.77 * sin(47 * t))
    put(foley, at - 0.56 * d, x * v * g, pan * 0.91 * bend, 0.24)
    for i in (-1, 1):
        y = 0.46 * air(t, 101, 728) + 0.14 * air(t, 2300, 9500) * (1 - 0.69 * bend)
        put(foley, at - 0.56 * d + 0.037 * i * pan, g * y * v, 0.85 * i, 0.19)


def bubbles(at, d, g, pan, n, deep=False):
    t = timeline(d)
    x = np.zeros_like(t)
    for k in range(n):
        i = int(len(t) * 0.93 * (rand() ** 1.34))
        f = exp(rand(np.log(122 if deep else 392), np.log(1040 if deep else 4790)))
        a = timeline(min(0.139, 37 / f))
        y = sin(tau * f * a * (1 + rand(1.22, 4.16) * a)) * exp(-0.128 * f * a) * env(a, 0.00074, 0.006)
        j = min(len(t) - i, len(y))
        x[i : i + j] += y[:j] * rand(0.27, 1.17)
    x = unit(x) * g * env(t, 0.022, d * 0.53) * exp(-t * 0.86 / d)
    put(foley, at, x, pan, 0.094 if deep else 0.27)


def splash(at, d, g, pan=0):
    t = timeline(d)
    y = (
        0.63 * air(t, 106, 550)
        + 0.57 * air(t, 611, 1550)
        + 0.36 * air(t, 1750, 7120)
        + 0.22 * air(t, 5400, 14700)
    )
    put(foley, at, y * g * env(t, 0.031, 0.31 * d) * exp(-t * 2 / d), pan, 0.21)
    bubbles(at + 0.04, d, g * 0.254, pan, round(d * 451))


def crush(at, d, g, pan, ice=False):
    # Clumps of ice breaking loose and the abrasive edge of a ski.
    t = timeline(d)
    x = 0.46 * air(t, 180, 590) + 0.49 * air(t, 920, 2330) + 0.42 * air(t, 3100, 8850)
    put(
        foley,
        at,
        x * env(t, 0.032, 0.61 * d) * np.clip(0.94 + 0.41 * wob(t, 39), 0.19, 1.41) * g,
        pan,
        0.17,
    )
    for j in range(int(d * 139)):
        u = timeline(rand(0.012, 0.067))
        f = rand(931, 3317)
        y = sin(tau * u * f) + air(u, f * 0.76, f * 2.43)
        p = pan + rand(-0.22, 0.24)
        put(
            foley,
            at + rand(0.0, 0.73 * d),
            g * rand(0.041, 0.52) * y * exp(-u * 121) * env(u, 0.0006, 0.01),
            p,
            0.18,
        )
    if ice:
        y = 0.69 * air(t, 184, 672) + 0.47 * air(t, 600, 3688)
        put(foley, at, y * g * env(t, 0.003, 0.13) * exp(-t * 24), pan, 0.31)
        hit(at, g * 0.71, rand(147, 197), pan, 0.12)


def airframe():
    # Turbines and two unsynchronised propellers. The engine note drops after exit.
    t = timeline(4.84)
    exit_curve = smooth((t - 2.70) / 1.04)
    for side in (-1, 1):
        rps = (32.36 + 0.21 * side + 0.087 * wob(t, 4)) * (1 - 0.263 * exit_curve)
        p = phase(rps)
        blade = 0.71 * sin(3 * p) + 0.42 * sin(6 * p + 0.18) + 0.17 * sin(9 * p + 0.3)
        motor = 0.68 * sin(p) + 0.33 * sin(2 * p) + blade * (1 + 0.28 * sin(p))
        motor += 0.138 * sin(23.657 * p) + 0.052 * sin(44.55 * p) + 0.04 * sin(68.093 * p)
        motor += 0.24 * (0.83 + 0.54 * sin(3 * p)) * air(t, 154, 1210)
        gain = env(t, 0.079, 1.45) * (0.157 + 0.119 * exp(-(((t - 2.87) / 0.302) ** 2)))
        put(foley, 5.933, motor * gain, side * (0.457 + 0.419 * exit_curve), 0.11)
    atmosphere(5.97, 2.95, 0.126, [(52, 184, 0.68), (359, 925, 0.41), (1220, 3200, 0.229)], 0.107, 0.18)
    # Green light, two short cockpit tones and their reflections off the bulkhead.
    for start in (7.09, 7.265):
        t = timeline(0.112)
        p = tau * 989 * t
        y = (sin(p) + 0.26 * sin(2 * p) + 0.11 * sin(3 * p)) * env(t, 0.006, 0.03)
        put(foley, start, 0.253 * y, -0.32, 0.102)
        put(foley, start + 0.027, 0.073 * y, 0.35)
    for at, side in ((6.42, -0.38), (7.61, 0.36), (8.44, -0.32)):
        hit(at, 0.273, 107, side, 0.12)
        atmosphere(at - 0.048, 0.262, 0.151, [(132, 309, 0.88), (531, 2310, 0.63)], 0.041, 0.2, side)
    atmosphere(7.71, 1.633, 0.148, [(129, 612, 0.66), (913, 5510, 0.41)], 0.713, 0.26, 1)
    sweep(8.761, 1.04, 0.403, 1, True)
    sweep(9.095, 1.16, 0.224, -1, True)


def tension(at, d, level, pan, timber=False):
    # Under load, friction releases in small discontinuous slips.
    t = timeline(d)
    rate = (49 if timber else 94) * (1 + 0.37 * sin(4 * t / d) + 0.142 * wob(t, 26))
    pulse = (0.5 + 0.5 * sin(phase(rate))) ** 5
    p = phase((137 if timber else 338) * (1 + 0.17 * sin(3.8 * t / d) + 0.039 * wob(t, 64)))
    y = (sin(p) + 0.63 * sin(2.47 * p) + 0.33 * sin(4.73 * p)) * (0.3 + 0.7 * pulse)
    y += 0.58 * air(t, 272, 2010) * pulse
    put(foley, at, y * env(t, 0.093 * d, 0.41 * d) * level, pan, 0.33)


def deployment(at, release, side):
    # Fast webbing, fabric catching air, load going through the harness, then pendulum.
    sweep(at - 0.113, 0.69, 0.201, side)
    for off, pan in ((-0.064, -0.642), (0.024, 0.638)):
        t = timeline(0.39)
        y = 0.61 * air(t, 71, 340) + 0.54 * air(t, 550, 1700) + 0.44 * air(t, 2850, 10080)
        put(foley, at + off, 0.43 * env(t, 0.002, 0.16) * exp(-t * 16.3) * y, pan * side, 0.263)
    hit(at, 0.893, 61, 0, 0.249)
    hit(at + 0.078, 0.424, 127, 0.38 * side, 0.194)
    t = timeline(0.91)
    flap = sin(phase(28 - 21 * t + 3.8 * wob(t, 11)))
    put(
        foley,
        at - 0.073,
        air(t, 183, 1268) * (0.59 + 0.4 * flap) * env(t, 0.058, 0.687) * 0.27,
        0.2 * side,
        0.29,
    )
    atmosphere(
        at + 0.034,
        release - at,
        0.113,
        [(92, 351, 0.57), (387, 2050, 0.47), (2611, 6590, 0.179)],
        0.183,
        0.242,
        side,
    )
    for j in range(3):
        tension(at + 0.126 + j * 0.49, 0.342, 0.122 - j * 0.016, side * (-1) ** j * 0.61)


def birds(at, pan, d, g, gull=False):
    t = timeline(d)
    u = t / d
    bend = 0.74 + 0.43 * sin(2.49 * u + 0.53) - 0.24 * u + 0.013 * wob(t, 67)
    f = (rand(594, 806) if gull else rand(1570, 2390)) * bend
    p = phase(f)
    y = (
        sin(p)
        + 0.61 * sin(2 * p)
        + 0.22 * sin(3 * p)
        + 0.6 * air(t, 1160, 3170) * (0.51 + 0.41 * sin(0.499 * p))
    )
    y *= env(t, d * 0.186, d * 0.329) * g * (0.79 + 0.18 * sin(29 * t))
    put(foley, at, y, pan - 0.19 * u, 0.748)
    put(foley, at + 0.207, bp(y, 0, 1750) * 0.207, -pan, 0.21)


def jumps(wind):
    airframe()
    # II. In cloud, the high-frequency wind falls away as low turbulence builds.
    atmosphere(8.606, 7.085, 0.159, wind, 1.17, 0.127, -0.739)
    atmosphere(9.441, 2.046, 0.12, [(243, 720, 0.41), (1309, 4930, 0.29)], 0.638, 0.517, 0.66)
    atmosphere(10.667, 3.624, 0.176, [(48, 163, 0.736), (210, 553, 0.44)], 0.691, 0.423, -1)
    atmosphere(13.478, 2.257, 0.157, [(644, 1613, 0.39), (1930, 7220, 0.381)], 0.72, 0.135, 1)
    for at, d, side in ((10.01, 1.51, -1), (11.43, 1.32, 1), (13.76, 1.53, -1), (14.82, 1.05, 1)):
        sweep(at, d, 0.236, side)
    deployment(15.7, 18.095, 1)
    sweep(16.75, 1.26, 0.135, -1)
    # III. Planks, a pause at the edge and swift calls in a large stone shaft.
    atmosphere(17.953, 2.329, 0.072, [(113, 393, 0.66), (773, 3210, 0.39)], 0.264, 0.382, 0.66, 0.53)
    for at, side in ((18.238, 0.41), (19.163, -0.51), (19.922, 0.43)):
        tension(at, 0.39, 0.163, side, True)
        hit(at - 0.027, 0.247, 131, side, 0.592)
    for at, side in (
        (18.123, -0.39),
        (18.51, 0.58),
        (19.47, -0.65),
        (20.64, 0.46),
        (21.23, -0.61),
        (21.78, 0.77),
        (22.41, -0.4),
        (23.883, 0.57),
    ):
        birds(at, side, rand(0.165, 0.393), rand(0.045, 0.088))
    sweep(20.112, 1.41, 0.274, -1)
    atmosphere(20.074, 5.34, 0.163, wind, 0.843, 0.121, -1, 0.314)
    for at, pan, g in (
        (20.783, 1, 0.19),
        (21.622, -1, 0.24),
        (22.14, 1, 0.21),
        (23.078, -1, 0.305),
        (24.146, 1, 0.316),
        (24.93, -1, 0.301),
    ):
        sweep(at, 0.754, g, pan, True)
    deployment(25.4, 27.116, -1)


def sea_stack(wind, river):
    # VIII. The lip, a gathering wall of air and the switch to submerged sound.
    atmosphere(52.872, 7.671, 0.129, river, 0.345, 0.09, -0.52)
    for at, pan in ((53.007, -0.54), (53.417, 0.68), (54.21, -0.41), (55.842, 0.37)):
        birds(at, pan, rand(0.392, 0.67), rand(0.064, 0.108), True)
    for at, d, g, pan in (
        (53.34, 1.076, 0.148, -0.62),
        (54.29, 0.844, 0.136, 0.79),
        (56.854, 1.183, 0.144, -0.42),
        (58.762, 1.38, 0.189, 0.61),
        (59.74, 0.757, 0.172, -0.34),
    ):
        splash(at, d, g, pan)
    crush(54.674, 0.332, 0.136, -0.44)
    sweep(54.85, 1.22, 0.257, -1)
    atmosphere(54.858, 5.675, 0.177, wind, 3.081, 0.035, 0.714)
    t = timeline(4.726)
    y = air(t, 370, 1650) + 0.57 * air(t, 2210, 7380)
    put(foley, 55.792, env(t, 4.293, 0.024) * y * 0.168, -0.512, 0.136)
    sweep(59.817, 1.634, 0.281, 1)
    splash(60.473, 0.333, 0.554, 0.036)
    hit(60.52, 0.916, 43.0, 0, 0.082)
    atmosphere(60.51, 1.49, 0.183, [(29, 110, 0.84), (161, 345, 0.41)], 0.027, 0.57, 0.33, 0.03)
    bubbles(60.535, 1.44, 0.173, -0.37, 124, True)
    bubbles(60.647, 1.226, 0.138, 0.54, 85, True)
    bubbles(61.22, 0.711, 0.092, -0.077, 24, True)


def soundstage():
    river = [(64, 213, 0.43), (289, 991, 0.53), (1370, 3400, 0.32), (3600, 10120, 0.29)]
    wind = [(43, 158, 0.64), (168, 441, 0.39), (485, 1420, 0.24), (1930, 6410, 0.12)]
    # I - Standing waves, then a brief vacuum over the lip.
    atmosphere(0, 2.81, 0.172, river, 0.012, 0.39, 0.66)
    splash(0.29, 0.67, 0.135, 0.55)
    splash(1.12, 1.08, 0.319, -0.59)
    sweep(2.64, 1.22, 0.29, 0.76)
    atmosphere(2.59, 1.17, 0.135, wind, 0.24, 0.18)
    splash(3.697, 1.68, 0.38, 0.08)
    hit(3.73, 0.63, 57)
    atmosphere(3.77, 2.25, 0.18, river, 0.08, 0.19, -0.37)
    splash(4.34, 0.83, 0.228, 0.69)
    splash(5.24, 0.751, 0.214, -0.54)
    jumps(wind)
    # IV - Barrel overhead, subsonic rolling bottom and collapsing whitewater.
    atmosphere(26.91, 6.17, 0.154, river, 0.28, 0.34, -0.77)
    atmosphere(
        27.57, 4.48, 0.177, [(34, 121, 0.8), (133, 390, 0.53), (721, 1250, 0.18)], 1.37, 0.75, -1
    )
    splash(27.43, 0.96, 0.196, 0.54)
    splash(28.86, 1.64, 0.186, -0.69)
    sweep(30.54, 1.32, 0.35, -1)
    hit(30.79, 0.762, 46)
    splash(30.78, 2.22, 0.359, -0.24)
    splash(31.25, 1.45, 0.287, 0.64)
    # V - Dry desert air, left and right wall proximity and a view opening out.
    atmosphere(
        32.88, 6.19, 0.17, [(42, 159, 0.67), (189, 698, 0.53), (1100, 6310, 0.18)], 0.21, 0.29, 0.76
    )
    for at, d, g, s in (
        (33.33, 0.91, 0.259, 1),
        (34.56, 1.2, 0.36, -1),
        (35.17, 0.61, 0.19, 1),
        (36.23, 1.26, 0.354, 1),
        (38.29, 1.2, 0.211, -1),
    ):
        sweep(at, d, g, s, True)
    # VI - Leave the ground at 40 seconds. Edge chatter returns on landing.
    snow = [(129, 580, 0.37), (890, 2350, 0.44), (2900, 8010, 0.36), (8200, 13000, 0.19)]
    atmosphere(38.93, 1.16, 0.129, snow, 0.07, 0.21, -0.66)
    atmosphere(39, 5.89, 0.103, wind, 0.16, 0.39, 0.61)
    sweep(40.02, 0.916, 0.231, 1)
    crush(40.67, 0.346, 0.224, 0.05, True)
    hit(40.67, 0.464, 71)
    atmosphere(40.73, 4.24, 0.121, snow, 0.043, 0.33, 0.58)
    for at, pan in ((41.34, -0.67), (42.79, 0.64), (44.18, -0.7)):
        crush(at - 0.133, 0.58, 0.16, pan)
        sweep(at, 1.05, 0.229, pan)
    # VII - Footfalls, chipping ice and breath. Wind becomes panoramic on the turn.
    atmosphere(44.9, 8.16, 0.051, [(87, 237, 0.43), (640, 1450, 0.59), (2100, 5300, 0.29)], 0.31, 0.41)
    for j, at in enumerate((45.16, 46.087, 46.954, 47.84, 48.43)):
        p = 0.52 * (-1) ** j
        crush(at, rand(0.191, 0.331), rand(0.073, 0.122), p, True)
        atmosphere(
            at + 0.13,
            0.536,
            0.065,
            [(336, 699, 0.7), (817, 1390, 0.48), (1700, 3500, 0.36)],
            0.162,
            0.313,
            p,
        )
    sweep(49.78, 3.05, 0.172, -1)
    atmosphere(48.72, 4.23, 0.119, wind, 0.9, 0.33, -0.93)
    sea_stack(wind, river)


def space():
    # Decorrelated impulse responses, with the top end decaying more rapidly.
    t = timeline(3.11)
    wet = np.zeros_like(hall)
    for side in range(2):
        ir = (
            air(t, 126, 881) * exp(-2.42 * t) * 0.41
            + air(t, 780, 3400) * exp(-3.31 * t) * 0.67
            + air(t, 3200, 9700) * exp(-6.58 * t) * 0.54
        )
        ir *= smooth((t - 0.038) / 0.084)
        ir *= 0.83 / np.linalg.norm(ir)
        for offset in (0.025, 0.038, 0.052, 0.071, 0.092, 0.117, 0.163):
            ir[int((offset + rand(-0.004, 0.004)) * sr)] += rng.choice([-1, 1]) * (0.26 - offset)
        wet[:, side] = oaconvolve(hall[:, side] * 0.63 + hall[:, 1 - side] * 0.37, ir)[:N]
    return wet


def loudness(y):
    # ITU-R BS.1770 K-weighting, 400 ms blocks with 75% overlap and two gates.
    a = lfilter([1.53512486, -2.69169619, 1.19839281], [1, -1.69065929, 0.73248077], y, axis=0)
    b = lfilter([1, -2, 1], [1, -1.99004745, 0.99007225], a, axis=0)
    blocks = (b * b).sum(axis=1).reshape((-1, sr // 10)).mean(axis=1)
    power = np.convolve(blocks, np.ones(4) * 0.25, mode="valid")
    absolute = 10 ** ((-70 + 0.691) * 0.1)
    threshold = max(absolute, 0.1 * power[power > absolute].mean())
    return 10 * np.log10(power[power > threshold].mean()) - 0.691


def master():
    t = timeline(end)
    for name, s in [("score", music), ("drums", drums), ("scene", foley)]:
        print(name, round(loudness(s), 2), "LUFS", flush=True)
    y = music * 1.184 + 0.215 * bp(music, 301, 3500) + drums + 0.83 * foley + 0.75 * space()
    # Cut the atmosphere at immersion, retaining the low body and close bubbles.
    below = smooth((t - 60.507) / 0.032)[:, None]
    y = y * (1 - 0.975 * below) + 0.975 * below * bp(y, 0, 1220, 3)
    y = bp(y, 25, 0, 3) * env(t, 0.004, 0.349)[:, None]
    y *= 10 ** ((-14.83 - loudness(y)) * 0.05)
    y = 0.973 * np.tanh(y / 0.973)
    y *= 10 ** ((-14.84 - loudness(y)) * 0.05)
    peak = maximum_filter1d(np.abs(y).max(axis=1), size=1251)
    limit = np.minimum(1, 0.842 / np.maximum(peak, 0.01))
    y *= uniform_filter1d(limit, size=992)[:, None]
    points = (0, 6, 18, 27, 33, 39, 45, 53, 62)
    for a, b in zip(points, points[1:]):
        v = y[a * sr : b * sr]
        print(f"{a}-{b}s: {loudness(v):.2f} LUFS, corr {np.corrcoef(v.T)[0, 1]:.3f}", flush=True)
    print(
        f"Integrated {loudness(y):.2f} LUFS, peak {20 * np.log10(np.max(abs(y))):.2f} dBFS", flush=True
    )
    dither = rng.random(y.shape) - rng.random(y.shape)
    write(Path(__file__).with_name("score.wav"), sr, np.rint(32767 * y + dither).astype("<i2"))


if __name__ == "__main__":
    compose()
    print("Orchestration complete", flush=True)
    soundstage()
    print("Foley complete", flush=True)
    master()
