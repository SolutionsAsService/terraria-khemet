"""norse_world: sprites for the Asgard mod (see tlib/norse_reg.py for the registry contract).

Potions, materials, summons and treasure bags, round 2: one bold style for the whole set.
Every mass is three hard bands (light on the upper left, base, shade on the lower right), one 1 px outline, at most 16 colours, no
semi-transparent pixels, no sparkles and no floating dots. Pieces are built from cell sets (ellipses, polygons, capsules, curves).
"""
import math
from .psprite import Canvas, hexc
from .art import ramp, _mask

OUT = (24, 16, 32, 255)

# ------------------------------------------------------------------ cell-set toolkit


def K(h):
    return hexc(h)


def T(h):
    """Three bands (light, base, shade) from a hue-shifted ramp."""
    r = ramp(h)
    return (r[3], r[2], r[1])


def E(cx, cy, rx, ry):
    s = set()
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if ((x + 0.5 - cx) / max(rx, 0.4)) ** 2 + ((y + 0.5 - cy) / max(ry, 0.4)) ** 2 <= 1.0:
                s.add((x, y))
    return s


def ER(cx, cy, rx, ry, ang):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    s = set()
    m = int(max(rx, ry)) + 2
    for y in range(int(cy) - m, int(cy) + m + 1):
        for x in range(int(cx) - m, int(cx) + m + 1):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            u, v = dx * ca + dy * sa, -dx * sa + dy * ca
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                s.add((x, y))
    return s


def P(pts):
    return _mask(pts)


def B(x0, y0, x1, y1):
    return {(x, y) for y in range(int(y0), int(y1) + 1) for x in range(int(x0), int(x1) + 1)}


def CAP(p0, p1, r0, r1=None):
    r1 = r0 if r1 is None else r1
    n = max(2, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * 1.6))
    s = set()
    for i in range(n + 1):
        t = i / n
        s |= E(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, r0 + (r1 - r0) * t, r0 + (r1 - r0) * t)
    return s


def BEZ(p0, p1, p2, r0, r1, n=26):
    s = set()
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        r = r0 + (r1 - r0) * t
        s |= E(x, y, max(r, 0.6), max(r, 0.6))
    return s


