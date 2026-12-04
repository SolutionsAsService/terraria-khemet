"""gdsfx: game sound effects from recipes, pure Python (standard library only), deterministic, with measurements.

A sound is a record {"id", "recipe", "seed", ...parameters}. `render(spec)` returns mono float samples in [-1, 1] at 44.1 kHz; `write_wav` saves 16-bit PCM.
The same record always renders the same bytes. `analyse(samples)` measures what a machine can check (length, peak, loudness, silence at the edges, clicks, DC, spectral
centroid) and `check(spec, samples)` turns that into pass/fail lines. A person still has to listen: nothing here proves a sound is good, only that it is clean.

Recipes (parameters in brackets, all optional):
  swing     [weight 0..1, ring 0..1, heat 0..1]   a blade through air: a swept band of noise, an optional metal ring, an optional rumble
  twang     [pitch, decay]                        a plucked string (Karplus-Strong) plus the arrow's air
  zap       [boom]                                electrical crackle with a low boom and a tail
  water     [length]                              a surge of water with bubbles
  gulp      [count]                               a drink: low pops and a swallow
  horn      [notes, length]                       a brass horn, two notes, with a room
  roar      [f0, size, length, rise]              a growl through vocal formants: a bull, a lion, a giant
  howl      [f0, voices, length]                  a layered rising howl
  hiss      [length, rasp, wet]                   a snake or a gorgon: airy noise with a vocal rasp, or a wet gurgle
  boom      [f0, length]                          a god's voice: a deep formant voice with thunder under it
  hit       [weight]                              a blow landing on a body
  grunt     [f0, length, size]                    a short falling voice (a death or a pain cry)
  tink      [pitch, length]                       a chisel on stone
  screech   [pitch, length]                       a bird of prey
  burst     [length, heat]                        a gout of flame
  chime     [pitch, notes]                        a bright pickup or heal chime

CLI:  python gdsfx.py render sounds.json outdir      (one wav per record, a report beside them)
      python gdsfx.py check outdir                  (measure every wav in a folder)
      python gdsfx.py list
"""
import json
import math
import random
import struct
import sys
import wave
from pathlib import Path

SR = 44100
TAU = 2 * math.pi


# ------------------------------------------------------------------ basics
def N(sec):
    return max(1, int(sec * SR))


def zeros(n):
    return [0.0] * n


def noise(rng, n):
    return [rng.uniform(-1.0, 1.0) for _ in range(n)]


def mix(*parts):
    """Sum signals, each (signal, offset_seconds, gain) or just a signal."""
    items = []
    for p in parts:
        items.append(p if isinstance(p, tuple) else (p, 0.0, 1.0))
    total = max(int(o * SR) + len(s) for s, o, _ in items)
    out = zeros(total)
    for s, o, g in items:
        k = int(o * SR)
        for i, v in enumerate(s):
            out[k + i] += v * g
    return out


def scale(x, g):
    return [v * g for v in x]


def mul(a, b):
    return [p * q for p, q in zip(a, b)]


def env(n, attack=0.005, hold=0.0, decay=0.2, curve=1.0):
    """Attack (linear), hold, then an exponential decay with time constant `decay`; `curve` bends the decay."""
    a, h = N(attack), N(hold)
    out = zeros(n)
    for i in range(n):
        if i < a:
            out[i] = i / max(a, 1)
        elif i < a + h:
            out[i] = 1.0
        else:
            t = (i - a - h) / SR
            out[i] = math.exp(-((t / max(decay, 1e-4)) ** curve))
    return out


def shape_env(n, points):
    """Piecewise-linear envelope from [(t_seconds, level)...]."""
    out = zeros(n)
    for i in range(n):
        t = i / SR
        lvl = points[-1][1]
        for (t0, l0), (t1, l1) in zip(points, points[1:]):
            if t0 <= t <= t1:
                lvl = l0 + (l1 - l0) * ((t - t0) / max(t1 - t0, 1e-9))
                break
        out[i] = lvl
    return out


