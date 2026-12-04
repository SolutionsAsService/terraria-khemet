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


def feather(c, p0, ang, L, wid, rp, base, tip=None, tipt=0.8):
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
            r_ = tip if (tip is not None and t > tipt) else rp
            c.set(x, y, r_[int(clamp(v, 0, 0.999) * 8)])


def ang_s(a_deg, s):
    a = math.radians(a_deg)
    return math.atan2(math.sin(a), s * math.cos(a))


def lerp2(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def boss_sun(frame, w=270, h=260):
    c = Canvas(w, h)
    f = frame % 4
    ph = f * math.pi / 2
    sn = math.sin(ph)
    dy = [0, -1, -2, -1][f]
    beat = [0, -7, -13, -6][f]                      # wing beat (wrist rise)
    pulse = [0, 1, 2, 1][f]
    glow = set()
    HX, HY = CX, 84 + dy

    # ================================================================ sun disc, banded corona, rotating rays
    rot = math.radians(f * 3.75)
    for k in range(24):
        a = k * math.pi / 12 + rot - math.pi / 2
        long_ = k % 2 == 0
        Ln = (50 + 4 * pulse * (1 if k % 4 == 0 else 0.5)) if long_ else (30 + 2 * pulse)
        wd = 7.0 if long_ else 5.0
        r0 = R - 6
        ca, sa = math.cos(a), math.sin(a)
        nx, ny = -sa, ca
        pts = [(CX + ca * r0 + nx * wd, DCY + sa * r0 + ny * wd), (CX + ca * (R + Ln), DCY + sa * (R + Ln)), (CX + ca * r0 - nx * wd, DCY + sa * r0 - ny * wd)]
        cells = _mask(pts)
        sgn = 1.0 if (nx * LX + ny * LY) > 0 else -1.0
        for (x, y) in cells:
            dxp, dyp = x + .5 - CX, y + .5 - DCY
            t = clamp(((dxp * ca + dyp * sa) - r0) / (R + Ln - r0))
            u = (dxp * nx + dyp * ny)
            v = 0.86 - 0.62 * t + 0.14 * clamp(u / wd * sgn * 2, -1, 1) * (1 - t)
            if abs(u) < 0.7 and t < 0.8:
                v += 0.08
            c.set(x, y, FIRE[int(clamp(v, 0, 0.999) * 8)])
    hx0, hy0 = HX, HY - 4
    for y in range(DCY - R - 1, DCY + R + 2):
        for x in range(CX - R - 1, CX + R + 2):
            dxp, dyp = x + .5 - CX, y + .5 - DCY
            d = math.hypot(dxp, dyp) / R
            if d > 1.0:
                continue
            ang = math.degrees(math.atan2(dyp, dxp)) + f * 3.75
            hd = math.hypot(x + .5 - hx0, y + .5 - hy0)
            v = 0.26 + 0.46 * (1 - d) ** 1.1 + 0.52 * max(0.0, 1 - hd / 40.0) ** 1.3 + 0.045 * math.sin(math.radians(ang * 12))
            v += 0.05 * math.sin(d * 40.0 - ph)
            if d > 0.84:                                         # engraved gold rim
                rv = 0.5 + 0.30 * ((dxp * LX + dyp * LY) / R)
                if 0.88 < d < 0.96 and int((ang % 360) / 7.5) % 2 == 0:
                    rv -= 0.26
                if d > 0.975 or d < 0.855:
                    rv += 0.14 if d > 0.975 else -0.2
                c.set(x, y, GOLD[int(clamp(rv, 0, 0.999) * 8)])
            else:
                c.set(x, y, FIRE[int(clamp(v, 0, 0.999) * 8)])
    # corona haze: stepped glow falloff beyond the rays' bases (dithered, no alpha)
    for y in range(DCY - R - 26, DCY + R + 27):
        for x in range(CX - R - 26, CX + R + 27):
            if not (0 <= x < w and 0 <= y < h) or c.px[y * w + x][3]:
                continue
            d = math.hypot(x + .5 - CX, y + .5 - DCY) - R
            if d <= 0 or d > 24:
                continue
            i = 1 - d / 24.0
            if i > 0.62:
                t = FIRE[3]
            elif i > 0.40:
                t = FIRE[2]
            elif i > 0.22:
                t = FIRE[1]
            elif i > 0.06 and BAYER[y & 1][x & 1] < (i - 0.06) / 0.16 * 0.9:
                t = FIRE[0]
            else:
                continue
            c.set(x, y, t)
            glow.add((x, y))

    # ================================================================ wings
    for s in (-1, 1):
        X = lambda dx, s=s: CX + s * dx
        Wr = (X(66), 94 + beat + dy)
        El = (X(48), 110 + beat * 0.5 + dy)
        Sh = (X(26), 122 + dy)
        for k in range(9):                                           # secondaries (back row, hang down)
            t = k / 8.0
            b = lerp2(Wr, Sh, 0.08 + 0.84 * t)
            feather(c, b, ang_s(64 + t * 46 + beat * 0.45, s), 72 - t * 18, 7.2, GOLD, 0.55 + 0.05 * (k % 2), CRIM, 0.82)
        for k in range(9):                                           # primaries (the long fan beyond the wrist)
            t = k / 8.0
            b = lerp2(Wr, El, 0.5 * t)
            feather(c, b, ang_s(-17 + t * 68 + beat * 1.0, s), 70 - t * 18, 6.8, LINEN, 0.60 + 0.05 * (k % 2), LAPIS, 0.72)
        for k in range(8):                                           # primary coverts
            t = k / 7.0
            b = lerp2(Wr, El, 0.05 + 0.95 * t)
            feather(c, b, ang_s(-10 + (1 - t) * 14 + t * 58 + beat * 0.9, s), 34 - t * 6, 5.6, LAPIS, 0.58 + 0.04 * (k % 2))
        for k in range(8):                                           # secondary coverts
            t = k / 7.0
            b = lerp2(El, Sh, 0.05 + 0.9 * t)
            feather(c, b, ang_s(72 + t * 40 + beat * 0.35, s), 36 - t * 4, 6.2, GOLD, 0.64 + 0.04 * (k % 2), LAPIS, 0.8)
        for k in range(10):                                          # lesser coverts along the leading edge
            t = k / 9.0
            b = lerp2(Sh, Wr, t)
            b = (b[0], b[1] - 4 + 2 * math.sin(t * 3))
            feather(c, b, ang_s(50 - t * 40 + beat * 0.6, s), 18, 4.0, LINEN, 0.66)

    # ================================================================ flame tails under the body
    for k, off in enumerate((-30, -18, -7, 5, 17, 29)):
        sw = 4 * math.sin(ph + k * 1.4)
        top = 214
        ln = [26, 38, 44, 41, 33, 24][k] + 2 * pulse
        pts = [(CX + off - 7, top), (CX + off + 7, top), (CX + off + 3 + sw, top + ln * 0.55), (CX + off + sw * 1.8, top + ln), (CX + off - 3 + sw, top + ln * 0.55)]
        for (x, y) in _mask(pts):
            t = (y - top) / ln
            u = (x + .5 - (CX + off + sw * t)) / 6.0
            c.set(x, y, FIRE[int(clamp(0.88 - 0.7 * t - 0.12 * abs(u), 0, 0.999) * 8)])
    for s in (-1, 1):                                                # linen sashes streaming from the belt
        cells = set()
        for y in range(172, 247):
            tt = (y - 172) / 75.0
            xc = CX + s * (16 + tt * 22) + 4 * math.sin(ph + y * 0.07 + (1 if s > 0 else 2.2))
            hw = 6.5 - tt * 2.0
            if tt > 0.9:
                hw *= (1 - (tt - 0.9) * 7)
            for x in range(int(xc - hw), int(xc + hw)):
                cells.add((x, y))
        paint(c, cells, LINEN, folds(CX + s * 14, 150, 9, ph, 0.22, 0.30, cells, 0.62, 70.0), 0.07)

    # ================================================================ kilt (pleated linen shendyt)
    sw1 = 2 * sn
    kilt = _mask([(CX - 19, 170 + dy), (CX + 19, 170 + dy), (CX + 36, 222 + sw1), (CX + 12, 232), (CX - 12, 232), (CX - 36, 222 - sw1)])
    paint(c, kilt, LINEN, folds(CX, 140, 15, 0.6, 0.24, 0.34, kilt, 0.60, 70.0), 0.07)
    apron = _mask([(CX - 8, 174 + dy), (CX + 8, 174 + dy), (CX + 15, 230), (CX - 15, 230)])
    paint(c, apron, GOLD, lambda x, y: 0.62 + 0.18 * ((x - CX) * LX) / 8.0 + (-0.22 if (x - CX) % 4 == 0 else 0) - 0.18 * ((y - 174) / 56.0), 0.06)
    for y in range(178, 229, 6):                                     # lapis stud row down the apron
        c.set(CX, y, LAPIS[5]); c.set(CX, y + 1, LAPIS[2]); c.set(CX - 1, y, LAPIS[4])
    for x in range(CX - 36, CX + 37):                                # gold hem band
        dxa = abs(x - CX)
        yb = int(232 - (dxa - 12) * (10 + (sw1 if x > CX else -sw1)) / 24.0) if dxa > 12 else 232
        for yy in range(yb - 4, yb + 1):
            if c.get(x, yy)[3]:
                c.set(x, yy, GOLD[int(clamp(0.58 + 0.3 * (yb - 2 - yy) / 3.0 + (0.14 if (x // 3) % 2 else -0.06), 0, 0.999) * 8)])
    belt = _mask([(CX - 20, 166 + dy), (CX + 20, 166 + dy), (CX + 21, 176 + dy), (CX - 21, 176 + dy)])
    paint(c, belt, GOLD, lambda x, y: 0.58 + 0.3 * ((y - 171) * LY) / 5 + (0.16 if (x // 4) % 2 else -0.08), 0.06)
    paint(c, disc(CX, 171 + dy, 5.5), LAPIS, sph(CX, 171 + dy, 5.5, 5.5, 0.5, 0.55), 0.0)
    c.set(CX - 2, 169 + dy, LAPIS[7])

    # ================================================================ torso: plate armour
    to = _mask([(CX - 24, 100 + dy), (CX + 24, 100 + dy), (CX + 38, 110 + dy), (CX + 36, 126 + dy), (CX + 26, 150 + dy), (CX + 19, 168 + dy), (CX - 19, 168 + dy), (CX - 26, 150 + dy), (CX - 36, 126 + dy), (CX - 38, 110 + dy)])
    pecs = ell(CX - 15, 126 + dy, 17, 13) | ell(CX + 15, 126 + dy, 17, 13)
    base_t = grad(to, 0.34, 0.56)

    def tor(x, y):
        v = base_t(x, y)
        if (x, y) in pecs:
            v += 0.10
            if y > 134 + dy:
                v -= 0.10
        yy = y - dy
        if yy > 150 and (yy - 150) % 6 == 0:
            v -= 0.24
        elif yy > 150 and (yy - 150) % 6 == 1:
            v += 0.10
        if abs(x - CX) < 1.6 and yy > 120:
            v -= 0.15
        return v
    paint(c, to, GOLD, tor, 0.08)
    for (rx_, ry_) in ((-30, 114), (30, 114), (-26, 134), (26, 134), (-22, 154), (22, 154)):        # rivets
        c.set(CX + rx_, ry_ + dy, GOLD[7]); c.set(CX + rx_, ry_ + 1 + dy, GOLD[1])
    ccy = 142 + dy                                                   # scarab core: blazing, ringed in lapis, pulsing
    rr = 10 + pulse
    paint(c, disc(CX, ccy, 15), LAPIS, sph(CX, ccy, 15, 15, 0.46, 0.55), 0.0)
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
    for k in range(8):                                               # solar flare spikes around the core
        a = k * math.pi / 4 + ph * 0.5
        for j in range(15, 21 + pulse):
            x, y = int(CX + math.cos(a) * j), int(ccy + math.sin(a) * j * 0.95)
            if 0 <= x < w and 0 <= y < h and (c.px[y * w + x][3] == 0 or j < 18):
                c.set(x, y, FIRE[7] if j < 17 else FIRE[6] if j < 19 else FIRE[5])
                glow.add((x, y))

    # ================================================================ arms, pauldrons, winged bracers, hands with sun orbs
    for s in (-1, 1):
        X = lambda dx, s=s: CX + s * dx
        Sh = (X(31), 116 + dy)
        El = (X(50), 108 + beat * 0.5 + dy)
        Wr = (X(68), 94 + beat + dy)
        paint(c, capsule(Sh, El, 9.5, 8), GOLD, cyl(Sh, El, 9, 0.42, 0.5), 0.07)
        paint(c, capsule(El, Wr, 8, 6.5), GOLD, cyl(El, Wr, 8, 0.42, 0.55), 0.07)
        b0, b1 = lerp2(El, Wr, 0.38), lerp2(El, Wr, 0.92)
        paint(c, capsule(b0, b1, 8.8, 7.4), GOLD, cyl(b0, b1, 8.6, 0.44, 0.6), 0.06)
        mid = lerp2(b0, b1, 0.5)
        paint(c, disc(mid[0], mid[1], 3), LAPIS, sph(mid[0], mid[1], 3, 3, 0.5, 0.6), 0.0)
        for k in range(3):                                           # blade-wings on the bracer
            tip = (b0[0] - s * (12 + k * 3), b0[1] + 10 + k * 6 + beat * 0.15)
            tri = _mask([(b0[0], b0[1] - 6 + k * 3), (b0[0], b0[1] + 4 + k * 3), tip])
            paint(c, tri, GOLD, grad(tri, 0.3, 0.52 + 0.06 * k), 0.07)
        pc = (X(34), 108 + dy)
        paint(c, ell(pc[0], pc[1], 15, 11), GOLD, lambda x, y, pc=pc: sph(pc[0], pc[1], 15, 11, 0.44, 0.6)(x, y) + (-0.2 if abs(math.hypot((x - pc[0]) / 15.0, (y - pc[1]) / 11.0) - 0.72) < 0.06 else 0), 0.08)
        paint(c, disc(pc[0], pc[1] - 1, 3.2), CRIM, sph(pc[0], pc[1] - 1, 3.2, 3.2, 0.5, 0.55), 0.0)
        c.set(pc[0] - 1, pc[1] - 2, CRIM[7])
        hc = (Wr[0] + s * 6, Wr[1] - 2)
        paint(c, ell(hc[0], hc[1], 6, 5), GOLD, sph(hc[0], hc[1], 6, 5, 0.4, 0.6), 0.07)
        for k in range(4):
            c.line(Wr[0] + s * (3 + k * 2.4), Wr[1] - 6, Wr[0] + s * (4 + k * 2.2), Wr[1] - 10, GOLD[2])
        ox, oy = Wr[0] + s * 8, Wr[1] - 17                           # the sun orb above the hand
        for (x, y) in disc(ox, oy, 11):
            i = 1 - math.hypot(x + .5 - ox, y + .5 - oy) / (9 + pulse * 0.6)
            c.set(x, y, FIRE[7] if i > 0.6 else FIRE[6] if i > 0.42 else FIRE[5] if i > 0.26 else FIRE[4] if i > 0.1 else FIRE[3] if i > -0.1 else FIRE[2])
            if i <= 0.1:
                glow.add((x, y))
        for k in range(6):
            a = k * math.pi / 3 + ph * 0.7 * s
            for j in range(11, 15 + pulse):
                x, y = int(ox + math.cos(a) * j), int(oy + math.sin(a) * j)
                c.set(x, y, FIRE[6] if j < 13 else FIRE[4])
                glow.add((x, y))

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

    # ================================================================ head
    neck = _mask([(HX - 8, HY + 10), (HX + 8, HY + 10), (HX + 11, 104 + dy), (HX - 11, 104 + dy)])
    paint(c, neck, GOLD, lambda x, y: 0.32, 0.0)
    cap = _mask([(HX - 17, HY - 2), (HX - 19, HY - 16), (HX - 11, HY - 27), (HX, HY - 29), (HX + 11, HY - 27), (HX + 19, HY - 16), (HX + 17, HY - 2)])
    for sd in (-1, 1):                                               # nemes lappets, striped lapis and gold
        lap = _mask([(HX + sd * 12, HY), (HX + sd * 18, HY - 2), (HX + sd * 24, HY + 24), (HX + sd * 31, HY + 38), (HX + sd * 18, HY + 40), (HX + sd * 13, HY + 24)])
        ev = {p for p in lap if (p[1] // 3) % 2 == 0}
        paint(c, ev, LAPIS, cyl((HX + sd * 18, HY), (HX + sd * 24, HY + 38), 8, 0.4, 0.56), 0.0, lap)
        paint(c, lap - ev, GOLD, cyl((HX + sd * 18, HY), (HX + sd * 24, HY + 38), 8, 0.4, 0.58), 0.0, lap)
    evc = {p for p in cap if (p[1] // 3) % 2 == 0}
    paint(c, evc, LAPIS, sph(HX, HY - 10, 20, 20, 0.4, 0.55), 0.0, cap)
    paint(c, cap - evc, GOLD, sph(HX, HY - 10, 20, 20, 0.4, 0.62), 0.0, cap)
    bd = _mask([(HX - 3, HY + 12), (HX + 3, HY + 12), (HX + 4, HY + 32), (HX + 3, HY + 36), (HX - 3, HY + 36), (HX - 4, HY + 32)])
    paint(c, bd, LAPIS, lambda x, y: 0.56 + 0.2 * ((x - HX) * LX) / 4.0 + (0.16 if (y // 3) % 2 else -0.12), 0.0)
    face = ell(HX, HY, 12, 15)

    def ff(x, y):
        nx, ny = (x + .5 - HX) / 12.0, (y + .5 - HY) / 15.0
        v = 0.6 + 0.36 * (nx * LX + ny * LY) + 0.12 * math.sqrt(max(0, 1 - nx * nx - ny * ny)) - 0.05
        if 0.2 < ny < 0.55 and abs(nx) < 0.15:
            v += 0.12
        return v
    paint(c, face, GOLD, ff, 0.07)
    for e in (-1, 1):                                                # kohl eyes aflame
        ex = HX + e * 5
        for xx in range(-3, 4):
            c.set(ex + xx, HY - 3, GOLD[0])
            c.set(ex + xx, HY - 2, FIRE[7] if abs(xx) <= 1 else FIRE[6] if abs(xx) == 2 else FIRE[4])
            c.set(ex + xx, HY - 5 + (1 if abs(xx) > 2 else 0), GOLD[1])
        c.set(ex + e * 4, HY - 3, GOLD[0]); c.set(ex + e * 5, HY - 2, GOLD[0])
        glow.add((ex, HY - 2))
    for yy in range(HY - 1, HY + 7):
        c.set(HX, yy, GOLD[6]); c.set(HX + 1, yy, GOLD[3])
    c.set(HX - 1, HY + 7, GOLD[1]); c.set(HX + 2, HY + 7, GOLD[1]); c.set(HX, HY + 7, GOLD[2])
    for xx in range(-3, 4):
        c.set(HX + xx, HY + 10, GOLD[1] if abs(xx) < 3 else GOLD[2]); c.set(HX + xx, HY + 11, GOLD[5])
    red = _mask([(HX - 14, HY - 26), (HX + 14, HY - 26), (HX + 15, HY - 40), (HX + 18, HY - 56), (HX + 12, HY - 58), (HX + 9, HY - 44), (HX - 5, HY - 40), (HX - 13, HY - 34)])
    paint(c, red, CRIM, grad(red, 0.36, 0.55), 0.08)
    wh = _mask([(HX - 6, HY - 27), (HX + 6, HY - 27), (HX + 8, HY - 38), (HX + 10, HY - 52), (HX + 8, HY - 64), (HX + 4, HY - 70), (HX, HY - 71), (HX - 4, HY - 70), (HX - 8, HY - 64), (HX - 10, HY - 52), (HX - 8, HY - 38)])
    paint(c, wh, LINEN, lambda x, y: 0.7 + 0.3 * ((x - HX) * LX) / 8.0 + 0.1 * ((y - HY + 50) * LY) / 20.0 - (0.14 if (y - HY) % 9 == 0 else 0), 0.07)
    for k in range(3):                                               # gold rings around the white crown
        yy = int(HY - 32 - k * 14)
        for xx in range(HX - 9, HX + 10):
            if c.get(xx, yy)[3]:
                c.set(xx, yy, GOLD[5 if xx < HX else 3])
    bandg = _mask([(HX - 15, HY - 24), (HX + 15, HY - 24), (HX + 16, HY - 20), (HX - 16, HY - 20)])
    paint(c, bandg, GOLD, lambda x, y: 0.6 + 0.3 * ((x - HX) * LX) / 16.0, 0.05)
    ur = _mask([(HX - 3, HY - 17), (HX + 3, HY - 17), (HX + 5, HY - 25), (HX + 4, HY - 30), (HX + 1, HY - 33), (HX - 1, HY - 33), (HX - 4, HY - 30), (HX - 5, HY - 25)])
    paint(c, ur, GOLD, lambda x, y: 0.62 + 0.3 * ((x - HX) * LX) / 5.0, 0.0)
    c.set(HX - 1, HY - 29, FIRE[7]); c.set(HX + 1, HY - 29, FIRE[7])
    glow.add((HX, HY - 29))

    # ================================================================ drifting solar sparks
    for k in range(10):
        a = k * math.pi / 5 + rot * 1.4
        rr_ = R + 58 + 6 * math.sin(k * 2.1 + ph)
        sx_, sy_ = int(CX + math.cos(a) * rr_), int(DCY + math.sin(a) * rr_ * 0.98)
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
    quantize(c, 100)
    return c
