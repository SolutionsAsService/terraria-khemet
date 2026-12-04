"""boss2_minotaur: the Minotaur redrawn at boss scale (190 x 216 per frame).

A small normal-lit pixel painter: every body part is a set of cells, shaded from a smoothed height field into an 8-tone hue-shifted ramp
(cool shadows, warm lights), then fur strokes, striations, rivets, veins and growth rings are drawn along the flow of the form.
Glow (eyes, runes) falls off in three steps, a cool second light rims the lower right, and a selective outline closes the silhouette.
Deterministic: every random choice comes from a seeded generator.
"""
import math
import colorsys
from .psprite import Canvas, hexc
from . import art

LX, LY, LZ = -0.50, -0.66, 0.56
_n = math.sqrt(LX * LX + LY * LY + LZ * LZ)
LX, LY, LZ = LX / _n, LY / _n, LZ / _n


class Rng:
    def __init__(self, seed):
        self.s = seed * 2654435761 % 4294967296 or 1

    def f(self):
        self.s = (self.s * 1664525 + 1013904223) % 4294967296
        return (self.s >> 8) / 16777216.0

    def i(self, a, b):
        return a + int(self.f() * (b - a + 1))


def _hd(a, b):
    d = (b - a) % 1.0
    return d - 1.0 if d > 0.5 else d


def ramp8(base, cool=0.62, warm=0.10):
    r, g, b = hexc(base)[:3]
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    out = []
    for i in range(8):
        f = i / 7.0
        vv = min(1.0, v * (0.20 + 1.10 * f ** 0.85))
        hh = h
        if f < 0.5:
            hh += _hd(h, cool) * 0.24 * (0.5 - f) / 0.5
        if f > 0.6:
            hh += _hd(h, warm) * 0.22 * (f - 0.6) / 0.4
        ss = s * (0.92 + 0.22 * (1 - f))
        if f > 0.7:
            ss *= 1 - 0.5 * (f - 0.7) / 0.3
        rr, gg, bb = colorsys.hsv_to_rgb(hh % 1.0, max(0, min(1, ss)), vv)
        out.append((int(rr * 255), int(gg * 255), int(bb * 255), 255))
    return out


# ------------------------------------------------------------------ shapes
def c_poly(pts):
    return art._mask(pts)


def c_ell(cx, cy, rx, ry, rot=0.0):
    cs, sn = math.cos(rot), math.sin(rot)
    m = int(max(rx, ry)) + 2
    out = set()
    for y in range(int(cy) - m, int(cy) + m + 1):
        for x in range(int(cx) - m, int(cx) + m + 1):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            u, v = dx * cs + dy * sn, -dx * sn + dy * cs
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                out.add((x, y))
    return out


def c_cap(p0, p1, r0, r1):
    out = set()
    n = int(max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1]))) * 2 + 2
    for k in range(n + 1):
        t = k / float(n)
        x, y, r = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, r0 + (r1 - r0) * t
        out |= c_ell(x, y, r, r)
    return out


def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])


def c_bez(p0, p1, p2, p3, r0, r1, n=44):
    out = set()
    for k in range(n + 1):
        t = k / float(n)
        x, y = bez(p0, p1, p2, p3, t)
        r = r0 + (r1 - r0) * (t ** 0.8)
        out |= c_ell(x, y, max(r, 0.6), max(r, 0.6))
    return out


def spline(pts, k=6, closed=True):
    n = len(pts)
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        if not closed:
            p0 = pts[max(i - 1, 0)]
            p3 = pts[min(i + 2, n - 1)]
        for j in range(k):
            t = j / float(k)
            out.append((0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t ** 3),
                        0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t * t + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t ** 3)))
    if not closed:
        out.append(pts[-1])
    return out


def fringe(a, b, g, amp, step, seed):
    """Spikes along the line a->b pointing along g (tufts, tatters)."""
    rg = Rng(seed)
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(2, int(ln / step))
    pts = []
    for i in range(n):
        t0 = i / float(n)
        p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
        tm = t0 + (0.5 + (rg.f() - 0.5) * 0.4) / n
        pm = (a[0] + (b[0] - a[0]) * tm, a[1] + (b[1] - a[1]) * tm)
        L = amp * (0.45 + 0.9 * rg.f())
        pts.append(p0)
        pts.append((pm[0] + g[0] * L + (rg.f() - 0.5) * 2, pm[1] + g[1] * L))
    pts.append(b)
    return pts


