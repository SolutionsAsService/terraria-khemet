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
HIDE = ramp8("#9a643c")
FUR = ramp8("#6a4a3e")
FURD = ramp8("#32242a")
FURL = ramp8("#b08a6c")
FACE = ramp8("#8c664e")
SNOUT = ramp8("#a47a68")
NOSE = ramp8("#8a4c54")
BRONZE = ramp8("#c8923a")
BONE = ramp8("#e6dcb8")
CLOTH = ramp8("#b0242e")
LEATH = ramp8("#5c3424")
HOOF = ramp8("#4c3e56")
WOOD = ramp8("#7c5430")
IRON = ramp8("#5c6478")
STEEL = ramp8("#8c9cb8")
NOSTRIL = ramp8("#2a1218")
EYE = [(60, 4, 8, 255), (140, 12, 14, 255), (236, 50, 24, 255), (255, 150, 50, 255), (255, 244, 200, 255)]
GLOWC = (255, 70, 36)
RUNE = (255, 150, 50)
VEIN = (84, 56, 100, 255)
STEAM = [(232, 232, 240, 255), (186, 190, 208, 255), (140, 144, 170, 255)]

FR = [
    dict(bob=0, hd=(0, 0), hr=-0.10, jaw=1, fist=(136, 104), tilt=0.10, lh=(31, 130), lopen=0.0, lift=0, sway=0, steam=1, rl=0),
    dict(bob=4, hd=(-1, 5), hr=-0.02, jaw=0, fist=(140, 120), tilt=0.24, lh=(40, 116), lopen=0.5, lift=0, sway=-3, steam=2, rl=0),
    dict(bob=-5, hd=(-5, -2), hr=-0.20, jaw=7, fist=(128, 94), tilt=-0.10, lh=(28, 98), lopen=1.0, lift=14, sway=3, steam=3, rl=0),
    dict(bob=5, hd=(-1, 9), hr=-0.28, jaw=3, fist=(128, 118), tilt=-0.32, lh=(26, 146), lopen=0.8, lift=0, sway=-4, steam=2, rl=0),
]


def _ik(a, b, l1, l2, bend):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(1.0, min(math.hypot(dx, dy), l1 + l2 - 0.6))
    base = math.atan2(dy, dx)
    cosv = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    ang = math.acos(max(-1.0, min(1.0, cosv)))
    th = base + bend * ang
    return (a[0] + math.cos(th) * l1, a[1] + math.sin(th) * l1)


def _fingers_open(c, cx, cy, ang, spread, rmp, curl):
    """Open clawed hand: palm and four capsule fingers with two joints and bone claws. ang = direction of the fingers."""
    pal = c_ell(cx, cy, 9.5, 8.5, ang)
    idp = paint(c, pal, rmp, R=8, relief=1.2)
    for k in range(4):
        a = ang + (k - 1.5) * spread
        bx, by = cx + math.cos(ang + (k - 1.5) * 0.34) * 7.5, cy + math.sin(ang + (k - 1.5) * 0.34) * 7.5
        m1 = (bx + math.cos(a) * 7, by + math.sin(a) * 7)
        a2 = a + curl * 0.6
        m2 = (m1[0] + math.cos(a2) * 6, m1[1] + math.sin(a2) * 6)
        a3 = a2 + curl * 0.7
        tp = (m2[0] + math.cos(a3) * 5.5, m2[1] + math.sin(a3) * 5.5)
        paint(c, c_cap((bx, by), m1, 3.0, 2.7), rmp, R=2.6, relief=1.1)
        paint(c, c_cap(m1, m2, 2.7, 2.4), rmp, R=2.4, relief=1.1, shadow=False)
        paint(c, c_poly([(m2[0] - math.sin(a3) * 2.2, m2[1] + math.cos(a3) * 2.2), (tp[0], tp[1]), (m2[0] + math.sin(a3) * 2.2, m2[1] - math.cos(a3) * 2.2)]), BONE, R=2, shadow=False)
    th = (cx + math.cos(ang - 2.1) * 8, cy + math.sin(ang - 2.1) * 8)
    paint(c, c_cap(th, (th[0] + math.cos(ang - 1.1) * 8, th[1] + math.sin(ang - 1.1) * 8), 3.2, 2.6), rmp, R=2.8, relief=1.1)


