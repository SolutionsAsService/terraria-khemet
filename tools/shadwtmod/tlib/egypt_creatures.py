"""egypt_creatures: Khemet enemies and bosses in the Terraria three-band style (gdada Polish run, 2026-12-03).

Contract as tlib/norse_reg.py: ENEMIES {key: (fn(frame) -> Canvas, frames)}, BOSSES {key: fn(frame, w, h) -> Canvas} (4 frames, face right).
Every part is a cell set painted in three hard bands, then one dark outline; one accent per creature.
  cobra 34x48 (3)  guardian 40x56 (3)  scarab 30x24 (4)  mummy 36x52 (3)  jackal 50x32 (3)  wraith 32x44 (4)
  bosses: forgotten 100x120, anubis 90x130, sun 140x150, apep 140x110
"""
import math
from .psprite import Canvas, hexc, CLEAR
from .art import ramp
from .norse_items import D, E, PG, CAP, PLY, SW, paint, fill, cut, finish, spline, INK, WHITE

LINEN, GOLD, LAPIS, TURQ = ramp("#d8ceac"), ramp("#e0b838"), ramp("#2a58b0"), ramp("#2ab0a0")
BASALT, SKIN, RED, WOOD, SAND = ramp("#3a3a46"), ramp("#b07a44"), ramp("#c02830"), ramp("#8a6a3a"), ramp("#d4be84")
BONE, FLAME, SUN, DUAT = ramp("#e6dfc8"), ramp("#ff7a30"), ramp("#f0b020"), ramp("#40c8e8")
EYE = hexc("#ffd23a")


def _limb(c, a, b, r0, r1, col):
    return paint(c, set(PLY([a, b], r0)) if r0 == r1 else _tap(a, b, r0, r1), col)


def _tap(a, b, r0, r1):
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) * 1.2))
    out = set()
    for i in range(n + 1):
        t = i / n
        out |= D(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, r0 + (r1 - r0) * t)
    return out


def limb(c, a, b, r0, r1, col):
    return paint(c, _tap(a, b, r0, r1), col)


