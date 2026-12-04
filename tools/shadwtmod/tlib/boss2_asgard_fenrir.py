"""boss2_asgard_fenrir: Fenrir, the Chained Wolf, drawn to Calamity grade (272 x 176).

Same method as boss2_cerberus (analytic-normal capsules, fur-streak noise, AO seams, secondary light that re-colours nearby hide, selective outline),
re-tuned: charcoal/slate fur with a cool cyan rim light, hoarfrost crust on every upward-facing tuft, an ember-red mouth, cyan eyes and shoulder runes,
and Gleipnir: an iron collar and a leg fetter with real links, both snapped, swinging on the chain.  Deterministic, no anti-aliasing.
"""
import math
from .psprite import Canvas
from . import art
from .boss2_cerberus import Buf, capsule, ellipse, spike, ik, tufts, _hash

FUR = [(7, 9, 15), (14, 18, 29), (24, 30, 44), (37, 46, 63), (53, 65, 85), (74, 88, 108), (102, 118, 138), (140, 158, 176)]
FURF = [(10, 20, 32), (18, 38, 56), (30, 62, 84), (48, 92, 116), (76, 130, 154), (112, 170, 190), (156, 210, 224), (205, 240, 250)]
FURW = [(22, 10, 14), (40, 16, 20), (64, 26, 30), (92, 38, 40), (124, 52, 48), (156, 72, 62), (196, 100, 84), (232, 140, 110)]
FROST = [(52, 70, 96), (84, 110, 140), (120, 152, 182), (158, 190, 214), (196, 224, 240), (222, 242, 252), (240, 252, 255), (255, 255, 255)]
IRON = [(8, 9, 16), (20, 22, 34), (38, 42, 58), (62, 68, 88), (92, 100, 124), (128, 138, 162), (176, 188, 210), (226, 236, 250)]
BONE = [(46, 48, 58), (86, 90, 100), (130, 134, 140), (174, 178, 180), (210, 214, 212), (232, 236, 232), (248, 250, 246), (255, 255, 252)]
MOUTH = [(22, 4, 10), (54, 8, 14), (98, 14, 18), (150, 26, 20), (200, 52, 26), (232, 84, 34), (255, 124, 52), (255, 170, 90)]
TONGUE = [(84, 16, 36), (130, 26, 50), (176, 44, 62), (214, 76, 84), (240, 116, 116), (255, 156, 144), (255, 184, 170), (255, 210, 196)]
EYE = [(8, 56, 84), (16, 108, 150), (40, 176, 214), (110, 228, 248), (200, 252, 255), (240, 255, 255), (255, 255, 255), (255, 255, 255)]
RUNE = [(8, 40, 62), (14, 78, 108), (28, 132, 168), (54, 190, 212), (110, 232, 240), (180, 252, 255), (230, 255, 255), (255, 255, 255)]
BLOOD = [(30, 4, 10), (62, 8, 16), (96, 12, 22), (130, 18, 28), (160, 28, 36), (190, 44, 48), (214, 70, 66), (236, 110, 100)]
MIST = [(70, 96, 128), (104, 136, 168), (140, 172, 200), (176, 206, 228), (206, 228, 244), (226, 242, 252), (240, 250, 255), (255, 255, 255)]
RAMPS = [FUR, FURF, FURW, FROST, IRON, BONE, MOUTH, TONGUE, EYE, RUNE, BLOOD, MIST]
R_FUR, R_FURF, R_FURW, R_FROST, R_IRON, R_BONE, R_MOUTH, R_TONGUE, R_EYE, R_RUNE, R_BLOOD, R_MIST = range(12)
NOOUT = (R_EYE, R_RUNE, R_MIST)
W_, H_ = 272, 176


def put(b, x, y, r, t):
    b.put(int(x), int(y), r, t)


# ------------------------------------------------------------------ chain with real links
def bez(p0, pc, p1, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * pc[0] + t * t * p1[0], u * u * p0[1] + 2 * u * t * pc[1] + t * t * p1[1])