def _fist_grip(c, cx, cy, A, rmp):
    """Fingers wrapped around a haft that runs along the rotated vertical: four stacked knuckled fingers and a thumb."""
    for k in range(4):
        o = rotp((cx - 1, cy - 8 + k * 5.4), (cx, cy), A)
        ids = paint(c, c_ell(o[0], o[1], 8.6, 3.2, A), rmp, R=3.2, relief=1.3, shadow=(k > 0))
        kn = rotp((cx - 6, cy - 8 + k * 5.4), (cx, cy), A)
        c.set(kn[0], kn[1], rmp[7])
        kk = rotp((cx + 6, cy - 7 + k * 5.4), (cx, cy), A)
        c.set(kk[0], kk[1], rmp[1])
    t0, t1 = rotp((cx + 6, cy + 6), (cx, cy), A), rotp((cx + 1, cy - 8), (cx, cy), A)
    paint(c, c_cap(t0, t1, 3.2, 2.7), rmp, R=3, relief=1.2)
    nl = rotp((cx - 8, cy + 11), (cx, cy), A)
    paint(c, c_poly([(nl[0] - 2, nl[1] - 1), (nl[0] + 1, nl[1] + 3), (nl[0] + 3, nl[1] - 1)]), BONE, R=2, shadow=False)


