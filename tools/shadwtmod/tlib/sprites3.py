"""sprites3: the boss redraw (gdada Polish run, 2026-12-03, owner grade C+).

What the C+ sprites got wrong, read off the grade sheet: torsos were rectangles and trapezoids, arms were sausages with no hand, heads were small against the body,
cloth was one flat polygon with vertical lines, and nothing had a back-light or a lit underside. Here: shaped torsos (shoulder, ribs, waist), jointed arms that end in a
hand, heads with brow, nose and mouth, cloth built from overlapping folds, a cool rim on the shadow side so a figure separates from the dark, and set dressing (bracers,
belts, trim) that says who the figure is. Everything is still code: lit primitives from tlib/art.py, one light from the upper left.
"""
import math
from . import art
from .art import ramp, lit_ellipse, lit_poly, lit_line, specular
from .psprite import Canvas, CLEAR, hexc
from .sprites2 import R, finish, W, _glow

SH = (255, 255, 255, 255)


def _dot(c, x, y, col):
    c.set(int(round(x)), int(round(y)), col)


def arm(c, sh, el, ha, r, sk, hand_r=None, fist=True, cuff=None):
    """A jointed arm: upper arm, elbow, forearm, then a hand (a fist with a thumb line) so the limb stops somewhere."""
    lit_line(c, sh, el, r, r * 0.86, sk)
    lit_ellipse(c, el[0], el[1], r * 0.9, r * 0.9, sk)
    lit_line(c, el, ha, r * 0.86, r * 0.7, sk)
    if cuff:
        mx, my = el[0] + (ha[0] - el[0]) * 0.62, el[1] + (ha[1] - el[1]) * 0.62
        lit_line(c, (mx, my), (mx + (ha[0] - el[0]) * 0.22, my + (ha[1] - el[1]) * 0.22), r * 0.95, r * 0.9, cuff)
    hr = hand_r or r * 0.85
    lit_ellipse(c, ha[0], ha[1], hr, hr * 0.95, sk)
    if fist:
        c.line(int(ha[0] - hr * 0.5), int(ha[1] + 1), int(ha[0] + hr * 0.5), int(ha[1] + 1), sk[1])
        _dot(c, ha[0] - hr * 0.4, ha[1] - hr * 0.4, sk[4])


def rimlit(c, tint=(120, 170, 255), strength=0.55):
    """A cool back-light on the lower right edge of every shape, so a dark figure separates from a dark background (the C+ sprites had none)."""
    snap = {}
    for y in range(c.h):
        for x in range(c.w):
            p = c.get(x, y)
            if p and p[3]:
                snap[(x, y)] = p
    for (x, y), p in snap.items():
        if (x + 1, y) not in snap or (x, y + 1) not in snap:
            if (x + 1, y + 1) not in snap or (x + 1, y) not in snap:
                q = tuple(int(p[i] + (tint[i] - p[i]) * strength * 0.5) for i in range(3)) + (255,)
                c.set(x, y, q)


def _folds(c, xs, y0, y1, ma, sway=0.0):
    """Hanging cloth folds: each is a thin lit wedge that widens toward the hem, drawn over the base cloth."""
    for i, x in enumerate(xs):
        w0, w1 = 1.2, 3.6 + (i % 2)
        dx = sway * (1 if i % 2 else -1)
        lit_poly(c, [(x - w0, y0), (x + w0, y0), (x + w1 + dx, y1), (x - w1 + dx, y1)], ma if i % 2 else [ma[0], ma[1], ma[1], ma[2], ma[3]])


