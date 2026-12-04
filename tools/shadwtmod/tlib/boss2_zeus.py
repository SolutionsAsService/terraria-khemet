"""boss2_zeus: Zeus, King of the Gods, redrawn at Calamity scale (240 x 270).

A seated colossus on a storm cloud: marble throne, white chiton, storm-blue himation, gold meander and laurel, windswept silver hair and beard with
strand shading, one arm raised with a crackling thunderbolt, a crown of lightning behind the head. Eight-tone hue-shifted ramps per material, radial cloth folds,
energy-field lightning (white core, cyan, blue falloff, no alpha), selective outline and a cool second rim light. Deterministic.
"""
import math
import random
from .psprite import Canvas, hexc
from .art import _mask, outline_sel, quantize

# ------------------------------------------------------------------ ramps (deep to high; shadows cool, lights warm)
def _r(*h):
    return [hexc(x) for x in h]

CLOTH = _r("#1f2650", "#323d7a", "#52619e", "#8393c2", "#b3c0de", "#d9e1f0", "#f3f3ec", "#fffbe6")
STORM = _r("#080d2c", "#101b52", "#182c7c", "#2442a6", "#3a62d0", "#6590ea", "#9dbcfb", "#d2e4ff")
GOLD = _r("#2a1808", "#583608", "#8c5a10", "#c08a1c", "#e8b830", "#ffd95a", "#fff0a0", "#fffbd2")
SKIN = _r("#3a2234", "#68403e", "#985e4c", "#c08462", "#dca47a", "#f0c49a", "#ffdcb6", "#fff0d8")
HAIR = _r("#262f58", "#414f80", "#6a7aa6", "#94a4c8", "#bfcce4", "#e0e8f5", "#f5f8ff", "#ffffff")
CLOUD = _r("#0a0e24", "#141a3c", "#212a56", "#344378", "#4e62a0", "#7a92c8", "#aec4ea", "#e2eeff")
MARB = _r("#181e3c", "#2a3560", "#46527e", "#6a7aa4", "#94a4c6", "#bfcbe0", "#e2e9f4", "#f8faff")
BOLT = [hexc(x) for x in ("#2848c8", "#3f78f8", "#74bcff", "#b4e6ff", "#e6f9ff", "#ffffff")]
RIM = (96, 150, 255)

W, H = 240, 270
LX, LY = -0.62, -0.78          # direction toward the key light (upper left)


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


def paint(c, cells, rp, fn, edge=0.10):
    n = len(rp)
    for (x, y) in cells:
        v = fn(x, y)
        if edge:
            if (x, y - 1) not in cells or (x - 1, y) not in cells:
                v += edge
            elif (x, y + 1) not in cells or (x + 1, y) not in cells:
                v -= edge
        c.set(x, y, rp[int(clamp(v, 0, 0.999) * n)])


def grad(cells, k=0.30, base=0.55):
    xs = [p[0] for p in cells]
    ys = [p[1] for p in cells]
    cx, cy = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
    rad = max(4.0, math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2.0)
    return lambda x, y: base + k * ((x - cx) * LX + (y - cy) * LY) / rad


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


def folds(ax, ay, n, ph, amp=0.26, k=0.30, cells=None, base=0.55):
    """Radial cloth folds from an anchor: crease, ridge, wobble; deeper the farther from the anchor."""
    g = grad(cells, k, base) if cells else (lambda x, y: base)

    def f(x, y):
        dx, dy = x + .5 - ax, y + .5 - ay
        d = math.hypot(dx, dy) + 1e-6
        ang = math.atan2(dx, dy) + 0.05 * math.sin(d * 0.07 + ph)
        a = ang * n
        i = int(math.floor(a))
        t = a - i
        amt = amp * clamp(d / 55.0, 0.25, 1.0) * (0.6 + 0.8 * (((i * 2654435761) >> 9) % 100 / 100.0))
        if t < 0.16:
            p = -1.0 + t / 0.16 * 0.4
        elif t < 0.6:
            p = -0.6 + (t - 0.16) / 0.44 * 1.5
        else:
            p = 0.9 - (t - 0.6) / 0.4 * 0.9
        return g(x, y) + amt * p
    return f


def strands(px, py, n, sway, ph, k=0.28, cells=None, base=0.52, ctr=0.0):
    g = grad(cells, k, base) if cells else (lambda x, y: base)

    def f(x, y):
        dx, dy = x + .5 - px, y + .5 - py
        d = math.hypot(dx, dy) + 1e-6
        ang = math.atan2(dx, dy) + sway * (d / 90.0) ** 1.5 + 0.05 * math.sin(d * 0.13 + ph) + ctr
        a = ang * n
        i = int(math.floor(a))
        t = a - i
        hv = ((i * 2654435761) >> 7) % 100 / 100.0
        p = -0.9 if t < 0.14 else (0.5 + hv * 0.8 - abs(t - 0.5) * 3.0 if 0.28 < t < 0.72 else 0.0)
        return g(x, y) + 0.2 * p * (0.6 + 0.8 * hv)
    return f


def marble(base_fn, ox=0.0):
    def f(x, y):
        v = base_fn(x, y)
        s = abs(math.sin((x + ox) * 0.11 + y * 0.06 + 2.2 * math.sin(y * 0.09 + x * 0.03)))
        if s < 0.05:
            v -= 0.22
        elif s < 0.09:
            v += 0.06
        return v
    return f


# ------------------------------------------------------------------ lightning as an energy field
def jag(rng, p0, p1, n, amp):
    pts = [p0]
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    for i in range(1, n):
        t = i / n
        o = rng.uniform(-amp, amp) * (1 if i % 2 else 0.7)
        pts.append((x0 + dx * t + nx * o, y0 + dy * t + ny * o))
    pts.append(p1)
    return pts


def add_path(E, pts, r):
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        dx, dy = xb - xa, yb - ya
        L2 = dx * dx + dy * dy or 1.0
        for y in range(int(min(ya, yb) - r - 1), int(max(ya, yb) + r + 2)):
            for x in range(int(min(xa, xb) - r - 1), int(max(xa, xb) + r + 2)):
                t = clamp(((x + .5 - xa) * dx + (y + .5 - ya) * dy) / L2)
                d = math.hypot(x + .5 - (xa + dx * t), y + .5 - (ya + dy * t))
                i = 1.0 - d / r
                if i > E.get((x, y), 0):
                    E[(x, y)] = i


def add_glow(E, cx, cy, r, peak):
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            d = math.hypot(x + .5 - cx, y + .5 - cy)
            i = peak * (1 - d / r)
            if i > E.get((x, y), 0):
                E[(x, y)] = i


def bolt(E, rng, p0, p1, r, branches=2, depth=0, seg=7, amp=7):
    ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    pts = jag(rng, p0, p1, max(3, int(ln / seg)), amp)
    add_path(E, pts, r)
    if depth < 2:
        for _ in range(branches):
            k = rng.randint(1, len(pts) - 2)
            bx, by = pts[k]
            a = math.atan2(p1[1] - p0[1], p1[0] - p0[0]) + rng.uniform(0.5, 1.1) * rng.choice((-1, 1))
            L = ln * rng.uniform(0.25, 0.4)
            bolt(E, rng, (bx, by), (bx + math.cos(a) * L, by + math.sin(a) * L), r * 0.62, 1 if depth == 0 else 0, depth + 1, seg, amp * 0.7)
    return pts


BAYER = ((0.0, 0.5), (0.75, 0.25))