# ------------------------------------------------------------------ shading
def _dfield(cells):
    xs = [p[0] for p in cells]
    ys = [p[1] for p in cells]
    x0, y0 = min(xs) - 1, min(ys) - 1
    W, H = max(xs) - x0 + 2, max(ys) - y0 + 2
    INF = 1e9
    d = [[0.0] * W for _ in range(H)]
    for (x, y) in cells:
        d[y - y0][x - x0] = INF
    for y in range(1, H):
        for x in range(1, W - 1):
            if d[y][x]:
                d[y][x] = min(d[y][x], d[y - 1][x] + 1, d[y][x - 1] + 1, d[y - 1][x - 1] + 1.4, d[y - 1][x + 1] + 1.4)
    for y in range(H - 2, -1, -1):
        for x in range(W - 2, 0, -1):
            if d[y][x]:
                d[y][x] = min(d[y][x], d[y + 1][x] + 1, d[y][x + 1] + 1, d[y + 1][x + 1] + 1.4, d[y + 1][x - 1] + 1.4)
    return {(x, y): d[y - y0][x - x0] for (x, y) in cells}


def paint(c, cells, rmp, bias=0.0, R=None, relief=1.0, shadow=True, pw=0.55):
    """Shade a part from a height field into the 8-tone ramp. Returns {(x, y): tone index}."""
    if not cells:
        return {}
    if shadow:
        s1 = set()
        for (x, y) in cells:
            for dx, dy in ((1, 1), (1, 0), (0, 1)):
                q = (x + dx, y + dy)
                if q not in cells:
                    s1.add(q)
        s2 = set()
        for (x, y) in s1:
            for dx, dy in ((1, 1), (1, 0), (0, 1)):
                q = (x + dx, y + dy)
                if q not in cells and q not in s1:
                    s2.add(q)
        for q, k in ((s1, 0.58), (s2, 0.8)):
            for (x, y) in q:
                p = c.get(x, y)
                if p[3]:
                    c.set(x, y, (int(p[0] * k * 0.95), int(p[1] * k * 0.97), int(min(255, p[2] * k * 1.08 + 4)), 255))
    d = _dfield(cells)
    mx = max(d.values())
    R = R or min(mx, 22.0)
    R = max(R, 2.0)
    z = {p: (min(v, R) / R) ** pw for p, v in d.items()}
    z2 = {}
    for (x, y) in cells:
        s = z[(x, y)] * 4
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            s += z.get((x + dx, y + dy), 0.0)
        z2[(x, y)] = s / 8.0
    K = R * 0.85 * relief
    idx = {}
    for (x, y) in cells:
        gx = (z2.get((x + 1, y), 0.0) - z2.get((x - 1, y), 0.0)) * 0.5 * K
        gy = (z2.get((x, y + 1), 0.0) - z2.get((x, y - 1), 0.0)) * 0.5 * K
        nx, ny, nz = -gx, -gy, 1.0
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        v = (nx * LX + ny * LY + nz * LZ) / ln
        t = (v + 0.10) / 1.10 + bias
        i = max(0, min(7, int(max(0.0, min(0.999, t)) * 8)))
        idx[(x, y)] = i
        c.set(x, y, rmp[i])
    return idx


def strokes(c, idx, rmp, rg, n, length, flow, dark=-2, light=1, jit=0.35, wide=True):
    keys = list(idx.keys())
    if not keys:
        return
    for _ in range(n):
        x, y = keys[rg.i(0, len(keys) - 1)]
        a = flow(x, y) + (rg.f() - 0.5) * 2 * jit
        L = length * (0.6 + 0.8 * rg.f())
        ca, sa = math.cos(a), math.sin(a)
        for k in range(int(L * 1.6)):
            px, py = int(round(x + ca * k * 0.65)), int(round(y + sa * k * 0.65))
            if (px, py) not in idx:
                break
            c.set(px, py, rmp[max(0, min(7, idx[(px, py)] + dark))])
            if wide:
                qx, qy = int(round(x - sa * 1.0 + ca * k * 0.65)), int(round(y + ca * 1.0 + sa * k * 0.65))
                if (qx, qy) in idx and k < L * 1.6 - 2:
                    c.set(qx, qy, rmp[max(0, min(7, idx[(qx, qy)] + light))])


def line_in(c, idx, rmp, p0, p1, ds):
    n = int(max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1]))) + 1
    for k in range(n + 1):
        t = k / float(n)
        x, y = int(round(p0[0] + (p1[0] - p0[0]) * t)), int(round(p0[1] + (p1[1] - p0[1]) * t))
        if (x, y) in idx:
            c.set(x, y, rmp[max(0, min(7, idx[(x, y)] + ds))])


def blend(c, x, y, col, t):
    x, y = int(x), int(y)
    p = c.get(x, y)
    if p[3]:
        c.set(x, y, tuple(int(p[i] + (col[i] - p[i]) * t) for i in range(3)) + (255,))


def glow(c, cx, cy, col, radii=(2.6, 4.6, 6.8), ts=(0.62, 0.34, 0.14)):
    for y in range(int(cy - 8), int(cy + 9)):
        for x in range(int(cx - 8), int(cx + 9)):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            for r, t in zip(radii, ts):
                if d <= r:
                    blend(c, x, y, col, t)
                    break


def rotp(p, o, a):
    ca, sa = math.cos(a), math.sin(a)
    dx, dy = p[0] - o[0], p[1] - o[1]
    return (o[0] + dx * ca - dy * sa, o[1] + dx * sa + dy * ca)