def gleipnir(b, p0, pc, p1, spacing=4.2, broken=True):
    n = 40
    pts = [bez(p0, pc, p1, i / float(n)) for i in range(n + 1)]
    acc, last, links = 0.0, pts[0], [pts[0]]
    for q in pts[1:]:
        acc += math.hypot(q[0] - last[0], q[1] - last[1])
        last = q
        if acc >= spacing:
            links.append(q)
            acc = 0.0
    for i, (x, y) in enumerate(links):
        x, y = int(round(x)), int(round(y))
        if i % 2 == 0:       # face-on link: a 5 x 3 ring, lit from the top
            for dx in range(-2, 3):
                put(b, x + dx, y - 1, R_IRON, 6 if dx < 1 else 4)
                put(b, x + dx, y + 1, R_IRON, 2 if dx > -2 else 3)
            put(b, x - 2, y, R_IRON, 5)
            put(b, x + 2, y, R_IRON, 2)
        else:                # edge-on link: a bar
            for dy in (-1, 0, 1):
                put(b, x, y + dy, R_IRON, 5 if dy < 1 else 3)
                put(b, x + 1, y + dy, R_IRON, 2)
            put(b, x, y - 1, R_IRON, 7)
    if broken and links:     # the snapped end: a heavy half-open link and a frost-bitten shard
        x, y = [int(round(v)) for v in links[-1]]
        for dx in range(-3, 4):
            put(b, x + dx, y + 2, R_IRON, 5 if dx < 0 else 3)
        put(b, x + 3, y + 1, R_IRON, 6)
        put(b, x + 4, y + 2, R_FROST, 5)
        put(b, x - 3, y + 1, R_IRON, 7)
        put(b, x, y + 3, R_IRON, 1)


def cuff(b, c, ax, ay, rad, thick=2.6):
    """An iron band across a limb or neck: centre c, axis (ax, ay) is the direction the band runs."""
    p0 = (c[0] - ax * rad, c[1] - ay * rad)
    p1 = (c[0] + ax * rad, c[1] + ay * rad)
    capsule(b, p0, p1, thick, thick, R_IRON, 0.6, fur=False, ao=True)
    capsule(b, (p0[0] + ay * 0, p0[1] - 1.0), (p1[0], p1[1] - 1.0), 0.8, 0.8, R_IRON, 2.0, fur=False, ao=False)
    for k in (-0.6, 0.0, 0.6):                                  # rivets
        x, y = c[0] + ax * rad * k, c[1] + ay * rad * k
        put(b, x, y, R_IRON, 7)
        put(b, x + 1, y + 1, R_IRON, 1)


