"""egypt_items: Khemet items, tiles and projectiles in the Terraria three-band style (gdada Polish run, 2026-12-03).

Same contract as norse_items (see tlib/norse_reg.py): ITEMS {key: fn(spec) -> Canvas}, TILES {key: fn() -> 16x16}, PROJ {key: fn(spec) -> Canvas}.
One style: every part is a cell set painted in THREE hard bands (light upper-left, shadow lower-right), one dark outline, one accent colour, no semi-transparent pixels.
The item's palette name (gold, duat, flame, sun, basalt, wood, scarab) picks the main ramp, so one drawing serves a whole tier.
"""
import math
from .psprite import Canvas, hexc, CLEAR, PALETTES
from .art import ramp
from .norse_items import D, E, PG, CAP, PLY, SW, paint, fill, cut, finish, Fr, Q, PF, spline, INK, WHITE


def RP(name):
    return ramp(PALETTES[name]["base"] if name in PALETTES else name)


LINEN, GOLD, LAPIS, TURQ, WOOD = RP("linen"), RP("gold"), RP("lapis"), RP("turquoise"), RP("wood")
STEEL = ramp("#b8c4d4")


def _metal(pal):
    """The blade metal for a tier: gold for the first, blue steel for Duat, fire-bronze for the sun."""
    return {"gold": ramp("#e8c860"), "duat": ramp("#8fd8f0"), "flame": ramp("#ff9a48"), "sun": ramp("#ffd040")}.get(pal, STEEL)


# ------------------------------------------------------------------ materials
def shard(spec):
    c = Canvas(22, 26)
    r = RP(spec.get("palette", "sun"))
    paint(c, PG([(11, 1), (18, 8), (17, 20), (11, 25), (5, 20), (4, 8)]), r)
    fill(c, PG([(11, 1), (11, 25), (5, 20), (4, 8)]), r[3])        # the lit facet
    fill(c, PG([(11, 1), (18, 8), (17, 20), (11, 25)]), r[1])       # the shaded facet
    fill(c, PG([(11, 1), (11, 12), (6, 9)]), r[4])                  # a bright tip
    c.set(7, 10, WHITE); c.set(8, 11, WHITE)
    return finish(c)


# ------------------------------------------------------------------ weapons
def khopesh(spec):
    c = Canvas(44, 44)
    m = _metal(spec.get("palette", "gold"))
    f = Fr(5, 39, 52)
    paint(c, Q(f, -2, 11, -1.4, 1.4), ramp("#7a4a22"))                    # the grip
    for u in (1, 4, 7):
        f.line(c, u, -1.4, u, 1.4, ramp("#7a4a22")[0])
    paint(c, D(*f.pt(-2.5, 0), 2.6), GOLD)                                  # the pommel
    paint(c, Q(f, 11, 13.5, -4, 4), GOLD)                                   # the guard
    blade = SW(spline([f.pt(13, 0), f.pt(24, 0), (22, 14), (28, 7), (36, 4), (41, 8), (42, 14)], 10), lambda t: 2.5 - 1.5 * t * t)
    paint(c, set(blade), m)
    inner = {(x, y) for (x, y), t in blade.items() if t > 0.3 and (x - 1, y) in blade and (x, y - 1) in blade and (x + 1, y + 1) not in blade}
    fill(c, inner, m[4])                                                    # a bright edge on the cutting side
    c.set(*[int(v) for v in f.pt(12.5, 0)], spec.get("accent") and m[0] or m[0])
    return finish(c)


