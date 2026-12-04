"""boss2_khemet_sun: the Sun Pharaoh (Khemet's final boss) redrawn at Calamity scale (270 x 260).

A radiant god-king before a blazing sun disc: banded corona with an engraved gold rim and 24 rotating rays, great falcon wings of individually barbed feathers
(white-gold primaries with lapis tips, gold secondaries, lapis and gold coverts), gold plate armour with engraving and rivets, a lapis and gold usekh collar,
nemes headcloth, pschent with a glowing uraeus, a blazing scarab core, pleated white-gold linen, flame tails and sun orbs in the hands. Eight-tone hue-shifted
ramps, height-field shading, stepped glow falloff, selective outline and a cool lapis rim light as second source. Deterministic, no alpha.
"""
import math
from .psprite import Canvas, hexc
from .art import _mask, quantize


def _r(*h):
    return [hexc(x) for x in h]


GOLD = _r("#2a1408", "#5a3006", "#8e5410", "#c58218", "#eaae2a", "#ffd048", "#ffeb86", "#fffcc8")
FIRE = _r("#2a0610", "#5e0f1c", "#962016", "#cf3c14", "#f26a14", "#ff9c22", "#ffd052", "#fff6c0")
LAPIS = _r("#060c2c", "#0f1a5a", "#1a2f8c", "#2850bc", "#3f78e0", "#6aa2f4", "#a0c8ff", "#dcefff")
LINEN = _r("#3a2a30", "#6c5348", "#a28a6c", "#cdb890", "#e8d8aa", "#f6ecca", "#fdf6de", "#ffffff")
CRIM = _r("#1e0408", "#4a0a14", "#7c121c", "#b01c24", "#d83a2c", "#f46a44", "#ff9c76", "#ffd0b0")
RIM = (90, 140, 255)
LX, LY = -0.62, -0.78
CX, DCY, R = 135, 112, 68
BAYER = ((0.0, 0.5), (0.75, 0.25))


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def disc(cx, cy, r):
    return {(x, y) for y in range(int(cy - r - 1), int(cy + r + 2)) for x in range(int(cx - r - 1), int(cx + r + 2)) if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r}


def ell(cx, cy, rx, ry):
    return {(x, y) for y in range(int(cy - ry - 1), int(cy + ry + 2)) for x in range(int(cx - rx - 1), int(cx + rx + 2)) if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1}


def capsule(p0, p1, r0, r1):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    cells = _mask([(x0 + nx * r0, y0 + ny * r0), (x1 + nx * r1, y1 + ny * r1), (x1 - nx * r1, y1 - ny * r1), (x0 - nx * r0, y0 - ny * r0)])
    return cells | disc(x0, y0, r0) | disc(x1, y1, r1)


def paint(c, cells, rp, fn, edge=0.10, ref=None):
    n = len(rp)
    ref = cells if ref is None else ref
    for (x, y) in cells:
        v = fn(x, y)
        if edge:
            if (x, y - 1) not in ref or (x - 1, y) not in ref:
                v += edge
            elif (x, y + 1) not in ref or (x + 1, y) not in ref:
                v -= edge
        c.set(x, y, rp[int(clamp(v, 0, 0.999) * n)])


def grad(cells, k=0.30, base=0.55):
    xs = [p[0] for p in cells]
    ys = [p[1] for p in cells]
    cx, cy = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
    rad = max(4.0, math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2.0)
    return lambda x, y: base + k * ((x - cx) * LX + (y - cy) * LY) / rad


def sph(cx, cy, rx, ry, k=0.42, base=0.5):
    def f(x, y):
        nx, ny = (x + .5 - cx) / rx, (y + .5 - cy) / ry
        return base + k * (nx * LX + ny * LY) + 0.16 * (math.sqrt(max(0, 1 - nx * nx - ny * ny)) - 0.5)
    return f


def cyl(p0, p1, r, k=0.40, base=0.52):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    if nx * LX + ny * LY < 0:
        nx, ny = -nx, -ny

    def f(x, y):
        t = clamp(((x + .5 - x0) * nx + (y + .5 - y0) * ny) / max(r, 1.0), -1, 1)
        return base + k * t + 0.14 * (math.sqrt(1 - t * t) - 0.5)
    return f


def folds(ax, ay, n, ph, amp=0.26, k=0.30, cells=None, base=0.55, reach=55.0):
    g = grad(cells, k, base) if cells else (lambda x, y: base)

    def f(x, y):
        dx, dy = x + .5 - ax, y + .5 - ay
        d = math.hypot(dx, dy) + 1e-6
        a = (math.atan2(dx, dy) + 0.05 * math.sin(d * 0.07 + ph)) * n
        i = int(math.floor(a))
        t = a - i
        amt = amp * clamp(d / reach, 0.25, 1.0) * (0.6 + 0.8 * (((i * 2654435761) >> 9) % 100 / 100.0))
        if t < 0.16:
            p = -1.0 + t / 0.16 * 0.4
        elif t < 0.6:
            p = -0.6 + (t - 0.16) / 0.44 * 1.5
        else:
            p = 0.9 - (t - 0.6) / 0.4 * 0.9
        return g(x, y) + amt * p
    return f


