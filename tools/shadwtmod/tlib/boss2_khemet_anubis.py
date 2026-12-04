"""boss2_khemet_anubis: Anubis, Judge of the Duat, redrawn at boss scale (176 x 250 per frame).

Same technique as the finished Greek bosses (boss2_minotaur helpers): every part is a set of cells shaded from a smoothed height field into an
8-tone hue-shifted ramp, then fur strokes, linen pleats, gold engraving and bead rows are drawn along the form. Glow (eyes, scepter eye, heart,
belt jewel, soul wisps) falls off in steps, a cool second light rims the lower right, a selective outline closes the silhouette. Deterministic.
"""
import math
from .psprite import Canvas
from . import art
from .boss2_minotaur import (Rng, ramp8, c_poly, c_ell, c_cap, bez, c_bez, spline, fringe, paint, strokes, line_in, blend, glow, rotp)

JET = ramp8("#2a2d46", warm=0.60)          # jackal head and ears: blue-black fur, cool highlights
SKIN = ramp8("#4c4054", warm=0.07)         # body: dark plum-bronze skin so the muscles read against the head
GOLD = ramp8("#e0ae34")
LAPIS = ramp8("#2850b4", warm=0.55)
TURQ = ramp8("#28b8a8", warm=0.45)
LINEN = ramp8("#e8e0c8", warm=0.12)
CLOAK = ramp8("#322a58", warm=0.62)
LINING = ramp8("#1c3a86", warm=0.55)
WISP = ramp8("#46d2f0", warm=0.50)
RED = ramp8("#c8283a", warm=0.05)
BONE = ramp8("#f0e8d0", warm=0.12)
AMBER = (255, 170, 40)
CORE = [(150, 50, 10, 255), (255, 140, 20, 255), (255, 200, 70, 255), (255, 244, 190, 255)]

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


def wisp(c, x, y, r, ph):
    tail = [(x, y), (x + 3 * math.sin(ph) + r, y - r * 2.4), (x - 4 * math.cos(ph), y - r * 4.2), (x + 5 * math.sin(ph + 1), y - r * 6.0)]
    cells = c_ell(x, y, r, r) | c_bez(tail[0], tail[1], tail[2], tail[3], r * 0.95, 0.5, 26)
    idx = paint(c, cells, WISP, R=r * 1.3, shadow=False, pw=0.8)
    for (px, py), i in idx.items():
        if (px - x) ** 2 + (py - y) ** 2 <= (r * 0.45) ** 2:
            c.set(px, py, (230, 255, 255, 255))
    ex, ey = int(x - r * 0.2), int(y - r * 0.2)
    c.set(ex, ey, (20, 70, 110, 255))