def boss_minotaur(frame, w=190, h=216):
    c = Canvas(w, h)
    P = FR[frame % 4]
    B = P["bob"]
    lift = P["lift"]

    def T(x, y):                                  # the torso sinks and rises with the stance; the waist moves a little, the shoulders more
        k = max(0.0, min(1.0, (150 - y) / 90.0))
        return (x, y + B * (0.35 + 0.65 * k))

    def TT(pts):
        return [T(x, y) for (x, y) in pts]

    # ---------------------------------------------------------------- back spikes along the hump (behind everything)
    for k, (sx_, sy_, tx, ty) in enumerate(((58, 46, 50, 20), (74, 40, 70, 12), (92, 38, 94, 8), (112, 40, 120, 14), (130, 46, 142, 28))):
        p0, p1, p2 = T(sx_ - 7, sy_ + 6), T(tx, ty), T(sx_ + 8, sy_ + 6)
        ids = paint(c, c_poly([p0, p1, p2]), IRON, R=4, shadow=False)
        line_in(c, ids, IRON, T(sx_, sy_ + 4), T(tx, ty + 3), 3)

    # ---------------------------------------------------------------- legs: weight on the front leg, the back leg trails out
    hipL, hipR = (74, 142 + B), (122, 142 + B)
    # back leg (viewer right)
    knee = (142, 166 + B * 0.5)
    hock = (130, 188)
    fet = (146, 204)
    idx = paint(c, c_cap(hipR, knee, 19, 12.5), FURD)
    strokes(c, idx, FURD, Rng(11), 50, 7, lambda x, y: 1.3 + (x - 130) * 0.01, dark=-2, light=2)
    idx = paint(c, c_cap(knee, hock, 12.5, 7.5), FURD)
    strokes(c, idx, FURD, Rng(12), 18, 6, lambda x, y: 2.0, dark=-2, light=2)
    paint(c, c_cap(hock, fet, 7, 5.5), HOOF, bias=0.05)
    fx, fy = fet
    for sx, ww in ((-1, 7), (1, 8)):
        paint(c, c_poly([(fx + sx * 1, fy - 2), (fx + sx * ww, fy - 1), (fx + sx * (ww + 3), fy + 4), (fx + sx * (ww + 1), fy + 5), (fx + sx * 1.5, fy + 5)]), HOOF, bias=0.05 if sx < 0 else -0.05)
    # front leg (viewer left): knee bent forward, planted; on frame 2 the hoof is lifted for the stomp
    knee = (50, 168 + B * 0.5 - lift * 0.35)
    hock = (66, 188 - lift * 0.8)
    fet = (54, 204 - lift)
    fx, fy = fet
    idx = paint(c, c_cap(hipL, knee, 21, 13.5), FUR)
    strokes(c, idx, FUR, Rng(21), 80, 8, lambda x, y: 1.9 - (x - 60) * 0.012, dark=-2, light=2)
    kn = c_poly([(knee[0] - 12, knee[1] - 4), (knee[0] + 3, knee[1] - 6), (knee[0] + 11, knee[1] + 6), (knee[0] - 1, knee[1] + 17), (knee[0] - 15, knee[1] + 6)])
    idx = paint(c, kn, FUR, shadow=False)
    strokes(c, idx, FUR, Rng(22), 12, 5, lambda x, y: 2.2, dark=-2, light=2)
    paint(c, c_poly([(knee[0] - 15, knee[1] + 2), (knee[0] - 24, knee[1] - 2), (knee[0] - 14, knee[1] + 10)]), BONE, R=3, shadow=False)   # knee spur
    idx = paint(c, c_cap(knee, hock, 13, 8), FUR)
    strokes(c, idx, FUR, Rng(23), 22, 6, lambda x, y: 1.0, dark=-2, light=2)
    paint(c, c_cap(hock, fet, 7.5, 6), HOOF, bias=0.1)
    for sx, ww in ((-1, 8), (1, 8)):
        paint(c, c_poly([(fx + sx * 1, fy - 2), (fx + sx * ww, fy - 1), (fx + sx * (ww + 3), fy + 5), (fx + sx * (ww + 1), fy + 6), (fx + sx * 1.5, fy + 6)]), HOOF, bias=0.1 if sx < 0 else -0.04)
    if frame % 4 == 3:                                            # the slam kicks up rock chips
        for (dx, dy, sz) in ((-14, 4, 3), (-22, 0, 2), (-8, 7, 2), (14, 3, 2), (20, -4, 2), (-18, -8, 2)):
            for yy in range(sz):
                for xx in range(sz):
                    c.set(fx + dx + xx, fy + dy + yy, (150, 124, 112, 255) if xx + yy < 2 else (96, 80, 84, 255))

    # ---------------------------------------------------------------- torso, shoulders turned: the right shoulder rides high
    tp = TT(spline([(28, 80), (38, 64), (62, 56), (88, 50), (112, 44), (138, 42), (156, 52), (160, 74), (148, 96), (138, 118), (128, 138),
                    (110, 150), (80, 150), (62, 142), (54, 118), (38, 100)], 6))
    tidx = paint(c, c_poly(tp), HIDE, R=26, relief=1.0)
    strokes(c, tidx, HIDE, Rng(41), 90, 7, lambda x, y: 1.57 - (x - 96) * 0.012, dark=-1, light=1, jit=0.3)
    pl = c_poly(spline(TT([(58, 74), (78, 68), (98, 78), (96, 98), (76, 106), (58, 96)]), 5))
    pr = c_poly(spline(TT([(100, 66), (122, 56), (142, 64), (142, 86), (122, 94), (102, 86)]), 5))
    idl = paint(c, pl, HIDE, R=11, relief=1.25)
    idr = paint(c, pr, HIDE, R=11, relief=1.25)
    strokes(c, idl, HIDE, Rng(42), 20, 6, lambda x, y: 0.5 + (y - 86) * 0.02, dark=-1, light=1)
    strokes(c, idr, HIDE, Rng(43), 20, 6, lambda x, y: 0.4 + (y - 76) * 0.02, dark=-1, light=1)
    for r in range(3):
        for cx0 in (80, 104):
            x, y = T(cx0 + (r - 1) * (-1 if cx0 < 92 else 1) - 2, 110 + r * 11)
            paint(c, c_ell(x, y, 9.5 - r * 0.6, 5.3), HIDE, R=4.5, relief=1.15)
    for (x0, y0, x1, y1) in ((68, 98, 60, 128), (72, 100, 66, 128), (122, 98, 130, 126), (118, 100, 124, 126)):
        line_in(c, tidx, HIDE, T(x0, y0), T(x1, y1), -3)
    for (x0, y0, x1, y1) in ((76, 80, 92, 94), (80, 78, 94, 88), (126, 84, 114, 98)):
        line_in(c, tidx, HIDE, T(x0, y0), T(x1, y1), 2)
    for (x0, y0, x1, y1) in ((48, 80, 56, 100), (142, 84, 136, 104)):
        a, b = T(x0, y0), T(x1, y1)
        for k in range(14):
            t = k / 14.0
            px, py = int(a[0] + (b[0] - a[0]) * t + math.sin(t * 7) * 1.5), int(a[1] + (b[1] - a[1]) * t)
            if (px, py) in tidx:
                c.set(px, py, VEIN)
    hump = c_poly(spline(TT([(48, 62), (66, 42), (94, 30), (124, 38), (146, 54), (130, 66), (96, 56), (70, 68)]), 5))
    idx = paint(c, hump, FUR, R=14)
    strokes(c, idx, FUR, Rng(44), 70, 8, lambda x, y: 1.57 + (x - 96) * 0.02, dark=-2, light=2)
    idx = paint(c, c_ell(36, T(0, 74)[1], 19, 17, 0.3), FUR, R=14)
    strokes(c, idx, FUR, Rng(45), 70, 7, lambda x, y: 1.6 - (x - 40) * 0.03, dark=-2, light=2)
    mo = B * 0.65
    mp = [(18, 70 + mo), (38, 56 + mo)] + fringe((18, 74 + mo), (56, 96 + mo), (0.2, 1), 12, 6, 51)
    idx = paint(c, c_poly(mp + [(46, 64 + mo)]), FUR, R=6, shadow=False)
    strokes(c, idx, FUR, Rng(46), 16, 6, lambda x, y: 1.9, dark=-2, light=2)
    # bandolier: a leather strap from the right shoulder to the left hip, studded, with a ring where it crosses
    bp = [T(112, 54), T(130, 60), T(96, 136), T(82, 136)]
    bid = paint(c, c_poly(bp), LEATH, R=5, relief=1.2)
    for k in range(6):
        t = (k + 0.7) / 6.6
        sx_, sy_ = T(121 - 34 * t * 1.0 + 0, 58 + 78 * t)
        c.set(sx_ - 1, sy_, BRONZE[7])
        c.set(sx_, sy_ + 1, BRONZE[0])
    q = T(104, 96)
    paint(c, c_ell(q[0], q[1], 5.5, 5.5), BRONZE, R=4, relief=1.4)
    paint(c, c_ell(q[0], q[1], 2.4, 2.4), CLOTH, R=2, shadow=False)

    # ---------------------------------------------------------------- belt and tattered loin guard
    sw = P["sway"]
    bt = 142 + B * 0.35
    cl = [(66, bt), (126, bt), (130, bt + 22), (128 + sw * 0.5, bt + 38)] + list(reversed(fringe((66 + sw * 0.4, bt + 36), (127 + sw * 0.5, bt + 40), (0.05 + sw * 0.03, 1), 11, 7, 61))) + [(62, bt + 22)]
    idx = paint(c, c_poly(cl), CLOTH, R=13)
    strokes(c, idx, CLOTH, Rng(62), 26, 12, lambda x, y: 1.57 + (x - 96) * 0.01, dark=-1, light=1, jit=0.08)
    for x0 in (84, 110):
        line_in(c, idx, CLOTH, (x0, bt + 4), (x0 + 1 + sw * 0.3, bt + 30), -2)
    idx = paint(c, c_poly([(56, bt - 14), (134, bt - 14), (136, bt + 1), (54, bt + 1)]), BRONZE, R=8)
    rg = Rng(63)
    for _ in range(16):
        x, y = rg.i(60, 130), rg.i(int(bt - 12), int(bt))
        if (x, y) in idx:
            c.set(x, y, BRONZE[max(0, idx[(x, y)] - 2)])
    for x in range(60, 132, 9):
        if x not in range(82, 104):
            for yy in (int(bt - 10), int(bt - 3)):
                c.set(x, yy, BRONZE[7])
                c.set(x + 1, yy + 1, BRONZE[0])
    paint(c, c_ell(94, bt - 6, 9, 9), BRONZE, R=7, relief=1.3)
    paint(c, c_ell(94, bt - 6, 4.2, 4.2), CLOTH, R=3.5, relief=1.3, shadow=False)
    c.set(93, bt - 7, (255, 170, 150, 255))
    for k in range(7):                                            # a hanging chain that swings with the stride
        px = 118 + sw * 0.4 * (k / 6.0) ** 2 * 2 + math.sin(k * 0.6) * 0.4
        py = bt - 2 + k * 5
        paint(c, c_ell(px, py, 2.2, 3.0), IRON, R=2, shadow=False)
        c.set(px, py, IRON[0])

    # ---------------------------------------------------------------- left arm (viewer left): reaches forward with an open clawed hand
    lh = P["lh"]
    sh_ = (44, 78 + mo)
    el = _ik(sh_, lh, 36, 34, -1.0)
    idx = paint(c, c_cap(sh_, el, 16, 13), HIDE, R=13)
    strokes(c, idx, HIDE, Rng(71), 50, 8, lambda x, y: math.atan2(el[1] - sh_[1], el[0] - sh_[0]), dark=-1, light=1)
    paint(c, c_ell((sh_[0] + el[0]) / 2 + 2, (sh_[1] + el[1]) / 2 - 4, 10, 8, 0.8), HIDE, R=7, relief=1.3)
    wr = (lh[0] + (el[0] - lh[0]) * 0.12, lh[1] + (el[1] - lh[1]) * 0.12)
    idx = paint(c, c_cap(el, wr, 13, 9.5), HIDE, R=11)
    strokes(c, idx, HIDE, Rng(72), 30, 8, lambda x, y: math.atan2(wr[1] - el[1], wr[0] - el[0]), dark=-1, light=1)
    mid = ((el[0] + wr[0]) / 2, (el[1] + wr[1]) / 2)
    fa = math.atan2(wr[1] - el[1], wr[0] - el[0])
    br = [(mid[0] - math.sin(fa) * 13 - math.cos(fa) * 12, mid[1] + math.cos(fa) * 13 - math.sin(fa) * 12),
          (mid[0] + math.sin(fa) * 13 - math.cos(fa) * 12, mid[1] - math.cos(fa) * 13 - math.sin(fa) * 12),
          (mid[0] + math.sin(fa) * 11 + math.cos(fa) * 11, mid[1] - math.cos(fa) * 11 + math.sin(fa) * 11),
          (mid[0] - math.sin(fa) * 11 + math.cos(fa) * 11, mid[1] + math.cos(fa) * 11 + math.sin(fa) * 11)]
    bid = paint(c, c_poly(br), BRONZE, R=7)
    for s in (-1, 1):
        b0 = (mid[0] + s * math.sin(fa) * -8, mid[1] + s * math.cos(fa) * 8)
        paint(c, c_poly([(b0[0] - 3, b0[1] + 2), (b0[0] + math.sin(fa) * -s * 9 - 2, b0[1] + math.cos(fa) * s * 9 - 2), (b0[0] + 3, b0[1] - 2)]), BRONZE, R=3, shadow=False)
    for k in range(3):
        px = mid[0] - math.cos(fa) * 6 + math.cos(fa) * 6 * k - math.sin(fa) * 3
        py = mid[1] - math.sin(fa) * 6 + math.sin(fa) * 6 * k + math.cos(fa) * 3
        c.set(px, py, BRONZE[7])
        c.set(px + 1, py + 1, BRONZE[0])
    _fingers_open(c, lh[0], lh[1], fa + 0.1, 0.30 + 0.08 * P["lopen"], HIDE, 0.55)

    # ---------------------------------------------------------------- right arm: raised to the axe, with a spiked pauldron
    fist = P["fist"]
    A = P["tilt"]
    sh2 = T(130, 66)
    el2 = _ik(sh2, fist, 44, 38, 1.0)
    idx = paint(c, c_cap(sh2, el2, 17, 13), HIDE, R=13)
    strokes(c, idx, HIDE, Rng(81), 50, 8, lambda x, y: math.atan2(el2[1] - sh2[1], el2[0] - sh2[0]), dark=-1, light=1)
    paint(c, c_ell((sh2[0] + el2[0]) / 2, (sh2[1] + el2[1]) / 2 - 3, 11, 9, 0.5), HIDE, R=7, relief=1.3)
    wr2 = (fist[0] + (el2[0] - fist[0]) * 0.10, fist[1] + (el2[1] - fist[1]) * 0.10)
    idx = paint(c, c_cap(el2, wr2, 13, 10), HIDE, R=11)
    strokes(c, idx, HIDE, Rng(82), 30, 8, lambda x, y: math.atan2(wr2[1] - el2[1], wr2[0] - el2[0]), dark=-1, light=1)
    mid = ((el2[0] + wr2[0]) / 2, (el2[1] + wr2[1]) / 2)
    fa2 = math.atan2(wr2[1] - el2[1], wr2[0] - el2[0])
    br = [(mid[0] - math.sin(fa2) * 13 - math.cos(fa2) * 11, mid[1] + math.cos(fa2) * 13 - math.sin(fa2) * 11),
          (mid[0] + math.sin(fa2) * 13 - math.cos(fa2) * 11, mid[1] - math.cos(fa2) * 13 - math.sin(fa2) * 11),
          (mid[0] + math.sin(fa2) * 11 + math.cos(fa2) * 10, mid[1] - math.cos(fa2) * 11 + math.sin(fa2) * 10),
          (mid[0] - math.sin(fa2) * 11 + math.cos(fa2) * 10, mid[1] + math.cos(fa2) * 11 + math.sin(fa2) * 10)]
    paint(c, c_poly(br), BRONZE, R=7)
    for k in range(3):
        px = mid[0] - math.cos(fa2) * 6 + math.cos(fa2) * 6 * k
        py = mid[1] - math.sin(fa2) * 6 + math.sin(fa2) * 6 * k
        c.set(px, py, BRONZE[7])
        c.set(px + 1, py + 1, BRONZE[0])
    pa = c_poly(spline(TT([(116, 54), (138, 44), (162, 52), (168, 72), (154, 86), (130, 78)]), 5))
    pidx = paint(c, pa, BRONZE, R=12, relief=1.25)
    for k in range(5):
        line_in(c, pidx, BRONZE, T(126 + k * 7, 52 + k * 0.8), T(123 + k * 7, 78), -2)
    for (sx_, sy_, dx_, dy_) in ((122, 52, -10, -16), (140, 44, 0, -20), (158, 50, 12, -17), (167, 68, 17, -3)):
        p0, p1, p2 = T(sx_ - 5, sy_ + 6), T(sx_ + dx_, sy_ + dy_), T(sx_ + 6, sy_ + 5)
        sp = paint(c, c_poly([p0, p1, p2]), BRONZE, R=4, shadow=False)
        line_in(c, sp, BRONZE, T(sx_, sy_ + 3), T(sx_ + dx_, sy_ + dy_ + 2), 3)
    for (x, y) in ((126, 62), (140, 56), (154, 62), (150, 76)):
        q = T(x, y)
        c.set(q[0], q[1], BRONZE[7])
        c.set(q[0] + 1, q[1] + 1, BRONZE[0])
    rg = Rng(83)
    for _ in range(20):
        x, y = rg.i(118, 166), int(rg.i(48, 82) + mo)
        if (x, y) in pidx:
            c.set(x, y, BRONZE[max(0, pidx[(x, y)] - 2)])

    # ---------------------------------------------------------------- the head: thrust forward and down, turned toward the viewer's left
    hx, hy = 72 + P["hd"][0], int(80 + P["hd"][1] + B * 0.7)
    hr = P["hr"]
    S = 1.0
    jaw = P["jaw"]

    def Hp(x, y):
        return rotp((hx + x * S, hy + y * S), (hx, hy), hr)

    def HP(pts):
        return [Hp(x, y) for (x, y) in pts]

    def HE(x, y, rx, ry, rot=0.0):
        p = Hp(x, y)
        return c_ell(p[0], p[1], rx * S, ry * S, rot + hr)

    # horns: left one sweeps out and forward then rises, right one sweeps back and up; both thick to a fine point, and they stay apart from the axe
    hl = (Hp(-24, -16), Hp(-54, -10), Hp(-62, -38), Hp(-42, -62))
    hrn = (Hp(24, -18), Hp(50, -14), Hp(64, -32), Hp(52, -60))
    for (pts, r0, r1, seed, broken) in ((hl, 11, 2.2, 91, False), (hrn, 10, 2.4, 92, False)):
        idx = paint(c, c_bez(pts[0], pts[1], pts[2], pts[3], r0, r1, 44), BONE, R=8, relief=1.4)
        for t in (0.16, 0.27, 0.38, 0.49, 0.6, 0.71):
            x, y = bez(*pts, t)
            x2, y2 = bez(*pts, min(1, t + 0.02))
            ang = math.atan2(y2 - y, x2 - x) + 1.57
            rr = (r0 + (r1 - r0) * (t ** 0.8)) * 1.05
            line_in(c, idx, BONE, (x - math.cos(ang) * rr, y - math.sin(ang) * rr), (x + math.cos(ang) * rr, y + math.sin(ang) * rr), -3)
            line_in(c, idx, BONE, (x - math.cos(ang) * rr + 1, y - math.sin(ang) * rr + 1), (x + math.cos(ang) * rr + 1, y + math.sin(ang) * rr + 1), 1)
        rg = Rng(seed)
        for _ in range(10):
            t = rg.f() * 0.85
            x, y = bez(*pts, t)
            x2, y2 = bez(*pts, min(1, t + 0.1))
            line_in(c, idx, BONE, (x + rg.i(-2, 2), y + rg.i(-2, 2)), (x2, y2), -2)
        for k in range(0, 40):                                    # a darker, stained base and a gleaming tip
            t = k / 40.0
            x, y = bez(*pts, t)
            if t < 0.14 and (int(x), int(y)) in idx:
                c.set(int(x), int(y), BONE[max(0, idx[(int(x), int(y))] - 2)])
        bt_ = bez(*pts, 0.93)
        if (int(bt_[0]), int(bt_[1])) in idx:
            c.set(int(bt_[0]), int(bt_[1]), (255, 252, 230, 255))
    for e, sgn in ((HP([(-26, -4), (-52, -12), (-46, 0), (-38, 6), (-28, 10)]), 1), (HP([(26, -4), (48, -18), (46, -2), (36, 6), (28, 10)]), -1)):
        idx = paint(c, c_poly(e), FUR, R=5)
        strokes(c, idx, FUR, Rng(93), 6, 4, lambda x, y: 3.0 if x < hx else 0.2, dark=-2, light=1)
        q = c_poly([(e[0][0] + 3 * sgn, e[0][1] + 1), (e[1][0] + 5 * sgn, e[1][1] + 3), (e[3][0], e[3][1] - 1)])
        paint(c, q, CLOTH, R=3, shadow=False, bias=-0.1)
    sk = HP(spline([(-26, -14), (-10, -26), (10, -26), (26, -14), (29, 4), (25, 20), (19, 32), (17, 44 - jaw * 0.2), (7, 53), (-8, 53), (-17, 44 - jaw * 0.2), (-20, 32),
                    (-25, 20), (-29, 4)], 5))
    sidx = paint(c, c_poly(sk), FACE, R=18, relief=1.25, bias=0.06)
    strokes(c, sidx, FACE, Rng(94), 70, 6, lambda x, y: 1.57 + (x - hx) * 0.045, dark=-2, light=2, jit=0.25)
    fl = HP([(-16, -20), (-10, -34), (-4, -22), (2, -37), (7, -22), (15, -33), (18, -17)])
    idx = paint(c, c_poly(fl), FURD, R=6, shadow=False)
    strokes(c, idx, FURD, Rng(95), 8, 5, lambda x, y: -1.57, dark=-2, light=2)
    for sx in (-1, 1):                                            # a heavy brow slanted into a scowl, then a cheekbone highlight under the eye
        paint(c, c_poly(HP([(sx * 3, -5), (sx * 26, -16), (sx * 28, -8), (sx * 24, -3), (sx * 14, 3), (sx * 3, 1)])), FURD, R=4, relief=1.4)
        paint(c, c_poly(HP([(sx * 8, 8), (sx * 25, 2), (sx * 27, 10), (sx * 14, 15)])), FURL, R=4, relief=1.2, shadow=False, bias=-0.15)
    for sx in (-1, 1):                                            # eyes: narrow slanted slits with a hot core and a three-step glow
        pts = HP([(sx * 6, 2), (sx * 14, 0), (sx * 22, -4), (sx * 21, 2), (sx * 13, 5)])
        ec = c_poly(pts)
        for (x, y) in ec:
            c.set(x, y, EYE[2])
        e0 = Hp(sx * 13, 1)
        glow(c, e0[0], e0[1], GLOWC, radii=(5.5, 7.5, 9.5), ts=(0.0, 0.30, 0.12))
        for (x, y) in ec:
            c.set(x, y, EYE[2])
        for (x, y) in c_ell(e0[0], e0[1], 3.6 * S, 1.6 * S, hr + sx * -0.3):
            c.set(x, y, EYE[3])
        for (x, y) in c_ell(e0[0] - sx * 1, e0[1], 1.7, 1.0):
            c.set(x, y, EYE[4])
    sn = HP(spline([(-12, 18), (-15, 30), (-13, 42), (-8, 47), (8, 47), (13, 42), (15, 30), (12, 18), (0, 13)], 5))
    idx = paint(c, c_poly(sn), SNOUT, R=11, relief=1.3, bias=0.04)
    strokes(c, idx, SNOUT, Rng(96), 12, 4, lambda x, y: 1.57 + hr, dark=-2, light=1)
    pad = HE(0, 43, 10, 5.0)                                      # a wet, glossy nose pad with highlights
    pid = paint(c, pad, NOSE, R=5, relief=1.5, shadow=False)
    np_ = Hp(-4, 41)
    c.set(np_[0], np_[1], (255, 220, 214, 255))
    c.set(np_[0] + 1, np_[1], (240, 180, 180, 255))
    for sx in (-1, 1):
        p = Hp(sx * 5, 44)
        paint(c, c_ell(p[0], p[1], 2.8, 3.4, sx * 0.4 + hr), NOSTRIL, R=2, shadow=False, bias=-0.2)
        c.set(p[0], p[1] + 2, NOSE[6])
    ring = HE(0, 53 + jaw * 0.2, 6, 6) - HE(0, 53 + jaw * 0.2, 3.4, 3.4)
    p0_ = Hp(0, 48)
    ring = {p for p in ring if p[1] >= p0_[1] - 1}
    paint(c, ring, BRONZE, R=2.5, relief=1.3, shadow=False)
    for (a0, b0, a1, b1, ds) in ((-18, 24, -8, 40, 3), (-17, 26, -7, 42, -3), (-16, 36, 14, 34, 2), (6, 22, 14, 38, -2)):   # scars on the snout
        line_in(c, idx, SNOUT, Hp(a0, b0), Hp(a1, b1), ds)
    # mouth: the lower jaw drops open; tusk-like teeth
    mj = jaw + 2
    mouth = HP([(-11, 47), (11, 47), (9, 50 + mj), (0, 52 + mj), (-9, 50 + mj)])
    paint(c, c_poly(mouth), FURD, R=3, shadow=False)
    for x_ in (-10, -5, 5, 10):
        p = Hp(x_ * 0.8, 48)
        c.set(p[0], p[1], (244, 236, 208, 255))
        c.set(p[0], p[1] + 1, (186, 168, 146, 255))
        if mj > 3:
            c.set(p[0], p[1] + 2, (244, 236, 208, 255))
    for sx in (-1, 1):
        a = Hp(sx * 9, 51 + mj)
        b = Hp(sx * 13, 43 + mj * 0.4)
        paint(c, c_cap(a, b, 2.4, 1.2), BONE, R=2, shadow=False)
    # steaming breath from the nostrils; it grows on the raised frames and drifts upward
    rg = Rng(199 + frame)
    n_st = P["steam"] * 4
    for sx in (-1, 1):
        o = Hp(sx * 5, 44)
        for k in range(n_st):
            bx = o[0] + sx * (2 + k * 1.6) + rg.i(-1, 1)
            by = o[1] + 2 - k * 1.4 + rg.i(-1, 1)
            col = STEAM[0] if k < n_st * 0.4 else (STEAM[1] if k < n_st * 0.75 else STEAM[2])
            sz = 2 if k < n_st * 0.5 else 3
            for dy in range(sz):
                for dx in range(sz):
                    if (dx + dy) < sz + 1:
                        c.set(bx + dx, by + dy, col)
    rg = Rng(101 + frame)
    for _ in range(5):
        x, y = rg.i(72, 120), rg.i(104, 126)
        blend(c, x, y, (255, 120, 50), 0.32)

    # ---------------------------------------------------------------- the axe: a long haft, a big steel crescent on the outer side and a back spike, kept clear of the horns
    fh = (fist[0], fist[1])
    top, butt = rotp((fh[0], fh[1] - 50), fh, A), rotp((fh[0] + 1, fh[1] + 52), fh, A)
    pk = [rotp(p, fh, A) for p in [(fh[0] - 3, fh[1] + 52), (fh[0] + 3, fh[1] + 52), (fh[0], fh[1] + 68)]]
    idx = paint(c, c_cap(butt, top, 2.8, 2.8), WOOD, R=3)
    for k in range(10):
        t = 0.30 + k * 0.045
        px, py = butt[0] + (top[0] - butt[0]) * t, butt[1] + (top[1] - butt[1]) * t
        for dx in (-2, -1, 0, 1, 2):
            if (int(px + dx), int(py)) in idx:
                c.set(int(px + dx), int(py), WOOD[2 + (k % 2)])
    paint(c, c_poly(pk), IRON)
    O = top
    sc = 0.80

    def AP(pts):
        return [rotp((O[0] + x * sc, O[1] + y * sc), O, A) for (x, y) in pts]

    # back spike and top spike
    paint(c, c_poly(AP([(-2, -4), (-24, 0), (-4, 7)])), STEEL, R=3, shadow=False)
    paint(c, c_poly(AP([(-3, -6), (0, -26), (3, -6)])), STEEL, R=3, shadow=False)
    blade = AP([(2, -12), (14, -28), (32, -36), (42, -20), (44, 4), (37, 26), (24, 36), (10, 30), (20, 15), (22, 0), (20, -10), (8, -6)])
    bc = c_poly(blade)
    for (nx, ny, nr) in ((43, -10, 2.4), (41, 14, 2.0)):          # chipped cutting edge
        q = rotp((O[0] + nx * sc, O[1] + ny * sc), O, A)
        bc -= c_ell(q[0], q[1], nr, nr)
    bidx = paint(c, bc, STEEL, R=9, shadow=False, relief=1.3)
    outer = AP([(32, -36), (42, -20), (44, 4), (37, 26), (24, 36)])
    for i in range(len(outer) - 1):
        line_in(c, bidx, STEEL, outer[i], outer[i + 1], 3)
    rg = Rng(31)
    for _ in range(6):
        p = AP([(rg.i(24, 38), rg.i(-26, 28))])[0]
        line_in(c, bidx, STEEL, p, (p[0] - 5, p[1] + rg.i(0, 3)), -2)
    O2 = rotp((O[0], O[1] + 2), O, A)
    paint(c, c_ell(O2[0], O2[1], 5.5, 7, A), BRONZE, R=4, shadow=False, relief=1.3)         # bronze socket collar
    rc = AP([(31, -1)])[0]
    glow(c, rc[0], rc[1], RUNE, radii=(2.0, 3.8, 5.6), ts=(0.0, 0.22, 0.10))
    for dx, dy in ((0, -3), (0, -2), (0, -1), (0, 0), (0, 1), (0, 2), (-1, -2), (1, 0), (-1, 2), (1, 2)):
        q = (int(rc[0]) + dx, int(rc[1]) + dy)
        if c.get(q[0], q[1])[3]:
            c.set(q[0], q[1], (255, 200, 100, 255) if dy in (-1, 0) else (240, 110, 30, 255))
    _fist_grip(c, fh[0], fh[1], A, HIDE)

    # ---------------------------------------------------------------- finishing: cool second light, no stray pixels, a selective outline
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
    src = list(c.px)
    for y in range(h):
        for x in range(w):
            if src[y * w + x][3] and not any(0 <= x + dx < w and 0 <= y + dy < h and src[(y + dy) * w + x + dx][3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c.px[y * w + x] = (0, 0, 0, 0)
    art.outline_sel(c, 0.30)
    art.quantize(c, 112)
    return c