def staff(spec):
    c = Canvas(40, 40)
    pal, acc = spec.get("palette", "wood"), spec.get("accent", "sun")
    shaft = RP(pal if pal not in ("gold", "wood") else ("wood" if pal == "wood" else "gold"))
    top = RP(acc)
    f = Fr(5, 36, 50)
    paint(c, Q(f, -1, 31, -1.2, 1.2), shaft)
    paint(c, Q(f, 6, 9, -2.2, 2.2), GOLD)                                    # a collar
    ox, oy = f.pt(35, 0)
    ox, oy = int(ox), int(oy)
    for k in range(8):                                                        # the rays
        a = k * math.pi / 4 + 0.2
        fill(c, CAP((ox + 5.2 * math.cos(a), oy + 5.2 * math.sin(a)), (ox + 8.4 * math.cos(a), oy + 8.4 * math.sin(a)), 0.7), top[3])
    paint(c, D(ox, oy, 4.6), top)
    c.set(ox - 2, oy - 2, WHITE)
    paint(c, PG([(ox - 4, oy + 3), (ox + 4, oy + 3), (ox + 3, oy + 6), (ox - 3, oy + 6)]), GOLD)   # the cup that holds it
    return finish(c)


def bow(spec):
    c = Canvas(36, 44)
    g = GOLD
    limb = SW(spline([(10, 3), (24, 9), (28, 22), (24, 35), (10, 41)], 12), lambda t: 2.2 - 1.0 * abs(t - 0.5) * 2 + 0.2)
    paint(c, set(limb), g)
    fill(c, D(10, 3, 2.4) | D(10, 41, 2.4), g[3])                            # falcon-head nocks
    fill(c, {(8, 2), (9, 2), (8, 3)} | {(8, 40), (9, 40), (8, 41)}, g[4])
    fill(c, {(8, 4), (7, 5)} | {(8, 38), (7, 37)}, g[0])                    # hooked beaks
    paint(c, Q(Fr(24, 22, 90), -4, 4, -2.4, 2.4), RP("#6a3a1a"))             # the leather grip
    for y in range(4, 40):
        c.set(11, y, ramp("#f0e6c8")[3])                                      # the string
    paint(c, PG([(26, 19), (31, 22), (26, 25)]), RP("turquoise"))            # a turquoise eye of Horus on the riser
    c.set(28, 22, WHITE)
    return finish(c)


# ------------------------------------------------------------------ accessories
def scarab(spec):
    c = Canvas(30, 30)
    body = RP(spec.get("palette", "scarab"))
    trim = RP(spec.get("accent", "gold"))
    for sy in (-1, 1):
        for k, (dx, dy) in enumerate(((-9, -4), (-10, 1), (-8, 6))):         # three legs a side
            fill(c, PLY([(15 + sy * 5, 15 + dy * 0.5 + 1), (15 + sy * (9 + k), 15 + dy), (15 + sy * (12 + k * 0.5), 15 + dy + 3)], 0.7), trim[2])
    paint(c, E(15, 16, 8.5, 10), body)
    paint(c, E(15, 6, 4.8, 3.4), trim)                                        # the head with its clypeus
    fill(c, {(12, 4), (14, 3), (16, 3), (18, 4)}, trim[4])
    for y in range(9, 25):
        c.set(15, y, trim[1])                                                 # the wing-case seam
    fill(c, PLY([(15, 9), (9, 12), (8, 18)], 0.4) | PLY([(15, 9), (21, 12), (22, 18)], 0.4), body[0])
    paint(c, D(15, 11, 2.2), trim)                                            # the sun disc it rolls
    c.set(14, 10, WHITE)
    return finish(c)


def ankh(spec):
    c = Canvas(32, 32)
    g = RP(spec.get("palette", "gold"))
    paint(c, E(16, 9, 6.4, 7.8) - E(16, 9, 3.3, 5), g)
    paint(c, Q(Fr(16, 16, -90), 0, 14, -2.4, 2.4), g)
    paint(c, PG([(6, 16), (26, 16), (26, 20), (6, 20)]), g)
    paint(c, D(16, 18, 2.4), RP("lapis"))
    c.set(15, 17, WHITE)
    return finish(c)