# ---------------------------------------------------------------- Zeus
def boss_zeus(frame, w=130, h=150):
    """Zeus: broad shoulders, a lapis mantle, a white chiton with folds and a meander hem, a big bearded head with a gold fillet, one arm thrown up with a bolt, a storm cloud base."""
    c = Canvas(w, h)
    ma, gd, sk, lp = R("marble"), R("gold"), R("skin"), R("lapis")
    cl = ramp("#4e5878")
    cx = w // 2
    b = [26, 24, 26, 28][frame % 4]
    # storm cloud: layered, lit puffs, lighter on top
    for k, (dx, dy, rr) in enumerate([(-46, 8, 15), (-26, 14, 18), (0, 16, 20), (26, 14, 18), (46, 8, 15), (-36, 0, 12), (36, 0, 12), (-12, 6, 13), (14, 6, 13)]):
        lit_ellipse(c, cx + dx, h - 22 + dy, rr, rr * 0.7, cl, bias=0.05)
    for k in range(4):
        _dot(c, cx - 30 + k * 20, h - 8, hexc("#c8e0ff")); _dot(c, cx - 28 + k * 20, h - 7, hexc("#c8e0ff"))
    # the chiton: a shaped garment, narrow at the waist, flaring to the hem
    lit_poly(c, [(cx - 28, 52 + b), (cx + 28, 52 + b), (cx + 22, 82 + b), (cx + 40, h - 26), (cx - 40, h - 26), (cx - 22, 82 + b)], ma)
    _folds(c, [cx - 30, cx - 18, cx - 6, cx + 8, cx + 20, cx + 32], 88 + b, h - 28, ma, sway=1.5)
    lit_poly(c, [(cx - 41, h - 33), (cx + 41, h - 33), (cx + 42, h - 26), (cx - 42, h - 26)], gd)   # the hem band
    for x in range(cx - 38, cx + 39, 6):
        c.rect(x, h - 31, x + 2, h - 29, gd[0]); c.rect(x + 2, h - 29, x + 4, h - 29, gd[0])         # a meander in the band
    lit_poly(c, [(cx - 24, 78 + b), (cx + 24, 78 + b), (cx + 24, 83 + b), (cx - 24, 83 + b)], gd)  # a gold belt
    _dot(c, cx, 80 + b, gd[4])
    # torso and shoulders
    lit_poly(c, [(cx - 38, 40 + b), (cx - 28, 36 + b), (cx + 28, 36 + b), (cx + 38, 40 + b), (cx + 30, 60 + b), (cx + 22, 82 + b), (cx - 22, 82 + b), (cx - 30, 60 + b)], ma)
    lit_poly(c, [(cx - 38, 40 + b), (cx - 28, 36 + b), (cx + 2, 40 + b), (cx + 6, 70 + b), (cx - 14, 82 + b), (cx - 26, 62 + b)], lp)   # the lapis mantle crossing the chest
    lit_poly(c, [(cx + 2, 40 + b), (cx + 30, 38 + b), (cx + 34, 52 + b), (cx + 14, 50 + b)], lp)
    for i in range(3):
        c.line(cx - 22 + i, 48 + b + i * 6, cx - 4 + i, 54 + b + i * 6, lp[1])
    # left arm hangs, hand holding a small orb of light
    arm(c, (cx - 36, 44 + b), (cx - 52, 68 + b), (cx - 46, 88 + b), 6.2, sk, cuff=gd)
    _glow(c, cx - 46, 94 + b, 5, R("sun")[2])
    lit_ellipse(c, cx - 46, 94 + b, 3.4, 3.4, [R("sun")[3], R("sun")[4], W, W, W])
    # right arm raised with the bolt
    hand = (cx + 56, 12 + b - (frame % 2) * 3)
    arm(c, (cx + 36, 44 + b), (cx + 56, 34 + b), hand, 6.2, sk, cuff=gd)
    pts = [(hand[0], hand[1] - 2), (hand[0] - 9, hand[1] - 14), (hand[0] + 3, hand[1] - 18), (hand[0] - 8, hand[1] - 32), (hand[0] + 10, hand[1] - 34), (hand[0] + 1, hand[1] - 40)]
    for j in range(len(pts) - 1):
        lit_line(c, pts[j], pts[j + 1], 3.2, 2.2, [R("sun")[2], R("sun")[3], R("sun")[4], W, W])
    for x, y in pts:
        _glow(c, int(x), int(y), 3, R("sun")[1])
    # the head: larger than a literal reading, a god's head, with brow, nose and a full beard
    hy = 26 + b
    lit_ellipse(c, cx, hy + 4, 12.5, 14, sk)
    lit_poly(c, [(cx - 13, hy + 6), (cx + 13, hy + 6), (cx + 11, hy + 22), (cx + 5, hy + 34), (cx, hy + 38), (cx - 5, hy + 34), (cx - 11, hy + 22)], ma)   # the beard
    lit_poly(c, [(cx - 6, hy + 14), (cx + 6, hy + 14), (cx + 4, hy + 16), (cx - 4, hy + 16)], [ma[1], ma[1], ma[2], ma[3], ma[4]])          # moustache
    for sx in (-1, 1):                                                                                          # swept hair in locks, falling past the ears
        lit_poly(c, [(cx + sx * 4, hy - 12), (cx + sx * 14, hy - 8), (cx + sx * 17, hy + 8), (cx + sx * 14, hy + 20), (cx + sx * 12, hy + 6), (cx + sx * 8, hy - 3)], ma)
    lit_ellipse(c, cx, hy - 8, 12, 6, ma)
    lit_poly(c, [(cx - 13, hy - 7), (cx + 13, hy - 7), (cx + 13, hy - 3), (cx - 13, hy - 3)], gd)              # the gold fillet
    _dot(c, cx, hy - 5, R("lapis")[3])
    lit_poly(c, [(cx - 8, hy - 1), (cx - 2, hy - 1), (cx - 2, hy + 1), (cx - 8, hy + 2)], ramp("#5a5a6a"))      # brows
    lit_poly(c, [(cx + 2, hy - 1), (cx + 8, hy - 1), (cx + 8, hy + 2), (cx + 2, hy + 1)], ramp("#5a5a6a"))
    for sx in (-1, 1):
        lit_ellipse(c, cx + sx * 5, hy + 3, 2.2, 1.6, ramp("#101820")); _dot(c, cx + sx * 5, hy + 3, hexc("#90e0ff"))
    lit_poly(c, [(cx - 1, hy + 4), (cx + 1, hy + 4), (cx + 2, hy + 10), (cx - 2, hy + 10)], sk)               # the nose
    finish(c, 0.34)
    rimlit(c)
    return c


