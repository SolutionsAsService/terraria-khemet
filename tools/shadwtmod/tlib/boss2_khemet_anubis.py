"""boss2_khemet_anubis: Anubis, Judge of the Duat, redrawn at boss scale (176 x 250 per frame), second pass.

Same technique as the finished Greek bosses (boss2_minotaur helpers): every part is a set of cells shaded from a smoothed height field into an
8-tone hue-shifted ramp, then fur strokes, vertical linen pleats, gold engraving and bead rows are drawn along the form. Behind him: a sun-disc
halo with rays and two great shadowed wings of Ma'at feathers. A big jackal head, a small collar so the muscled torso reads, a billowing cloak
with deep folds and a gold hem, the scales held high, the was-scepter planted, soul wisps as three-step flames. Deterministic.
"""
import math
from .psprite import Canvas
from . import art
from .boss2_minotaur import (Rng, ramp8, c_poly, c_ell, c_cap, bez, c_bez, spline, fringe, paint, strokes, line_in, blend, glow, rotp)

JET = ramp8("#2a2d46", warm=0.60)          # jackal head and ears: blue-black fur, cool highlights
SKIN = ramp8("#5a4658", warm=0.07)         # body: plum-bronze skin so the muscles read against the head
GOLD = ramp8("#e0ae34")
LAPIS = ramp8("#2850b4", warm=0.55)
WTIP = ramp8("#1d2f78", warm=0.5)
TURQ = ramp8("#28b8a8", warm=0.45)
LINEN = ramp8("#e8e0c8", warm=0.12)
CLOAK = ramp8("#3a2f66", warm=0.62)
WING = ramp8("#1a1538", warm=0.55)
WING2 = ramp8("#2a2250", warm=0.58)
LINING = ramp8("#1c3a86", warm=0.55)
RED = ramp8("#c8283a", warm=0.05)
BONE = ramp8("#f0e8d0", warm=0.12)
SUN = ramp8("#a8402c", warm=0.30)
AMBER = (255, 170, 40)
CORE = [(150, 50, 10, 255), (255, 140, 20, 255), (255, 200, 70, 255), (255, 244, 190, 255)]
FL = [(16, 78, 120, 255), (30, 140, 190, 255), (90, 215, 240, 255), (232, 255, 255, 255)]   # soul flame: shell, body, inner, core

FR = [
    dict(br=0, ph=0.0, sway=0, tilt=0, cl=0, jaw=0, ew=0),
    dict(br=-1, ph=1.57, sway=2, tilt=3, cl=1, jaw=1, ew=1),
    dict(br=-2, ph=3.14, sway=4, tilt=0, cl=2, jaw=3, ew=2),
    dict(br=-1, ph=4.71, sway=2, tilt=-3, cl=1, jaw=1, ew=1),
]


def engrave(c, idx, rmp, x0, x1, y0, y1, ds=-3):
    """Chevron engraving inside a band of an already painted part."""
    for (x, y), i in idx.items():
        if x0 <= x <= x1 and y0 <= y <= y1 and (y + abs((x % 8) - 4)) % 5 == 0:
            c.set(x, y, rmp[max(0, min(7, i + ds))])


def shift(cells, dx, dy):
    return {(x + dx, y + dy) for (x, y) in cells}


def wisp(c, x, y, r, ph, tall=5.0):
    """Soul wisp drawn as a flame: dark teal shell, cyan body, pale inner flame, white core, with a faint glow on whatever is behind it."""
    sw_ = math.sin(ph)
    tip = (x + 4.5 * sw_, y - r * tall)
    c1 = (x + r * 1.1 * math.cos(ph * 1.3), y - r * tall * 0.35)
    c2 = (x - 3.2 * math.cos(ph), y - r * tall * 0.72)
    glow(c, x, y - r * 1.6, (60, 200, 235), radii=(r * 2.2, r * 3.4, r * 4.6), ts=(0.0, 0.0, 0.0))
    shell = c_ell(x, y, r + 1.2, r + 1.0) | c_bez((x, y), c1, c2, tip, r + 1.2, 0.4, 30)
    body = c_ell(x, y, r, r) | c_bez((x, y), c1, c2, (tip[0], tip[1] + 2.0), r, 0.3, 30)
    inner = c_ell(x, y + 0.5, r * 0.62, r * 0.62) | c_bez((x, y), c1, c2, (tip[0], tip[1] + r * 1.6), r * 0.62, 0.2, 26)
    core = c_ell(x, y + 0.8, r * 0.32, r * 0.32) | c_bez((x, y), c1, c2, (tip[0], tip[1] + r * 2.6), r * 0.3, 0.1, 18)
    for cells, col in ((shell, FL[0]), (body, FL[1]), (inner, FL[2]), (core, FL[3])):
        for (px, py) in cells:
            c.set(px, py, col)
    ex, ey = int(x - r * 0.25), int(y + 0.4)
    c.set(ex, ey, (20, 70, 110, 255))


LXL, LYL = -0.6, -0.8