def sun_disc(spec):
    """The winged sun: a disc with a cobra on each side and two spread wings."""
    c = Canvas(32, 32)
    g, fl = RP("sun"), RP("flame")
    for sx in (-1, 1):
        for i in range(4):                                                    # wing feathers in tiers
            fill(c, PLY([(16 + sx * 5, 15 + i), (16 + sx * (11 + i * 1.6), 12 + i * 2.4), (16 + sx * (14 + i * 1.4), 16 + i * 2.6)], 1.1), (g if i % 2 else fl)[2 + i % 2])
    paint(c, D(16, 15, 6.4), g)
    paint(c, D(16, 15, 3.6), fl)
    c.set(14, 13, WHITE)
    paint(c, PG([(13, 21), (19, 21), (18, 28), (14, 28)]), RP("#d03a30"))     # a pendant
    return finish(c)


# ------------------------------------------------------------------ summon items
def cartouche(spec):
    c = Canvas(30, 36)
    g, ac = RP(spec.get("palette", "gold")), RP(spec.get("accent", "blood"))
    ring = set(PG([(5, 5), (25, 5), (25, 31), (5, 31)])) & (E(15, 5, 10, 4) | PG([(5, 5), (25, 5), (25, 29), (5, 29)]) | E(15, 29, 10, 4))
    inner = (E(15, 6, 6, 3) | PG([(9, 6), (21, 6), (21, 28), (9, 28)]) | E(15, 28, 6, 3))
    paint(c, ring, g)
    paint(c, inner, ramp("#2a2230"), tones=(0, 0, 1))
    paint(c, PG([(3, 29), (27, 29), (27, 33), (3, 33)]), g)                  # the bar at the foot
    for y, x0, x1 in ((9, 12, 18), (13, 11, 14), (13, 16, 19), (17, 12, 18), (21, 11, 19), (24, 13, 17)):
        fill(c, PG([(x0, y), (x1, y), (x1, y + 2), (x0, y + 2)]), ac[3])      # the glyphs
    fill(c, D(15, 17, 1), ac[4])
    return finish(c)


def scales(spec):
    c = Canvas(30, 36)
    g, ac = RP(spec.get("palette", "basalt")), RP(spec.get("accent", "duat"))
    gold = GOLD
    paint(c, PG([(14, 4), (16, 4), (16, 32), (14, 32)]), gold)
    paint(c, PG([(10, 31), (20, 31), (22, 35), (8, 35)]), g)
    paint(c, PG([(3, 8), (27, 8), (27, 10), (3, 10)]), gold)                  # the beam
    paint(c, D(15, 6, 2.2), ac)
    for sx, x in ((-1, 5), (1, 25)):
        for dx in (-3.6, 3.6):
            fill(c, CAP((x, 10), (x + dx, 20), 0.5), gold[2])
        paint(c, E(x, 22, 5.6, 2.6) & {p for p in E(x, 22, 5.6, 2.6) if p[1] >= 21}, g)
    fill(c, D(5, 19, 1.6), ac[3])                                             # the feather of Maat on one pan
    fill(c, {(24, 19), (25, 18), (26, 18), (26, 19)}, WHITE)
    return finish(c)


def relic(spec):
    c = Canvas(30, 36)
    g, fl = RP(spec.get("palette", "sun")), RP(spec.get("accent", "flame"))
    paint(c, PG([(8, 30), (22, 30), (24, 35), (6, 35)]), GOLD)                # a plinth
    paint(c, PG([(13, 24), (17, 24), (18, 30), (12, 30)]), GOLD)
    for k in range(12):
        a = k * math.pi / 6
        fill(c, CAP((15 + 7.6 * math.cos(a), 13 + 7.6 * math.sin(a)), (15 + 12 * math.cos(a), 13 + 12 * math.sin(a)), 0.8), g[3])
    paint(c, D(15, 13, 7), g)
    paint(c, D(15, 13, 4), fl)
    fill(c, {(13, 11), (14, 10)}, WHITE)
    return finish(c)


