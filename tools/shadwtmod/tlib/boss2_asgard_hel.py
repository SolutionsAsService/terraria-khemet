"""boss2_asgard_hel: Hel, Queen of Niflheim, second pass (210 x 270).

A split goddess on a bone-and-ice throne: a high back with a halo of giant ribs, skull-topped ice pillars, crystal shards and a stepped skull base.
Left half living (pale, a frozen tear, violet-and-silver embroidered gown, wind-torn black hair with violet highlights), right half dead
(skull with a glowing socket and bared teeth, ribcage, bone-grey shroud with long tatters). A big bone scythe with a frozen-blue edge,
a soul flame in the living hand, and swirling soul vapour with ghostly skull-faces in it (dithered, no alpha). Cold blue rim light on every right edge.
Self-contained (helpers copied, no import of another boss file). Deterministic; looped by 3-fold symmetric vapour and 4-step motion.
"""
import math
import random
from .psprite import Canvas, hexc
from .art import _mask


def _r(*h):
    return [hexc(x) for x in h]

SK = _r("#2e2440", "#52405e", "#7e6683", "#a98fa4", "#cdb5bd", "#e6d4d6", "#f6ece8", "#fffaf2")
GOWN = _r("#0c0818", "#1c1236", "#2e1f58", "#463282", "#6448a8", "#8466c8", "#a98ae0", "#d0b8f4")
SILV = _r("#1c1c2c", "#3a3c54", "#60647e", "#8e94ae", "#b8bed4", "#dde2ee", "#f2f5fc", "#ffffff")
BONE = _r("#1e1a22", "#3a323a", "#625a58", "#8e8478", "#b8ac98", "#d8ceb6", "#eee6d2", "#fffaea")
TBONE = _r("#0c0e1a", "#1a2034", "#2c3650", "#46526c", "#6a7690", "#929cb0", "#bcc4d2", "#e2e8f0")   # throne bone, cold and dark so the figure reads
ROT = _r("#0c1014", "#1c262a", "#303e40", "#4a5a58", "#687874", "#8a9a92", "#aab8ac", "#c8d4c4")
SHROUD = _r("#14141e", "#262836", "#40445a", "#62667e", "#868aa2", "#aab0c4", "#cdd2e0", "#eaeef6")
HAIR = _r("#04030a", "#0c0a1a", "#18142e", "#282248", "#3c3468", "#564a8c", "#7a6cb0", "#b4aae4")
ICE = _r("#0a1a40", "#12306a", "#1c4c98", "#2e72c8", "#4aa0e8", "#80ccff", "#c0eeff", "#f4ffff")
FROST = _r("#0a1226", "#121e3e", "#1c3260", "#2c4a82", "#4468a0", "#6c92c4", "#a0c4e6", "#d8f0ff")
GLOW = _r("#2a2c90", "#2e5ad0", "#4aa0f0", "#90d4ff", "#d0f4ff", "#ffffff")
MIST = _r("#17306a", "#2858ae", "#5a9ce0", "#aadcff")
RIM = (120, 180, 255)
BAY = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
W, H = 210, 270
CX = 105
LX, LY = -0.62, -0.78


# ------------------------------------------------------------------ helpers (own copies)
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


def hh(a, b=0):
    return ((a * 73856093) ^ (b * 19349663) ^ 0x5bd1e995) * 2654435761 >> 8 & 0xFFFF


def cloth(ax, ay, n, ph, amp, cells, base=0.5, k=0.3, warp=0.18):
    """Folds that radiate from a body anchor, bend with distance, vary in width and depth, with a broad second scale for volume."""
    g = grad(cells, k, base)

    def f(x, y):
        dx, dy = x + .5 - ax, y + .5 - ay
        d = math.hypot(dx, dy) + 1e-6
        ang = math.atan2(dx, dy)
        ang += warp * math.sin(d * 0.037 + ph * 0.6 + ang * 2.0) + 0.05 * math.sin(d * 0.12 + 3 * ang)
        a = ang * n
        i = int(math.floor(a))
        t = a - i
        hv = (hh(i) % 100) / 100.0
        pk = 0.30 + 0.35 * hv
        p = math.sin(math.pi * clamp(t / pk if t < pk else 1.0 - (t - pk) / (1 - pk))) * 1.4 - 0.5
        if t < 0.07 and hv > 0.35:
            p = -1.3
        broad = math.sin(ang * 1.7 * 3 + ph * 0.3 + d * 0.015)
        return g(x, y) + amp * clamp(d / 60.0, 0.3, 1.1) * (p * (0.55 + 0.9 * hv)) + 0.07 * broad
    return f


def bez(p0, p1, p2, n):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in [i / float(n) for i in range(n + 1)]]