def fade_edges(x, fin=0.002, fout=0.02):
    n = len(x)
    a, b = min(N(fin), n // 2), min(N(fout), n // 2)
    for i in range(a):
        x[i] *= i / a
    for i in range(b):
        x[n - 1 - i] *= i / b
    return x


def sat(x, drive=2.0):
    d = math.tanh(drive)
    return [math.tanh(v * drive) / d for v in x]


# ------------------------------------------------------------------ filters (RBJ biquads, per-block coefficients for sweeps)
def _coef(kind, f, q):
    f = min(max(f, 20.0), SR * 0.45)
    w = TAU * f / SR
    cw, sw = math.cos(w), math.sin(w)
    al = sw / (2 * q)
    if kind == "lp":
        b0, b1, b2 = (1 - cw) / 2, 1 - cw, (1 - cw) / 2
    elif kind == "hp":
        b0, b1, b2 = (1 + cw) / 2, -(1 + cw), (1 + cw) / 2
    else:                                                    # bp, constant 0 dB peak
        b0, b1, b2 = al, 0.0, -al
    a0, a1, a2 = 1 + al, -2 * cw, 1 - al
    return b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0


def filt(x, kind, f, q=0.707):
    """One filter; `f` is a number or a function of time in seconds, re-evaluated every 64 samples."""
    out = zeros(len(x))
    x1 = x2 = y1 = y2 = 0.0
    c = None
    for i, v in enumerate(x):
        if c is None or (callable(f) and i % 64 == 0):
            c = _coef(kind, f(i / SR) if callable(f) else f, q)
        b0, b1, b2, a1, a2 = c
        y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, v, y1, y
        out[i] = y
    return out


def osc(n, f, shape="sine", rng=None, jitter=0.0):
    """Oscillator; `f` is Hz or a function of time. `jitter` adds slow random pitch wander (a voice is never steady)."""
    out = zeros(n)
    ph = 0.0
    wander = 0.0
    for i in range(n):
        fr = f(i / SR) if callable(f) else f
        if jitter and rng is not None:
            wander += (rng.uniform(-1, 1) - wander) * 0.0008
            fr *= 1.0 + jitter * wander * 8
        ph += fr / SR
        ph -= math.floor(ph)
        if shape == "sine":
            out[i] = math.sin(TAU * ph)
        elif shape == "saw":
            out[i] = 2 * ph - 1
        elif shape == "tri":
            out[i] = 4 * abs(ph - 0.5) - 1
        elif shape == "pulse":
            out[i] = 1.0 if ph < 0.18 else -0.22
    return out


def reverb(x, wet=0.25, size=1.0):
    """A small Schroeder room: four combs and two all-passes."""
    delays = [int(SR * d * size) for d in (0.0297, 0.0371, 0.0411, 0.0437)]
    out = zeros(len(x) + int(SR * 0.9 * size))
    dry = x + zeros(len(out) - len(x))
    for d in delays:
        buf = zeros(d)
        idx = 0
        fb = 0.78
        for i in range(len(out)):
            y = dry[i] + buf[idx] * fb
            buf[idx] = y
            idx = (idx + 1) % d
            out[i] += y * 0.25
    for d, g in ((int(SR * 0.005), 0.7), (int(SR * 0.0017), 0.7)):
        buf = zeros(d)
        idx = 0
        res = zeros(len(out))
        for i in range(len(out)):
            bv = buf[idx]
            v = out[i] + bv * g
            buf[idx] = v
            res[i] = bv - v * g
            idx = (idx + 1) % d
        out = res
    return [dry[i] * (1 - wet) + out[i] * wet * 1.6 for i in range(len(out))]


def formant_voice(rng, n, f0, formants, jitter=0.02, breath=0.12, shape="saw"):
    """A voice: an oscillator through parallel band-pass formants [(freq, q, gain)...]."""
    src = osc(n, f0, shape, rng, jitter)
    out = zeros(n)
    for fr, q, g in formants:
        band = filt(src, "bp", fr, q)
        for i in range(n):
            out[i] += band[i] * g
    if breath:
        air = filt(noise(rng, n), "bp", formants[1][0] if len(formants) > 1 else 1200, 1.2)
        for i in range(n):
            out[i] += air[i] * breath
    return out


def karplus(rng, n, freq, decay=0.996, bright=0.5):
    d = max(2, int(SR / freq))
    buf = [rng.uniform(-1, 1) * (1 - bright) + rng.uniform(-1, 1) * bright for _ in range(d)]
    out = zeros(n)
    idx = 0
    for i in range(n):
        out[i] = buf[idx]
        nxt = (idx + 1) % d
        buf[idx] = decay * 0.5 * (buf[idx] + buf[nxt])
        idx = nxt
    return out


# ------------------------------------------------------------------ recipes
def r_swing(rng, p):
    w, ring, heat = p.get("weight", 0.4), p.get("ring", 0.5), p.get("heat", 0.0)
    dur = 0.22 + 0.2 * w
    n = N(dur)
    f0, f1 = 700 - 380 * w, 3200 - 1700 * w
    air = filt(noise(rng, n), "bp", lambda t: f0 + (f1 - f0) * math.sin(math.pi * min(t / dur, 1.0) * 0.5 + 0.0) ** 1.4 * (1 - 0.5 * (t / dur) ** 2), 1.3 + w)
    air = mul(air, shape_env(n, [(0, 0), (dur * 0.38, 1.0), (dur * 0.62, 0.55), (dur, 0)]))
    parts = [(scale(air, 1.4), 0, 1.0)]
    if ring > 0:                                              # the sheen of metal: a few inharmonic partials decaying fast
        for fr, g in ((2650, 0.5), (4140, 0.35), (6030, 0.2)):
            fr *= 1 - 0.25 * w
            t = mul(osc(N(0.18), fr), env(N(0.18), 0.002, 0, 0.05 + 0.04 * (1 - w)))
            parts.append((scale(t, ring * g * 0.28), dur * 0.3, 1.0))
    if heat > 0:                                              # a hot blade: a low rumble and crackle
        rum = filt(noise(rng, n), "lp", 220, 0.9)
        parts.append((scale(mul(rum, shape_env(n, [(0, 0), (dur * 0.4, 1), (dur, 0)])), 1.5 * heat), 0, 1.0))
        for _ in range(int(6 * heat)):
            k = rng.uniform(0, dur * 0.9)
            c = scale(mul(filt(noise(rng, N(0.012)), "hp", 2500), env(N(0.012), 0.0005, 0, 0.003)), 0.5)
            parts.append((c, k, 1.0))
    return mix(*parts)


def r_twang(rng, p):
    f, dec = p.get("pitch", 150), p.get("decay", 0.9975)
    n = N(0.55)
    s = karplus(rng, n, f, dec, 0.25)
    s = filt(s, "lp", 2600)
    s = mul(s, env(n, 0.001, 0, 0.28))
    thwip = mul(filt(noise(rng, N(0.09)), "bp", lambda t: 1800 + 5000 * t / 0.09, 1.6), env(N(0.09), 0.003, 0, 0.03))
    knock = mul(osc(N(0.05), lambda t: 220 - 800 * t), env(N(0.05), 0.0005, 0, 0.012))
    return mix((scale(s, 2.2), 0, 1.0), (scale(thwip, 0.9), 0.02, 1.0), (scale(knock, 0.8), 0, 1.0))


def r_zap(rng, p):
    boom = p.get("boom", 1.0)
    n = N(0.9)
    crack = zeros(n)
    t = 0.0
    while t < 0.35:                                          # a ragged train of bursts, each filtered and sharp
        ln = rng.uniform(0.004, 0.022)
        burst = mul(filt(noise(rng, N(ln)), "hp", rng.uniform(1500, 4500)), env(N(ln), 0.0003, 0, ln * 0.5))
        for i, v in enumerate(burst):
            if int(t * SR) + i < n:
                crack[int(t * SR) + i] += v * rng.uniform(0.5, 1.2) * math.exp(-t * 6)
        t += rng.uniform(0.003, 0.03)
    low = mul(osc(n, lambda t: 110 * math.exp(-t * 2.6) + 28), env(n, 0.004, 0, 0.3))
    rumble = mul(filt(noise(rng, n), "lp", 260), env(n, 0.01, 0, 0.35))
    out = mix((scale(crack, 1.1), 0, 1.0), (scale(low, 1.1 * boom), 0, 1.0), (scale(rumble, 0.9 * boom), 0, 1.0))
    return reverb(sat(out, 1.4), 0.22, 1.3)


def r_water(rng, p):
    dur = p.get("length", 0.9)
    n = N(dur)
    surge = filt(noise(rng, n), "bp", lambda t: 350 + 1100 * math.sin(math.pi * t / dur), 0.9)
    surge = mul(surge, shape_env(n, [(0, 0), (dur * 0.35, 1), (dur * 0.7, 0.7), (dur, 0)]))
    parts = [(scale(surge, 1.6), 0, 1.0)]
    for _ in range(9):                                       # bubbles: short rising sines
        k = rng.uniform(0.05, dur * 0.8)
        f = rng.uniform(300, 900)
        b = mul(osc(N(0.06), lambda t, f=f: f * (1 + 6 * t)), env(N(0.06), 0.002, 0, 0.02))
        parts.append((scale(b, rng.uniform(0.15, 0.35)), k, 1.0))
    return reverb(mix(*parts), 0.15, 0.9)


def r_gulp(rng, p):
    parts = []
    for i in range(int(p.get("count", 3))):
        k = 0.0 + i * rng.uniform(0.13, 0.17)
        f = rng.uniform(260, 340) - i * 25
        pop = mul(osc(N(0.11), lambda t, f=f: f * math.exp(-t * 6) + 70), env(N(0.11), 0.002, 0, 0.035))
        sw = mul(filt(noise(rng, N(0.1)), "bp", lambda t, f=f: f * 1.6, 1.1), env(N(0.1), 0.01, 0, 0.03))
        parts += [(scale(pop, 1.3), k, 1.0), (scale(sw, 0.5), k, 1.0)]
    parts.append((scale(mul(osc(N(0.22), lambda t: 520 - 300 * t), env(N(0.22), 0.01, 0, 0.07)), 0.18), 0.5, 1.0))   # the 'ahh' after
    return mix(*parts)


def r_horn(rng, p):
    notes = p.get("notes", [110, 147])
    ln = p.get("length", 0.8)
    parts = []
    t0 = 0.0
    for k, f in enumerate(notes):
        d = ln * (1.5 if k == len(notes) - 1 else 0.75)
        n = N(d)
        vib = lambda t, f=f: f * (1 + 0.006 * math.sin(TAU * 5.4 * t) * min(t / 0.25, 1))
        s = zeros(n)
        for h, g in ((1, 1.0), (2, 0.8), (3, 0.6), (4, 0.4), (5, 0.25), (6, 0.15)):
            hs = mul(osc(n, lambda t, h=h: vib(t) * h), [1.0] * n)
            for i in range(n):
                s[i] += hs[i] * g
        s = filt(s, "lp", lambda t: 500 + 1900 * min(t / 0.22, 1.0), 0.8)               # a brass note opens up as it speaks
        breath = mul(filt(noise(rng, n), "bp", 1400, 0.8), shape_env(n, [(0, 1), (0.08, 0.15), (d, 0.06)]))
        s = mix(s, (scale(breath, 0.25), 0, 1.0))
        s = mul(s, shape_env(n, [(0, 0), (0.05, 0.9), (0.12, 0.75), (d * 0.8, 0.8), (d, 0)]))
        parts.append((scale(s, 0.35), t0, 1.0))
        t0 += d * 0.7
    return reverb(sat(mix(*parts), 1.6), 0.28, 1.4)


VOW = {"ah": [(700, 7, 1.0), (1100, 8, 0.7), (2500, 9, 0.35)], "oh": [(450, 7, 1.0), (800, 8, 0.6), (2400, 9, 0.2)],
       "uh": [(520, 7, 1.0), (1190, 8, 0.55), (2390, 9, 0.25)], "ow": [(500, 7, 1.0), (900, 8, 0.8), (2300, 9, 0.2)]}


def _formants(name, size):
    return [(f / size, q, g) for f, q, g in VOW[name]]


def r_roar(rng, p):
    f0, size, ln, rise = p.get("f0", 75), p.get("size", 1.0), p.get("length", 1.1), p.get("rise", 0.3)
    n = N(ln)
    pitch = lambda t: f0 * (1 + 0.35 * math.sin(math.pi * min(t / ln, 1.0)) * rise + 0.5 * rise * (t / ln)) * (1 - 0.35 * (t / ln) ** 2)
    v = formant_voice(rng, n, pitch, _formants("ah", size), jitter=0.05, breath=0.35)
    gr = osc(n, lambda t: pitch(t) * 0.5, "saw", rng, 0.08)                              # a sub-octave growl
    gr = filt(gr, "lp", 300 / size)
    amp = shape_env(n, [(0, 0), (ln * 0.12, 1.0), (ln * 0.6, 0.8), (ln, 0)])
    out = mul(mix(v, (scale(gr, 0.6), 0, 1.0)), amp)
    return reverb(sat(out, 2.2), 0.2, 1.2)


def r_howl(rng, p):
    f0, voices, ln = p.get("f0", 190), p.get("voices", 3), p.get("length", 1.3)
    n = N(ln)
    parts = []
    for k in range(voices):
        det = 1 + (k - (voices - 1) / 2) * 0.045
        pitch = lambda t, det=det: f0 * det * (0.7 + 0.5 * min(t / (ln * 0.45), 1) - 0.18 * max(t / ln - 0.55, 0)) * (1 + 0.012 * math.sin(TAU * 5 * t))
        v = formant_voice(rng, n, pitch, _formants("ow", 1.0), jitter=0.03, breath=0.25)
        parts.append((mul(v, shape_env(n, [(0, 0), (0.12, 1), (ln * 0.8, 0.8), (ln, 0)])), k * 0.03, 0.6))
    return reverb(sat(mix(*parts), 1.8), 0.3, 1.4)


def r_hiss(rng, p):
    ln, rasp, wet = p.get("length", 0.7), p.get("rasp", 0.4), p.get("wet", 0.0)
    n = N(ln)
    air = filt(noise(rng, n), "hp", 3200)
    air = filt(air, "bp", lambda t: 5500 + 1500 * math.sin(TAU * 3 * t), 0.8)
    mod = [0.75 + 0.25 * math.sin(TAU * 31 * i / SR) for i in range(n)]
    air = mul(mul(air, mod), shape_env(n, [(0, 0), (0.08, 1), (ln * 0.7, 0.85), (ln, 0)]))
    parts = [(scale(air, 1.8), 0, 1.0)]
    if rasp > 0:
        v = formant_voice(rng, n, lambda t: 110 - 30 * t / ln, _formants("uh", 1.0), 0.06, 0.4)
        parts.append((scale(mul(v, shape_env(n, [(0, 0), (0.15, 1), (ln, 0)])), rasp * 0.9), 0.05, 1.0))
    for _ in range(int(wet * 14)):                            # a gurgle: a spatter of bubbles
        k = rng.uniform(0, ln * 0.9)
        f = rng.uniform(180, 520)
        parts.append((scale(mul(osc(N(0.05), lambda t, f=f: f * (1 + 7 * t)), env(N(0.05), 0.002, 0, 0.015)), rng.uniform(0.25, 0.6)), k, 1.0))
    return reverb(mix(*parts), 0.15, 0.8)


def r_boom(rng, p):
    f0, ln = p.get("f0", 62), p.get("length", 1.0)
    n = N(ln)
    v = formant_voice(rng, n, lambda t: f0 * (1.15 - 0.3 * t / ln), _formants("oh", 1.4), 0.03, 0.2)
    v = mul(v, shape_env(n, [(0, 0), (0.1, 1), (ln * 0.55, 0.85), (ln, 0)]))
    thunder = fade_edges(r_zap(rng, {"boom": 1.2})[:N(ln + 0.5)], 0.002, 0.3)
    return reverb(sat(mix((v, 0, 0.9), (thunder, 0.05, 0.7)), 1.6), 0.3, 1.1)


def r_hit(rng, p):
    w = p.get("weight", 0.5)
    n = N(0.2)
    body = mul(filt(noise(rng, n), "lp", 500 - 220 * w, 0.9), env(n, 0.001, 0, 0.04 + 0.03 * w))
    thump = mul(osc(n, lambda t: 140 * math.exp(-t * 14) + 55), env(n, 0.001, 0, 0.06))
    tick = mul(filt(noise(rng, N(0.015)), "hp", 2200), env(N(0.015), 0.0005, 0, 0.004))
    return mix((scale(body, 1.6), 0, 1.0), (scale(thump, 1.4), 0, 1.0), (scale(tick, 0.6), 0, 1.0))


def r_grunt(rng, p):
    f0, ln, size = p.get("f0", 130), p.get("length", 0.5), p.get("size", 1.0)
    n = N(ln)
    v = formant_voice(rng, n, lambda t: f0 * (1.1 - 0.5 * (t / ln)), _formants("uh", size), 0.05, 0.3)
    v = mul(v, shape_env(n, [(0, 0), (0.03, 1), (ln * 0.5, 0.8), (ln, 0)]))
    return reverb(sat(v, 1.8), 0.12, 0.7)


def r_tink(rng, p):
    f, ln = p.get("pitch", 1850), p.get("length", 0.28)
    n = N(ln)
    parts = []
    for ratio, g, dec in ((1.0, 1.0, 0.07), (1.52, 0.55, 0.05), (2.41, 0.4, 0.035), (3.7, 0.2, 0.02)):
        parts.append((scale(mul(osc(n, f * ratio), env(n, 0.0004, 0, dec)), g * 0.5), 0, 1.0))
    parts.append((scale(mul(filt(noise(rng, N(0.01)), "hp", 3000), env(N(0.01), 0.0003, 0, 0.002)), 0.8), 0, 1.0))
    return mix(*parts)


def r_screech(rng, p):
    f, ln = p.get("pitch", 2100), p.get("length", 0.4)
    n = N(ln)
    pitch = lambda t: f * (0.8 + 0.9 * (t / ln) ** 0.6 - 0.35 * (t / ln) ** 3) * (1 + 0.03 * math.sin(TAU * 28 * t))
    v = formant_voice(rng, n, pitch, [(1800, 8, 1.0), (3300, 9, 0.6), (5200, 9, 0.3)], 0.04, 0.4)
    return reverb(sat(mul(v, shape_env(n, [(0, 0), (0.04, 1), (ln * 0.7, 0.8), (ln, 0)])), 2.0), 0.12, 0.7)


def r_burst(rng, p):
    ln, heat = p.get("length", 0.7), p.get("heat", 1.0)
    n = N(ln)
    gust = filt(noise(rng, n), "lp", lambda t: 2600 * math.exp(-t * 3.2) + 250, 0.8)
    gust = mul(gust, shape_env(n, [(0, 0), (0.03, 1), (ln * 0.4, 0.7), (ln, 0)]))
    parts = [(scale(gust, 1.8), 0, 1.0), (scale(mul(osc(n, lambda t: 90 * math.exp(-t * 3) + 40), env(n, 0.004, 0, 0.18)), 0.9 * heat), 0, 1.0)]
    for _ in range(int(14 * heat)):
        k = rng.uniform(0.05, ln * 0.95)
        parts.append((scale(mul(filt(noise(rng, N(0.01)), "hp", 2500), env(N(0.01), 0.0004, 0, 0.003)), rng.uniform(0.3, 0.8)), k, 1.0))
    return reverb(sat(mix(*parts), 1.4), 0.18, 1.0)


def r_chime(rng, p):
    f, k = p.get("pitch", 880), int(p.get("notes", 3))
    ratios = (1.0, 1.25, 1.5, 2.0)
    parts = []
    for i in range(k):
        fr = f * ratios[i % 4]
        n = N(0.7)
        t = mul(mix(osc(n, fr), (scale(osc(n, fr * 2.76), 0.18), 0, 1.0)), env(n, 0.002, 0, 0.22))
        parts.append((scale(t, 0.5), i * 0.075, 1.0))
    return reverb(mix(*parts), 0.25, 1.0)


RECIPES = {"swing": r_swing, "twang": r_twang, "zap": r_zap, "water": r_water, "gulp": r_gulp, "horn": r_horn, "roar": r_roar, "howl": r_howl, "hiss": r_hiss, "boom": r_boom,
           "hit": r_hit, "grunt": r_grunt, "tink": r_tink, "screech": r_screech, "burst": r_burst, "chime": r_chime}


# ------------------------------------------------------------------ rendering and measurement
def render(spec):
    """Samples for one record. Normalised to a peak of `peak` (default 0.89, about -1 dBFS) times `gain` (default 1), with soft edges and trailing silence trimmed."""
    if spec["recipe"] not in RECIPES:
        raise ValueError(f"unknown recipe {spec['recipe']}; known: {sorted(RECIPES)}")
    rng = random.Random(f"{spec['id']}:{spec.get('seed', 0)}")
    x = RECIPES[spec["recipe"]](rng, spec)
    mean = sum(x) / len(x)
    x = [v - mean for v in x]                                    # remove DC
    end = len(x)
    floor = 0.002 * max(abs(v) for v in x)
    while end > 1 and abs(x[end - 1]) < floor:
        end -= 1
    x = x[:end]
    pk = max(abs(v) for v in x) or 1.0
    x = scale(x, spec.get("peak", 0.89) * spec.get("gain", 1.0) / pk)
    return fade_edges(x, 0.002, min(0.05, len(x) / SR * 0.25))


def to_pcm16(x):
    return b"".join(struct.pack("<h", max(-32768, min(32767, int(round(v * 32767))))) for v in x)


def write_wav(path, x):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(to_pcm16(x))


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        raw = w.readframes(w.getnframes())
        ch, sw = w.getnchannels(), w.getsampwidth()
    vals = struct.unpack("<" + "h" * (len(raw) // 2), raw)
    return [v / 32768.0 for v in vals[::ch]] if sw == 2 else []


def analyse(x):
    n = len(x)
    pk = max(abs(v) for v in x)
    rms = math.sqrt(sum(v * v for v in x) / n)
    lead = next((i for i, v in enumerate(x) if abs(v) > 0.02 * pk), 0)
    tail = next((i for i, v in enumerate(reversed(x)) if abs(v) > 0.02 * pk), 0)
    clip = sum(1 for v in x if abs(v) >= 0.999)
    blk = 441                                                    # a click is a step far above that block's typical step (noise steps a lot, but evenly)
    step = 0.0
    for b in range(0, n - 1, blk):
        seg = x[b:b + blk + 1]
        d = sorted(abs(seg[i] - seg[i - 1]) for i in range(1, len(seg)))
        if d and d[-1] > 0.05:
            step = max(step, d[-1] / (d[len(d) // 2] + 0.01))
    last = max(abs(v) for v in x[-N(0.003):])
    dc = abs(sum(x) / n)
    zc = sum(1 for i in range(1, n) if (x[i - 1] < 0) != (x[i] < 0))
    centroid = zc * SR / (2 * n)                                 # zero-crossing rate: a cheap stand-in for brightness (Hz)
    return {"seconds": round(n / SR, 3), "peak_dbfs": round(20 * math.log10(max(pk, 1e-9)), 1), "rms_dbfs": round(20 * math.log10(max(rms, 1e-9)), 1),
            "lead_ms": round(lead / SR * 1000, 1), "tail_ms": round(tail / SR * 1000, 1), "clipped": clip, "max_step": round(step, 2), "end_level": round(last, 4),
            "dc": round(dc, 5), "zcr_hz": round(centroid)}


def check(spec, a):
    """Pass/fail lines. Limits are for a short game effect played over music: audible, not clipped, no click, a clean start and end."""
    lo, hi = spec.get("min_seconds", 0.08), spec.get("max_seconds", 3.0)
    cl = spec.get("click_limit", 80.0 if spec.get("recipe") in ("burst", "zap", "swing", "boom") else 14.0)
    out = [("length", lo <= a["seconds"] <= hi, f"{a['seconds']} s (limit {lo} to {hi})"),
           ("peak", -6.0 <= a["peak_dbfs"] <= -0.3, f"{a['peak_dbfs']} dBFS"),
           ("loudness", a["rms_dbfs"] >= -30.0, f"{a['rms_dbfs']} dBFS rms (at least -30)"),
           ("clipping", a["clipped"] == 0, f"{a['clipped']} clipped samples"),
           ("start", a["lead_ms"] <= 25.0, f"{a['lead_ms']} ms before the sound starts (at most 25: a game effect must feel instant)"),
           ("end", a["end_level"] < 0.02, f"ends at level {a['end_level']} (no click)"),
           ("click", a["max_step"] < cl, f"largest sample step is {a['max_step']}x the block's typical step (limit {cl}; crackling recipes are allowed sharp pops)"),
           ("dc", a["dc"] < 0.01, f"offset {a['dc']}")]
    return out


def render_bank(specs, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    report, ok = [], True
    for s in specs:
        x = render(s)
        write_wav(outdir / f"{s['id']}.wav", x)
        a = analyse(x)
        res = check(s, a)
        bad = [f"{k}: {m}" for k, good, m in res if not good]
        ok &= not bad
        report.append({"id": s["id"], "recipe": s["recipe"], **a, "pass": not bad, "failed": bad})
    (outdir / "sfx-report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    return ok, report


def main(argv):
    if len(argv) >= 2 and argv[1] == "list":
        print("\n".join(sorted(RECIPES)))
        return 0
    if len(argv) >= 4 and argv[1] == "render":
        spec = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
        specs = spec["sounds"] if isinstance(spec, dict) else spec
        ok, rep = render_bank(specs, argv[3])
        for r in rep:
            print(f"[{'PASS' if r['pass'] else 'FAIL'}] {r['id']:<18} {r['recipe']:<8} {r['seconds']:>5} s  peak {r['peak_dbfs']:>5}  rms {r['rms_dbfs']:>5}  {'; '.join(r['failed'])}")
        print("SFX " + ("PASSED" if ok else "FAILED"))
        return 0 if ok else 1
    if len(argv) >= 3 and argv[1] == "check":
        bad = 0
        for f in sorted(Path(argv[2]).glob("*.wav")):
            a = analyse(read_wav(f))
            fails = [m for k, good, m in check({}, a) if not good]
            bad += bool(fails)
            print(f"[{'FAIL' if fails else 'PASS'}] {f.name:<24} {a['seconds']} s  peak {a['peak_dbfs']}  rms {a['rms_dbfs']}  {'; '.join(fails)}")
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