def dil(s, n=1):
    for _ in range(n):
        s = s | {(x + dx, y + dy) for (x, y) in s for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    return s


def erode(s, n=1):
    for _ in range(n):
        s = {(x, y) for (x, y) in s if all((x + dx, y + dy) in s for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    return s


def shift(s, dx, dy):
    return {(x + dx, y + dy) for (x, y) in s}


def mass(c, cells, tn, t=1):
    """Three hard bands: shade where the lower right is open, light where the upper left is open, base between."""
    lo, ba, sh = tn
    for (x, y) in cells:
        if (x + t, y + t) not in cells or (x + t, y) not in cells and (x, y + t) not in cells:
            col = sh
        elif (x - t, y - t) not in cells or (x - t, y) not in cells or (x, y - t) not in cells:
            col = lo
        else:
            col = ba
        c.set(x, y, col)


def over(c, cells, tn, t=1, halo=OUT):
    """Paint a mass over earlier art and cut a 1 px halo where it overlaps, so layers stay apart."""
    for p in dil(cells) - cells:
        if c.get(*p)[3] > 0:
            c.set(p[0], p[1], halo)
    mass(c, cells, tn, t)


def fill(c, cells, col):
    for (x, y) in cells:
        c.set(x, y, col)


def ln(c, pts, col, r=0):
    for a, b in zip(pts, pts[1:]):
        c.line(a[0], a[1], b[0], b[1], col, r)


def bez_pts(p0, p1, p2, n=20):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in [i / n for i in range(n + 1)]]


def lnb(c, p0, p1, p2, col, n=24):
    ln(c, bez_pts(p0, p1, p2, n), col)


def done(c, out=OUT):
    """Remove stray pixels, then draw the 1 px outline in one colour."""
    for y in range(c.h):
        for x in range(c.w):
            if c.get(x, y)[3] > 0 and not any(c.get(x + dx, y + dy)[3] > 0 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c.px[y * c.w + x] = (0, 0, 0, 0)
    src = list(c.px)
    for y in range(c.h):
        for x in range(c.w):
            if src[y * c.w + x][3] == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < c.w and 0 <= ny < c.h and src[ny * c.w + nx][3] > 0:
                        c.px[y * c.w + x] = out
                        break
    return c


WHITE = (252, 250, 240, 255)
GLASS = T("#8cb4d4")
GOLD = T("#e8b838")
IRON = T("#7a8498")
BONE = T("#e8e0c8")
WOOD = T("#8a5a34")


def vessel_liquid(c, cells, ytop, tn, t=1):
    liq = {p for p in erode(cells, 1) if p[1] >= ytop}
    mass(c, liq, tn, t)
    return liq


# ------------------------------------------------------------------ potions: ten vessels, ten gods


def potion_thors_valor(spec):
    """A round flask of storm-fire whose neck bends into a horn-shaped mouth; a lightning bolt in the liquid."""
    c = Canvas(26, 30)
    horn = BEZ((12, 14), (11, 4), (21, 3), 3.6, 2.2, 22) | E(21.5, 4.5, 2.4, 2.4)
    flask = E(11.5, 20, 9, 8.5)
    mass(c, horn, GLASS)
    mass(c, flask, GLASS, 2)
    liq = vessel_liquid(c, flask, 15, T("#e04a24"), 2)
    bolt = P([(13, 15), (7, 22), (11, 22), (8, 28), (17, 20), (13, 20), (16, 15)]) & liq
    fill(c, bolt, K("#ffe060"))
    fill(c, {(x, y) for (x, y) in horn if x >= 20 and y <= 7}, GOLD[1])
    fill(c, {(x, y) for (x, y) in horn if 14 <= x <= 15 and 5 <= y <= 8}, GOLD[1])
    c.set(5, 17, WHITE)
    return done(c)


def potion_aegis(spec):
    """A tall iron-strapped rune vial: the shield rune Algiz glows in steel-blue water."""
    c = Canvas(16, 32)
    vial = B(3, 9, 12, 29) - {(3, 9), (12, 9), (3, 29), (12, 29)}
    mass(c, vial, GLASS)
    mass(c, B(6, 4, 9, 9), GLASS)
    vessel_liquid(c, vial, 12, T("#2f6fd0"))
    rune = K("#bff6ff")
    fill(c, B(7, 15, 8, 26), rune)
    ln(c, [(7, 20), (4, 16)], rune)
    ln(c, [(8, 20), (11, 16)], rune)
    mass(c, B(2, 12, 13, 13), IRON)
    mass(c, B(2, 26, 13, 28), IRON)
    over(c, B(5, 1, 10, 4), IRON)
    return done(c)


def potion_bifrost(spec):
    """A conical glass phial, corked, with the rainbow bridge in it."""
    c = Canvas(26, 30)
    cone = P([(10, 10), (15, 10), (23, 27), (2, 27)]) | E(12.5, 25, 10.5, 3.5)
    mass(c, cone, GLASS)
    mass(c, B(10, 4, 14, 11), GLASS)
    liq = {p for p in erode(cone, 1) if p[1] >= 13}
    bands = [K("#e8383a"), K("#f4d030"), K("#40c050"), K("#3a8cf0")]
    for (x, y) in liq:
        v = (y + 2.6 * math.sin(x / 3.2) + x * 0.5 - 13) / 3.4
        c.set(x, y, bands[max(0, min(3, int(v) % 4 if v >= 0 else 0))])
    over(c, E(12, 3, 3.4, 2.4), T("#b07840"))
    c.set(6, 21, WHITE)
    return done(c)


def potion_allfathers_eye(spec):
    """An almond flask that is the One Eye: white, a blue iris, a black pupil, red veins, a gold stopper."""
    c = Canvas(30, 30)
    eye = ER(15, 19, 14, 9, 0) | E(15, 19, 12, 9)
    mass(c, B(12, 5, 17, 11), GLASS)
    mass(c, eye, BONE, 2)
    iris = E(15, 19, 6, 6)
    mass(c, iris, T("#2a74d8"))
    fill(c, E(15, 19, 2.6, 2.6), OUT)
    red = K("#d83a3a")
    ln(c, [(3, 19), (7, 17), (8, 15)], red)
    ln(c, [(26, 19), (23, 22), (22, 24)], red)
    over(c, B(11, 1, 18, 4), GOLD)
    return done(c)


def potion_hall_mead(spec):
    """A drinking horn brimming with mead: bone horn, gold rim, honey with froth, gold tip-cap."""
    c = Canvas(32, 30)
    horn = BEZ((7, 12), (9, 27), (28, 24), 5.8, 1.6, 34)
    mass(c, horn, BONE, 2)
    mass(c, {p for p in horn if p[0] >= 24}, GOLD)
    rim = ER(7, 10, 7.2, 3.8, -25)
    mass(c, rim, GOLD)
    honey = ER(7, 9, 5.2, 2.4, -25)
    mass(c, honey, T("#e89a1c"))
    froth = E(4.5, 5, 3, 2.6) | E(8.5, 4, 3.4, 3) | E(12, 6, 2.6, 2.4)
    over(c, froth, T("#fff4d0"))
    ln(c, [(9, 20), (16, 21), (21, 20)], GOLD[1])
    return done(c)


def potion_trickster(spec):
    """Loki's sewn lips: a green clay jar corked and tied with red thread, its belly stitched shut."""
    c = Canvas(24, 28)
    jar = E(12, 18, 10, 9) | B(8, 6, 15, 10)
    mass(c, jar, T("#3aa05a"), 2)
    over(c, B(8, 2, 15, 6), T("#b07840"))
    red = K("#e03030")
    ln(c, [(3, 19), (6, 21), (9, 19), (12, 21), (15, 19), (18, 21), (21, 19)], red)
    for x in (6, 12, 18):
        c.line(x, 17, x, 23, red)
    fill(c, B(8, 8, 15, 9), red)
    ln(c, [(8, 9), (4, 12), (3, 15)], red)
    ln(c, [(15, 9), (19, 12), (20, 14)], red)
    return done(c)


def potion_blessing(spec):
    """Freyja's blessing: a gold bottle wrapped in two leaves, tied with twine, a pink blossom at the neck."""
    c = Canvas(28, 32)
    bottle = E(14, 21, 8, 8) | B(11, 9, 16, 14)
    mass(c, bottle, T("#f0b830"), 2)
    mass(c, B(11, 8, 16, 9), WOOD)
    la = P([(14, 29), (3, 24), (1, 15), (7, 19), (13, 24)])
    lb = P([(14, 29), (25, 24), (27, 15), (21, 19), (15, 24)])
    leaf = T("#38a848")
    over(c, la, leaf)
    over(c, lb, leaf)
    fill(c, B(7, 17, 20, 18), K("#8a5a34"))
    fill(c, B(11, 14, 16, 15), K("#8a5a34"))
    pink = T("#f06a9a")
    for (x, y) in ((14, 4), (10, 7), (18, 7), (11, 3), (17, 3)):
        pass
    fl = E(10.5, 5, 2.6, 2.6) | E(17.5, 5, 2.6, 2.6) | E(14, 2.6, 2.8, 2.4) | E(11.5, 8, 2.4, 2.2) | E(16.5, 8, 2.4, 2.2)
    over(c, fl, pink)
    fill(c, E(14, 5.5, 1.6, 1.6), K("#ffe060"))
    return done(c)


def potion_mimirs(spec):
    """A round jar of well-water, stopped by Mimir's own skull, whose eyes still glow."""
    c = Canvas(26, 32)
    mass(c, B(10, 10, 15, 14), GLASS)
    jar = E(13, 23, 11, 8.5)
    mass(c, jar, GLASS, 2)
    liq = vessel_liquid(c, jar, 19, T("#2a80d8"), 2)
    ln(c, [(6, 24), (9, 22), (12, 24), (15, 22)], K("#9ae0ff"))
    sk = E(13, 5.5, 6, 5) | B(9, 8, 16, 11)
    over(c, sk, BONE)
    fill(c, E(10.5, 5.5, 1.6, 1.8) | E(15.5, 5.5, 1.6, 1.8), OUT)
    c.set(10, 6, K("#6af0ff"))
    c.set(15, 6, K("#6af0ff"))
    fill(c, {(11, 10), (13, 10), (15, 10)}, OUT)
    return done(c)


def potion_tyrs(spec):
    """Tyr's canteen: a flat iron-rimmed red flask with a strap and the spear-rune Tiwaz."""
    c = Canvas(28, 32)
    disc = E(14, 20, 12, 11.5)
    mass(c, disc, IRON, 2)
    mass(c, erode(disc, 2), T("#c83a3a"), 2)
    over(c, B(10, 4, 17, 9), IRON)
    cr = K("#f4e8c0")
    fill(c, B(13, 15, 14, 29), cr)
    ln(c, [(13, 16), (9, 20)], cr)
    ln(c, [(14, 16), (18, 20)], cr)
    ln(c, [(13, 17), (9, 21)], cr)
    ln(c, [(14, 17), (18, 21)], cr)
    strap = BEZ((10, 7), (1, 8), (3, 22), 1.5, 1.5, 18)
    over(c, strap, WOOD)
    return done(c)


def potion_freyrs(spec):
    """Freyr's harvest: a double-bulb gourd of green and gold, a sun on its belly, an ear of wheat in the cork."""
    c = Canvas(26, 34)
    up = E(13, 14, 6.5, 6)
    lo = E(13, 25, 10, 8.5)
    mass(c, lo, T("#8ac040"), 2)
    over(c, up, T("#8ac040"), 2)
    over(c, B(11, 6, 15, 8), T("#b07840"))
    wh = T("#f0c030")
    for (x, y) in ((13, 5), (13, 3), (13, 1)):
        fill(c, {(x - 1, y), (x, y), (x + 1, y)}, wh[1])
    fill(c, {(13, 4), (13, 2), (13, 0)}, wh[2])
    sun = E(13, 25, 4.6, 4.6)
    mass(c, sun, T("#f4c020"))
    fill(c, E(13, 25, 2, 2), K("#e87a1c"))
    return done(c)


# ------------------------------------------------------------------ materials


def spindle_thread(spec):
    """A wooden spindle wound with silver thread; the loose end curls away (the Norns)."""
    c = Canvas(30, 34)
    stick = CAP((4, 31), (25, 3), 1.5)
    mass(c, stick, WOOD)
    bob = ER(16, 15, 9, 5.5, -54)
    over(c, bob, T("#c4cce0"), 2)
    th = K("#7a88a8")
    for k in (-2, 1, 4):
        c.line(10 + k, 20 + k * 0 - 3 + (k // 2), 17 + k, 9 - 0 + (k // 3), th)
    wh = ER(8, 25, 4.4, 2.6, -54)
    over(c, wh, WOOD)
    ln(c, [(22, 19), (26, 22), (27, 27), (23, 30)], T("#c4cce0")[0], 1)
    return done(c)


def rainbow_shard(spec):
    """A tall prism crystal, pale at the heart; a bright band of the Bifrost's colours crosses it."""
    c = Canvas(24, 36)
    cr = P([(12, 1), (21, 10), (19, 30), (12, 35), (5, 30), (3, 10)])
    lf = P([(12, 1), (3, 10), (5, 30), (12, 35), (12, 10)])
    ct = P([(12, 1), (21, 10), (19, 30), (12, 35)])
    mass(c, cr, T("#8ad4f0"), 2)
    fill(c, lf & cr, T("#bfeaff")[0])
    fill(c, ct & cr, T("#5aa8e8")[1])
    fill(c, {(x, y) for (x, y) in cr if x >= 17 and y >= 12}, T("#3a78c8")[2])
    cols = [K("#e8383a"), K("#f4d030"), K("#40c050")]
    for i, col in enumerate(cols):
        ln(c, [(5, 22 + i), (19, 14 + i)], col)
    ln(c, [(5, 25), (19, 17)], K("#e8f8ff"))
    c.set(8, 6, WHITE)
    return done(c)


def mimir_glass(spec):
    """A bronze-rimmed lens whose water shows the ripples of Mimir's well."""
    c = Canvas(30, 34)
    handle = CAP((21, 23), (27, 31), 2.0)
    mass(c, handle, WOOD)
    rim = E(13, 13, 12, 12)
    mass(c, rim, GOLD, 2)
    lens = E(13, 13, 8.5, 8.5)
    fill(c, lens, T("#2a80d8")[1])
    fill(c, {(x, y) for (x, y) in lens if x + y >= 24}, T("#2a80d8")[2])
    fill(c, {(x, y) for (x, y) in lens if x + y <= 12}, T("#5ab8f0")[0])
    lnb(c, (7, 12), (10, 9), (13, 12), K("#d8f4ff"))
    lnb(c, (11, 16), (14, 13), (18, 16), K("#d8f4ff"))
    return done(c)


def valhalla_honey(spec):
    """A comb cut from the hall's hives: hex cells, a pour of gold over the top, slow drips."""
    c = Canvas(30, 32)
    comb = P([(7, 6), (22, 5), (28, 12), (27, 24), (20, 28), (8, 27), (2, 19), (3, 11)])
    mass(c, comb, T("#e8a020"), 2)
    dk = K("#8a4a14")
    hx = T("#f6c850")
    for (cx, cy) in ((10, 12), (19, 11), (6, 20), (15, 19), (24, 19), (12, 26)):
        cell = P([(cx - 3, cy - 1), (cx, cy - 3), (cx + 3, cy - 1), (cx + 3, cy + 2), (cx, cy + 4), (cx - 3, cy + 2)]) & comb
        fill(c, cell, dk)
        fill(c, erode(cell, 1), hx[1])
    pour = E(14, 6, 12, 3.5) | B(5, 6, 8, 12) | B(17, 6, 20, 15) | B(24, 8, 26, 11)
    over(c, pour & B(0, 0, 29, 16), T("#ffc83a"))
    over(c, B(8, 27, 10, 30) | E(9, 30, 1.4, 1.4) | B(19, 25, 21, 29) | E(20, 29, 1.4, 1.4), T("#ffc83a"))
    return done(c)


def sacred_root(spec):
    """A knotted root of the World Tree: forked, burled, with one gold-lit knot."""
    c = Canvas(32, 34)
    trunk = BEZ((12, 2), (14, 14), (14, 22), 4.6, 4.0, 22)
    fa = BEZ((14, 21), (12, 28), (4, 30), 3.8, 1.4, 20)
    fb = BEZ((14, 21), (18, 28), (27, 25), 3.6, 1.4, 20)
    fc = BEZ((11, 8), (6, 8), (3, 4), 2.6, 1.4, 14)
    rt = T("#8a5a34")
    mass(c, trunk | fa | fb | fc, rt, 2)
    d = rt[2]
    lnb(c, (13, 4), (15, 14), (15, 22), K("#4a2c18"))
    lnb(c, (13, 24), (11, 28), (6, 29), K("#4a2c18"))
    burl = E(10.5, 15, 4.4, 4.4)
    over(c, burl, T("#a8703c"), 1)
    fill(c, E(10.5, 15, 1.8, 1.8), T("#ffd040")[0])
    return done(c)


def heartwood(spec):
    """A split log: the cut end shows the red heart and its rings; the far end is splintered where the axe tore it."""
    c = Canvas(34, 26)
    side = P([(10, 4), (28, 6), (31, 12), (29, 19), (10, 22)])
    mass(c, side, T("#7a4c2c"), 2)
    ln(c, [(14, 8), (28, 9)], K("#4a2c18"))
    ln(c, [(14, 16), (28, 16)], K("#4a2c18"))
    spl = P([(28, 6), (33, 3), (31, 9), (33, 13), (30, 15), (32, 20), (29, 19)])
    over(c, spl, T("#d8a868"))
    end = E(10, 13, 8, 9.5)
    over(c, end, T("#d8a868"), 2)
    fill(c, E(10, 13, 5.4, 6.6), K("#b8783c"))
    fill(c, E(10, 13, 3.2, 4.2), T("#c83a2a")[1])
    fill(c, E(10, 13, 1.2, 1.8), T("#c83a2a")[2])
    return done(c)


def world_tree_leaf(spec):
    """A golden leaf of the World Tree: broad, veined, on a bent stem; light left of the midrib, shade right of it."""
    c = Canvas(30, 32)
    leaf = ER(15, 14, 13.5, 8, -62)
    st = BEZ((9, 27), (7, 30), (4, 31), 1.0, 1.0, 12)
    mass(c, st, T("#8a6a2c"))
    left = {p for p in leaf if p[0] + p[1] * 0.45 < 21}
    gl = T("#e8b830")
    fill(c, leaf, gl[1])
    fill(c, leaf - left, gl[2])
    fill(c, {(x, y) for (x, y) in left if (x - 1, y - 1) not in leaf or (x, y - 1) not in leaf or (x - 1, y) not in leaf}, gl[0])
    mid = K("#8a5a1c")
    ln(c, [(9, 26), (15, 15), (21, 4)], mid)
    for (a, b) in (((12, 21), (8, 18)), ((15, 15), (10, 12)), ((17, 11), (14, 7)), ((13, 19), (18, 20)), ((16, 14), (22, 14)), ((19, 8), (23, 8))):
        c.line(a[0], a[1], b[0], b[1], mid)
    return done(c)


def yggdrasil_fruit(spec):
    """Idunn's golden apple: two plump lobes, a dimple, a stem and a leaf."""
    c = Canvas(26, 28)
    ap = E(9.5, 16, 7.5, 8.5) | E(16, 16, 7.5, 8.5) | B(8, 10, 17, 12)
    mass(c, ap, T("#f0c020"), 2)
    fill(c, B(12, 8, 13, 10), K("#3a2410"))
    mass(c, B(12, 3, 13, 9), WOOD)
    lf = P([(13, 5), (20, 1), (24, 4), (18, 7)])
    over(c, lf, T("#38a848"))
    fill(c, {(x, y) for (x, y) in B(11, 9, 14, 11)}, K("#a87810"))
    c.set(6, 13, WHITE)
    c.set(6, 14, WHITE)
    return done(c)


def troll_hide(spec):
    """A troll's hide pegged out to cure: rough grey rawhide, a ragged edge, moss, a stitched tear and four bone pegs at the corners."""
    c = Canvas(34, 30)
    hide = P([(5, 6), (15, 4), (28, 6), (30, 13), (29, 22), (18, 26), (6, 24), (3, 15)])
    mass(c, hide, T("#7a8a78"), 2)
    ms = T("#4e9a3c")
    fill(c, E(10, 12, 5, 3.5) & hide, ms[1])
    fill(c, {(x, y) for (x, y) in E(10, 12, 5, 3.5) & hide if y <= 10}, ms[0])
    st = K("#f0e4c0")
    ln(c, [(17, 8), (19, 12), (17, 16), (19, 20)], K("#3a2a2c"))
    for y in (10, 14, 18):
        c.line(16, y, 20, y, st)
    for (x, y) in ((2, 3), (30, 3), (2, 26), (31, 26)):
        over(c, E(x, y, 2.2, 2.2), BONE)
    for (a, b) in (((3, 4), (6, 8)), ((29, 4), (27, 8)), ((3, 25), (6, 22)), ((30, 25), (28, 22))):
        c.line(a[0], a[1], b[0], b[1], K("#3a2a2c"))
    return done(c)


def frost_giant_tear(spec):
    """A tear shed by a frost giant, frozen: a faceted drop of ice."""
    c = Canvas(22, 30)
    d = E(11, 19, 8.5, 8.5) | P([(11, 1), (17, 14), (5, 14)])
    ice = T("#8ad8f4")
    mass(c, d, ice, 2)
    fill(c, P([(11, 3), (11, 28), (4, 22), (3, 16), (9, 8)]) & d, ice[0])
    fill(c, P([(11, 3), (17, 14), (19, 20), (16, 25), (11, 28)]) & d, ice[2])
    fill(c, P([(11, 3), (11, 28), (16, 25), (19, 20), (17, 14)]) & d & {(x, y) for (x, y) in d if x - 11 < (y - 3) * 0.2}, ice[1])
    c.set(7, 14, WHITE)
    c.set(7, 15, WHITE)
    return done(c)


def ember_muspelheim(spec):
    """A coal of Muspelheim: black faceted stone split by glowing cracks, three flame tongues rising from it."""
    c = Canvas(30, 32)
    coal = P([(5, 16), (10, 12), (20, 12), (26, 17), (27, 25), (20, 30), (9, 30), (3, 25)])
    mass(c, coal, T("#4a3e52"), 2)
    mag = K("#ff8a1c")
    ln(c, [(9, 18), (13, 22), (11, 27)], mag)
    ln(c, [(13, 22), (19, 21), (22, 26)], mag)
    ln(c, [(19, 21), (20, 16)], mag)
    ln(c, [(10, 18), (14, 23)], K("#ffe060"))
    fl = T("#ff7a1c")
    over(c, P([(7, 14), (8, 6), (12, 11), (13, 2), (17, 10), (20, 5), (23, 14)]) , fl)
    fill(c, P([(11, 14), (13, 7), (16, 14)]), K("#ffd848"))
    return done(c)


def hels_crown_shard(spec):
    """A broken piece of Hel's crown: half bone, half night-black, three spikes, a cold green gem."""
    c = Canvas(32, 28)
    band = P([(2, 17), (4, 12), (30, 12), (29, 24), (3, 24)])
    sp = P([(4, 13), (6, 2), (11, 13)]) | P([(12, 13), (16, 0), (20, 13)]) | P([(21, 13), (26, 4), (29, 13)])
    whole = band | sp
    bn = T("#e4dcc4")
    bk = T("#46405e")
    left = {p for p in whole if p[0] < 16 + (p[1] % 3 - 1)}
    mass(c, left, bn, 2)
    mass(c, whole - left, bk, 2)
    gem = E(16, 19, 3, 3)
    over(c, gem, T("#40e0a0"))
    return done(c)


def valkyrie_feather(spec):
    """A white valkyrie feather: long, split barbs, a silvered quill, a gold nib."""
    c = Canvas(26, 36)
    vane = ER(14, 16, 16, 6.2, -66)
    wh = T("#f4f4fa")
    mass(c, vane, wh, 2)
    fill(c, {(x, y) for (x, y) in vane if (x - 14) * 0.38 + (y - 16) * -0.1 > 0.9}, wh[2])
    ln(c, [(8, 29), (15, 14), (20, 4)], K("#8a94b0"))
    split = P([(16, 17), (22, 21), (18, 13)])
    for p in split & vane:
        c.set(p[0], p[1], (0, 0, 0, 0))
    over(c, CAP((7, 31), (5, 34), 1.2), GOLD)
    return done(c)


def ratatoskr_acorn(spec):
    """Ratatoskr's acorn: a golden nut under a scaled cap, the squirrel's bushy tail curling up behind it."""
    c = Canvas(32, 32)
    tail = BEZ((19, 26), (34, 24), (26, 6), 3.0, 5.2, 24)
    tl = T("#c8662a")
    mass(c, tail, tl, 2)
    for (a, b) in (((24, 23), (29, 21)), ((26, 16), (31, 14)), ((24, 9), (28, 7))):
        ln(c, [a, b], T("#f0c898")[1])
    nut = E(12, 20, 8.2, 9.6) | P([(12, 31), (15, 27), (9, 27)])
    over(c, nut, T("#e8b030"), 2)
    cap = E(12, 12, 10, 6.5) | B(3, 12, 21, 14)
    over(c, cap, T("#7a4a2a"), 2)
    sc = K("#3a2214")
    ln(c, [(5, 14), (8, 11), (11, 14), (14, 11), (17, 14), (20, 11)], sc)
    over(c, B(11, 2, 13, 6), WOOD)
    return done(c)


# ------------------------------------------------------------------ summons


def nidhogg_summon(spec):
    """A root Nidhogg has been gnawing: an arch of black bark, a scalloped bite, a fang driven in, green venom."""
    c = Canvas(40, 30)
    arch = BEZ((5, 28), (6, 2), (34, 2), 4.2, 3.6, 30) | BEZ((34, 3), (36, 14), (35, 28), 3.6, 3.8, 14)
    rt = T("#6a4a52")
    mass(c, arch, rt, 2)
    for (x, y) in ((33, 20), (34, 25), (32, 15)):
        fill(c, E(x + 2, y, 3, 2.2), (0, 0, 0, 0)) if False else None
    bite = E(36, 20, 3.2, 3.2) | E(36, 25, 2.8, 2.8)
    for p in bite:
        c.set(p[0], p[1], (0, 0, 0, 0))
    ln(c, [(12, 6), (14, 14), (11, 22)], K("#2a1c28"))
    fang = P([(17, 6), (24, 6), (21, 20)])
    over(c, fang, BONE, 1)
    fill(c, B(17, 5, 24, 6), BONE[1])
    v = T("#58d040")
    over(c, B(19, 20, 20, 24) | E(19.5, 25, 1.6, 1.8), v, 1)
    over(c, B(23, 12, 24, 16) | E(23.5, 17, 1.4, 1.6), v, 1)
    return done(c)


def surtr_summon(spec):
    """A burnt brand from Surtr's fire: charred haft, an iron band, a head glowing from ember to white-hot, a flame above."""
    c = Canvas(28, 40)
    haft = CAP((9, 37), (14, 16), 2.2, 3.2)
    mass(c, haft, T("#52403a"), 1)
    over(c, ER(14, 14, 7, 7, 0), T("#e0482a"), 2)
    fill(c, E(13, 14, 3.4, 3.8), K("#ffb040"))
    fill(c, E(12.5, 14, 1.6, 2), K("#fff0b8"))
    ln(c, [(10, 11), (13, 17), (17, 19)], K("#8a2818"))
    over(c, B(10, 21, 18, 23), IRON, 1)
    over(c, P([(7, 10), (6, 3), (11, 7), (14, 0), (17, 7), (22, 2), (21, 11)]), T("#ff8a1c"), 1)
    fill(c, P([(11, 10), (14, 3), (17, 10)]), K("#ffe058"))
    return done(c)


def hel_summon(spec):
    """A bone coin of Hel: half living pale, half dead black, a round hole through it, a cord to hang it by."""
    c = Canvas(30, 36)
    disc = E(15, 22, 12.5, 12.5)
    hole = E(15, 22, 4.4, 4.4)
    pale = T("#e8e0cc")
    dark = T("#4a4466")
    left = {p for p in disc if p[0] < 15}
    mass(c, left - hole, pale, 2)
    mass(c, disc - left - hole, dark, 2)
    ring = {p for p in disc if (p[0] - 14.5) ** 2 + (p[1] - 21.5) ** 2 >= 8.5 ** 2 and (p[0] - 14.5) ** 2 + (p[1] - 21.5) ** 2 < 9.6 ** 2}
    fill(c, {p for p in ring if p[0] < 15}, pale[2])
    fill(c, {p for p in ring if p[0] >= 15}, dark[0])
    ln(c, [(6, 18), (9, 22), (6, 26)], dark[2])
    ln(c, [(24, 18), (21, 22), (24, 26)], K("#8af0e0"))
    cord = BEZ((15, 10), (6, 6), (10, 1), 1.0, 1.0, 12) | BEZ((15, 10), (24, 6), (20, 1), 1.0, 1.0, 12)
    mass(c, cord, T("#7a5a8a"))
    return done(c)


# ------------------------------------------------------------------ bags


def bag_body(c, cx, cy, rx, ry, neck_y, tn):
    sack = E(cx, cy, rx, ry) | B(cx - 5, neck_y, cx + 5, cy)
    mass(c, sack, tn, 2)
    return sack


def fenrir_bag(spec):
    """Fenrir's bag: a squat sack of grey wolf-fur with ragged tufts, two wolf ears, a chain round the neck and a wolf-head sigil."""
    c = Canvas(34, 36)
    fur = T("#8a90a4")
    sack = E(17, 24, 14.5, 11) | B(11, 10, 23, 20)
    tufts = P([(4, 30), (6, 35), (9, 31), (12, 35), (15, 31), (18, 35), (21, 31), (24, 35), (27, 31), (29, 35), (30, 28)])
    mass(c, sack | tufts, fur, 2)
    ears = P([(9, 11), (10, 2), (15, 10)]) | P([(19, 10), (24, 2), (25, 11)])
    over(c, ears, fur, 1)
    fill(c, P([(11, 10), (11, 6), (13, 10)]) | P([(21, 10), (23, 6), (24, 10)]), K("#d8a0a8"))
    ir = T("#a8b0c4")
    for x in (7, 12, 17, 22, 27):
        pass
    for i, x in enumerate((8, 14, 20, 26)):
        link = E(x, 15, 3.8, 2.4)
        over(c, link, ir, 1)
        fill(c, E(x, 15, 1.6, 0.9), (0, 0, 0, 0)) if False else None
    wolf = P([(11, 20), (13, 17), (15, 19), (19, 19), (21, 17), (23, 20), (21, 28), (17, 31), (13, 28)])
    over(c, wolf, T("#f0e4d0"), 1)
    fill(c, B(13, 22, 14, 23) | B(20, 22, 21, 23), K("#c82a2a"))
    fill(c, B(16, 26, 18, 28), OUT)
    return done(c)


def nidhogg_bag(spec):
    """Nidhogg's bag: a tall black-green pear, a crown of thorns at the neck, a root cord with a fang and a coil sigil."""
    c = Canvas(30, 40)
    sack = E(15, 27, 12.5, 11.5) | P([(9, 12), (21, 12), (25, 24), (5, 24)])
    mass(c, sack, T("#3a5a46"), 2)
    th = P([(7, 12), (6, 3), (11, 9)]) | P([(11, 11), (13, 1), (16, 11)]) | P([(18, 9), (24, 3), (23, 12)])
    over(c, th, T("#58d040"), 1)
    cord = T("#6a4a52")
    over(c, B(7, 13, 23, 15), cord, 1)
    over(c, P([(21, 15), (24, 15), (23, 22), (22, 24)]), BONE, 1)
    co = T("#68e048")
    coil = BEZ((9, 22), (9, 18), (15, 20), 1.3, 1.3, 14) | BEZ((15, 20), (20, 22), (14, 26), 1.3, 1.3, 14) | BEZ((14, 26), (9, 29), (13, 33), 1.3, 1.3, 14)
    fill(c, coil, co[0])
    fill(c, E(14, 33, 1.8, 1.4), co[1])
    return done(c)


def surtr_bag(spec):
    """Surtr's bag: a round scorched sack, fire-red where it cracks, a flame-shaped neck and an iron ring tie."""
    c = Canvas(34, 38)
    sack = E(17, 26, 14.5, 11.5) | B(12, 12, 22, 22)
    mass(c, sack, T("#5a3c3c"), 2)
    mag = K("#ff8a1c")
    ln(c, [(8, 20), (12, 25), (10, 31)], mag)
    ln(c, [(12, 25), (19, 24), (23, 29)], mag)
    ln(c, [(23, 29), (27, 25)], mag)
    ln(c, [(19, 24), (20, 19)], K("#ffd848"))
    fl = P([(9, 14), (8, 6), (13, 10), (15, 1), (19, 9), (24, 4), (25, 14)])
    over(c, fl, T("#ff7a1c"), 1)
    fill(c, P([(13, 13), (16, 5), (19, 13)]), K("#ffe058"))
    over(c, B(9, 14, 25, 16), IRON, 1)
    rn = E(17, 17, 3.6, 3.2)
    over(c, rn, IRON, 1)
    fill(c, E(17, 17, 1.2, 1), (0, 0, 0, 0)) if False else None
    ln(c, [(14, 24), (14, 30)], K("#ffb040"))
    return done(c)


def hel_bag(spec):
    """Hel's bag: a slumped sack split down the middle, pale and black, a wilted neck drooping right, a skull seal."""
    c = Canvas(34, 38)
    sack = E(16, 27, 14.5, 10.5) | P([(10, 13), (20, 13), (24, 24), (6, 24)])
    neck = BEZ((15, 14), (16, 6), (26, 6), 4.5, 2.6, 18)
    pale = T("#e0d8c4")
    dark = T("#443e5e")
    allc = sack | neck
    left = {p for p in allc if p[0] < 16}
    mass(c, left, pale, 2)
    mass(c, allc - left, dark, 2)
    over(c, B(9, 14, 23, 16), T("#a89ac0"), 1)
    over(c, P([(21, 15), (23, 15), (25, 22), (27, 30), (24, 30), (22, 22)]), BONE, 1)
    sk = E(15, 26, 5, 4.6) | B(12, 28, 18, 31)
    over(c, sk, BONE, 1)
    fill(c, E(13, 26, 1.4, 1.5) | E(17, 26, 1.4, 1.5), OUT)
    for x in (13, 15, 17):
        c.set(x, 30, OUT)
    return done(c)


# ------------------------------------------------------------------ round-2 redraws


def thunder_iron(spec):
    """A tapered iron ingot a lightning bolt has struck: a bold forked scar of white-gold across its face, one corner broken off."""
    c = Canvas(34, 28)
    top = P([(3, 10), (10, 3), (32, 3), (25, 10)])
    front = P([(3, 10), (25, 10), (23, 25), (6, 25)])
    side = P([(25, 10), (32, 3), (30, 18), (23, 25)])
    for p in P([(29, 3), (33, 3), (31, 8), (28, 6)]) | B(30, 3, 33, 4):
        top.discard(p)
        side.discard(p)
    mass(c, front, T("#5e6a86"), 2)
    mass(c, side, T("#434c66"), 1)
    mass(c, top, T("#8a96b0"), 1)
    bolt = K("#ffe86a")
    for dx in (0, 1, 2):
        ln(c, [(18 + dx, 10), (13 + dx, 16), (18 + dx, 16), (11 + dx, 24)], bolt)
    ln(c, [(17, 17), (22, 19), (22, 22)], bolt)
    fill(c, {(14, 16), (15, 16), (16, 16)}, WHITE)
    return done(c)


def rune_stone(spec):
    """A crude standing stone: a leaning menhir with a chipped top and the Thurisaz rune glowing blue."""
    c = Canvas(28, 36)
    slab = P([(6, 6), (11, 2), (17, 4), (22, 1), (25, 8), (24, 33), (4, 34), (3, 18)])
    mass(c, slab, T("#8a90a4"), 2)
    ln(c, [(19, 8), (17, 14), (19, 19)], T("#5a6078")[2])
    rune = K("#5ad0ff")
    fill(c, B(10, 10, 11, 28), rune)
    ln(c, [(11, 14), (17, 18), (11, 22)], rune)
    ln(c, [(11, 15), (16, 18), (11, 21)], rune)
    moss = T("#58a840")
    fill(c, {(x, y) for (x, y) in slab if y >= 31}, moss[1])
    fill(c, {(x, y) for (x, y) in slab if y == 31}, moss[0])
    fill(c, {(x, y) for (x, y) in slab if y >= 33}, moss[2])
    return done(c)


def yggdrasil_sap(spec):
    """Amber sap: a fat pointed drop gathered into a pool of the same gold."""
    c = Canvas(24, 30)
    pool = E(12, 26, 11, 3.2)
    mass(c, pool, T("#e89a1c"))
    drop = E(12, 18, 7.5, 7.5) | P([(12, 0), (15, 6), (18, 13), (6, 13), (9, 6)])
    over(c, drop, T("#f4b830"), 2)
    fill(c, B(8, 15, 9, 18), K("#fff0b0"))
    return done(c)


def wyrm_scale(spec):
    """A wyrm's plate: a hexagonal plate of dark-green armour, three courses of overlapping scutes cut as arcs, a bright rim."""
    c = Canvas(32, 30)
    plate = P([(8, 2), (24, 2), (30, 15), (24, 28), (8, 28), (2, 15)])
    g = T("#3a9a4a")
    mass(c, plate, g, 2)
    d = K("#17482a")
    hl = g[0]
    for (y, xs) in ((8, (8, 16, 24)), (15, (4, 12, 20, 28)), (22, (8, 16, 24))):
        for x in xs:
            for (px, py) in bez_pts((x - 4, y - 1), (x, y + 6), (x + 4, y - 1), 8):
                if (int(px), int(py)) in plate:
                    c.set(int(px), int(py), d)
            for (px, py) in bez_pts((x - 3, y - 2), (x, y + 3), (x + 3, y - 2), 6):
                if (int(px), int(py)) in plate and c.get(int(px), int(py)) != d:
                    c.set(int(px), int(py), hl)
    fill(c, {(15, 3), (16, 3), (15, 27), (16, 27)}, K("#c8e850"))
    return done(c)


def warg_pelt(spec):
    """A warg's pelt laid out flat: black wolf hide with a snouted head and two ears, four limp legs ending in cut stumps, a long tail, a torn tufted edge."""
    c = Canvas(36, 32)
    fur = T("#4a4e68")
    bodyc = ER(16, 17, 10, 7, 0)
    tufts = P([(8, 22), (10, 26), (12, 22), (15, 25), (17, 22), (20, 26), (22, 22), (24, 25), (26, 20)]) | P([(10, 11), (12, 8), (14, 11), (17, 8), (19, 11), (22, 9), (24, 12)])
    head = E(6, 14, 4.8, 4.4)
    snout = P([(0, 15), (4, 11), (5, 18)]) | B(1, 14, 3, 16)
    legs = CAP((9, 21), (6, 28), 2.4, 2.0) | CAP((14, 22), (13, 29), 2.4, 2.0) | CAP((20, 22), (22, 29), 2.4, 2.0) | CAP((25, 19), (30, 25), 2.2, 2.0)
    tail = BEZ((24, 15), (33, 12), (31, 3), 3.0, 1.6, 20)
    ears = P([(4, 10), (5, 3), (9, 10)]) | P([(9, 10), (11, 3), (13, 11)])
    mass(c, tail, fur, 1)
    mass(c, legs | bodyc | tufts, fur, 2)
    over(c, head | snout | ears, fur, 1)
    red = K("#a83a3a")
    for (x, y) in ((6, 29), (13, 30), (22, 30), (30, 26)):
        fill(c, B(x - 1, y, x + 1, y + 1), red)
    fill(c, {(2, 14), (3, 14)}, OUT)
    c.set(6, 13, K("#e84030"))
    ln(c, [(13, 14), (17, 13), (21, 14)], K("#8a90b0"))
    ln(c, [(12, 19), (19, 19)], K("#8a90b0"))
    ln(c, [(28, 7), (30, 4)], K("#c8cce0"))
    return done(c)


def sleipnir_hair(spec):
    """A braid of Sleipnir's grey mane: a fat three-strand plait of silver, two red ribbons tied in bows, a frayed tip."""
    c = Canvas(30, 40)
    sv = T("#b8bcd0")
    pts = bez_pts((10, 8), (22, 20), (12, 31), 8)
    for i, (x, y) in enumerate(pts):
        r = 5.2 - 1.4 * (i / 8)
        seg = ER(x, y, r + 1.6, r * 0.8 + 0.4, 38 if i % 2 else -38)
        over(c, seg, sv, 1)
    red = T("#d83040")
    for (x, y) in (pts[1], pts[6]):
        over(c, B(int(x) - 7, int(y) - 1, int(x) + 5, int(y) + 1), red, 1)
    bw = P([(9, 5), (1, 0), (1, 8)]) | P([(11, 5), (19, 0), (19, 8)])
    over(c, bw, red, 1)
    over(c, CAP((10, 33), (6, 39), 2.2, 1.0) | CAP((13, 33), (17, 39), 2.0, 1.0) | CAP((11, 34), (11, 39), 1.6, 0.8), sv, 1)
    return done(c)


def fenrirs_chain(spec):
    """Gleipnir's iron cousin: a chain of heavy links on the diagonal, one link torn open, a half-link flung free."""
    c = Canvas(42, 38)
    ir = T("#8a94a8")
    links = [((7, 31), -35, True), ((14, 26), 55, False), ((21, 21), -35, True), ((28, 16), 55, False)]
    for (p, ang, face) in links:
        if face:
            ring = ER(p[0], p[1], 7.4, 5.2, ang)
            hole = ER(p[0], p[1], 3.6, 1.8, ang)
            mass(c, ring - hole, ir, 1)
        else:
            over(c, ER(p[0], p[1], 7.2, 2.8, ang), ir, 1)
    op = ER(35, 10, 7.0, 5.0, -35)
    hole = ER(35, 10, 3.4, 1.8, -35)
    over(c, op - hole - B(39, 5, 41, 8), ir, 1)
    over(c, P([(32, 28), (40, 25), (40, 32), (34, 35)]), ir, 1)
    return done(c)


def serpent_scale(spec):
    """Two scales of the World Serpent, one overlapping the other: a broad shield-shaped plate with a pointed tip, a thick rim and growth arcs, the rear one chipped."""
    c = Canvas(34, 34)
    back = ER(22, 12, 9, 10.5, 20) | P([(14, 14), (30, 14), (26, 27)])
    back -= {(29, 5), (30, 6), (30, 7), (29, 6), (30, 8)}
    mass(c, back, T("#1c8070"), 2)
    d = K("#0e4a44")
    for r in (3, 6):
        lnb(c, (22 - r, 9), (22, 9 + r * 1.4), (22 + r, 9), d)
    sc = E(13, 13, 11, 11) | P([(2, 15), (24, 15), (13, 32)])
    over(c, sc, T("#2aa88a"), 2)
    inner = erode(erode(sc, 1), 1)
    fill(c, inner, T("#3ccaa0")[1])
    fill(c, {(x, y) for (x, y) in inner if x + y >= 30}, T("#1c7c6c")[0])
    d2 = K("#14584e")
    for r in (3, 6, 9):
        lnb(c, (13 - r - 1, 10), (13, 10 + r * 1.5), (13 + r + 1, 10), d2)
    ln(c, [(13, 4), (13, 8)], d2)
    return done(c)


def ancient_bark(spec):
    """A strip of bark peeled from the trunk: a furrowed strip with a ragged torn end that curls up into a tight roll showing pale wood."""
    c = Canvas(34, 34)
    strip = CAP((6, 29), (21, 12), 4.8, 5.2)
    strip -= {(2, 31), (3, 33), (4, 33), (5, 33), (2, 29), (1, 28), (8, 33), (9, 32)}
    mass(c, strip, T("#7a6a5a"), 2)
    fur = K("#3e342c")
    ln(c, [(5, 26), (15, 15)], fur)
    ln(c, [(8, 28), (18, 17)], fur)
    ln(c, [(10, 31), (21, 20)], fur)
    roll = E(24, 9, 7.6, 7.6)
    over(c, roll, T("#d8c08c"), 2)
    fill(c, E(24, 9, 5, 5), K("#9a7a4c"))
    fill(c, E(24, 9, 3, 3), K("#d8c08c"))
    fill(c, E(24, 9, 1.2, 1.2), K("#6a4a28"))
    return done(c)


ITEMS = {
    "thors_valor_potion": potion_thors_valor,
    "aegis_potion": potion_aegis,
    "bifrost_potion": potion_bifrost,
    "all_fathers_eye_potion": potion_allfathers_eye,
    "hall_mead_potion": potion_hall_mead,
    "trickster_potion": potion_trickster,
    "blessing_potion": potion_blessing,
    "mimirs_potion": potion_mimirs,
    "tyrs_potion": potion_tyrs,
    "freyrs_potion": potion_freyrs,
    "thunder_iron": thunder_iron,
    "spindle_thread": spindle_thread,
    "rainbow_shard": rainbow_shard,
    "mimir_glass": mimir_glass,
    "valhalla_honey": valhalla_honey,
    "serpent_scale": serpent_scale,
    "rune_stone": rune_stone,
    "yggdrasil_sap": yggdrasil_sap,
    "sacred_root": sacred_root,
    "heartwood": heartwood,
    "ancient_bark": ancient_bark,
    "world_tree_leaf": world_tree_leaf,
    "yggdrasil_fruit": yggdrasil_fruit,
    "troll_hide": troll_hide,
    "frost_giant_tear": frost_giant_tear,
    "ember_of_muspelheim": ember_muspelheim,
    "wyrm_scale": wyrm_scale,
    "hels_crown_shard": hels_crown_shard,
    "valkyrie_feather": valkyrie_feather,
    "warg_pelt": warg_pelt,
    "sleipnir_hair": sleipnir_hair,
    "ratatoskr_acorn": ratatoskr_acorn,
    "fenrirs_chain": fenrirs_chain,
    "nidhogg_summon": nidhogg_summon,
    "surtr_summon": surtr_summon,
    "hel_summon": hel_summon,
    "fenrir_bag": fenrir_bag,
    "nidhogg_bag": nidhogg_bag,
    "surtr_bag": surtr_bag,
    "hel_bag": hel_bag,
}
