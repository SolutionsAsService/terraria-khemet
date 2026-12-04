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


# ------------------------------------------------------------------ the figure
def boss_zeus(frame, w=240, h=270):
    c = Canvas(w, h)
    f = frame % 4
    ph = f * math.pi / 2
    s1, s2 = math.sin(ph), math.cos(ph)
    dy = [0, -1, -2, -1][f]                       # chest breath
    hdy = [0, 0, -1, -1][f]
    rng = random.Random(7 + f * 101)
    glow = set()
    cloud_cells = set()
    cx = 118
    HX, HY = cx, 58 + dy + hdy

    # ---- halo: a crown of lightning behind the head (different arcs each frame)
    Eb = {}
    add_glow(Eb, HX, HY, 58, 0.24)
    for k, a in enumerate(range(-160, -15, 24)):
        ar = math.radians(a + [0, 5, -4, 3][f] * (1 if k % 2 else -1))
        L = 72 + (k * 23 + f * 17) % 38
        bolt(Eb, rng, (HX + math.cos(ar) * 36, HY + math.sin(ar) * 36), (HX + math.cos(ar) * L, HY + math.sin(ar) * L * 1.12), 3.6, 1, 0, 9, 5)
    for side in (-1, 1):                          # the eagle's wings: long fans sweeping out behind the shoulders
        for k in range(3):
            a0 = (150 - k * 17) if side < 0 else (30 + k * 17)
            ar = math.radians(a0 + rng.uniform(-5, 5)) * -1 + 0.0
            tip = (HX + side * (84 + k * 9 + rng.uniform(0, 8)), 110 - k * 24 + rng.uniform(-5, 5))
            bolt(Eb, rng, (HX + side * 40, 104 - k * 3), tip, 3.2, 0, 1, 9, 5)
    apply_energy(c, Eb, glow, core=0.30)

    # ---- back cloud row (behind the throne)
    def puff(cxp, cyp, rp, bias=0.0, tops=True):
        cells = ell(cxp, cyp, rp * 1.12, rp * 0.86)
        top = cyp - rp * 0.86
        def fn(x, y):
            nx, ny = (x + .5 - cxp) / (rp * 1.12), (y + .5 - cyp) / (rp * 0.86)
            nz = math.sqrt(max(0, 1 - nx * nx - ny * ny))
            v = 0.46 + 0.32 * (nx * LX + ny * LY) + 0.14 * nz - 0.22 * clamp((y - cyp) / (rp * 0.86)) + bias
            v += 0.05 * math.sin(x * 0.4 + y * 0.31 + cxp)
            return v
        paint(c, cells, CLOUD, fn, edge=0.07)
        cloud_cells.update(cells)
    cr = random.Random(11)
    for i in range(9):
        x = 4 + i * 29 + cr.randint(-8, 8) + int(3 * math.sin(ph + i * 1.7))
        puff(x, 206 + cr.randint(-4, 16), 26 + cr.randint(0, 14) + int(1.5 * math.sin(ph + i)), -0.06)

    # ---- throne back (marble arch with gold trim and finials)
    back = _mask([(76, 214), (74, 70), (82, 34), (100, 16), (118, 8), (136, 16), (154, 34), (162, 70), (160, 214)])
    paint(c, back, MARB, marble(grad(back, 0.34, 0.50)), 0.10)
    inner = _mask([(88, 214), (87, 72), (93, 42), (106, 26), (118, 20), (130, 26), (143, 42), (149, 72), (148, 214)])
    paint(c, inner, MARB, marble(grad(inner, 0.28, 0.40), 7.0), 0.07)
    trim = [(76, 214), (74, 70), (82, 34), (100, 16), (118, 8), (136, 16), (154, 34), (162, 70), (160, 214)]
    for (xa, ya), (xb, yb) in zip(trim, trim[1:-1]):
        for t in range(0, 13):
            px, py = xa + (xb - xa) * t / 12, ya + (yb - ya) * t / 12
            c.set(px, py, GOLD[5 if px < cx else 3]); c.set(px + 1, py, GOLD[4 if px < cx else 2])
    paint(c, disc(118, 12, 4), GOLD, lambda x, y: 0.55 + 0.4 * ((x - 118) * LX + (y - 12) * LY) / 5, 0.08)
    for gx in (82, 154):                           # gold finials
        paint(c, disc(gx, 33, 4), GOLD, lambda x, y: 0.6 + 0.35 * ((x - gx) * LX + (y - 33) * LY) / 5, 0.08)
    paint(c, ell(118, 30, 3, 4), STORM, lambda x, y: 0.7 + 0.3 * ((x - 118) * LX + (y - 30) * LY) / 5, 0.0)
    c.set(117, 29, STORM[7])

    # ---- hair back mass (wind from the right: it streams to the left)
    sw = [0, 3, 0, -3][f]
    hair = _mask([(HX, HY - 30), (HX - 16, HY - 33), (HX - 32, HY - 44 + sw), (HX - 56, HY - 42 + sw * 2), (HX - 38, HY - 28), (HX - 66, HY - 18 + sw * 2), (HX - 40, HY - 8),
                  (HX - 62, HY + 12 + sw * 2), (HX - 38, HY + 12), (HX - 54, HY + 38 + sw), (HX - 30, HY + 30), (HX - 36, HY + 56), (HX - 18, HY + 36), (HX + 18, HY + 36),
                  (HX + 40, HY + 52 - sw), (HX + 34, HY + 28), (HX + 56, HY + 24 - sw), (HX + 36, HY + 10), (HX + 60, HY - 6 - sw * 2), (HX + 36, HY - 12),
                  (HX + 52, HY - 30 - sw), (HX + 26, HY - 26), (HX + 34, HY - 44 + sw), (HX + 14, HY - 34), (HX + 4, HY - 42 + sw)])
    paint(c, hair, HAIR, strands(HX, HY - 6, 9, 0.35 * (1 + s1 * 0.2), ph, cells=hair), 0.08)

    # ---- throne arms (marble blocks with scroll ends)
    def arm_block(x0, x1, top):
        t = _mask([(x0, top), (x1, top - 4), (x1 + 6, top + 8), (x0 - 6, top + 10)])
        fr = _mask([(x0 - 6, top + 10), (x1 + 6, top + 8), (x1 + 6, top + 62), (x0 - 6, top + 62)])
        paint(c, fr, MARB, marble(lambda x, y: 0.32 + 0.25 * ((x - x0) * LX) / 40.0, x0), 0.06)
        paint(c, t, MARB, lambda x, y: 0.82 + 0.1 * ((x - x0) * LX) / 40.0, 0.04)
        for xx in range(int(x0 - 6), int(x1 + 6)):
            c.set(xx, top + 10, GOLD[5]); c.set(xx, top + 11, GOLD[3]); c.set(xx, top + 12, GOLD[1])
        vx, vy = (x0 - 2 if x0 < cx else x1 + 2), top + 30
        paint(c, disc(vx, vy, 9), GOLD, lambda x, y: 0.5 + 0.42 * ((x - vx) * LX + (y - vy) * LY) / 9.0, 0.08)
        paint(c, disc(vx, vy, 4.5), MARB, lambda x, y: 0.4 + 0.4 * ((x - vx) * LX + (y - vy) * LY) / 5.0, 0.0)
        c.set(vx - 1, vy - 1, MARB[7])
    arm_block(30, 82, 146)
    arm_block(154, 208, 148)

    # ---- the chiton / lap: a flaring robe over the knees
    sway = int(round(2 * s1))
    robe = _mask([(90, 146 + dy), (146, 146 + dy), (168, 172), (196, 206 + sway), (118, 213), (40, 206 - sway), (68, 172)])
    robe_fn = folds(118, 10, 16, ph * 0.5, amp=0.26, k=0.34, cells=robe)
    lk, rk = folds(86, 40, 15, 1.0, 0.28, 0.34, robe), folds(152, 40, 15, 2.0, 0.28, 0.34, robe)
    paint(c, robe, CLOTH, lambda x, y: (lk(x, y) if x < 118 else rk(x, y)) - 0.05 * (1 - clamp((y - 150) / 40)), 0.07)
    # knee highlights give the forms under the cloth
    for kx in (88, 150):
        for (x, y) in ell(kx - 5, 170, 11, 7) & robe:
            p = c.get(x, y)
            c.set(x, y, lerp(p, CLOTH[6], 0.28))
    hem = {(x, y) for (x, y) in _mask([(40, 198 - sway), (196, 198 + sway), (196, 209 + sway), (118, 213), (40, 209 - sway)]) if (x, y) in robe or True}
    paint(c, hem, GOLD, lambda x, y: 0.62 + 0.3 * ((y - 202) * LY) / 6.0 + 0.1 * math.sin(x * 0.7) * 0, 0.0)
    for x in range(44, 194, 10):                   # the meander: a stepped key running along the band
        yb = 200 + int(round((sway if x > 118 else -sway) * (x - 40) / 156.0))
        for (ox, oy) in ((0, 5), (1, 5), (2, 5), (3, 5), (3, 4), (3, 3), (3, 2), (2, 2), (1, 2), (1, 3), (5, 2), (5, 3), (5, 4), (5, 5), (6, 5), (7, 5)):
            c.set(x + ox, yb + oy - 1, GOLD[1])
        for ox in range(0, 8):
            c.set(x + ox, yb, GOLD[6])
    # ---- torso: shoulders, chest, a gold belt
    to = _mask([(102, 84 + dy), (134, 84 + dy), (156, 92 + dy), (168, 106 + dy), (160, 130), (152, 150), (84, 150), (76, 130), (68, 106 + dy), (80, 92 + dy)])
    paint(c, to, CLOTH, folds(118, 0, 18, 0.4, 0.22, 0.34, to, 0.58), 0.08)
    pec = ell(103, 112 + dy, 17, 12) | ell(133, 112 + dy, 17, 12)
    for (x, y) in pec & to:
        c.set(x, y, lerp(c.get(x, y), CLOTH[7], 0.18 if (x + y) % 2 == 0 else 0.1))
    for xx in range(84, 153):                      # shadow under the chest
        c.set(xx, 128 + dy, lerp(c.get(xx, 128 + dy), CLOTH[1], 0.5))
    belt = _mask([(84, 140), (152, 140), (153, 150), (83, 150)])
    paint(c, belt, GOLD, lambda x, y: 0.55 + 0.3 * ((y - 145) * LY) / 5 + (0.15 if (x // 4) % 2 else -0.05), 0.06)
    paint(c, disc(118, 145, 6), GOLD, lambda x, y: 0.6 + 0.4 * ((x - 118) * LX + (y - 145) * LY) / 6, 0.1)
    paint(c, disc(118, 145, 3), STORM, lambda x, y: 0.55 + 0.4 * ((x - 118) * LX + (y - 145) * LY) / 3, 0.0)
    c.set(117, 144, STORM[7])
    # ---- himation: a storm-blue mantle swung across the chest, over the lap and down the throne arm
    mant = _mask([(66, 102 + dy), (92, 86 + dy), (122, 100 + dy), (146, 128), (164, 156), (170, 186), (150, 184), (126, 166), (98, 148), (74, 132), (60, 118 + dy)])
    paint(c, mant, STORM, folds(70, 10, 14, 2.2, 0.26, 0.36, mant, 0.52), 0.08)
    tail = _mask([(54, 146), (88, 150), (96, 172), (92, 208 - sway), (60, 210), (36, 196), (46, 168)])
    paint(c, tail, STORM, folds(70, 60, 11, 0.7, 0.30, 0.36, tail, 0.45), 0.08)
    for (xa, ya), (xb, yb) in (((122, 100 + dy), (146, 128)), ((146, 128), (164, 156)), ((164, 156), (170, 186)), ((170, 186), (150, 184)), ((150, 184), (126, 166))):
        for t in range(0, 17):
            px, py = xa + (xb - xa) * t / 16, ya + (yb - ya) * t / 16
            c.set(px, py, GOLD[4]); c.set(px - 1, py, GOLD[5]); c.set(px + 1, py, GOLD[2])
    paint(c, disc(150, 100 + dy, 6), GOLD, lambda x, y: 0.55 + 0.4 * ((x - 150) * LX + (y - 100 - dy) * LY) / 6, 0.1)   # the brooch
    paint(c, disc(150, 100 + dy, 2.4), STORM, lambda x, y: 0.7, 0.0)
    c.set(149, 99 + dy, STORM[7])

    # ---- left arm (resting), sleeve then forearm and a gripping hand
    e1, wr1 = (62, 130 + dy), (60, 152)
    ar = capsule((82, 100 + dy), e1, 11, 10)
    _c2, _f2 = cyl((82, 100 + dy), e1, 10.5, 0.42, 0.55), folds(70, 60, 14, ph, 0.22, 0.0, None, 0.55)
    paint(c, ar, CLOTH, lambda x, y: 0.62 * _c2(x, y) + 0.5 * (_f2(x, y) - 0.1), 0.07)
    fa = capsule(e1, wr1, 8, 7)
    paint(c, fa, SKIN, cyl(e1, wr1, 7.5), 0.07)
    br = capsule((61, 142), (60, 148), 8.4, 8)
    paint(c, br, GOLD, cyl((61, 142), (60, 148), 8, 0.4, 0.55), 0.06)
    hand = ell(60, 156, 9, 7)
    paint(c, hand, SKIN, grad(hand, 0.35, 0.55), 0.08)
    for xx in (54, 58, 62, 66):
        c.line(xx, 153, xx - 1, 160, SKIN[1])

    # ---- right arm raised, sleeve falling back from the forearm
    sh, el, wr = (154, 100 + dy), (186, 80 + dy), (199, 54 + dy)
    ua = capsule(sh, el, 11, 10)
    _c1, _f1 = cyl(sh, el, 10.5, 0.42, 0.52), folds(sh[0] - 20, sh[1] - 30, 14, ph, 0.22, 0.0, None, 0.55)
    paint(c, ua, CLOTH, lambda x, y: 0.62 * _c1(x, y) + 0.5 * (_f1(x, y) - 0.1), 0.07)
    sl = _mask([(el[0] - 12, el[1] - 4), (el[0] + 12, el[1] - 8), (el[0] + 6, el[1] + 24 + int(2 * s1)), (el[0] - 6, el[1] + 20)])
    paint(c, sl, CLOTH, folds(el[0], el[1] - 6, 8, ph, 0.28, 0.3, sl, 0.5), 0.07)
    fa2 = capsule(el, wr, 8.5, 7)
    paint(c, fa2, SKIN, cyl(el, wr, 8), 0.07)
    br2 = capsule((el[0] + (wr[0] - el[0]) * 0.55, el[1] + (wr[1] - el[1]) * 0.55), (el[0] + (wr[0] - el[0]) * 0.85, el[1] + (wr[1] - el[1]) * 0.85), 8.6, 8)
    paint(c, br2, GOLD, cyl(el, wr, 8.6, 0.4, 0.55), 0.06)
    fist = ell(wr[0] + 2, wr[1] - 6, 9, 9)
    paint(c, fist, SKIN, grad(fist, 0.38, 0.55), 0.08)
    for k in range(3):
        c.line(wr[0] - 4 + k * 4, wr[1] - 10 + k, wr[0] - 3 + k * 4, wr[1] - 1, SKIN[1])
    paint(c, capsule((wr[0] - 12, wr[1] - 2), (wr[0] + 15, wr[1] - 12), 3.2, 3.2), GOLD, cyl((wr[0] - 12, wr[1] - 2), (wr[0] + 15, wr[1] - 12), 3, 0.4, 0.58), 0.0)

    # ---- the head
    face = ell(HX, HY, 17, 21)
    def ffn(x, y):
        nx, ny = (x + .5 - HX) / 17.0, (y + .5 - HY) / 21.0
        v = 0.56 + 0.36 * (nx * LX + ny * LY) + 0.1 * math.sqrt(max(0, 1 - nx * nx - ny * ny)) - 0.06
        if -0.55 < ny < -0.28:
            v -= 0.14 * (1 - abs(ny + 0.42) / 0.14 if abs(ny + 0.42) < 0.14 else 0)     # brow shadow
        return v
    neck = _mask([(HX - 10, HY + 12), (HX + 10, HY + 12), (HX + 14, HY + 36), (HX - 14, HY + 36)])
    paint(c, neck, SKIN, lambda x, y: 0.30 - 0.1 * ((y - HY - 12) / 24.0), 0.0)
    paint(c, face, SKIN, ffn, 0.08)
    for ex in (-1, 1):                             # eye sockets, eyes with a glow falloff
        sx = HX + ex * 7
        paint(c, ell(sx, HY - 2, 5.5, 3.2), SKIN, lambda x, y: 0.28, 0.0)
        for xx in range(-3, 4):
            c.set(sx + xx, HY - 2, BOLT[5] if abs(xx) <= 1 else BOLT[3]); c.set(sx + xx, HY - 1, BOLT[2] if abs(xx) <= 2 else BOLT[1])
        c.set(sx + 4 * ex, HY - 2, BOLT[1]); c.set(sx - 4 * ex, HY - 2, BOLT[1])
        c.set(sx, HY - 3, BOLT[2])
        br_ = _mask([(sx - 6 * ex, HY - 5), (sx + 6 * ex, HY - 8), (sx + 6 * ex, HY - 6), (sx - 5 * ex, HY - 3)])   # a stern, angled brow
        paint(c, br_, HAIR, lambda x, y: 0.58 + 0.2 * ((x - sx) * LX), 0.0)
    nose = _mask([(HX - 2, HY - 2), (HX + 2, HY - 2), (HX + 5, HY + 9), (HX + 3, HY + 11), (HX - 3, HY + 11), (HX - 5, HY + 9)])
    paint(c, nose, SKIN, lambda x, y: 0.62 + 0.3 * ((x - HX) * LX) / 5 - 0.1, 0.0)
    c.set(HX - 3, HY + 10, SKIN[1]); c.set(HX + 3, HY + 10, SKIN[1]); c.set(HX + 5, HY + 6, SKIN[2]); c.set(HX + 5, HY + 7, SKIN[2])
    for k in range(5):
        c.set(HX - 1, HY - 1 + k * 2, SKIN[6])
    # front hair, brow band, laurel
    cap = _mask([(HX - 19, HY - 6), (HX - 21, HY - 20), (HX - 12, HY - 29), (HX, HY - 31), (HX + 12, HY - 29), (HX + 21, HY - 20), (HX + 19, HY - 6), (HX + 12, HY - 14), (HX, HY - 17), (HX - 12, HY - 14)])
    paint(c, cap, HAIR, strands(HX, HY - 14, 10, 0.0, ph, cells=cap, base=0.6), 0.08)
    band = _mask([(HX - 20, HY - 12), (HX - 9, HY - 18), (HX + 9, HY - 18), (HX + 20, HY - 12), (HX + 20, HY - 7), (HX + 9, HY - 13), (HX - 9, HY - 13), (HX - 20, HY - 7)])
    paint(c, band, GOLD, lambda x, y: 0.6 + 0.3 * ((x - HX) * LX) / 20 + 0.1 * ((y - HY) * LY) / 8, 0.05)
    paint(c, disc(HX, HY - 15, 3), STORM, lambda x, y: 0.55 + 0.4 * ((x - HX) * LX + (y - HY + 15) * LY) / 3, 0.0)
    c.set(HX - 1, HY - 16, STORM[7])
    for sd in (-1, 1):
        for k in range(5):
            bx, by = HX + sd * (20 + k * 4.6), HY - 11 - k * 3.4
            lf = capsule((bx, by), (bx + sd * 6, by - 3.5), 2.2, 1.4)
            paint(c, lf, GOLD, lambda x, y: 0.5 + 0.4 * ((x - bx) * LX + (y - by) * LY) / 5 + (0.12 if k % 2 else -0.05), 0.0)
    # moustache and beard
    bs = [0, 3, 1, -3][f]
    beard = _mask([(HX - 18, HY - 2), (HX - 16, HY + 10), (HX - 7, HY + 11), (HX, HY + 13), (HX + 7, HY + 11), (HX + 16, HY + 10), (HX + 18, HY - 2),
                   (HX + 24, HY + 18), (HX + 30, HY + 40), (HX + 26 - bs, HY + 62), (HX + 18 - bs, HY + 76), (HX + 7 - bs, HY + 90), (HX - 2 + bs, HY + 82), (HX - 10 + bs * 2, HY + 92 + bs),
                   (HX - 18 + bs, HY + 74), (HX - 28 + bs, HY + 62), (HX - 32, HY + 40), (HX - 26, HY + 18)])
    paint(c, beard, HAIR, strands(HX, HY - 6, 9, 0.5 * s1 * 0.6 + 0.12, ph, cells=beard, base=0.5), 0.08)
    mou = _mask([(HX - 15, HY + 9), (HX - 5, HY + 6), (HX, HY + 8), (HX + 5, HY + 6), (HX + 15, HY + 9), (HX + 12, HY + 15), (HX + 3, HY + 12), (HX, HY + 14), (HX - 3, HY + 12), (HX - 13, HY + 16)])
    paint(c, mou, HAIR, strands(HX, HY + 4, 8, 0.2, ph, cells=mou, base=0.7), 0.06)
    for xx in range(HX - 3, HX + 4):
        c.set(xx, HY + 13, SKIN[1])
    # cast shadow of the beard on the chest
    for (x, y) in {(a + 5, b + 6) for (a, b) in beard} - beard:
        p = c.get(x, y)
        if p[3] and 80 < y < 160 and (x, y) not in cloud_cells:
            c.set(x, y, lerp(p, (20, 28, 80), 0.45))

    # ---- the thunderbolt: a gold-white grip, a jagged body, crackling arcs
    Ef = {}
    gx, gy = wr[0] + 2, wr[1] - 6
    add_glow(Ef, gx, gy - 16, 22, 0.16)
    top = (gx + 22, 3)
    main = bolt(Ef, rng, (gx + 2, gy - 8), top, 5.0, 2, 0, 7, 8)
    low = bolt(Ef, rng, (gx - 2, gy + 5), (gx - 20, gy + 44), 4.4, 1, 0, 6, 6)
    for k in range(2):                             # forked prongs
        a = math.radians(-65 + k * 38 + rng.uniform(-8, 8) + (f - 1.5) * 4)
        bolt(Ef, rng, (gx, gy - 22), (gx + math.cos(a) * 50, gy - 22 + math.sin(a) * 50), 2.8, 1, 1, 6, 6)
    # lightning arcs from the bolt to the head and into the cloud
    bolt(Ef, rng, (gx - 10, gy - 20), (HX + 34, HY - 18), 2.2, 1, 1, 6, 7)
    Ec = {}
    for k in range(3):
        sx0 = 24 + rng.randint(0, 150)
        bolt(Ec, rng, (sx0, 218 + rng.randint(0, 6)), (sx0 + rng.randint(-36, 36), 262), 2.0, 2, 1, 5, 5)
    bolt(Ec, rng, (gx - 18, gy + 44), (160 + 20 * s1, 232), 2.6, 1, 1, 6, 6)

    # ---- front cloud row (rolls under the hem; lit tops, dark bellies)
    for i in range(8):
        x = 10 + i * 33 + cr.randint(-10, 10) + int(4 * math.sin(ph + i * 2.3))
        puff(x, 246 + cr.randint(-6, 12) + int(2 * math.sin(ph + i * 1.3)), 30 + cr.randint(0, 16) + int(1.5 * math.cos(ph + i)), 0.02)
    for i in range(6):
        x = 28 + i * 40 + cr.randint(-10, 10) + int(3 * math.cos(ph + i))
        puff(x, 233 + cr.randint(-3, 6), 16 + cr.randint(0, 8), 0.12)
    for i in range(8):
        x = 8 + i * 31 + cr.randint(-6, 6) + int(3 * math.sin(ph + i))
        puff(x, 262 + cr.randint(0, 4), 14 + cr.randint(0, 6), -0.06)
    apply_energy(c, Ec, glow, core=0.2, only=cloud_cells)
    apply_energy(c, Ef, glow, core=0.40)
    # blue-white bounce on the cloud tops beside the bolt
    for (x, y) in list(cloud_cells):
        if y > 200 and c.get(x, y - 1)[3] == 0 and 140 < x < 230:
            c.set(x, y, lerp(c.get(x, y), BOLT[3], 0.4))

    # ---- finish: selective outline (skips glow), second cool rim light, tight palette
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
    snap = list(c.px)
    for y in range(c.h):
        for x in range(c.w):
            p = snap[y * c.w + x]
            if p[3] and (x, y) not in glow and 90 < x:
                if (x + 1 < c.w and snap[y * c.w + x + 1][3] == 0) or (y + 1 < c.h and snap[(y + 1) * c.w + x][3] == 0):
                    pass
            if p[3] and (x, y) not in glow:
                r_ = snap[y * c.w + x + 1] if x + 1 < c.w else (0, 0, 0, 0)
                d_ = snap[(y + 1) * c.w + x] if y + 1 < c.h else (0, 0, 0, 0)
                # a pixel just inside the dark outline on the lower right catches the second source
                if p[0] > 40 and (sum(r_[:3]) < 80 or sum(d_[:3]) < 80) and r_[3] and d_[3] and (x + y) % 2 == 0:
                    c.px[y * c.w + x] = lerp(p, RIM, 0.38)
    quantize(c, 110)
    return c