# ------------------------------------------------------------------ head
def head(b, cx, cy, s, ang, jaw, frame, mist):
    ca, sa = math.cos(ang), math.sin(ang)

    def T(lx, ly):
        return (cx + s * (lx * ca - ly * sa), cy + s * (lx * sa + ly * ca))

    def Tj(lx, ly):
        hx, hy = -1.0, 4.5
        dx, dy = lx - hx, ly - hy
        cj, sj = math.cos(jaw), math.sin(jaw)
        return T(hx + dx * cj - dy * sj, hy + dx * sj + dy * cj)

    # far ear, mane behind the skull
    spike(b, T(-3.0, -6.0), T(1.0, -6.4), T(-2.5, -15.5), R_FUR, -1.5)
    for i, (lx, ly, tx, ty) in enumerate(((-7, -4, -17, -12), (-8, -1, -19, -6), (-8, 3, -19, 2), (-6, 6, -16, 10), (-4, 8, -11, 15))):
        spike(b, T(lx, ly - 2.4), T(lx, ly + 2.4), T(tx, ty), R_FUR, -0.7 - 0.15 * i)
    # mouth interior
    if jaw > 0.08:
        tipu, tipj = T(17.0, 4.6), Tj(17.0, 5.0)
        poly = [T(-1.0, 3.0), tipu, tipj, Tj(-1.0, 4.0)]
        hx, hy = T(-1.0, 4.0)
        for (x, y) in art._mask(poly):
            dd = math.hypot(x - hx, y - hy) / (19.0 * s)
            b.put(x, y, R_MOUTH, 0.3 + dd * 4.6)
        capsule(b, Tj(2.0, 5.2), Tj(12.5, 5.4), 1.6 * s, 1.1 * s, R_TONGUE, 0.2, fur=False, ao=False)
    # lower jaw, lower fangs
    capsule(b, Tj(1.0, 6.8), Tj(16.0, 7.2), 3.3 * s, 2.0 * s, R_FUR, -0.5, seed=94)
    for lx, ln in ((9.0, 3.4), (13.0, 4.6), (16.2, 3.0)):
        spike(b, Tj(lx - 1.0, 5.0), Tj(lx + 1.0, 5.0), Tj(lx + 0.3, 5.0 - ln), R_BONE, 0.7)
    spike(b, Tj(8, 9.0), Tj(13, 9.4), Tj(10, 14.5), R_FUR, -0.6)          # beard tuft
    spike(b, Tj(2, 9.0), Tj(7, 9.4), Tj(2, 15.0), R_FUR, -0.9)
    # skull, muzzle, cheek
    capsule(b, T(-6.0, -0.5), T(2.0, -0.5), 8.6 * s, 7.4 * s, R_FUR, 0.1, seed=91)
    capsule(b, T(1.0, 0.2), T(17.0, 2.0), 5.6 * s, 3.6 * s, R_FUR, 0.3, seed=92)
    ellipse(b, *T(-2.0, 3.6), 5.4 * s, 4.4 * s, ang, R_FUR, -0.5, seed=93)
    # ears
    spike(b, T(-6.4, -6.4), T(-1.4, -7.2), T(-8.0, -17.5), R_FUR, 0.3)
    spike(b, T(-5.4, -6.0), T(-2.8, -6.6), T(-7.2, -14.0), R_FURW, -0.8)
    # upper lip and the big fangs
    capsule(b, T(1.5, 5.2), T(16.8, 5.0), 0.9 * s, 0.7 * s, R_MOUTH, 0.0, fur=False, ao=False)
    for lx, ln in ((5.0, 3.6), (9.4, 7.6), (14.0, 5.2)):
        spike(b, T(lx - 1.4, 5.0), T(lx + 1.4, 5.0), T(lx + 0.4, 5.0 + ln), R_BONE, 1.0)
    # snarl wrinkles
    for k in range(4):
        a, c2 = T(10.5 + k * 1.6, -2.4 + k * 0.4), T(11.4 + k * 1.6, 0.4 + k * 0.3)
        for i in range(4):
            f = i / 3.0
            put(b, a[0] + (c2[0] - a[0]) * f, a[1] + (c2[1] - a[1]) * f, R_FUR, 0)
    # scars across the muzzle and brow
    for (a, c2) in ((T(6.0, -6.0), T(11.0, 1.8)), (T(2.0, -1.0), T(0.0, 6.5))):
        for i in range(9):
            f = i / 8.0
            x, y = a[0] + (c2[0] - a[0]) * f, a[1] + (c2[1] - a[1]) * f
            cell = b.get(int(x), int(y))
            if cell and cell[0] == R_FUR:
                put(b, x, y, R_FROST, 3)
                put(b, x - 1, y, R_FUR, 0)
    # bloodied muzzle: wet red stains along the lip and over the jaw
    for i in range(60):
        lx = 6.0 + (_hash(i, 1, 55) % 120) / 8.0
        ly = 4.0 + (_hash(i, 2, 55) % 40) / 14.0 - (1.8 if i % 4 == 0 else 0)
        x, y = T(lx, ly)
        cell = b.get(int(x), int(y))
        if cell and cell[0] in (R_FUR, R_FURF):
            put(b, x, y, R_BLOOD, 4 + (i % 3))
    # nose
    nx, ny = T(18.4, 0.6)
    ellipse(b, nx, ny, 2.6 * s, 2.2 * s, ang, R_FUR, -2.4, fur=False, ao=False)
    sx, sy = T(17.4, -0.6)
    put(b, sx, sy, R_BONE, 5)
    # brow, eye
    ex, ey = T(6.0, -2.8)
    ex, ey = int(round(ex)), int(round(ey))
    for i in range(-4, 5):
        for j in (0, 1):
            put(b, ex + i, ey + j + (1 if i < -1 else 0) - (1 if i > 2 else 0), R_EYE, 2 if abs(i) >= 4 else (3 if abs(i) >= 2 else 5 - j))
    put(b, ex - 3, ey + 1, R_EYE, 1)
    put(b, ex, ey + 1, R_EYE, 2)
    put(b, ex + 1, ey + 1, R_EYE, 1)
    b.src.append((ex, ey, 11, 'c'))
    capsule(b, T(1.5, -5.3), T(10.5, -3.2), 2.1 * s, 1.3 * s, R_FUR, -1.8, fur=False, ao=False)
    put(b, ex - 3, ey - 1, R_FUR, 0)
    # drool and frost-breath
    if jaw > 0.2:
        b.src.append((T(8, 6.5)[0], T(8, 6.5)[1], 6 * s, 'e'))
    for k, lx in enumerate((9.4, 14.0)):
        x0, y0 = T(lx + 0.4, 5.0 + (7.6 if k == 0 else 5.2))
        ln = (3, 6, 4, 8)[(frame + k * 2) % 4]
        for i in range(ln):
            put(b, x0 + 0.2 * i, y0 + 1 + i, R_FROST, 5 if i % 3 == 0 else 3)
        put(b, x0 + 0.2 * ln, y0 + 1 + ln, R_FROST, 6)
    nxm, nym = T(19.5, 0.0)
    for i in range(14):
        ph = frame * 1.57 + i * 0.7
        mx = nxm + 3 + i * 1.7 + 2.2 * math.sin(ph)
        my = nym + 3 - i * 0.6 + 2.0 * math.cos(ph) + i * 0.3
        rad = 1.0 + (i % 4) * 0.55 * mist
        if mist > 0.2 and (_hash(i, frame, 12) % 4):
            for yy in range(int(my - rad), int(my + rad) + 1):
                for xx in range(int(mx - rad), int(mx + rad) + 1):
                    d = math.hypot(xx - mx, yy - my)
                    if d <= rad:
                        b.put(xx, yy, R_MIST, 6 - d * 1.6 - i * 0.12)


