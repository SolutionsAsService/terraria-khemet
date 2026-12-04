"""boss2_asgard_surtr: Surtr, Lord of Muspelheim, redrawn at boss scale (230 x 270 per frame), second pass.

A lunging fire giant leaning back from a deep stride: near-black basalt skin split by magma seams, a big horned helm over a face of embers with a flame mane and
beard (four heat steps), small spiked pauldrons, greaved legs and a short charred kilt, and a colossal sword whose blade glows white-hot at the core with an orange
edge and roaring plumes. Parts are shaded from a height field into 8-tone hue-shifted ramps, a cool blue light rims the lower right, and lava splashes the ground.
The painter helpers are copied here from boss2_minotaur so the file stands alone. Deterministic: every random choice comes from a seeded generator.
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


# ================================================================== Surtr
FIRE = [(26, 4, 10, 255), (84, 10, 14, 255), (156, 24, 12, 255), (228, 66, 12, 255), (255, 134, 24, 255), (255, 204, 70, 255), (255, 248, 190, 255)]
FIRE4 = [FIRE[2], FIRE[3], FIRE[4], FIRE[5]]
SKIN = ramp8("#322840")
BAS = ramp8("#3c364c")
IRON = ramp8("#72728c")
CHAR = ramp8("#58301c")
HORN = ramp8("#928066")
ASH = ramp8("#a8a4b4")
HOTC = (255, 112, 34)
RIM = (70, 140, 255)

PH = [0.0, 1.5708, 3.1416, 4.7124]
FRAMES = [
    dict(bob=0, off=0, jaw=1, lf=0, A=0.12, fy=2),
    dict(bob=-1, off=-1, jaw=2, lf=-2, A=0.17, fy=0),
    dict(bob=-2, off=-2, jaw=4, lf=-3, A=0.23, fy=-3),
    dict(bob=-1, off=-1, jaw=2, lf=-1, A=0.17, fy=-1),
]
_HZ = set()


def nz(x, y, s=0):
    return (((int(x) * 73856093) ^ (int(y) * 19349663) ^ (s * 83492791)) & 1023) / 1023.0


# ------------------------------------------------------------------ fire
def flame_cells(base, ang, L, wd, seed, sway, ph, scale):
    """One tongue: {(x, y): heat*scale}. A swaying, lumpy taper; heat falls from the spine to the edge and from the root to the tip."""
    dx, dy = math.cos(ang), math.sin(ang)
    px, py = -dy, dx
    steps = int(L * 1.6) + 2
    out = {}
    for k in range(steps + 1):
        t = k / float(steps)
        off = sway * math.sin(t * 4.2 + ph + seed) * t
        cx, cy = base[0] + dx * L * t + px * off, base[1] + dy * L * t + py * off
        hw = wd * (1 - t) ** 0.72 * (0.86 + 0.22 * math.sin(t * 9.0 + ph * 2 + seed * 2.1))
        if hw < 0.45:
            hw = 0.5 if t < 0.97 else 0.0
        if hw <= 0:
            continue
        r = int(hw) + 2
        for y in range(int(cy) - r, int(cy) + r + 1):
            for x in range(int(cx) - r, int(cx) + r + 1):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if d <= hw:
                    v = ((1 - d / hw) * 0.78 + (1 - t) * 0.34) * scale
                    if (x, y) not in out or out[(x, y)] < v:
                        out[(x, y)] = v
    return out


def flame(c, base, ang, L, wd, seed=1, sway=3.0, ph=0.0, layers=True, lv=7, hz=False):
    """A tongue with nested hotter cores. lv=7 uses the whole heat ramp, lv=4 only dark red, red, orange and yellow."""
    sets = [(L, wd, 0.62, 0)]
    if layers:
        sets += [(L * 0.8, wd * 0.68, 0.86, 0.6), (L * 0.52, wd * 0.38, 1.12, 1.1)]
    for (l, w, sc, lag) in sets:
        for (x, y), v in flame_cells(base, ang, l, w, seed, sway * (1 - 0.1 * lag), ph, sc).items():
            if lv == 4:
                c.set(x, y, FIRE4[max(0, min(3, int(v * 3.0)))])
            else:
                c.set(x, y, FIRE[max(0, min(6, int(v * 7.6)))])
            if hz:
                _HZ.add((x, y))


def glow2(c, cx, cy, col, radii, ts):
    r = radii[-1]
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            for rr, t in zip(radii, ts):
                if d <= rr:
                    blend(c, x, y, col, t)
                    break


def cracks(c, idx, rg, n, length, bias=1.57, branch=0.10, seeds=None, avoid=None):
    """Magma seams: a wandering line, orange core, dark red lips, a soft warm halo."""
    if avoid:
        idx = {k: v for k, v in idx.items() if k not in avoid}
    keys = list(idx)
    if not keys:
        return
    paths = []

    def walk(x, y, a, L, depth):
        pts = []
        for _ in range(int(L)):
            a += (rg.f() - 0.5) * 0.95 + (bias - a) * 0.04
            x += math.cos(a) * 0.95
            y += math.sin(a) * 0.95
            pts.append((int(round(x)), int(round(y))))
            if depth < 2 and rg.f() < branch:
                walk(x, y, a + (rg.f() - 0.5) * 2.2, L * 0.4, depth + 1)
        paths.append(pts)
    for k in range(n):
        s = seeds[k % len(seeds)] if seeds else keys[rg.i(0, len(keys) - 1)]
        walk(s[0], s[1], bias + (rg.f() - 0.5) * 2.0, length * (0.6 + 0.8 * rg.f()), 0)
    core = set()
    for pts in paths:
        for p in pts:
            if p in idx:
                core.add(p)
    lips = set()
    for (x, y) in core:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q in idx and q not in core:
                lips.add(q)
    for (x, y) in lips:
        blend(c, x, y, FIRE[2][:3], 0.6)
    for (x, y) in core:
        c.set(x, y, FIRE[3 + ((x * 7 + y * 3) % 5 == 0) + ((x + y * 5) % 11 == 0)])
    halo = set()
    for (x, y) in lips:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q in idx and q not in core and q not in lips:
                halo.add(q)
    for (x, y) in halo:
        blend(c, x, y, HOTC, 0.2)


def spike(c, base_a, base_b, tip, rmp, bias=0.0):
    return paint(c, c_poly([base_a, tip, base_b]), rmp, R=4, shadow=False, bias=bias)


def rivets(c, pts, rmp):
    for (x, y) in pts:
        c.set(x, y, rmp[7])
        c.set(x + 1, y + 1, rmp[0])


def _quant(c, n):
    """Median-cut to n colours; each distinct colour is matched once."""
    cnt = {}
    for p in c.px:
        if p[3]:
            cnt[p[:3]] = cnt.get(p[:3], 0) + 1
    if len(cnt) <= n:
        return
    boxes = [list(cnt.items())]
    while len(boxes) < n:
        boxes.sort(key=lambda b: -len(b))
        b = boxes.pop(0)
        if len(b) < 2:
            boxes.append(b)
            break
        ch = max(range(3), key=lambda i: max(q[0][i] for q in b) - min(q[0][i] for q in b))
        b.sort(key=lambda q: q[0][ch])
        tot, acc, m = sum(q[1] for q in b), 0, 1
        for m, q in enumerate(b):
            acc += q[1]
            if acc >= tot / 2:
                break
        m = max(1, min(len(b) - 1, m + 1))
        boxes += [b[:m], b[m:]]
    pal = [tuple(sum(q[0][i] * q[1] for q in b) // sum(q[1] for q in b) for i in range(3)) for b in boxes if b]
    mp = {k: min(pal, key=lambda q: (q[0] - k[0]) ** 2 + (q[1] - k[1]) ** 2 + (q[2] - k[2]) ** 2) for k in cnt}
    for i, p in enumerate(c.px):
        if p[3]:
            c.px[i] = mp[p[:3]] + (255,)


# ------------------------------------------------------------------ limbs and plates
def _axis(a, b):
    L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    px, py = -uy, ux
    if px * LX + py * LY < 0:                       # perp points to the lit side (up-left)
        px, py = -px, -py
    return ux, uy, px, py, L


def limb(a, b, r0, r1, bulge=0.0, bt=0.35):
    """A tapering limb with a muscle belly."""
    out = set()
    n = int(math.hypot(b[0] - a[0], b[1] - a[1])) * 2 + 2
    for k in range(n + 1):
        t = k / float(n)
        r = r0 + (r1 - r0) * t + bulge * math.exp(-((t - bt) / 0.24) ** 2)
        out |= c_ell(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, r, r)
    return out


def muscle(c, idx, a, b, r, rmp, rg):
    """Belly separation, a lit ridge and tendon lines along the limb."""
    ux, uy, px, py, L = _axis(a, b)
    for (side, ds, t0, t1, k) in ((1, -2, 0.12, 0.9, 0.42), (-1, 1, 0.1, 0.85, 0.5), (1, -1, 0.3, 0.7, 0.14), (-1, 2, 0.2, 0.6, 0.18)):
        o = side * r * k
        p0 = (a[0] + ux * L * t0 + px * o, a[1] + uy * L * t0 + py * o)
        p1 = (a[0] + ux * L * t1 + px * o * 0.8, a[1] + uy * L * t1 + py * o * 0.8)
        line_in(c, idx, rmp, p0, p1, ds)
    for _ in range(4):
        t = 0.2 + 0.6 * rg.f()
        o = (rg.f() - 0.5) * r * 1.2
        p0 = (a[0] + ux * L * t + px * o, a[1] + uy * L * t + py * o)
        p1 = (p0[0] + ux * 4, p0[1] + uy * 4)
        line_in(c, idx, rmp, p0, p1, -2)


def plate(c, a, b, wa, wb, rmp, t0=0.0, t1=1.0, R=6, relief=1.2, band=True, rv=True, flare=0.0):
    ux, uy, px, py, L = _axis(a, b)

    def pt(t, s):
        w = wa + (wb - wa) * t + flare * math.sin(math.pi * t)
        return (a[0] + (b[0] - a[0]) * t + px * s * w, a[1] + (b[1] - a[1]) * t + py * s * w)
    quad = [pt(t0, -1), pt(t0, 1), pt(t1, 1), pt(t1, -1)]
    idx = paint(c, c_poly(quad), rmp, R=R, relief=relief)
    if band:
        line_in(c, idx, rmp, pt(t0, -0.9), pt(t0, 0.9), 2)
        line_in(c, idx, rmp, pt(t1, -0.9), pt(t1, 0.9), -3)
        line_in(c, idx, rmp, pt((t0 + t1) / 2, -0.8), pt((t0 + t1) / 2, 0.8), -2)
    if rv:
        rivets(c, [(int(pt(t0 + 0.12, -0.7)[0]), int(pt(t0 + 0.12, -0.7)[1])), (int(pt(t0 + 0.12, 0.7)[0]), int(pt(t0 + 0.12, 0.7)[1]))], rmp)
    return idx


def hand(c, p, ang, size, fl, ph, seed):
    """A clenched fist of basalt with a fan of flame between the knuckles."""
    idx = paint(c, c_ell(p[0], p[1], size, size * 0.85, ang), SKIN, R=size * 0.8, relief=1.3)
    for k in range(4):
        q = (p[0] + (k - 1.5) * size * 0.5, p[1] - size * 0.3)
        line_in(c, idx, SKIN, q, (q[0], q[1] + size * 0.7), -3)
    cracks(c, idx, Rng(seed), 2, 6, bias=1.57)
    return idx


# ------------------------------------------------------------------ the figure
def boss_surtr(frame, w=230, h=270):
    c = Canvas(w, h)
    _HZ.clear()
    f = frame % 4
    P = FRAMES[f]
    ph = PH[f]
    off = P["off"]
    LEAN = 9

    def T(x, y):                                  # the upper body leans back (right) and heaves with the breath; waist and feet stay put
        k = max(0.0, min(1.0, (190 - y) / 120.0))
        return (x + LEAN * k, y + off * k)

    def TT(pts):
        return [T(x, y) for (x, y) in pts]

    hx, hy = T(100, 60)
    hx, hy = int(hx), int(hy)
    my = hy + 28

    # ---------------------------------------------------------------- lava-splashed ground
    gcells = c_ell(116, 262, 114, 13)
    gi = paint(c, gcells, BAS, R=7, relief=0.9, shadow=False)
    for (x, y), i in gi.items():                                        # cooled crust plates with a hot underglow
        if nz(x // 4, y // 3, 5) > 0.7 and i > 2:
            c.set(x, y, BAS[max(0, i - 2)])
    for (px_, py_, rx, ry) in ((46, 259, 28, 6.5), (182, 261, 26, 6), (112, 265, 34, 5), (150, 267, 14, 3), (86, 262, 10, 3)):
        lc = c_ell(px_, py_, rx, ry)
        for (x, y) in lc:
            d = math.hypot((x + 0.5 - px_) / rx, (y + 0.5 - py_) / ry)
            n_ = nz(x, y, 9)
            i = int((1 - d) * 4.6 + n_ * 1.8)
            c.set(x, y, FIRE[max(2, min(6, i + 2))])
        for (x, y) in c_ell(px_, py_, rx + 3, ry + 2) - lc:
            blend(c, x, y, FIRE[2][:3], 0.55)
    for k in range(9):                                                  # splash droplets on a loopable arc
        x0 = (30, 52, 64, 100, 128, 170, 192, 204, 150)[k]
        tt = ((f + k) % 4) / 4.0
        hgt = 10 + (k % 3) * 5
        xx = x0 + int((tt - 0.5) * 16 * (1 if k % 2 else -1))
        yy = 256 - int(4 * hgt * tt * (1 - tt))
        col = FIRE[5 if tt in (0.25, 0.5) else 4]
        c.set(xx, yy, col)
        c.set(xx + 1, yy, FIRE[4])
        if tt > 0.2:
            c.set(xx, yy + 1, FIRE[3])

    # ---------------------------------------------------------------- mane of flame behind the helm (4 steps), streaming back with the lean
    hair = [(-22, -20, -2.5, 40, 11), (-12, -30, -2.1, 48, 12), (0, -36, -1.8, 56, 13), (12, -34, -1.45, 54, 12), (24, -28, -1.15, 48, 11), (32, -16, -0.85, 42, 10),
            (-30, -4, -2.85, 38, 9), (-8, -36, -2.0, 62, 10), (18, -36, -1.3, 60, 9)]
    for k, (ox, oy, a, L, wd) in enumerate(hair):
        flame(c, (hx + ox, hy + oy), a + 0.1 * math.sin(ph + k), L + 6 * math.sin(ph + k * 2), wd, seed=k, sway=4 + (k % 3), ph=ph + k * 0.8, lv=4, hz=True)

    # ---------------------------------------------------------------- the great sword Laevateinn, wreathed in fire
    A = P["A"]
    F = (184, 146 + P["fy"])
    ca, sa = math.cos(A), math.sin(A)

    def S(x, y):
        return rotp((F[0] + x, F[1] + y), F, A)

    # ---------------------------------------------------------------- back leg (screen right): knee bent, heel lifted, pushing off
    hipB, kneeB, ankB = (132, 198), (164, 224), (186, 242)
    ti = paint(c, limb(hipB, kneeB, 20, 14.5, 4.0, 0.3), SKIN, R=14, relief=1.2)
    muscle(c, ti, hipB, kneeB, 18, SKIN, Rng(21))
    cracks(c, ti, Rng(22), 6, 14, bias=0.6)
    shi = paint(c, limb(kneeB, ankB, 13.5, 9.5, 3.0, 0.2), SKIN, R=10, relief=1.2)
    footB = spline([(172, 238), (192, 238), (200, 246), (192, 256), (184, 263), (166, 267), (162, 260), (170, 250)], 3)
    fbi = paint(c, c_poly(footB), SKIN, R=7, relief=1.1)
    for k in range(3):
        tx_ = 166 + k * 6
        paint(c, c_poly([(tx_ - 3, 262), (tx_ + 3, 262), (tx_ - 1, 270)]), IRON, R=3, shadow=False)
    cracks(c, fbi, Rng(23), 1, 6, bias=1.0)
    gv_ = plate(c, kneeB, ankB, 11.5, 8.5, BAS, 0.18, 0.98, R=7, flare=1.4)
    cracks(c, gv_, Rng(24), 2, 7, bias=0.9)
    kc = paint(c, c_ell(kneeB[0] + 2, kneeB[1] - 2, 11, 10), IRON, R=8, relief=1.3)
    spike(c, (kneeB[0] + 6, kneeB[1] - 8), (kneeB[0] + 8, kneeB[1] + 4), (kneeB[0] + 25, kneeB[1] - 7), IRON)
    cu = plate(c, hipB, kneeB, 17, 13, BAS, 0.28, 0.62, R=6)
    cracks(c, cu, Rng(25), 1, 6, bias=0.6)

    # ---------------------------------------------------------------- front leg (screen left): deep lunge, planted
    hipF, kneeF, ankF = (92, 198), (54, 224), (44, 251)
    ti = paint(c, limb(hipF, kneeF, 21, 15, 5.0, 0.3), SKIN, R=15, relief=1.2)
    muscle(c, ti, hipF, kneeF, 19, SKIN, Rng(11))
    cracks(c, ti, Rng(12), 7, 14, bias=2.3)
    shi = paint(c, limb(kneeF, ankF, 14.5, 10, 3.5, 0.2), SKIN, R=10, relief=1.2)
    footF = spline([(34, 246), (58, 246), (68, 254), (72, 262), (62, 267), (28, 267), (18, 261), (24, 252)], 3)
    ffi = paint(c, c_poly(footF), SKIN, R=7, relief=1.1)
    for k in range(3):
        tx_ = 22 + k * 3
        ty_ = 253 + k * 6
        paint(c, c_poly([(tx_ + 3, ty_ - 3), (tx_ + 3, ty_ + 3), (tx_ - 9, ty_ + 2)]), IRON, R=3, shadow=False)
    cracks(c, ffi, Rng(13), 1, 6, bias=1.5)
    gv_ = plate(c, kneeF, ankF, 12.5, 9.5, BAS, 0.18, 0.98, R=7, flare=1.6)
    cracks(c, gv_, Rng(14), 2, 7, bias=1.6)
    paint(c, c_ell(kneeF[0] - 2, kneeF[1] - 2, 12, 11), IRON, R=8, relief=1.3)
    spike(c, (kneeF[0] - 8, kneeF[1] - 9), (kneeF[0] - 8, kneeF[1] + 4), (kneeF[0] - 27, kneeF[1] - 8), IRON)
    cu = plate(c, hipF, kneeF, 19, 14, BAS, 0.3, 0.64, R=6)
    cracks(c, cu, Rng(15), 1, 6, bias=2.2)

    # ---------------------------------------------------------------- torso, twisted: the near (left) shoulder low and forward, the far (right) shoulder high
    tp = TT(spline([(48, 108), (60, 86), (94, 74), (128, 72), (154, 76), (170, 90), (168, 118), (158, 146), (152, 172), (148, 192), (84, 196), (78, 170), (68, 142), (54, 124)], 6))
    tidx = paint(c, c_poly(tp), SKIN, R=28, relief=1.0)
    strokes(c, tidx, SKIN, Rng(41), 140, 7, lambda x, y: 1.57 - (x - 110) * 0.012, dark=-1, light=1, jit=0.3)
    # pectorals: the near one broad, the far one foreshortened
    x, y = T(86, 110)
    paint(c, c_ell(x, y, 22, 15, 0.22), SKIN, R=11, relief=1.4)
    x, y = T(136, 104)
    paint(c, c_ell(x, y, 17, 14, -0.15), SKIN, R=10, relief=1.4)
    for r in range(3):                                                         # abs, shifted by the twist
        for cx0, sg in ((94, -1), (126, 1)):
            x, y = T(cx0 + r * 1.5 * sg + 3, 136 + r * 15)
            paint(c, c_ell(x, y, 11 - r * 0.5, 6.2), SKIN, R=5, relief=1.3)
    for (x0, y0, x1, y1) in ((110, 100, 114, 188), (62, 122, 74, 150), (156, 118, 150, 150), (70, 156, 84, 160)):   # sternum crease, ribs
        line_in(c, tidx, SKIN, T(x0, y0), T(x1, y1), -3)
    for (x0, y0, x1, y1) in ((108, 102, 112, 184), (64, 120, 76, 148)):
        line_in(c, tidx, SKIN, T(x0 - 2, y0), T(x1 - 2, y1), 2)
    avoid = set()                                                              # the beard hides this column; keep the seams off it
    for yy in range(hy + 20, hy + 96):
        for xx in range(hx - 28, hx + 30):
            avoid.add((xx, yy))
    seeds = [T(112, 150), T(100, 160), T(124, 164), T(88, 124), T(138, 130), T(72, 140), T(150, 150), T(112, 176)]
    cracks(c, tidx, Rng(5), 9, 22, bias=1.57, branch=0.14, seeds=seeds, avoid=avoid)
    cx_, cy_ = T(112, 112)
    # chest harness
    strap = c_poly(TT([(54, 90), (68, 88), (150, 182), (136, 184)]))
    sidx = paint(c, strap, CHAR, R=5, relief=1.1, shadow=False)
    for k in range(6):
        px_, py_ = T(64 + k * 16, 98 + k * 15)
        rivets(c, [(int(px_), int(py_))], IRON)
    for sx, (x0, x1, tx_, ty_) in ((-1, (62, 84, 56, 66)), (1, (136, 156, 170, 66))):
        paint(c, c_poly([T(x0, 80), T(x1, 76), T(tx_, ty_)]), BAS, R=4, shadow=False)

    # ---------------------------------------------------------------- belt and a short kilt: thighs stay visible
    bpts = [(76, 186), (152, 178), (154, 196), (78, 204)]
    bi2 = paint(c, c_poly(bpts), BAS, R=7, relief=1.2)
    cracks(c, bi2, Rng(61), 2, 9, bias=0.0)
    rivets(c, [(82 + k * 12, 193 - k) for k in range(6)], IRON)
    paint(c, c_ell(114, 192, 11, 10), IRON, R=9, relief=1.4)
    paint(c, c_ell(114, 192, 5, 6), CHAR, R=4, shadow=False)
    for (dx_, dy_, t_) in ((0, 0, 5), (0, 1, 4), (-1, 0, 4), (1, 0, 3)):
        c.set(114 + dx_, 192 + dy_, FIRE[t_])
    gk = Rng(62)
    for i in range(8):
        x0 = 78 + i * 10
        yb = 200 - (x0 - 78) * 0.09
        ang = (i - 3.5) * 0.10 + 0.07 * math.sin(ph + i * 0.9)
        ln = 22 + 4 * (4 - abs(i - 3.5)) + gk.i(0, 6)
        tl = (x0, yb)
        tr = (x0 + 11, yb - 1)
        bl_ = (x0 + 1 + math.sin(ang) * ln, yb + math.cos(ang) * ln - 5)
        br_ = (x0 + 10 + math.sin(ang) * ln, yb + math.cos(ang) * ln - 5)
        tipp = (x0 + 5.5 + math.sin(ang) * (ln + 6), yb + math.cos(ang) * (ln + 6))
        rm = BAS if i % 2 else CHAR
        pi = paint(c, c_poly([tl, tr, br_, tipp, bl_]), rm, R=7, relief=1.2)
        line_in(c, pi, rm, (x0 + 5, yb + 3), (tipp[0], tipp[1] - 4), -2)
        for (x, y) in list(pi.keys()):                                         # glowing char at the hem
            if y > tipp[1] - 8 and (x * 3 + y) % 3 != 0:
                blend(c, x, y, HOTC, 0.32 + 0.14 * ((x + i) % 2))
        if i % 3 == 0:
            cracks(c, pi, Rng(63 + i), 1, 9, bias=1.57)
    for k in range(5):                                                         # lava drips off the hem
        x = 86 + k * 14 + gk.i(-2, 2)
        for j in range(3 + (k + f) % 4):
            c.set(x, 226 + j + (k % 3) * 2, FIRE[4 if j < 2 else 3])

    # ---------------------------------------------------------------- near arm (screen left), thrown out low with a flaming fist
    lf = P["lf"]
    shL = T(56, 106)
    elL = (28, 138 + lf * 0.3)
    hdL = (20, 168 + lf)
    ua = paint(c, limb(shL, elL, 17, 13.5, 4.5, 0.35), SKIN, R=13, relief=1.25)
    muscle(c, ua, shL, elL, 16, SKIN, Rng(71))
    cracks(c, ua, Rng(72), 4, 14, bias=1.9)
    fa = paint(c, limb(elL, hdL, 13.5, 10.5, 3.5, 0.25), SKIN, R=10, relief=1.2)
    muscle(c, fa, elL, hdL, 12, SKIN, Rng(73))
    vb = plate(c, elL, hdL, 12.5, 10.5, BAS, 0.3, 0.92, R=7, flare=1.3)
    cracks(c, vb, Rng(74), 2, 8, bias=1.6)
    spike(c, (elL[0] - 8, elL[1] + 10), (elL[0] - 8, elL[1] + 18), (elL[0] - 24, elL[1] + 12), IRON)
    paint(c, c_ell(elL[0], elL[1], 11, 10), IRON, R=7, relief=1.3)
    hand(c, (hdL[0], hdL[1] + 8), 0.0, 13, 0, ph, 75)
    flame(c, (hdL[0] - 2, hdL[1] + 2), -1.57 + 0.15 * math.sin(ph), 32 + 6 * math.sin(ph), 8, seed=21, sway=3, ph=ph + 2)
    flame(c, (hdL[0] + 8, hdL[1] + 2), -1.0, 22 + 5 * math.sin(ph + 1), 5, seed=22, sway=3, ph=ph + 4)
    flame(c, (hdL[0] - 11, hdL[1] + 3), -2.1, 20 + 5 * math.sin(ph + 2), 5, seed=23, sway=3, ph=ph)

    # ---------------------------------------------------------------- near pauldron (smaller)
    cL = T(54, 98)
    plL = c_poly(spline([(cL[0] - 28, cL[1] + 8), (cL[0] - 22, cL[1] - 12), (cL[0] - 2, cL[1] - 20), (cL[0] + 20, cL[1] - 14), (cL[0] + 24, cL[1] + 4), (cL[0] + 12, cL[1] + 18), (cL[0] - 14, cL[1] + 20)], 5))
    pli = paint(c, plL, BAS, R=12, relief=1.4)
    for k in range(3):
        line_in(c, pli, BAS, (cL[0] - 18 + k * 12, cL[1] - 14 + k), (cL[0] - 20 + k * 12, cL[1] + 16), -3)
    cracks(c, pli, Rng(81), 2, 10, bias=1.4)
    for (b0, b1, tp_) in (((-18, -10), (-4, -18), (-24, -40)), ((6, -18), (18, -12), (22, -36)), ((-26, 4), (-26, 14), (-44, 6))):
        spike(c, (cL[0] + b0[0], cL[1] + b0[1]), (cL[0] + b1[0], cL[1] + b1[1]), (cL[0] + tp_[0], cL[1] + tp_[1]), BAS, bias=0.05)

    # ---------------------------------------------------------------- far arm raised and cocked back around the grip
    shR = T(158, 96)
    elR = T(198, 150)
    ua = paint(c, limb(shR, elR, 17, 14, 4.5, 0.4), SKIN, R=13, relief=1.25)
    muscle(c, ua, shR, elR, 16, SKIN, Rng(85))
    cracks(c, ua, Rng(86), 4, 14, bias=0.9)

    # ---------------------------------------------------------------- far pauldron (smaller, set back)
    cR = T(160, 90)
    plR = c_poly(spline([(cR[0] - 22, cR[1] + 4), (cR[0] - 16, cR[1] - 14), (cR[0] + 4, cR[1] - 20), (cR[0] + 22, cR[1] - 8), (cR[0] + 22, cR[1] + 10), (cR[0] + 6, cR[1] + 18), (cR[0] - 14, cR[1] + 16)], 5))
    pri = paint(c, plR, BAS, R=12, relief=1.4)
    for k in range(3):
        line_in(c, pri, BAS, (cR[0] - 12 + k * 11, cR[1] - 16), (cR[0] - 14 + k * 11, cR[1] + 14), -3)
    cracks(c, pri, Rng(88), 2, 10, bias=1.5)
    for (b0, b1, tp_) in (((-12, -14), (2, -20), (-10, -42)), ((10, -16), (22, -8), (34, -32))):
        spike(c, (cR[0] + b0[0], cR[1] + b0[1]), (cR[0] + b1[0], cR[1] + b1[1]), (cR[0] + tp_[0], cR[1] + tp_[1]), BAS, bias=0.05)

    # ---------------------------------------------------------------- the great sword (in front of the far shoulder, behind the fist)
    LB = 108
    gv = 18
    blade = set()
    pxs = []
    for ty in range(-gv - LB - 2, -gv + 2):
        pxs.append(ty)
    tipx = S(0, -gv - LB)
    for Y in range(int(tipx[1]) - 6, int(F[1]) + 2):
        for X in range(int(F[0]) - 40, min(w, int(F[0]) + 80)):
            dx, dy = X + 0.5 - F[0], Y + 0.5 - F[1]
            lx, ly = dx * ca + dy * sa, -dx * sa + dy * ca
            tt = (-ly - gv) / float(LB)
            if tt < 0 or tt > 1:
                continue
            hw = 14.5 if tt < 0.84 else 14.5 * (1 - ((tt - 0.84) / 0.16) ** 1.3)
            jag = 1.5 * (1 if int(-ly / 6) % 2 == 0 else 0) if tt > 0.2 else 0.0
            if -hw <= lx <= hw + jag:
                blade.add((X, Y))
    # roaring plumes streaming off both edges and the tip
    for k in range(10):
        t = 0.1 + k * 0.09
        side = 1 if k % 2 else -1
        b0 = S(side * 13.5, -gv - LB * t)
        ang = -1.57 + A - 0.55 - 0.25 * math.sin(k * 1.3) + 0.2 * math.sin(ph + k)
        flame(c, b0, ang, 26 + 12 * ((k * 5) % 4) + 7 * math.sin(ph + k * 1.7) - 6 * t, 7.5 - 2.0 * t, seed=k * 3 + 1, sway=3.4, ph=ph + k * 0.7, layers=True, lv=4, hz=True)
    flame(c, S(0, -gv - LB + 8), -1.57 + A - 0.25, 50 + 8 * math.sin(ph), 12, seed=77, sway=3.0, ph=ph, layers=True, lv=4, hz=True)
    flame(c, S(-4, -gv - LB + 18), -1.57 + A - 0.85, 40 + 6 * math.sin(ph + 1), 9, seed=78, sway=3.0, ph=ph + 2, layers=True, lv=4, hz=True)
    bi = {}
    for (X, Y) in blade:
        dx, dy = X + 0.5 - F[0], Y + 0.5 - F[1]
        lx, ly = dx * ca + dy * sa, -dx * sa + dy * ca
        tt = (-ly - gv) / float(LB)
        hw = 14.5 if tt < 0.84 else 14.5 * (1 - ((tt - 0.84) / 0.16) ** 1.3)
        e = abs(lx - 0.7) / max(1.0, hw) + (nz(X, Y, 3) - 0.5) * 0.2 + 0.12 * (1 - tt) * 0.5
        if e < 0.2:
            i = 6
        elif e < 0.4:
            i = 5
        elif e < 0.62:
            i = 4
        elif e < 0.82:
            i = 3
        elif e < 0.93:
            i = 2
        else:
            i = 1
        if i <= 3 and nz(X // 2, Y // 2, 8) > 0.78 and tt < 0.7:       # slag crust: dark flakes where the steel is cooler
            i = 1
        if abs(((-ly) % 21.0) - 10.0) < 0.9 and 0.3 < e < 0.86 and tt > 0.12:   # engraved runic bands
            i = max(1, i - 2)
        bi[(X, Y)] = i
        c.set(X, Y, FIRE[i])
        _HZ.add((X, Y))
    gp = c_cap(S(0, -3), S(0, 34), 4.2, 4.2)
    gpi = paint(c, gp, CHAR, R=4.5, shadow=False)
    for k in range(8):
        a_, b_ = S(-4.5, k * 4.4), S(4.5, k * 4.4 - 2)
        line_in(c, gpi, CHAR, a_, b_, -3 if k % 2 else 2)
    pm = S(0, 38)
    paint(c, c_ell(pm[0], pm[1], 7, 7), BAS, R=6, relief=1.3)
    c.set(pm[0], pm[1], FIRE[5])
    glow2(c, pm[0], pm[1], HOTC, (1.6, 3.2), (0.8, 0.3))

    fa_end = (F[0] + 2, F[1] + 3)
    fa = paint(c, limb(elR, fa_end, 14, 11.5, 2.5, 0.3), SKIN, R=11, relief=1.2)
    vq = plate(c, elR, fa_end, 13, 11, BAS, 0.2, 0.9, R=7, flare=1.0)
    cracks(c, vq, Rng(87), 2, 7, bias=2.9)
    paint(c, c_ell(elR[0], elR[1], 11, 11), IRON, R=7, relief=1.3)
    spike(c, (elR[0] + 5, elR[1] + 2), (elR[0] - 3, elR[1] + 9), (elR[0] + 16, elR[1] + 20), IRON)
    fi = paint(c, c_ell(F[0], F[1] + 3, 13, 11, A), SKIN, R=10, relief=1.3)
    for k in range(4):
        a_, b_ = S(-9 + k * 6, -4), S(-9 + k * 6, 8)
        line_in(c, fi, SKIN, a_, b_, -3)
    q = S(-14, 2)
    paint(c, c_ell(q[0], q[1], 4, 5), SKIN, R=3, shadow=False)
    for gt in (-50, -80):
        glow2(c, S(0, gt)[0], S(0, gt)[1], HOTC, (6, 10, 14), (0.3, 0.16, 0.07))

    # crossguard: swept iron wings with raised horns, over the fist
    gl = [S(-9, -20), S(-24, -24), S(-40, -22), S(-46, -40), S(-52, -16), S(-40, -8), S(-22, -10), S(-9, -10)]
    gr = [S(9, -20), S(24, -24), S(40, -22), S(46, -40), S(52, -16), S(40, -8), S(22, -10), S(9, -10)]
    for g_ in (gl, gr):
        gi_ = paint(c, c_poly(g_), IRON, R=5, relief=1.5)
        cracks(c, gi_, Rng(33 + len(g_)), 1, 6, bias=0.0)
    qg = S(0, -15)
    paint(c, c_ell(qg[0], qg[1], 9, 7, A), IRON, R=6, relief=1.4)
    c.set(qg[0], qg[1], FIRE[6]); c.set(qg[0] + 1, qg[1], FIRE[5])
    glow2(c, qg[0], qg[1], HOTC, (2.2, 4.2), (0.0, 0.35))

    # ---------------------------------------------------------------- the head: big, helmed, burning
    jaw = P["jaw"]
    paint(c, c_ell(hx, hy + 24, 20, 13), SKIN, R=9)                            # neck and trapezius
    face = spline([(hx - 27, hy - 12), (hx + 27, hy - 12), (hx + 29, hy + 8), (hx + 21, hy + 24), (hx + 9, hy + 33 + jaw * 0.6), (hx - 9, hy + 33 + jaw * 0.6), (hx - 21, hy + 24), (hx - 29, hy + 8)], 4)
    fcells = c_poly(face)
    paint(c, fcells, SKIN, R=16, relief=1.1)
    for (x, y) in fcells:                                                       # a face of ember and char
        n_ = nz(x // 2, y // 2, 11)
        d = math.hypot((x - hx) / 24.0, (y - hy - 10) / 26.0)
        i = int((1.0 - d) * 3.3 + n_ * 2.0 - 0.4)
        if i >= 1:
            c.set(x, y, FIRE[max(0, min(5, i))])
    cracks(c, fcells, Rng(96), 3, 8, bias=1.57, seeds=[(hx - 14, hy + 4), (hx + 14, hy + 4), (hx, hy + 12)])
    for sx in (-1, 1):                                                         # eye sockets, then white-hot angled slits
        ex, ey = hx + sx * 13, hy + 2
        for (x, y) in c_ell(ex, ey, 11, 6):
            c.set(x, y, SKIN[0])
        for u in range(0, 13):
            yo = -int(u * 0.3)
            xx = ex - sx * 7 + sx * u
            c.set(xx, ey + yo - 1, FIRE[4])
            c.set(xx, ey + yo, FIRE[5 if u in (0, 12) else 6])
            c.set(xx, ey + yo + 1, FIRE[6 if 2 < u < 10 else 5])
            c.set(xx, ey + yo + 2, FIRE[3])
        glow2(c, ex + 0.5, ey + 0.5, (255, 214, 120), (4.0, 7.0, 10.0), (0.0, 0.3, 0.14))
    # helm: basalt dome, iron brow, crest, cheek plates, nose guard
    dome = c_poly(spline([(hx - 31, hy - 4), (hx - 30, hy - 28), (hx - 12, hy - 42), (hx + 12, hy - 42), (hx + 30, hy - 28), (hx + 31, hy - 4), (hx + 18, hy - 12), (hx, hy - 10), (hx - 18, hy - 12)], 4))
    di = paint(c, dome, BAS, R=18, relief=1.4)
    for k in range(4):
        line_in(c, di, BAS, (hx - 24 + k * 12, hy - 36 + abs(k - 1.5) * 4), (hx - 22 + k * 11, hy - 14), -3)
    cracks(c, di, Rng(97), 2, 9, bias=1.2)
    crest = c_poly([(hx - 6, hy - 40), (hx + 6, hy - 40), (hx + 3, hy - 58 - (f in (1, 3))), (hx - 3, hy - 62 - (f == 2))])
    paint(c, crest, IRON, R=5, shadow=False)
    brow = c_poly([(hx - 32, hy - 14), (hx - 4, hy - 5), (hx + 4, hy - 5), (hx + 32, hy - 14), (hx + 32, hy - 8), (hx + 5, hy - 2), (hx - 5, hy - 2), (hx - 32, hy - 8)])
    paint(c, brow, IRON, R=5, relief=1.4)
    rivets(c, [(hx - 26, hy - 11), (hx + 24, hy - 11), (hx - 14, hy - 8), (hx + 12, hy - 8)], IRON)
    for sx in (-1, 1):
        ck = c_poly([(hx + sx * 33, hy - 6), (hx + sx * 29, hy - 6), (hx + sx * 25, hy + 16), (hx + sx * 13, hy + 31), (hx + sx * 19, hy + 35), (hx + sx * 33, hy + 16)])
        ci = paint(c, ck, IRON, R=6, relief=1.3)
        line_in(c, ci, IRON, (hx + sx * 28, hy + 4), (hx + sx * 21, hy + 24), -3)
    ng = c_poly([(hx - 3, hy - 2), (hx + 3, hy - 2), (hx + 5, hy + 16), (hx, hy + 21), (hx - 5, hy + 16)])
    paint(c, ng, IRON, R=3, shadow=False)
    # maw: a ring of white teeth around a furnace
    for x in range(-11, 12):
        for yy in range(0, 3 + jaw):
            c.set(hx + x, my + yy, FIRE[2 + (yy == 0) + (abs(x) < 6) * 1 + (abs(x) < 3 and yy == 1)])
    for k in range(-5, 6):
        if k % 2 == 0:
            c.set(hx + k * 2, my - 1, ASH[7]); c.set(hx + k * 2, my, ASH[6])
            c.set(hx + k * 2, my + 2 + jaw, ASH[6]); c.set(hx + k * 2, my + 3 + jaw, ASH[5])
    # horns with growth rings, swept up and out
    hl = ((hx - 28, hy - 20), (hx - 62, hy - 18), (hx - 84, hy - 34), (hx - 74, hy - 72))
    hr = ((hx + 28, hy - 20), (hx + 56, hy - 22), (hx + 72, hy - 38), (hx + 60, hy - 68))
    for (pts, r0, r1, seed) in ((hl, 11, 1.0, 98), (hr, 10, 1.0, 99)):
        idx = paint(c, c_bez(pts[0], pts[1], pts[2], pts[3], r0, r1), HORN, R=9, relief=1.4)
        for t in (0.16, 0.28, 0.4, 0.52, 0.64, 0.76):
            x, y = bez(*pts, t)
            x2, y2 = bez(*pts, min(1, t + 0.02))
            ang = math.atan2(y2 - y, x2 - x) + 1.57
            rr = (r0 + (r1 - r0) * (t ** 0.8)) * 1.05
            line_in(c, idx, HORN, (x - math.cos(ang) * rr, y - math.sin(ang) * rr), (x + math.cos(ang) * rr, y + math.sin(ang) * rr), -3)
        rg = Rng(seed)
        for _ in range(10):
            t = rg.f() * 0.9
            x, y = bez(*pts, t)
            x2, y2 = bez(*pts, min(1, t + 0.1))
            line_in(c, idx, HORN, (x + rg.i(-2, 2), y + rg.i(-2, 2)), (x2, y2), -2)
        for k in range(4):                                                     # heat blistering the tip
            x, y = bez(*pts, 0.82 + k * 0.05)
            blend(c, int(x), int(y), HOTC, 0.6 - k * 0.12)
        bx, by = pts[0]
        paint(c, c_ell(bx, by, 6, 7), IRON, R=5, relief=1.3)
    # beard and moustache of fire (4 steps), drool of magma
    drp = (9, 14, 6, 17)[f]
    dx0 = hx - 7
    for j in range(drp):
        c.set(dx0 + int(math.sin(j * 0.5 + ph) * 0.8), my + 4 + j, FIRE[4 if j % 5 else 5])
    c.set(dx0, my + 4 + drp, FIRE[5]); c.set(dx0, my + 5 + drp, FIRE[4]); c.set(dx0 + 1, my + 4 + drp, FIRE[3])
    for k, (ox, a, L, wd) in enumerate([(-13, 1.95, 36, 8), (-6, 1.7, 50, 9), (2, 1.5, 54, 10), (10, 1.32, 46, 9), (16, 1.12, 32, 7), (-18, 2.25, 28, 7)]):
        flame(c, (hx + ox, my + 5), a + 0.08 * math.sin(ph + k), L + 5 * math.sin(ph + k * 2), wd, seed=30 + k, sway=3 + (k % 2) * 2, ph=ph + k * 0.9, lv=4)
    for sx in (-1, 1):
        flame(c, (hx + sx * 12, my - 1), (0.2 if sx > 0 else 2.95) + 0.1 * math.sin(ph + sx), 24, 5, seed=50 + sx, sway=2, ph=ph + sx, layers=False, lv=4)

    # ---------------------------------------------------------------- the furnace light on the body
    for sx in (-1, 1):
        glow2(c, hx + sx * 11 + 0.5, hy + 4.5, (255, 190, 90), (3, 6, 9), (0.0, 0.2, 0.1))
    glow2(c, hx, my + 8, HOTC, (10, 16, 22, 28), (0.3, 0.18, 0.09, 0.04))
    # floor light: lava bounce on the feet and shins
    for (x, y) in list(range(0)):
        pass
    for i_, p in enumerate(c.px):
        if p[3] and p[0] < 170:
            y = i_ // w
            if y > 236:
                x = i_ % w
                blend(c, x, y, HOTC, 0.34 * (y - 236) / 34.0)
    # bounce light from the hot cores onto neighbouring stone
    hot = set()
    for i_, p in enumerate(c.px):
        if p[3] and p[0] > 225 and p[1] > 90:
            hot.add((i_ % w, i_ // w))
    seen = {}
    for (x, y) in hot:
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                q = (x + dx, y + dy)
                dd = max(abs(dx), abs(dy))
                if dd and (q not in seen or seen[q] > dd):
                    seen[q] = dd
    for (x, y), dd in seen.items():
        if (x, y) in hot:
            continue
        p = c.get(x, y)
        if p[3] and p[0] < 170:
            blend(c, x, y, HOTC, 0.30 if dd == 1 else 0.13)

    # ---------------------------------------------------------------- cool blue rim from the lower right
    src = list(c.px)
    for y in range(h):
        for x in range(w):
            p = src[y * w + x]
            if p[3] == 0 or (p[0] > 50 and p[0] > p[2] * 1.5):
                continue
            rr_ = src[y * w + x + 1][3] == 0 if x + 1 < w else True
            dd_ = src[(y + 1) * w + x][3] == 0 if y + 1 < h else True
            dg_ = (src[(y + 1) * w + x + 1][3] == 0 if (x + 1 < w and y + 1 < h) else True)
            if rr_ or dd_:
                c.px[y * w + x] = tuple(int(p[i] + (RIM[i] - p[i]) * 0.7) for i in range(3)) + (255,)
            elif dg_:
                c.px[y * w + x] = tuple(int(p[i] + (RIM[i] - p[i]) * 0.26) for i in range(3)) + (255,)

    # ---------------------------------------------------------------- heat haze: a halftone aura around the big fires
    near = {}
    for (x, y) in _HZ:
        for dy in range(-5, 6):
            for dx in range(-5, 6):
                d = math.hypot(dx, dy)
                if d <= 5.2:
                    q = (x + dx, y + dy)
                    if q not in near or near[q] > d:
                        near[q] = d
    for (x, y), d in near.items():
        if 0 <= x < w and 0 <= y < h - 12 and c.get(x, y)[3] == 0:
            if d <= 3.0 and (x + y) % 2 == 0:
                c.set(x, y, FIRE[1])
            elif d <= 5.2 and x % 2 == 0 and y % 2 == 0 and (x // 2 + y // 2) % 2 == 0:
                c.set(x, y, FIRE[0])

    # ---------------------------------------------------------------- embers rise, ash drifts down (both loop in four frames)
    rg = Rng(300)
    for k in range(30):
        x0 = rg.i(6, w - 10)
        y0 = rg.i(24, h - 60)
        sp = rg.i(5, 11)
        sw_ = rg.i(2, 5)
        span = 4 * sp
        x = x0 + int(math.sin(ph + k) * sw_)
        y = y0 + ((-sp * f) % span)
        if k % 3 == 2:                                                         # ash, falling
            y = y0 + ((sp * f * 0.6) % (span * 0.6))
            if c.get(x, int(y))[3] == 0 and c.get(x + 1, int(y))[3] == 0:
                c.set(x, int(y), ASH[3]); c.set(x + 1, int(y), ASH[2])
            continue
        hotc = FIRE[4 + (k % 3 == 0)]
        if c.get(x, y)[3] == 0 and c.get(x + 1, y)[3] == 0:
            c.set(x, y, hotc); c.set(x + 1, y, hotc)
            if k % 2 == 0 and c.get(x, y + 1)[3] == 0:
                c.set(x, y + 1, FIRE[2]); c.set(x + 1, y + 1, FIRE[3])
            if k % 4 == 0 and c.get(x, y - 1)[3] == 0:
                c.set(x, y - 1, FIRE[1])

    # ---------------------------------------------------------------- finishing
    src = list(c.px)
    for y in range(h):
        for x in range(w):
            if src[y * w + x][3] and not any(0 <= x + dx < w and 0 <= y + dy < h and src[(y + dy) * w + x + dx][3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c.px[y * w + x] = (0, 0, 0, 0)
    art.outline_sel(c, 0.30)
    _quant(c, 110)
    return c