def feather(c, p0, ang, L, wid, rp, base, tip=None, tipt=0.8, mid=None, midt=0.45):
    """One barbed feather: rib highlight, sloping vane lit from the upper left, barb grooves, shadowed under-edge, rounded tip, optional contrasting tip colour."""
    ca, sa = math.cos(ang), math.sin(ang)
    x0, y0 = p0
    nx, ny = -sa, ca
    sg = 1.0 if (nx * LX + ny * LY) > 0 else -1.0
    ex, ey = x0 + ca * L, y0 + sa * L
    for y in range(int(min(y0, ey) - wid - 1), int(max(y0, ey) + wid + 2)):
        for x in range(int(min(x0, ex) - wid - 1), int(max(x0, ex) + wid + 2)):
            dx, dy = x + .5 - x0, y + .5 - y0
            t = (dx * ca + dy * sa) / L
            if t < 0 or t > 1:
                continue
            if t < 0.12:
                pr = 0.72 + 2.3 * t
            elif t < 0.68:
                pr = 1.0
            else:
                pr = max(0.0, 1.0 - ((t - 0.68) / 0.32) ** 1.7) ** 0.6
            w = wid * pr
            u = dx * nx + dy * ny
            if abs(u) > w or w < 0.6:
                continue
            un = u / w
            lit = un * sg
            v = base + 0.20 * clamp(lit * 1.5, -1, 1)
            if abs(un) < 0.16:
                v += 0.17
            elif ((t * L * 0.5 - abs(un) * wid * 0.6) % 3.0) < 1.0:
                v -= 0.085
            if abs(un) > 0.8 and lit < 0:
                v -= 0.16
            if t < 0.1:
                v -= 0.12
            r_ = tip if (tip is not None and t > tipt) else (mid if (mid is not None and t > midt) else rp)
            c.set(x, y, r_[int(clamp(v, 0, 0.999) * 8)])


def ang_s(a_deg, s):
    a = math.radians(a_deg)
    return math.atan2(math.sin(a), s * math.cos(a))