# ---------------------------------------------------------------- Minotaur
def boss_minotaur(frame, w=90, h=110):
    """The Minotaur: hunched, head low between huge shoulders, a bull's skull with a nose ring and curved horns, bracered arms, one fist on a double axe, hooved legs."""
    c = Canvas(w, h)
    fur, sk, br, bo = R("wood"), R("skin"), R("bronze"), R("bone")
    dk = ramp("#4a3220")
    cx = w // 2
    b = [8, 6, 8, 10][frame % 4]
    sw = [0, 5, 0, -5][frame % 4]
    # legs with a knee bend and a cloven hoof
    for sx in (-1, 1):
        col = fur if sx > 0 else dk
        hip = (cx + sx * 11, 70 + b)
        knee = (cx + sx * 15 + sw * sx * 0.4, 86)
        foot = (cx + sx * 14 + sw * sx, h - 8)
        lit_line(c, hip, knee, 10, 7, col)
        lit_ellipse(c, knee[0], knee[1], 6.5, 6.5, col)
        lit_line(c, knee, foot, 6, 4.6, col)
        fx = foot[0]
        lit_poly(c, [(fx - 7, h - 12), (fx + 7, h - 12), (fx + 9, h - 2), (fx - 9, h - 2)], ramp("#2a1c14"))
        c.line(int(fx), h - 11, int(fx), h - 3, hexc("#120a06"))
    lit_poly(c, [(cx - 22, 62 + b), (cx + 22, 62 + b), (cx + 24, 80 + b), (cx - 24, 80 + b)], R("blood"))   # the loin guard
    lit_poly(c, [(cx - 22, 62 + b), (cx + 22, 62 + b), (cx + 22, 66 + b), (cx - 22, 66 + b)], br)            # a bronze belt
    for x in (-12, -4, 4, 12):
        c.rect(cx + x - 1, 69 + b, cx + x + 1, 78 + b, R("blood")[1])
    # torso: a V, shoulders far wider than the waist, a ribbed abdomen
    lit_poly(c, [(cx - 36, 28 + b), (cx - 20, 22 + b), (cx + 20, 22 + b), (cx + 36, 28 + b), (cx + 24, 50 + b), (cx + 18, 66 + b), (cx - 18, 66 + b), (cx - 24, 50 + b)], sk)
    lit_ellipse(c, cx - 11, 38 + b, 11, 9, sk, bias=0.08); lit_ellipse(c, cx + 11, 38 + b, 11, 9, sk, bias=-0.04)    # the pectorals
    c.line(cx, 28 + b, cx, 64 + b, sk[1])
    for i, y in enumerate((50, 55, 60)):
        c.line(cx - 9, y + b, cx - 1, y + b, sk[1]); c.line(cx + 1, y + b, cx + 9, y + b, sk[1])
    lit_poly(c, [(cx - 38, 20 + b), (cx - 10, 18 + b), (cx - 16, 32 + b), (cx - 36, 34 + b)], fur)           # a fur mantle over the left shoulder
    lit_poly(c, [(cx + 38, 20 + b), (cx + 10, 18 + b), (cx + 16, 32 + b), (cx + 36, 34 + b)], fur)
    for k in range(5):
        lit_poly(c, [(cx - 38 + k * 4, 33 + b), (cx - 35 + k * 4, 40 + b), (cx - 32 + k * 4, 33 + b)], fur)
        lit_poly(c, [(cx + 38 - k * 4, 33 + b), (cx + 35 - k * 4, 40 + b), (cx + 32 - k * 4, 33 + b)], fur)
    # the left arm hangs and clenches; the right raises the axe
    arm(c, (cx - 33, 30 + b), (cx - 42, 52 + b), (cx - 36, 70 + b), 8.5, sk, hand_r=7, cuff=br)
    ax = (cx + 41, 32 + b - (frame % 2) * 3)
    arm(c, (cx + 33, 30 + b), (cx + 46, 38 + b), ax, 8.5, sk, hand_r=7, cuff=br)
    lit_line(c, (ax[0], ax[1] + 22), (ax[0], ax[1] - 22), 1.8, 1.8, ramp("#6a4a2a"))                           # the haft
    lit_poly(c, [(ax[0] - 14, ax[1] - 26), (ax[0], ax[1] - 20), (ax[0] - 2, ax[1] - 8), (ax[0] - 16, ax[1] - 12)], br)   # blade left
    lit_poly(c, [(ax[0] + 14, ax[1] - 26), (ax[0], ax[1] - 20), (ax[0] + 2, ax[1] - 8), (ax[0] + 16, ax[1] - 12)], br)   # blade right
    _dot(c, ax[0] - 9, ax[1] - 19, br[4]); _dot(c, ax[0] + 9, ax[1] - 19, br[3])
    # the head: low and forward, a bull's skull with a heavy muzzle
    hy = 16 + b
    lit_ellipse(c, cx, hy + 4, 15, 13, fur)
    lit_poly(c, [(cx - 9, hy + 4), (cx + 9, hy + 4), (cx + 8, hy + 22), (cx - 8, hy + 22)], fur)            # the muzzle
    lit_ellipse(c, cx, hy + 20, 8.5, 5, ramp("#c89a8a"))                                                      # the pale snout
    for sx in (-1, 1):
        lit_ellipse(c, cx + sx * 3.6, hy + 20, 1.2, 1.2, ramp("#201008"))
    c.line(cx - 4, hy + 24, cx + 4, hy + 24, hexc("#201008"))
    lit_ellipse(c, cx, hy + 25, 3.6, 2.2, ramp("#e8c860")); lit_ellipse(c, cx, hy + 25, 1.8, 1.0, ramp("#201008"))   # a nose ring
    for sx in (-1, 1):
        lit_poly(c, [(cx + sx * 12, hy - 2), (cx + sx * 21, hy - 5), (cx + sx * 17, hy + 4)], fur)             # the ears
        lit_poly(c, [(cx + sx * 8, hy - 6), (cx + sx * 20, hy - 8), (cx + sx * 34, hy - 12), (cx + sx * 40, hy - 24), (cx + sx * 36, hy - 12), (cx + sx * 24, hy - 1), (cx + sx * 10, hy + 1)], bo)
        for t in (0.25, 0.5, 0.75):                                                                           # growth rings on the horn
            x = cx + sx * (12 + 26 * t); y = hy - 4 - 14 * t
            c.line(int(x - 2), int(y + 2), int(x + 2), int(y - 1), bo[1])
        lit_ellipse(c, cx + sx * 6, hy + 5, 2.6, 2.0, ramp("#ff2a18")); _dot(c, cx + sx * 6, hy + 5, W)
        lit_poly(c, [(cx + sx * 3, hy - 3), (cx + sx * 10, hy + 1), (cx + sx * 9, hy + 3), (cx + sx * 3, hy)], dk)  # a heavy brow
    finish(c, 0.34)
    rimlit(c, (140, 150, 255), 0.5)
    return c


