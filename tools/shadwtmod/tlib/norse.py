"""norse: sprites for the Asgard mod (Norse creatures and bosses), drawn with the same lit-primitive toolkit as sprites2.

Enemy sheets: warg (3 frames, walks), valkyrie (4 frames, flies). Critters (7 frames, bunny layout): squirrel (Ratatoskr), sleipnir.
Bosses (4 frames each, any size): nidhogg (a hovering wyrm), surtr (a walking fire giant), hel (a hovering half-dead queen).
"""
import math
from .art import ramp, lit_ellipse, lit_poly, lit_line
from .psprite import Canvas, hexc
from .sprites2 import R, W, finish, _critter, _legs


def enemy_warg(frame, w=52, h=34):
    """A great black wolf in profile facing right, legs scissoring, hackles up, eyes lit."""
    c = Canvas(w, h)
    fur, dk = ramp("#3a3a46"), ramp("#22222c")
    sw = [0, 4, -4][frame % 3]
    b = [0, -1, 0][frame % 3]
    for x0, sx in ((14, -1), (19, 1), (33, -1), (38, 1)):
        k = sw * (1 if sx > 0 else -1)
        lit_line(c, (x0, 20 + b), (x0 + k * 0.6, 28), 3.4, 2.6, fur if sx > 0 else dk)
        lit_line(c, (x0 + k * 0.6, 28), (x0 + k, h - 2), 2.6, 2.0, fur if sx > 0 else dk)
    lit_poly(c, [(9, 14 + b), (3, 5 + b), (12, 9 + b), (16, 17 + b)], dk)                                   # the tail, brush-like
    lit_ellipse(c, 24, 16 + b, 15, 7.5, fur)                                                                 # body
    lit_ellipse(c, 36, 14 + b, 8, 8, fur)                                                                    # shoulder
    for k in range(6):                                                                                       # hackles
        x = 18 + k * 4
        lit_poly(c, [(x - 2, 10 + b), (x + 1, 4 + b + (k % 2)), (x + 3, 10 + b)], dk, flat=True)
    lit_poly(c, [(40, 8 + b), (51, 12 + b), (51, 15 + b), (41, 17 + b)], fur)                                # snout
    lit_poly(c, [(41, 15 + b), (50, 16 + b), (48, 20 + b + (frame % 2) * 2), (41, 19 + b)], ramp("#601820"))   # open jaw
    for x in (44, 47):
        c.line(x, 15 + b, x, 17 + b, W)
    lit_poly(c, [(38, 7 + b), (40, -1 + b), (44, 7 + b)], dk)                                                # ear
    lit_ellipse(c, 42, 11 + b, 1.8, 1.4, ramp("#ff7030"))
    return finish(c)


def enemy_valkyrie(frame, w=44, h=46):
    """A winged shield-maiden in a winged helm, spear in hand, beating her wings."""
    c = Canvas(w, h)
    br, lin, gold = R("bone"), R("lapis"), R("gold")
    flap = [-7, -1, 6, 1][frame % 4]
    cx = w // 2
    for sx in (-1, 1):
        for i in range(5):                                                                                   # feathered wings
            tx, ty = cx + sx * (7 + i * 3.4), 14 - flap + i * 2.2
            lit_poly(c, [(cx + sx * 3, 20), (tx, ty), (tx - sx * 2.4, ty + 8), (cx + sx * 4, 24)], br if i % 2 else R("linen"))
    lit_line(c, (cx + 10, 2), (cx + 10, h - 4), 1.8, 1.8, ramp("#6a4a2a"))                                   # spear
    lit_poly(c, [(cx + 7, 8), (cx + 10, -1), (cx + 13, 8)], ramp("#d8e0f0"))
    lit_poly(c, [(cx - 7, 22), (cx + 7, 22), (cx + 9, 40), (cx - 9, 40)], lin)                               # blue dress
    lit_poly(c, [(cx - 7, 20), (cx + 7, 20), (cx + 6, 30), (cx - 6, 30)], gold)                              # gilded breastplate
    lit_line(c, (cx - 6, 22), (cx - 11, 31), 2.2, 2, R("skin"))
    lit_line(c, (cx + 6, 22), (cx + 10, 18), 2.2, 2, R("skin"))
    lit_ellipse(c, cx - 12, 30, 5, 6.5, gold)                                                                # small round shield
    lit_ellipse(c, cx, 14, 5.4, 5.8, R("skin"))
    lit_poly(c, [(cx - 6, 11), (cx, 6), (cx + 6, 11), (cx + 5, 13), (cx - 5, 13)], br)                       # helm
    for sx in (-1, 1):
        lit_poly(c, [(cx + sx * 5, 10), (cx + sx * 12, 4 + (frame % 2)), (cx + sx * 8, 11)], R("linen"))     # helm wings
    lit_poly(c, [(cx - 6, 14), (cx - 9, 26), (cx - 4, 22)], R("sun"))                                        # braid
    c.set(cx - 2, 15, hexc("#201008")); c.set(cx + 2, 15, hexc("#201008"))
    return finish(c)