# ------------------------------------------------------------------ palettes
HIDE = ramp8("#94603c")
FUR = ramp8("#5c4238")
FURD = ramp8("#2c2024")
SNOUT = ramp8("#a8806e")
BRONZE = ramp8("#bf8a34")
BONE = ramp8("#ddd2b0")
CLOTH = ramp8("#a8202e")
HOOF = ramp8("#463a4c")
WOOD = ramp8("#76502e")
IRON = ramp8("#6a7280")
NOSTRIL = ramp8("#2a1218")
EYE = [(60, 4, 8, 255), (140, 12, 14, 255), (230, 40, 24, 255), (255, 120, 40, 255), (255, 236, 190, 255)]
GLOWC = (255, 70, 36)
RUNE = (255, 150, 50)
VEIN = (74, 52, 88, 255)

FRAMES = [
    dict(bob=0, sh=0, hx=0, hy=0, up=0, ax=0, tilt=0.0, lf=0, rl=0, jaw=0),
    dict(bob=-1, sh=-3, hx=1, hy=2, up=-1, ax=-2, tilt=-0.03, lf=-2, rl=0, jaw=1),
    dict(bob=-1, sh=-2, hx=2, hy=-3, up=4, ax=-4, tilt=0.08, lf=1, rl=0, jaw=3),
    dict(bob=1, sh=1, hx=-3, hy=1, up=-3, ax=-3, tilt=-0.08, lf=3, rl=10, jaw=2),
]