# ---------------------------------------------------------------- Medusa
def boss_medusa(frame, w=100, h=120):
    """Medusa: a coiled scaled tail with a pale belly, a woman's torso with a waist and a gold cuirass, a raised hand with a petrifying orb, snake hair that ends in small heads."""
    c = Canvas(w, h)
    gr, sk, gd = R("green"), ramp("#8aa860"), R("gold")
    cx = w // 2
    b = [9, 7, 9, 11][frame % 4]
    for i in range(0, 70):                                                                                     # the tail: a sine coil, thick at the waist, with a pale belly stripe
        t = i / 69
        x = cx + 22 * math.sin(t * 9 + frame * 0.6) * (0.4 + t * 0.6)
        y = 58 + b + t * (h - 62)
        rr = 12.5 - 9 * t
        lit_ellipse(c, x, y, rr, rr, gr)
        if i % 3 == 0:
            for sx in (-1, 0, 1):
                _dot(c, x + sx * rr * 0.45, y + 1, gr[1]); _dot(c, x + sx * rr * 0.45 + 1, y, gr[3])
        if i % 4 == 0:
            lit_poly(c, [(x - rr * 0.55, y + rr * 0.1), (x, y - 2), (x + rr * 0.55, y + rr * 0.1), (x, y + 3)], ramp("#e8e0a0"), flat=True)
    # torso with a waist: shoulders, ribs, narrow waist
    lit_poly(c, [(cx - 15, 32 + b), (cx + 15, 32 + b), (cx + 12, 46 + b), (cx + 8, 62 + b), (cx - 8, 62 + b), (cx - 12, 46 + b)], sk)
    lit_poly(c, [(cx - 15, 32 + b), (cx + 15, 32 + b), (cx + 13, 48 + b), (cx - 13, 48 + b)], gd)            # the gold cuirass
    lit_ellipse(c, cx - 6, 42 + b, 5.4, 5, gd, bias=0.1); lit_ellipse(c, cx + 6, 42 + b, 5.4, 5, gd, bias=-0.02)
    c.line(cx, 33 + b, cx, 49 + b, gd[1])
    lit_poly(c, [(cx - 9, 49 + b), (cx + 9, 49 + b), (cx + 8, 56 + b), (cx - 8, 56 + b)], R("blood"))       # a red sash at the waist
    arm(c, (cx - 14, 34 + b), (cx - 28, 46 + b), (cx - 26, 62 + b), 4.2, sk, hand_r=3.6, cuff=gd)
    hand = (cx + 25, 6 + b - (frame % 2) * 3)
    arm(c, (cx + 14, 34 + b), (cx + 28, 24 + b), hand, 4.2, sk, hand_r=3.6, cuff=gd)
    _glow(c, hand[0] + 1, hand[1] - 6, 7, ramp("#80ffa0")[1])
    lit_ellipse(c, hand[0] + 1, hand[1] - 6, 5.4, 5.4, ramp("#80ffa0")); _dot(c, hand[0], hand[1] - 7, W)
    for k in range(11):                                                                                        # snake hair, each ending in a small head with an eye and a tongue
        a = math.pi * (0.95 + 1.1 * k / 10.0) + math.sin(frame * 0.8 + k) * 0.12
        pts = [(cx + 8 * math.cos(a), 17 + b + 8 * math.sin(a))]
        for j in range(1, 6):
            aa = a + math.sin(frame * 0.9 + k + j * 0.9) * 0.55 * j / 5
            pts.append((pts[-1][0] + 5.0 * math.cos(aa), pts[-1][1] + 5.0 * math.sin(aa) * 0.9 + (1.6 if j > 3 else 0)))
        for j in range(5):
            lit_line(c, pts[j], pts[j + 1], 1.9 - j * 0.25, 1.6 - j * 0.25, gr)
        hx, hy = pts[-1]
        lit_ellipse(c, hx, hy, 2.0, 1.6, gr); _dot(c, hx, hy, hexc("#ffe040")); _dot(c, hx + 2, hy + 1, hexc("#ff3030"))
    # the face: oval, a straight brow, almond eyes, a small mouth, a pale ring around the glowing iris
    lit_ellipse(c, cx, 19 + b, 9.5, 10.5, sk)
    lit_poly(c, [(cx - 9, 15 + b), (cx + 9, 15 + b), (cx + 7, 13 + b), (cx - 7, 13 + b)], gr)
    for sx in (-1, 1):
        lit_poly(c, [(cx + sx * 7, 18 + b), (cx + sx * 2, 18 + b), (cx + sx * 2, 21 + b), (cx + sx * 6, 21 + b)], ramp("#f0f0c0"))
        _dot(c, cx + sx * 4, 19.5 + b, hexc("#ffd020")); _dot(c, cx + sx * 4, 20.5 + b, hexc("#201000"))
    c.line(cx - 3, 26 + b, cx + 3, 26 + b, hexc("#501818")); _dot(c, cx, 23 + b, sk[1])
    finish(c, 0.34)
    rimlit(c, (130, 255, 190), 0.45)
    return c