def critter_squirrel(frame, w=26, h=20):
    """Ratatoskr: a russet squirrel with an enormous tail, up the world tree."""
    def tail(c, x, y, body, ph):
        for k in range(6):
            t = k / 5
            lit_ellipse(c, x - 1 - 3 * math.sin(t * 2.2) + (ph % 2) * 0.5, y - 1 - t * 8, 3.2 - t * 0.8, 3.0, body)
    def ear(c, hx, hy, ry, body):
        lit_poly(c, [(hx - 2, hy - ry * 0.7), (hx, hy - ry * 1.9), (hx + 2, hy - ry * 0.6)], body)
    return _critter(ramp("#b0582a"), w, h, frame, 4, tail=tail, ear=ear, belly=ramp("#f0dcc0"))


def critter_sleipnir(frame, w=48, h=38):
    """Sleipnir: Odin's grey horse. Four extra legs are drawn behind the body, in the tail hook, so it stays eight-legged."""
    body = ramp("#9aa0ac")
    def tail(c, x, y, body_, ph):
        for lx in (14, 17, 24, 28):                                                                          # the second set of legs
            lit_line(c, (lx, y + 3), (lx + ((ph + lx) % 3) - 1, h - 2), 1.6, 1.3, ramp("#6a707c"))
        lit_poly(c, [(x + 1, y - 2), (x - 5, y + 3), (x - 3, y + 11), (x + 2, y + 4)], ramp("#d8dce8"))      # a long pale tail
    def ear(c, hx, hy, ry, body_):
        lit_poly(c, [(hx - 2, hy - ry * 0.7), (hx - 1, hy - ry * 1.8), (hx + 1, hy - ry * 0.6)], body)
        lit_poly(c, [(hx - 6, hy - ry * 0.5), (hx - 12, hy + ry * 0.6), (hx - 7, hy + ry * 1.6), (hx - 2, hy + ry * 0.6)], ramp("#d8dce8"))   # the mane
    return _critter(body, w, h, frame, 12, head_up=6, tail=tail, ear=ear, belly=ramp("#c8ccd8"))