def bag(spec):
    c = Canvas(30, 32)
    b, ac = RP(spec.get("palette", "wood")), RP(spec.get("accent", "gold"))
    paint(c, E(15, 20, 12, 10.5) | PG([(10, 7), (20, 7), (22, 14), (8, 14)]), b)
    paint(c, PG([(10, 5), (20, 5), (21, 9), (9, 9)]), b)                      # the gathered neck
    paint(c, PG([(8, 9), (22, 9), (22, 12), (8, 12)]), ac)                    # the cord
    fill(c, {(14, 12), (15, 12), (14, 13), (15, 13), (14, 14), (15, 14)}, ac[1])
    paint(c, E(15, 21, 4.6, 5.4), ac)                                         # the emblem: a sun disc on the sack
    paint(c, D(15, 21, 2.2), RP("flame"))
    fill(c, {(14, 20)}, WHITE)
    for x in (6, 24):
        fill(c, {(x, 4), (x, 3), (x + (1 if x < 15 else -1), 2)}, ac[3])      # the frayed ends
    return finish(c)


def potion(spec):
    c = Canvas(22, 30)
    liq = RP(spec.get("palette", "sun"))
    paint(c, E(11, 20, 8.4, 8.4), ramp("#9ab4c8"), tones=(1, 2, 3))
    paint(c, E(11, 21, 7, 7) & {p for p in E(11, 21, 7, 7) if p[1] >= 17}, liq)
    paint(c, PG([(8, 7), (14, 7), (14, 12), (8, 12)]), ramp("#9ab4c8"))
    paint(c, PG([(7, 5), (15, 5), (15, 8), (7, 8)]), ramp("#9ab4c8"))
    paint(c, PG([(8, 1), (14, 1), (14, 5), (8, 5)]), ramp("#9a6a38"))         # the cork
    fill(c, {(6, 18), (6, 19), (7, 16)}, WHITE)
    return finish(c)


# ------------------------------------------------------------------ tiles (16x16, seamless)
def _tile(rows, cols_off, base, mortar_i=0, hi_i=3):
    c = Canvas(16, 16)
    r = ramp(base)
    for ry in range(rows):
        h = 16 // rows
        off = 0 if ry % 2 == 0 else cols_off
        for y in range(ry * h, ry * h + h):
            for x in range(16):
                xx = (x - off) % (16 if cols_off == 0 else 8)
                ey = y - ry * h
                col = r[2]
                if ey == h - 1 or xx == (15 if cols_off == 0 else 7):
                    col = r[mortar_i]
                elif ey == 0 or xx == 0:
                    col = r[hi_i]
                c.set(x, y, col)
    return c


def brick():
    c = _tile(4, 4, "#d4be84")
    r = ramp("#d4be84")
    for x, y in ((3, 1), (11, 2), (6, 5), (13, 6), (2, 9), (10, 10), (5, 13), (14, 14)):
        c.set(x, y, r[1])
    return c


def golden():
    c = _tile(2, 0, "#e0b838")
    r = ramp("#e0b838")
    for x, y in ((3, 3), (11, 4), (7, 12), (14, 11)):
        c.set(x, y, r[4])
    return c