# ------------------------------------------------------------------ limbs
def paw(b, fx, fy, bias, frame, near):
    capsule(b, (fx - 6, fy - 4.5), (fx + 5, fy - 3.4), 4.8, 4.2, R_FUR, bias, seed=77)
    capsule(b, (fx + 3, fy - 2.6), (fx + 8, fy - 1.8), 2.8, 2.3, R_FUR, bias - 0.3, ao=False, seed=78)
    for i, (dx, dy) in enumerate(((10, -4.2), (10.8, -1.6), (9.4, 1.0))):
        spike(b, (fx + dx - 2.2, fy + dy - 1.0), (fx + dx - 1.8, fy + dy + 1.3), (fx + dx + 3.8, fy + dy + 1.8 + i * 0.3), R_BONE, 0.0 + (0.3 if near else -0.8))
    for i in range(4):                      # frozen ground crumbs at the sole
        put(b, fx - 4 + i * 3, fy + 2, R_FROST, 3)


def front_leg(b, sh, foot, bias, frame, seed, near):
    wr = (foot[0] - 2, foot[1] - 18)
    el = ik(sh, wr, 25, 26, -1)
    capsule(b, sh, el, 13.0, 9.2, R_FUR, bias, seed=seed)
    capsule(b, el, wr, 8.8, 6.0, R_FUR, bias, seed=seed + 1)
    capsule(b, wr, (foot[0] + 1, foot[1] - 5), 5.8, 5.4, R_FUR, bias, seed=seed + 2)
    tufts(b, [(el[0] - 6, el[1] - 2), ((el[0] + wr[0]) / 2 - 6, (el[1] + wr[1]) / 2)], 4, 7, (-0.7, 0.8), R_FUR, bias - 0.3, seed + 3)
    paw(b, foot[0], foot[1], bias, frame, near)
    return el, wr


def hind_leg(b, hip, foot, bias, frame, seed, near):
    hk = (foot[0] - 6, foot[1] - 20)
    kn = ik(hip, hk, 30, 28, 1)
    capsule(b, hip, kn, 16.0, 9.5, R_FUR, bias, seed=seed)
    capsule(b, kn, hk, 8.6, 5.4, R_FUR, bias, seed=seed + 1)
    capsule(b, hk, (foot[0] + 1, foot[1] - 5), 5.0, 4.8, R_FUR, bias, seed=seed + 2)
    tufts(b, [(hip[0] - 10, hip[1] + 2), (kn[0] - 9, kn[1] - 2), (hk[0] - 6, hk[1] - 3)], 6, 8, (-0.8, 0.6), R_FUR, bias - 0.4, seed + 5)
    paw(b, foot[0], foot[1], bias, frame, near)