# ---------------------------------------------------------------- Cerberus
def _hound(c, x, y, sc, fur, snout, frame, open_=0, face=1):
    """A hound head in profile: brow ridge, pricked ear, a lighter muzzle, an open jaw with fangs and a tongue, a burning slit eye."""
    lit_ellipse(c, x, y, 9 * sc, 8 * sc, fur)
    lit_poly(c, [(x + face * 3 * sc, y - 5 * sc), (x + face * 18 * sc, y - 1 * sc), (x + face * 18 * sc, y + 3 * sc), (x + face * 3 * sc, y + 4 * sc)], snout)
    lit_poly(c, [(x + face * 3 * sc, y + 3 * sc + open_), (x + face * 16 * sc, y + 4 * sc + open_), (x + face * 14 * sc, y + 8 * sc + open_), (x + face * 2 * sc, y + 7 * sc + open_)], fur)
    lit_poly(c, [(x + face * 4 * sc, y + 3 * sc), (x + face * 15 * sc, y + 3.6 * sc), (x + face * 14 * sc, y + (4 + open_ * 0.5) * sc + open_), (x + face * 4 * sc, y + (5 + open_ * 0.4) * sc + open_)], ramp("#7a1020"))   # the open mouth
    if open_:
        lit_ellipse(c, x + face * 9 * sc, y + 5 * sc + open_, 3 * sc, 1.6 * sc, ramp("#e0506a"))
    for k in range(3):
        c.line(int(x + face * (7 + k * 3) * sc), int(y + 3 * sc), int(x + face * (7 + k * 3) * sc), int(y + 5.5 * sc), W)
    lit_poly(c, [(x - face * 6 * sc, y - 4 * sc), (x - face * 1 * sc, y - 16 * sc), (x + face * 3 * sc, y - 5 * sc)], fur)
    lit_poly(c, [(x - face * 4 * sc, y - 5 * sc), (x - face * 1 * sc, y - 12 * sc), (x + face * 1 * sc, y - 5 * sc)], ramp("#7a3a4a"))
    lit_poly(c, [(x + face * 0 * sc, y - 4 * sc), (x + face * 8 * sc, y - 3 * sc), (x + face * 7 * sc, y - 1 * sc), (x + face * 0 * sc, y - 2 * sc)], ramp("#2a1a22"))   # the brow
    lit_ellipse(c, x + face * 3.5 * sc, y - 1 * sc, 2.0 * sc, 1.5 * sc, ramp("#ff7020")); c.set(int(x + face * 3.5 * sc), int(y - 1 * sc), W)
    c.set(int(x + face * 18 * sc), int(y - 0.5 * sc), hexc("#101010"))