def hieroglyph():
    c = Canvas(16, 16)
    r = ramp("#d4be84")
    for y in range(16):
        for x in range(16):
            c.set(x, y, r[2])
    for y in range(16):
        c.set(0, y, r[3]); c.set(15, y, r[0])
    for x in range(16):
        c.set(x, 0, r[3]); c.set(x, 15, r[0])
    k = ramp("#5a4a2a")
    for (x0, y0, kind) in ((2, 2, "eye"), (9, 2, "ankh"), (2, 9, "bird"), (9, 9, "wave")):
        if kind == "eye":
            for dx in range(5):
                c.set(x0 + dx, y0 + 2, k[1])
            c.set(x0 + 2, y0 + 1, k[1]); c.set(x0 + 2, y0 + 3, k[1]); c.set(x0 + 2, y0 + 2, k[0])
            c.set(x0 + 1, y0 + 4, k[1]); c.set(x0 + 3, y0 + 4, k[1])
        elif kind == "ankh":
            c.set(x0 + 2, y0, k[1]); c.set(x0 + 1, y0 + 1, k[1]); c.set(x0 + 3, y0 + 1, k[1]); c.set(x0 + 2, y0 + 2, k[1])
            for dy in range(2, 6):
                c.set(x0 + 2, y0 + dy, k[1])
            for dx in range(5):
                c.set(x0 + dx, y0 + 3, k[1])
        elif kind == "bird":
            for dx, dy in ((0, 3), (1, 2), (2, 2), (3, 1), (4, 1), (2, 3), (3, 3), (1, 4), (2, 4)):
                c.set(x0 + dx, y0 + dy, k[1])
            c.set(4 + x0 - 1, y0 + 2, k[0])
        else:
            for dx in range(6):
                c.set(x0 + dx, y0 + 1 + (dx % 2) * 2, k[1])
    return c


def lapis():
    c = Canvas(16, 16)
    r = ramp("#2a58b0")
    for y in range(16):
        for x in range(16):
            c.set(x, y, r[2])
    for y in range(16):
        c.set(0, y, r[3]); c.set(15, y, r[0])
    for x in range(16):
        c.set(x, 0, r[3]); c.set(x, 15, r[0])
    g = GOLD
    for x, y in ((3, 4), (8, 2), (12, 6), (5, 9), (10, 11), (2, 13), (13, 13), (7, 6)):
        c.set(x, y, g[3]); c.set(x + 1, y, g[2]) if x + 1 < 15 else None
    for x in range(2, 14):
        c.set(x, 8, r[1])
    return c


# ------------------------------------------------------------------ projectiles
def proj_orb(spec):
    w, h = spec.get("size", [18, 18])
    c = Canvas(w, h)
    r = RP(spec.get("palette", "sun"))
    cx, cy = w / 2, h / 2
    paint(c, D(cx, cy, min(w, h) / 2 - 1), r)
    fill(c, D(cx, cy, min(w, h) / 4.2), r[4])
    fill(c, {(int(cx) - 2, int(cy) - 2)}, WHITE)
    for k in range(6):                                                        # a spiky corona
        a = k * math.pi / 3 + 0.3
        fill(c, {(int(cx + (min(w, h) / 2 - 0.6) * math.cos(a)), int(cy + (min(w, h) / 2 - 0.6) * math.sin(a)))}, r[3])
    return finish(c)


def proj_ray(spec):
    w, h = spec.get("size", [14, 34])
    c = Canvas(w, h)
    r = RP(spec.get("palette", "flame"))
    cx = w / 2
    paint(c, PG([(cx, 0), (w - 2, h * 0.34), (w - 3, h - 8), (cx, h - 1), (3, h - 8), (2, h * 0.34)]), r)
    fill(c, PG([(cx, 4), (cx + 2, h * 0.4), (cx, h * 0.8), (cx - 2, h * 0.4)]), r[4])
    fill(c, {(int(cx) - 1, 6)}, WHITE)
    return finish(c)


ITEMS = {"shard": shard, "khopesh": khopesh, "staff_of_ra": staff, "horus_bow": bow, "scarab_charm": scarab, "ankh": ankh, "sun_disc": sun_disc,
         "cartouche": cartouche, "maat_scales": scales, "ra_relic": relic, "pharaoh_bag": bag, "tomb_potion": potion}
TILES = {"khemet_brick": brick, "khemet_golden": golden, "khemet_hieroglyph": hieroglyph, "khemet_lapis": lapis}
PROJ = {"khemet_orb": proj_orb, "khemet_ray": proj_ray}