def stripes(c, cells, col, step=4, phase=0, slope=0):
    """Thin bands across a cell set (linen wrapping, nemes stripes)."""
    for (x, y) in cells:
        if (y + phase + (x * slope) // 4) % step == 0:
            c.set(x, y, col)


# =============================================================== enemies
def enemy_cobra(frame, w=34, h=48):
    c = Canvas(w, h)
    g, bl = ramp("#3a8a4a"), ramp("#e0c870")
    sway = [0, 2, -1][frame % 3]
    coil = E(17, h - 8, 15, 7) | E(11, h - 12, 8, 5)
    paint(c, coil, g)
    stripes(c, {p for p in coil if p[1] > h - 10}, g[0], 3)
    neck = [(15, h - 12), (14 + sway * 0.5, h - 26), (16 + sway, h - 36)]
    paint(c, set(SW(spline(neck, 8), lambda t: 5 - 1.4 * t)), g)
    hood = PG([(16 + sway, 6), (6 + sway, 14), (9 + sway, 30), (17 + sway, 32), (25 + sway, 24), (26 + sway, 12)])
    paint(c, hood, g)
    fill(c, E(17 + sway, 22, 3.6, 8), bl[2])                                  # the pale throat
    fill(c, {(14 + sway, 15), (15 + sway, 14), (19 + sway, 14), (20 + sway, 15)}, g[0])   # the hood eyes
    fill(c, E(20 + sway, 9, 5.4, 4.4), g[2])
    paint(c, E(21 + sway, 9, 5, 4), g)
    c.set(23 + sway, 8, EYE)
    c.set(24 + sway, 8, EYE)
    fill(c, {(26 + sway, 12), (27 + sway, 13), (28 + sway, 14)}, hexc("#d03a30"))          # the tongue
    return finish(c)


def enemy_guardian(frame, w=40, h=56):
    c = Canvas(w, h)
    sw = [0, 4, -4][frame % 3]
    st, trim = ramp("#c4a870"), GOLD
    for sx in (-1, 1):                                                         # legs
        col = st if sx > 0 else ramp("#a08a58")
        limb(c, (20 + sx * 5, 36), (20 + sx * 6 + sw * sx * 0.5, 50), 4.4, 3.6, col)
        paint(c, PG([(14 + sx * 6 + sw * sx * 0.6, 50), (26 + sx * 6 + sw * sx * 0.6, 50), (28 + sx * 6 + sw * sx * 0.6, 55), (14 + sx * 6 + sw * sx * 0.6, 55)]), col)
    paint(c, PG([(9, 30), (31, 30), (33, 44), (7, 44)]), LINEN)                # the kilt
    stripes(c, PG([(9, 31), (31, 31), (33, 44), (7, 44)]), LINEN[0], 99)
    for x in range(10, 32, 4):
        fill(c, PG([(x, 33), (x + 1, 33), (x + 1, 43), (x, 43)]), LINEN[1])
    paint(c, PG([(9, 29), (31, 29), (31, 33), (9, 33)]), trim)
    paint(c, PG([(6, 14), (34, 14), (31, 31), (9, 31)]), st)                  # torso
    paint(c, PG([(9, 14), (31, 14), (31, 17), (9, 17)]), LAPIS)               # the collar
    paint(c, E(20, 17, 10, 4.4) & {p for p in E(20, 17, 10, 4.4) if p[1] >= 16}, trim)
    limb(c, (8, 17), (4, 30), 4, 3.6, st)                                      # arms
    limb(c, (32, 17), (36 + sw * 0.4, 28), 4, 3.6, st)
    fill(c, D(4, 31, 3), st[3]); fill(c, D(36 + sw * 0.4, 29, 3), st[3])
    f = (36 + sw * 0.4, 29)
    paint(c, PG([(f[0] - 1, f[1] - 4), (f[0] + 1, f[1] - 4), (f[0] + 1, f[1] + 12), (f[0] - 1, f[1] + 12)]), WOOD)      # a was-spear
    paint(c, PG([(f[0] - 3, f[1] - 12), (f[0] + 3, f[1] - 12), (f[0] + 1, f[1] - 4), (f[0] - 1, f[1] - 4)]), ramp("#e8c860"))
    paint(c, E(20, 8, 8, 8.4), st)                                             # head
    nem = PG([(11, 6), (20, 0), (29, 6), (31, 20), (25, 20), (25, 10), (15, 10), (15, 20), (9, 20)])
    paint(c, nem, LAPIS)
    stripes(c, nem, GOLD[2], 3)
    paint(c, PG([(12, 11), (28, 11), (28, 13), (12, 13)]), trim)
    fill(c, {(17, 16), (18, 16), (22, 16), (23, 16)}, EYE)                    # the burning eyes
    fill(c, PG([(19, 19), (22, 19), (22, 24), (19, 24)]), trim[1])           # a false beard
    return finish(c)


def enemy_scarab(frame, w=30, h=24):
    c = Canvas(w, h)
    sh = ramp("#1c8a98")
    fl = [0, -4, -7, -3][frame % 4]
    for k, dx in enumerate((6, 14, 22)):
        fill(c, PLY([(dx, 15), (dx - 2 + (k - 1) * 2, 21), (dx - 3 + (k - 1) * 3, 23)], 0.6), sh[1])
    wing = PG([(9, 12), (22, 12), (26, 10 + fl), (21, 6 + fl)])
    paint(c, wing, ramp("#bfe8e0"))
    paint(c, E(14, 14, 11, 7.2), sh)
    for y in range(8, 21):
        c.set(14, y, sh[0])
    paint(c, E(26, 13, 4, 3.6), GOLD)
    fill(c, {(27, 11), (28, 10)}, GOLD[4])                                    # the head and horns
    c.set(28, 13, hexc("#101010"))
    fill(c, {(8, 11), (9, 10), (10, 10)}, sh[3])
    return finish(c)


def enemy_mummy(frame, w=36, h=52):
    c = Canvas(w, h)
    sw = [0, 4, -4][frame % 3]
    for sx in (-1, 1):
        col = LINEN if sx > 0 else ramp("#b0a688")
        limb(c, (18 + sx * 4, 33), (18 + sx * 5 + sw * sx * 0.5, 47), 4.2, 3.4, col)
        paint(c, PG([(13 + sx * 5 + sw * sx * 0.5, 47), (24 + sx * 5 + sw * sx * 0.5, 47), (25 + sx * 5 + sw * sx * 0.5, 51), (13 + sx * 5 + sw * sx * 0.5, 51)]), col)
    body = PG([(8, 14), (28, 14), (26, 36), (10, 36)])
    paint(c, body, LINEN)
    stripes(c, body, LINEN[0], 4, 1, 1)
    limb(c, (9, 17), (3, 28), 3.8, 3.4, LINEN)                                 # one arm hangs
    arm = [(27, 17), (34, 21), (35, 26 + (frame % 2))]
    limb(c, arm[0], arm[1], 3.8, 3.4, LINEN); limb(c, arm[1], arm[2], 3.4, 3.2, LINEN)         # one reaches
    fill(c, E(10, 36, 5, 3), LINEN[1] if False else LINEN[0]) if False else None
    for k in range(3):                                                         # trailing bandage
        fill(c, PLY([(9 + k * 7, 36), (8 + k * 7 + (frame % 2), 40 + k % 2), (9 + k * 7, 43)], 0.8), LINEN[3])
    paint(c, E(18, 8, 7.6, 8), LINEN)
    stripes(c, E(18, 8, 7.6, 8), LINEN[0], 3, 0, 1)
    fill(c, PG([(13, 7), (24, 7), (24, 10), (13, 10)]), INK)                  # the gap in the wrapping
    fill(c, {(15, 8), (16, 8), (21, 8), (22, 8)}, EYE)
    return finish(c)


def enemy_jackal(frame, w=50, h=32):
    c = Canvas(w, h)
    fur, dk = ramp("#c89a5a"), ramp("#8a6238")
    sw = [0, 4, -4][frame % 3]
    for x0, sx in ((12, -1), (17, 1), (31, -1), (36, 1)):
        k = sw * sx
        col = fur if sx > 0 else dk
        limb(c, (x0, 17), (x0 + k * 0.6, 24), 3, 2.4, col)
        limb(c, (x0 + k * 0.6, 24), (x0 + k, h - 2), 2.4, 1.8, col)
    fill(c, PLY([(8, 14), (2, 8 + frame % 2), (1, 5)], 1.4), dk[2])           # the tail
    paint(c, E(22, 14, 15, 6.4), fur)
    paint(c, E(35, 12, 7, 7), fur)
    for k in range(5):                                                         # the ridge
        fill(c, {(14 + k * 4, 8), (15 + k * 4, 7)}, dk[1])
    paint(c, PG([(38, 6), (49, 12), (49, 15), (38, 17)]), fur)                 # the muzzle
    paint(c, PG([(37, 14), (48, 15), (46, 19 + frame % 2), (38, 18)]), RED)    # the jaw
    fill(c, {(44, 15), (46, 15)}, WHITE)
    paint(c, PG([(34, 7), (35, -0), (40, 7)]), fur)
    paint(c, PG([(38, 7), (41, 0), (44, 8)]), fur)                             # tall ears
    c.set(42, 10, EYE); c.set(43, 10, EYE)
    fill(c, E(38, 20, 5, 2.6), BONE[3])                                        # a pale chest
    paint(c, PG([(36, 14), (40, 14), (40, 17), (36, 17)]), GOLD)               # a gold collar
    return finish(c)


def enemy_wraith(frame, w=32, h=44):
    c = Canvas(w, h)
    sw = [0, 1.5, 0, -1.5][frame % 4]
    cl = ramp("#7ab8c8")
    body = PG([(10, 14), (22, 14), (26 + sw, 34), (22 + sw * 2, 42), (18 + sw, 36), (14 + sw * 2, 43), (9 + sw, 35), (6 + sw, 34)])
    paint(c, body, cl)
    for k in range(4):
        fill(c, PLY([(12 + k * 3, 20), (11 + k * 3 + sw, 34)], 0.5), cl[1])
    limb(c, (10, 16), (3, 24 + (frame % 2) * 2), 3, 2.2, cl)
    limb(c, (22, 16), (30, 22 - (frame % 2) * 2), 3, 2.2, cl)
    paint(c, E(16, 9, 7, 7.6), cl)
    nem = PG([(8, 8), (16, 1), (24, 8), (26, 18), (21, 18), (21, 10), (11, 10), (11, 18), (6, 18)])
    paint(c, nem, ramp("#2a58b0"))
    stripes(c, nem, GOLD[2], 3)
    fill(c, PG([(11, 8), (21, 8), (21, 12), (11, 12)]), INK)
    fill(c, {(13, 10), (14, 10), (18, 10), (19, 10)}, hexc("#aaf4ff"))
    return finish(c)


# =============================================================== bosses
def _usekh(c, cx, y, rx, ry):
    """The broad collar: gold, lapis, turquoise crescents with a bead rim."""
    lower = lambda cells: {p for p in cells if p[1] >= y}
    paint(c, lower(E(cx, y, rx, ry)), GOLD)
    paint(c, lower(E(cx, y, rx * 0.78, ry * 0.76)), LAPIS)
    paint(c, lower(E(cx, y, rx * 0.56, ry * 0.52)), TURQ)
    paint(c, lower(E(cx, y, rx * 0.34, ry * 0.3)), GOLD)


def _nemes(c, cx, y, w, hgt, flare):
    """The striped headcloth: a dome, two lappets falling in front of the shoulders, gold bands."""
    dome = E(cx, y, w, hgt) | PG([(cx - w, y), (cx + w, y), (cx + w + flare, y + hgt * 1.7), (cx - w - flare, y + hgt * 1.7)])
    paint(c, dome, LAPIS)
    stripes(c, dome, GOLD[2], 3)
    paint(c, PG([(cx - w, y - hgt * 0.1), (cx + w, y - hgt * 0.1), (cx + w, y + 3), (cx - w, y + 3)]), GOLD)


def boss_forgotten(frame, w=100, h=120):
    """A pharaoh wrapped in linen, crook and flail crossed on the chest, the double crown, a gold mask with burning eyes, hovering."""
    c = Canvas(w, h)
    cx = 50
    b = [3, 1, 3, 5][frame % 4]
    sh = [0, 2, 0, -2][frame % 4]
    for i, x in enumerate((cx - 22, cx - 10, cx + 2, cx + 14)):                 # a ragged hem: pointed tatters that taper
        paint(c, PG([(x - 6, 96 + b), (x + 6, 96 + b), (x + 1 + sh * (1 if i % 2 else -1), 108 + b + (i % 2) * 6)]), LINEN)
    skirt = PG([(cx - 22, 62 + b), (cx + 22, 62 + b), (cx + 28, 100 + b), (cx - 28, 100 + b)])
    paint(c, skirt, LINEN)
    stripes(c, skirt, LINEN[0], 5, 0, 1)
    for x in range(cx - 22, cx + 24, 8):
        fill(c, PG([(x, 66 + b), (x + 1, 66 + b), (x + 2, 98 + b), (x + 1, 98 + b)]), LINEN[3])
    paint(c, PG([(cx - 22, 62 + b), (cx + 22, 62 + b), (cx + 22, 68 + b), (cx - 22, 68 + b)]), GOLD)               # a gold belt
    paint(c, PG([(cx - 14, 66 + b), (cx + 14, 66 + b), (cx, 84 + b)]), ramp("#e8e0d0"))                           # the apron
    torso = PG([(cx - 28, 38 + b), (cx + 28, 38 + b), (cx + 22, 64 + b), (cx - 22, 64 + b)])
    paint(c, torso, LINEN)
    stripes(c, torso, LINEN[0], 5, 1, -1)
    limb(c, (cx - 26, 42 + b), (cx - 36, 56 + b), 5.4, 4.6, LINEN)             # the arms crossed over the chest
    limb(c, (cx - 36, 56 + b), (cx + 12, 52 + b), 4.6, 4.0, LINEN)
    limb(c, (cx + 26, 42 + b), (cx + 36, 56 + b), 5.4, 4.6, LINEN)
    limb(c, (cx + 36, 56 + b), (cx - 12, 56 + b), 4.6, 4.0, LINEN)
    fill(c, D(cx + 12, 52 + b, 3.4) | D(cx - 12, 56 + b, 3.4), LINEN[3])
    # crook (left, diagonal) and flail (right, diagonal)
    crook = [(cx + 16, 64 + b), (cx + 6, 40 + b), (cx - 10, 14 + b)]
    paint(c, set(SW(crook, 1.7)), GOLD)
    for k in range(0, 14, 4):
        fill(c, PG([(cx + 6 - k * 0.9, 40 + b - k * 1.5), (cx + 8 - k * 0.9, 40 + b - k * 1.5), (cx + 8 - k * 0.9, 42 + b - k * 1.5), (cx + 6 - k * 0.9, 42 + b - k * 1.5)]), RED[2])
    paint(c, set(SW([(cx - 10, 14 + b), (cx - 14, 6 + b), (cx - 6, 2 + b), (cx - 2, 8 + b)], 1.5)), GOLD)
    flail = [(cx - 16, 66 + b), (cx - 4, 42 + b), (cx + 12, 22 + b)]
    paint(c, set(SW(flail, 1.5)), WOOD)
    sw0 = 0 if frame % 2 else 3
    for k, (dx, dy) in enumerate(((8 + sw0, 0), (14 + sw0, 7), (6 + sw0, 8))):  # three beaded strands
        pts = [(cx + 12, 22 + b), (cx + 12 + dx * 0.5, 24 + b + dy * 0.5), (cx + 12 + dx, 24 + b + dy)]
        paint(c, set(SW(pts, 1.1)), GOLD)
        fill(c, D(cx + 12 + dx, 25 + b + dy, 1.8), RED[3])
    _usekh(c, cx, 34 + b, 24, 12)
    head = E(cx, 24 + b, 11, 13)
    paint(c, head, GOLD)                                                        # the funerary mask
    fill(c, PG([(cx - 8, 23 + b), (cx + 8, 23 + b), (cx + 8, 26 + b), (cx - 8, 26 + b)]), INK)
    fill(c, {(cx - 5, 24 + b), (cx - 4, 24 + b), (cx + 4, 24 + b), (cx + 5, 24 + b)}, EYE)
    fill(c, PG([(cx - 1, 27 + b), (cx + 1, 27 + b), (cx + 2, 32 + b), (cx - 2, 32 + b)]), GOLD[1])           # nose
    paint(c, PG([(cx - 3, 36 + b), (cx + 3, 36 + b), (cx + 2, 42 + b), (cx, 45 + b), (cx - 2, 42 + b)]), LAPIS)     # the braided beard
    nem = PG([(cx - 12, 16 + b), (cx - 2, 8 + b), (cx + 12, 16 + b), (cx + 20, 36 + b), (cx + 12, 36 + b), (cx + 10, 22 + b), (cx - 10, 22 + b), (cx - 12, 36 + b), (cx - 20, 36 + b)])
    paint(c, nem, LAPIS)
    stripes(c, nem, GOLD[2], 3)
    paint(c, PG([(cx - 13, 16 + b), (cx + 13, 16 + b), (cx + 13, 20 + b), (cx - 13, 20 + b)]), GOLD)
    paint(c, PG([(cx - 6, 6 + b), (cx + 6, 6 + b), (cx + 12, 14 + b), (cx - 12, 14 + b)]), RED)                       # the red crown
    paint(c, PG([(cx - 4, -0), (cx + 4, 0), (cx + 8, 10 + b), (cx - 8, 10 + b)]) if False else PG([(cx - 3, 1 + b), (cx + 3, 1 + b), (cx + 6, 12 + b), (cx - 6, 12 + b)]), ramp("#f4ecd8"))      # the white crown
    fill(c, D(cx, 2 + b, 2.2), ramp("#f4ecd8")[3])
    fill(c, PG([(cx + 10, 17 + b), (cx + 14, 12 + b), (cx + 15, 18 + b)]), ramp("#40c070")[3])                           # the cobra at the brow
    return finish(c)


def boss_anubis(frame, w=90, h=130):
    """A jackal-headed judge: black skin, gold collar, a white kilt, the was-staff in one hand and the scales of Maat in the other."""
    c = Canvas(w, h)
    cx = 40
    b = [0, -1, 0, 1][frame % 4]
    sw = [0, 3, 0, -3][frame % 4]
    for sx in (-1, 1):                                                          # legs
        col = BASALT if sx > 0 else ramp("#262630")
        limb(c, (cx + sx * 8, 80 + b), (cx + sx * 9 + sw * sx * 0.4, 118), 6.6, 5.4, col)
        paint(c, PG([(cx + sx * 9 - 8 + sw * sx * 0.4, 118), (cx + sx * 9 + 9 + sw * sx * 0.4, 118), (cx + sx * 9 + 11 + sw * sx * 0.4, 126), (cx + sx * 9 - 8 + sw * sx * 0.4, 126)]), GOLD)
    kilt = PG([(cx - 17, 70 + b), (cx + 17, 70 + b), (cx + 22, 100 + b), (cx - 22, 100 + b)])
    paint(c, kilt, LINEN)
    for x in range(cx - 18, cx + 20, 5):
        fill(c, PG([(x, 74 + b), (x + 1, 74 + b), (x + 2, 99 + b), (x + 1, 99 + b)]), LINEN[1])
    paint(c, PG([(cx - 17, 70 + b), (cx + 17, 70 + b), (cx + 17, 76 + b), (cx - 17, 76 + b)]), GOLD)
    paint(c, PG([(cx - 6, 76 + b), (cx + 6, 76 + b), (cx + 7, 96 + b), (cx - 7, 96 + b)]), GOLD)               # the apron
    paint(c, PG([(cx - 6, 96 + b), (cx + 7, 96 + b), (cx + 7, 99 + b), (cx - 6, 99 + b)]), RED)
    torso = PG([(cx - 26, 34 + b), (cx + 26, 34 + b), (cx + 18, 70 + b), (cx - 18, 70 + b)])
    paint(c, torso, BASALT)
    fill(c, E(cx - 9, 48 + b, 9, 6), BASALT[3]); fill(c, E(cx + 9, 48 + b, 9, 6), BASALT[3])                 # pectoral light
    for y in (58, 63):
        fill(c, PG([(cx - 8, y + b), (cx + 8, y + b), (cx + 8, y + 1 + b), (cx - 8, y + 1 + b)]), BASALT[1])
    _usekh(c, cx, 34 + b, 26, 14)
    # the staff arm, raised, on the right; scales on the left
    s0 = (cx + 24, 44 + b)
    limb(c, s0, (cx + 34, 58 + b), 5.4, 4.6, BASALT)
    paint(c, PG([(cx + 34, 8 + b), (cx + 37, 8 + b), (cx + 37, 124), (cx + 34, 124)]), GOLD)
    paint(c, PG([(cx + 30, 8 + b), (cx + 41, 8 + b), (cx + 41, 14 + b), (cx + 30, 14 + b)]) if False else PG([(cx + 32, 3 + b), (cx + 42, 1 + b), (cx + 40, 9 + b), (cx + 35, 9 + b)]), GOLD)      # the Set-head
    fill(c, D(cx + 35, 62 + b, 4.4), BASALT[3])
    limb(c, (cx - 24, 44 + b), (cx - 36, 62 + b), 5.4, 4.6, BASALT)
    limb(c, (cx - 36, 62 + b), (cx - 40, 78 + b), 4.6, 4.0, BASALT)
    bx, by = cx - 40, 78 + b
    fill(c, D(bx, by, 4), BASALT[3])
    paint(c, PG([(bx - 1, by - 4), (bx + 1, by - 4), (bx + 1, by + 16), (bx - 1, by + 16)]), GOLD)
    paint(c, PG([(bx - 18, by + 6), (bx + 14, by + 6), (bx + 14, by + 8), (bx - 18, by + 8)]), GOLD)              # the beam
    for px in (bx - 18, bx + 14):
        fill(c, PLY([(px, by + 8), (px - 4, by + 18)], 0.5) | PLY([(px, by + 8), (px + 4, by + 18)], 0.5), GOLD[2])
        paint(c, PG([(px - 7, by + 18 + (sw if px < bx else -sw) * 0.3), (px + 7, by + 18), (px + 5, by + 22), (px - 5, by + 22)]), BASALT)
    fill(c, {(bx - 18, by + 16), (bx - 17, by + 15), (bx - 17, by + 14)}, WHITE)                                 # a feather in one pan
    fill(c, D(bx + 14, by + 16, 2), DUAT[3])
    # the jackal head, in profile, facing right
    paint(c, E(cx + 2, 20 + b, 14, 12), BASALT)
    paint(c, PG([(cx + 6, 12 + b), (cx + 36, 20 + b), (cx + 37, 25 + b), (cx + 6, 29 + b)]), BASALT)           # the long snout
    fill(c, PG([(cx + 12, 26 + b), (cx + 36, 24 + b), (cx + 35, 26 + b), (cx + 12, 29 + b)]), BASALT[1])
    fill(c, {(cx + 35, 20 + b), (cx + 36, 20 + b), (cx + 36, 21 + b)}, hexc("#101014"))                         # the nose
    paint(c, PG([(cx - 10, 14 + b), (cx - 6, 3 + b), (cx + 2, 12 + b)]), BASALT)                              # the ears
    paint(c, PG([(cx + 0, 12 + b), (cx + 8, 0 + b), (cx + 12, 12 + b)]), BASALT)
    fill(c, PG([(cx - 7, 12 + b), (cx - 6, 6 + b), (cx - 2, 12 + b)]), GOLD[1]); fill(c, PG([(cx + 4, 11 + b), (cx + 8, 4 + b), (cx + 9, 11 + b)]), GOLD[1])
    fill(c, {(cx + 14, 17 + b), (cx + 15, 17 + b), (cx + 16, 17 + b), (cx + 15, 16 + b)}, EYE)
    paint(c, PG([(cx - 12, 22 + b), (cx - 2, 22 + b), (cx + 2, 36 + b), (cx - 12, 36 + b)]), GOLD)               # the lappet behind
    fill(c, PG([(cx - 2, 12 + b), (cx + 10, 11 + b), (cx + 10, 14 + b), (cx - 2, 15 + b)]), GOLD[2])
    return finish(c)


def boss_sun(frame, w=140, h=150):
    """Ra's avatar: a golden king inside a great sun disc, spread falcon wings, rays that turn each frame."""
    c = Canvas(w, h)
    cx, cy = 70, 68
    ph = frame * math.pi / 16
    for k in range(16):                                                         # the rays
        a = k * math.pi / 8 + ph
        L = 64 if k % 2 == 0 else 56
        fill(c, PLY([(cx + 44 * math.cos(a), cy + 44 * math.sin(a)), (cx + L * math.cos(a), cy + L * math.sin(a))], 2.4 if k % 2 == 0 else 1.6), SUN[3] if k % 2 == 0 else FLAME[3])
    paint(c, D(cx, cy, 46), FLAME)
    paint(c, D(cx, cy, 38), SUN)
    fill(c, D(cx, cy, 30), SUN[3])
    flap = [0, -4, -7, -3][frame % 4]
    for sx in (-1, 1):                                                          # wings, three tiers of feathers
        for tier, (ln, y0) in enumerate(((52, 78), (44, 90), (34, 100))):
            for i in range(5):
                x0 = cx + sx * (16 + i * 6)
                fill(c, PLY([(x0, y0 - flap * (1 - tier * 0.2) * (i / 4)), (x0 + sx * 4, y0 + ln * 0.5 - flap * 0.3 * (i / 4)), (x0 + sx * 3, y0 + ln * 0.7)], 2.6), (LAPIS if tier == 0 else (TURQ if tier == 1 else GOLD))[2 + (i % 2)])
    body = PG([(cx - 20, 56), (cx + 20, 56), (cx + 14, 112), (cx - 14, 112)])
    paint(c, body, GOLD)
    paint(c, PG([(cx - 16, 92), (cx + 16, 92), (cx + 18, 116), (cx - 18, 116)]), LINEN)
    paint(c, PG([(cx - 16, 92), (cx + 16, 92), (cx + 16, 97), (cx - 16, 97)]), RED)
    _usekh(c, cx, 58, 24, 12)
    limb(c, (cx - 20, 62), (cx - 36, 74), 5, 4.4, GOLD)
    limb(c, (cx + 20, 62), (cx + 36, 74), 5, 4.4, GOLD)
    orb = (cx, 82)
    fill(c, D(cx - 36, 77, 4), GOLD[3]); fill(c, D(cx + 36, 77, 4), GOLD[3])
    for k in range(8):
        a = k * math.pi / 4 + ph
        fill(c, PLY([(cx + 9 * math.cos(a), 94 + 9 * math.sin(a)), (cx + 13 * math.cos(a), 94 + 13 * math.sin(a))], 0.9), WHITE if k % 2 else SUN[4])
    paint(c, D(cx, 94, 7), FLAME)
    fill(c, D(cx, 94, 3.6), SUN[4])
    paint(c, E(cx, 40, 11, 13), GOLD)
    paint(c, PG([(cx - 12, 36), (cx - 4, 28), (cx + 12, 36), (cx + 14, 54), (cx + 8, 54), (cx + 8, 42), (cx - 8, 42), (cx - 8, 54), (cx - 14, 54)]), LAPIS)
    paint(c, PG([(cx - 13, 28), (cx + 13, 28), (cx + 13, 33), (cx - 13, 33)]), GOLD)
    fill(c, {(cx - 5, 38), (cx - 4, 38), (cx + 4, 38), (cx + 5, 38)}, hexc("#ffffff"))
    fill(c, PG([(cx - 1, 40), (cx + 1, 40), (cx + 2, 45), (cx - 2, 45)]), GOLD[1])
    fill(c, {(cx + 12, 28), (cx + 13, 22), (cx + 14, 28)}, RED[3])
    paint(c, PG([(cx - 7, 22), (cx + 7, 22), (cx + 8, 30), (cx - 8, 30)]), RED)
    paint(c, PG([(cx - 3, 8), (cx + 3, 8), (cx + 6, 22), (cx - 6, 22)]), ramp("#f4ecd8"))
    return finish(c)


def boss_apep(frame, w=140, h=110):
    """Apep, the devourer of the sun: a reared night-serpent with a spread hood and a coiled body, gold eyes, red belly scutes."""
    c = Canvas(w, h)
    g, bel = ramp("#4a3a78"), ramp("#d85a4a")
    sway = [0, 2, 0, -2][frame % 4]
    coil = [(14, 90), (32, 96 + sway * 0.5), (60, 90), (92, 96), (110, 88), (96, 78), (70, 82), (58, 68), (66, 52)]
    body = SW(spline(coil + [(70 + sway, 40), (76 + sway, 26)], 10), lambda t: 11 - 5 * t if t < 0.8 else 8)
    paint(c, set(body), g)
    for (x, y), t in body.items():                                              # the belly scutes catch the light
        if (x - 1, y) in body and (x, y + 1) not in body and (x + y) % 3 == 0:
            c.set(x, y, bel[2])
    for (x, y), t in body.items():
        if x % 5 == 0 and y % 5 == 2:
            c.set(x, y, g[3])
    hood = PG([(80 + sway, 22), (58 + sway, 20), (50 + sway, 40), (62 + sway, 60), (78 + sway, 62), (96 + sway, 48), (96 + sway, 30)])
    paint(c, hood, g)
    fill(c, E(74 + sway, 44, 10, 14), bel[1])
    fill(c, E(74 + sway, 44, 5, 9), bel[3])
    for (ex, ey) in ((60, 40), (88, 40)):
        fill(c, D(ex + sway, ey, 3), GOLD[3])
        fill(c, {(ex + sway, ey)}, INK)
    paint(c, E(94 + sway, 18, 14, 10), g)                                       # the head, facing right
    paint(c, PG([(98 + sway, 12), (132 + sway, 20), (132 + sway, 26), (98 + sway, 28)]), g)
    fill(c, PG([(102 + sway, 24), (130 + sway, 24), (126 + sway, 30 + frame % 2 * 2), (102 + sway, 28)]), RED[2])
    fill(c, {(112 + sway, 26), (113 + sway, 28), (122 + sway, 26), (123 + sway, 28)}, WHITE)                     # fangs
    fill(c, D(102 + sway, 16, 3), GOLD[3]); fill(c, {(103 + sway, 16)}, INK)
    fill(c, PLY([(132 + sway, 22), (138, 24 + frame % 2 * 2)], 0.8), RED[3])
    return finish(c)


ENEMIES = {"tomb_cobra": (enemy_cobra, 3), "tomb_guardian": (enemy_guardian, 3), "sacred_scarab": (enemy_scarab, 4),
           "mummy_priest": (enemy_mummy, 3), "sand_jackal": (enemy_jackal, 3), "tomb_wraith": (enemy_wraith, 4)}
BOSSES = {"khemet_forgotten": boss_forgotten, "khemet_anubis": boss_anubis, "khemet_sun": boss_sun, "khemet_apep": boss_apep}