def tone_of(i, x, y):
    if i > 0.80:
        return BOLT[5]
    if i > 0.62:
        return BOLT[4]
    if i > 0.46:
        return BOLT[3]
    if i > 0.30:
        return BOLT[2]
    if i > 0.17:
        return BOLT[1]
    if i > 0.06 and BAYER[y & 1][x & 1] < (i - 0.06) / 0.11 * 0.9:
        return BOLT[0]
    return None


def apply_energy(c, E, glow, core=0.46, only=None, floor=0.0):
    for (x, y), i in E.items():
        if not (0 <= x < c.w and 0 <= y < c.h) or i < floor:
            continue
        if only is not None and (x, y) not in only:
            continue
        t = tone_of(i, x, y)
        if t is None:
            continue
        empty = c.px[y * c.w + x][3] == 0
        if empty or i > core:
            c.set(x, y, t)
            if empty and i < 0.7:
                glow.add((x, y))




# ================================================================== second pass helpers (new; the helpers above stay as hel imports them)
import bisect

CLOUD2 = _r("#120c2c", "#221a48", "#363c78", "#506aa8", "#7c9cd4", "#aeccf0", "#dcefff", "#fbfdff")
EAGLE = _r("#1a1024", "#2f1c36", "#4b2c42", "#6d4048", "#92604e", "#b98262", "#dcaa80", "#f8dcb0")
GLOWC = [hexc(x) for x in ("#0b1450", "#142a8a", "#2648c6")]
BAY4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
DARKP = hexc("#0a1038")


