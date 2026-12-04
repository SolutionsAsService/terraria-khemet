"""boss2_asgard_surtr: Surtr, Lord of Muspelheim, redrawn at boss scale (230 x 270 per frame).

A fire giant: obsidian skin split by magma seams, a horned iron-and-basalt helm over a face of embers, flame hair and beard, spiked pauldrons, a lava-crusted
kilt of charred plates and Laevateinn raised high. Parts are shaded from a height field into 8-tone hue-shifted ramps (boss2_minotaur's painter), flames are
layered tongues with seven heat steps, glow falls off in four steps, a cool blue second light rims the lower right, and a selective outline closes the shape.
Deterministic: every random choice comes from a seeded generator.
"""
import math
from .psprite import Canvas
from . import art
from .boss2_minotaur import (Rng, ramp8, c_poly, c_ell, c_cap, bez, c_bez, spline, fringe, paint, strokes, line_in, blend, rotp)

FIRE = [(30, 4, 10, 255), (84, 10, 12, 255), (150, 22, 12, 255), (222, 62, 12, 255), (255, 128, 22, 255), (255, 196, 64, 255), (255, 246, 176, 255)]
SKIN = ramp8("#2a2432")
BAS = ramp8("#46425a")
IRON = ramp8("#7c7a8a")
CHAR = ramp8("#54301f")
HORN = ramp8("#8c7e6e")
ASH = ramp8("#9a96a2")
HOTC = (255, 112, 34)

FRAMES = [
    dict(bob=0, A=0.03, fy=0, ph=0.0, hx=0, hy=0, jaw=1, lf=0, drip=9, hs=0),
    dict(bob=-2, A=0.11, fy=-5, ph=1.7, hx=1, hy=-1, jaw=2, lf=-2, drip=15, hs=1),
    dict(bob=-3, A=0.21, fy=-10, ph=3.4, hx=3, hy=-3, jaw=5, lf=-4, drip=6, hs=2),
    dict(bob=2, A=-0.03, fy=7, ph=5.0, hx=-2, hy=2, jaw=3, lf=3, drip=19, hs=3),
]


# ------------------------------------------------------------------ fire
def flame_cells(base, ang, L, wd, seed, sway, ph, scale):
    """One tongue: {(x, y): tone}. A swaying, lumpy taper whose heat falls from the spine to the edge and from the root to the tip."""
    dx, dy = math.cos(ang), math.sin(ang)
    px, py = -dy, dx
    steps = int(L * 1.6) + 2
    out = {}
    for k in range(steps + 1):
        t = k / float(steps)
        off = sway * math.sin(t * 4.2 + ph + seed) * t
        cx, cy = base[0] + dx * L * t + px * off, base[1] + dy * L * t + py * off
        hw = wd * (1 - t) ** 0.72 * (0.86 + 0.22 * math.sin(t * 9.0 + ph * 1.7 + seed * 2.1))
        if hw < 0.45:
            hw = 0.5 if t < 0.97 else 0.0
        if hw <= 0:
            continue
        r = int(hw) + 2
        for y in range(int(cy) - r, int(cy) + r + 1):
            for x in range(int(cx) - r, int(cx) + r + 1):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if d <= hw:
                    heat = (1 - d / hw) * 0.78 + (1 - t) * 0.34
                    i = max(0, min(6, int(heat * scale * 7.6)))
                    if (x, y) not in out or out[(x, y)] < i:
                        out[(x, y)] = i
    return out


def flame(c, base, ang, L, wd, seed=1, sway=3.0, ph=0.0, layers=True):
    """A tongue with nested hotter cores: dark red outer, orange mid, yellow-white heart."""
    sets = [(L, wd, 0.62, 0)]
    if layers:
        sets += [(L * 0.8, wd * 0.68, 0.86, 0.6), (L * 0.52, wd * 0.38, 1.12, 1.1)]
    for (l, w, sc, lag) in sets:
        for (x, y), i in flame_cells(base, ang, l, w, seed, sway * (1 - 0.1 * lag), ph, sc).items():
            c.set(x, y, FIRE[i])


def glow2(c, cx, cy, col, radii, ts):
    r = radii[-1]
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            for rr, t in zip(radii, ts):
                if d <= rr:
                    blend(c, x, y, col, t)
                    break