def boss_cerberus(frame, w=110, h=80):
    """Cerberus: a heavy-shouldered hound, ribs under the fur, four legs ending in paws with claws, a mane of curling fire, three heads, a spiked collar with a broken chain, a serpent tail."""
    c = Canvas(w, h)
    fur, dk = ramp("#6a4e5e"), ramp("#3c2c38")
    snout = ramp("#8a6a76")
    fl = R("flame")
    sw = [0, 5, 0, -5][frame % 4]
    b = [0, -1, 0, 1][frame % 4]
    for x0, sx in ((22, -1), (31, 1), (62, -1), (70, 1)):
        k = sw * (1 if sx > 0 else -1)
        col = fur if sx > 0 else dk
        hip = (x0, 48 + b); knee = (x0 + k * 0.5 + 2, 64); foot = (x0 + k, h - 6)
        lit_line(c, hip, knee, 7, 5, col); lit_ellipse(c, knee[0], knee[1], 4.4, 4.4, col); lit_line(c, knee, foot, 4.4, 3.4, col)
        lit_ellipse(c, foot[0] + 1, h - 4, 6, 3.2, col)                                                          # the paw
        for q in (-3, 0, 3):
            c.line(int(foot[0] + 1 + q), h - 2, int(foot[0] + 1 + q), h - 1, W)                                   # claws
    for k in range(6):                                                                                          # the tail: a serpent with a head
        t = k / 5
        lit_ellipse(c, 11 - 9 * math.sin(t * 2.4) + frame % 2, 42 - t * 26, 4.4 - t * 1.4, 4.4 - t * 1.4, R("green"))
    tx, ty = 11 - 9 * math.sin(2.4) + frame % 2, 14
    lit_ellipse(c, tx, ty, 3.8, 3.0, R("green")); c.set(int(tx + 1), int(ty - 1), hexc("#ffe040")); c.line(int(tx + 3), int(ty), int(tx + 6), int(ty - 1), hexc("#ff3030"))
    lit_ellipse(c, 46, 42 + b, 34, 17, fur)                                                                      # the barrel body
    for rx in (30, 38, 46, 54):
        c.line(rx, 38 + b, rx - 2, 50 + b, dk[1])                                                               # ribs under the fur
    lit_ellipse(c, 70, 40 + b, 17, 19, fur)                                                                      # the heavy shoulder
    lit_ellipse(c, 71, 52 + b, 10, 8, snout)                                                                     # the chest, paler
    for k in range(8):                                                                                          # a mane of curling flame: tongues that lean and flicker
        fx = 30 + k * 6
        lean = (k % 3 - 1) * 3 + (frame % 2) * (1 if k % 2 else -1)
        top = 12 + b - (k % 3) * 3 - (frame % 2) * 2
        lit_poly(c, [(fx - 5, 32 + b), (fx + lean, top), (fx + 5, 32 + b)], fl, flat=True)
        lit_poly(c, [(fx - 2, 32 + b), (fx + lean * 0.8, top + 7), (fx + 2, 32 + b)], [R("sun")[2], R("sun")[3], R("sun")[4], W, W], flat=True)
    for hx, hy, sc, op in ((84, 10 + b, 1.15, 1), (98, 32 + b, 1.0, 2), (86, 56 + b, 0.9, 0)):
        lit_line(c, (76, 40 + b), (hx, hy), 7 * sc, 5.4 * sc, fur)
        lit_line(c, (76, 40 + b), (hx - 1, hy + 2), 2.4 * sc, 2 * sc, ramp("#7a5a66"))                           # the paler throat
        mx, my = (76 + hx) / 2, (40 + b + hy) / 2                                                                  # a collar with a spike and a broken chain link
        c.line(int(mx - 3 * sc), int(my - 2 * sc), int(mx + 4 * sc), int(my + 3 * sc), hexc("#d8b860")); c.line(int(mx - 3 * sc), int(my - 1 * sc), int(mx + 4 * sc), int(my + 4 * sc), hexc("#8a6a28"))   # a gold collar band
        c.set(int(mx + 5 * sc), int(my + 5 * sc), hexc("#9aa0b0")); c.set(int(mx + 6 * sc), int(my + 7 * sc), hexc("#9aa0b0"))                                                                   # a broken chain link
        _hound(c, hx, hy, sc, fur, snout, frame, op * (frame % 2) * 2)
    finish(c, 0.34)
    rimlit(c, (255, 140, 80), 0.5)
    return c


