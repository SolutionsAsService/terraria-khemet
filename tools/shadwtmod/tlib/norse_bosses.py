"""norse_bosses: the four Asgard bosses drawn as Terraria-scale colossi (gdada Colossus run, 2026-11-29).

fenrir   150x112  ground walker, 4 legs on a real trot cycle, broken chains, Tyr's sword in the jaw
nidhogg  160x110  hovering S-wyrm of ring segments, bat wings on the shoulder, roots in the coils
surtr    100x140  basalt fire giant, magma seams, flame mane and beard, a two-handed flaming sword
hel      100x130  hovering queen, half living woman and half corpse, bone crown, robe into mist

Every boss is built from primitives (cells = sets of pixels) painted back to front with one light from the upper left.
The width and height passed in by the generator are ignored: each boss draws at its own size (see SIZES).
Faces RIGHT. 4 frames each (trot / wing beat / flame flicker / drift).
"""
import math
from .art import ramp, lit_cells, _mask, LIGHT
from .psprite import Canvas, hexc

SIZES = {"fenrir": (160, 112), "nidhogg": (160, 110), "surtr": (120, 150), "hel": (104, 128)}

DEEP = {}      # tone -> the darkest tone of its ramp: the colour of the outline and of the seam where a part overlaps another


def R(hexstr, four=False):
    """Five tones, or four when four=True (the top tone folds into the one below): keeps a boss under about 32 colours."""
    r = ramp(hexstr)
    if four:
        r = [r[0], r[1], r[2], r[3], r[3]]
    for t in r:
        DEEP[t] = r[0]
    return r


# ------------------------------------------------------------------ cell shapes
def disc(cx, cy, r):
    return {(x, y) for y in range(int(cy - r - 1), int(cy + r + 2)) for x in range(int(cx - r - 1), int(cx + r + 2)) if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r}


def ell(cx, cy, rx, ry):
    return {(x, y) for y in range(int(cy - ry - 1), int(cy + ry + 2)) for x in range(int(cx - rx - 1), int(cx + rx + 2))
            if ((x + .5 - cx) / max(rx, .5)) ** 2 + ((y + .5 - cy) / max(ry, .5)) ** 2 <= 1}


def poly(pts):
    return _mask(pts)


def cap(p0, p1, r0, r1):
    """A tapering limb between two points."""
    (x0, y0), (x1, y1) = p0, p1
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) * 1.2))
    out = set()
    for i in range(n + 1):
        t = i / n
        out |= disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * t)
    return out


def path_cells(pts, r0, r1):
    out = set()
    n = len(pts) - 1
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        out |= cap(a, b, r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n)
    return out