def boss_minotaur(frame, w=190, h=216):
    c = Canvas(w, h)
    P = FRAMES[frame % 4]
    off = P["bob"] + P["sh"]

    def T(x, y):                                  # torso points follow the breath and the shoulder heave, the waist stays put
        k = max(0.0, min(1.0, (136 - y) / 80.0))
        return (x, y + off * k)

    def TT(pts):
        return [T(x, y) for (x, y) in pts]

    # ---------------------------------------------------------------- back leg (right), lifts on frame 3
    rl = P["rl"]
    hip, knee, hock, fet = (120, 140), (131, 166 - rl * 0.55), (123, 186 - rl * 0.9), (131 - rl * 0.2, 203 - rl)
    fy = fet[1]
    idx = paint(c, c_cap(hip, knee, 19, 12.5), FURD)
    strokes(c, idx, FURD, Rng(11), 60, 7, lambda x, y: 1.4 + (x - 125) * 0.01, dark=-2, light=2)
    idx = paint(c, c_cap(knee, hock, 12.5, 7.5), FURD)
    strokes(c, idx, FURD, Rng(12), 22, 6, lambda x, y: 1.5, dark=-2, light=2)
    idx = paint(c, c_cap(hock, fet, 7, 5.5), HOOF, bias=0.05)
    fx = fet[0]
    for sx, ww in ((-1, 7), (1, 7)):
        pts = [(fx + sx * 1, fy - 2), (fx + sx * ww, fy - 1), (fx + sx * (ww + 2), fy + 9), (fx + sx * 1.5, fy + 9)]
        paint(c, c_poly(pts), HOOF, bias=0.05 if sx < 0 else -0.05)
    # ---------------------------------------------------------------- front leg (left)
    hip, knee, hock, fet = (76, 140), (59, 167), (70, 187), (61, 204)
    fx, fy = fet
    idx = paint(c, c_cap(hip, knee, 21, 13.5), FUR)
    strokes(c, idx, FUR, Rng(21), 90, 8, lambda x, y: 1.5 - (x - 70) * 0.012, dark=-2, light=2)
    kn = c_poly([(knee[0] - 10, knee[1] - 2), (knee[0] + 4, knee[1] - 4), (knee[0] + 10, knee[1] + 8), (knee[0] - 2, knee[1] + 16), (knee[0] - 14, knee[1] + 6)])
    idx = paint(c, kn, FUR, shadow=False)
    strokes(c, idx, FUR, Rng(22), 14, 5, lambda x, y: 2.2, dark=-2, light=2)
    idx = paint(c, c_cap(knee, hock, 13, 8), FUR)
    strokes(c, idx, FUR, Rng(23), 26, 6, lambda x, y: 1.4, dark=-2, light=2)
    idx = paint(c, c_cap(hock, fet, 7.5, 6), HOOF, bias=0.1)
    for sx, ww in ((-1, 8), (1, 8)):
        pts = [(fx + sx * 1, fy - 2), (fx + sx * ww, fy - 1), (fx + sx * (ww + 2), fy + 10), (fx + sx * 1.5, fy + 10)]
        paint(c, c_poly(pts), HOOF, bias=0.1 if sx < 0 else -0.04)
    # ---------------------------------------------------------------- axe (behind the arm)
    fist = (160, 108 + P["ax"])
    A = P["tilt"]
    top, butt = rotp((fist[0], fist[1] - 92), fist, A), rotp((fist[0] + 1, fist[1] + 70), fist, A)
    idx = paint(c, c_cap(butt, top, 2.7, 2.7), WOOD, R=3)
    for k in range(9):                                              # wrapped grip bands
        t = 0.45 + k * 0.045
        px, py = butt[0] + (top[0] - butt[0]) * t, butt[1] + (top[1] - butt[1]) * t
        for dx in (-2, -1, 0, 1, 2):
            if (int(px + dx), int(py)) in idx:
                c.set(int(px + dx), int(py), WOOD[2 + (k % 2)])
    pk = [rotp(p, fist, A) for p in [(fist[0] - 3, fist[1] + 68), (fist[0] + 3, fist[1] + 68), (fist[0], fist[1] + 82)]]
    paint(c, c_poly(pk), IRON)
    # ---------------------------------------------------------------- torso
    tp = TT(spline([(34, 66), (46, 50), (72, 42), (100, 38), (128, 44), (152, 54), (160, 72), (148, 94), (140, 116), (130, 138),
                    (112, 146), (82, 146), (62, 138), (54, 116), (44, 92)], 6))
    tidx = paint(c, c_poly(tp), HIDE, R=26, relief=1.0)
    strokes(c, tidx, HIDE, Rng(41), 120, 7, lambda x, y: 1.57 - (x - 96) * 0.012, dark=-1, light=1, jit=0.3)      # muscle fibres
    pl = c_poly(spline(TT([(60, 66), (80, 60), (98, 70), (96, 92), (78, 100), (60, 90)]), 5))
    pr = c_poly(spline(TT([(100, 70), (122, 60), (142, 68), (140, 90), (120, 100), (100, 92)]), 5))
    idl = paint(c, pl, HIDE, R=11, relief=1.2)
    idr = paint(c, pr, HIDE, R=11, relief=1.2)
    strokes(c, idl, HIDE, Rng(42), 26, 6, lambda x, y: 0.5 + (y - 78) * 0.02, dark=-1, light=1)
    strokes(c, idr, HIDE, Rng(43), 26, 6, lambda x, y: 0.4 + (y - 78) * 0.02, dark=-1, light=1)
    for r in range(3):
        for cx0 in (84, 108):
            x, y = T(cx0 + (r - 1) * (-1 if cx0 < 96 else 1), 106 + r * 11)
            paint(c, c_ell(x, y, 9.5 - r * 0.6, 5.3), HIDE, R=4.5, relief=1.1)
    for (x0, y0, x1, y1) in ((70, 94, 62, 124), (74, 96, 68, 124), (120, 94, 128, 122), (116, 96, 122, 122)):    # side ribs
        line_in(c, tidx, HIDE, T(x0, y0), T(x1, y1), -3)
    for (x0, y0, x1, y1) in ((78, 74, 92, 88), (82, 72, 94, 82), (124, 80, 112, 94)):                           # old scars
        line_in(c, tidx, HIDE, T(x0, y0), T(x1, y1), 2)
    for (x0, y0, x1, y1) in ((50, 76, 58, 96), (140, 80, 134, 100)):                                            # veins
        a, b = T(x0, y0), T(x1, y1)
        for k in range(14):
            t = k / 14.0
            px, py = int(a[0] + (b[0] - a[0]) * t + math.sin(t * 7) * 1.5), int(a[1] + (b[1] - a[1]) * t)
            if (px, py) in tidx:
                c.set(px, py, VEIN)
    hump = c_poly(spline(TT([(52, 56), (70, 40), (96, 28), (124, 38), (142, 54), (128, 64), (96, 54), (72, 64)]), 5))
    idx = paint(c, hump, FUR, R=14)
    strokes(c, idx, FUR, Rng(44), 80, 8, lambda x, y: 1.57 + (x - 96) * 0.02, dark=-2, light=2)
    idx = paint(c, c_ell(40, 70 + off * 0.6, 20, 17, 0.3), FUR, R=14)
    strokes(c, idx, FUR, Rng(45), 90, 7, lambda x, y: 1.6 - (x - 40) * 0.03, dark=-2, light=2)
    mo = off * 0.6
    mp = [(22, 66 + mo), (40, 52 + mo)] + fringe((22, 70 + mo), (58, 90 + mo), (0.2, 1), 12, 6, 51)
    idx = paint(c, c_poly(mp + [(46, 60 + mo)]), FUR, R=6, shadow=False)
    strokes(c, idx, FUR, Rng(46), 20, 6, lambda x, y: 1.9, dark=-2, light=2)

    # ---------------------------------------------------------------- belt and loin guard
    cl = [(66, 136), (126, 136), (129, 160), (125, 176)] + list(reversed(fringe((68, 174), (125, 178), (0.05, 1), 11, 7, 61))) + [(64, 160)]
    idx = paint(c, c_poly(cl), CLOTH, R=13)
    strokes(c, idx, CLOTH, Rng(62), 50, 14, lambda x, y: 1.57 + (x - 96) * 0.01, dark=-2, light=1, jit=0.1)
    for x0 in (80, 98, 112):
        line_in(c, idx, CLOTH, (x0, 142), (x0 + 1, 170), -2)
    line_in(c, idx, CLOTH, (74, 150), (88, 172), 2)
    idx = paint(c, c_poly([(58, 127), (132, 127), (134, 142), (56, 142)]), BRONZE, R=8)
    rg = Rng(63)
    for _ in range(26):
        x, y = rg.i(60, 130), rg.i(129, 140)
        if (x, y) in idx:
            c.set(x, y, BRONZE[max(0, idx[(x, y)] - 2)])
    for x in range(62, 130, 9):                                    # rivets: a light pixel with a dark one under it
        if x not in range(86, 106):
            for yy in (131, 138):
                c.set(x, yy, BRONZE[7])
                c.set(x + 1, yy + 1, BRONZE[0])
    paint(c, c_ell(96, 135, 9, 9), BRONZE, R=7, relief=1.3)
    paint(c, c_ell(96, 135, 4.2, 4.2), CLOTH, R=3.5, relief=1.3, shadow=False)
    c.set(95, 134, (255, 150, 140, 255))

    # ---------------------------------------------------------------- left arm (hangs, clenched)
    lf = P["lf"]
    sh_, el = (42, 72 + mo), (22, 104 + lf * 0.3)
    idx = paint(c, c_cap(sh_, el, 16, 13), HIDE, R=13)
    strokes(c, idx, HIDE, Rng(71), 60, 8, lambda x, y: 1.9 - (x - 30) * 0.01, dark=-1, light=1)
    paint(c, c_ell(34, 88 + off * 0.3, 11, 8.5, 1.0), HIDE, R=7, relief=1.2)
    idx = paint(c, c_cap(el, (28, 130 + lf), 13, 10.5), HIDE, R=11)
    strokes(c, idx, HIDE, Rng(72), 40, 8, lambda x, y: 1.6, dark=-1, light=1)
    for k in range(7):                                             # a vein down the forearm
        q = (int(24 + k * 0.6 + math.sin(k) * 1.2), int(108 + k * 3.4 + lf * 0.3))
        if q in idx:
            c.set(q[0], q[1], VEIN)
    idx = paint(c, c_poly([(14, 118 + lf * 0.6), (40, 114 + lf * 0.6), (42, 130 + lf), (16, 136 + lf)]), BRONZE, R=7)
    for k in range(3):
        x, y = 19 + k * 9, 123 + k + int(lf * 0.8)
        c.set(x, y, BRONZE[7])
        c.set(x + 1, y + 1, BRONZE[0])
    rg = Rng(73)
    for _ in range(14):
        x, y = rg.i(16, 40), rg.i(116, 134)
        if (x, y) in idx:
            c.set(x, y, BRONZE[max(0, idx[(x, y)] - 2)])
    for (sx_, sy_) in ((14, 118), (24, 114), (36, 112)):            # spikes on the bracer
        paint(c, c_poly([(sx_ - 3, sy_ + 6 + lf * 0.6), (sx_, sy_ - 3 + lf * 0.6), (sx_ + 3, sy_ + 6 + lf * 0.6)]), BRONZE, R=3, shadow=False)
    idx = paint(c, c_ell(30, 148 + lf, 12, 11), HIDE, R=10, relief=1.2)
    for k in range(3):
        line_in(c, idx, HIDE, (22 + k * 6, 143 + lf), (23 + k * 6, 156 + lf), -3)
    paint(c, c_poly([(18, 150 + lf), (24, 147 + lf), (26, 152 + lf), (21, 156 + lf)]), HIDE, R=3, shadow=False)

    # ---------------------------------------------------------------- right arm holds the axe, with a bronze pauldron
    el2 = (158 + (P["ax"] * -0.6), 122 + P["ax"] * 0.45)
    sh2 = (134, 68 + mo)
    idx = paint(c, c_cap(sh2, el2, 16, 13), HIDE, R=13)
    strokes(c, idx, HIDE, Rng(81), 60, 8, lambda x, y: 0.9, dark=-1, light=1)
    paint(c, c_ell(150, 90 + P["ax"] * 0.2, 11, 8.5, 0.8), HIDE, R=7, relief=1.2)
    idx = paint(c, c_cap(el2, (fist[0] - 2, fist[1] + 12), 12.5, 10.5), HIDE, R=11)
    strokes(c, idx, HIDE, Rng(82), 36, 8, lambda x, y: -1.2, dark=-1, light=1)
    mid = ((el2[0] + fist[0]) / 2, (el2[1] + fist[1]) / 2 + 4)
    paint(c, c_poly([(mid[0] - 14, mid[1] + 6), (mid[0] - 10, mid[1] - 7), (mid[0] + 12, mid[1] - 4), (mid[0] + 12, mid[1] + 9)]), BRONZE, R=7)
    for k in range(3):
        c.set(mid[0] - 8 + k * 7, mid[1] + k % 2 - 1, BRONZE[7])
        c.set(mid[0] - 7 + k * 7, mid[1] + k % 2, BRONZE[0])
    idx = paint(c, c_ell(fist[0], fist[1], 12, 10.5), HIDE, R=10, relief=1.2)
    for k in range(3):
        line_in(c, idx, HIDE, (fist[0] - 8 + k * 5, fist[1] - 5), (fist[0] - 8 + k * 5, fist[1] + 7), -3)
    paint(c, c_poly([(fist[0] - 14, fist[1] + 2), (fist[0] - 8, fist[1] - 2), (fist[0] - 6, fist[1] + 6), (fist[0] - 12, fist[1] + 8)]), HIDE, R=3, shadow=False)
    pa = c_poly(spline(TT([(124, 52), (146, 46), (164, 58), (164, 76), (150, 84), (130, 74)]), 5))
    pidx = paint(c, pa, BRONZE, R=12, relief=1.2)
    for k in range(5):
        line_in(c, pidx, BRONZE, (134 + k * 6, 54 + mo + k), (131 + k * 6, 76 + mo), -2)
    for (sx_, sy_, dx_, dy_) in ((136, 50, -2, -15), (150, 47, 3, -16), (162, 58, 12, -9)):
        sy_ += mo
        paint(c, c_poly([(sx_ - 4, sy_ + 4), (sx_ + dx_, sy_ + dy_), (sx_ + 5, sy_ + 3)]), BRONZE, R=3, shadow=False)
    for (x, y) in ((133, 64), (146, 60), (158, 66), (152, 76)):
        y = int(y + mo)
        c.set(x, y, BRONZE[7])
        c.set(x + 1, y + 1, BRONZE[0])
    rg = Rng(83)
    for _ in range(26):
        x, y = rg.i(126, 164), int(rg.i(48, 82) + mo)
        if (x, y) in pidx:
            c.set(x, y, BRONZE[max(0, pidx[(x, y)] - 2)])

    # ---------------------------------------------------------------- the head
    hx, hy = 86 + P["hx"], int(64 + P["hy"] + off * 0.5)
    up = P["up"]
    hl = ((hx - 18, hy - 8), (hx - 44, hy - 12), (hx - 74, hy - 20 - up), (hx - 70, hy - 54 - up * 1.5))
    hr = ((hx + 18, hy - 8), (hx + 42, hy - 14), (hx + 58, hy - 16 - up), (hx + 60, hy - 36 - up))
    for (pts, r0, r1, seed, broken) in ((hl, 9, 1.0, 91, False), (hr, 8.5, 3.6, 92, True)):
        idx = paint(c, c_bez(pts[0], pts[1], pts[2], pts[3], r0, r1), BONE, R=8, relief=1.3)
        for t in (0.2, 0.32, 0.44, 0.56, 0.68, 0.8):                # growth rings
            if broken and t > 0.74:
                continue
            x, y = bez(*pts, t)
            x2, y2 = bez(*pts, min(1, t + 0.02))
            ang = math.atan2(y2 - y, x2 - x) + 1.57
            rr = (r0 + (r1 - r0) * (t ** 0.8)) * 1.05
            line_in(c, idx, BONE, (x - math.cos(ang) * rr, y - math.sin(ang) * rr), (x + math.cos(ang) * rr, y + math.sin(ang) * rr), -3)
            line_in(c, idx, BONE, (x - math.cos(ang) * rr + 1, y - math.sin(ang) * rr + 1), (x + math.cos(ang) * rr + 1, y + math.sin(ang) * rr + 1), 1)
        rg = Rng(seed)
        for _ in range(16):                                         # cracks and staining along the grain
            t = rg.f() * 0.9
            x, y = bez(*pts, t)
            x2, y2 = bez(*pts, min(1, t + 0.1))
            line_in(c, idx, BONE, (x + rg.i(-2, 2), y + rg.i(-2, 2)), (x2, y2), -2)
    ear_l = [(hx - 22, hy - 4), (hx - 46, hy - 8), (hx - 40, hy + 2), (hx - 33, hy + 3), (hx - 24, hy + 6)]
    ear_r = [(hx + 22, hy - 4), (hx + 40, hy - 14), (hx + 38, hy - 3), (hx + 30, hy + 4), (hx + 24, hy + 6)]
    for e, sgn in ((ear_l, 1), (ear_r, -1)):
        idx = paint(c, c_poly(e), FUR, R=5)
        strokes(c, idx, FUR, Rng(93), 6, 4, lambda x, y: 3.0 if x < hx else 0.2, dark=-2, light=1)
        q = c_poly([(e[0][0] + 3 * sgn, e[0][1] + 1), (e[1][0] + 5 * sgn, e[1][1] + 3), (e[3][0], e[3][1] - 1)])
        paint(c, q, CLOTH, R=3, shadow=False, bias=-0.1)
    sk = spline([(hx - 24, hy - 14), (hx - 10, hy - 22), (hx + 10, hy - 22), (hx + 24, hy - 14), (hx + 27, hy + 4), (hx + 22, hy + 18), (hx + 16, hy + 30),
                 (hx + 14 + up * 0.3, hy + 44 - up), (hx + 6, hy + 52 - up), (hx - 6, hy + 52 - up), (hx - 14 - up * 0.3, hy + 44 - up), (hx - 17, hy + 30),
                 (hx - 22, hy + 18), (hx - 27, hy + 4)], 5)
    sidx = paint(c, c_poly(sk), FUR, R=16, relief=1.1)
    strokes(c, sidx, FUR, Rng(94), 90, 6, lambda x, y: 1.57 + (x - hx) * 0.045, dark=-2, light=2, jit=0.25)
    fl = [(hx - 16, hy - 18), (hx - 10, hy - 30 - up * 0.3), (hx - 4, hy - 20), (hx + 2, hy - 34 - up * 0.3), (hx + 7, hy - 20), (hx + 15, hy - 31 - up * 0.3), (hx + 18, hy - 15)]
    idx = paint(c, c_poly(fl), FURD, R=6, shadow=False)
    strokes(c, idx, FURD, Rng(95), 10, 5, lambda x, y: -1.57, dark=-2, light=2)
    for sx in (-1, 1):                                              # heavy brow
        paint(c, c_poly([(hx + sx * 3, hy - 9), (hx + sx * 24, hy - 14), (hx + sx * 25, hy - 6), (hx + sx * 14, hy - 2), (hx + sx * 3, hy - 3)]), FURD, R=4, relief=1.2)
    for sx in (-1, 1):                                              # eyes: a slit core and a three-step glow
        ex, ey = hx + sx * 12, hy + 1
        for dx, dy, i in ((-2, 0, 1), (-1, 0, 2), (0, 0, 3), (1, 0, 2), (2, 0, 1), (-1, 1, 1), (0, 1, 2), (1, 1, 1), (-1, -1, 0), (0, -1, 1), (1, -1, 0)):
            c.set(ex + dx, ey + dy, EYE[i])
        glow(c, ex + 0.5, ey + 0.5, GLOWC)
        c.set(ex - 2, ey, EYE[2]); c.set(ex - 1, ey, EYE[3]); c.set(ex, ey, EYE[4]); c.set(ex + 1, ey, EYE[3]); c.set(ex + 2, ey, EYE[2])
    jaw = P["jaw"]
    sn = spline([(hx - 13, hy + 22), (hx - 14, hy + 38), (hx - 9, hy + 50 - up), (hx + 9, hy + 50 - up), (hx + 14, hy + 38), (hx + 13, hy + 22), (hx, hy + 17)], 5)
    idx = paint(c, c_poly(sn), SNOUT, R=9, relief=1.1)
    strokes(c, idx, SNOUT, Rng(96), 14, 4, lambda x, y: 1.57, dark=-2, light=1)
    for sx in (-1, 1):
        paint(c, c_ell(hx + sx * 6, hy + 43 - up, 2.3, 3.0, sx * 0.4), NOSTRIL, R=2, shadow=False, bias=-0.2)
    paint(c, c_poly([(hx - 10, hy + 51 - up), (hx + 10, hy + 51 - up), (hx + 8, hy + 56 - up + jaw), (hx - 8, hy + 56 - up + jaw)]), FURD, R=3, shadow=False)
    for x in (-6, -3, 3, 6):
        c.set(hx + x, hy + 52 - up + jaw // 2, (236, 226, 196, 255))
        c.set(hx + x, hy + 53 - up + jaw // 2, (176, 160, 140, 255))
    c.line(int(hx - 9), int(hy + 50 - up), int(hx + 9), int(hy + 50 - up), (40, 20, 28, 255))
    ry = hy + 55 - up + jaw * 0.6
    rr = c_ell(hx, ry, 6.5, 6.5) - c_ell(hx, ry, 3.6, 3.6)
    rr = {p for p in rr if p[1] >= hy + 49 - up}
    paint(c, rr, BRONZE, R=2.5, relief=1.2, shadow=False)
    line_in(c, sidx, FUR, (hx - 20, hy - 6), (hx - 12, hy + 16), -3)                   # scars across the face
    line_in(c, sidx, FUR, (hx - 18, hy - 6), (hx - 11, hy + 14), 2)
    if frame % 4 in (2, 3):                                         # smoking breath on the raised frames
        rg = Rng(99 + frame)
        for k in range(10):
            sx = -1 if k % 2 else 1
            bx = hx + sx * (8 + k * 2.2) + rg.i(-1, 1)
            by = hy + 52 - up + k * 1.7 + rg.i(0, 1)
            col = (214, 205, 200, 255) if k < 5 else (150, 142, 150, 255)
            for dx, dy in ((0, 0), (1, 0), (0, 1)):
                c.set(bx + dx, by + dy, col)
    rg = Rng(101 + frame)                                           # chest heat: ember glints under the hide
    for _ in range(5):
        x, y = rg.i(72, 120), rg.i(100, 124)
        blend(c, x, y, (255, 120, 50), 0.32)

    O = (top[0], top[1] + 19)                                       # blade centre on the haft
    blades = []
    for side, reach, tipu, tipd in ((-1, 27, -27, 23), (1, 18, -23, 19)):
        outer, inner = [], []
        for k in range(15):
            t = k / 14.0
            yy = tipu + (tipd - tipu) * t
            sx = math.sin(math.pi * t) ** 0.85
            outer.append((side * (4 + reach * sx), yy + (1 - abs(t - 0.5) * 2) * (-3 if side < 0 else 2)))
        for k in range(14, -1, -1):
            t = k / 14.0
            yy = tipu + (tipd - tipu) * t
            inner.append((side * (4 + 6 * math.sin(math.pi * t) ** 1.2), yy))
        pts = [rotp((O[0] + x, O[1] + y), O, A) for (x, y) in outer + inner]
        cells = c_poly(pts)
        if side > 0:                                                # the right blade is notched and chipped
            for (nx, ny, nr) in ((11, -6, 3.0), (14, 8, 2.4)):
                q = rotp((O[0] + nx, O[1] + ny), O, A)
                cells -= c_ell(q[0], q[1], nr, nr)
        idx = paint(c, cells, BRONZE, R=9, shadow=False)
        blades.append((side, idx, [rotp((O[0] + x, O[1] + y), O, A) for (x, y) in outer]))
    for side, idx, outer in blades:                                 # bright cutting edge and scratches
        for i in range(len(outer) - 1):
            line_in(c, idx, BRONZE, outer[i], outer[i + 1], 3)
        rg = Rng(31 + side)
        for _ in range(7):
            k = rg.i(2, len(outer) - 3)
            x0, y0 = outer[k]
            x1 = x0 - side * rg.i(3, 8)
            line_in(c, idx, BRONZE, (x0 - side * 3, y0 + 1), (x1, y0 + rg.i(0, 3)), -2)
    idx = paint(c, c_ell(O[0], O[1], 6, 12, A), IRON, R=5, shadow=False)
    for dy in (-8, 8):
        q = rotp((O[0], O[1] + dy), O, A)
        c.set(q[0], q[1], IRON[7])
    tipp = [rotp(p, O, A) for p in [(O[0] - 2.5, O[1] - 12), (O[0] + 2.5, O[1] - 12), (O[0], O[1] - 32)]]
    paint(c, c_poly(tipp), BRONZE, R=3, shadow=False)
    for side in (-1, 1):                                            # glowing runes burned into the blades
        rc = rotp((O[0] + side * (12 if side < 0 else 10), O[1] + (-2 if side < 0 else -1)), O, A)
        glow(c, rc[0], rc[1], RUNE, radii=(2.2, 4.0, 5.8), ts=(0.0, 0.22, 0.10))
        for dx, dy in ((0, -3), (0, -2), (0, -1), (0, 0), (0, 1), (0, 2), (-1, -2), (1, 0), (-1, 2), (1, 2)):
            q = (int(rc[0]) + dx, int(rc[1]) + dy)
            if c.get(q[0], q[1])[3]:
                c.set(q[0], q[1], (255, 196, 90, 255) if dy in (-1, 0) else (240, 110, 30, 255))

    # ---------------------------------------------------------------- finishing: cool second light, then a selective outline
    src = list(c.px)
    for y in range(h):
        for x in range(w):
            p = src[y * w + x]
            if p[3] == 0:
                continue
            rr_ = src[y * w + x + 1][3] == 0 if x + 1 < w else True
            dd_ = src[(y + 1) * w + x][3] == 0 if y + 1 < h else True
            dg_ = (src[(y + 1) * w + x + 1][3] == 0 if (x + 1 < w and y + 1 < h) else True)
            if rr_ or dd_:
                c.px[y * w + x] = tuple(int(p[i] + ((96, 150, 230)[i] - p[i]) * 0.38) for i in range(3)) + (255,)
            elif dg_:
                c.px[y * w + x] = tuple(int(p[i] + ((96, 150, 230)[i] - p[i]) * 0.18) for i in range(3)) + (255,)
    src = list(c.px)                                                # no stray pixels
    for y in range(h):
        for x in range(w):
            if src[y * w + x][3] and not any(0 <= x + dx < w and 0 <= y + dy < h and src[(y + dy) * w + x + dx][3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c.px[y * w + x] = (0, 0, 0, 0)
    art.outline_sel(c, 0.30)
    art.quantize(c, 100)                                            # a tight palette: 8-tone ramps survive, the blended glow and rim steps merge
    return c