def fast_quant(c, n=110):
    """Median cut over the distinct colours (weighted), nearest-colour lookup cached: ~100x faster than art.quantize."""
    cnt = {}
    for p in c.px:
        if p[3] > 0:
            k = p[:3]
            cnt[k] = cnt.get(k, 0) + 1
    if len(cnt) <= n:
        return
    boxes = [list(cnt.items())]
    while len(boxes) < n:
        boxes.sort(key=lambda b: -sum(w for _, w in b) * (len(b) > 1))
        b = boxes.pop(0)
        if len(b) < 2:
            boxes.append(b)
            break
        ch = max(range(3), key=lambda i: max(q[0][i] for q in b) - min(q[0][i] for q in b))
        b.sort(key=lambda q: q[0][ch])
        tot = sum(w for _, w in b)
        acc, m = 0, 1
        for j, (_, w) in enumerate(b):
            acc += w
            if acc * 2 >= tot:
                m = max(1, min(len(b) - 1, j + 1))
                break
        boxes += [b[:m], b[m:]]
    pal = []
    for b in boxes:
        if b:
            tw = sum(w for _, w in b)
            pal.append(tuple(sum(q[0][i] * q[1] for q in b) // tw for i in range(3)))
    cache = {}
    for i, p in enumerate(c.px):
        if p[3] > 0:
            k = p[:3]
            if k not in cache:
                cache[k] = min(pal, key=lambda q: (q[0] - k[0]) ** 2 + (q[1] - k[1]) ** 2 + (q[2] - k[2]) ** 2) + (255,)
            c.px[i] = cache[k]


def make_locks(seed, n):
    r = random.Random(seed)
    ws = [r.uniform(0.45, 1.6) for _ in range(n)]
    tot = sum(ws)
    b = [-math.pi]
    for w in ws:
        b.append(b[-1] + w / tot * 2 * math.pi)
    return b, [r.random() for _ in range(n)]


def locks(px, py, lk, sway, ph, cells, k=0.28, base=0.52, wob=0.05):
    """Hair in irregular locks: contrast fades when a lock is narrower than ~5 px, so no moire at 1x."""
    bd, hs = lk
    g = grad(cells, k, base)
    last = len(bd) - 2

    def f(x, y):
        dx, dy = x + .5 - px, y + .5 - py
        d = math.hypot(dx, dy) + 1e-6
        ang = math.atan2(dx, dy) + sway * (d / 90.0) ** 1.5 + wob * math.sin(d * 0.11 + ph + dx * 0.02)
        ang = (ang + math.pi) % (2 * math.pi) - math.pi
        i = min(last, max(0, bisect.bisect_right(bd, ang) - 1))
        lo, hi = bd[i], bd[i + 1]
        t = (ang - lo) / (hi - lo)
        wpx = (hi - lo) * d
        hv = hs[i]
        amp = 0.27 * clamp(wpx / 6.5, 0.12, 1.0)
        if t < 0.14:
            p = -1.0
        elif t < 0.58:
            p = -0.3 + (t - 0.14) / 0.44 * 1.3
        else:
            p = 1.0 - (t - 0.58) / 0.42 * 1.25
        return g(x, y) + amp * p * (0.75 + 0.5 * hv) + (hv - 0.5) * 0.15
    return f


def zig(rng, p0, p1, amp, lvl):
    if lvl == 0:
        return [p0, p1]
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    o = rng.uniform(-amp, amp)
    m = ((x0 + x1) / 2 + nx * o, (y0 + y1) / 2 + ny * o)
    return zig(rng, p0, m, amp * 0.56, lvl - 1)[:-1] + zig(rng, m, p1, amp * 0.56, lvl - 1)


def add_taper(E, pts, r0, r1, peak=1.3, gain=1.0):
    n = len(pts) - 1
    for s, ((xa, ya), (xb, yb)) in enumerate(zip(pts, pts[1:])):
        ra = r0 + (r1 - r0) * s / n
        rb = r0 + (r1 - r0) * (s + 1) / n
        rm = max(ra, rb)
        dx, dy = xb - xa, yb - ya
        L2 = dx * dx + dy * dy or 1.0
        for y in range(int(min(ya, yb) - rm - 1), int(max(ya, yb) + rm + 2)):
            for x in range(int(min(xa, xb) - rm - 1), int(max(xa, xb) + rm + 2)):
                t = clamp(((x + .5 - xa) * dx + (y + .5 - ya) * dy) / L2)
                d = math.hypot(x + .5 - (xa + dx * t), y + .5 - (ya + dy * t))
                r = ra + (rb - ra) * t
                i = min(1.0, peak * (1.0 - d / r)) * gain if d < r else 0.0
                if i > E.get((x, y), 0):
                    E[(x, y)] = i


def bolt2(E, rng, p0, p1, r0, r1, depth=0, lvl=4, amp=None, branches=3, glow=3.0, gpeak=0.27):
    ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    pts = zig(rng, p0, p1, amp if amp is not None else ln * 0.16, lvl)
    if glow and depth < 2:
        add_taper(E, pts, r0 * glow, r1 * glow, 1.0, gpeak)
    add_taper(E, pts, r0, r1)
    if depth < 3 and ln > 14:
        base = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        for _ in range(branches):
            k = rng.randint(1, max(1, len(pts) - 3))
            bx, by = pts[k]
            a = base + rng.uniform(0.35, 0.85) * rng.choice((-1, 1))
            L = ln * rng.uniform(0.28, 0.5) * (1.0 - 0.15 * depth)
            fr = k / len(pts)
            rr = (r0 + (r1 - r0) * fr)
            bolt2(E, rng, (bx, by), (bx + math.cos(a) * L, by + math.sin(a) * L), max(1.2, rr * 0.62), 0.9, depth + 1,
                  max(2, lvl - 1), None, 1 if depth == 0 else 0, glow, gpeak)
    return pts


def apply_energy2(c, E, glow, core=0.30, only=None):
    w, h = c.w, c.h
    for (x, y), i in E.items():
        if not (0 <= x < w and 0 <= y < h) or i < 0.03:
            continue
        if only is not None and (x, y) not in only:
            continue
        idx = y * w + x
        p = c.px[idx]
        empty = p[3] == 0
        if i >= 0.30 and (empty or i > core):
            c.px[idx] = tone_of(i, x, y) or BOLT[1]
            if empty:
                glow.add((x, y))
        elif empty:
            v = i / 0.30 * 3.0
            k = int(v)
            fr = v - k
            j = k - 1 + (1 if BAY4[y & 3][x & 3] / 16.0 < fr else 0)
            if 0 <= j < 3:
                c.px[idx] = GLOWC[j]
                glow.add((x, y))
        else:
            c.px[idx] = lerp(p, BOLT[3], clamp(i * 1.5, 0, 0.7))


def meander_along(c, pts, pat, cols, off=0.0, flip=1, phase=0):
    """A key pattern laid along a polyline: pat rows of chars (b bright, f field, d dark, e edge hi, l edge lo), the rows stepping along the normal."""
    s = 0.0
    seg = []
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya)
        if L > 0:
            seg.append((xa, ya, (xb - xa) / L, (yb - ya) / L, L, s))
        s += L
    wd = len(pat[0])
    for (xa, ya, ux, uy, L, s0) in seg:
        nx, ny = -uy * flip, ux * flip
        for t in range(int(L) + 1):
            col = (int(s0 + t) + phase) % wd
            bx, by = xa + ux * t, ya + uy * t
            for r, row in enumerate(pat):
                ch = row[col]
                if ch != '.':
                    c.set(int(round(bx + nx * (r + off))), int(round(by + ny * (r + off))), cols[ch])


KEY = ("bbbbbbbbbb", "bffffffffb", "bfbbbbbbfb", "bfbffffbfb", "bfbfbbfbfb", "ffbfbbfbff")
KEYC = {'b': GOLD[6], 'f': GOLD[2], 'd': GOLD[1], 'e': GOLD[5], 'l': GOLD[1]}
KEY2 = ("eeeeeeeeee", "bbbbbbbbbb", "bfffffbffb", "bfbbbfbfbb", "llllllllll")
KEY2C = {'b': GOLD[6], 'f': GOLD[3], 'd': GOLD[1], 'e': GOLD[5], 'l': GOLD[1]}


def feather(c, p0, p1, r0, r1, ramp, shift=0.0):
    cells = capsule(p0, p1, r0, r1)
    f = cyl(p0, p1, max(r0, r1) * 1.1, 0.42, 0.5 + shift)
    xs0, ys0 = p0
    xs1, ys1 = p1
    ln = math.hypot(xs1 - xs0, ys1 - ys0) or 1.0
    def fn(x, y):
        t = clamp(((x - xs0) * (xs1 - xs0) + (y - ys0) * (ys1 - ys0)) / (ln * ln))
        return f(x, y) - 0.12 * t * t + 0.1 * (1 - t) * 0.5
    paint(c, cells, ramp, fn, 0.12)
    c.line(int(xs0 + (xs1 - xs0) * 0.15), int(ys0 + (ys1 - ys0) * 0.15), int(xs1 - (xs1 - xs0) * 0.1), int(ys1 - (ys1 - ys0) * 0.1), ramp[min(7, int((0.5 + shift) * 8) + 2)])


def draw_eagle(c, ex, ey, f):
    flap = [0, -3, -5, -2][f]
    for k in range(4):                              # tail
        a = math.radians(62 + k * 11)
        tip = (ex + 6 + math.cos(a) * (22 - k * 1.5), ey - 10 + math.sin(a) * (22 - k * 1.5))
        feather(c, (ex + 5, ey - 14), tip, 3.2, 2.0, EAGLE, -0.12 + 0.05 * k)
    # far wing: primaries fan up and to the right (lifts with the flap)
    S = (ex + 6, ey - 31)
    for rowi, (scale, shade, rr) in enumerate(((1.0, -0.2, 4.4), (0.62, -0.08, 4.4), (0.34, 0.06, 4.0))):
        for k in range(8):
            ang = math.radians(-78 + k * 12.5 + flap * 1.6)
            L = (34 - abs(k - 3) * 1.4) * scale
            st = (S[0] + math.cos(ang) * 4, S[1] + math.sin(ang) * 4)
            tip = (S[0] + math.cos(ang) * L, S[1] + math.sin(ang) * L)
            feather(c, st, tip, rr, rr * 0.4, EAGLE, shade + 0.04 * ((k * 5 + rowi) % 3))
    paint(c, ell(S[0] + 1, S[1], 8, 7), EAGLE, lambda x, y: 0.42 + 0.3 * ((x - S[0]) * LX + (y - S[1]) * LY) / 8, 0.1)
    body = capsule((ex + 4, ey - 12), (ex - 4, ey - 34), 10.5, 9)
    bf = cyl((ex + 4, ey - 12), (ex - 4, ey - 34), 10.5, 0.5, 0.36)
    paint(c, body, EAGLE, lambda x, y: bf(x, y) + (0.07 if ((x + ((y // 3) % 2) * 3) % 6 < 2 and y % 3 == 0) else 0) - 0.12 * clamp((y - ey + 24) / 16), 0.1)
    for (x, y) in ell(ex - 3, ey - 30, 7, 6) & body:                      # pale breast
        c.set(x, y, lerp(c.get(x, y), EAGLE[7], 0.22))
    for xs, ys, ln in ((ex + 2, ey - 28, 14), (ex + 6, ey - 26, 13), (ex + 9, ey - 22, 10)):   # folded wing edge
        c.line(xs, ys, xs - 1, ys + ln, EAGLE[1])
    # legs and talons on the arm
    paint(c, capsule((ex, ey - 12), (ex - 2, ey - 2), 3.4, 2.8), GOLD, cyl((ex, ey - 12), (ex - 2, ey - 2), 3.4, 0.4, 0.55), 0.06)
    paint(c, capsule((ex + 6, ey - 12), (ex + 5, ey - 2), 3.2, 2.6), GOLD, cyl((ex + 6, ey - 12), (ex + 5, ey - 2), 3.2, 0.4, 0.5), 0.06)
    for tx in (ex - 2, ex + 5):
        for k, (a, b) in enumerate(((-6, 3), (0, 4), (5, 2))):
            c.line(tx, ey - 2, tx + a, ey + b - 1, GOLD[3])
            c.set(tx + a, ey + b - 1, EAGLE[0])
    # head: white, hooked gold beak, a hard brow over an amber eye
    hx, hy = ex - 9, ey - 42
    paint(c, capsule((ex - 3, ey - 36), (hx, hy + 4), 6.5, 5.5), HAIR, cyl((ex - 3, ey - 36), (hx, hy + 4), 6, 0.4, 0.6), 0.06)
    hd = disc(hx, hy, 7.2)
    paint(c, hd, HAIR, lambda x, y: 0.62 + 0.34 * ((x - hx) * LX + (y - hy) * LY) / 7.2, 0.08)
    beak = _mask([(hx - 5, hy - 2), (hx - 12, hy + 1), (hx - 15, hy + 6), (hx - 13, hy + 9), (hx - 11, hy + 5), (hx - 6, hy + 5), (hx - 3, hy + 3)])
    paint(c, beak, GOLD, lambda x, y: 0.62 + 0.3 * ((x - hx) * LX + (y - hy) * LY) / 9.0 - 0.1 * (y > hy + 3), 0.06)
    c.set(hx - 14, hy + 8, EAGLE[0]); c.set(hx - 13, hy + 9, EAGLE[0])
    c.line(hx - 6, hy + 4, hx - 11, hy + 4, EAGLE[1])
    c.line(hx - 7, hy - 3, hx - 1, hy - 1, EAGLE[1]); c.line(hx - 7, hy - 4, hx - 1, hy - 2, EAGLE[2])
    c.set(hx - 4, hy, GOLD[6]); c.set(hx - 3, hy, GOLD[7]); c.set(hx - 4, hy + 1, GOLD[4])
    for k in range(4):                              # ruffled nape feathers
        c.line(hx + 3 + k, hy + 4, hx + 6 + k, hy + 9 + k, HAIR[2 + k % 2])


def cloud_lobe(c, cells_acc, cxp, cyp, r, top, bot, bias=0.0, ramp=CLOUD2, sq=0.9):
    rx, ry = r * 1.1, r * sq
    cells = ell(cxp, cyp, rx, ry)
    span = max(bot - top, 1.0)
    w, h = c.w, c.h
    for (x, y) in cells:
        if not (0 <= x < w and 0 <= y < h):
            continue
        nx, ny = (x + .5 - cxp) / rx, (y + .5 - cyp) / ry
        nz = math.sqrt(max(0.0, 1 - nx * nx - ny * ny))
        v = 0.5 + 0.30 * (nx * LX + ny * LY) + 0.12 * nz - 0.56 * clamp((y - top) / span) + bias
        v += 0.04 * math.sin(x * 0.45 + y * 0.3 + cxp)
        edge = (x - 1, y) not in cells or (x + 1, y) not in cells or (x, y - 1) not in cells or (x, y + 1) not in cells
        if edge:
            over = c.px[y * w + x][3] != 0
            if over:
                v = v - 0.2 if ny < -0.15 else v
            else:
                v += 0.12 if ny < 0 else -0.06
        c.px[y * w + x] = ramp[int(clamp(v, 0, 0.999) * 8)]
    cells_acc.update(cells)


def cloud_bank(c, cells_acc, lobes, top, bot, ramp=CLOUD2, lift=0.0):
    """Cumulus as a height field (max of domes): lit by the slope, so creases fall where billows meet; dark bellies, bright tops."""
    H = {}
    for (cxp, cyp, r) in lobes:
        rx, ry = r * 1.1, r * 0.9
        for (x, y) in ell(cxp, cyp, rx, ry):
            nx, ny = (x + .5 - cxp) / rx, (y + .5 - cyp) / ry
            z = math.sqrt(max(0.0, 1 - nx * nx - ny * ny)) * r * 0.9
            if z > H.get((x, y), -1):
                H[(x, y)] = z
    span = max(bot - top, 1.0)
    ln = math.sqrt(0.5 ** 2 + 0.62 ** 2 + 0.6 ** 2)
    lx, ly, lz = -0.5 / ln * (-LX / 0.62) * 0.62, -0.62 / ln, 0.6 / ln
    lx, ly = LX * 0.8 / ln, LY * 0.8 / ln
    w, h = c.w, c.h
    for (x, y), z in H.items():
        if not (0 <= x < w and 0 <= y < h):
            continue
        gx = (H.get((x + 1, y), 0.0) - H.get((x - 1, y), 0.0)) * 0.5
        gy = (H.get((x, y + 1), 0.0) - H.get((x, y - 1), 0.0)) * 0.5
        gx = clamp(gx * 0.6, -1.8, 1.8)
        gy = clamp(gy * 0.6, -1.8, 1.8)
        nn = math.sqrt(gx * gx + gy * gy + 1.0)
        lam = (-gx * lx - gy * ly + lz) / nn
        v = 0.26 + 0.62 * clamp(lam, 0, 1.1) - 0.5 * clamp((y - top) / span) + 0.05 * z / 10.0 + lift
        if (x - 1, y) not in H or (x, y - 1) not in H:
            if c.px[y * w + x][3] == 0:
                v += 0.12
        c.px[y * w + x] = ramp[int(clamp(v, 0, 0.999) * 8)]
    cells_acc.update(H.keys())


def tuft(pts, seed, amp=3.2):
    """Break a straight polygon into wind-torn locks: each edge gets a kinked midpoint and a pointed tip."""
    r = random.Random(seed)
    out = []
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        out.append((x0, y0))
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1.0
        if L > 9:
            nx, ny = -dy / L, dx / L
            for t in (0.33, 0.68):
                o = r.uniform(-amp, amp) * min(1.5, L / 18.0)
                out.append((x0 + dx * t + nx * o, y0 + dy * t + ny * o))
    return _mask(out)


def hem_y(x, sway):
    return 203 + 4.0 * math.sin(x * 0.055 + 0.6) + 2.5 * math.sin(x * 0.13 + 1.0) + sway * (x - 118) / 80.0


# ------------------------------------------------------------------ the figure (second pass)
def boss_zeus(frame, w=240, h=270):
    c = Canvas(w, h)
    f = frame % 4
    ph = f * math.pi / 2
    s1, s2 = math.sin(ph), math.cos(ph)
    dy = [0, -1, -2, -1][f]
    hdy = [0, 0, -1, -1][f]
    rng = random.Random(7 + f * 101)
    glow = set()
    cloud_cells = set()
    cx = 118
    HX, HY = 108, 62 + dy + hdy              # head leans forward and to the left
    wr = (206, 50 + dy)

    # ---- halo: a crown of branching bolts behind the head (fixed roots, flickering paths)
    Eb = {}
    add_taper(Eb, [(HX, HY), (HX + 1, HY)], 54, 54, 1.0, 0.20)
    roots = [(-170, 78), (-146, 96), (-120, 70), (-96, 100), (-72, 84), (-50, 66), (-20, 52), (178, 40)]
    for k, (a, L) in enumerate(roots):
        ar = math.radians(a)
        r0 = (4.4, 3.2, 5.0, 3.6, 4.2, 3.0, 3.8, 2.8)[k]
        bolt2(Eb, rng, (HX + math.cos(ar) * 34, HY + math.sin(ar) * 30), (HX + math.cos(ar) * L + 2 * (f - 1.5), HY + math.sin(ar) * L * 1.05), r0, 1.2, 0, 4, None, 3, 2.8, 0.25)
    for side in (-1, 1):                          # long arcs sweeping out behind the shoulders
        for k in range(2):
            tip = (HX + side * (92 + k * 12), 104 - k * 30 + rng.uniform(-4, 4))
            bolt2(Eb, rng, (HX + side * 44, 100 - k * 4), tip, 3.6, 1.2, 1, 4, None, 2, 2.6, 0.22)
    apply_energy2(c, Eb, glow, core=0.30)

    # ---- back cloud: flank towers and the rear row
    bl = []
    for tx, base, hgt, flip in ((18, 236, 82, 1), (226, 236, 96, -1)):
        for j in range(7):
            yy = base - j * hgt / 6.5
            r = 27 - j * 2.2
            xx = tx + flip * (math.sin(j * 1.9 + ph * flip * 0.5) * 4 - j * 1.5)
            bl.append((xx - 8 * flip, yy + 3, r))
            bl.append((xx + 9 * flip, yy - 3, r * 0.8))
    cr = random.Random(11)
    for i in range(9):
        x = 6 + i * 28 + cr.randint(-5, 5) + int(2.5 * math.sin(ph + i * 1.7))
        bl.append((x, 214 + cr.randint(-5, 6), 22 + cr.randint(0, 8) + int(1.2 * math.sin(ph + i))))
    cloud_bank(c, cloud_cells, bl, 130, 250, lift=0.02)

    # ---- throne back (marble arch, gold trim, carved fluting and a rosette)
    back = _mask([(76, 214), (74, 70), (82, 34), (100, 16), (118, 8), (136, 16), (154, 34), (162, 70), (160, 214)])
    paint(c, back, MARB, marble(grad(back, 0.34, 0.50)), 0.10)
    inner = _mask([(88, 214), (87, 72), (93, 42), (106, 26), (118, 20), (130, 26), (143, 42), (149, 72), (148, 214)])
    paint(c, inner, MARB, marble(grad(inner, 0.28, 0.40), 7.0), 0.07)
    for xx in (78, 81, 84, 152, 155, 158):         # fluted pilasters
        for yy in range(66, 214):
            if (xx, yy) in back and (xx, yy) not in inner:
                c.set(xx, yy, lerp(c.get(xx, yy), MARB[1], 0.55 if xx % 3 == 0 else 0.25))
    for xx in range(88, 150, 6):                   # carved meander frieze under the arch
        for (ox, oy) in ((0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (2, 2), (1, 2), (1, 3), (1, 4), (2, 4), (3, 4), (4, 4), (5, 4), (5, 3), (5, 2), (5, 1), (5, 0)):
            if (xx + ox, 60 + oy) in inner:
                c.set(xx + ox, 60 + oy, MARB[1] if ox < 4 else MARB[2]); c.set(xx + ox, 61 + oy, MARB[6]) if (xx + ox, 61 + oy) in inner and oy == 0 else None
    trim = [(76, 214), (74, 70), (82, 34), (100, 16), (118, 8), (136, 16), (154, 34), (162, 70), (160, 214)]
    for (xa, ya), (xb, yb) in zip(trim, trim[1:-1]):
        for t in range(0, 13):
            px, py = xa + (xb - xa) * t / 12, ya + (yb - ya) * t / 12
            c.set(px, py, GOLD[5 if px < cx else 3]); c.set(px + 1, py, GOLD[4 if px < cx else 2])
    paint(c, disc(118, 12, 4), GOLD, lambda x, y: 0.55 + 0.4 * ((x - 118) * LX + (y - 12) * LY) / 5, 0.08)
    for gx in (82, 154):
        paint(c, disc(gx, 33, 4), GOLD, lambda x, y: 0.6 + 0.35 * ((x - gx) * LX + (y - 33) * LY) / 5, 0.08)
    paint(c, ell(118, 30, 3, 4), STORM, lambda x, y: 0.7 + 0.3 * ((x - 118) * LX + (y - 30) * LY) / 5, 0.0)
    c.set(117, 29, STORM[7])

    # ---- hair back mass (the wind streams it to the left): irregular locks
    sw = [0, 3, 0, -3][f]
    hair_pts = ([(HX, HY - 30), (HX - 16, HY - 33), (HX - 32, HY - 44 + sw), (HX - 58, HY - 44 + sw * 2), (HX - 40, HY - 28), (HX - 70, HY - 20 + sw * 2), (HX - 42, HY - 8),
                  (HX - 66, HY + 12 + sw * 2), (HX - 38, HY + 12), (HX - 56, HY + 38 + sw), (HX - 30, HY + 30), (HX - 36, HY + 56), (HX - 18, HY + 36), (HX + 18, HY + 36),
                  (HX + 40, HY + 52 - sw), (HX + 34, HY + 28), (HX + 56, HY + 24 - sw), (HX + 36, HY + 10), (HX + 60, HY - 6 - sw * 2), (HX + 36, HY - 12),
                  (HX + 52, HY - 30 - sw), (HX + 26, HY - 26), (HX + 34, HY - 44 + sw), (HX + 14, HY - 34), (HX + 4, HY - 42 + sw)])
    hair = tuft(hair_pts, 5)
    LKH, LKB, LKM = make_locks(3, 40), make_locks(5, 58), make_locks(9, 30)
    paint(c, hair, HAIR, locks(HX, HY - 6, LKH, 0.35 * (1 + s1 * 0.2), ph, hair), 0.08)

    # ---- throne arms: fluted marble blocks, a gold meander band, cool light from the bolt on the right
    def arm_block(x0, x1, top, right):
        t = _mask([(x0, top), (x1, top - 4), (x1 + 6, top + 8), (x0 - 6, top + 10)])
        fr = _mask([(x0 - 6, top + 10), (x1 + 6, top + 8), (x1 + 6, top + 66), (x0 - 6, top + 66)])
        def ffn(x, y):
            v = 0.34 + 0.22 * (-(x - x0) / 46.0) - 0.12 * clamp((y - top - 14) / 50.0)
            if right:
                v += 0.34 * clamp((x - x0 - 8) / 48.0) * (1 - clamp((y - top - 10) / 40.0) * 0.6)   # cool light from the bolt
            fl = (x - x0) % 7
            if fl == 0:
                v -= 0.2
            elif fl == 1:
                v += 0.12
            return v
        paint(c, fr, MARB, marble(ffn, x0), 0.06)
        paint(c, t, MARB, lambda x, y: 0.86 + 0.08 * ((x - x0) * LX) / 40.0, 0.04)
        for xx in range(int(x0 - 6), int(x1 + 6)):
            c.set(xx, top + 10, GOLD[5]); c.set(xx, top + 11, GOLD[3]); c.set(xx, top + 12, GOLD[1])
        meander_along(c, [(x0 - 6, top + 13), (x1 + 6, top + 13)], KEY2, KEY2C)
        vx, vy = (x0 - 2 if x0 < cx else x1 + 2), top + 36
        paint(c, disc(vx, vy, 9), GOLD, lambda x, y: 0.5 + 0.42 * ((x - vx) * LX + (y - vy) * LY) / 9.0, 0.08)
        paint(c, disc(vx, vy, 4.5), MARB, lambda x, y: 0.4 + 0.4 * ((x - vx) * LX + (y - vy) * LY) / 5.0, 0.0)
        c.set(vx - 1, vy - 1, MARB[7])
        for yy in range(top + 20, top + 66):          # a gold border down the front corner, rim-lit
            c.set(x1 + 5, yy, GOLD[3]); c.set(x1 + 4, yy, GOLD[5] if right else GOLD[2])
    arm_block(30, 82, 146, False)
    arm_block(154, 208, 148, True)

    # ---- the eagle of Zeus, perched on the right arm
    draw_eagle(c, 194, 150, f)

    # ---- chiton / lap with a wavy hem; folds, knee forms
    sway = 2.0 * s1
    hp = [(x, hem_y(x, sway)) for x in range(196, 39, -4)]
    robe = _mask([(90, 146 + dy), (146, 146 + dy), (168, 172), (196, 206)] + hp + [(40, 206), (68, 172)])
    lk, rk = folds(86, 40, 15, 1.0, 0.28, 0.34, robe), folds(152, 40, 15, 2.0, 0.28, 0.34, robe)
    paint(c, robe, CLOTH, lambda x, y: (lk(x, y) if x < 118 else rk(x, y)) - 0.05 * (1 - clamp((y - 150) / 40)) - 0.1 * clamp((y - 196) / 14), 0.07)
    for kx in (88, 150):
        for (x, y) in ell(kx - 5, 170, 11, 7) & robe:
            c.set(x, y, lerp(c.get(x, y), CLOTH[6], 0.28))
    for x in range(40, 197):                       # hem band: the meander follows the wave of the cloth
        yh = int(round(hem_y(x, sway)))
        for r, ch in enumerate(KEY[::-1] if False else KEY):
            pass
    band = []
    for x in range(40, 197):
        yh = int(round(hem_y(x, sway)))
        for r in range(8):
            band.append((x, yh - 7 + r))
    bs = set(band)
    paint(c, bs, GOLD, lambda x, y: 0.55, 0.0)
    for x in range(40, 197):
        yh = int(round(hem_y(x, sway)))
        c.set(x, yh - 7, GOLD[5]); c.set(x, yh, GOLD[1])
        for r in range(6):
            ch = KEY[r][(x - 40) % 10]
            c.set(x, yh - 6 + r, KEYC[ch] if ch != 'b' else GOLD[6 if (x // 3 + r) % 5 else 5])
    # ---- torso
    to = _mask([(98, 86 + dy), (132, 86 + dy), (156, 92 + dy), (168, 106 + dy), (160, 130), (152, 150), (84, 150), (76, 130), (66, 108 + dy), (78, 94 + dy)])
    paint(c, to, CLOTH, folds(112, 0, 18, 0.4, 0.22, 0.34, to, 0.58), 0.08)
    pec = ell(100, 114 + dy, 17, 12) | ell(130, 114 + dy, 17, 12)
    for (x, y) in pec & to:
        c.set(x, y, lerp(c.get(x, y), CLOTH[7], 0.18 if (x + y) % 2 == 0 else 0.1))
    for xx in range(84, 153):
        c.set(xx, 128 + dy, lerp(c.get(xx, 128 + dy), CLOTH[1], 0.5))
    belt = _mask([(84, 140), (152, 140), (153, 150), (83, 150)])
    paint(c, belt, GOLD, lambda x, y: 0.55 + 0.3 * ((y - 145) * LY) / 5 + (0.15 if (x // 4) % 2 else -0.05), 0.06)
    paint(c, disc(118, 145, 6), GOLD, lambda x, y: 0.6 + 0.4 * ((x - 118) * LX + (y - 145) * LY) / 6, 0.1)
    paint(c, disc(118, 145, 3), STORM, lambda x, y: 0.55 + 0.4 * ((x - 118) * LX + (y - 145) * LY) / 3, 0.0)
    c.set(117, 144, STORM[7])
    # ---- himation with a meander border that runs down its edge
    mant = _mask([(62, 106 + dy), (92, 88 + dy), (122, 100 + dy), (146, 128), (164, 156), (170, 186), (150, 184), (126, 166), (98, 148), (74, 132), (58, 120 + dy)])
    paint(c, mant, STORM, folds(66, 8, 14, 2.2, 0.28, 0.36, mant, 0.52), 0.08)
    tail = _mask([(54, 146), (88, 150), (96, 172), (92, 208), (60, 210), (36, 198), (46, 168)])
    paint(c, tail, STORM, folds(70, 60, 11, 0.7, 0.32, 0.36, tail, 0.45), 0.08)
    edge = [(122, 100 + dy), (146, 128), (164, 156), (170, 186), (150, 184), (126, 166)]
    meander_along(c, edge[:5], KEY2, KEY2C, off=-3.0, flip=1)
    for (xa, ya), (xb, yb) in zip(edge, edge[1:]):
        pass
    paint(c, disc(150, 100 + dy, 6), GOLD, lambda x, y: 0.55 + 0.4 * ((x - 150) * LX + (y - 100 - dy) * LY) / 6, 0.1)
    paint(c, disc(150, 100 + dy, 2.4), STORM, lambda x, y: 0.7, 0.0)
    c.set(149, 99 + dy, STORM[7])

    # ---- left arm: a hanging sleeve, a heavy forearm and a fist clamped on the throne
    e1, wr1 = (60, 132 + dy), (58, 154)
    ar = capsule((82, 100 + dy), e1, 11, 10)
    _c2, _f2 = cyl((82, 100 + dy), e1, 10.5, 0.42, 0.55), folds(70, 60, 14, ph, 0.22, 0.0, None, 0.55)
    paint(c, ar, CLOTH, lambda x, y: 0.62 * _c2(x, y) + 0.5 * (_f2(x, y) - 0.1), 0.07)
    fa = capsule(e1, wr1, 8, 7)
    paint(c, fa, SKIN, lambda x, y: cyl(e1, wr1, 7.5)(x, y) + (0.06 if (y // 3) % 2 and abs(x - 56) < 3 else 0), 0.07)
    br = capsule((59, 142), (58, 149), 8.6, 8.2)
    paint(c, br, GOLD, cyl((59, 142), (58, 149), 8.2, 0.4, 0.55), 0.06)
    for yy in (144, 147):
        for xx in range(51, 66):
            if (xx, yy) in br:
                c.set(xx, yy, GOLD[1] if yy == 147 else GOLD[6])
    hand = ell(58, 157, 9.5, 7.5)
    paint(c, hand, SKIN, grad(hand, 0.35, 0.55), 0.08)
    for k, xx in enumerate((52, 56, 60, 64)):
        c.line(xx, 154, xx - 1, 161, SKIN[1]); c.line(xx + 1, 154, xx, 160, SKIN[6])
    # ---- right arm raised and cocked: a wide drape sleeve from the shoulder to the elbow, bare muscled forearm, bracer, gripping fist
    sh, el = (154, 98 + dy), (192, 76 + dy)
    ua = capsule(sh, el, 11, 10)
    _c1, _f1 = cyl(sh, el, 10.5, 0.42, 0.52), folds(sh[0] - 20, sh[1] - 30, 14, ph, 0.24, 0.0, None, 0.55)
    paint(c, ua, CLOTH, lambda x, y: 0.62 * _c1(x, y) + 0.5 * (_f1(x, y) - 0.1), 0.07)
    fa2 = capsule(el, wr, 8.8, 7.2)
    _cf = cyl(el, wr, 8.2, 0.46, 0.5)
    paint(c, fa2, SKIN, lambda x, y: _cf(x, y) + (0.07 if abs(((x - el[0]) * (wr[1] - el[1]) - (y - el[1]) * (wr[0] - el[0])) / 27.0 + 2.5) < 1.1 else 0), 0.07)
    bx0 = (el[0] + (wr[0] - el[0]) * 0.52, el[1] + (wr[1] - el[1]) * 0.52)
    bx1 = (el[0] + (wr[0] - el[0]) * 0.86, el[1] + (wr[1] - el[1]) * 0.86)
    br2 = capsule(bx0, bx1, 9.0, 8.4)
    paint(c, br2, GOLD, cyl(bx0, bx1, 9.0, 0.4, 0.55), 0.06)
    c.line(int(bx0[0]) - 8, int(bx0[1]) + 2, int(bx0[0]) + 8, int(bx0[1]) - 4, GOLD[7])
    c.line(int(bx1[0]) - 8, int(bx1[1]) + 3, int(bx1[0]) + 8, int(bx1[1]) - 3, GOLD[1])
    sl = [(el[0] - 16, el[1] - 6), (el[0] + 4, el[1] - 14), (el[0] + 18, el[1] - 6), (el[0] + 20, el[1] + 14), (el[0] + 13, el[1] + 22 + int(2 * s1)), (el[0] + 7, el[1] + 12),
          (el[0] + 1, el[1] + 26 + int(2 * s2)), (el[0] - 5, el[1] + 12), (el[0] - 12, el[1] + 20 - int(2 * s1)), (el[0] - 16, el[1] + 10)]
    slm = _mask(sl)
    paint(c, slm, CLOTH, folds(el[0] + 2, el[1] - 16, 9, ph, 0.3, 0.3, slm, 0.5), 0.07)
    meander_along(c, [(el[0] - 12, el[1] + 20 - int(2 * s1)), (el[0] - 5, el[1] + 12), (el[0] + 1, el[1] + 26 + int(2 * s2)), (el[0] + 7, el[1] + 12), (el[0] + 13, el[1] + 22 + int(2 * s1))], KEY2, KEY2C, off=-5.0, flip=1)
    fist = ell(wr[0] + 1, wr[1] - 5, 9.5, 8.5)
    paint(c, fist, SKIN, grad(fist, 0.38, 0.56), 0.08)
    for k in range(4):
        fx = wr[0] - 6 + k * 4
        paint(c, disc(fx, wr[1] - 8, 2.7), SKIN, lambda x, y: 0.62 + 0.3 * ((x - fx) * LX + (y - wr[1] + 8) * LY) / 3.0, 0.06)
        c.set(fx - 1, wr[1] - 9, SKIN[7]); c.set(fx, wr[1] - 5, SKIN[1]); c.set(fx + 1, wr[1] - 5, SKIN[1])
    paint(c, capsule((wr[0] - 8, wr[1] - 2), (wr[0] - 2, wr[1] - 12), 2.8, 2.2), SKIN, cyl((wr[0] - 8, wr[1] - 2), (wr[0] - 2, wr[1] - 12), 2.8, 0.5, 0.6), 0.05)

    # ---- the head: broad brow, hollow cheeks, hooked nose, glowing eyes, a stern drawn mouth
    face = _mask([(HX - 18, HY - 14), (HX, HY - 20), (HX + 18, HY - 14), (HX + 20, HY - 2), (HX + 17, HY + 10), (HX + 9, HY + 21), (HX, HY + 24), (HX - 9, HY + 21), (HX - 17, HY + 10), (HX - 20, HY - 2)])

    def ffn(x, y):
        nx, ny = (x + .5 - HX) / 19.0, (y + .5 - HY) / 22.0
        v = 0.58 + 0.34 * (nx * LX + ny * LY) + 0.1 * math.sqrt(max(0, 1 - nx * nx - ny * ny)) - 0.05
        if -0.5 < ny < -0.1:
            v -= 0.12 * (1 - abs(ny + 0.3) / 0.2) if abs(ny + 0.3) < 0.2 else 0     # brow shadow
        if 0.2 < ny < 0.6 and 0.45 < abs(nx) < 0.9:
            v -= 0.12                                                                # hollow cheek
        if -0.1 < ny < 0.25 and 0.45 < abs(nx) < 0.85:
            v += 0.08                                                                # cheekbone
        return v
    neck = _mask([(HX - 10, HY + 12), (HX + 10, HY + 12), (HX + 16, HY + 38), (HX - 14, HY + 38)])
    paint(c, neck, SKIN, lambda x, y: 0.30 - 0.1 * ((y - HY - 12) / 24.0), 0.0)
    paint(c, face, SKIN, ffn, 0.08)
    for yy in (HY - 15, HY - 12):                  # forehead lines
        for xx in range(HX - 9, HX + 10):
            if abs(xx - HX) > 2 and (xx + yy) % 3:
                c.set(xx, yy, lerp(c.get(xx, yy), SKIN[2], 0.6))
    for ex in (-1, 1):
        sx = HX + ex * 8
        paint(c, ell(sx, HY - 2, 6, 3.2), SKIN, lambda x, y: 0.2, 0.0)
        for (x, y) in ell(sx, HY - 1, 9, 6) & face:
            if c.get(x, y) in SKIN:
                c.set(x, y, lerp(c.get(x, y), BOLT[2], 0.2))
        for xx in range(-4, 5):
            yo = 1 if -xx * ex >= 2 else 0              # inner corner dropped: a scowl
            core = abs(xx) <= 1
            c.set(sx + xx, HY - 2 + yo, BOLT[5] if core else (BOLT[3] if abs(xx) <= 3 else BOLT[1]))
            c.set(sx + xx, HY - 1 + yo, BOLT[2] if abs(xx) <= 2 else SKIN[0])
            c.set(sx + xx, HY - 3 + yo, SKIN[0])
        c.set(HX - ex, HY - 6, SKIN[0]); c.set(HX - ex, HY - 7, SKIN[1])
        brw = _mask([(sx - 7 * ex, HY - 8), (sx + 8 * ex, HY - 12), (sx + 10 * ex, HY - 8), (sx + 6 * ex, HY - 5), (sx - 6 * ex, HY - 2), (sx - 8 * ex, HY - 4)])
        paint(c, brw, HAIR, lambda x, y: 0.3 + 0.22 * ((x - sx) * LX + (y - HY + 8) * LY) / 8.0, 0.0)
        for xx in range(-5, 7):
            c.set(sx + xx * ex, HY - 4 + (1 if xx < -2 else 0), SKIN[0])
    nose = _mask([(HX - 2, HY - 3), (HX + 2, HY - 3), (HX + 5, HY + 8), (HX + 3, HY + 11), (HX - 3, HY + 11), (HX - 5, HY + 8)])
    paint(c, nose, SKIN, lambda x, y: 0.62 + 0.3 * ((x - HX) * LX) / 5 - 0.1, 0.0)
    c.set(HX - 3, HY + 10, SKIN[1]); c.set(HX + 3, HY + 10, SKIN[1]); c.set(HX + 5, HY + 6, SKIN[2]); c.set(HX + 5, HY + 7, SKIN[2])
    for k in range(5):
        c.set(HX - 1, HY - 1 + k * 2, SKIN[6])
    cap = _mask([(HX - 20, HY - 7), (HX - 22, HY - 20), (HX - 12, HY - 29), (HX, HY - 31), (HX + 12, HY - 29), (HX + 22, HY - 20), (HX + 20, HY - 7), (HX + 12, HY - 14), (HX, HY - 17), (HX - 12, HY - 14)])
    paint(c, cap, HAIR, locks(HX, HY - 18, LKH, 0.0, ph, cap, base=0.62), 0.08)
    band = _mask([(HX - 21, HY - 13), (HX - 9, HY - 19), (HX + 9, HY - 19), (HX + 21, HY - 13), (HX + 21, HY - 8), (HX + 9, HY - 14), (HX - 9, HY - 14), (HX - 21, HY - 8)])
    paint(c, band, GOLD, lambda x, y: 0.6 + 0.3 * ((x - HX) * LX) / 20 + 0.1 * ((y - HY) * LY) / 8, 0.05)
    paint(c, disc(HX, HY - 16, 3), STORM, lambda x, y: 0.55 + 0.4 * ((x - HX) * LX + (y - HY + 16) * LY) / 3, 0.0)
    c.set(HX - 1, HY - 17, STORM[7])
    for sd in (-1, 1):
        for k in range(5):
            bx, by = HX + sd * (21 + k * 4.6), HY - 12 - k * 3.4
            lf = capsule((bx, by), (bx + sd * 6, by - 3.5), 2.2, 1.4)
            paint(c, lf, GOLD, lambda x, y: 0.5 + 0.4 * ((x - bx) * LX + (y - by) * LY) / 5 + (0.12 if k % 2 else -0.05), 0.0)
    bsw = [0, 3, 1, -3][f]
    beard = _mask([(HX - 19, HY - 2), (HX - 17, HY + 10), (HX - 7, HY + 11), (HX, HY + 13), (HX + 7, HY + 11), (HX + 17, HY + 10), (HX + 19, HY - 2),
                   (HX + 25, HY + 18), (HX + 31, HY + 40), (HX + 27 - bsw, HY + 62), (HX + 19 - bsw, HY + 76), (HX + 8 - bsw, HY + 92), (HX - 1 + bsw, HY + 82), (HX - 10 + bsw * 2, HY + 94 + bsw),
                   (HX - 18 + bsw, HY + 74), (HX - 29 + bsw, HY + 62), (HX - 33, HY + 40), (HX - 27, HY + 18)])
    paint(c, beard, HAIR, locks(HX, HY - 8, LKB, 0.5 * s1 * 0.6 + 0.12, ph, beard, base=0.5), 0.08)
    mou = _mask([(HX - 17, HY + 7), (HX - 5, HY + 5), (HX, HY + 7), (HX + 5, HY + 5), (HX + 17, HY + 7), (HX + 15, HY + 15), (HX + 6, HY + 12), (HX, HY + 14), (HX - 6, HY + 12), (HX - 15, HY + 17)])
    paint(c, mou, HAIR, locks(HX, HY + 2, LKM, 0.2, ph, mou, base=0.7), 0.06)
    for xx in range(HX - 4, HX + 5):               # the mouth: a hard dark line pulled down at the corners
        c.set(xx, HY + 14, SKIN[0])
    c.set(HX - 5, HY + 15, SKIN[0]); c.set(HX + 5, HY + 15, SKIN[0])
    for (x, y) in {(a + 5, b + 6) for (a, b) in beard} - beard:
        p = c.get(x, y)
        if p[3] and 80 < y < 160 and (x, y) not in cloud_cells:
            c.set(x, y, lerp(p, (20, 28, 80), 0.45))

    # ---- the thunderbolt: separated from the hair by a dark pocket, a bright core, thick branching forks
    Ef = {}
    gx, gy = wr[0] + 1, wr[1] - 6
    top = (gx + 18, 4)
    trunk_pts = zig(random.Random(40 + f), (gx + 1, gy - 8), top, 7.5, 4)
    Ed = {}
    add_taper(Ed, trunk_pts, 11, 7, 1.0)
    for (x, y), i in Ed.items():
        if 0 <= x < w and 0 <= y < gy - 8 and c.px[y * w + x][3] != 0 and (x, y) not in cloud_cells:
            c.px[y * w + x] = DARKP
    add_taper(Ef, trunk_pts, 8.0, 3.4, 1.0, 0.27) if False else None
    add_taper(Ef, trunk_pts, 22, 12, 1.0, 0.26)
    add_taper(Ef, trunk_pts, 6.2, 2.8)
    rb = random.Random(90 + f)
    for k in (3, 6, 10):                              # thick forks off the trunk, flickering
        bx, by = trunk_pts[k]
        a = math.atan2(top[1] - gy, top[0] - gx) + (-1 if k % 2 else 1) * rb.uniform(0.55, 0.95)
        L = rb.uniform(26, 38)
        bolt2(Ef, rb, (bx, by), (bx + math.cos(a) * L, by + math.sin(a) * L), 3.4, 1.0, 1, 3, None, 1, 2.8, 0.25)
    bolt2(Ef, rb, (gx - 2, gy + 4), (gx - 4, gy + 26), 3.6, 1.4, 1, 3, 3.0, 1, 2.6, 0.25)   # the lower tip through the fist
    bolt2(Ef, rb, (gx - 6, gy - 14), (HX + 36, HY - 14), 2.4, 1.0, 1, 4, None, 1, 2.8, 0.22)  # an arc across to the crown
    bolt2(Ef, rb, (gx + 4, gy + 12), (232 - 6 * s1, 128), 2.8, 1.0, 1, 4, None, 2, 2.6, 0.24)  # an arc to the eagle's wing
    Ec = {}
    for k in range(3):
        sx0 = 30 + rng.randint(0, 150)
        bolt2(Ec, rng, (sx0, 222 + rng.randint(0, 6)), (sx0 + rng.randint(-36, 36), 262), 2.2, 1.0, 1, 3, None, 2, 2.4, 0.2)
    bolt2(Ec, rng, (gx - 12, 140), (170 + 20 * s1, 238), 3.0, 1.2, 1, 4, None, 2, 2.4, 0.2)

    # ---- front clouds: billowing rows, lit tops, plum bellies
    fl = []
    for i in range(7):
        x = 2 + i * 36 + cr.randint(-6, 6) + int(3.5 * math.sin(ph + i * 2.3))
        yc = 244 + cr.randint(-5, 6) + int(2 * math.sin(ph + i * 1.3))
        rr = 31 + cr.randint(0, 9) + int(1.5 * math.cos(ph + i))
        fl.append((x, yc, rr))
        for j in range(3):
            ang = math.radians(-150 + j * 55 + cr.randint(-8, 8))
            fl.append((x + math.cos(ang) * rr * 0.92, yc + math.sin(ang) * rr * 0.75, 11 + cr.randint(0, 6)))
    for i in range(8):
        x = 10 + i * 32 + cr.randint(-8, 8) + int(4 * math.cos(ph + i))
        fl.append((x, 266 + cr.randint(-1, 4), 22 + cr.randint(0, 8)))
    for i in range(26):
        fl.append((cr.randint(0, 240), 232 + cr.randint(-2, 16), 8 + cr.randint(0, 6)))
    cloud_bank(c, cloud_cells, fl, 206, 285, lift=-0.04)
    apply_energy2(c, Ec, glow, core=0.2, only=cloud_cells)
    apply_energy2(c, Ef, glow, core=0.36)

    # ---- finish: selective outline (skips glow), a solid cool rim on the right and under edges, tight palette
    solid = [p[3] != 0 for p in c.px]
    snap0 = list(c.px)
    for y in range(c.h - 1):
        for x in range(c.w - 1):
            if solid[y * w + x] and (x, y) not in glow and (x, y) not in cloud_cells and x > 96:
                if (not solid[y * w + x + 1]) or (not solid[(y + 1) * w + x] and x > 125):
                    p = snap0[y * w + x]
                    c.px[y * w + x] = lerp(p, RIM, 0.5 if x > 140 else 0.32)
                elif x > 150 and not solid[y * w + x + 2] if x + 2 < w else False:
                    c.px[y * w + x] = lerp(snap0[y * w + x], RIM, 0.2)
    snap = list(c.px)
    for y in range(c.h):
        for x in range(c.w):
            if snap[y * c.w + x][3] == 0:
                best = None
                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + ddx, y + ddy
                    if 0 <= nx < c.w and 0 <= ny < c.h and snap[ny * c.w + nx][3] and (nx, ny) not in glow:
                        n = snap[ny * c.w + nx]
                        if best is None or sum(n[:3]) < sum(best[:3]):
                            best = n
                if best is not None and (x, y) not in glow:
                    c.px[y * c.w + x] = (int(best[0] * .30), int(best[1] * .30), int(best[2] * .36 + 8), 255)
    fast_quant(c, 110)
    return c