def spline(pts, per=8):
    """Catmull-Rom through pts."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per):
            t = k / per
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(pts[-1])
    return out


# ------------------------------------------------------------------ painting
def paint(c, cells, r, bias=0.0, flat=False, sep=False, light=LIGHT):
    """Lit paint of one mass; sep=True draws a dark seam on the pixels it overlaps along its edge (an inner outline)."""
    cells = {p for p in cells if 0 <= p[0] < c.w and 0 <= p[1] < c.h}
    if sep:
        for (x, y) in cells:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if q not in cells and c.get(*q)[3] > 0:
                    c.set(q[0], q[1], DEEP.get(c.get(*q), r[0]))
    lit_cells(c, cells, r, light, bias, flat)
    return cells


def fill(c, cells, col):
    for (x, y) in cells:
        c.set(x, y, col)


def outline(c):
    """A one pixel outline whose colour is the deepest tone of the ramp it touches: no new colours."""
    src = list(c.px)
    for y in range(c.h):
        for x in range(c.w):
            if src[y * c.w + x][3] == 0:
                best = None
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < c.w and 0 <= ny < c.h and src[ny * c.w + nx][3] > 0:
                        n = src[ny * c.w + nx]
                        if best is None or sum(n[:3]) < sum(best[:3]):
                            best = n
                if best is not None:
                    c.px[y * c.w + x] = DEEP.get(best, best)


def ik(h, f, l1, l2, bend):
    dx, dy = f[0] - h[0], f[1] - h[1]
    d0 = math.hypot(dx, dy) or 1e-6
    d = max(abs(l1 - l2) + .01, min(d0, l1 + l2 - .01))
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    hh = math.sqrt(max(0.0, l1 * l1 - a * a))
    ux, uy = dx / d0, dy / d0
    mx, my = h[0] + ux * a, h[1] + uy * a
    return (mx - uy * hh * bend, my + ux * hh * bend), (h[0] + ux * d, h[1] + uy * d)


def gait(t, off, A, H):
    """Foot offset (dx, lift) for a 4-frame trot: stance slides back, swing lifts forward."""
    u = (t + off) % 1.0
    if u < 0.5:
        return A * (1 - 4 * u), 0.0
    s = (u - 0.5) * 2
    return -A + 2 * A * s, H * math.sin(math.pi * s)


# ================================================================== FENRIR
FUR, FUR_L, STEEL = R("#4d5266", True), R("#8590a8", True), R("#b4c4d6", True)
IRON = FUR_L
GOLDH, BONE, MAW, EYEF = R("#d4a032", True), R("#eee6cf", True), R("#8a1c28", True), R("#ffa81c", True)
FOAM = STEEL[3]
SCAR = MAW[3]
GRIP = GOLDH


def _chain(c, pts, col=IRON):
    """Links of alternating orientation every 2 px (L5), the last one open."""
    for i, (x, y) in enumerate(pts):
        if i % 2 == 0:
            paint(c, ell(x, y, 2.4, 1.7), col)
        else:
            paint(c, ell(x, y, 1.5, 2.4), col, bias=-0.12)
    if pts:
        x, y = pts[-1]
        c.set(x + 2, y + 2, col[1]); c.set(x + 3, y + 3, col[3])


def fenrir(frame, w=0, h=0):
    W_, H_ = SIZES["fenrir"]
    c = Canvas(W_, H_)
    t = (frame % 4) / 4.0
    G = 108
    bob = round(1.5 * abs(math.sin(2 * math.pi * t * 2 + 0.6)))
    B = bob

    def leg(hx, hy, off, front, near, A=12, H=10):
        dx, lift = gait(t, off, A, H)
        foot = (hx + dx + (5 if front else -3), G - 3 - lift)
        hip = (hx, hy + B)
        knee, foot = ik(hip, foot, 27 if front else 26, 28 if front else 29, -1 if front else 1)
        b = 0.0 if near else -0.32
        cells = cap(hip, knee, 9 if front else 12, 6) | cap(knee, foot, 6, 4) | ell(foot[0] + 4, foot[1] + 1, 7.5, 3.4)
        paint(c, cells, FUR, bias=b, sep=near)
        if near and not front:
            ax, ay = (knee[0] * .3 + foot[0] * .7, knee[1] * .3 + foot[1] * .7)
            paint(c, cap((ax - 2.5, ay - .5), (ax + 2.5, ay + .5), 2.4, 2.4), IRON, sep=True)
            return (ax, ay + 2), foot
        return None, foot
    leg(98, 52, 0.5, True, False)
    leg(34, 52, 0.0, False, False)
    sw = math.sin(2 * math.pi * t) * 2.5
    paint(c, path_cells(spline([(24, 38 + B), (13, 34 + B + sw * .5), (5, 26 + B + sw), (2, 15 + B + sw)], 4), 6.0, 3.0), FUR, bias=-0.1)
    body = ell(58, 50 + B, 38, 17) | ell(88, 50 + B, 19, 21) | ell(34, 50 + B, 16, 17)
    neck = cap((90, 40 + B), (112, 40 + B), 14, 10)
    paint(c, body | neck, FUR)
    paint(c, ell(92, 62 + B, 12, 10) | ell(74, 63 + B, 20, 6), FUR_L, bias=-0.05)
    # hackles: bristles of uneven height in clumps, leaning back, following the back line
    top = {}
    for (x, y) in body | neck:
        if x not in top or y < top[x]:
            top[x] = y
    hs = [7, 11, 6, 13, 8, 5, 12, 9, 14, 7, 10, 6, 12, 8, 11, 5, 9, 13, 7]
    for i, x in enumerate(range(24, 112, 4)):
        if x not in top:
            continue
        y0 = top[x] + 4
        hh = hs[i % len(hs)] + (3 if 60 < x < 106 else 0)
        paint(c, poly([(x - 3, y0), (x - 4 - hh * .35, y0 - hh), (x + 2, y0)]), FUR_L, bias=-0.1 if i % 2 else 0.1, flat=True)
    ch_anchor = leg(34, 52, 0.5, False, True)[0]
    leg(98, 52, 0.0, True, True)
    # ears
    paint(c, poly([(100, 30 + B), (103, 13 + B), (111, 28 + B)]), FUR, bias=-0.3)
    paint(c, poly([(107, 30 + B), (114, 10 + B), (121, 30 + B)]), FUR, sep=True)
    c.set(114, 14 + B, (0, 0, 0, 0))
    # head: skull, brow, separate muzzle, a dropped jaw; Tyr's sword props the mouth open
    Bq = lambda pts: [(x, y + B) for x, y in pts]
    fill(c, poly(Bq([(128, 49), (156, 49), (155, 72), (134, 58)])), MAW[1])                      # the open mouth
    paint(c, poly(Bq([(120, 54), (132, 58), (157, 74), (154, 81), (136, 81), (120, 68)])), FUR, bias=-0.25, sep=True)   # lower jaw
    fill(c, ell(144, 66 + B, 7, 2.2), MAW[3])                                         # tongue
    paint(c, ell(121, 41 + B, 16, 14), FUR, sep=True)                                             # skull
    paint(c, poly(Bq([(127, 31), (150, 38), (157, 43), (156, 50), (129, 51)])), FUR, bias=0.05, sep=True)   # muzzle
    paint(c, poly(Bq([(130, 32), (149, 38), (150, 40), (131, 36)])), FUR_L, flat=True, bias=-0.1)         # lit bridge
    fill(c, ell(154, 42 + B, 2.6, 2.6), FUR[0])                                                    # nose
    paint(c, poly(Bq([(110, 34), (133, 36), (133, 39), (112, 38)])), FUR, bias=-0.6, flat=True)    # heavy brow
    paint(c, poly(Bq([(120, 40), (132, 39), (130, 45), (121, 44)])), EYEF, flat=True)              # slit eye
    c.rect(127, 41 + B, 130, 42 + B, EYEF[4])
    for x, ln in ((133, 8), (148, 10), (154, 7)):                                                   # upper fangs
        paint(c, poly(Bq([(x - 2, 49), (x + 2, 49), (x, 49 + ln)])), BONE, flat=True)
    for x, ln in ((142, 7), (150, 7)):                                                             # lower fangs
        paint(c, poly(Bq([(x - 2, 64 + (x - 142) * 2 // 3), (x + 2, 65 + (x - 142) * 2 // 3), (x, 64 + (x - 142) * 2 // 3 - ln)])), BONE, flat=True)
    c.line(147, 39 + B, 151, 46 + B, FUR[0])                                                       # old scar on the muzzle
    bx0, by0 = 141, 51 + B; tx, ty = 148, 4 + B
    paint(c, poly([(bx0 - 4, by0 - 1), (bx0 + 3, by0 - 1), (tx + 1, ty), (tx - 1, ty - 2)]), STEEL, sep=True)   # blade through the muzzle
    c.line(tx - 1, ty + 4, bx0, by0 - 5, STEEL[4])
    paint(c, cap((bx0, by0 + 1), (bx0 + 2, by0 + 14), 2.2, 2.2), GRIP, sep=True)                   # grip props the jaw
    paint(c, cap((bx0 - 5, by0), (bx0 + 5, by0), 1.7, 1.7), GOLDH, sep=True)                       # guard inside the mouth
    dr = 79 + B
    c.line(154, dr, 154, dr + 6 + (frame % 2), FOAM); c.line(153, dr + 7 + (frame % 2), 153, dr + 8 + (frame % 2), FOAM)   # drool
    # collar and chains
    collar = cap((100, 28 + B), (101, 52 + B), 2.4, 2.4) & neck
    paint(c, collar | cap((100, 50 + B), (102, 54 + B), 2.4, 2.4), IRON, sep=True)
    sg = math.sin(2 * math.pi * t) * 2
    pts = [(103 + sg * .3 * i / 2 + (3 if i > 7 else 0), 54 + B + i * 3.6) for i in range(13)]
    _chain(c, [(round(x), round(y)) for x, y in pts])
    if ch_anchor:
        ax, ay = ch_anchor
        tr = [(ax - 2 - i * 3.4, min(G - 1, ay + 3 + i * 2.2 + math.sin(i + t * 6) * 1.2)) for i in range(7)]
        _chain(c, [(round(x), round(y)) for x, y in tr])
    outline(c)
    return c


# ================================================================== NIDHOGG
WYRM, BELLY, MEMB = R("#2c4a3a", True), R("#9a9a58", True), R("#6a2e4a", True)
BONE_H, ROOT, WOODP, EYER, MAW2 = BONE, R("#6e4c2c", True), R("#d6bf86", True), R("#ff3a1c"), MAW


def _rot(pts, ang, o):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(o[0] + x * ca - y * sa, o[1] + x * sa + y * ca) for x, y in pts]








def nidhogg(frame, w=0, h=0):
    W_, H_ = SIZES["nidhogg"]
    c = Canvas(W_, H_)
    f = frame % 4
    ph = 2 * math.pi * f / 4
    base = [(118, 42), (104, 46), (88, 46), (70, 52), (52, 62), (42, 76), (48, 90), (66, 97), (88, 94), (106, 96), (122, 102), (136, 96), (147, 84)]
    pts = [(x, y + (2.0 if i > 1 else 0.8) * math.sin(ph - i * 0.6) + 1.5 * math.sin(ph + math.pi)) for i, (x, y) in enumerate(base)]
    sp = spline(pts, 7)
    # arc-length resample
    acc = [0.0]
    for i in range(1, len(sp)):
        acc.append(acc[-1] + math.hypot(sp[i][0] - sp[i - 1][0], sp[i][1] - sp[i - 1][1]))
    L = acc[-1]

    def at(s):
        s = max(0, min(L, s))
        for i in range(1, len(sp)):
            if acc[i] >= s:
                k = (s - acc[i - 1]) / max(1e-6, acc[i] - acc[i - 1])
                p = (sp[i - 1][0] + (sp[i][0] - sp[i - 1][0]) * k, sp[i - 1][1] + (sp[i][1] - sp[i - 1][1]) * k)
                tx, ty = sp[i][0] - sp[i - 1][0], sp[i][1] - sp[i - 1][1]
                n = math.hypot(tx, ty) or 1
                return p, (tx / n, ty / n)
        return sp[-1], (-1, 0)

    def rad(u):
        return 7.5 + 4.5 * math.sin(min(1, u / 0.3) * math.pi / 2) * (1 - max(0, (u - 0.35)) * 1.25) if u < 0.9 else 2
    shoulder, _ = at(L * 0.12)
    # ---- far wing (behind everything)
    def wing(S, phi, L1, tips, memb, bonec, far=False):
        phr = math.radians(phi)
        Wr = (S[0] + L1 * math.cos(phr), S[1] - L1 * math.sin(phr))
        tp = []
        for k, ln in enumerate(tips):
            psi = math.radians(phi + 72 + 22 * k)
            tp.append((Wr[0] + ln * math.cos(psi), Wr[1] - ln * math.sin(psi)))
        rear = (S[0] - 14, S[1] + 12)
        outline_pts = [S, Wr, tp[0]]
        for k in range(1, len(tp)):
            a, b = tp[k - 1], tp[k]
            mid = ((a[0] + b[0]) / 2 * 0.72 + Wr[0] * 0.28, (a[1] + b[1]) / 2 * 0.72 + Wr[1] * 0.28)
            outline_pts += [mid, b]
        a = tp[-1]
        outline_pts += [((a[0] + rear[0]) / 2 * .8 + Wr[0] * .1 + S[0] * .1, (a[1] + rear[1]) / 2 * .8 + Wr[1] * .1 + S[1] * .1), rear]
        paint(c, poly(outline_pts), memb, bias=-0.1 if not far else -0.35)
        for t_ in tp:
            paint(c, cap(Wr, t_, 1.5, 0.7), bonec, bias=-0.3 if far else 0.0)
        paint(c, cap(S, Wr, 2.6, 1.8), bonec, bias=-0.3 if far else 0.0)
        paint(c, poly([(Wr[0] - 2, Wr[1]), (Wr[0] + 1, Wr[1] - 6), (Wr[0] + 3, Wr[1] + 1)]), bonec, flat=True)
    phi = [95, 115, 135, 115][f]
    wing((shoulder[0] - 4, shoulder[1] - 2), phi + 14, 28, [26, 40, 40, 30], MEMB, WYRM, far=True)
    # ---- body: rings from the tail to the head
    n = int(L / 3.2)
    for i in range(n, -1, -1):
        s = L * i / n
        u = s / L
        p, (tx, ty) = at(s)
        r = 9 + 12 * u if u < 0.25 else 12 * (1 - (u - 0.25) / 0.75) + 2 * (u - 0.25) / 0.75
        bx, by = ty, -tx
        paint(c, disc(p[0], p[1], r), WYRM, bias=0.0)
        if i % 3 == 0 and r > 3.5 and u > 0.06:                       # dorsal spike on the back
            q = (p[0] - bx * r, p[1] - by * r)
            paint(c, poly([(q[0] - tx * 3 + bx * 1, q[1] - ty * 3 + by * 1), (q[0] + bx * -6 - tx * 1.5, q[1] + by * -6 - ty * 1.5), (q[0] + tx * 3 + bx * 1, q[1] + ty * 3 + by * 1)]), WYRM, bias=-0.1, flat=True)
        if u > 0.06 and r > 3:                                        # belly plate, the lighter ring on the underside
            paint(c, disc(p[0] + bx * r * 0.62, p[1] + by * r * 0.62, max(1.5, r * 0.38)), BELLY, bias=0.0 if i % 2 else -0.15)
    # ---- near wing over the back
    wing(shoulder, phi, 34, [34, 52, 52, 40], MEMB, WYRM)
    # ---- the head
    hp, (tx, ty) = at(0)
    ang = -0.06 + 0.05 * math.sin(ph)
    O = (hp[0] + 3, hp[1] + 1)
    jaw = 4 + 3 * (0.5 + 0.5 * math.sin(ph + 1))
    P = lambda pp: _rot(pp, ang, O)
    horn = spline([(0, -8), (-9, -12), (-19, -20), (-23, -33)], 4)
    paint(c, path_cells(_rot(horn, ang, O), 5.4, 0.9), BONE_H)
    horn2 = spline([(6, -9), (-1, -15), (-8, -22), (-11, -32)], 4)
    paint(c, path_cells(_rot(horn2, ang, O), 4.0, 0.9), BONE_H, bias=-0.3)
    paint(c, poly(P([(3, 6), (26, 8 + jaw), (32, 11 + jaw), (28, 14 + jaw), (8, 14)])), WYRM, bias=-0.2, sep=True)            # lower jaw
    fill(c, poly(P([(8, 3), (30, 3), (27, 9 + jaw), (9, 8)])), MAW2[1])
    paint(c, ell(O[0], O[1], 13, 10.5), WYRM, sep=True)
    paint(c, poly(P([(4, -8), (28, -4), (33, -1), (30, 3), (8, 4)])), WYRM, sep=True)                                              # snout
    for x, ln in ((14, 6), (21, 8), (27, 6)):
        paint(c, poly(P([(x - 2, 3), (x + 2, 3), (x + .5, 3 + ln)])), BONE_H, flat=True)
    for x, ln in ((17, 5), (25, 6)):
        q = P([(x, 9 + jaw), (x + 2, 9 + jaw - ln), (x + 4, 9 + jaw)])
        paint(c, poly(q), BONE_H, flat=True)
    for k in range(3):                                                                                                              # brow and jaw spikes
        paint(c, poly(P([(-6 + k * 6, -8), (-4 + k * 6 - 3, -13 - k % 2), (-1 + k * 6, -8)])), WYRM, bias=0.0, flat=True)
    e = P([(8, -3)])[0]
    paint(c, ell(e[0] + 1, e[1], 4.5, 3.2), EYER, flat=True)
    c.set(e[0], e[1], EYER[4]); c.set(e[0] + 1, e[1], EYER[4])
    c.line(e[0] - 5, e[1] - 4, e[0] + 6, e[1] - 2, WYRM[0])
    outline(c)
    return c


# ================================================================== SURTR
BAS, BAS_L, MAGMA = R("#4e4a58", True), R("#7a7388", True), R("#ff7418")


def _tongue(c, base, tip, wd, r, bias=0.0):
    (bx, by), (tx, ty) = base, tip
    n = math.hypot(tx - bx, ty - by) or 1
    px, py = -(ty - by) / n * wd, (tx - bx) / n * wd
    mid = ((bx + tx) / 2 + (tx - bx) * .0 + px * .25, (by + ty) / 2 + py * .25)
    return paint(c, poly([(bx - px, by - py), (mid[0] - px * .7, mid[1] - py * .7), (tx, ty), (mid[0] + px * .7, mid[1] + py * .7), (bx + px, by + py)]), r, bias=bias, flat=True)








def surtr(frame, w=0, h=0):
    W_, H_ = SIZES["surtr"]
    c = Canvas(W_, H_)
    f = frame % 4
    t = f / 4.0
    ph = 2 * math.pi * t
    G = 147
    b = round(1.3 * abs(math.sin(2 * math.pi * t * 2 + .6)))
    fl = lambda k, a=3: int(round(a * math.sin(ph * 2 + k * 1.9)))        # flicker offsets per flame tongue
    kk = lambda a, bq, u: (a[0] + (bq[0] - a[0]) * u, a[1] + (bq[1] - a[1]) * u)

    def seam(pts, hot=False):
        for i in range(len(pts) - 1):
            c.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], MAGMA[3] if not hot else MAGMA[4])

    HX, HY = 58, 25 + b                                                   # head centre
    # ---- flame mane streaming back from the skull (behind everything)
    for k in range(6):
        by = HY - 10 + k * 4.2
        ln = 24 - abs(k - 2.5) * 2.6 + fl(k, 3)
        _tongue(c, (HX - 6, by), (HX - 6 - ln, by - 9 + k * 1.4 + fl(k + 2, 2)), 4.2 - abs(k - 2.5) * .35, MAGMA, bias=-0.15 if k % 2 else 0.0)
    # ---- far arm: a heavy hanging arm with a fist wrapped in flame
    sh = (28, 50 + b)
    el = (17 + int(2 * math.sin(ph)), 71 + b)
    fi = (15 + int(3 * math.sin(ph)), 92 + b)
    paint(c, cap(sh, el, 10, 8) | cap(el, fi, 8, 7), BAS, bias=-0.3)
    paint(c, disc(fi[0], fi[1] + 4, 8.5), BAS, bias=-0.25, sep=True)
    for k in range(3):
        _tongue(c, (fi[0] - 5 + k * 5, fi[1] + 1), (fi[0] - 6 + k * 5 + fl(k, 1), fi[1] - 9 - (k % 2) * 3 + fl(k + 1, 2)), 2.4, MAGMA, bias=0.1)
    seam([(sh[0] - 3, sh[1] + 6), (el[0] + 1, el[1] - 2), (el[0] - 1, el[1] + 8)])
    # ---- legs
    def leg(hx, off, near):
        dx, lift = gait(t, off, 10, 9)
        foot = (hx + dx + 3, G - 5 - lift)
        hip = (hx, 90 + b)
        knee, foot = ik(hip, foot, 31, 31, -1)
        bb = 0.0 if near else -0.3
        paint(c, cap(hip, knee, 10, 8) | cap(knee, foot, 7.5, 6) | ell(foot[0] + 5, foot[1] + 1, 11, 5.5), BAS, bias=bb, sep=near)
        paint(c, disc(knee[0] + 3, knee[1], 5.5), BAS_L, bias=bb - .1, sep=True)                  # knee guard
        paint(c, cap((foot[0] - 4, foot[1] - 7), (foot[0] + 3, foot[1] - 7), 6.5, 6.5), BAS_L, bias=bb, sep=True)   # greave cuff
        seam([kk(hip, knee, .25), kk(hip, knee, .7), (knee[0] - 4, knee[1] + 2), kk(knee, foot, .55)], hot=near)
        return foot
    leg(42, 0.5, False)
    # ---- torso: a wide V, heavy chest, narrow waist
    torso = poly([(24, 44 + b), (40, 38 + b), (68, 38 + b), (84, 44 + b), (76, 66 + b), (68, 90 + b), (40, 90 + b), (32, 66 + b)])
    paint(c, torso | disc(29, 48 + b, 11.5) | disc(80, 48 + b, 12), BAS)
    paint(c, disc(29, 47 + b, 8.5) | disc(80, 47 + b, 9), BAS_L, bias=-0.1, sep=True)                 # pauldrons
    for (x, y) in ((24, 36), (31, 34), (78, 35), (85, 37)):                                           # pauldron spikes
        paint(c, poly([(x - 3, y + 8 + b), (x + (1 if x > 50 else -1), y - 5 + b), (x + 3, y + 8 + b)]), BAS_L, flat=True, bias=.1)
    paint(c, poly([(36, 46 + b), (53, 46 + b), (52, 70 + b), (39, 68 + b)]) | poly([(57, 46 + b), (74, 46 + b), (72, 68 + b), (57, 70 + b)]), BAS_L, bias=-0.1, sep=True)            # chest plates
    for i in range(3):                                                                                # abdomen plates
        paint(c, poly([(44, 72 + i * 6 + b), (66, 72 + i * 6 + b), (65, 76 + i * 6 + b), (45, 76 + i * 6 + b)]), BAS_L, bias=-0.25, sep=True)
    paint(c, poly([(36, 86 + b), (72, 86 + b), (74, 95 + b), (34, 95 + b)]), BAS_L, bias=-0.35, sep=True)    # belt
    paint(c, poly([(51, 87 + b), (59, 87 + b), (59, 94 + b), (51, 94 + b)]), MAGMA, flat=True)           # magma buckle
    paint(c, poly([(38, 95 + b), (72, 95 + b), (68, 108 + b), (54, 112 + b), (42, 108 + b)]), BAS, bias=-0.3, sep=True)   # tasset
    seam([(48, 42 + b), (51, 50 + b), (47, 58 + b), (53, 66 + b)])
    seam([(63, 44 + b), (60, 52 + b), (66, 58 + b), (62, 68 + b), (66, 82 + b)], hot=True)
    seam([(26, 44 + b), (30, 50 + b), (28, 55 + b)]); seam([(78, 43 + b), (82, 48 + b), (80, 54 + b)])
    # ---- near leg
    leg(64, 0.0, True)
    # ---- near arm to the sword grip
    H0 = (95, 78 + b)
    paint(c, cap((82, 50 + b), (93, 64 + b), 10, 8) | cap((93, 64 + b), (H0[0] - 1, H0[1] - 2), 8, 7), BAS, sep=True)
    seam([(84, 54 + b), (90, 62 + b), (93, 70 + b)], hot=True)
    # ---- sword: a broad lava blade, the outline-breaker
    tip = (113, 6)
    dx, dy = tip[0] - H0[0], tip[1] - H0[1]
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    nx, ny = -uy, ux
    bs = (H0[0] + ux * 9, H0[1] + uy * 9)
    paint(c, poly([(bs[0] + nx * 6.5, bs[1] + ny * 6.5), (tip[0] + nx * 3, tip[1] + ny * 3), (tip[0] + ux * 3, tip[1] + uy * 3 - 2), (tip[0] - nx * 3, tip[1] - ny * 3), (bs[0] - nx * 6.5, bs[1] - ny * 6.5)]), MAGMA, bias=0.05, sep=True)
    c.line(bs[0], bs[1], tip[0], tip[1], MAGMA[4])
    for k in range(6):                                                                                 # flame licking the edges only
        s = 8 + k * 9
        px, py = bs[0] + ux * s, bs[1] + uy * s
        for sd in (-1, 1):
            hgt = 5 + fl(k * 2 + (sd > 0), 2)
            _tongue(c, (px + nx * sd * 6, py + ny * sd * 6), (px + nx * sd * 7 + ux * 3 - 2, py + ny * sd * 7 + uy * 3 - hgt - 2), 2.2, MAGMA, bias=0.15 if sd > 0 else -0.1)
    paint(c, cap((H0[0] - nx * 10, H0[1] - ny * 10), (H0[0] + nx * 10, H0[1] + ny * 10), 2.5, 2.5), BAS_L, sep=True)     # cross guard
    paint(c, cap((H0[0] - ux * 6, H0[1] - uy * 6), (H0[0] + ux * 11, H0[1] + uy * 11), 2.4, 2.4), BAS, sep=True)
    paint(c, disc(H0[0] - ux * 9, H0[1] - uy * 9, 2.8), MAGMA, flat=True)
    # ---- head: basalt skull cap, a heavy brow, a face of flame, a beard of fire
    paint(c, cap((HX - 4, 38 + b), (HX - 4, 44 + b), 8, 8), BAS, bias=-.3)                          # neck
    for k in range(6):                                                                                  # beard
        bx_ = HX - 8 + k * 4.2
        _tongue(c, (bx_, HY + 9), (bx_ + 1 + fl(k, 2) + (3 if k > 3 else 0), HY + 22 + (4 - abs(k - 2.5) * 1.6) + fl(k + 1, 2)), 3.4, MAGMA, bias=-0.1 if k % 2 else 0.1)
    face = ell(HX + 1, HY + 6, 12, 14)
    paint(c, face, MAGMA, bias=-0.05, flat=True)
    paint(c, {p for p in face if p[0] < HX - 4 and p[1] > HY + 2}, MAGMA, bias=-0.45, flat=True)          # cheek shade
    for k in range(5):                                                                                  # crown of fire above the brow
        _tongue(c, (HX - 7 + k * 4.5, HY - 1), (HX - 8 + k * 4.5 + fl(k, 2), HY - 14 - (3 - abs(k - 2)) * 2 + fl(k + 3, 2)), 3.0, MAGMA, bias=0.1 if k % 2 else -0.1)
    paint(c, {p for p in face if p[0] < HX + 3 and HY + 5 < p[1] < HY + 12}, MAGMA, bias=0.35, flat=True)  # lit cheek
    paint(c, poly([(HX - 13, HY - 4), (HX + 18, HY - 4), (HX + 21, HY + 4), (HX - 9, HY + 5)]), BAS_L, bias=-0.15, sep=True)   # heavy brow ridge
    paint(c, poly([(HX - 11, HY + 1), (HX + 20, HY + 1), (HX + 21, HY + 4), (HX - 9, HY + 5)]), BAS, bias=-0.4, flat=True)
    paint(c, poly([(HX - 9, HY + 3), (HX + 16, HY + 3), (HX + 15, HY + 4), (HX - 9, HY + 5)]), BAS, bias=-0.55, flat=True)   # brow shadow
    fill(c, poly([(HX + 3, HY + 5), (HX + 16, HY + 5), (HX + 15, HY + 11), (HX + 4, HY + 9)]), BAS[0])     # eye socket
    fill(c, {(HX + 9 + i, HY + 7 + j) for i in range(4) for j in range(3)}, MAGMA[4]); fill(c, {(HX + 7 + i, HY + 8) for i in range(2)}, MAGMA[3])                  # white-hot eye
    paint(c, poly([(HX + 11, HY + 8), (HX + 18, HY + 15), (HX + 11, HY + 15)]), BAS, bias=0.0, flat=True)   # nose
    fill(c, poly([(HX + 1, HY + 17), (HX + 14, HY + 16), (HX + 14, HY + 19), (HX + 2, HY + 20)]), BAS[0])  # mouth
    for x in (HX + 4, HX + 8, HX + 12):
        c.set(x, HY + 17, MAGMA[4]); c.set(x, HY + 18, MAGMA[4])
    for sd, hx in ((0, HX - 11), (1, HX + 11)):                                                          # two horns sweeping out and up
        d = -1 if sd == 0 else 1
        hp = spline([(hx, HY - 2), (hx + d * 4, HY - 14), (hx + d * 8, HY - 22), (hx + d * 6, HY - 31)], 4)
        paint(c, path_cells(hp, 3.6, 0.9), BAS_L, bias=-0.15 * sd)
        _tongue(c, hp[-1], (hp[-1][0] + fl(sd, 1), hp[-1][1] - 8 + fl(sd + 1, 2)), 2.0, MAGMA)
    outline(c)
    return c


# ================================================================== HEL
DEADR, LIVER, SKINP, COLD = R("#35323e", True), R("#3e5a98", True), R("#cfe0ee", True), R("#5cc8f0")
CORPSE = HAIR = DEADR
MIST, MAWL = [(120, 140, 176, 255), (96, 116, 156, 255), (150, 170, 204, 255)], (120, 60, 90, 255)


def hel(frame, w=0, h=0):
    W_, H_ = SIZES["hel"]
    c = Canvas(W_, H_)
    f = frame % 4
    ph = 2 * math.pi * f / 4
    b = int(round(2 * math.sin(ph)))
    sway = math.sin(ph)
    SPL = 52                                                               # the split: dead to the left, living to the right
    half = lambda cells: ({p for p in cells if p[0] < SPL}, {p for p in cells if p[0] >= SPL})
    # ---- hair behind her: a long fall on each side of the face
    for k, (x0, dx, ln) in enumerate(((40, -5, 50), (45, -3, 44), (62, 14, 70), (64, 9, 78), (58, 17, 56))):
        pts = spline([(x0, 16 + b), (x0 + dx * .5, 40 + b), (x0 + dx + sway * 2.5 * (dx > 0), 40 + ln * .55 + b), (x0 + dx * .8 + sway * 4 * (dx > 0), 22 + ln + b)], 5)
        paint(c, path_cells(pts, 4.6 - (k % 2), 1.4), DEADR, bias=-0.2 + 0.1 * (k % 3))
    # ---- far arm (dead side): torn sleeve, bone forearm, open clawed hand
    paint(c, cap((38, 54 + b), (27, 72 + b), 7, 5.5), DEADR, bias=-0.25, sep=True)
    paint(c, cap((27, 72 + b), (22, 92 + b), 3.2, 2.8), BONE, sep=True)
    paint(c, ell(21, 96 + b, 4.6, 4.8), BONE, sep=True)
    for k in range(3):
        paint(c, cap((16 + k * 4.5, 99 + b), (14 + k * 4.5 - (k == 0) * 1.5, 108 + b + (k == 1)), 1.5, 1.0), BONE, flat=True)
    # ---- skirt: two clean panels with a dark wedge between them
    hemL = [(52, 116), (44, 110), (36, 116), (27, 109), (18, 115), (10, 108)]
    hemR = [(54, 116), (62, 110), (70, 116), (79, 109), (88, 115), (96, 108)]
    left = poly([(41, 80 + b), (52, 82 + b)] + [(x, y + b) for x, y in hemL] + [(17, 96 + b), (30, 88 + b)])
    right = poly([(63, 80 + b), (54, 82 + b)] + [(x, y + b) for x, y in hemR] + [(88, 96 + b), (76, 88 + b)])
    fill(c, poly([(48, 82 + b), (58, 82 + b), (57, 116 + b), (49, 116 + b)]), DEADR[0])
    paint(c, left, DEADR, bias=-0.05, sep=True)
    paint(c, right, LIVER, sep=True)
    for (x0, y0, x1, y1) in ((44, 86, 34, 108), (38, 84, 24, 104)):
        c.line(x0, y0 + b, x1, y1 + b, DEADR[0])
    for (x0, y0, x1, y1) in ((62, 86, 72, 108), (68, 86, 82, 106)):
        c.line(x0, y0 + b, x1, y1 + b, LIVER[0]); c.line(x0 + 1, y0 + b, x1 + 1, y1 + b, LIVER[3])
    # ---- bodice: ribs showing on the dead side, a pale shoulder on the living side
    torso = poly([(33, 52 + b), (71, 52 + b), (62, 66 + b), (59, 82 + b), (45, 82 + b), (42, 66 + b)])
    d, l = half(torso)
    paint(c, d, DEADR, bias=-0.05, sep=True)
    paint(c, l, LIVER, sep=True)
    paint(c, poly([(40, 54 + b), (52, 54 + b), (52, 68 + b), (43, 66 + b)]), DEADR, bias=.1)
    for k in range(4):
        c.line(42, 56 + k * 3 + b, 51, 57 + k * 3 + b, BONE[4]); c.line(42, 57 + k * 3 + b, 51, 58 + k * 3 + b, BONE[1])
    c.line(52, 52 + b, 52, 82 + b, DEADR[0])
    paint(c, poly([(41, 74 + b), (63, 74 + b), (62, 80 + b), (42, 80 + b)]), COLD, bias=-0.3, flat=True)      # a cold sash at the waist
    # ---- living arm, raised, cupping the wisp
    paint(c, cap((67, 55 + b), (79, 66 + b), 6.5, 5), LIVER, bias=0.1, sep=True)
    paint(c, cap((79, 66 + b), (88, 56 + b), 4.0, 3.2), SKINP, sep=True)
    paint(c, ell(90, 53 + b, 4.4, 3.8), SKINP, sep=True)
    for k in range(3):
        paint(c, cap((87 + k * 3, 51 + b), (86 + k * 3.5, 45 + b), 1.2, 0.9), SKINP, flat=True)
    # ---- neck and shoulders
    nk = poly([(46, 44 + b), (58, 44 + b), (59, 54 + b), (45, 54 + b)])
    d, l = half(nk)
    paint(c, d, BONE, bias=-0.3); paint(c, l, SKINP, bias=-0.3)
    # ---- hair falling over the chest
    for k, (x0, dx) in enumerate(((38, -3), (66, 3))):
        pts = spline([(x0, 24 + b), (x0 + dx, 42 + b), (x0 + dx * 2 + sway * 2 * (dx > 0), 66 + b)], 5)
        paint(c, path_cells(pts, 3.0, 1.2), DEADR, bias=0.0 if k else -0.1, sep=True)
    # ---- the face: a woman's, pale and clean on the right, bone on the left
    face = poly([(40, 20 + b), (64, 20 + b), (65, 30 + b), (61, 40 + b), (55, 46 + b), (49, 46 + b), (43, 40 + b), (39, 30 + b)])
    d, l = half(face)
    paint(c, d, BONE, bias=-0.05)
    paint(c, l, SKINP, bias=0.0)
    paint(c, {p for p in face if p[0] > 58 and p[1] > 29 + b}, SKINP, bias=-0.5, flat=True)                  # cheek shade, right
    # bangs: hair parted over the forehead, a clean curve
    paint(c, poly([(38, 22 + b), (52, 16 + b), (66, 22 + b), (64, 28 + b), (56, 23 + b), (50, 24 + b), (42, 29 + b)]), DEADR, bias=-0.1, sep=True)
    fill(c, ell(45.5, 32 + b, 3.2, 3.0), DEADR[0])                                                          # dead eye socket
    c.set(45, 31 + b, COLD[1])
    paint(c, poly([(55, 31 + b), (62, 31 + b), (61, 34 + b), (56, 34 + b)]), COLD, flat=True)               # living eye
    c.rect(57, 32 + b, 59, 33 + b, COLD[4])
    c.line(54, 29 + b, 63, 28 + b, DEADR[0])                                                                # lashes / brow
    c.line(41, 29 + b, 50, 29 + b, BONE[1])
    c.line(52, 33 + b, 53, 38 + b, SKINP[1]); c.set(53, 39 + b, SKINP[1])                                    # nose
    c.line(55, 42 + b, 60, 42 + b, MAWL); c.line(56, 43 + b, 59, 43 + b, MAWL)                              # living lips
    for x in range(44, 52, 2):                                                                              # teeth on the dead side
        c.rect(x, 42 + b, x, 43 + b, BONE[4]); c.set(x + 1, 42 + b, DEADR[0])
    c.line(41, 22 + b, 45, 26 + b, BONE[1]); c.line(45, 26 + b, 44, 29 + b, BONE[1])                        # a crack in the skull
    c.line(52, 20 + b, 52, 46 + b, DEADR[1])                                                                # the split
    # ---- crown of bone, the outline-breaker: a band on the hair with tall spikes
    paint(c, poly([(38, 22 + b), (66, 22 + b), (66, 17 + b), (38, 17 + b)]), BONE, bias=-0.2, sep=True)
    for k in range(7):
        bx = 40 + k * 4.0
        tipy = 1 + abs(k - 3) * 3 + (k % 2) * 2 + b
        paint(c, poly([(bx - 2.6, 18 + b), (bx + (k - 3) * 1.3, tipy), (bx + 2.6, 18 + b)]), BONE, bias=-0.1 * (k % 2))
    # ---- the cold wisp in her hand
    fl = lambda k, a: int(round(a * math.sin(2 * ph + k * 2.1)))
    wy = 45 + b
    paint(c, poly([(84, wy), (96, wy), (95, wy - 8), (91 + fl(1, 1), wy - 22 + fl(0, 3)), (86, wy - 8)]), COLD, bias=-0.05)
    paint(c, poly([(88, wy - 1), (93, wy - 1), (92, wy - 7), (90 + fl(2, 1), wy - 15 + fl(1, 2))]), COLD, bias=0.5, flat=True)
    outline(c)
    # ---- mist: one soft flat band under the hem, no outline
    for x in range(4, 104):
        top = 112 + b + int(round(1.6 * math.sin(x * 0.17 + ph)))
        bot = top + 8 + int(round(1.5 * math.sin(x * 0.11 - ph)))
        for y in range(top, min(H_ - 1, bot) + 1):
            if c.get(x, y)[3] == 0:
                c.set(x, y, MIST[2] if y <= top + 2 else MIST[1])
    return c


# ================================================================== registry
BOSSES = {"fenrir": fenrir, "nidhogg": nidhogg, "surtr": surtr, "hel": hel}