def lerp2(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


TLEN = (1.0, .7, .9, .6, .85, .55, .95, .65, .8, .58, .92, .72)
SLEN = (.6, .95, .5, .85, .7, 1.0, .55, .9, .65, .8, .5, .9)


def _fit(c, cx, cy, a, r0, L, mg):
    ca, sa = math.cos(a), math.sin(a)
    while L > 5 and not (mg <= cx + ca * (r0 + L) < c.w - mg and mg <= cy + sa * (r0 + L) < c.h - mg):
        L -= 1
    return L


def tongue(c, cx, cy, a, r0, L, wid, ph, seed, amp, base=0.96):
    """Flame-tongue flare: an S-curved, tapering lick, white-hot at the root and cooling to red, with streak texture."""
    ca, sa = math.cos(a), math.sin(a)
    nx, ny = -sa, ca
    best = {}
    steps = int(L * 1.5) + 2
    for i in range(steps + 1):
        t = i / steps
        off = amp * math.sin(t * 3.3 + ph + seed) * t
        px, py = cx + ca * (r0 + L * t) + nx * off, cy + sa * (r0 + L * t) + ny * off
        wd = wid * (1 - t) ** 0.75 * (1 + 0.16 * math.sin(t * 9 + seed))
        if wd < 0.6:
            continue
        for y in range(int(py - wd - 1), int(py + wd + 2)):
            for x in range(int(px - wd - 1), int(px + wd + 2)):
                d = math.hypot(x + .5 - px, y + .5 - py)
                if d > wd:
                    continue
                v = base - 0.72 * t - 0.2 * (d / wd) ** 1.5
                lat = (x + .5 - px) * nx + (y + .5 - py) * ny
                if int(abs(lat) * 1.2 + t * L / 3.0) % 3 == 0:
                    v -= 0.07
                if (x, y) not in best or best[(x, y)] < v:
                    best[(x, y)] = v
    for (x, y), v in best.items():
        if 0 <= x < c.w and 0 <= y < c.h:
            c.set(x, y, FIRE[int(clamp(v, 0, 0.999) * 8)])


def orb(c, glow, ox, oy, r, ph, pulse, seed):
    for (x, y) in disc(ox, oy, r + 3):
        d = math.hypot(x + .5 - ox, y + .5 - oy)
        i = 1 - d / (r + pulse * 0.6)
        if i > 0.55:
            t = FIRE[7]
        elif i > 0.38:
            t = FIRE[6]
        elif i > 0.24:
            t = FIRE[5]
        elif i > 0.1:
            t = FIRE[4]
        elif i > -0.06:
            t = FIRE[3]
        else:
            t = FIRE[2]
        c.set(x, y, t)
        if i <= 0.1:
            glow.add((x, y))
    for k in range(8):
        a = k * math.pi / 4 + 0.3 + seed
        L = (r * 0.9 + 3 * math.sin(ph + k * 1.3)) * (1.0 if k % 2 else 0.7)
        tongue(c, ox, oy, a, r - 1, L, r * 0.35, ph, k * 1.7 + seed, 3.0)


def boss_sun(frame, w=270, h=260):
    c = Canvas(w, h)
    f = frame % 4
    ph = f * math.pi / 2
    sn = math.sin(ph)
    dy = [0, -1, -2, -1][f]
    beat = [0, -7, -13, -6][f]
    pulse = [0, 1, 2, 1][f]
    glow = set()
    HX, HY = CX, 84 + dy
    DY0 = 102                                                       # disc centre y (behind the head and crown)
    RR = 66

    # ================================================================ blazing sun: textured spikes, flame-tongue flares, white-hot banded disc
    for k in range(12):                                             # straight textured rays of differing lengths (breathing)
        a = math.radians(k * 30 + 22)
        Ln = (14 + 24 * SLEN[k]) * (1 + 0.12 * math.sin(ph + k * 1.7 + 1.0))
        Ln = _fit(c, CX, DY0, a, RR, Ln, 3)
        wd = 6.5
        r0 = RR - 8
        ca, sa = math.cos(a), math.sin(a)
        nx, ny = -sa, ca
        cells = _mask([(CX + ca * r0 + nx * wd, DY0 + sa * r0 + ny * wd), (CX + ca * (RR + Ln), DY0 + sa * (RR + Ln)), (CX + ca * r0 - nx * wd, DY0 + sa * r0 - ny * wd)])
        sgn = 1.0 if (nx * LX + ny * LY) > 0 else -1.0
        for (x, y) in cells:
            dxp, dyp = x + .5 - CX, y + .5 - DY0
            t = clamp(((dxp * ca + dyp * sa) - r0) / (RR + Ln - r0))
            u = dxp * nx + dyp * ny
            v = 0.84 - 0.58 * t + 0.14 * clamp(u / wd * sgn * 2, -1, 1) * (1 - t)
            if abs(u) < 0.8 and t < 0.85:
                v += 0.1
            if int(t * (RR + Ln - r0) / 3.5) % 2 == 0 and abs(u) > 1.5:
                v -= 0.07
            c.set(x, y, FIRE[int(clamp(v, 0, 0.999) * 8)])
    for k in range(12):                                             # flame-tongue flares
        a = math.radians(k * 30 + 7)
        Ln = (22 + 26 * TLEN[k]) * (1 + 0.18 * math.sin(ph + k * 0.9))
        Ln = _fit(c, CX, DY0, a, RR - 4, Ln, 8)
        tongue(c, CX, DY0, a, RR - 4, Ln, 8.5, ph, k * 2.3, 5.0 * (1 if k % 2 else -1))
    for y in range(DY0 - RR - 1, DY0 + RR + 2):
        for x in range(CX - RR - 1, CX + RR + 2):
            dxp, dyp = x + .5 - CX, y + .5 - DY0
            d = math.hypot(dxp, dyp) / RR
            if d > 1.0:
                continue
            ang = math.degrees(math.atan2(dyp, dxp))
            nz = ((x * 73856093) ^ (y * 19349663)) >> 4
            v = 1.18 - 0.62 * d ** 1.5
            v = 0.45 * v + 0.55 * (int(v * 6.0) / 6.0 + 0.04)         # corona banding
            v += 0.05 * math.sin(math.radians(ang * 7) + d * 11.0 - ph) + 0.035 * ((nz % 7) / 6.0 - 0.5)
            if d > 0.89:
                rv = 0.5 + 0.32 * ((dxp * LX + dyp * LY) / RR)
                if 0.92 < d < 0.975 and int(((ang % 360) / 360.0) * 48) % 2 == 0:
                    rv -= 0.26
                if d > 0.975:
                    rv += 0.16
                elif d < 0.92:
                    rv -= 0.18
                c.set(x, y, GOLD[int(clamp(rv, 0, 0.999) * 8)])
            else:
                c.set(x, y, FIRE[int(clamp(v, 0, 0.999) * 8)])
    for y in range(DY0 - RR - 28, DY0 + RR + 29):                   # heat haze: wavering stepped glow beyond the disc
        for x in range(CX - RR - 28, CX + RR + 29):
            if not (0 <= x < w and 0 <= y < h) or c.px[y * w + x][3]:
                continue
            dxp, dyp = x + .5 - CX, y + .5 - DY0
            lim = 22 + 6 * math.sin(math.atan2(dyp, dxp) * 9 + ph)
            d = math.hypot(dxp, dyp) - RR
            if d <= 0 or d > lim:
                continue
            i = 1 - d / lim
            if i > 0.6:
                t = FIRE[3]
            elif i > 0.4:
                t = FIRE[2]
            elif i > 0.22:
                t = FIRE[1]
            elif i > 0.06 and BAYER[y & 1][x & 1] < (i - 0.06) / 0.16 * 0.9:
                t = FIRE[0]
            else:
                continue
            c.set(x, y, t)
            glow.add((x, y))

    # ================================================================ wings (left raised, right drooping)
    WS = {-1: ((CX - 70, 78 + beat * 0.9 + dy), (CX - 50, 100 + beat * 0.4 + dy), -17), 1: ((CX + 66, 116 + beat * 0.25 + dy), (CX + 48, 124 + dy), 10)}
    for s in (-1, 1):
        Wr, El, rot = WS[s]
        Sh = (CX + s * 26, 122 + dy)
        for k in range(9):                                           # secondaries: gold, crimson, lapis tips
            t = k / 8.0
            b = lerp2(Wr, Sh, 0.08 + 0.84 * t)
            feather(c, b, ang_s(64 + t * 46 + beat * 0.45 + rot * 0.6, s), 72 - t * 18, 7.2, GOLD, 0.55 + 0.05 * (k % 2), LAPIS, 0.86, CRIM, 0.52)
        for k in range(9):                                           # primaries: gold root, crimson, lapis tips
            t = k / 8.0
            b = lerp2(Wr, El, 0.5 * t)
            feather(c, b, ang_s(-17 + t * 68 + beat * 1.0 + rot, s), 70 - t * 18, 6.8, GOLD, 0.60 + 0.05 * (k % 2), LAPIS, 0.7, CRIM, 0.36)
        for k in range(8):                                           # primary coverts
            t = k / 7.0
            b = lerp2(Wr, El, 0.05 + 0.95 * t)
            feather(c, b, ang_s(-10 + (1 - t) * 14 + t * 58 + beat * 0.9 + rot, s), 34 - t * 6, 5.6, CRIM, 0.6 + 0.04 * (k % 2), GOLD, 0.78)
        for k in range(8):                                           # secondary coverts
            t = k / 7.0
            b = lerp2(El, Sh, 0.05 + 0.9 * t)
            feather(c, b, ang_s(72 + t * 40 + beat * 0.35 + rot * 0.6, s), 36 - t * 4, 6.2, GOLD, 0.64 + 0.04 * (k % 2), CRIM, 0.78)
        for k in range(10):                                          # lesser coverts along the leading edge
            t = k / 9.0
            b = lerp2(Sh, Wr, t)
            b = (b[0], b[1] - 4 + 2 * math.sin(t * 3))
            feather(c, b, ang_s(50 - t * 40 + beat * 0.6 + rot * 0.8, s), 18, 4.0, LINEN, 0.66)

    # ================================================================ flame tails and streaming cloth
    for k, off in enumerate((-30, -18, -7, 5, 17, 29)):
        sw = 5 * math.sin(ph + k * 1.4)
        top = 214
        ln = [26, 38, 44, 41, 33, 24][k] + 3 * pulse
        pts = [(CX + off - 7, top), (CX + off + 7, top), (CX + off + 3 + sw, top + ln * 0.55), (CX + off + sw * 1.8, top + ln), (CX + off - 3 + sw, top + ln * 0.55)]
        for (x, y) in _mask(pts):
            t = (y - top) / ln
            u = (x + .5 - (CX + off + sw * t)) / 6.0
            c.set(x, y, FIRE[int(clamp(0.9 - 0.7 * t - 0.12 * abs(u), 0, 0.999) * 8)])
    for s, amp_, pal in ((-1, 7.0, CRIM), (1, 4.5, LINEN)):          # sashes: a long crimson streamer left, linen right
        cells = set()
        for y in range(170, 238):
            tt = (y - 170) / 68.0
            xc = CX + s * (16 + tt * 26) + amp_ * tt * math.sin(ph + y * 0.07 + (1 if s > 0 else 2.2))
            hw = 6.5 - tt * 2.2
            if tt > 0.9:
                hw *= (1 - (tt - 0.9) * 7)
            for x in range(int(xc - hw), int(xc + hw)):
                cells.add((x, y))
        paint(c, cells, pal, folds(CX + s * 14, 150, 9, ph, 0.22, 0.30, cells, 0.62 if pal is LINEN else 0.5, 70.0), 0.07)

    # ================================================================ kilt
    sw1 = 3 * sn
    kilt = _mask([(CX - 19, 170 + dy), (CX + 19, 170 + dy), (CX + 36, 222 + sw1), (CX + 12, 232), (CX - 12, 232), (CX - 36, 222 - sw1)])
    paint(c, kilt, LINEN, folds(CX, 140, 15, 0.6, 0.24, 0.34, kilt, 0.60, 70.0), 0.07)
    apron = _mask([(CX - 8, 174 + dy), (CX + 8, 174 + dy), (CX + 15, 230), (CX - 15, 230)])
    paint(c, apron, CRIM, lambda x, y: 0.5 + 0.16 * ((x - CX) * LX) / 8.0 + (-0.16 if (x - CX) % 4 == 0 else 0) - 0.14 * ((y - 174) / 56.0), 0.06)
    for y in range(178, 229, 6):
        c.set(CX, y, GOLD[6]); c.set(CX, y + 1, GOLD[3]); c.set(CX - 1, y, GOLD[5])
    for y in range(176, 230):
        t = (y - 176) / 54.0
        c.set(int(CX - 8 - 7 * t), y, GOLD[5]); c.set(int(CX + 8 + 7 * t), y, GOLD[3])
    for x in range(CX - 36, CX + 37):
        dxa = abs(x - CX)
        yb = int(232 - (dxa - 12) * (10 + (sw1 if x > CX else -sw1)) / 24.0) if dxa > 12 else 232
        for yy in range(yb - 4, yb + 1):
            if c.get(x, yy)[3]:
                c.set(x, yy, GOLD[int(clamp(0.58 + 0.3 * (yb - 2 - yy) / 3.0 + (0.14 if (x // 3) % 2 else -0.06), 0, 0.999) * 8)])
    belt = _mask([(CX - 20, 166 + dy), (CX + 20, 166 + dy), (CX + 21, 176 + dy), (CX - 21, 176 + dy)])
    paint(c, belt, GOLD, lambda x, y: 0.58 + 0.3 * ((y - 171) * LY) / 5 + (0.16 if (x // 4) % 2 else -0.08), 0.06)
    paint(c, disc(CX, 171 + dy, 5.5), CRIM, sph(CX, 171 + dy, 5.5, 5.5, 0.5, 0.6), 0.0)
    c.set(CX - 2, 169 + dy, CRIM[7])

    # ================================================================ torso: lapis plate armour, gold trim
    to = _mask([(CX - 24, 100 + dy), (CX + 24, 100 + dy), (CX + 38, 110 + dy), (CX + 36, 126 + dy), (CX + 26, 150 + dy), (CX + 19, 168 + dy), (CX - 19, 168 + dy), (CX - 26, 150 + dy), (CX - 36, 126 + dy), (CX - 38, 110 + dy)])
    pecs = ell(CX - 15, 126 + dy, 17, 13) | ell(CX + 15, 126 + dy, 17, 13)
    base_t = grad(to, 0.40, 0.46)

    def tor(x, y):
        v = base_t(x, y)
        if (x, y) in pecs:
            v += 0.12
            if y > 134 + dy:
                v -= 0.12
        yy = y - dy
        if yy > 150 and (yy - 150) % 6 == 0:
            v -= 0.24
        if abs(x - CX) < 1.6 and yy > 120:
            v -= 0.15
        return v
    paint(c, to, LAPIS, tor, 0.08)
    for (x, y) in to:                                                # gold edge trim, pec rims, belly plate rims, engraved chevrons
        yy = y - dy
        lit = (x - CX) * LX + (y - 130) * LY < 0
        if any((x + a_, y + b_) not in to for a_, b_ in ((2, 0), (-2, 0), (0, 2), (0, -2))):
            c.set(x, y, GOLD[5 if lit else 3])
        elif (x, y) in pecs and any((x + a_, y + b_) not in pecs for a_, b_ in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            c.set(x, y, GOLD[6 if lit else 2])
        elif yy > 150 and (yy - 150) % 6 == 1:
            c.set(x, y, GOLD[4 if lit else 2])
        elif yy < 120 and abs(x - CX) > 8 and ((abs(x - CX) + yy) % 7 == 0) and abs(x - CX) < 22:
            c.set(x, y, GOLD[3])
    for (rx_, ry_) in ((-30, 114), (30, 114), (-26, 134), (26, 134), (-22, 154), (22, 154)):
        c.set(CX + rx_, ry_ + dy, GOLD[7]); c.set(CX + rx_, ry_ + 1 + dy, GOLD[1])
    ccy = 142 + dy
    rr = 10 + pulse
    paint(c, disc(CX, ccy, 15), CRIM, sph(CX, ccy, 15, 15, 0.46, 0.5), 0.0)
    for (x, y) in disc(CX, ccy, 13) - disc(CX, ccy, 11):
        c.set(x, y, GOLD[5 if (x - CX) + (y - ccy) < 0 else 3])
    for (x, y) in disc(CX, ccy, 11):
        i = 1.0 - math.hypot(x + .5 - CX, y + .5 - ccy) / rr
        c.set(x, y, FIRE[7] if i > 0.55 else FIRE[6] if i > 0.38 else FIRE[5] if i > 0.22 else FIRE[4] if i > 0.08 else FIRE[3])
    sc = ell(CX, ccy + 1, 4.2, 5.6)
    paint(c, sc, GOLD, lambda x, y: 0.28 + 0.2 * ((x - CX) * LX) / 4.0 + (0.1 if abs(x - CX) < 1 else 0) - (0.2 if (y - ccy) % 4 == 0 else 0), 0.0)
    for k in range(3):
        c.set(CX - 6 + k, ccy - 4 + k, GOLD[3]); c.set(CX + 6 - k, ccy - 4 + k, GOLD[3])
    c.set(CX - 1, ccy - 6, GOLD[7]); c.set(CX, ccy - 6, GOLD[6])
    for k in range(8):
        a = k * math.pi / 4 + ph * 0.5
        for j in range(15, 21 + pulse):
            x, y = int(CX + math.cos(a) * j), int(ccy + math.sin(a) * j * 0.95)
            if 0 <= x < w and 0 <= y < h and (c.px[y * w + x][3] == 0 or j < 18):
                c.set(x, y, FIRE[7] if j < 17 else FIRE[6] if j < 19 else FIRE[5])
                glow.add((x, y))

    # ================================================================ arms: left raised holding the sun, right lowered trailing flame
    ARM = {-1: ((CX - 31, 116 + dy), (CX - 53, 101 + dy), (CX - 60, 76 + beat * 0.6 + dy)), 1: ((CX + 31, 118 + dy), (CX + 50, 134 + dy), (CX + 58, 154 + beat * 0.2 + dy))}
    for s in (-1, 1):
        Sh, El, Wr = ARM[s]
        paint(c, capsule(Sh, El, 9.5, 8), GOLD, cyl(Sh, El, 9, 0.42, 0.5), 0.07)
        paint(c, capsule(El, Wr, 8, 6.5), GOLD, cyl(El, Wr, 8, 0.42, 0.55), 0.07)
        b0, b1 = lerp2(El, Wr, 0.34), lerp2(El, Wr, 0.92)
        paint(c, capsule(b0, b1, 8.8, 7.4), LAPIS, cyl(b0, b1, 8.6, 0.46, 0.5), 0.06)
        c0, c1 = lerp2(b0, b1, 0.16), lerp2(b0, b1, 0.84)
        paint(c, capsule(b0, c0, 8.9, 8.5), GOLD, cyl(b0, c0, 8.8, 0.44, 0.6), 0.06)
        paint(c, capsule(c1, b1, 7.9, 7.5), GOLD, cyl(c1, b1, 7.8, 0.44, 0.6), 0.06)
        mid = lerp2(b0, b1, 0.5)
        paint(c, disc(mid[0], mid[1], 3), CRIM, sph(mid[0], mid[1], 3, 3, 0.5, 0.6), 0.0)
        for k in range(3):                                           # blade-wings on the bracer
            tip = (b0[0] - s * (12 + k * 3), b0[1] + 10 + k * 6 + beat * 0.15)
            tri = _mask([(b0[0], b0[1] - 6 + k * 3), (b0[0], b0[1] + 4 + k * 3), tip])
            paint(c, tri, GOLD, grad(tri, 0.3, 0.52 + 0.06 * k), 0.07)
        pc = (CX + s * 34, 108 + dy)
        paint(c, ell(pc[0], pc[1], 15, 11), CRIM, lambda x, y, pc=pc: sph(pc[0], pc[1], 15, 11, 0.5, 0.45)(x, y), 0.08)
        for (x, y) in ell(pc[0], pc[1], 15, 11):
            q = math.hypot((x - pc[0]) / 15.0, (y - pc[1]) / 11.0)
            if q > 0.84:
                c.set(x, y, GOLD[6 if (x - pc[0]) * LX + (y - pc[1]) * LY < 0 else 3])
            elif 0.6 < q < 0.68:
                c.set(x, y, GOLD[2])
        paint(c, disc(pc[0], pc[1] - 1, 3.2), GOLD, sph(pc[0], pc[1] - 1, 3.2, 3.2, 0.5, 0.65), 0.0)
        c.set(pc[0] - 1, pc[1] - 2, GOLD[7])
        if s < 0:
            hc = (Wr[0] - 1, Wr[1] - 5)
            paint(c, ell(hc[0], hc[1], 6, 5), GOLD, sph(hc[0], hc[1], 6, 5, 0.4, 0.6), 0.07)
            for k in range(4):
                c.line(Wr[0] - 4 + k * 2.4, Wr[1] - 9, Wr[0] - 4 + k * 2.2, Wr[1] - 13, GOLD[2])
        else:
            hc = (Wr[0] + 2, Wr[1] + 3)
            paint(c, ell(hc[0], hc[1], 6, 5), GOLD, sph(hc[0], hc[1], 6, 5, 0.4, 0.6), 0.07)
            for k in range(4):
                c.line(Wr[0] - 1 + k * 2.4, Wr[1] + 6, Wr[0] + k * 2.2, Wr[1] + 10, GOLD[2])
    Wl = ARM[-1][2]
    orb(c, glow, Wl[0] - 2, Wl[1] - 26, 12, ph, pulse, 0.0)
    Wl = ARM[1][2]
    tongue(c, Wl[0] + 5, Wl[1] + 16, math.pi / 2, 5, 34 + 3 * pulse, 7, ph, 1.3, 6.0)
    orb(c, glow, Wl[0] + 5, Wl[1] + 16, 8, ph + 1.0, pulse, 0.5)

    # ================================================================ usekh collar
    for (x, y) in ell(CX, 102 + dy, 36, 33):
        if y < 100 + dy:
            continue
        d = math.hypot((x + .5 - CX) / 36.0, (y + .5 - 102 - dy) / 33.0)
        if d > 1.0 or d < 0.42:
            continue
        band = int((d - 0.42) / 0.116)
        rp = (LAPIS, GOLD, LAPIS, CRIM, GOLD)[min(band, 4)]
        v = 0.52 + 0.28 * ((x - CX) * LX + (y - 102 - dy) * LY) / 40.0 + (0.14 if (x // 3 + y // 3) % 2 else -0.08)
        if (d - 0.42) / 0.116 - band < 0.14:
            v -= 0.2
        c.set(x, y, rp[int(clamp(v, 0, 0.999) * 8)])

    # ================================================================ head: larger commanding face, double crown
    neck = _mask([(HX - 9, HY + 12), (HX + 9, HY + 12), (HX + 12, 104 + dy), (HX - 12, 104 + dy)])
    paint(c, neck, GOLD, lambda x, y: 0.3, 0.0)
    for sd in (-1, 1):                                               # nemes lappets
        lap = _mask([(HX + sd * 14 + (4 if sd > 0 else 0), HY), (HX + sd * 21 + (4 if sd > 0 else 0), HY - 2), (HX + sd * 27 + (4 if sd > 0 else 0), HY + 24), (HX + sd * 34 + (4 if sd > 0 else 0), HY + 38), (HX + sd * 21 + (4 if sd > 0 else 0), HY + 40), (HX + sd * 16 + (4 if sd > 0 else 0), HY + 24)])
        ev = {p for p in lap if (p[1] // 3) % 2 == 0}
        paint(c, ev, LAPIS, cyl((HX + sd * 21, HY), (HX + sd * 27, HY + 38), 8, 0.4, 0.56), 0.0, lap)
        paint(c, lap - ev, GOLD, cyl((HX + sd * 21, HY), (HX + sd * 27, HY + 38), 8, 0.4, 0.58), 0.0, lap)
    # red deshret: tall back spire then wide base, white hedjet rising from it
    spire = _mask([(HX + 2, HY - 44), (HX + 15, HY - 44), (HX + 16, HY - 60), (HX + 12, HY - 66), (HX + 6, HY - 62), (HX + 3, HY - 52)])
    paint(c, spire, CRIM, grad(spire, 0.4, 0.52), 0.08)
    for yy in range(HY - 62, HY - 45, 3):
        for xx in range(HX + 4, HX + 15):
            if (xx, yy) in spire:
                c.set(xx, yy, CRIM[2])
    cap = _mask([(HX - 19, HY - 2), (HX - 21, HY - 18), (HX - 17, HY - 28), (HX - 15, HY - 42), (HX - 11, HY - 47), (HX + 11, HY - 47), (HX + 15, HY - 42), (HX + 17, HY - 28), (HX + 21, HY - 18), (HX + 19, HY - 2)])
    low = {p for p in cap if p[1] > HY - 28}
    evc = {p for p in low if (p[1] // 3) % 2 == 0}
    paint(c, evc, LAPIS, sph(HX, HY - 12, 21, 21, 0.4, 0.55), 0.0, low)
    paint(c, low - evc, GOLD, sph(HX, HY - 12, 21, 21, 0.4, 0.62), 0.0, low)
    redb = cap - low
    paint(c, redb, CRIM, grad(redb, 0.42, 0.55), 0.08)
    for yy in range(HY - 46, HY - 28, 4):                            # hammered rows on the red crown
        for xx in range(HX - 15, HX + 16, 4):
            if (xx, yy) in redb:
                c.set(xx + (yy // 4) % 2 * 2, yy, CRIM[6]) if (xx + (yy // 4) % 2 * 2, yy) in redb else None
    for xx in range(HX - 17, HX + 18):                               # gold band at the base of the red crown
        for yy in (HY - 29, HY - 28, HY - 27):
            if (xx, yy) in cap:
                c.set(xx, yy, GOLD[int(clamp(0.56 + 0.3 * ((xx - HX) * LX) / 17.0 + (0.14 if yy == HY - 29 else -0.1), 0, 0.999) * 8)])
    wh = _mask([(HX - 6, HY - 44), (HX + 6, HY - 44), (HX + 8, HY - 56), (HX + 9, HY - 66), (HX + 6, HY - 74), (HX + 2, HY - 77), (HX - 2, HY - 77), (HX - 6, HY - 74), (HX - 9, HY - 66), (HX - 8, HY - 56)])
    paint(c, wh, LINEN, lambda x, y: 0.7 + 0.3 * ((x - HX) * LX) / 8.0 + 0.1 * ((y - HY + 50) * LY) / 20.0 - (0.14 if (x - HX) in (-3, 2) else 0), 0.07)
    for k in range(3):
        yy = int(HY - 50 - k * 9)
        for xx in range(HX - 9, HX + 10):
            if (xx, yy) in wh or (xx, yy + 1) in wh:
                c.set(xx, yy, GOLD[5 if xx < HX else 3])
    cxs, cys = HX - 11, HY - 55                                       # curled wire on the front of the red crown
    for yy in range(int(cys + 4), HY - 44):
        c.set(cxs + 4, yy, GOLD[6]); c.set(cxs + 5, yy, GOLD[2])
    for i in range(30):
        an = i * 0.3 - 0.4
        r_ = 4.6 - i * 0.13
        x, y = int(cxs + math.cos(an) * r_), int(cys + math.sin(an) * r_)
        c.set(x, y, GOLD[6]); c.set(x + 1, y + 1, GOLD[2])
    c.set(int(cxs), int(cys), FIRE[7])
    glow.add((int(cxs), int(cys)))
    # the face in the Egyptian way: the head in profile (facing right), the eye drawn full-on, the shoulders and chest frontal. Soft, unisex features:
    # a straight nose, full lips, a rounded chin, a calm brow, no beard.
    FX = HX - 3
    prof = [(-12, -17), (-2, -19), (8, -17), (10, -12), (9, -8), (12, -4), (18, 0), (17, 2), (11, 3), (12, 5), (11, 7), (12, 9), (11, 12), (10, 16), (6, 19), (-2, 19), (-9, 15), (-12, 7)]
    face = _mask([(FX + px_, HY + py_) for px_, py_ in prof])

    def ff(x, y):
        nx, ny = (x + .5 - FX - 1) / 13.0, (y + .5 - HY) / 18.0
        v = 0.62 + 0.30 * (nx * LX + ny * LY) + 0.10 * math.sqrt(max(0, 1 - nx * nx * 0.8 - ny * ny * 0.7)) - 0.04
        if ny > 0.72:
            v -= 0.12
        if nx < -0.7:
            v -= 0.08
        if -0.1 < ny < 0.45 and nx > 0.1:
            v += 0.05
        return v
    paint(c, face, GOLD, ff, 0.06)
    for (x_, y_) in face:                                            # a firm front contour so the profile reads at once
        if (x_ + 1, y_) not in face and y_ > HY - 14:
            c.set(x_, y_, GOLD[1])
    ear = ell(FX - 8, HY - 1, 2.6, 4.2)
    paint(c, ear, GOLD, lambda x, y: 0.66 + 0.2 * ((x - FX + 8) * LX) / 3.0, 0.05)
    c.set(FX - 8, HY - 1, GOLD[1]); c.set(FX - 8, HY, GOLD[2])
    c.set(FX - 8, HY + 4, FIRE[7]); c.set(FX - 8, HY + 5, FIRE[5]); glow.add((FX - 8, HY + 4))          # an earring of sun-gold
    ex = FX + 3                                                      # the full-face almond eye with its long painted tail toward the ear
    for xx in range(-4, 5):
        top = HY - 9 + (1 if abs(xx) > 2 else 0)
        c.set(ex + xx, top, GOLD[0])
        c.set(ex + xx, top + 1, FIRE[6] if abs(xx) < 3 else FIRE[4])
        c.set(ex + xx, top + 2, FIRE[7] if abs(xx) < 2 else FIRE[5])
        c.set(ex + xx, top + 3 - (1 if abs(xx) > 3 else 0), GOLD[1])
    for xx in range(-11, -4):
        c.set(ex + xx, HY - 8 + (xx + 11) // 4, GOLD[0])               # the kohl tail
    for xx in range(-4, 6):
        c.set(ex + xx, HY - 12 - (1 if abs(xx - 1) < 3 else 0), GOLD[1])  # one calm arched brow
    glow.add((ex, HY - 7))
    for yy in range(HY - 9, HY - 2):                                 # the straight nose: a lit ridge, a shaded side, the nostril
        c.set(FX + 9 + (yy - HY + 9) * 8 // 7, yy, GOLD[6])
    c.set(FX + 15, HY, GOLD[2]); c.set(FX + 13, HY + 1, GOLD[0]); c.set(FX + 15, HY + 2, GOLD[1])
    for xx in range(FX + 6, FX + 12):                                # full lips: warm upper and lower with a soft mouth line
        c.set(xx, HY + 6, FIRE[4]); c.set(xx, HY + 8, FIRE[5])
    for xx in range(FX + 5, FX + 12):
        c.set(xx, HY + 7, GOLD[0] if xx < FX + 11 else GOLD[2])
    c.set(FX + 5, HY + 6, GOLD[1])
    c.set(FX + 11, HY + 9, GOLD[5]); c.set(FX + 10, HY + 12, GOLD[6])    # the chin catches the light
    for yy in range(HY + 12, HY + 18):                               # the jaw line
        c.set(FX - 9 + (yy - HY - 12) * 2 // 1, yy, GOLD[1])
    # the uraeus now rises from the brow at the front of the red crown, as it does in profile
    ur = _mask([(FX + 6, HY - 21), (FX + 12, HY - 21), (FX + 14, HY - 28), (FX + 13, HY - 33), (FX + 10, HY - 36), (FX + 8, HY - 36), (FX + 5, HY - 33), (FX + 4, HY - 28)])
    paint(c, ur, GOLD, lambda x, y: 0.62 + 0.3 * ((x - FX - 9) * LX) / 5.0, 0.0)
    c.set(FX + 8, HY - 32, FIRE[7]); c.set(FX + 10, HY - 32, FIRE[7])
    glow.add((FX + 9, HY - 32))
    # feet: two bare feet in profile beneath the kilt, gold anklets and sandal straps, so he stands on his own flame
    for fx in (CX - 17, CX + 3):
        foot = _mask([(fx, 233), (fx + 10, 233), (fx + 11, 238), (fx + 20, 241), (fx + 21, 246), (fx + 17, 248), (fx, 248), (fx - 1, 242)])
        paint(c, foot, GOLD, lambda x, y: 0.62 + 0.3 * (((x - fx - 10) * LX) / 11.0 + ((y - 240) * LY) / 8.0), 0.05)
        for xx in range(fx, fx + 11):
            c.set(xx, 234, GOLD[6] if (xx // 2) % 2 else GOLD[3])
        for k in range(3):
            c.set(fx + 12 + k * 3, 244 + k // 2, GOLD[1])
        for yy in range(238, 246):
            c.set(fx + 6 + (yy - 238) // 2, yy, LAPIS[5])
        c.set(fx + 21, 246, GOLD[1])
        for xx in range(fx - 1, fx + 18):
            c.set(xx, 248, GOLD[0])

    # ================================================================ drifting solar sparks (loops every 4 frames)
    for k in range(10):
        a = k * math.pi / 5 + f * math.pi * 0.05
        rr_ = RR + 62 + 6 * math.sin(k * 2.1 + ph)
        sx_, sy_ = int(CX + math.cos(a) * rr_), int(DY0 + math.sin(a) * rr_ * 0.9)
        if 3 < sx_ < w - 3 and 3 < sy_ < h - 3 and c.px[sy_ * w + sx_][3] == 0:
            c.set(sx_, sy_, FIRE[7])
            for dx_, dy_ in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.set(sx_ + dx_, sy_ + dy_, FIRE[5])
            glow.add((sx_, sy_))

    # ================================================================ selective outline (skips glow), lapis rim light, tight palette
    snap = list(c.px)
    for y in range(h):
        for x in range(w):
            if snap[y * w + x][3] == 0:
                best = None
                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx_, ny_ = x + ddx, y + ddy
                    if 0 <= nx_ < w and 0 <= ny_ < h and snap[ny_ * w + nx_][3] and (nx_, ny_) not in glow:
                        n = snap[ny_ * w + nx_]
                        if best is None or sum(n[:3]) < sum(best[:3]):
                            best = n
                if best is not None:
                    c.px[y * w + x] = (int(best[0] * .28), int(best[1] * .26), int(best[2] * .34 + 10), 255)
    snap = list(c.px)
    for y in range(h):
        for x in range(w):
            p = snap[y * w + x]
            if p[3] and (x, y) not in glow and p[0] > 40:
                r_ = snap[y * w + x + 1] if x + 1 < w else (0, 0, 0, 0)
                d_ = snap[(y + 1) * w + x] if y + 1 < h else (0, 0, 0, 0)
                if (sum(r_[:3]) < 90 or sum(d_[:3]) < 90) and r_[3] and d_[3] and (x + y) % 2 == 0:
                    c.px[y * w + x] = lerp(p, RIM, 0.36)
    quantize(c, 124)
    return c