def feather(c, p, ang, L, wd, rmp, tipr, tip_from=0.78):
    ca, sa = math.cos(ang), math.sin(ang)
    pr = (-sa, ca)

    def at(t, s):
        return (p[0] + ca * L * t + pr[0] * s, p[1] + sa * L * t + pr[1] * s)
    pts = [at(0, -wd * 0.35), at(0.35, -wd * 0.8), at(0.7, -wd), at(0.9, -wd * 0.62), at(0.985, -wd * 0.25), at(0.985, wd * 0.25), at(0.9, wd * 0.62), at(0.7, wd), at(0.35, wd * 0.8), at(0, wd * 0.35)]
    cells = c_poly(pts)
    idx = {}
    for (x, y) in cells:                                   # cheap cross-section shading: lit lower-left edge, shaded upper-right, dark root
        dx_, dy_ = x + 0.5 - p[0], y + 0.5 - p[1]
        u = (dx_ * ca + dy_ * sa) / L
        v = (dx_ * pr[0] + dy_ * pr[1]) / max(1.0, wd * (0.35 + 0.65 * min(1.0, u * 3)))
        lit = -(pr[0] * LXL + pr[1] * LYL)                  # which side of the feather faces the light
        t = 0.5 + 0.38 * lit * v * (1 if abs(v) < 1 else 0) - 0.15 * max(0.0, 1.0 - u * 4) + 0.1 * (0.5 - abs(v))
        i = max(0, min(7, int(t * 8)))
        idx[(x, y)] = i
        c.set(x, y, rmp[i])
    for (x, y) in cells:                                   # shadow cast onto what lies behind (lower-right edge)
        for q in ((x + 1, y + 1), (x + 1, y)):
            if q not in cells and c.get(q[0], q[1])[3]:
                pq = c.get(q[0], q[1])
                c.set(q[0], q[1], (int(pq[0] * 0.6), int(pq[1] * 0.62), int(pq[2] * 0.7), 255))
    for t in (0.12, 0.24, 0.36, 0.48, 0.6, 0.72):
        a0, a1 = at(t, 0), at(t + 0.13, -wd * 0.85 * (1 - t * 0.4))
        b1 = at(t + 0.13, wd * 0.85 * (1 - t * 0.4))
        line_in(c, idx, rmp, a0, a1, -1)
        line_in(c, idx, rmp, a0, b1, 1)
    line_in(c, idx, rmp, at(0, 0), at(0.97, 0), 2)
    for (x, y), i in idx.items():
        u = ((x + 0.5 - p[0]) * ca + (y + 0.5 - p[1]) * sa) / L
        if u > tip_from:
            c.set(x, y, GOLD[max(2, min(7, i))] if abs(u - tip_from) < 0.022 else tipr[max(0, min(7, i - 1 + (1 if u > 0.9 else 0)))])
    return idx