def cracks(c, idx, rg, n, length, bias=1.57, branch=0.10, seeds=None):
    """Magma seams: a wandering line, orange core, dark red lips, a soft warm halo."""
    keys = list(idx)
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
        for (x, y) in pts:
            if (x, y) in idx:
                core.add((x, y))
    lips = set()
    for (x, y) in core:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q in idx and q not in core:
                lips.add(q)
    for (x, y) in lips:
        blend(c, x, y, FIRE[2][:3], 0.55)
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
    cells = c_poly([base_a, tip, base_b])
    return paint(c, cells, rmp, R=4, shadow=False, bias=bias)


def plate_rivets(c, pts, rmp):
    for (x, y) in pts:
        c.set(x, y, rmp[7])
        c.set(x + 1, y + 1, rmp[0])


def _quant(c, n):
    """Median-cut to n colours (art.quantize's method), but each distinct colour is matched once."""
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


def _sc(pts, cx, cy, k):
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for (x, y) in pts]


def boss_surtr(frame, w=230, h=270):
    c = Canvas(w, h)
    P = FRAMES[frame % 4]
    off = P["bob"]
    ph = P["ph"]

    def T(x, y):                                  # the torso follows the breath, the waist and feet stay put
        k = max(0.0, min(1.0, (176 - y) / 100.0))
        return (x, y + off * k)

    def TT(pts):
        return [T(x, y) for (x, y) in pts]

    hx, hy = 106 + P["hx"], int(58 + P["hy"] + off * 0.7)

    # ---------------------------------------------------------------- mane of flame behind everything
    hair = [(-18, -24, -2.35, 34, 9), (-8, -32, -1.95, 30, 10), (5, -34, -1.55, 32, 11), (18, -30, -1.15, 30, 9), (28, -20, -0.75, 34, 8),
            (-26, -8, -2.8, 50, 10), (-24, 8, -3.0, 42, 9), (26, -6, -0.35, 44, 9), (-12, -8, -2.5, 54, 12), (14, -10, -0.75, 46, 11)]
    for k, (ox, oy, a, L, wd) in enumerate(hair):
        flame(c, (hx + ox, hy + oy), a + 0.12 * math.sin(ph + k), L + 5 * math.sin(ph * 1.3 + k * 2), wd, seed=k, sway=4 + (k % 3), ph=ph + k * 0.8)

    # ---------------------------------------------------------------- sword (behind the hand and arm)
    A = P["A"]
    F = (190, 110 + P["fy"])

    def S(x, y):
        return rotp((F[0] + x, F[1] + y), F, A)
    # blade
    outer_r, outer_l = [], []
    for k in range(13):
        t = k / 12.0
        yy = -18 - 90 * t
        hw = 13.0 + 4.0 * math.sin(min(1.0, t * 1.6) * 1.5) - 8.0 * max(0, t - 0.55) ** 1.2 * 2.0
        hw = max(0.8, hw) if t < 1 else 0.0
        nr = 1.6 if k % 2 else 0.0                                             # serrated on one side
        outer_r.append(S(hw + nr * (1 if t > 0.1 else 0), yy))
        outer_l.append(S(-hw, yy))
    tip = S(0, -118)
    pts = outer_l + [tip] + list(reversed(outer_r))
    blade = c_poly(pts)
    for (nx, ny, nr_) in ((7, -62, 2.2), (-6, -80, 2.0), (8, -44, 1.8)):      # nicks in the edge
        q = S(nx, ny)
        blade -= c_ell(q[0], q[1], nr_, nr_)
    bidx = paint(c, blade, IRON, R=9, shadow=False, bias=-0.08)
    ax = [S(0, -18), S(0, -104)]
    for (x, y), i in bidx.items():                                             # molten fuller down the blade
        u = abs((x + 0.5 - ax[0][0]) * math.cos(A) + (y + 0.5 - ax[0][1]) * math.sin(A))
        v = ((ax[0][1] - (y + 0.5)) * math.cos(A) + (x + 0.5 - ax[0][0]) * math.sin(A)) / 90.0
        lim = 3.9 - 3.0 * max(0.0, v - 0.2)
        if u < lim and v > 0.0:
            heat = 1.0 - u / lim
            c.set(x, y, FIRE[max(1, min(6, int(2 + heat * 4.9 - 1.1 * max(0.0, v - 0.55) * 2)))])
    for k in range(5):                                                         # edge glints
        a_ = S(-9.5 + 0.2 * k, -30 - k * 17)
        b_ = S(-9.5 + 0.2 * k, -38 - k * 17)
        line_in(c, bidx, IRON, a_, b_, 3)
    # crossguard: swept down horns
    gl = [S(-9, -16), S(-22, -17), S(-36, -10), S(-40, 2), S(-30, -4), S(-20, -4), S(-8, -5)]
    gr = [S(9, -16), S(22, -17), S(36, -10), S(40, 2), S(30, -4), S(20, -4), S(8, -5)]
    for g in (gl, gr):
        paint(c, c_poly(g), BAS, R=5, shadow=True)
    paint(c, c_ell(*S(0, -11), 9, 6, A), IRON, R=5, shadow=False)
    q = S(0, -11)
    c.set(q[0], q[1], FIRE[5])
    c.set(q[0] + 1, q[1], FIRE[4])
    # grip + pommel
    gp = c_cap(S(0, -4), S(0, 30), 3.2, 3.2)
    gi = paint(c, gp, CHAR, R=3.5, shadow=False)
    for k in range(7):
        for dx in (-2, -1, 0, 1, 2):
            p = S(dx, 0 + k * 4.2)
            if (int(p[0]), int(p[1])) in gi:
                c.set(int(p[0]), int(p[1]), CHAR[2 + (k % 2) * 3])
    pm = S(0, 33)
    paint(c, c_ell(pm[0], pm[1], 6, 6), BAS, R=5)
    glow2(c, pm[0], pm[1], HOTC, (1.6, 3.0), (0.9, 0.3))
    c.set(pm[0], pm[1], FIRE[6])
    # flames licking the blade
    for k in range(6):
        t = 0.14 + k * 0.15
        for side in ((1,) if k % 2 else (-1, 1)):
            b0 = S(side * 9.5 * (1 - t * 0.5), -18 - 90 * t)
            flame(c, b0, -1.57 - A + side * (0.55 + 0.1 * math.sin(ph + k)) + 0.2 * math.sin(ph * 1.1 + k * 2), 17 + 7 * ((k + frame) % 3) - 7 * t, 3.6 - 1.6 * t, seed=k * 3 + side, sway=2.2, ph=ph + k, layers=False)
    flame(c, S(0, -112), -1.57 - A * 0.5, 15 + 6 * math.sin(ph), 4.2, seed=77, sway=1.6, ph=ph, layers=True)

    # ---------------------------------------------------------------- legs (anchored)
    for (hip, knee, ank, tx, sx) in (((88, 198), (70, 230), (64, 252), 40, -1), ((142, 198), (160, 230), (166, 252), 188, 1)):
        idx = paint(c, c_cap(hip, knee, 21, 15), SKIN, R=14)
        cracks(c, idx, Rng(11 + sx), 6, 16, bias=1.5)
        idx = paint(c, c_cap(knee, ank, 15, 10), SKIN, R=10)
        gr_ = c_poly([(knee[0] - 12, knee[1] + 2), (knee[0] + 12, knee[1] + 2), (ank[0] + 10, ank[1] - 4), (ank[0] - 10, ank[1] - 4)])
        gi = paint(c, gr_, BAS, R=7, relief=1.2)
        for k in range(3):
            line_in(c, gi, BAS, (knee[0] - 10 + k * 3, knee[1] + 6 + k * 6), (knee[0] + 10 - k * 3, knee[1] + 6 + k * 6), -3)
        cracks(c, gi, Rng(15 + sx), 2, 9, bias=1.5)
        kn = [(knee[0] - 8, knee[1] - 8), (knee[0] + 8, knee[1] - 8), (knee[0] + 8, knee[1] + 6), (knee[0] - 8, knee[1] + 6)]
        paint(c, c_poly(kn), IRON, R=6, relief=1.2)
        spike(c, (knee[0] + sx * 7, knee[1] - 7), (knee[0] + sx * 7, knee[1] + 4), (knee[0] + sx * 22, knee[1] - 4), IRON)
        fx = ank[0]
        foot = [(fx - 12, ank[1] - 4), (fx + 12, ank[1] - 4), (fx + 14 + (sx > 0) * 14, 262), (fx + 20 * sx + (sx > 0) * 10, 266), (fx + 4 * sx, 267), (fx - 14 - (sx < 0) * 14, 266), (fx - 14 - (sx < 0) * 18, 261)]
        fidx = paint(c, c_poly(spline(foot, 3)), SKIN, R=8, relief=1.1)
        for k in range(3):                                                    # toe claws
            tx_ = fx + sx * (6 + k * 8)
            paint(c, c_poly([(tx_ - 3, 262), (tx_ + 3, 262), (tx_ + sx * 3, 269)]), IRON, R=3, shadow=False)
        cracks(c, fidx, Rng(19 + sx), 2, 7, bias=1.5)
        for k in range(3):
            flame(c, (ank[0] + sx * (k * 6 - 6), 262), -1.57 + 0.4 * sx * (k - 1), 12 + 4 * math.sin(ph + k + sx), 4, seed=k + sx, sway=2, ph=ph + k * 1.3)

    # ---------------------------------------------------------------- torso
    tp = TT(spline([(48, 92), (62, 76), (92, 70), (124, 70), (154, 74), (172, 90), (168, 114), (158, 142), (150, 172), (140, 190), (88, 190), (76, 172), (66, 142), (54, 114)], 6))
    tidx = paint(c, c_poly(tp), SKIN, R=26, relief=1.0)
    strokes(c, tidx, SKIN, Rng(41), 120, 7, lambda x, y: 1.57 - (x - 110) * 0.01, dark=-1, light=1, jit=0.3)
    for (cx0, sg) in ((88, -1), (134, 1)):                                    # pectorals
        x, y = T(cx0, 106)
        paint(c, c_ell(x, y, 19, 14, sg * 0.15), SKIN, R=10, relief=1.3)
    for r in range(3):
        for cx0, sg in ((94, -1), (128, 1)):
            x, y = T(cx0 + sg * r * 0.5, 134 + r * 14)
            paint(c, c_ell(x, y, 11 - r * 0.4, 6), SKIN, R=5, relief=1.2)
    cr = Rng(5)
    seeds = [T(112, 112), T(112, 112), T(112, 112), T(112, 112), T(112, 112), T(112, 112), T(86, 96), T(138, 96), T(92, 140), T(132, 140)]
    cracks(c, tidx, cr, 14, 26, bias=1.57, branch=0.14, seeds=seeds)
    cx_, cy_ = T(112, 112)                                                    # the heart-fire between the plates
    heart = c_ell(cx_, cy_, 6.5, 8.5)
    for (x, y) in heart:
        d = math.hypot((x + 0.5 - cx_) / 6.5, (y + 0.5 - cy_) / 8.5)
        c.set(x, y, FIRE[max(2, min(6, int(6.6 - d * 4.2)))])
    # chest straps with rivets
    strap = c_poly(TT([(56, 82), (70, 80), (150, 176), (136, 178)]))
    sidx = paint(c, strap, CHAR, R=5, relief=1.1, shadow=False)
    for k in range(6):
        px_, py_ = T(66 + k * 15, 88 + k * 17)
        plate_rivets(c, [(int(px_), int(py_))], IRON)
    # scars and plate scratches
    for (x0, y0, x1, y1) in ((60, 110, 70, 132), (150, 104, 142, 128), (80, 150, 96, 158)):
        line_in(c, tidx, SKIN, T(x0, y0), T(x1, y1), 2)
    # collar of basalt shards
    for sx, (x0, x1, tx_, ty_) in ((-1, (66, 84, 60, 56)), (1, (140, 158, 164, 56))):
        paint(c, c_poly([T(x0, 78), T(x1, 74), T(tx_, ty_)]), BAS, R=4, shadow=False)

    # ---------------------------------------------------------------- belt and kilt of charred plates
    bl = c_poly(TT([(70, 176), (156, 176), (158, 192), (68, 192)]))
    bidx2 = paint(c, bl, BAS, R=7, relief=1.1)
    cracks(c, bidx2, Rng(61), 3, 10, bias=0.0)
    plate_rivets(c, [(74 + k * 11, 180) for k in range(8) if 90 < 74 + k * 11 or 74 + k * 11 < 100], IRON)
    paint(c, c_ell(113, 184, 10, 10), IRON, R=8, relief=1.3)
    paint(c, c_ell(113, 184, 5, 6), CHAR, R=4, shadow=False)
    c.set(113, 184, FIRE[5]); c.set(113, 185, FIRE[4]); c.set(112, 184, FIRE[4]); c.set(114, 184, FIRE[3])
    gk = Rng(62)
    for i, x0 in enumerate(range(68, 150, 14)):
        ln = 36 + gk.i(0, 14) + (6 if i % 2 else 0)
        sw_ = 3 * math.sin(ph + i)
        quad = [(x0, 190), (x0 + 15, 190), (x0 + 14 + sw_, 190 + ln - 7), (x0 + 7 + sw_, 190 + ln), (x0 + 1 + sw_, 190 + ln - 7)]
        rm = BAS if i % 2 else CHAR
        pi = paint(c, c_poly(quad), rm, R=8, relief=1.1)
        for k in range(1, 4):
            line_in(c, pi, rm, (x0 + 2, 190 + k * 9), (x0 + 13, 190 + k * 9), -2)
        for (x, y) in list(pi.keys()):                                        # glowing char at the hem edge
            if y > 190 + ln - 9 and (x * 3 + y) % 3 != 0:
                blend(c, x, y, HOTC, 0.30 + 0.12 * ((x + i) % 2))
        cracks(c, pi, Rng(63 + i), 1, 12, bias=1.57)
    for k in range(6):                                                        # lava drips off the hem
        x = 72 + k * 15 + gk.i(-2, 2)
        for j in range(4 + (k + frame) % 4):
            c.set(x, 227 + j + (k % 3) * 2, FIRE[4 if j < 2 else 3])

    # ---------------------------------------------------------------- left arm (screen left), hangs with a flaming fist
    lf = P["lf"]
    sh_, el, hd = T(56, 98), (32, 138 + lf * 0.3), (30, 176 + lf)
    idx = paint(c, c_cap(sh_, el, 17, 14), SKIN, R=14)
    cracks(c, idx, Rng(71), 6, 18, bias=1.9)
    idx = paint(c, c_cap(el, hd, 14, 11.5), SKIN, R=11)
    vb = c_poly([(el[0] - 15, el[1] + 8), (el[0] + 15, el[1] + 6), (hd[0] + 12, hd[1] - 6), (hd[0] - 13, hd[1] - 6)])
    vi = paint(c, vb, BAS, R=8, relief=1.2)
    cracks(c, vi, Rng(72), 2, 9, bias=1.5)
    for k in range(3):
        line_in(c, vi, BAS, (el[0] - 12, el[1] + 14 + k * 7), (el[0] + 12, el[1] + 12 + k * 7), -3)
    for (sx_, sy_, dx_, dy_) in ((el[0] - 14, el[1] + 12, -14, -4), (el[0] - 14, el[1] + 22, -12, 8)):
        spike(c, (sx_ + 4, sy_ - 4), (sx_ + 4, sy_ + 4), (sx_ + dx_, sy_ + dy_), IRON)
    fi = paint(c, c_ell(hd[0], hd[1] + 8, 14, 12), SKIN, R=10, relief=1.2)
    for k in range(3):
        line_in(c, fi, SKIN, (hd[0] - 8 + k * 6, hd[1] + 4), (hd[0] - 8 + k * 6, hd[1] + 17), -3)
    cracks(c, fi, Rng(73), 2, 8, bias=1.57)
    flame(c, (hd[0] - 4, hd[1] + 2), -1.57 + 0.2 * math.sin(ph), 30 + 6 * math.sin(ph * 1.2), 7, seed=21, sway=3, ph=ph + 2)
    flame(c, (hd[0] + 7, hd[1] + 2), -1.57 + 0.5, 22 + 5 * math.sin(ph + 1), 5, seed=22, sway=3, ph=ph + 4)
    flame(c, (hd[0] - 12, hd[1] + 4), -1.57 - 0.5, 20 + 5 * math.sin(ph + 2), 5, seed=23, sway=3, ph=ph)

    # ---------------------------------------------------------------- left pauldron
    pl = c_poly(spline(TT(_sc([(16, 92), (22, 70), (48, 58), (76, 64), (84, 88), (70, 108), (38, 112)], 56, 86, 0.78)), 5))
    pli = paint(c, pl, BAS, R=15, relief=1.3)
    for k in range(4):
        line_in(c, pli, BAS, T(26 + k * 11, 66 + k * 2), T(22 + k * 11, 106), -3)
    cracks(c, pli, Rng(81), 3, 14, bias=1.4)
    for (b0, b1, tp_) in (((26, 74), (40, 62), (14, 22)), ((46, 62), (62, 62), (56, 18)), ((70, 66), (80, 76), (96, 40)), ((18, 82), (20, 96), (-2, 84))):
        spike(c, T(*_sc([b0], 56, 86, 0.78)[0]), T(*_sc([b1], 56, 86, 0.78)[0]), T(*tp_), BAS, bias=0.04)
        mx_, my_ = (b0[0] + b1[0] + tp_[0]) // 3, (b0[1] + b1[1] + tp_[1]) // 3
    pl2 = c_poly(spline(TT([(26, 100), (68, 100), (64, 116), (32, 118)]), 4))
    p2i = paint(c, pl2, IRON, R=8, relief=1.2)
    plate_rivets(c, [T(30, 112), T(48, 114), T(64, 112)], IRON)

    # ---------------------------------------------------------------- right arm raised around the grip
    el2 = T(178, 142)
    sh2 = T(156, 96)
    idx = paint(c, c_cap(sh2, el2, 17, 13.5), SKIN, R=14)
    cracks(c, idx, Rng(85), 6, 18, bias=0.8)
    fa_end = (F[0] - 1, F[1] + 8)
    idx = paint(c, c_cap(el2, fa_end, 13.5, 11), SKIN, R=11)
    mid = ((el2[0] + fa_end[0]) / 2, (el2[1] + fa_end[1]) / 2)
    vq = c_poly([(mid[0] - 14, mid[1] + 9), (mid[0] - 11, mid[1] - 10), (mid[0] + 12, mid[1] - 9), (mid[0] + 14, mid[1] + 10)])
    vi = paint(c, vq, BAS, R=8, relief=1.2)
    cracks(c, vi, Rng(86), 2, 8, bias=1.5)
    plate_rivets(c, [(int(mid[0] - 9), int(mid[1] - 5)), (int(mid[0] + 8), int(mid[1] - 5)), (int(mid[0]), int(mid[1] + 5))], IRON)
    fi = paint(c, c_ell(F[0], F[1] + 3, 13, 11), SKIN, R=10, relief=1.2)
    for k in range(4):
        line_in(c, fi, SKIN, (F[0] - 9 + k * 6, F[1] - 3), (F[0] - 9 + k * 6, F[1] + 9), -3)
    paint(c, c_poly([(F[0] - 14, F[1] + 2), (F[0] - 8, F[1] - 3), (F[0] - 6, F[1] + 5), (F[0] - 12, F[1] + 8)]), SKIN, R=3, shadow=False)
    for gt in (-40, -62, -84):
        glow2(c, S(0, gt)[0], S(0, gt)[1], HOTC, (5, 9, 13), (0.4, 0.2, 0.09))
    glow2(c, S(0, -20)[0], S(0, -20)[1], HOTC, (4, 8, 12), (0.55, 0.3, 0.14))

    # ---------------------------------------------------------------- right pauldron
    pr = c_poly(spline(TT(_sc([(130, 72), (150, 58), (174, 60), (184, 82), (174, 104), (146, 104), (132, 88)], 156, 86, 0.7)), 5))
    pri = paint(c, pr, BAS, R=15, relief=1.3)
    for k in range(4):
        line_in(c, pri, BAS, T(142 + k * 10, 62 + k), T(140 + k * 10, 102), -3)
    cracks(c, pri, Rng(88), 3, 14, bias=1.5)
    for (b0, b1, tp_) in (((140, 66), (154, 58), (136, 24)), ((160, 58), (176, 62), (170, 22)), ((176, 72), (184, 86), (204, 62))):
        spike(c, T(*_sc([b0], 156, 86, 0.7)[0]), T(*_sc([b1], 156, 86, 0.7)[0]), T(*tp_), BAS, bias=0.04)
    pr2 = c_poly(spline(TT([(142, 100), (176, 100), (172, 114), (148, 116)]), 4))
    paint(c, pr2, IRON, R=8, relief=1.2)
    plate_rivets(c, [T(146, 112), T(160, 114), T(172, 112)], IRON)

    for (fx_, fy_, fa_, fl_) in ((14, 22, -2.0, 18), (56, 18, -1.6, 16), (136, 24, -1.7, 18), (170, 22, -1.3, 20)):
        flame(c, T(fx_, fy_ + 2), fa_ + 0.15 * math.sin(ph + fx_), fl_ + 4 * math.sin(ph * 1.3 + fx_), 4, seed=fx_, sway=2, ph=ph + fx_ * 0.1, layers=False)
    # ---------------------------------------------------------------- the head
    jaw = P["jaw"]
    paint(c, c_ell(hx, hy + 22, 15, 11), SKIN, R=8)                            # neck
    face = spline([(hx - 18, hy - 10), (hx + 18, hy - 10), (hx + 20, hy + 8), (hx + 14, hy + 22), (hx + 6, hy + 28 + jaw * 0.6), (hx - 6, hy + 28 + jaw * 0.6), (hx - 14, hy + 22), (hx - 20, hy + 8)], 4)
    fcells = c_poly(face)
    paint(c, fcells, SKIN, R=14, relief=1.1)
    fr = Rng(95)
    for (x, y) in fcells:                                                       # a face of burning embers
        n_ = ((x * 31 + y * 17 + ((x // 3) * (y // 3)) * 13) % 11) / 11.0
        d = math.hypot((x - hx) / 20.0, (y - hy - 8) / 22.0)
        i = int((1.0 - d) * 4.2 + n_ * 2.4)
        c.set(x, y, FIRE[max(0, min(5, i))])
    cracks(c, fcells, Rng(96), 3, 7, bias=1.57, seeds=[(hx - 10, hy - 6), (hx + 10, hy - 6), (hx, hy + 6)])
    for sx in (-1, 1):                                                         # eyes: burning slits with a white-hot core and a falloff
        ex, ey = hx + sx * 9, hy + 1
        for dx in range(-4, 5):
            ok = abs(dx) <= 3
            if ok:
                c.set(ex + dx * sx, ey + (1 if abs(dx) == 3 else 0), FIRE[5])
        for dx in range(-2, 3):
            c.set(ex + dx, ey, FIRE[6])
            c.set(ex + dx, ey - 1, FIRE[4])
        glow2(c, ex + 0.5, ey + 0.5, (255, 214, 120), (3.0, 5.0, 7.2), (0.0, 0.26, 0.12))
    # helm: basalt dome, iron brow, crest, cheek plates, nose guard
    dome = c_poly(spline([(hx - 25, hy - 4), (hx - 24, hy - 24), (hx - 9, hy - 34), (hx + 9, hy - 34), (hx + 24, hy - 24), (hx + 25, hy - 4), (hx + 17, hy - 10), (hx, hy - 8), (hx - 17, hy - 10)], 4))
    di = paint(c, dome, BAS, R=16, relief=1.3)
    cracks(c, di, Rng(97), 2, 9, bias=1.2)
    crest = c_poly([(hx - 5, hy - 32), (hx + 5, hy - 32), (hx + 3, hy - 46 - P["hs"]), (hx - 2, hy - 50 - P["hs"])])
    paint(c, crest, IRON, R=5, shadow=False)
    brow = c_poly([(hx - 26, hy - 8), (hx + 26, hy - 8), (hx + 22, hy - 1), (hx, hy - 3), (hx - 22, hy - 1)])
    bri = paint(c, brow, IRON, R=5, relief=1.2)
    plate_rivets(c, [(hx - 20, hy - 6), (hx + 18, hy - 6), (hx - 7, hy - 6), (hx + 6, hy - 6)], IRON)
    for sx in (-1, 1):
        ck = c_poly([(hx + sx * 24, hy - 3), (hx + sx * 19, hy - 3), (hx + sx * 16, hy + 14), (hx + sx * 8, hy + 26), (hx + sx * 15, hy + 28), (hx + sx * 25, hy + 14)])
        ci = paint(c, ck, IRON, R=6, relief=1.2)
        line_in(c, ci, IRON, (hx + sx * 22, hy + 4), (hx + sx * 17, hy + 20), -3)
    ng = c_poly([(hx - 2, hy - 3), (hx + 2, hy - 3), (hx + 4, hy + 14), (hx, hy + 18), (hx - 4, hy + 14)])
    paint(c, ng, IRON, R=3, shadow=False)
    # mouth: a jagged maw of fire
    my = hy + 22
    mw = 8
    for x in range(-mw, mw + 1):
        for yy in range(0, 2 + jaw):
            c.set(hx + x, my + yy, FIRE[2 + (yy == 0) * 2 + (abs(x) < 4) * 1])
    for k in range(-3, 4):
        c.set(hx + k * 2, my, ASH[6]); c.set(hx + k * 2, my + 1 + jaw, ASH[5])
    # horns with growth rings
    hl = ((hx - 22, hy - 14), (hx - 52, hy - 14), (hx - 74, hy - 24), (hx - 80, hy - 56))
    hr = ((hx + 22, hy - 14), (hx + 44, hy - 18), (hx + 62, hy - 26), (hx + 56, hy - 54))
    for (pts, r0, r1, seed) in ((hl, 10, 1.0, 98), (hr, 9, 1.0, 99)):
        pts = tuple((p[0], p[1]) for p in pts)
        idx = paint(c, c_bez(pts[0], pts[1], pts[2], pts[3], r0, r1), HORN, R=8, relief=1.3)
        for t in (0.18, 0.3, 0.42, 0.54, 0.66, 0.78):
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
        for k in range(3):                                                     # heat blistering the tip
            x, y = bez(*pts, 0.86 + k * 0.05)
            blend(c, int(x), int(y), HOTC, 0.55 - k * 0.12)
        bx, by = pts[0]
        paint(c, c_ell(bx, by, 7, 8), IRON, R=5, relief=1.2)
    # molten drool and a beard and moustache of fire
    drp = P["drip"]
    dx0 = hx - 6
    for j in range(drp):
        c.set(dx0 + int(math.sin(j * 0.5 + ph) * 0.8), my + 3 + j, FIRE[4 if j % 5 else 5])
    c.set(dx0, my + 3 + drp, FIRE[5]); c.set(dx0, my + 4 + drp, FIRE[4]); c.set(dx0 + 1, my + 3 + drp, FIRE[3])
    for k, (ox, a, L, wd) in enumerate([(-12, 1.9, 32, 7), (-5, 1.65, 44, 8), (3, 1.5, 48, 9), (11, 1.3, 40, 8), (16, 1.1, 28, 6), (-17, 2.2, 24, 6)]):
        flame(c, (hx + ox, my + 4), a + 0.08 * math.sin(ph + k), L + 5 * math.sin(ph * 1.2 + k * 1.7), wd, seed=30 + k, sway=3 + (k % 2) * 2, ph=ph + k * 0.9)
    for sx in (-1, 1):
        flame(c, (hx + sx * 9, my - 1), 0.35 * sx + (1.57 if sx > 0 else 1.57) - 1.57 + (0 if sx > 0 else 2.78) - (0.35 * sx), 22, 4, seed=50 + sx, sway=2, ph=ph + sx, layers=False)

    # ---------------------------------------------------------------- cracks' light on the body + heart glow, then the cool second light
    glow2(c, cx_, cy_, HOTC, (6, 11, 17, 24), (0.55, 0.32, 0.18, 0.08))
    for sx in (-1, 1):
        glow2(c, hx + sx * 9 + 0.5, hy + 1.5, (255, 190, 90), (3, 6, 9), (0.0, 0.2, 0.1))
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
                c.px[y * w + x] = tuple(int(p[i] + ((96, 156, 236)[i] - p[i]) * 0.42) for i in range(3)) + (255,)
            elif dg_:
                c.px[y * w + x] = tuple(int(p[i] + ((96, 156, 236)[i] - p[i]) * 0.2) for i in range(3)) + (255,)

    # ---------------------------------------------------------------- embers drifting up
    rg = Rng(300)
    for k in range(34):
        x0 = rg.i(6, w - 8)
        y0 = rg.i(10, h - 40)
        sp = 3 + rg.i(0, 5)
        sw_ = rg.i(2, 5)
        x = x0 + int(math.sin(ph * 0.8 + k) * sw_)
        y = (y0 - sp * frame) % (h - 30) + 4
        hot = FIRE[4 + (k % 3 == 0)]
        if c.get(x, y)[3] == 0 and c.get(x + 1, y)[3] == 0:
            c.set(x, y, hot); c.set(x + 1, y, hot)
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
    _quant(c, 100)
    return c