def torso(b, bob):
    ellipse(b, 74, 98 + bob, 31, 29, -0.15, R_FUR, 0.0, seed=11)                 # haunch
    capsule(b, (74, 94 + bob), (150, 98 + bob), 25, 28, R_FUR, 0.0, seed=12)       # barrel
    ellipse(b, 152, 100 + bob, 31, 33, 0.2, R_FUR, 0.15, seed=13)                  # chest and shoulder
    for i in range(5):                                                            # rib shadow
        x0 = 92 + i * 9
        for k in range(14):
            xx, yy = x0 + k * 0.35, 96 + bob + k * 1.3 + (i % 2)
            c = b.get(int(xx), int(yy))
            if c and c[0] == R_FUR:
                put(b, xx, yy, R_FUR, c[1] - 1.5)
    for (cx, cy, r0, a0, a1) in ((152, 96 + bob, 14, -2.4, -0.2), (154, 98 + bob, 21, -2.2, -0.4), (74, 94 + bob, 15, -2.8, -0.9), (76, 96 + bob, 22, -3.0, -1.2)):
        for k in range(26):
            a = a0 + (a1 - a0) * k / 25.0
            xx, yy = cx + math.cos(a) * r0, cy + math.sin(a) * r0 * 0.9
            c = b.get(int(xx), int(yy))
            if c and c[0] == R_FUR:
                put(b, xx, yy, R_FUR, c[1] - 1.6)
                c2 = b.get(int(xx), int(yy) + 1)
                if c2 and c2[0] == R_FUR and k % 2:
                    put(b, xx, yy + 1, R_FUR, c2[1] + 1)


def tops_of(b):
    tops = {}
    for x in range(b.w):
        for y in range(b.h):
            if b.cell[y * b.w + x]:
                tops[x] = y
                break
    return tops


def tail(b, base, frame, bob):
    p = frame * math.pi / 2
    x, y = base
    a = math.pi + 0.35
    pts = []
    for i in range(13):
        pts.append((x, y))
        a += 0.05 + 0.10 * math.sin(p - i * 0.5)
        x += math.cos(a) * 5.0
        y += math.sin(a) * 5.0
    for i in range(len(pts) - 1):
        r0 = max(3.0, 12.0 - i * 0.8)
        r1 = max(3.0, 12.0 - (i + 1) * 0.8)
        capsule(b, pts[i], pts[i + 1], r0, r1, R_FUR, -0.3 + (0.6 if i % 2 else 0), seed=i + 100)
    for i in range(0, len(pts) - 1):                        # bristled brush along the tail
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        r = max(3.0, 12.0 - i * 0.8)
        spike(b, (x0 - 2, y0 + r - 3), (x0 + 5, y0 + r - 1), (x0 - 7 + math.sin(p + i), y0 + r + 7 + (i % 3)), R_FUR, -0.6)
        spike(b, (x0 - 3, y0 - r + 3), (x0 + 5, y0 - r + 3), (x0 - 6, y0 - r - 7 - (i % 2) * 2), R_FUR, 0.6)
    ex, ey = pts[-1]
    spike(b, (ex, ey - 3), (ex, ey + 3), (ex - 11, ey + 1 + math.sin(p) * 3), R_FUR, 0.0)