def boss_nidhogg(frame, w=140, h=96):
    """Nidhögg: a dark wyrm hanging in the air, body coiled in S-curves, bat-wings, a fanged head with burning eyes."""
    c = Canvas(w, h)
    sc, bl = ramp("#2a4a3a"), ramp("#18262a")
    flap = [-10, -2, 8, 2][frame % 4]
    for sx, base in ((-1, 60), (1, 68)):                                                                      # two membrane wings
        pts = [(base, 56)]
        for i in range(4):
            pts.append((base + sx * (14 + i * 14), 14 - flap + (i % 2) * 6))
        pts.append((base + sx * 10, 62))
        lit_poly(c, pts, ramp("#3a2a44") if sx < 0 else ramp("#4a3a56"))
    prev = None
    for k in range(18):                                                                                       # the body: a sine of rings, tapering to a tail
        t = k / 17
        x = 22 + t * 62
        y = 62 + 14 * math.sin(t * 6.0 + frame * 0.6)
        r = 9.5 - t * 6
        lit_ellipse(c, x, y, r, r, sc if k % 2 == 0 else bl)
        prev = (x, y)
    lit_poly(c, [(24, 60), (4, 50), (10, 66)], bl)                                                            # tail barb
    hx, hy = 100, 40
    lit_line(c, (86, 60), (hx - 6, hy + 4), 9, 8, sc)                                                         # neck
    lit_ellipse(c, hx, hy, 14, 10, sc)                                                                        # skull
    lit_poly(c, [(hx + 4, hy - 6), (hx + 32, hy - 2), (hx + 32, hy + 3), (hx + 4, hy + 6)], sc)               # upper jaw
    op = 4 + (frame % 2) * 4
    lit_poly(c, [(hx + 2, hy + 4 + op), (hx + 28, hy + 4 + op), (hx + 24, hy + 9 + op), (hx, hy + 8 + op)], bl)   # lower jaw
    for k in range(5):
        c.line(hx + 10 + k * 5, hy + 3, hx + 10 + k * 5, hy + 6 + op // 2, W)                                 # fangs
    for sx in (-1, 1):
        lit_poly(c, [(hx - 6, hy - 8), (hx - 14, hy - 22 + sx * 3), (hx - 1, hy - 9)], ramp("#d8d0b0"))       # horns
    lit_ellipse(c, hx + 7, hy - 3, 3, 2.4, ramp("#ff4020")); c.set(hx + 8, hy - 3, hexc("#fff0a0"))
    for k in range(4):                                                                                        # a tuft of roots caught in the coils
        c.line(30 + k * 12, 78 + (k % 2) * 3, 30 + k * 12 - 3, 92, hexc("#6a4a2a"))
    return finish(c)


def boss_surtr(frame, w=84, h=116):
    """Surtr: a basalt giant wreathed in fire, a flaming sword two-handed, hair and shoulders alight."""
    c = Canvas(w, h)
    bas, fl = ramp("#2e2a30"), R("flame")
    sw = [0, 5, 0, -5][frame % 4]
    b = [0, -1, 0, 1][frame % 4]
    cx = 42
    _legs(c, cx, 70 + b, h - 4, sw, bas, ramp("#1c181e"), 11, 8)
    lit_poly(c, [(cx - 24, 64 + b), (cx + 24, 64 + b), (cx + 18, 80 + b), (cx - 18, 80 + b)], ramp("#4a1810"))     # a charred kilt
    lit_poly(c, [(cx - 25, 26 + b), (cx + 25, 26 + b), (cx + 19, 68 + b), (cx - 19, 68 + b)], bas)             # barrel chest
    for y in (38, 48, 58):                                                                                      # cracks of fire across the chest
        c.line(cx - 12 + (y % 5), y + b, cx + 10, y + 3 + b, hexc("#ff8a30"))
    lit_line(c, (cx - 24, 30 + b), (cx - 30, 56 + b), 8, 6.5, bas)
    lit_line(c, (cx + 24, 30 + b), (cx + 18, 52 + b), 8, 6.5, bas)
    lit_line(c, (cx + 18, 52 + b), (cx + 30, 18 + b), 3, 3, ramp("#7a7a8a"))                                   # the sword shaft up...
    lit_poly(c, [(cx + 26, 20 + b), (cx + 34, 20 + b), (cx + 32, -2), (cx + 28, -2)], fl)                       # ...a blade of flame
    for k in range(5):
        lit_poly(c, [(cx + 25 + k * 2, 18 - k * 4), (cx + 29 + (k % 2) * 5 - 4 + (frame % 2) * 2, 4 - k * 2 + b), (cx + 33, 16 - k * 3)], fl, flat=True)
    lit_ellipse(c, cx, 18 + b, 12, 12, bas)                                                                     # the head
    for k in range(9):                                                                                          # a mane of flame
        a = math.radians(200 + k * 15)
        lit_poly(c, [(cx + 8 * math.cos(a), 18 + b + 8 * math.sin(a)), (cx + 18 * math.cos(a) + (frame % 2) * 2, 14 + b + 18 * math.sin(a)), (cx + 8 * math.cos(a + 0.4), 18 + b + 8 * math.sin(a + 0.4))], fl, flat=True)
    lit_poly(c, [(cx - 8, 15 + b), (cx - 2, 18 + b), (cx - 8, 19 + b)], ramp("#ffd040")); lit_poly(c, [(cx + 8, 15 + b), (cx + 2, 18 + b), (cx + 8, 19 + b)], ramp("#ffd040"))   # slit eyes
    lit_poly(c, [(cx - 6, 24 + b), (cx + 6, 24 + b), (cx + 4, 28 + b), (cx - 4, 28 + b)], ramp("#601008"))     # a maw of embers
    return finish(c)


def boss_hel(frame, w=84, h=112):
    """Hel: a hooded queen floating over her hall. Her left side is living and pale, her right black and decayed."""
    c = Canvas(w, h)
    pale, dead = ramp("#d8e0f0"), ramp("#1c1c26")
    cx = 42
    sway = [0, 2, 0, -2][frame % 4]
    b = [0, -2, 0, 2][frame % 4]
    lit_poly(c, [(cx - 6, 36 + b), (cx - 30 + sway, 100), (cx - 18, 112), (cx, 104), (cx, 36 + b)], pale)         # robe, living half
    lit_poly(c, [(cx + 6, 36 + b), (cx + 30 + sway, 100), (cx + 18, 112), (cx, 104), (cx, 36 + b)], dead)         # robe, dead half
    for k in range(5):                                                                                              # trailing mist at the hem
        lit_poly(c, [(cx - 30 + k * 12, 100), (cx - 26 + k * 12 + sway, 114 - (k % 2) * 3), (cx - 22 + k * 12, 100)], ramp("#5a6a88"), flat=True)
    lit_line(c, (cx - 8, 40 + b), (cx - 28, 58 + b), 6, 5, pale)
    lit_line(c, (cx + 8, 40 + b), (cx + 28, 52 + b), 6, 5, dead)
    lit_ellipse(c, cx + 29, 50 + b, 5, 5, ramp("#66e8ff")); lit_ellipse(c, cx + 29, 50 + b, 8, 8, ramp("#1a4a60"), light=(0.3, 0.3)) if frame % 2 else None   # a ghost-flame in the dead hand
    lit_poly(c, [(cx - 18, 22 + b), (cx - 14, 4 + b), (cx, -1 + b), (cx + 14, 4 + b), (cx + 18, 22 + b), (cx + 10, 40 + b), (cx - 10, 40 + b)], ramp("#2a2a3a"))   # the hood
    lit_poly(c, [(cx - 10, 12 + b), (cx, 8 + b), (cx, 32 + b), (cx - 8, 30 + b)], pale)                          # the living face
    lit_poly(c, [(cx, 8 + b), (cx + 10, 12 + b), (cx + 8, 30 + b), (cx, 32 + b)], dead)                           # the dead face
    lit_ellipse(c, cx - 4, 19 + b, 1.8, 1.4, ramp("#40a0ff")); lit_ellipse(c, cx + 4, 19 + b, 1.8, 1.4, ramp("#ff3030"))
    for k in range(6):                                                                                              # a crown of bone spikes
        lit_poly(c, [(cx - 12 + k * 5, 4 + b), (cx - 10 + k * 5, -6 + b + (k % 2) * 3), (cx - 8 + k * 5, 4 + b)], R("bone"), flat=True)
    return finish(c)