def boss_anubis(frame, w=176, h=250):
    c = Canvas(w, h)
    P = FR[frame % 4]
    ph, br = P["ph"], P["br"]
    sw = math.sin(ph)
    co = math.cos(ph)
    CX = 88

    def T(x, y):                                       # upper body follows the breath, hips stay put
        k = max(0.0, min(1.0, (136 - y) / 70.0))
        return (x, y + br * k)

    # ---------------------------------------------------------------- cloak (behind everything), tattered, flutters on the wind
    L = [(52, 78), (42, 112), (36 - 2 * sw, 160), (38 - 3 * sw, 214), (44 + 2 * co, 232)]
    Rr = [(124, 78), (136, 112), (146 + 4 * sw, 158), (150 + 6 * sw, 204), (146 + 7 * co, 226)]
    a, b = L[-1], Rr[-1]
    bottom = fringe(a, b, (0.35 * sw, 1.0), 16 + 2 * co, 8.0, 7 + frame)
    pts = [L[0]] + spline(L, 5, closed=False)[1:] + bottom[1:-1] + spline(Rr[::-1], 5, closed=False)[:-1] + [Rr[0]]
    pts = [(x, y + (br * max(0.0, (130 - y) / 60.0) if y < 130 else 0)) for (x, y) in pts]
    cl = c_poly(pts)
    idx = paint(c, cl, CLOAK, R=16, shadow=False, pw=0.6)
    rg = Rng(5)
    strokes(c, idx, CLOAK, rg, 120, 20, lambda x, y: 1.57 + 0.18 * math.sin(y * 0.09 + ph) + (x - 90) * 0.003, dark=-2, light=1, jit=0.12)
    for (x, y), i in idx.items():                         # lapis lining shows on the lower tatters
        if y > 206 + 3 * math.sin(x * 0.3 + ph) and i > 0:
            c.set(x, y, LINING[max(0, min(7, i))])
    for k in range(7):                                    # gold star-flecks stitched into the cloak
        sx, sy = rg.i(46, 140), rg.i(120, 205)
        if (sx, sy) in idx:
            c.set(sx, sy, GOLD[5])

    # ---------------------------------------------------------------- legs and sandals
    idx = paint(c, c_cap((78, 196), (71, 238), 10.5, 7.0), SKIN)
    idx = paint(c, c_cap((100, 196), (107, 238), 10.5, 7.0), SKIN)
    for (kx0, kx1, tx) in ((76, 70, -1), (102, 108, 1)):   # gold greaves with chevron engraving and a bright lip
        g = paint(c, c_cap((kx0, 211), (kx1, 234), 9.6, 7.8), GOLD)
        engrave(c, g, GOLD, 0, 400, 214, 231)
        for ddx in range(-9, 10):
            if (kx0 + ddx, 210) in g:
                c.set(kx0 + ddx, 210, GOLD[7])
    fl = c_poly([(58, 237), (76, 236), (82, 243), (82, 248), (52, 248), (53, 242)])
    fr_ = c_poly([(97, 236), (116, 237), (126, 245), (126, 248), (96, 248)])
    for cells in (fl, fr_):
        i2 = paint(c, cells, LINEN, bias=-0.25)
        line_in(c, i2, GOLD, (60, 241), (80, 240), 0) if cells is fl else line_in(c, i2, GOLD, (100, 241), (122, 244), 0)
    for (x, y) in ((70, 240), (71, 240), (72, 240), (112, 241), (113, 241), (114, 241)):
        c.set(x, y, GOLD[6])

    # ---------------------------------------------------------------- shendyt kilt: pleated linen with a stiff front apron
    hem = lambda x, yb: yb + 4 * math.sin(ph + x * 0.22)
    top = 132
    kl = [(68, top), (108, top), (112, 160), (119, hem(119, 200))]
    for x in range(118, 59, -4):
        kl.append((x, hem(x, 199 + (x - 60) * 0.0)))
    kl += [(57, hem(57, 198)), (63, 160)]
    kcells = c_poly(kl)
    idx = paint(c, kcells, LINEN, R=14, pw=0.7, bias=-0.05)
    for (x, y), i in idx.items():                          # linen pleats: alternating light and shade, fanning out from the belt
        fan = (x - 88) * (1.0 + (y - top) * 0.011)
        k = int(math.floor(fan / 3.2 + 40)) % 4
        c.set(x, y, LINEN[max(0, min(7, i + (-2 if k == 0 else (-1 if k == 3 else (1 if k == 2 else 0)))))])
    for (x, y), i in idx.items():                          # gold hem band
        if y >= hem(x, 199) - 5.5 and y <= hem(x, 199) + 1:
            c.set(x, y, GOLD[max(2, min(7, i))])
    ap = c_poly([(79, 134), (98, 134), (102, 168), (106, hem(104, 208)), (96, hem(96, 213)), (88, hem(88, 210)), (80, hem(80, 213)), (71, hem(71, 208)), (75, 168)])
    ai = paint(c, ap, LINEN, R=10, pw=0.8, bias=0.12)
    for (x, y), i in ai.items():
        if abs(x - 88) <= 1:
            c.set(x, y, LAPIS[min(7, 2 + i // 3)])
        elif abs(x - 88) == 2 or (y >= hem(x, 210) - 4):
            c.set(x, y, GOLD[min(7, 3 + i // 3)])
        elif (x + y) % 6 == 0:
            c.set(x, y, LINEN[max(0, i - 2)])
    for tx in (80, 84, 92, 96):                           # beaded tassels
        ty = int(hem(tx, 213))
        for k in range(1, 6):
            c.set(tx, ty + k, (LAPIS if k % 2 else GOLD)[5 if k < 5 else 3])

    # ---------------------------------------------------------------- torso: bare muscled chest, abs, ribs
    tp = [(60, 74), (88, 70), (116, 74), (123, 88), (115, 106), (111, 122), (106, 136), (70, 136), (65, 122), (61, 106), (53, 88)]
    tp = [T(x, y) for (x, y) in spline(tp, 4)]
    tc = c_poly(tp)
    paint(c, tc, SKIN, R=18, pw=0.5)
    for (cx_, cy_, rx, ry, rot) in ((76, 90, 13, 10, 0.25), (100, 90, 13, 10, -0.25)):    # pectorals
        px, py = T(cx_, cy_)
        pi = paint(c, c_ell(px, py, rx, ry, rot), SKIN, R=7, shadow=True, bias=0.04)
    for ry_ in (106, 114, 122):                                                           # abs
        for ax in (82, 94):
            px, py = T(ax, ry_)
            paint(c, c_ell(px, py, 5.4, 3.7), SKIN, R=3.2, shadow=True, bias=0.0)
    for (x0, y0, x1, y1) in ((88, 98, 88, 130), (69, 104, 74, 118), (107, 104, 102, 118)):  # linea alba, serratus
        a1, b1 = T(x0, y0), T(x1, y1)
        line_in(c, {(int(round(a1[0] + (b1[0] - a1[0]) * t / 40.0)), int(round(a1[1] + (b1[1] - a1[1]) * t / 40.0))): 3 for t in range(41)}, SKIN, a1, b1, -2)
    for dy in (0, 4, 8):
        for sx in (-1, 1):
            px, py = T(66 + (0 if sx < 0 else 44), 100 + dy)
            c.set(px, py, SKIN[1])
            c.set(px + sx * 1, py, SKIN[2])
    # belt
    bp = c_poly([(66, 130 + br * 0), (110, 130), (111, 140), (88, 144), (65, 140)])
    bi = paint(c, bp, GOLD, R=5, pw=0.7)
    engrave(c, bi, GOLD, 0, 400, 131, 142, ds=-3)
    cells = c_ell(88, 137, 6, 5.2)
    li = paint(c, cells, LAPIS, R=5, shadow=False)
    glow(c, 88, 137, (120, 190, 255), radii=(2.0, 4.0, 6.0), ts=(0.40, 0.0, 0.0))
    for (x, y) in ((86, 135), (87, 135)):
        c.set(x, y, (200, 230, 255, 255))
    for (x, y) in c_ell(88, 137, 7.6, 6.6) - cells:
        if c.get(x, y)[3]:
            c.set(x, y, GOLD[7 if x < 88 and y < 137 else 3])

    # ---------------------------------------------------------------- neck
    neck = c_poly([(78, 52), (98, 52), (101, 72), (75, 72)])
    paint(c, neck, JET, R=9, bias=-0.1)

    # ---------------------------------------------------------------- left arm (viewer left): holds the was-scepter
    sx_top = 34 + P["sway"] - 2
    sx_bot = 22
    hand = (31 + P["sway"] * 0.12, 138)
    sh = T(58, 86)
    elbow = (42, 112 + br * 0.3)
    paint(c, c_cap(sh, elbow, 10, 8.4), SKIN, R=8)
    paint(c, c_cap(elbow, hand, 8.2, 6.8), SKIN, R=6)
    # scepter shaft
    def shaft(t):
        return (sx_bot + (sx_top - sx_bot) * t, 246 + (30 - 246) * t)
    sh_cells = c_cap(shaft(0.0), shaft(1.0), 2.8, 2.8)
    sidx = paint(c, sh_cells, GOLD, R=3, shadow=False)
    for (x, y), i in sidx.items():
        if (y // 4) % 5 == 0:
            c.set(x, y, GOLD[max(0, i - 3)])
    gg = paint(c, c_cap(hand, (hand[0] - 1, 124), 7.2, 6.0), SKIN, R=5)                      # the gripping fist
    for k in range(3):
        c.set(int(hand[0] - 5), int(hand[1] - 3 + k * 3), SKIN[1])
    # gold bracer + upper armlet, engraved
    bi = paint(c, c_cap((elbow[0] - 1, elbow[1] + 8), (hand[0] + 1, hand[1] - 8), 8.0, 7.2), GOLD, R=6)
    engrave(c, bi, GOLD, 0, 400, 0, 400)
    ai = paint(c, c_cap((sh[0] - 4, sh[1] + 6), (sh[0] - 8, sh[1] + 12), 9.0, 8.8), GOLD, R=5)
    engrave(c, ai, GOLD, 0, 400, 0, 400)
    # was head
    tx, ty = sx_top, 30
    snout = c_poly([(tx - 15, ty - 2), (tx - 6, ty - 8), (tx + 6, ty - 10), (tx + 9, ty + 3), (tx + 3, ty + 9), (tx - 8, ty + 6), (tx - 14, ty + 3)])
    ear = c_poly([(tx + 1, ty - 9), (tx, ty - 22), (tx + 6, ty - 24), (tx + 9, ty - 6)])
    fork = c_poly([(tx - 2, ty + 8), (tx - 8, ty + 18), (tx - 5, ty + 19), (tx, ty + 12), (tx + 4, ty + 19), (tx + 8, ty + 18), (tx + 4, ty + 8)])
    paint(c, fork, GOLD, R=3, shadow=False)
    paint(c, ear, GOLD, R=4, shadow=False)
    hi = paint(c, snout, GOLD, R=7, shadow=False, bias=0.05)
    paint(c, c_ell(tx - 12, ty - 1, 2.2, 2.0), JET, R=2, shadow=False)                        # nose
    glow(c, tx + 1, ty - 3, AMBER, radii=(5.0, 8.0, 11.0), ts=(0.0, 0.32, 0.14))
    for (dx, dy, k) in ((0, 0, 1), (1, 0, 2), (-1, 0, 1), (0, -1, 1), (0, 1, 0), (1, -1, 1)):
        c.set(tx + dx, ty - 3 + dy, CORE[min(3, k + 1)] if (dx, dy) != (0, 0) else CORE[3])
    engrave(c, hi, GOLD, tx - 6, tx + 8, ty - 5, ty + 8, ds=-3)

    # ---------------------------------------------------------------- right arm (viewer right): holds up the scales of judgement
    sh2 = T(118, 86)
    el2 = (136, 104 + br * 0.3)
    hd2 = (148, 100)
    paint(c, c_cap(sh2, el2, 10, 8.4), SKIN, R=8)
    paint(c, c_cap(el2, hd2, 8.2, 6.6), SKIN, R=6)
    bi = paint(c, c_cap((el2[0] + 3, el2[1] - 1), (hd2[0] - 3, hd2[1] + 1), 8.0, 7.2), GOLD, R=6)
    engrave(c, bi, GOLD, 0, 400, 0, 400)
    ai = paint(c, c_cap((sh2[0] + 4, sh2[1] + 6), (sh2[0] + 8, sh2[1] + 11), 9.0, 8.8), GOLD, R=5)
    engrave(c, ai, GOLD, 0, 400, 0, 400)
    paint(c, c_ell(hd2[0] + 2, hd2[1] + 2, 6.4, 5.6), SKIN, R=5)
    # scales: a hanging chain, a swaying beam, two chained pans
    pv = (hd2[0] + 2, 118)
    tl = P["tilt"]
    line_in(c, {(int(pv[0]), y): 3 for y in range(104, 119)}, GOLD, (pv[0], 105), (pv[0], 118), 0)
    for y in range(105, 119):
        c.set(int(pv[0]), y, GOLD[5 if y % 2 else 3])
    bl, br_ = (pv[0] - 19, pv[1] + tl * 0.7 - 0), (pv[0] + 19, pv[1] - tl * 0.7)
    paint(c, c_cap(bl, br_, 2.0, 2.0), GOLD, R=2, shadow=False)
    paint(c, c_ell(pv[0], pv[1], 3.4, 3.4), GOLD, R=3, shadow=False)
    for (end, kind) in ((bl, "heart"), (br_, "feather")):
        py_ = end[1] + 24 + (0 if kind == "heart" else 0)
        for k in range(0, 25, 2):                                           # two chains meeting at the beam end
            t = k / 24.0
            c.set(int(end[0] - 8 * t), int(end[1] + 24 * t), GOLD[4 if k % 4 else 6])
            c.set(int(end[0] + 8 * t), int(end[1] + 24 * t), GOLD[4 if k % 4 else 6])
        paint(c, c_ell(end[0], end[1], 2.2, 2.2), GOLD, R=2, shadow=False)
        pan = c_poly([(end[0] - 10, py_), (end[0] + 10, py_), (end[0] + 6, py_ + 4), (end[0] - 6, py_ + 4)])
        pi = paint(c, pan, GOLD, R=3, pw=0.7)
        for x in range(int(end[0] - 10), int(end[0] + 10)):
            c.set(x, int(py_), GOLD[7])
        if kind == "heart":
            hx, hy = end[0], py_ - 5
            hc = c_ell(hx - 2.5, hy - 1.2, 3.0, 3.2) | c_ell(hx + 2.5, hy - 1.2, 3.0, 3.2) | c_poly([(hx - 5.4, hy), (hx + 5.4, hy), (hx, hy + 6)])
            paint(c, hc, RED, R=4, shadow=False)
            glow(c, hx, hy, (255, 90, 90), radii=(3.0, 5.4, 7.6), ts=(0.0, 0.30, 0.12))
            c.set(int(hx - 2), int(hy - 2), (255, 220, 210, 255))
            c.set(int(hx - 1), int(hy - 2), (255, 190, 180, 255))
        else:
            fx, fy = end[0], py_ - 1
            fc = c_poly([(fx - 1, fy), (fx - 6, fy - 4), (fx - 5, fy - 9), (fx, fy - 15), (fx + 3, fy - 10), (fx + 3, fy - 5)])
            fi = paint(c, fc, BONE, R=4, shadow=False)
            line_in(c, fi, BONE, (fx - 1, fy), (fx, fy - 14), -3)
            for k in range(2, 12, 3):
                line_in(c, fi, BONE, (fx - 0.5, fy - k), (fx - 5, fy - k + 3), -1)
                line_in(c, fi, BONE, (fx - 0.5, fy - k), (fx + 3, fy - k + 2), 1)

    # ---------------------------------------------------------------- wesekh collar: concentric bead rows, broad gold and lapis
    ccx, ccy = 88, 79 + br * 0.8
    outer = c_ell(ccx, ccy, 47, 33)
    inner = c_ell(ccx, ccy - 10, 21, 17)
    cc = {(x, y) for (x, y) in (outer - inner) if y >= ccy - 17}
    cc = {(x, y) for (x, y) in cc if not (y < ccy - 5 and abs(x - ccx) < 26)}
    paint(c, cc, GOLD, R=4, shadow=True)
    for (x, y) in cc:
        dx, dy = (x + 0.5 - ccx) / 47.0, (y + 0.5 - ccy) / 33.0
        d = math.sqrt(dx * dx + dy * dy)               # 0 centre .. 1 outer edge
        ang = math.atan2(y + 0.5 - ccy, x + 0.5 - ccx)
        rowf = (d * 33.0 - 2.0)
        row = int(rowf // 4.2)
        u = (ang * (d * 47.0)) / 3.4                    # bead index along the arc
        bu = u - math.floor(u)
        base = [GOLD, LAPIS, TURQ, GOLD, LAPIS, TURQ, GOLD][max(0, min(6, row))]
        tone = 4 if bu < 0.3 else (3 if bu < 0.7 else 1)
        sub = rowf - row * 4.2
        if sub < 0.9:
            tone = 1 if sub >= 0.0 else 0
            base = GOLD if row % 2 == 0 else base
        elif sub > 3.2:
            tone = min(tone, 2)
        if base is GOLD and row == 0:
            tone = 6 if bu < 0.5 else 4
        c.set(x, y, base[max(0, min(7, tone + (1 if (dx < 0 and dy < 0) else 0)))])
    for (x, y) in cc:                                  # tear-drop pendants hang off the outer rim
        dx, dy = (x + 0.5 - ccx) / 47.0, (y + 0.5 - ccy) / 33.0
        if math.sqrt(dx * dx + dy * dy) > 0.9 and dy > 0.2:
            ang = math.atan2(y + 0.5 - ccy, x + 0.5 - ccx)
            if int(ang * 47 / 3.4) % 2 == 0:
                c.set(x, y, LAPIS[5 if dx < 0 else 3])
            else:
                c.set(x, y, GOLD[6 if dx < 0 else 3])
    # pendants proper: small drops below the rim
    for k in range(-9, 10):
        ang = 1.57 + k * 0.16
        px, py = ccx + math.cos(ang) * 49.0, ccy + math.sin(ang) * 35.5
        for t in range(3):
            c.set(int(px - math.cos(ang) * 0 + 0), int(py + t), (GOLD if k % 2 else LAPIS)[6 - t * 2 if k % 2 else 5 - t])

    # ---------------------------------------------------------------- the jackal head, a 3/4 view facing left
    hx, hy = 92, 41 + br * 0.5
    jo = P["jaw"]
    # ears first (behind the skull)
    for (pts, tipx) in (([(76, hy - 12), (88, hy - 18), (68 + 0 * sw, hy - 40 + 0)], 0), ([(98, hy - 18), (108, hy - 10), (110 + sw, hy - 38)], 1)):
        pass
    e1 = c_poly([(75, hy - 10), (90, hy - 17), (86, hy - 28), (73 - sw, hy - 43), (66 - sw, hy - 36 + 0), (70, hy - 24)])
    e2 = c_poly([(97, hy - 18), (110, hy - 12), (114 + sw, hy - 38), (107 + sw, hy - 43), (99, hy - 32)])
    for (cells, seed, ang_) in ((e2, 41, -1.25), (e1, 42, -1.85)):
        ei = paint(c, cells, JET, R=6, shadow=True)
        strokes(c, ei, JET, Rng(seed), 30, 9, lambda x, y, a=ang_: a, dark=-2, light=2, jit=0.15, wide=True)
    inner1 = c_poly([(76, hy - 15), (85, hy - 19), (82, hy - 27), (74 - sw, hy - 38), (72, hy - 28)])
    inner2 = c_poly([(100, hy - 21), (107, hy - 15), (110 + sw, hy - 33), (104 + sw, hy - 36)])
    for cells in (inner1, inner2):
        ii = paint(c, cells, LAPIS, R=4, shadow=False, bias=-0.1)
        for (x, y), i in ii.items():
            if (x + y) % 4 == 0:
                c.set(x, y, LAPIS[min(7, i + 1)])
    skull = c_ell(hx, hy, 18, 18.5)
    si = paint(c, skull, JET, R=14, pw=0.5, shadow=True)
    strokes(c, si, JET, Rng(51), 110, 9, lambda x, y: -0.28 + (y - hy) * 0.02, dark=-2, light=2, jit=0.18)
    # muzzle: a tapering wedge from the brow to a dark nose, with a lower jaw that drops on the attack frames
    mz = c_cap((82, hy + 4), (58, hy + 11), 10.5, 5.2) | c_poly([(80, hy - 6), (66, hy + 2), (54, hy + 7), (80, hy + 6)])
    mi = paint(c, mz, JET, R=8, pw=0.5, bias=0.02)
    strokes(c, mi, JET, Rng(52), 60, 8, lambda x, y: -0.20 + (y - hy) * 0.015, dark=-2, light=2, jit=0.12)
    jaw = c_cap((82, hy + 12 + jo * 0.5), (60, hy + 16 + jo), 7.4, 3.6)
    ji = paint(c, jaw, JET, R=5, bias=-0.1, shadow=True)
    strokes(c, ji, JET, Rng(53), 22, 6, lambda x, y: -0.15, dark=-2, light=2, jit=0.1)
    for (x, y) in c_cap((82, hy + 9 + jo * 0.3), (60, hy + 14 + jo * 0.6), 3.4, 1.3):      # mouth interior
        if (x, y) not in jaw and c.get(x, y)[3] == 0 and jo > 0:
            c.set(x, y, (120, 20, 30, 255) if y % 2 else (70, 10, 24, 255))
    paint(c, c_ell(53, hy + 7.0, 4.6, 3.9), JET, R=3, shadow=False, bias=-0.35)
    c.set(52, int(hy + 5), (150, 160, 200, 255))
    c.set(53, int(hy + 5), (120, 130, 180, 255))
    c.set(51, int(hy + 8), (14, 12, 22, 255))
    # fangs
    for (fx, fy, fh) in ((69, hy + 10 + jo * 0.3, 4 + jo // 2), (62, hy + 10 + jo * 0.5, 5 + jo // 2), (66, hy + 16 + jo * 0.8, -4), (60, hy + 16 + jo, -3)):
        for k in range(abs(fh)):
            for dx in range(2 if k < abs(fh) - 1 else 1):
                c.set(int(fx + dx), int(fy + (k if fh > 0 else -k)), BONE[7 - min(3, k)] if dx == 0 else BONE[4])
    # gold kohl eye-lines sweeping back along the skull, brow stripe and cheek line
    def kohl(p0, p1, p2):
        for k in range(31):
            t = k / 30.0
            x, y = bez(p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), p1, p2, t)
            c.set(int(x), int(y), GOLD[6 if k % 5 else 4])
            c.set(int(x), int(y) + 1, GOLD[3])
    kohl((78, hy - 4), (88, hy - 9), (106, hy - 9))
    kohl((74, hy + 4), (84, hy + 9), (104, hy + 6))
    for (x, y) in ((70, hy - 6), (71, hy - 7), (72, hy - 7), (73, hy - 6)):
        c.set(x, int(y), GOLD[7])
    # eyes
    pulse = P["ew"]
    for (ex, ey, rx, ry, big) in ((76, hy - 1, 5.4, 2.7, 1), (64, hy + 1.5, 3.4, 1.9, 0)):
        glow(c, ex, ey, AMBER, radii=(rx + 1.2, rx + 3.0 + pulse * 0.4, rx + 5.2 + pulse * 0.8), ts=(0.0, 0.30, 0.12))
        ec = c_ell(ex, ey, rx, ry, -0.32)
        for (x, y) in ec:
            d = math.hypot(x + 0.5 - ex, y + 0.5 - ey) / rx
            c.set(x, y, CORE[3] if d < 0.35 else (CORE[2] if d < 0.62 else (CORE[1] if d < 0.85 else CORE[0])))
        c.set(int(ex - 1), int(ey), (40, 10, 10, 255))
        c.set(int(ex), int(ey), (40, 10, 10, 255))
        if big:
            c.set(int(ex - 1), int(ey - 1), (40, 10, 10, 255))
    # gold ear-cuff and head fillet binding the skull
    fil = {(x, y) for (x, y) in skull if abs(y - (hy - 12 - (x - hx) * 0.1)) < 1.6}
    for (x, y) in fil:
        c.set(x, y, GOLD[6 if x % 3 else 4])
    c.set(int(hx + 14), int(hy - 11), GOLD[7])

    # ---------------------------------------------------------------- soul wisps and drifting sand
    for (bx, by, r, k) in ((16, 70, 4, 0.0), (156, 54, 4, 2.0), (18, 200, 3, 4.0), (158, 205, 4, 1.0), (118, 26, 3, 3.0)):
        wisp(c, bx + 4 * math.sin(ph + k), by + 6 * math.cos(ph * 1.0 + k * 1.3), r, ph + k)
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
    art.quantize(c, 100)
    return c