# ------------------------------------------------------------------ scene
def boss_fenrir(frame, w=W_, h=H_):
    b = Buf(W_, H_)
    p = frame * math.pi / 2
    GY = 168
    bob = (-10, -9, -10, -9)[frame]
    S = 15.0

    def foot(base_x, ph):
        lift = 10.0 * max(0.0, math.sin(ph))
        return (base_x - S * math.cos(ph), GY - 5 - lift)

    fNF = foot(166, p)
    fFF = foot(142, p + math.pi)
    fNH = foot(88, p + math.pi)
    fFH = foot(64, p)

    hind_leg(b, (66, 112 + bob), fFH, -1.8, frame, 21, False)
    front_leg(b, (140, 116 + bob), fFF, -1.8, frame, 31, False)
    tail(b, (46, 86 + bob), frame, bob)
    # far-side hackles behind the body
    torso(b, bob)
    tops = tops_of(b)
    for i, x in enumerate(range(40, 184, 8)):                 # the bristling spine ridge, tallest over the shoulders
        top = tops.get(x, 90) + 4
        hgt = 9 + 3 * math.sin(i * 1.7) + 12 * max(0.0, 1 - abs(x - 150) / 34.0) + 2 * math.sin(p + i)
        lean = -2.5 - 0.1 * (x - 40) / 10.0
        spike(b, (x - 4.5, top + 4), (x + 4.5, top + 4), (x + lean * 3.0 - 1, top - hgt * 1.15), R_FUR, 0.2 + (i % 3) * 0.5)
    tufts(b, [(70, 124 + bob), (100, 124 + bob), (130, 126 + bob), (158, 134 + bob)], 10, 7, (-0.25, 1.0), R_FUR, -1.0, 4)
    tufts(b, [(172, 112 + bob), (182, 124 + bob), (178, 140 + bob)], 6, 9, (0.4, 0.9), R_FUR, -0.4, 6)     # chest ruff
    hind_leg(b, (84, 114 + bob), fNH, 0.0, frame, 41, True)
    elb, wri = front_leg(b, (158, 118 + bob), fNF, 0.0, frame, 51, True)

    # neck, mane, head: lowered, lunging
    hx, hy = 210 + 2 * math.sin(p + 0.5), 116 + bob + 3 * math.sin(p)
    capsule(b, (150, 84 + bob), (hx - 20, hy - 6), 23, 17, R_FUR, 0.0, seed=62)
    capsule(b, (156, 100 + bob), (hx - 18, hy + 6), 19, 14, R_FUR, -0.4, seed=63)
    for i, (x, y, tx, ty) in enumerate(((158, 66, 140, 46), (168, 68, 154, 44), (178, 74, 168, 52), (188, 80, 182, 60), (150, 70, 126, 54), (166, 94, 142, 82), (180, 100, 160, 100), (176, 112, 160, 122))):
        spike(b, (x - 4, y - 2), (x + 4, y + 3), (tx + math.sin(p + i), ty), R_FUR, 0.4 - 0.12 * (i % 3))
    tufts(b, [(176, 118 + bob), (196, 126 + bob), (208, 124 + bob)], 5, 8, (0.1, 1.0), R_FUR, -0.7, 8)
    jaw = (0.80, 1.05, 0.55, 0.95)[frame]
    head(b, hx, hy, 2.45, 0.2 + 0.03 * math.sin(p), jaw, frame, (1.0, 0.6, 1.4, 0.9)[frame])

    # Gleipnir: collar, fetter, snapped chains swinging
    c = (hx - 38, hy - 4)
    ax, ay = -0.33, 0.94
    cuff(b, (c[0], c[1] + 1), ax, ay, 15, 3.4)
    sw = math.sin(p)
    gleipnir(b, (c[0] + 5, c[1] + 16), (c[0] - 4 + sw * 10, c[1] + 28), (c[0] - 18 + sw * 12, GY - 9 + abs(sw) * 3))
    gleipnir(b, (c[0] - 5, c[1] - 14), (c[0] - 20 + sw * 6, c[1] - 24), (c[0] - 34 + sw * 9, c[1] - 10 + math.cos(p) * 5))
    fm = (wri[0] * 0.55 + fNF[0] * 0.45 - 1, wri[1] * 0.55 + (fNF[1] - 5) * 0.45)
    cuff(b, fm, 1.0, 0.0, 6.5, 2.6)
    gleipnir(b, (fm[0] - 6, fm[1] + 2), (fm[0] - 40 + math.cos(p) * 8, GY - 20), (fm[0] - 76 + math.sin(p) * 10, GY - 3))

    # ---- runes on the shoulder, glowing
    rb = (146, 82 + bob)
    glyphs = [[(0, 0), (0, 9), (4, 4), (0, 4)], [(10, 0), (10, 9), (14, 9)], [(22, 1), (28, 8), (22, 8), (28, 1)]]
    for gi, g in enumerate(glyphs):
        for j in range(len(g) - 1):
            (x0, y0), (x1, y1) = g[j], g[j + 1]
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            for k in range(n + 1):
                f = k / float(n)
                x, y = int(rb[0] + x0 + (x1 - x0) * f), int(rb[1] + y0 + (y1 - y0) * f)
                cell = b.get(x, y)
                if cell and cell[0] in (R_FUR, R_FURF):
                    put(b, x, y, R_RUNE, 3 + (1 if (frame + gi) % 2 == 0 else 0))
    b.src.append((rb[0] + 14, rb[1] + 5, 12, 'c'))

    # scars on the shoulder and flank
    for pts in (((120, 78 + bob), (136, 94 + bob), (140, 108 + bob)), ((92, 92 + bob), (100, 104 + bob), (98, 118 + bob)), ((126, 76 + bob), (142, 86 + bob))):
        for j in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[j], pts[j + 1]
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            for k in range(n + 1):
                f = k / float(n)
                x, y = int(x0 + (x1 - x0) * f), int(y0 + (y1 - y0) * f)
                cell = b.get(x, y)
                if cell and cell[0] == R_FUR and (x, y) != (0, 0):
                    put(b, x, y, R_FROST, 2 + (k % 2))
                    put(b, x + 1, y, R_FUR, 0)

    # ---- glow: eyes and runes cool, the mouth ember, recolouring nearby hide
    lvl = [(0, 0)] * (b.w * b.h)
    for (sx, sy, sr, kind) in b.src:
        for y in range(max(0, int(sy - sr)), min(b.h, int(sy + sr) + 1)):
            for x in range(max(0, int(sx - sr)), min(b.w, int(sx + sr) + 1)):
                d = math.hypot(x - sx, y - sy) / sr
                lv = 2 if d < 0.3 else (1 if d < (0.55 if kind == 'c' else 0.75) else 0)
                if lv > lvl[y * b.w + x][0]:
                    lvl[y * b.w + x] = (lv, 1 if kind == 'c' else 2)
    for i, cc in enumerate(b.cell):
        if cc and cc[0] == R_FUR and lvl[i][0]:
            b.cell[i] = (lvl[i][1], min(7, cc[1] + (0 if lvl[i][0] == 1 else 1)))

    # ---- second, cool rim light on every lower-right edge, then frost crust on upward-facing edges
    snap = list(b.cell)

    def at(x, y):
        return snap[y * b.w + x] if 0 <= x < b.w and 0 <= y < b.h else None
    for y in range(b.h):
        for x in range(b.w):
            cc = snap[y * b.w + x]
            if not cc or cc[0] not in (R_FUR, R_FURF, R_FURW):
                continue
            if at(x + 1, y) is None or at(x, y + 1) is None:
                if cc[1] >= 3 and cc[0] == R_FUR and at(x - 1, y) and at(x, y - 1):
                    b.cell[y * b.w + x] = (R_FURF, min(7, cc[1] + 2))
            up1, up2 = at(x, y - 1) is None, at(x, y - 2) is None
            hv = _hash(x, y, 31) % 100
            if up1 and hv < 88:
                b.cell[y * b.w + x] = (R_FROST, min(7, 4 + (hv % 3)))
            elif up2 and hv < 55:
                b.cell[y * b.w + x] = (R_FROST, 3 + (hv % 2))
            elif at(x, y - 3) is None and hv < 22:
                b.cell[y * b.w + x] = (R_FROST, 2)
    # frost-rimed clumps on the spine and shoulder
    for x in range(48, 200):
        for y in range(b.h):
            cc = b.cell[y * b.w + x]
            if cc:
                if cc[0] == R_FUR and _hash(x // 3, y // 3, 7) % 100 < 9 and y < tops.get(x, 90) + 12:
                    b.cell[y * b.w + x] = (R_FROST, 2 + _hash(x, y, 8) % 3)
                break

    # ---- ground rime and breath-sparkle
    for i in range(14):
        gx = 20 + (_hash(i, 5, 3) % 230)
        gy = GY + (_hash(i, 6, 3) % 3)
        if (i + frame) % 2 == 0 and not b.get(gx, gy):
            put(b, gx, gy, R_FROST, 3)
            put(b, gx + 1, gy, R_FROST, 2)

    # ---- assemble, with a selective outline in the darkest tone of what it surrounds
    out = Canvas(w, h)
    ox = max(0, (w - W_) // 2)
    for y in range(min(h, H_)):
        for x in range(min(w - ox, W_)):
            cc = b.cell[y * W_ + x]
            if cc:
                out.px[y * w + x + ox] = RAMPS[cc[0]][cc[1]] + (255,)
    for y in range(min(h, H_)):
        for x in range(min(w - ox, W_)):
            if b.cell[y * W_ + x] is None:
                best = None
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    cc = b.get(x + dx, y + dy)
                    if cc and cc[0] not in NOOUT:
                        if best is None or cc[1] < best[1]:
                            best = cc
                if best:
                    rid = best[0]
                    if rid in (R_BONE, R_MOUTH, R_TONGUE, R_BLOOD, R_FROST):
                        rid = R_FUR
                    out.px[y * w + x + ox] = RAMPS[rid][0] + (255,)
    return out