def _quant(c, n):
    """Weighted median-cut over the unique colours with a memoised mapping (same result style as art.quantize, much faster)."""
    cnt = {}
    for p in c.px:
        if p[3]:
            q = p[:3]
            cnt[q] = cnt.get(q, 0) + 1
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
        tot, acc, m = sum(w for _, w in b), 0, 1
        for k, (_, w) in enumerate(b):
            acc += w
            if acc >= tot / 2:
                m = max(1, min(len(b) - 1, k + 1))
                break
        boxes += [b[:m], b[m:]]
    pal = []
    for b in boxes:
        tw = sum(w for _, w in b)
        pal.append(tuple(sum(q[i] * w for q, w in b) // tw for i in range(3)))
    memo = {}
    for i, p in enumerate(c.px):
        if p[3]:
            k = p[:3]
            if k not in memo:
                memo[k] = min(pal, key=lambda q: (q[0] - k[0]) ** 2 + (q[1] - k[1]) ** 2 + (q[2] - k[2]) ** 2)
            c.px[i] = memo[k] + (255,)


def boss_anubis(frame, w=176, h=250):
    c = Canvas(w, h)
    P = FR[frame % 4]
    ph, br = P["ph"], P["br"]
    sw = math.sin(ph)
    co = math.cos(ph)
    CX = 88
    HX, HY = 92, 50 + br * 0.5
    S = 1.3                                              # head scale

    def T(x, y):                                       # upper body follows the breath, hips stay put
        k = max(0.0, min(1.0, (136 - y) / 70.0))
        return (x, y + br * k)

    def Hq(dx, dy):
        return (HX + dx * S, HY + dy * S)

    # ---------------------------------------------------------------- great wings of Ma'at feathers, shadowed, flapping gently
    fl = 0.07 * sw
    for side in (-1, 1):
        px0 = 62 if side < 0 else 114
        pv = (px0, 92 + br * 0.4)
        spec = [(-0.40, 54), (-0.05, 56), (0.25, 60), (0.52, 66), (0.82, 80), (1.12, 82), (1.38, 74)]
        for (a, L) in spec:
            a2 = a + fl + (0.10 if side > 0 else 0.0)
            L2 = L * (1.0 if side < 0 else 0.97)
            ang = math.pi + a2 if side < 0 else -a2
            feather(c, pv, ang, L2, 10.5, WING, WTIP)
        for (a, L) in spec[1:]:                            # smaller covert layer in a lighter violet
            a2 = a + fl * 0.6 + (0.10 if side > 0 else 0.0) + 0.05
            ang = math.pi + a2 if side < 0 else -a2
            feather(c, (pv[0] + (-4 if side < 0 else 4), pv[1] + 2), ang, L * 0.55, 7.5, WING2, WTIP, 0.7)
        # a gold sun-disc fleck row along the wing's leading edge
        for k in range(5):
            a2 = 1.25 - k * 0.2 + fl
            ang = math.pi + a2 if side < 0 else -a2
            q = (pv[0] + math.cos(ang) * (22 + k * 9), pv[1] + math.sin(ang) * (22 + k * 9))
            c.set(int(q[0]), int(q[1]), GOLD[6])

    # ---------------------------------------------------------------- sun-disc halo with rays (behind everything)
    hc_x, hc_y = 90, 50 + br * 0.5
    for k in range(18):
        a = k * (2 * math.pi / 18) + 0.1 * sw
        r0, r1 = 36, 44 + (7 if k % 2 == 0 else 2)
        ray = c_poly([(hc_x + math.cos(a - 0.07) * r0, hc_y + math.sin(a - 0.07) * r0), (hc_x + math.cos(a) * r1, hc_y + math.sin(a) * r1), (hc_x + math.cos(a + 0.07) * r0, hc_y + math.sin(a + 0.07) * r0)])
        paint(c, ray, GOLD, R=2, shadow=False, bias=-0.15)
    disc = c_ell(hc_x, hc_y, 37, 37)
    for (x, y) in disc:
        d = math.hypot(x + 0.5 - hc_x, y + 0.5 - hc_y) / 37.0
        c.set(x, y, SUN[max(0, min(7, int(1 + (1 - d) * 2.2 + (0.8 if (x + y) % 7 == 0 and d < 0.9 else 0))))] if d < 0.84 else GOLD[max(2, min(7, int(3 + (1 - (y - hc_y + 37) / 74.0) * 4)))] if d < 0.93 else SUN[0])
    for k in range(24):                                   # tiny hieroglyph ticks on the ring
        a = k * (math.pi / 12)
        x, y = int(hc_x + math.cos(a) * 35.2), int(hc_y + math.sin(a) * 35.2)
        c.set(x, y, GOLD[1])

    # ---------------------------------------------------------------- cloak, billowing on the wind to the right, deep folds, golden hem
    L = [(52, 78), (44, 112), (40 - 2 * sw, 160), (42 - 3 * sw, 214), (46 + 2 * co, 233)]
    Rr = [(124, 78), (140, 112), (154 + 5 * sw, 158), (162 + 7 * sw, 204), (156 + 8 * co, 228)]
    a, b = L[-1], Rr[-1]
    bottom = fringe(a, b, (0.35 * sw, 1.0), 17 + 3 * co, 9.0, 11 + frame)
    pts = [L[0]] + spline(L, 5, closed=False)[1:] + bottom[1:-1] + spline(Rr[::-1], 5, closed=False)[:-1] + [Rr[0]]
    pts = [(x, y + (br * max(0.0, (130 - y) / 60.0) if y < 130 else 0)) for (x, y) in pts]
    cl = c_poly(pts)
    idx = paint(c, cl, CLOAK, R=18, shadow=False, pw=0.6)
    for (x, y), i in list(idx.items()):                    # deep vertical folds: valleys cut dark, ridges catch the light
        xx = (x - 88) * (1.0 + (y - 78) * 0.0045)
        f = math.sin(xx * 0.30 + 0.9 * math.sin(y * 0.045 + ph) + 0.4)
        if f < -0.55:
            c.set(x, y, CLOAK[max(0, i - 3)])
        elif f < -0.2:
            c.set(x, y, CLOAK[max(0, i - 1)])
        elif f > 0.82:
            c.set(x, y, CLOAK[min(7, i + 2)])
    rg = Rng(5)
    strokes(c, idx, CLOAK, rg, 70, 14, lambda x, y: 1.57 + 0.18 * math.sin(y * 0.09 + ph) + (x - 90) * 0.004, dark=-2, light=1, jit=0.10, wide=False)
    for (x, y), i in idx.items():                          # lapis lining shows on the lower tatters
        if y > 206 + 3 * math.sin(x * 0.3 + ph) and i > 0:
            c.set(x, y, LINING[max(0, min(7, i))])
    for (x, y), i in idx.items():                          # golden hem: side edges and tatter edges
        edge = ((x - 2, y) not in cl) or ((x + 2, y) not in cl) or ((x, y + 2) not in cl and y > 150)
        if edge and y > 84:
            c.set(x, y, GOLD[max(2, min(7, i + 1 + (1 if (y // 3) % 2 else 0)))])
    for k in range(9):                                    # gold star-flecks stitched into the cloak
        sx, sy = rg.i(48, 146), rg.i(120, 205)
        if (sx, sy) in idx:
            c.set(sx, sy, GOLD[5])
            c.set(sx + 1, sy, GOLD[3])

    # ---------------------------------------------------------------- legs and sandals
    paint(c, c_cap((78, 196), (71, 238), 10.5, 7.0), SKIN)
    paint(c, c_cap((100, 196), (107, 238), 10.5, 7.0), SKIN)
    for (kx0, kx1, tx) in ((76, 70, -1), (102, 108, 1)):   # gold greaves with chevron engraving and a bright lip
        g = paint(c, c_cap((kx0, 211), (kx1, 234), 9.6, 7.8), GOLD)
        engrave(c, g, GOLD, 0, 400, 214, 231)
        for ddx in range(-9, 10):
            if (kx0 + ddx, 210) in g:
                c.set(kx0 + ddx, 210, GOLD[7])
    fl_ = c_poly([(58, 237), (76, 236), (82, 243), (82, 248), (52, 248), (53, 242)])
    fr_ = c_poly([(97, 236), (116, 237), (126, 245), (126, 248), (96, 248)])
    for cells in (fl_, fr_):
        i2 = paint(c, cells, LINEN, bias=-0.25)
        line_in(c, i2, GOLD, (60, 241), (80, 240), 0) if cells is fl_ else line_in(c, i2, GOLD, (100, 241), (122, 244), 0)
    for (x, y) in ((70, 240), (71, 240), (72, 240), (112, 241), (113, 241), (114, 241)):
        c.set(x, y, GOLD[6])

    # ---------------------------------------------------------------- shendyt kilt: clean vertical pleats, flaring and fluttering
    hem = lambda x, yb: yb + 6 * math.sin(ph + x * 0.2) + (x - 88) * 0.03 * sw
    top = 132
    kl = [(68, top), (108, top), (112, 160), (121 + 3 * sw, hem(119, 201))]
    for x in range(118, 59, -4):
        kl.append((x, hem(x, 200)))
    kl += [(55 - 2 * sw, hem(57, 199)), (62, 160)]
    kcells = c_poly(kl)
    idx = paint(c, kcells, LINEN, R=14, pw=0.7, bias=-0.05)
    for (x, y), i in idx.items():                          # vertical pleats, a dark crease then a lit fold
        xx = 88 + (x - 88) * (1.0 - (y - top) * 0.0016)
        m = int(math.floor(xx + 1.3 * math.sin(y * 0.1 + ph + xx * 0.12) * (y - top) / 60.0)) % 4
        c.set(x, y, LINEN[max(0, min(7, i + (-3 if m == 0 else (1 if m == 1 else (0 if m == 2 else -1)))))])
    for (x, y), i in idx.items():                          # gold hem band
        if y >= hem(x, 200) - 5.5 and y <= hem(x, 200) + 1:
            c.set(x, y, GOLD[max(2, min(7, i + (1 if (x // 2) % 2 else 0)))])
    ap = c_poly([(79, 134), (98, 134), (102, 168), (106, hem(104, 209)), (96, hem(96, 214)), (88, hem(88, 211)), (80, hem(80, 214)), (71, hem(71, 209)), (75, 168)])
    ai = paint(c, ap, LINEN, R=10, pw=0.8, bias=0.12)
    for (x, y), i in ai.items():
        if abs(x - 88) <= 1:
            c.set(x, y, LAPIS[min(7, 2 + i // 3)])
        elif abs(x - 88) == 2 or (y >= hem(x, 211) - 4):
            c.set(x, y, GOLD[min(7, 3 + i // 3)])
        elif (x + 1) % 4 == 0:
            c.set(x, y, LINEN[max(0, i - 3)])
    for tx in (80, 84, 92, 96):                           # beaded tassels
        ty = int(hem(tx, 214))
        for k in range(1, 6):
            c.set(tx, ty + k, (LAPIS if k % 2 else GOLD)[5 if k < 5 else 3])

    # ---------------------------------------------------------------- torso: bare muscled chest, abs, ribs (now clearly visible)
    tp = [(58, 78), (88, 72), (118, 78), (125, 90), (116, 106), (111, 122), (106, 136), (70, 136), (65, 122), (60, 106), (51, 90)]
    tp = [T(x, y) for (x, y) in spline(tp, 4)]
    paint(c, c_poly(tp), SKIN, R=18, pw=0.5)
    for (cx_, cy_, rx, ry, rot) in ((75, 92, 14, 10, 0.25), (101, 92, 14, 10, -0.25)):    # pectorals
        px, py = T(cx_, cy_)
        paint(c, c_ell(px, py, rx, ry, rot), SKIN, R=7, shadow=True, bias=0.06)
    for (dx_, dy_, rx, ry) in ((-37, -1, 8, 12), (37, -1, 8, 12)):                       # deltoids
        px, py = T(88 + dx_, 92 + dy_)
        paint(c, c_ell(px, py, rx, ry), SKIN, R=6, shadow=True, bias=0.05)
    for ry_ in (108, 116, 124):                                                           # abs
        for ax in (82, 94):
            px, py = T(ax, ry_)
            paint(c, c_ell(px, py, 5.6, 3.8), SKIN, R=3.2, shadow=True, bias=0.02)
    for (x0, y0, x1, y1) in ((88, 98, 88, 130), (68, 102, 74, 120), (108, 102, 102, 120)):  # linea alba, serratus
        a1, b1 = T(x0, y0), T(x1, y1)
        line_in(c, {(int(round(a1[0] + (b1[0] - a1[0]) * t / 40.0)), int(round(a1[1] + (b1[1] - a1[1]) * t / 40.0))): 3 for t in range(41)}, SKIN, a1, b1, -2)
    for dy in (0, 4, 8):
        for sx in (-1, 1):
            px, py = T(66 + (0 if sx < 0 else 44), 102 + dy)
            c.set(px, py, SKIN[1])
            c.set(px + sx * 1, py, SKIN[2])
    # scarab-and-ankh chest tattoo, a cool lapis glow across the sternum
    for k in range(-3, 4):
        px, py = T(88 + k * 2, 100)
        c.set(px, py + abs(k) // 2, LAPIS[5 - abs(k) // 2])
    # belt
    bp = c_poly([(66, 130), (110, 130), (111, 140), (88, 144), (65, 140)])
    bi = paint(c, bp, GOLD, R=5, pw=0.7)
    engrave(c, bi, GOLD, 0, 400, 131, 142, ds=-3)
    glow(c, 88, 137, (110, 190, 255), radii=(7.0, 10.0, 13.5), ts=(0.0, 0.0, 0.0))
    cells = c_ell(88, 137, 6, 5.2)
    paint(c, cells, LAPIS, R=5, shadow=False)
    for (x, y) in c_ell(88, 137, 7.6, 6.6) - cells:
        if c.get(x, y)[3]:
            c.set(x, y, GOLD[7 if x < 88 and y < 137 else 3])
    glow(c, 88, 137, (150, 215, 255), radii=(2.0, 4.0, 6.0), ts=(0.50, 0.0, 0.0))
    for (x, y) in ((86, 135), (87, 135), (86, 136)):
        c.set(x, y, (225, 245, 255, 255))
    # kilt glow wash from the jewel
    for (x, y) in c_ell(88, 148, 12, 6):
        blend(c, x, y, (120, 190, 255), 0.18 if (x + y) % 2 else 0.10)

    # ---------------------------------------------------------------- neck
    neck = c_poly([(78, 54), (100, 54), (103, 76), (75, 76)])
    paint(c, neck, JET, R=9, bias=-0.1)

    # ---------------------------------------------------------------- left arm (viewer left): grips the planted was-scepter
    sx_top = 30 + P["sway"] * 0.6
    sx_bot = 22
    hand = (31 + P["sway"] * 0.1, 140)
    sh = T(57, 88)
    elbow = (41, 114 + br * 0.3)
    paint(c, c_ell(sh[0] - 2, sh[1] - 2, 12, 11), SKIN, R=8, bias=0.05)                       # rounded shoulder cap
    paint(c, c_cap(sh, elbow, 10, 8.4), SKIN, R=8)
    paint(c, c_cap(elbow, hand, 8.2, 6.8), SKIN, R=6)

    def shaft(t):
        return (sx_bot + (sx_top - sx_bot) * t, 247 + (32 - 247) * t)
    sidx = paint(c, c_cap(shaft(0.0), shaft(1.0), 2.8, 2.8), GOLD, R=3, shadow=False)
    for (x, y), i in sidx.items():
        if (y // 4) % 5 == 0:
            c.set(x, y, GOLD[max(0, i - 3)])
    paint(c, c_cap(hand, (hand[0] - 1, 126), 7.2, 6.0), SKIN, R=5)                              # the gripping fist
    for k in range(3):
        c.set(int(hand[0] - 5), int(hand[1] - 3 + k * 3), SKIN[1])
    bi = paint(c, c_cap((elbow[0] - 1, elbow[1] + 8), (hand[0] + 1, hand[1] - 8), 8.0, 7.2), GOLD, R=6)
    engrave(c, bi, GOLD, 0, 400, 0, 400)
    ai = paint(c, c_cap((sh[0] - 4, sh[1] + 6), (sh[0] - 8, sh[1] + 12), 9.0, 8.8), GOLD, R=5)
    engrave(c, ai, GOLD, 0, 400, 0, 400)
    # was head: jackal-headed top with a tall ear and a forked foot
    tx, ty = sx_top, 32
    snout = c_poly([(tx - 15, ty - 2), (tx - 6, ty - 8), (tx + 6, ty - 10), (tx + 9, ty + 3), (tx + 3, ty + 9), (tx - 8, ty + 6), (tx - 14, ty + 3)])
    ear = c_poly([(tx + 1, ty - 9), (tx, ty - 24), (tx + 3, ty - 20), (tx + 6, ty - 26), (tx + 9, ty - 6)])
    fork = c_poly([(tx - 2, ty + 8), (tx - 8, ty + 18), (tx - 5, ty + 19), (tx, ty + 12), (tx + 4, ty + 19), (tx + 8, ty + 18), (tx + 4, ty + 8)])
    paint(c, fork, GOLD, R=3, shadow=False)
    paint(c, ear, GOLD, R=4, shadow=False)
    hi = paint(c, snout, GOLD, R=7, shadow=False, bias=0.05)
    paint(c, c_ell(tx - 12, ty - 1, 2.2, 2.0), JET, R=2, shadow=False)
    glow(c, tx + 1, ty - 3, AMBER, radii=(5.0, 8.0, 11.0), ts=(0.0, 0.32, 0.14))
    for (dx, dy, k) in ((0, 0, 1), (1, 0, 2), (-1, 0, 1), (0, -1, 1), (0, 1, 0), (1, -1, 1)):
        c.set(int(tx + dx), ty - 3 + dy, CORE[min(3, k + 1)] if (dx, dy) != (0, 0) else CORE[3])
    engrave(c, hi, GOLD, tx - 6, tx + 8, ty - 5, ty + 8, ds=-3)

    # ---------------------------------------------------------------- right arm: thrust high, a gold rod in the fist holds the scales aloft
    sh2 = T(119, 88)
    el2 = (138, 98 + br * 0.3)
    hd2 = (153, 74 + br * 0.2)
    paint(c, c_ell(sh2[0] + 2, sh2[1] - 2, 12, 11), SKIN, R=8, bias=0.05)
    paint(c, c_cap(sh2, el2, 10, 8.4), SKIN, R=8)
    paint(c, c_cap(el2, hd2, 8.2, 6.6), SKIN, R=6)
    bi = paint(c, c_cap((el2[0] + 3, el2[1] - 3), (hd2[0] - 3, hd2[1] + 4), 8.0, 7.2), GOLD, R=6)
    engrave(c, bi, GOLD, 0, 400, 0, 400)
    ai = paint(c, c_cap((sh2[0] + 4, sh2[1] + 6), (sh2[0] + 8, sh2[1] + 11), 9.0, 8.8), GOLD, R=5)
    engrave(c, ai, GOLD, 0, 400, 0, 400)
    pvx, pvy = 153, 54 + br * 0.2
    rod = paint(c, c_cap((pvx, pvy), (pvx, hd2[1] + 2), 2.0, 2.0), GOLD, R=2, shadow=False)
    paint(c, c_ell(hd2[0], hd2[1] + 1, 6.4, 5.6), SKIN, R=5)
    for k in range(3):
        c.set(int(hd2[0] - 6 + k), int(hd2[1] - 1 + k * 2), SKIN[1])
    # scales: a swaying beam on the rod, two chained pans, the heart and the feather
    tl = P["tilt"]
    bl, br_ = (pvx - 13, pvy + 1 + tl * 0.7), (pvx + 13, pvy + 1 - tl * 0.7)
    paint(c, c_cap(bl, br_, 1.8, 1.8), GOLD, R=2, shadow=False)
    paint(c, c_ell(pvx, pvy - 1, 3.6, 3.6), GOLD, R=3, shadow=False)
    glow(c, pvx, pvy - 1, (255, 230, 150), radii=(1.2, 2.6, 4.0), ts=(0.5, 0.2, 0.0))
    for (end, kind) in ((bl, "heart"), (br_, "feather")):
        py_ = end[1] + 21
        for k in range(0, 22, 2):
            t = k / 21.0
            c.set(int(end[0] - 7 * t), int(end[1] + 21 * t), GOLD[4 if k % 4 else 6])
            c.set(int(end[0] + 7 * t), int(end[1] + 21 * t), GOLD[4 if k % 4 else 6])
        paint(c, c_ell(end[0], end[1], 2.2, 2.2), GOLD, R=2, shadow=False)
        pan = c_poly([(end[0] - 8, py_), (end[0] + 8, py_), (end[0] + 5, py_ + 4), (end[0] - 5, py_ + 4)])
        paint(c, pan, GOLD, R=3, pw=0.7)
        for x in range(int(end[0] - 8), int(end[0] + 8)):
            c.set(x, int(py_), GOLD[7])
        if kind == "heart":
            hx_, hy_ = end[0], py_ - 5
            hc = c_ell(hx_ - 2.5, hy_ - 1.2, 3.0, 3.2) | c_ell(hx_ + 2.5, hy_ - 1.2, 3.0, 3.2) | c_poly([(hx_ - 5.4, hy_), (hx_ + 5.4, hy_), (hx_, hy_ + 6)])
            paint(c, hc, RED, R=4, shadow=False)
            glow(c, hx_, hy_, (255, 90, 90), radii=(3.0, 5.4, 7.6), ts=(0.0, 0.30, 0.12))
            c.set(int(hx_ - 2), int(hy_ - 2), (255, 220, 210, 255))
            c.set(int(hx_ - 1), int(hy_ - 2), (255, 190, 180, 255))
        else:
            fx, fy = end[0], py_ - 1
            fc = c_poly([(fx - 1, fy), (fx - 6, fy - 4), (fx - 5, fy - 9), (fx, fy - 15), (fx + 3, fy - 10), (fx + 3, fy - 5)])
            fi = paint(c, fc, BONE, R=4, shadow=False)
            line_in(c, fi, BONE, (fx - 1, fy), (fx, fy - 14), -3)
            for k in range(2, 12, 3):
                line_in(c, fi, BONE, (fx - 0.5, fy - k), (fx - 5, fy - k + 3), -1)
                line_in(c, fi, BONE, (fx - 0.5, fy - k), (fx + 3, fy - k + 2), 1)
            glow(c, fx, fy - 8, (255, 245, 200), radii=(3.0, 6.0, 9.0), ts=(0.0, 0.12, 0.05))

    # ---------------------------------------------------------------- wesekh collar: smaller, so the chest shows
    ccx, ccy = 88, 76 + br * 0.8
    CW, CH = 37.0, 20.0
    outer = c_ell(ccx, ccy, CW, CH)
    inner = c_ell(ccx, ccy - 7, 15, 11)
    cc = {(x, y) for (x, y) in (outer - inner) if y >= ccy - 9}
    cc = {(x, y) for (x, y) in cc if not (y < ccy - 3 and abs(x - ccx) < 21)}
    paint(c, cc, GOLD, R=4, shadow=True)
    for (x, y) in cc:
        dx, dy = (x + 0.5 - ccx) / CW, (y + 0.5 - ccy) / CH
        d = math.sqrt(dx * dx + dy * dy)
        ang = math.atan2(y + 0.5 - ccy, x + 0.5 - ccx)
        rowf = (d * CH - 1.0)
        row = int(rowf // 3.8)
        u = (ang * (d * CW)) / 3.4
        bu = u - math.floor(u)
        base = [GOLD, LAPIS, TURQ, GOLD, LAPIS, TURQ, GOLD][max(0, min(6, row))]
        tone = 4 if bu < 0.3 else (3 if bu < 0.7 else 1)
        sub = rowf - row * 3.8
        if sub < 0.9:
            tone = 1 if sub >= 0.0 else 0
            base = GOLD if row % 2 == 0 else base
        elif sub > 3.0:
            tone = min(tone, 2)
        if base is GOLD and row == 0:
            tone = 6 if bu < 0.5 else 4
        c.set(x, y, base[max(0, min(7, tone + (1 if (dx < 0 and dy < 0) else 0)))])
    for k in range(-8, 9):                              # pendants: small drops below the rim
        ang = 1.57 + k * 0.17
        px, py = ccx + math.cos(ang) * (CW + 1.6), ccy + math.sin(ang) * (CH + 1.6)
        for t in range(3):
            c.set(int(px), int(py + t), (GOLD if k % 2 else LAPIS)[6 - t * 2 if k % 2 else 5 - t])

    # ---------------------------------------------------------------- the jackal head, a big 3/4 view facing left
    jo = P["jaw"]

    def Hp(pts):
        return [Hq(x, y) for (x, y) in pts]
    e1 = c_poly(Hp([(-15, -11), (-3, -16), (-7, -29), (-12, -39), (-14, -35), (-17, -42), (-20, -34), (-22, -27), (-20, -19)]))
    e2 = c_poly(Hp([(4, -17), (16, -12), (20, -26), (21, -37), (17, -33), (14, -41), (10, -31), (7, -26)]))
    for (cells, seed, ang_) in ((e2, 41, -1.25), (e1, 42, -1.85)):
        ei = paint(c, cells, JET, R=6, shadow=True)
        strokes(c, ei, JET, Rng(seed), 30, 10, lambda x, y, a=ang_: a, dark=-2, light=2, jit=0.15, wide=True)
    in1 = c_poly(Hp([(-14, -14), (-7, -17), (-10, -28), (-14, -34), (-16, -26)]))
    in2 = c_poly(Hp([(7, -19), (14, -14), (17, -27), (13, -26), (10, -23)]))
    for cells in (in1, in2):
        ii = paint(c, cells, LAPIS, R=3, shadow=False, bias=-0.35)
        for (x, y), i in ii.items():
            if (x + y) % 4 == 0:
                c.set(x, y, LAPIS[min(7, i + 1)])
    skull = c_ell(HX, HY, 16 * S, 16 * S)
    si = paint(c, skull, JET, R=15, pw=0.5, shadow=True)
    strokes(c, si, JET, Rng(51), 140, 9, lambda x, y: -0.28 + (y - HY) * 0.02, dark=-2, light=2, jit=0.18)
    # cheek ruff: stiff fur tufts sweeping back from the jaw
    ruff = c_poly(Hp([(-6, 8), (2, 10), (10, 8), (9, 14), (15, 15), (11, 20), (13, 25), (6, 22), (3, 28), (-2, 22), (-8, 18)]))
    ri = paint(c, ruff, JET, R=6, shadow=True, bias=-0.1)
    strokes(c, ri, JET, Rng(55), 40, 8, lambda x, y: 0.9, dark=-2, light=2, jit=0.2, wide=True)
    # muzzle: long wedge with a lit bridge plane and a shaded side plane
    mz = c_cap(Hq(-10, 4), Hq(-34, 11), 8.2 * S, 4.2 * S) | c_poly(Hp([(-8, -6), (-24, 1), (-40, 7), (-8, 7)]))
    mi = paint(c, mz, JET, R=9, pw=0.5, bias=0.02)
    for (x, y), i in mi.items():
        lny = Hq(0, 0)[1] + (-1.0 + (HX - x) * 0.22 / S) * S - 0.0
        if y < lny - 3:
            c.set(x, y, JET[min(7, i + 1)])
        elif y > lny + 4:
            c.set(x, y, JET[max(0, i - 1)])
    strokes(c, mi, JET, Rng(52), 80, 8, lambda x, y: -0.20 + (y - HY) * 0.015, dark=-2, light=2, jit=0.12)
    line_in(c, mi, JET, Hq(-10, -3), Hq(-36, 5), 3)                   # lit bridge
    jaw = c_cap(Hq(-10, 12 + jo * 0.3), Hq(-33, 15 + jo * 0.8), 5.6 * S, 2.8 * S)
    ji = paint(c, jaw, JET, R=5, bias=-0.1, shadow=True)
    strokes(c, ji, JET, Rng(53), 28, 6, lambda x, y: -0.15, dark=-2, light=2, jit=0.1)
    for (x, y) in c_cap(Hq(-10, 10 + jo * 0.2), Hq(-33, 13 + jo * 0.6), 2.8 * S, 1.2 * S):  # mouth interior
        if (x, y) not in jaw and c.get(x, y)[3] == 0 and jo > 0:
            c.set(x, y, (120, 20, 30, 255) if y % 2 else (70, 10, 24, 255))
    nx_, ny_ = Hq(-36, 8)
    paint(c, c_ell(nx_, ny_, 5.2, 4.4), JET, R=3, shadow=False, bias=-0.35)
    c.set(int(nx_ - 1), int(ny_ - 2), (160, 170, 210, 255))
    c.set(int(nx_), int(ny_ - 2), (120, 130, 180, 255))
    c.set(int(nx_ - 2), int(ny_ + 1), (14, 12, 22, 255))
    for (dx_, dy_, fh) in ((-23, 11, 5 + jo // 2), (-31, 11, 6 + jo // 2), (-27, 18, -5), (-33, 18, -4)):   # fangs
        fx, fy = Hq(dx_, dy_)
        fy += jo * (0.3 if fh > 0 else 0.8)
        for k in range(abs(fh)):
            for dx in range(3 if k < abs(fh) - 2 else (2 if k < abs(fh) - 1 else 1)):
                c.set(int(fx + dx), int(fy + (k if fh > 0 else -k)), BONE[7 - min(3, k)] if dx == 0 else BONE[4])
    for k in range(5):                                                  # snarl wrinkles along the muzzle
        x0, y0 = Hq(-20 - k * 3, 4 - (k % 2))
        for t in range(3):
            c.set(int(x0 - t), int(y0 + t * 0.5), JET[1])

    def kohl(p0, p1, p2):
        for k in range(36):
            t = k / 35.0
            x, y = bez(p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), p1, p2, t)
            c.set(int(x), int(y), GOLD[6 if k % 5 else 4])
            c.set(int(x), int(y) + 1, GOLD[3])
    kohl(Hq(-8, -3), Hq(2, -8), Hq(15, -9))
    kohl(Hq(-12, 4), Hq(-2, 9), Hq(14, 6))
    kohl(Hq(-30, 4), Hq(-27, 6), Hq(-24, 7))
    # eyes: glowing amber, slit pupils, a heavy angry brow
    pulse = P["ew"]
    for (dx_, dy_, rx, ry) in ((-13, -1, 6.6, 3.3), (-27, 2.5, 4.2, 2.3)):
        ex, ey = Hq(dx_, dy_)
        glow(c, ex, ey, AMBER, radii=(rx + 1.4, rx + 3.6 + pulse * 0.4, rx + 6.0 + pulse * 0.8), ts=(0.0, 0.30, 0.12))
        for (x, y) in c_ell(ex, ey, rx, ry, -0.34):
            d = math.hypot(x + 0.5 - ex, y + 0.5 - ey) / rx
            c.set(x, y, CORE[3] if d < 0.35 else (CORE[2] if d < 0.62 else (CORE[1] if d < 0.85 else CORE[0])))
        for k in range(-1, 2):
            c.set(int(ex - 1), int(ey + k), (40, 10, 10, 255))
        for k in range(int(rx * 2)):                                    # brow ridge cutting down over the eye
            c.set(int(ex - rx + k), int(ey - ry - 1.2 + k * 0.18 * (1 if dx_ < -20 else -1) + (rx * 0.5 if False else 0) - 0.5), JET[0])
            c.set(int(ex - rx + k), int(ey - ry - 2.2 + k * 0.18 * (1 if dx_ < -20 else -1)), JET[2])
    fil = {(x, y) for (x, y) in skull if abs(y - (HY - 11 * S - (x - HX) * 0.1)) < 1.8}
    for (x, y) in fil:
        c.set(x, y, GOLD[6 if x % 3 else 4])
    c.set(int(HX + 17), int(HY - 14), GOLD[7])
    gx, gy = Hq(4, -12)                                                  # forehead jewel on the fillet
    paint(c, c_ell(gx, gy, 2.6, 2.6), TURQ, R=2, shadow=False)
    c.set(int(gx - 1), int(gy - 1), (210, 255, 245, 255))

    # ---------------------------------------------------------------- soul wisps (flames) and drifting sand
    for (bx, by, r, k, tl_) in ((16, 128, 4, 0.0, 5.5), (160, 140, 4, 2.0, 5.0), (20, 206, 3.5, 4.0, 5.0), (156, 218, 4, 1.0, 5.0), (30, 40, 3, 3.0, 5.0)):
        wisp(c, bx + 4 * math.sin(ph + k), by + 5 * math.cos(ph + k * 1.3), r, ph + k, tl_)
    rg = Rng(90 + frame)
    for k in range(14):
        x, y = rg.i(20, 160), rg.i(190, 246)
        col = (214, 186, 124, 255) if k % 3 else (160, 130, 84, 255)
        c.set(x, y, col)
        c.set(x + 1, y, col)

    # ---------------------------------------------------------------- finishing: cool second light, remove strays, selective outline, tight palette
    src = list(c.px)
    for y in range(h):
        for x in range(w):
            p = src[y * w + x]
            if p[3] == 0:
                continue
            rr_ = src[y * w + x + 1][3] == 0 if x + 1 < w else True
            dd_ = src[(y + 1) * w + x][3] == 0 if y + 1 < h else True
            if rr_ or dd_:
                c.px[y * w + x] = tuple(int(p[i] + ((100, 150, 235)[i] - p[i]) * 0.30) for i in range(3)) + (255,)
    for _ in range(2):
        src = list(c.px)
        for y in range(h):
            for x in range(w):
                if src[y * w + x][3]:
                    n = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + dx < w and 0 <= y + dy < h and src[(y + dy) * w + x + dx][3])
                    if n == 0:
                        c.px[y * w + x] = (0, 0, 0, 0)
    art.outline_sel(c, 0.30)
    _quant(c, 110)
    return c