# ---------------------------------------------------------------- Hydra
def boss_hydra(frame, w=120, h=130):
    """Hydra: a coiled scaled body with a pale belly and a stump that burns, three necks built from overlapping scales with a pale underside, three horned heads with slit eyes and forked tongues."""
    c = Canvas(w, h)
    g, ol = R("green"), R("olive")
    belly = ramp("#e4dca0")
    cx = w // 2
    for k, (rx, ry, y) in enumerate(((48, 16, h - 14), (40, 14, h - 29), (30, 11, h - 41))):
        lit_ellipse(c, cx, y, rx, ry, g if k % 2 == 0 else ol)
        lit_poly(c, [(cx - rx * 0.62, y + ry * 0.35), (cx + rx * 0.62, y + ry * 0.35), (cx + rx * 0.5, y + ry * 0.8), (cx - rx * 0.5, y + ry * 0.8)], belly, flat=True)
        for q in range(-3, 4):
            _dot(c, cx + q * rx * 0.28, y - ry * 0.35, (g if k % 2 == 0 else ol)[1]); _dot(c, cx + q * rx * 0.28 + 1, y - ry * 0.5, (g if k % 2 == 0 else ol)[3])
    # the burnt stump: a fourth neck cut short and cauterised, glowing (what the lore says you must do to stop the heads regrowing)
    lit_poly(c, [(cx + 32, h - 44), (cx + 40, h - 44), (cx + 38, h - 58), (cx + 34, h - 58)], ol)
    lit_ellipse(c, cx + 36, h - 58, 3.4, 2, R("flame")); _dot(c, cx + 36, h - 59, hexc("#ffe080"))
    heads = []
    for k, bx in enumerate((cx - 20, cx, cx + 20)):
        pts = []
        for j in range(11):
            t = j / 10
            x = bx + (k - 1) * 22 * t + 9 * math.sin(t * 4 + k * 2.1 + frame * 0.9) * t
            y = h - 50 - t * (h - 78 + (12 if k == 1 else 0) - (k % 2) * 8)
            pts.append((x, y))
        for j in range(10):
            r = 8.2 - 3.4 * (j / 10)
            col = g if k != 1 else ol
            lit_line(c, pts[j], pts[j + 1], r, r - 0.4, col)
            if j % 2 == 0:
                lit_poly(c, [(pts[j][0] - r * 0.5, pts[j][1]), (pts[j][0] + r * 0.5, pts[j][1]), (pts[j][0] + r * 0.4, pts[j][1] + 2), (pts[j][0] - r * 0.4, pts[j][1] + 2)], belly, flat=True)   # belly scutes down the front
        heads.append(pts[-1])
    for k, (hx, hy) in enumerate(heads):
        face = -1 if k == 0 else 1
        col = ol if k == 1 else g
        lit_ellipse(c, hx, hy, 9, 7.4, col)
        lit_poly(c, [(hx + face * 3, hy - 3), (hx + face * 18, hy), (hx + face * 18, hy + 3), (hx + face * 3, hy + 4)], col)
        op = 3 + (frame % 2) * 2
        lit_poly(c, [(hx + face * 3, hy + 3 + op), (hx + face * 16, hy + 3 + op), (hx + face * 14, hy + 7 + op), (hx + face * 2, hy + 6 + op)], ramp("#601820"))
        lit_poly(c, [(hx + face * 3, hy + 2), (hx + face * 16, hy + 3), (hx + face * 14, hy + 3 + op), (hx + face * 3, hy + 3 + op)], ramp("#2a0a10"))   # the dark mouth
        for q in (5, 9, 13):
            c.line(int(hx + face * q), int(hy + 3), int(hx + face * q), int(hy + 5 + op), W)                    # fangs
        c.line(int(hx + face * 16), int(hy + 5 + op), int(hx + face * 21), int(hy + 4 + op), hexc("#d03040"))   # a forked tongue
        c.set(int(hx + face * 22), int(hy + 3 + op), hexc("#d03040")); c.set(int(hx + face * 22), int(hy + 5 + op), hexc("#d03040"))
        lit_ellipse(c, hx + face * 2, hy - 2, 2.2, 1.8, ramp("#ffe040")); c.line(int(hx + face * 2), int(hy - 3), int(hx + face * 2), int(hy - 1), hexc("#101010"))   # a slit pupil
        lit_poly(c, [(hx - face * 2, hy - 6), (hx - face * 5, hy - 13), (hx + face * 1, hy - 6)], belly)           # a horn over the eye
        for j in range(3):
            lit_poly(c, [(hx - face * 6, hy - 3 + j * 3), (hx - face * 13, hy - 6 + j * 4), (hx - face * 6, hy + j * 3 + 1)], R("blood"), flat=True)   # the frill
        if frame % 2 == 0:
            c.line(int(hx + face * 14), int(hy + 9), int(hx + face * 14), int(hy + 13), hexc("#80ff60"))
    finish(c, 0.34)
    rimlit(c, (130, 255, 170), 0.45)
    return c


def lit(fn, tint=(130, 170, 255), skin=None):
    """Wrap a small-sprite function so its result gets the cool back-light, optionally drawn with another skin colour (so Hoplite, Satyr and Cyclops stop sharing one)."""
    from .psprite import PALETTES

    def go(frame, *a, **k):
        old = PALETTES["skin"]["base"]
        if skin:
            PALETTES["skin"]["base"] = skin
        try:
            c = fn(frame, *a, **k)
        finally:
            PALETTES["skin"]["base"] = old
        rimlit(c, tint, 0.45)
        return c
    return go