def lock(c, p0, p1, p2, r0, rp, base, k=0.30, taper=1.0, hl=None, rmin=0.5):
    """A tapering rounded lock/spike along a bezier: lit on the upper-left side, optional highlight streak. Painted root to tip."""
    ln = math.hypot(p2[0] - p0[0], p2[1] - p0[1]) + math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(6, int(ln / 1.1))
    pts = bez(p0, p1, p2, n)
    nr = len(rp)
    for i, (x, y) in enumerate(pts):
        t = i / float(n)
        r = max(rmin, r0 * (1 - t ** taper * 0.96))
        a, b = pts[max(0, i - 1)], pts[min(n, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        tl = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / tl, tx / tl
        if nx * LX + ny * LY < 0:
            nx, ny = -nx, -ny
        for yy in range(int(y - r - 1), int(y + r + 2)):
            for xx in range(int(x - r - 1), int(x + r + 2)):
                dx, dy = xx + .5 - x, yy + .5 - y
                if dx * dx + dy * dy <= r * r:
                    u = (dx * nx + dy * ny) / r
                    v = base + k * u + 0.10 * math.sqrt(max(0.0, 1 - u * u)) - 0.04 + 0.05 * (t - 0.5)
                    c.set(xx, yy, rp[int(clamp(v, 0, 0.999) * nr)])
        if hl is not None and r > 1.8 and (i % 6) < 3:
            c.set(x + nx * r * 0.42, y + ny * r * 0.42, rp[hl])


def line_cells(pts, r):
    cells = set()
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        n = int(max(abs(xb - xa), abs(yb - ya))) + 1
        for k in range(n + 1):
            cells |= disc(xa + (xb - xa) * k / n, ya + (yb - ya) * k / n, r)
    return cells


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


def gtone(i, x, y):
    if i > 0.80:
        return GLOW[5]
    if i > 0.62:
        return GLOW[4]
    if i > 0.46:
        return GLOW[3]
    if i > 0.30:
        return GLOW[2]
    if i > 0.17:
        return GLOW[1]
    if i > 0.06 and BAY[y & 3][x & 3] / 16.0 < (i - 0.06) / 0.11:
        return GLOW[0]
    return None


def apply_energy(c, M, E, core=0.46):
    for (x, y), i in E.items():
        if not (0 <= x < c.w and 0 <= y < c.h):
            continue
        t = gtone(i, x, y)
        if t is None:
            continue
        empty = c.px[y * c.w + x][3] == 0
        if empty or i > core:
            c.set(x, y, t)
            M[(x, y)] = t


def quantize_fast(c, n):
    cnt = {}
    for p in c.px:
        if p[3]:
            cnt[p[:3]] = cnt.get(p[:3], 0) + 1
    if len(cnt) <= n:
        return
    boxes = [list(cnt.items())]
    while len(boxes) < n:
        boxes.sort(key=lambda b: -(len(b) > 1) * sum(w for _, w in b) * (1 + max(max(q[0][i] for q in b) - min(q[0][i] for q in b) for i in range(3)) / 255.0))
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
        tw = sum(w for _, w in b)
        pal.append(tuple(sum(q[0][i] * q[1] for q in b) // tw for i in range(3)))
    mp = {k: min(pal, key=lambda q: (q[0] - k[0]) ** 2 + (q[1] - k[1]) ** 2 + (q[2] - k[2]) ** 2) for k in cnt}
    for i, p in enumerate(c.px):
        if p[3]:
            c.px[i] = mp[p[:3]] + (255,)


# ------------------------------------------------------------------ vapour, ghosts
def mist(c, M, cx, cy, rx, ry, off, amp, ymin=0, ymax=H, cut=0.0, seed=0.0):
    """Swirling vapour: three-fold symmetric spiral bands plus finer polar waves, 4 dithered levels. Fully periodic in `off`."""
    for y in range(max(0, ymin), min(H, ymax)):
        ny = (y + .5 - cy) / ry
        if abs(ny) > 1.15:
            continue
        for x in range(max(0, int(cx - rx * 1.15)), min(W, int(cx + rx * 1.15) + 1)):
            nx = (x + .5 - cx) / rx
            r = math.hypot(nx, ny)
            if r > 1.12:
                continue
            th = math.atan2(ny, nx) + off
            v = (1.0 * math.sin(3 * th - 6.5 * r + seed) + 0.35 * math.sin(6 * th + 10 * r + 1.3 + seed) + 0.25 * math.sin(9 * th - 15 * r + 0.4)
                 + 0.12 * math.sin(12 * th + 22 * r + seed))
            s = 0.5 + 0.42 * v
            e = clamp((1.12 - r) / 0.45) * clamp((r - 0.12) / 0.25)
            q = s * e * amp * 4.6 - cut + (BAY[y & 3][x & 3] / 16.0 - 0.47) * 1.1
            lv = int(q)
            if lv >= 1:
                col = MIST[min(lv, 4) - 1]
                if c.px[y * c.w + x][3] == 0:
                    c.set(x, y, col)
                    M[(x, y)] = col


def ghost(c, M, gx, gy, f, k, sc=1.0):
    """A ghostly skull-face in vapour: 3 colour steps for the face, hollow eyes and an open wailing mouth, a dithered tail."""
    bob = 2.2 * math.sin(f * math.pi / 2 + k * 1.3)
    gx, gy = gx, gy + bob
    sw = 3.0 * math.sin(f * math.pi / 2 + k * 2.1)
    E = {}
    add_path(E, [(gx, gy + 6 * sc), (gx + sw * 0.6, gy + 14 * sc), (gx - sw, gy + 24 * sc), (gx + sw * 0.8, gy + 34 * sc)], 4.6 * sc)
    for (x, y), i in E.items():
        if 0 <= x < W and 0 <= y < H:
            yy = (y - gy) / (34.0 * sc)
            q = i * 3.0 * (1 - clamp(yy)) * 1.3 + (BAY[y & 3][x & 3] / 16.0 - 0.5) * 0.9
            if q >= 1.0 and c.px[y * W + x][3] == 0:
                col = MIST[min(int(q), 3) - 0] if int(q) < 4 else MIST[3]
                col = MIST[min(int(q), 3)] if q < 3.0 else MIST[3]
                c.set(x, y, col)
                M[(x, y)] = col
    face = ell(gx, gy, 6.4 * sc, 7.4 * sc) | _mask([(gx - 4 * sc, gy + 4 * sc), (gx + 4 * sc, gy + 4 * sc), (gx + 3 * sc, gy + 9 * sc), (gx - 3 * sc, gy + 9 * sc)])
    for (x, y) in face:
        nx, ny = (x + .5 - gx) / (6.4 * sc), (y + .5 - gy) / (7.4 * sc)
        v = 0.62 + 0.34 * (nx * LX + ny * LY)
        col = ICE[7] if v > 0.8 else (ICE[6] if v > 0.52 else ICE[5])
        c.set(x, y, col)
        M[(x, y)] = col
    for ex in (-1, 1):                                   # hollow eyes, a little tilted
        for (a, b) in ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (1, 3)):
            xx, yy = gx + ex * 3.4 * sc - 1 + a, gy - 3 * sc + b - (1 if ex > 0 else 0)
            c.set(xx, yy, ICE[0]); M[(int(xx), int(yy))] = ICE[0]
        c.set(gx + ex * 5.6 * sc, gy + 2 * sc, ICE[3]); M[(int(gx + ex * 5.6 * sc), int(gy + 2 * sc))] = ICE[3]
    for (a, b) in ((0, 3), (-1, 4), (1, 4)):             # nose hole
        c.set(gx + a, gy + b * sc * 0.9, ICE[2]); M[(int(gx + a), int(gy + b * sc * 0.9))] = ICE[2]
    mo = ell(gx, gy + 7 * sc, 2.6 * sc, 3.0 * sc)        # open mouth
    for (x, y) in mo:
        c.set(x, y, ICE[0]); M[(x, y)] = ICE[0]
    for x in range(int(gx - 2), int(gx + 2)):
        c.set(x, gy + 5 * sc, ICE[7]); M[(x, int(gy + 5 * sc))] = ICE[7]


# ------------------------------------------------------------------ throne
def throne_back(c):
    rb = random.Random(9)
    # halo disc behind the head, banded and cracked
    hx, hy = CX, 66
    for (x, y) in disc(hx, hy, 50):
        d = math.hypot(x + .5 - hx, y + .5 - hy)
        v = 0.30 + 0.20 * (1 - d / 50.0) + (0.08 if int(d) % 9 < 2 else 0) - (0.2 if abs(math.sin(math.atan2(y - hy, x - hx) * 7 + d * 0.15)) < 0.05 else 0)
        c.set(x, y, FROST[int(clamp(v, 0, .99) * 8)])
    dd = disc(hx, hy, 50)
    for (x, y) in dd:                                     # ring edge
        if math.hypot(x + .5 - hx, y + .5 - hy) > 48.5:
            c.set(x, y, FROST[5] if (x < hx) else FROST[3])
    # rib-halo: great curved bones sweeping out like the cage of a giant
    for k in range(-3, 4):
        a = math.radians(-90 + k * 25)
        ln = 44 + 10 * (1 - abs(k) / 4.0) - (k % 2) * 6
        p0 = (hx + math.cos(a) * 46, hy + math.sin(a) * 40)
        p2 = (hx + math.cos(a + 0.25 * (1 if k >= 0 else -1)) * (46 + ln * 0.9), hy + math.sin(a + 0.1) * (40 + ln * 0.8))
        p1 = (hx + math.cos(a) * (46 + ln * 0.6) - math.sin(a) * 6 * (1 if k >= 0 else -1), hy + math.sin(a) * (40 + ln * 0.55))
        lock(c, p0, p1, p2, 5.0, TBONE, 0.62, 0.30, 1.4, hl=6)
    # side pillars: bone and ice drums topped by skulls
    for px_, w in ((38, 8.5), (170, 8.0)):
        body = _mask([(px_ - w, 84), (px_ + w, 84), (px_ + w + 3, 245), (px_ - w - 3, 245)])
        paint(c, body, TBONE, lambda x, y, px_=px_, w=w: 0.45 + 0.30 * (x - px_) * LX / w + (0.12 if (y // 15) % 2 == 0 else -0.04) + (0.1 if abs(math.sin(x * 0.4 + y * 0.2)) < 0.07 else 0), 0.10)
        for y in range(92, 240, 15):                      # vertebra bands and ice veins
            for x in range(int(px_ - w - 1), int(px_ + w + 2)):
                if (x, y) in body:
                    c.set(x, y, TBONE[1]); c.set(x, y + 1, TBONE[6] if x < px_ else TBONE[4])
        for j in range(3):
            y0 = 100 + j * 46
            for t in range(18):
                if (int(px_ - w * .4 + math.sin(t * .6 + j) * 2), y0 + t * 2) in body:
                    c.set(int(px_ - w * .4 + math.sin(t * .6 + j) * 2), y0 + t * 2, ICE[5 + (t % 2)])
        sx, sy = px_, 74
        sk = disc(sx, sy, 10) | _mask([(sx - 6, sy + 5), (sx + 6, sy + 5), (sx + 5, sy + 14), (sx - 5, sy + 14)])
        paint(c, sk, TBONE, lambda x, y, sx=sx, sy=sy: 0.58 + 0.36 * ((x - sx) * LX + (y - sy) * LY) / 11.0, 0.10)
        for ex in (-1, 1):
            for (a, b) in ((0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2)):
                c.set(sx + ex * 4 - 1 + a, sy - 1 + b, TBONE[0])
            c.set(sx + ex * 4, sy, ICE[6])
        c.set(sx, sy + 4, TBONE[0]); c.set(sx - 1, sy + 5, TBONE[0]); c.set(sx + 1, sy + 5, TBONE[0])
        for x in range(sx - 4, sx + 5):
            c.set(x, sy + 11, TBONE[0] if x % 2 else TBONE[6])
    # ice shards sprouting at both flanks
    for (bx, by, ww, hgt, sk_) in ((12, 240, 9, 52, 0), (28, 242, 8, 34, 0), (2, 244, 7, 26, 0), (190, 240, 10, 60, 1), (176, 242, 8, 36, 1), (204, 244, 7, 28, 1)):
        poly = [(bx - ww, by), (bx - ww * 0.5, by - hgt * 0.8), (bx + 1, by - hgt), (bx + ww * 0.7, by - hgt * 0.7), (bx + ww, by)]
        sh = _mask(poly)
        paint(c, sh, ICE, lambda x, y, bx=bx, by=by, hgt=hgt: 0.32 + 0.45 * (1 if x < bx + 1 else 0) * 0.9 + 0.2 * (by - y) / hgt - (0.12 if x == bx + 1 else 0), 0.10)
        for y in range(int(by - hgt), int(by)):
            if (bx + 1, y) in sh:
                c.set(bx + 1, y, ICE[7] if y % 4 else ICE[5])
        c.set(bx + 1, by - hgt, ICE[7])


def throne_base(c):
    rb = random.Random(5)
    # lower tier: frozen bone blocks
    t2 = _mask([(4, 270), (4, 252), (10, 247), (200, 247), (206, 252), (206, 270)])
    paint(c, t2, TBONE, lambda x, y: 0.40 + 0.2 * (270 - y) / 24.0 + 0.2 * (x - 100) * LX / 100.0 + (0.12 if (y + (x // 22) * 5) % 12 < 2 else 0) - (0.18 if x % 22 == 0 else 0), 0.10)
    # upper tier
    t1 = _mask([(16, 247), (16, 240), (24, 237), (188, 237), (196, 240), (196, 247)])
    paint(c, t1, FROST, lambda x, y: 0.55 + 0.3 * (x - 100) * LX / 100.0 + 0.2 * (y < 239), 0.12)
    for x in range(24, 189):
        c.set(x, 237, FROST[7] if x % 3 else FROST[6])
    for (sx, sy, rr) in ((26, 258, 8), (66, 259, 7), (105, 260, 9), (146, 259, 7), (184, 258, 8)):     # embedded skull row
        sk = disc(sx, sy, rr) | _mask([(sx - rr * .6, sy + rr * .5), (sx + rr * .6, sy + rr * .5), (sx + rr * .5, sy + rr * 1.25), (sx - rr * .5, sy + rr * 1.25)])
        paint(c, sk & t2, BONE, lambda x, y, sx=sx, sy=sy, rr=rr: 0.55 + 0.35 * ((x - sx) * LX + (y - sy) * LY) / rr, 0.10)
        for ex in (-1, 1):
            for (a, b) in ((0, 0), (1, 0), (0, 1), (1, 1)):
                c.set(sx + ex * rr * 0.42 - 1 + a, sy - 1 + b, BONE[0])
            c.set(sx + ex * rr * 0.42, sy, ICE[5])
        c.set(sx, sy + 3, BONE[0]); c.set(sx - 1, sy + 4, BONE[0])
        for x in range(int(sx - rr * .5), int(sx + rr * .5) + 1):
            c.set(x, sy + int(rr * 0.95), BONE[0] if x % 2 else BONE[6])
    for k in range(10):                                   # frost crawling on the blocks
        x = 10 + k * 20
        for t in range(6):
            c.set(x + t, 249 + (t * 3 + k) % 4, FROST[6])


# ------------------------------------------------------------------ the sprite
def boss_hel(frame, w=W, h=H):
    c = Canvas(w, h)
    f = frame % 4
    ph = f * math.pi / 2
    s1, s2 = math.sin(ph), math.cos(ph)
    dy = [0, -1, -2, -1][f]
    M = {}
    HX, HY = CX + 1, 64 + dy
    sway = [0, 2, 0, -2][f]
    hsw = [0, 3, 1, -2][f]
    off = f * math.pi / 6.0

    # ---- throne and vapour behind the figure
    throne_back(c)
    throne_base(c)
    mist(c, M, CX, 150, 108, 120, off, 1.45, cut=0.1, seed=0.0)

    # ---- scythe haft (behind the arm)
    def hx_at(y):
        return 172 + (166 - 172) * (y - 8) / 242.0 + sway * (1 - (y - 8) / 242.0) * 0.6
    haft = _mask([(hx_at(8) - 2.6, 8), (hx_at(8) + 2.6, 8), (hx_at(252) + 2.6, 252), (hx_at(252) - 2.6, 252)])
    paint(c, haft, BONE, lambda x, y: 0.42 + 0.34 * ((x - hx_at(y)) * LX) / 3 + (0.12 if (y // 9) % 3 == 0 else 0) + (0.1 if abs(math.sin(y * 0.5)) < 0.1 else 0), 0.08)
    for yy in range(60, 240, 11):                          # leather bindings with a cold glint
        xx = int(hx_at(yy))
        for x in range(xx - 3, xx + 4):
            c.set(x, yy, SHROUD[1]); c.set(x, yy + 1, SHROUD[3]); c.set(x, yy + 2, SHROUD[2])
        c.set(xx - 2, yy + 1, ICE[5])

    # ---- back hair: wind-torn locks streaming left
    rh = random.Random(14)
    for k in range(14):                                    # heavy mass: broad sweeping locks, root at the crown, bowed up-left by the wind then falling
        t = k / 13.0
        rx0, ry0 = HX - 8 - 10 * t, HY - 28 + 32 * t
        ex = HX - 40 - rh.uniform(0, 48) * (1 - 0.4 * t) + hsw * (1 + t)
        ey = HY - 6 + 128 * t ** 0.9 + rh.uniform(-6, 10)
        cx_ = rx0 - 46 - rh.uniform(0, 22)
        cy_ = ry0 - 6 + (ey - ry0) * (0.10 + 0.15 * rh.random()) + hsw
        lock(c, (rx0, ry0), (cx_, cy_), (ex, ey), rh.uniform(9.5, 13), HAIR, 0.26 + 0.05 * (k % 3), 0.30, 2.0)
    for k in range(20):                                    # finer locks over it, own tone and a violet highlight streak, ragged ends
        t = k / 19.0
        rx0, ry0 = HX - 9 - 9 * t + rh.uniform(-2, 2), HY - 27 + 34 * t
        ex = HX - 34 - rh.uniform(0, 62) + hsw * (1 + t)
        ey = HY - 14 + 140 * t ** 1.05 + rh.uniform(-12, 14)
        cx_ = rx0 - 38 - rh.uniform(0, 26)
        cy_ = ry0 - 8 + (ey - ry0) * (0.05 + 0.3 * rh.random()) + hsw * 1.5
        lock(c, (rx0, ry0), (cx_, cy_), (ex, ey), rh.uniform(3.4, 6.2), HAIR, 0.34 + 0.06 * (k % 4), 0.34, 1.0, hl=6 if k % 3 else 5)
    for k in range(10):                                    # thin flyaway strands whipping out
        sx0, sy0 = HX - 22 - rh.uniform(0, 16), HY - 22 + rh.uniform(0, 80)
        ex, ey = sx0 - 30 - rh.uniform(0, 30), sy0 + rh.uniform(-34, 22) + hsw * 2
        lock(c, (sx0, sy0), ((sx0 + ex) / 2, (sy0 + ey) / 2 - 8 + hsw), (ex, ey), 1.6, HAIR, 0.58, 0.2, 0.8, rmin=0.4)
    for k in range(5):                                     # burnt, grey locks on the dead side of the crown
        sx0, sy0 = HX + 14, HY - 24 + k * 3
        ex, ey = sx0 + 14 + k * 5, sy0 + 12 + k * 9
        lock(c, (sx0, sy0), (sx0 + 12 + k * 3, sy0 - 2 + hsw), (ex + hsw, ey), 2.8, SHROUD, 0.36, 0.2, 1.0)

    # ---- skirt
    rs = random.Random(77)
    tongues = []
    x_ = CX - 4
    while x_ < 200:
        wd = rs.randint(5, 11)
        tongues.append((x_, wd, rs.choice((7, 11, 16, 22, 28, 34)) if len(tongues) > 1 else 8))
        x_ += wd

    def hem(x):
        if x <= CX:
            return 234 + 3.5 * abs(math.sin(x * 0.30)) + 1.5 * math.sin(x * 0.07 + ph)
        for (xs, wd, ln) in tongues:
            if xs <= x < xs + wd:
                tip = xs + wd * (0.5 + 0.35 * math.sin(ph + xs))
                dd = (x - xs) / float(wd)
                prof = dd / 0.5 if dd < 0.5 else (1 - dd) / 0.5
                return 222 + ln * prof ** 0.85 * (1 + 0.08 * s1) + sway * 0.3 * (ln / 30.0)
        return 224
    sk_cells = set()
    for y in range(142, 262):
        tt = (y - 142) / 92.0
        xl = 88 - 70 * tt ** 1.15 - 3 * s1 * tt * tt
        xr = 122 + 74 * tt ** 1.15 + 5 * s1 * tt * tt
        for x in range(int(xl), int(xr) + 1):
            if y <= hem(x):
                sk_cells.add((x, y))
    sl = {p for p in sk_cells if p[0] <= CX}
    sr = sk_cells - sl
    paint(c, sl, GOWN, cloth(CX - 6, 140, 4.6, ph, 0.30, sl, 0.50, 0.34), 0.08)
    paint(c, sr, SHROUD, cloth(CX + 8, 140, 4.2, ph + 1.3, 0.24, sr, 0.36, 0.26, 0.25), 0.07)
    for (x, y) in sr:                                      # rot holes, torn threads, mould staining
        hv = hh(x, y)
        if y > 170 and hv % 53 == 0 and (x + 1, y) in sr and (x, y + 1) in sr:
            for (a, b) in ((0, 0), (1, 0), (0, 1), (1, 1)):
                c.px[(y + b) * W + x + a] = (0, 0, 0, 0)
        elif y > 160 and hv % 31 == 0:
            c.set(x, y, SHROUD[6])
        elif hv % 97 < 3 and y > 150:
            c.set(x, y, SHROUD[1])
    # tatter edges catch the cold light
    for (x, y) in sr:
        if (x - 1, y) not in sk_cells and x > CX + 4:
            c.set(x, y, SHROUD[6])
    # embroidery: silver vines that follow the folds, with leaves and ice-bead berries
    for v, (ang, ph0) in enumerate(((0.62, 0.0), (0.28, 1.7), (-0.05, 3.3), (-0.34, 4.6))):
        ax, ay = CX - 6, 148
        for d in range(4, 96):
            off_ = 3.2 * math.sin(d * 0.17 + ph0)
            ca = ang + 0.12 * math.sin(d * 0.04 + ph0)
            px = ax - math.sin(ca) * d * 1.12 + math.cos(ca) * off_ - 0
            py = ay + math.cos(ca) * d * 0.98 + math.sin(ca) * off_ * 0.6
            ix, iy = int(px), int(py)
            if (ix, iy) in sl and (ix, iy) not in {}:
                c.set(ix, iy, SILV[6] if d % 5 else SILV[7]); c.set(ix + 1, iy, SILV[3])
                if d % 11 == 0:
                    for (a, b, tn) in ((-2, -1, 5), (-3, -2, 4), (2, 1, 4), (3, 1, 5), (-1, 2, 3), (1, -2, 3)):
                        if (ix + a, iy + b) in sl:
                            c.set(ix + a, iy + b, SILV[tn])
                if d % 23 == 0 and (ix, iy + 1) in sl:
                    c.set(ix, iy + 1, ICE[6]); c.set(ix + 1, iy + 1, ICE[4]); c.set(ix, iy + 2, ICE[3])
    for x in range(int(CX - 90), CX + 1):                  # silver hem band with gems
        yb = int(hem(x)) - 1
        for k, tn in enumerate((SILV[7], SILV[5], SILV[3], SILV[2], SILV[1])):
            if (x, yb - k) in sl:
                c.set(x, yb - k, tn)
        if x % 9 == 0 and (x, yb - 5) in sl:
            c.set(x, yb - 6, ICE[6]); c.set(x, yb - 5, ICE[4]); c.set(x + 1, yb - 5, ICE[2]); c.set(x - 1, yb - 5, ICE[3])
    for (x, y) in sk_cells:                                # frost creeping up the hem
        if y > hem(x) - 9 and hh(x, y) % 4 == 0 and (x, y) in sl | sr and y > 226:
            c.set(x, y, FROST[6] if hh(y, x) % 3 else FROST[7])

    # ---- torso
    to = _mask([(CX - 22, 95 + dy), (CX + 22, 95 + dy), (CX + 30, 101 + dy), (CX + 26, 116 + dy), (CX + 15, 138), (CX + 16, 150), (CX - 16, 150), (CX - 15, 138), (CX - 24, 116 + dy), (CX - 30, 101 + dy)])
    tl = {p for p in to if p[0] <= CX}
    tr = to - tl
    paint(c, tl, GOWN, cloth(CX - 8, 104 + dy, 6.0, 0.4, 0.2, tl, 0.56, 0.32, 0.1), 0.08)
    paint(c, tr, ROT, lambda x, y: 0.36 + 0.26 * ((x - CX) * LX) / 25.0 + 0.05 * math.sin(y * 0.8 + x * 0.5), 0.07)
    for (x, y) in tl:                                      # bust shadow, side seam
        if abs(y - (121 + dy) + 2.0 * math.sin((x - CX) * 0.2)) < 1.2 and x < CX - 3:
            c.set(x, y, GOWN[1])
    neck_skin = {p for p in tl if p[1] < 106 + dy + abs(p[0] - (CX - 6)) * 0.55 and p[1] < 118 + dy}
    paint(c, neck_skin, SK, lambda x, y: 0.5 + 0.25 * ((x - CX) * LX + (y - 100) * LY) / 14.0 - (0.18 if y < 99 + dy else 0), 0.0)
    for (x, y) in neck_skin:                               # silver beaded neckline
        if (x, y + 1) not in neck_skin and (x, y) in tl:
            c.set(x, y + 1, SILV[6] if x % 2 else SILV[3]); c.set(x, y + 2, SILV[2])
    for y in range(112 + dy, 146, 3):                      # corset lacing
        c.set(CX - 4, y, SILV[5]); c.set(CX - 6, y + 1, SILV[4]); c.set(CX - 5, y + 1, SILV[2]); c.set(CX - 3, y + 1, SILV[2]); c.set(CX - 2, y, SILV[5])
    for (cx_, cy_) in ((CX - 18, 126), (CX - 14, 134)):    # bodice curls
        for t in range(10):
            a = t * 0.55
            c.set(cx_ + math.cos(a) * (1 + t * 0.35), cy_ + math.sin(a) * (1 + t * 0.35) + dy, SILV[5])
    # ribcage, spine, sternum on the dead half
    for k in range(7):
        y0 = 100 + dy + k * 5.8
        rib = [(CX + 3 + a * 22, y0 + math.sin(a * 2.2) * 3 + a * a * 10) for a in [i / 9.0 for i in range(10)]]
        cells = line_cells(rib, 1.7) & tr
        paint(c, cells, BONE, lambda x, y: 0.62 + 0.3 * ((x - CX) * LX + (y - y0) * LY) / 12.0, 0.08)
        for (x, y) in line_cells([(a, b + 2.6) for a, b in rib], 1.1) & tr - cells:
            c.set(x, y, ROT[0])
    spine = line_cells([(CX + 2, 95 + dy), (CX + 3, 150)], 2.1)
    paint(c, spine & to, BONE, lambda x, y: 0.55 + 0.3 * ((x - CX) * LX) / 2 + (0.16 if (y // 3) % 2 else -0.1), 0.06)
    for k in range(5):                                     # mouldy flesh patches clinging at the edge of the torso
        pc = disc(CX + 20 + (k % 2) * 3, 108 + dy + k * 8, 3.2)
        paint(c, pc & tr, ROT, lambda x, y: 0.3 + 0.1 * ((hh(x, y) % 5) / 5.0), 0.0)
    bel = _mask([(CX - 16, 138), (CX + 16, 138), (CX + 15, 148), (CX - 16, 148)])
    paint(c, bel, SILV, lambda x, y: 0.5 + 0.3 * ((y - 142) * LY) / 4 + (0.12 if (x // 3) % 2 else 0), 0.05)
    paint(c, disc(CX - 1, 143, 5.5), ICE, lambda x, y: 0.62 + 0.38 * ((x - CX) * LX + (y - 143) * LY) / 5.5, 0.05)
    c.set(CX - 3, 141, ICE[7]); c.set(CX - 2, 141, ICE[7])
    for k in range(7):                                     # hanging bone-charm chain at the belt
        c.set(CX + 6, 148 + k, SILV[4] if k % 2 else SILV[2])
    paint(c, ell(CX + 6, 157, 2.5, 3.2), BONE, lambda x, y: 0.7 + 0.2 * (x - CX - 6) * LX, 0.0)

    # ---- shoulders: left puffed silk, right spiked pauldron
    lsh = ell(CX - 28, 101 + dy, 10, 8.5)
    paint(c, lsh, GOWN, cloth(CX - 30, 94 + dy, 5, 0.2, 0.26, lsh, 0.6, 0.4, 0.1), 0.08)
    for k in range(6):
        c.set(CX - 35 + k * 2, 96 + dy + (k % 2), SILV[6] if k % 2 else SILV[4])
    rsh = (CX + 28, 102 + dy)

    # ---- left arm (living): raised, hand cupping the soul flame, narrow sleeve with a lace drape
    el, wr = (CX - 49, 126 + dy), (CX - 62, 100 + dy)
    ua = capsule((CX - 28, 102 + dy), el, 7.5, 6.2)
    paint(c, ua, GOWN, cyl((CX - 28, 102 + dy), el, 7, 0.42, 0.55), 0.07)
    fa = capsule(el, wr, 4.4, 3.2)
    paint(c, fa, SK, cyl(el, wr, 4, 0.45, 0.6), 0.07)
    drape = _mask([(el[0] - 7, el[1] - 3), (el[0] + 8, el[1] - 7), (el[0] + 12, el[1] + 16), (el[0] + 7 + 2 * s1, el[1] + 28), (el[0], el[1] + 22 + sway), (el[0] - 6, el[1] + 31 + sway), (el[0] - 11, el[1] + 14)])
    paint(c, drape, GOWN, cloth(el[0], el[1] - 6, 4.5, ph, 0.28, drape, 0.52, 0.3), 0.07)
    for (x, y) in drape:
        if (x, y + 1) not in drape:
            c.set(x, y, SILV[6]); c.set(x, y - 1, SILV[3])
    hand = ell(wr[0], wr[1] - 3, 5.2, 4.6)
    paint(c, hand, SK, grad(hand, 0.4, 0.6), 0.08)
    for k in range(4):                                     # long, cupped fingers
        c.line(wr[0] - 5 + k * 3, wr[1] - 6, wr[0] - 7 + k * 3 + (1 if k > 1 else 0), wr[1] - 13 - (k % 2), SK[5] if k < 2 else SK[4])
        c.set(wr[0] - 7 + k * 3 + (1 if k > 1 else 0), wr[1] - 14 - (k % 2), SK[7])

    # ---- right arm (dead): bone, gripping the haft
    rel = (CX + 47, 124 + dy)
    rwr = (hx_at(112) - 1, 112 + dy)
    for (a, b, r0, r1) in ((rsh, rel, 4.2, 3.4), (rel, rwr, 3.4, 2.8)):
        bc = capsule(a, b, r0, r1)
        paint(c, bc, BONE, cyl(a, b, r0, 0.5, 0.58), 0.06)
    fl = line_cells([(rel[0] + 1, rel[1] + 1), (rwr[0] + 1, rwr[1] + 1)], 0.5)
    for (x, y) in fl:
        c.set(x, y, BONE[1])
    for jx, jy, jr in ((rel[0], rel[1], 4.6), (rsh[0], rsh[1], 6.0), (rwr[0], rwr[1], 3.6)):
        paint(c, disc(jx, jy, jr), BONE, lambda x, y, jx=jx, jy=jy, jr=jr: 0.6 + 0.36 * ((x - jx) * LX + (y - jy) * LY) / jr, 0.08)
    scrap = _mask([(rsh[0] - 8, rsh[1] - 6), (rsh[0] + 9, rsh[1] - 4), (rsh[0] + 11, rsh[1] + 14 + sway), (rsh[0] + 7, rsh[1] + 26 + sway), (rsh[0] + 2, rsh[1] + 15), (rsh[0] - 3, rsh[1] + 22), (rsh[0] - 6, rsh[1] + 10)])
    paint(c, scrap, SHROUD, cloth(rsh[0], rsh[1] - 8, 5, ph, 0.3, scrap, 0.5, 0.3), 0.06)
    for k in range(5):
        c.line(rwr[0] - 4, rwr[1] - 5 + k * 3, rwr[0] + 5, rwr[1] - 3 + k * 3, BONE[6] if k % 2 else BONE[5])
        c.set(rwr[0] + 5, rwr[1] - 3 + k * 3, BONE[2]); c.set(rwr[0] - 4, rwr[1] - 5 + k * 3, BONE[2])
    for k in range(6):                                     # black-thorn pauldron breaking the silhouette
        a = math.radians(-120 + k * 27)
        base = (rsh[0] + math.cos(a) * 6, rsh[1] - 3 + math.sin(a) * 5)
        ln = 20 + (k % 3) * 7
        tip = (rsh[0] + math.cos(a) * ln + 4, rsh[1] - 3 + math.sin(a) * ln * 0.9)
        mid = ((base[0] + tip[0]) / 2 + 3 * (1 if k % 2 else -1), (base[1] + tip[1]) / 2 - 3)
        lock(c, base, mid, tip, 3.4, HAIR, 0.5, 0.3, 1.0, hl=6)
        c.set(tip[0] - 1, tip[1] + 2, ICE[5])

    # ---- neck and head
    nk = _mask([(HX - 7, HY + 24), (HX + 7, HY + 24), (HX + 9, 98 + dy), (HX - 9, 98 + dy)])
    nl = {p for p in nk if p[0] < HX + 1}
    paint(c, nl, SK, lambda x, y: 0.32 + 0.1 * (y - HY - 12) / 20.0, 0.0)
    for y in range(HY + 20, 99 + dy):
        for x in range(HX + 1, HX + 9):
            if (x, y) in nk:
                c.set(x, y, BONE[3] if ((y - HY) // 3) % 2 else BONE[1])

    def seam(y):
        return HX + int(round(1.7 * math.sin(y * 0.52) + 1.2 * math.sin(y * 0.21 + 1.0)))
    face = ell(HX, HY - 3, 19, 23.5) | _mask([(HX - 17, HY + 6), (HX + 17, HY + 6), (HX + 7, HY + 23), (HX + 1, HY + 27), (HX - 6, HY + 23)])
    fl_ = {p for p in face if p[0] < seam(p[1])}
    fr_ = face - fl_

    def ffn(x, y):
        nx, ny = (x + .5 - HX) / 19.0, (y + .5 - HY) / 25.0
        return 0.62 + 0.28 * (nx * LX + ny * LY) + 0.12 * math.sqrt(max(0, 1 - nx * nx - ny * ny)) - 0.05 - (0.08 if ny > 0.55 else 0) - (0.12 if nx < -0.78 else 0) + (0.07 if 0.15 < ny < 0.4 and -0.8 < nx < -0.3 else 0)
    paint(c, fl_, SK, ffn, 0.07)

    def sfn(x, y):
        nx, ny = (x + .5 - HX) / 19.0, (y + .5 - HY) / 25.0
        v = 0.68 + 0.26 * (nx * LX + ny * LY) - 0.04
        if abs(nx - 0.62) < 0.12 and 0.0 < ny < 0.4:
            v -= 0.14                                      # hollow of the cheek
        if ny > 0.5:
            v -= 0.1
        return v
    paint(c, fr_, BONE, sfn, 0.07)
    for (x, y) in fr_:                                     # rot clinging across the seam, cracks, bone pitting
        hv = hh(x, y)
        d = x - seam(y)
        if d < 3 and hv % 6 < 2 and y < HY + 9:
            c.set(x, y, ROT[3 + hv % 3])
        if d > 13 and hv % 7 == 0:
            c.set(x, y, BONE[2])
    for t in range(14):                                    # skull crack from the temple
        c.set(HX + 13 - (t % 3), HY - 16 + t, BONE[1])
        if t % 4 == 0:
            c.set(HX + 12 - (t % 3), HY - 16 + t, BONE[0])
    for y in range(HY - 22, HY + 26):                      # seam shadow
        xs = seam(y)
        if (xs, y) in face:
            c.set(xs, y, SK[1] if y % 3 else ROT[1])
    # --- living eye: arched sorrowful brow, lids, violet iris, lashes, a frozen tear
    ex, ey = HX - 10, HY - 4
    for (x, y) in ell(ex, ey + 0.5, 7.2, 3.8):
        if (x, y) in fl_:
            c.set(x, y, SK[2])
    for (x, y) in ell(ex, ey + 0.5, 5.6, 2.6):
        c.set(x, y, SK[7])
    for (x, y) in disc(ex + 0.3, ey + 0.4, 2.3):
        d = math.hypot(x + .5 - ex - 0.3, y + .5 - ey - 0.4)
        c.set(x, y, GOWN[2] if d > 1.6 else (GOWN[5] if y < ey + 1 else GOWN[6]))
    c.set(ex, ey, GOWN[0]); c.set(ex + 1, ey, GOWN[0]); c.set(ex - 1, ey - 1, ICE[7])
    c.line(ex - 7, ey, ex - 3, ey - 2, HAIR[0]); c.line(ex - 3, ey - 2, ex + 2, ey - 2, HAIR[0]); c.line(ex + 2, ey - 2, ex + 5, ey - 1, HAIR[1])
    c.line(ex - 8, ey - 1, ex - 7, ey - 3, HAIR[0]); c.line(ex - 6, ey - 2, ex - 6, ey - 4, HAIR[1])      # lashes
    c.line(ex - 5, ey + 3, ex + 4, ey + 3, SK[3]); c.line(ex - 4, ey + 4, ex + 3, ey + 4, SK[2])
    c.line(HX - 17, HY - 9, HX - 10, HY - 12, HAIR[2]); c.line(HX - 10, HY - 12, HX - 2, HY - 9, HAIR[1])   # brow, inner end raised and drawn together
    c.line(HX - 15, HY - 10, HX - 9, HY - 13, HAIR[3]); c.set(HX - 3, HY - 9, HAIR[0])
    c.line(HX - 3, HY - 8, HX - 1, HY - 3, SK[2])
    for t in range(9):                                     # tear tracks down the cheek and freezes
        c.set(HX - 12 + (t > 5), HY + 0 + t, ICE[5] if t % 3 else ICE[7])
    c.set(HX - 11, HY + 9, ICE[6]); c.set(HX - 12, HY + 10, ICE[3])
    # nose: bridge shadow, tip light, nostril
    for t in range(12):
        c.set(HX - 2 - (t > 8), HY - 5 + t, SK[2] if t % 4 else SK[1])
    c.set(HX - 5, HY + 6, SK[7]); c.set(HX - 6, HY + 6, SK[6]); c.set(HX - 4, HY + 7, SK[3]); c.set(HX - 3, HY + 8, SK[1]); c.set(HX - 5, HY + 8, SK[1])
    # cheek shadow and lips (a thin, downturned mouth)
    for t in range(9):
        c.set(HX - 16 + t, HY + 5 + t // 2, SK[3] if t % 2 else SK[2])
    for x in range(HX - 10, seam(HY + 15)):
        c.set(x, HY + 15, GOWN[2]); c.set(x, HY + 16, GOWN[4] if x > HX - 8 else GOWN[3]); c.set(x, HY + 17, GOWN[3])
    c.set(HX - 11, HY + 16, GOWN[2]); c.set(HX - 12, HY + 17, GOWN[1]); c.set(HX - 7, HY + 16, GOWN[6]); c.set(HX - 6, HY + 16, GOWN[5])
    c.set(HX - 5, HY + 20, SK[3]); c.set(HX - 4, HY + 20, SK[3])
    for k in range(8):                                     # hoarfrost veins creeping from the seam over the pale skin
        c.set(seam(HY - 14 + k) - 1 - k // 2, HY - 14 + k * 2, FROST[6]); c.set(seam(HY + 6 + k) - 2 - k, HY + 7 + k // 2, FROST[5])
    # --- dead half: heavy brow ridge, huge glowing socket, nasal hole, bared teeth, cheek bone
    sx, sy = HX + 9, HY - 4
    for (x, y) in ell(sx, sy - 5, 8, 2.3):
        if (x, y) in fr_:
            c.set(x, y, BONE[6] if y < sy - 6 else BONE[4])
    for (x, y) in ell(sx, sy, 6.8, 5.8):
        c.set(x, y, BONE[0])
    for (x, y) in ell(sx, sy, 4.8, 4.0):
        d = math.hypot((x + .5 - sx) / 4.8, (y + .5 - sy) / 4.0)
        c.set(x, y, GLOW[5] if d < 0.28 else (GLOW[4] if d < 0.5 else (GLOW[3] if d < 0.7 else GLOW[2] if d < 0.88 else GLOW[1])))
    c.set(sx - 1, sy - 1, GLOW[5]); c.set(sx, sy - 1, GLOW[5])
    for t in range(6):                                     # light spilling on the cheekbone
        c.set(sx + 7 - t, sy + 6 + t // 3, GLOW[1] if t % 2 else FROST[4])
    for (a, b) in ((0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (2, 1), (-1, 2), (2, 2)):    # nasal cavity
        c.set(HX + 3 + a, HY + 5 + b, BONE[0])
    c.set(HX + 4, HY + 4, BONE[1])
    for t in range(8):                                     # cheekbone ridge and highlight
        c.set(HX + 17 - t, HY + 5 + t // 3, BONE[6] if t % 2 == 0 else BONE[5])
        c.set(HX + 17 - t, HY + 7 + t // 3, BONE[2])
    for x in range(HX + 1, HX + 18):                       # teeth: upper row, dark gap, lower row
        ux = x - HX
        if (x, HY + 14) in face:
            c.set(x, HY + 13, BONE[7] if ux % 3 else BONE[2]); c.set(x, HY + 12, BONE[6] if ux % 3 else BONE[1])
            c.set(x, HY + 14, BONE[5] if ux % 3 else BONE[1]); c.set(x, HY + 15 + (ux % 6 == 1), BONE[3] if ux % 3 else BONE[0])
        c.set(x, HY + 16 + (ux % 2), BONE[0]); c.set(x, HY + 17 + (ux % 2), BONE[0])
        if (x, HY + 20) in face:
            c.set(x, HY + 19, BONE[6] if ux % 3 else BONE[1]); c.set(x, HY + 20, BONE[5] if ux % 3 else BONE[1])
    c.set(HX + 6, HY + 15, BONE[7]); c.set(HX + 6, HY + 16, BONE[6])                    # a longer fang

    # ---- crown of black thorns with an ice gem
    band = _mask([(HX - 18, HY - 12), (HX - 9, HY - 19), (HX + 9, HY - 19), (HX + 18, HY - 12), (HX + 18, HY - 8), (HX + 9, HY - 14), (HX - 9, HY - 14), (HX - 18, HY - 8)])
    paint(c, band, HAIR, lambda x, y: 0.44 + 0.3 * ((x - HX) * LX) / 18 + (0.15 if (x + y) % 4 == 0 else 0), 0.06)
    for k, ang in enumerate(range(-84, 85, 21)):
        a = math.radians(ang)
        base = (HX + math.sin(a) * 15, HY - 17 + abs(ang) * 0.12)
        ln = 26 + (k * 9) % 15 + (8 if abs(ang) < 22 else 0)
        tip = (HX + math.sin(a * 1.35) * (16 + ln * 0.62) + (hsw * 0.4 if ang < 0 else 0), HY - 17 - ln * (1 - abs(ang) / 230.0))
        mid = (base[0] + (tip[0] - base[0]) * 0.35 + (3 if ang > 0 else -3), base[1] + (tip[1] - base[1]) * 0.65)
        lock(c, base, mid, tip, 3.3, HAIR, 0.5, 0.3, 0.95, hl=6)
        c.set(tip[0], tip[1] + 3, SILV[5] if ang < 0 else ICE[6])
    paint(c, disc(HX, HY - 13, 3.2), ICE, lambda x, y: 0.62 + 0.38 * ((x - HX) * LX + (y - HY + 13) * LY) / 3.2, 0.0)
    c.set(HX - 1, HY - 14, ICE[7]); c.set(HX, HY - 10, ICE[4]); c.set(HX, HY - 9, ICE[2])

    # ---- front lock of hair on the living side
    for k in range(4):
        sx0, sy0 = HX - 15 - k * 2, HY - 16 + k * 3
        ex, ey = HX - 32 - k * 5 + hsw, HY + 52 + k * 14
        lock(c, (sx0, sy0), (HX - 28 - k * 3, HY + 6 + k * 8 + hsw), (ex, ey), 4.6 - k * 0.5, HAIR, 0.34 + 0.05 * k, 0.34, 0.9, hl=6)

    # ---- necklace of tiny skulls
    chain = [(HX - 12 + i * 3.0, 100 + dy + 6.0 * math.sin(i / 8.0 * math.pi)) for i in range(9)]
    for (x, y) in chain:
        c.set(x, y, SILV[5]); c.set(x, y + 1, SILV[2])
    for k in range(1, 8, 2):
        x, y = chain[k]
        for (a, b, tn) in ((0, 1, 6), (1, 1, 5), (-1, 1, 5), (0, 2, 4), (1, 2, 3), (-1, 2, 4), (0, 3, 3), (1, 3, 2)):
            c.set(x + a, y + b, BONE[tn])
        c.set(x - 1, y + 2, BONE[0]); c.set(x + 1, y + 2, BONE[0])

    # ---- scythe blade: big bone-backed crescent with a frozen-blue edge (drawn over the haft top)
    bcx, bcy, Rx, Ry = hx_at(40) - 3, 52 + sway * 0.4, 40, 40
    a0, a1 = -14.0, -204.0

    def bthick(t):
        return 13.5 * (1 - t) ** 0.7 + 0.8 * (1 - t) + 0.5
    for y in range(0, 100):
        for x in range(int(bcx - Rx - 14), int(bcx + 14)):
            dx, dy_ = (x + .5 - bcx) / Rx, (y + .5 - bcy) / Ry
            rho = math.hypot(dx, dy_)
            if rho < 0.5:
                continue
            an = math.degrees(math.atan2(dy_, dx))
            if an > 0:
                an -= 360
            if not (a1 <= an <= a0):
                continue
            t = (a0 - an) / (a0 - a1)
            th = bthick(t)
            u = (rho - 1.0) * 0.5 * (Rx + Ry) / th
            if -1.0 <= u <= 0.42:
                if u > 0.12:
                    tone = BONE[3] if t < 0.8 else BONE[2]
                    tone = BONE[5] if (x + y) % 7 == 0 else (BONE[4] if y < bcy - 30 else tone)
                elif u > -0.28:
                    tone = ICE[3] if u > -0.1 else ICE[4]
                elif u > -0.62:
                    tone = ICE[5]
                elif u > -0.88:
                    tone = ICE[6]
                else:
                    tone = ICE[7]
                c.set(x, y, tone)
    for t in range(6):                                     # bone spurs along the spine of the blade
        an = math.radians(a0 + (a1 - a0) * (0.12 + t * 0.13))
        bx_, by_ = bcx + math.cos(an) * Rx * 1.06, bcy + math.sin(an) * Ry * 1.06
        tx_, ty_ = bcx + math.cos(an) * (Rx + 7 + (t % 2) * 4), bcy + math.sin(an) * (Ry + 7 + (t % 2) * 4)
        lock(c, (bx_, by_), ((bx_ + tx_) / 2, (by_ + ty_) / 2 - 2), (tx_, ty_), 2.4, BONE, 0.6, 0.3, 1.0)
    for t in range(5):                                     # engraved runes down the blade
        an = math.radians(a0 + (a1 - a0) * (0.10 + t * 0.07))
        rx_, ry_ = bcx + math.cos(an) * Rx * 0.99, bcy + math.sin(an) * Ry * 0.99
        c.set(rx_, ry_, BONE[1]); c.set(rx_ + 1, ry_ + 1, BONE[1]); c.set(rx_ - 1, ry_ + 2, BONE[1])
    collar = disc(hx_at(24), 28, 5.5)
    paint(c, collar, SILV, lambda x, y: 0.55 + 0.4 * ((x - hx_at(24)) * LX + (y - 28) * LY) / 5.5, 0.08)
    paint(c, disc(hx_at(24), 28, 2.2), ICE, lambda x, y: 0.85, 0.0)
    c.set(hx_at(24) - 1, 27, ICE[7])

    # ---- soul flame in the living hand with a ghost-face
    E = {}
    fx, fy = wr[0] - 2, wr[1] - 24
    add_glow(E, fx, fy, 20, 0.30)
    add_path(E, [(fx, fy + 6), (fx + 2 * s1, fy - 3), (fx - 2 + 3 * s2, fy - 12), (fx + 3 * s1, fy - 20 - (f % 2) * 3)], 6.5)
    add_path(E, [(fx - 2, fy + 2), (fx - 7 - s2 * 2, fy - 7), (fx - 8 + s1 * 2, fy - 15)], 3.6)
    apply_energy(c, M, E, core=0.4)

    # ---- ghost faces in the vapour, then low fog over the base
    for k, (gx, gy) in enumerate(((20, 200), (192, 150), (194, 54), (30, 34))):
        ghost(c, M, gx, gy, f, k, 1.45 if k < 2 else 1.2)
    mist(c, M, CX, 244, 118, 22, off * 1.0, 0.8, ymin=222, ymax=262, cut=1.2, seed=2.0)

    # ---- finish: selective outline, cold rim light on right edges, tight palette
    snap = list(c.px)

    def solid(x, y):
        if not (0 <= x < W and 0 <= y < H):
            return False
        p = snap[y * W + x]
        return p[3] != 0 and M.get((x, y)) != p
    OL = set()
    for y in range(H):
        for x in range(W):
            p = snap[y * W + x]
            if p[3] == 0 or M.get((x, y)) == p:
                best = None
                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if solid(x + ddx, y + ddy):
                        n_ = snap[(y + ddy) * W + x + ddx]
                        if best is None or sum(n_[:3]) < sum(best[:3]):
                            best = n_
                if best is not None:
                    c.px[y * W + x] = (int(best[0] * .26), int(best[1] * .26), int(best[2] * .34 + 10), 255)
                    OL.add((x, y))
    snap2 = list(c.px)
    for y in range(H):
        for x in range(W):
            p = snap2[y * W + x]
            if p[3] and (x, y) not in OL and M.get((x, y)) != p:
                if (x + 1, y) in OL or (x + 1, y - 1) in OL and x > CX - 40:
                    t = 0.62 if (x + 1, y) in OL else 0.4
                    base = (max(p[0], 40), max(p[1], 60), max(p[2], 90))
                    c.px[y * W + x] = lerp(base, RIM, t)
    quantize_fast(c, 118)
    return c
