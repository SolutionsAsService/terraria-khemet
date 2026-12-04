"""sprites4: item redraws for things that read as the wrong object (gdada Polish run, 2026-12-03).

A treasure bag was a jar, a pair of Greek relics were Egyptian scarabs, a laurel wreath and a cloak were the same arc, a fang was a crystal, a bar was a flat slab.
Each is redrawn here as what it is. Same toolkit as sprites2 (lit primitives, one light from the upper left, `finish` for the polish pass).
"""
import math
from .art import ramp, lit_ellipse, lit_poly, lit_line, specular
from .psprite import Canvas, hexc
from .sprites2 import R, finish, W


def s_sack(pal, accent, w=30, h=32):
    """A tied cloth sack: a wide round belly, a flared ruffle above a rope, and a star on the front, as in Terraria's own treasure bags."""
    c = Canvas(w, h)
    r, g = R(pal), R(accent)
    lit_ellipse(c, 15, 21, 13.2, 10, r)                                                          # the belly
    lit_poly(c, [(8, 2), (22, 2), (26, 7), (21, 11), (9, 11), (4, 7)], [r[2], r[3], r[3], r[4], r[4]])   # the flared ruffle
    for x in (8, 12, 15, 18, 22):
        c.line(x, 3, x - 1 + (x > 15) * 2, 9, r[1])                                              # its gathers
    lit_poly(c, [(8, 11), (22, 11), (22, 14), (8, 14)], g, flat=True)                            # the rope
    lit_poly(c, [(13, 14), (17, 14), (18, 18), (12, 18)], g, flat=True)                          # the knot tails
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rad = 4.6 if k % 2 == 0 else 2.0
        pts.append((15 + rad * math.cos(ang), 23 + rad * math.sin(ang)))
    lit_poly(c, pts, g)
    c.line(5, 19, 6, 28, r[1]); c.line(25, 19, 24, 28, r[1])
    specular(c, 6, 18)
    return finish(c)


def a_chains(pal, accent, w=30, h=30):
    """Chains of Hades: a shackle (an open iron ring) with a few heavy links trailing from it."""
    c = Canvas(w, h)
    r, g = R(pal), R(accent)
    for (x, y, vert) in ((20, 22, False), (24, 15, True), (17, 25, True)):                      # trailing links
        if vert:
            lit_ellipse(c, x, y, 2.6, 4.2, r); lit_ellipse(c, x, y, 1.0, 2.4, [(0, 0, 0, 0)] * 5)
        else:
            lit_ellipse(c, x, y, 4.2, 2.6, r); lit_ellipse(c, x, y, 2.4, 1.0, [(0, 0, 0, 0)] * 5)
    lit_ellipse(c, 11, 12, 8.5, 8.5, r)                                                          # the shackle ring
    lit_ellipse(c, 11, 12, 5.0, 5.0, [(0, 0, 0, 0)] * 5)
    lit_poly(c, [(7, 20), (15, 20), (14, 25), (8, 25)], r)                                       # the hinge block
    c.rect(10, 21, 12, 22, g[3])                                                                 # a red rivet
    lit_poly(c, [(15, 3), (19, 3), (19, 8), (15, 8)], g)                                         # a hot clasp
    specular(c, 6, 8)
    return finish(c)


def a_serpent_heart(pal, accent, w=30, h=30):
    """The Hydra's heart: a red heart with a green serpent coiled round it."""
    c = Canvas(w, h)
    heart, snake, gold = R("blood"), R(pal), R(accent)
    lit_ellipse(c, 10.5, 11, 6.2, 6.0, heart); lit_ellipse(c, 19.5, 11, 6.2, 6.0, heart)
    lit_poly(c, [(4.5, 13), (25.5, 13), (15, 26)], heart)
    pts = [(5, 21), (11, 17), (19, 21), (24, 13), (18, 8)]                                       # the coil
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        lit_line(c, (x0, y0), (x1, y1), 2.6, 2.2, snake)
    lit_ellipse(c, 18, 7, 3.4, 2.6, snake)                                                       # the head
    c.set(19, 6, hexc("#ffe060")); c.set(21, 7, hexc("#d02020"))                                 # an eye and the tongue
    lit_poly(c, [(8, 5), (11, 3), (10, 7)], gold, flat=True)                                     # a gold crown spark
    specular(c, 8, 8)
    return finish(c)


def mat_fang(pal, w=22, h=28):
    """A hound's fang: a curved white tooth, red at the root where it was torn out."""
    c = Canvas(w, h)
    bone = ramp("#e8e0cc")
    root = R(pal)
    lit_poly(c, [(5, 2), (17, 2), (18, 8), (14, 19), (11, 27), (8, 19), (4, 8)], bone)            # the tooth
    lit_poly(c, [(4, 2), (18, 2), (18, 6), (4, 6)], root)                                        # the bloody root
    c.line(8, 7, 11, 22, bone[1]); c.line(13, 8, 12, 20, bone[4])
    specular(c, 7, 9)
    return finish(c)


def mat_ingot(pal, w=30, h=20):
    """A cast bar: a trapezoid ingot with a rolled top and a stamp, lit from the upper left."""
    c = Canvas(w, h)
    r = R(pal)
    lit_poly(c, [(2, 16), (6, 8), (26, 8), (28, 16)], [r[1], r[1], r[2], r[2], r[3]], flat=True)    # the front
    lit_poly(c, [(6, 8), (9, 4), (24, 4), (26, 8)], [r[3], r[3], r[4], r[4], r[4]], flat=True)     # the lit top
    lit_poly(c, [(26, 8), (24, 4), (27, 6), (28, 16)], [r[0], r[0], r[1], r[1], r[1]], flat=True)   # the shaded end
    c.rect(11, 11, 19, 13, r[0])                                                                 # the maker's stamp
    c.line(10, 6, 22, 6, r[4]); specular(c, 11, 5)
    return finish(c)


def a_wreath(pal, w=34, h=30):
    """A full laurel wreath seen from the front: two sprays of leaves meeting at the top, a gold ribbon at the bottom."""
    c = Canvas(w, h)
    r = R(pal)
    for side in (-1, 1):
        for k in range(9):
            t = k / 8.0
            ang = math.pi * (0.62 + 1.05 * t)
            x = 17 + side * 11 * math.sin(ang * 0.9 + 0.2) * 1.0
            y = 14 + 11 * math.cos(ang)
            lit_ellipse(c, x, y, 3.6 - 0.8 * t, 2.1, r, bias=0.1 * side)
    lit_ellipse(c, 17, 25.5, 3.0, 2.0, R("gold")); lit_poly(c, [(14, 26), (10, 29), (15, 28)], R("gold")); lit_poly(c, [(20, 26), (24, 29), (19, 28)], R("gold"))
    return finish(c)


def a_cape(pal, w=34, h=30):
    """A cloak: broad shoulders, a clasp at the throat, a long hang with pointed hem and a lighter lining showing at the edges."""
    c = Canvas(w, h)
    r = R(pal)
    lit_poly(c, [(9, 3), (25, 3), (32, 9), (31, 26), (24, 23), (17, 28), (10, 23), (3, 26), (2, 9)], r)     # the cape
    lit_poly(c, [(2, 9), (6, 11), (5, 24), (3, 26)], [r[3], r[3], r[4], r[4], r[4]], flat=True)            # the lining, left
    lit_poly(c, [(32, 9), (28, 11), (29, 24), (31, 26)], [r[1], r[1], r[2], r[2], r[2]], flat=True)        # and right
    for x in (11, 15, 19, 23):
        c.line(x, 9, x + (x > 17) * 1, 24, r[1])
    lit_poly(c, [(9, 3), (25, 3), (23, 8), (11, 8)], [r[2], r[3], r[3], r[4], r[4]])                      # the collar
    lit_ellipse(c, 17, 7, 2.4, 2.4, R("gold")); specular(c, 16, 6)
    lit_poly(c, [(3, 25), (10, 22), (17, 27), (24, 22), (31, 25), (31, 27), (3, 27)], R("gold"), flat=True)   # the trim along the hem
    return finish(c)


def proj_wave(pal, w=22, h=18):
    """A breaking wave: a curled crest with foam."""
    c = Canvas(w, h)
    r = R(pal)
    lit_poly(c, [(1, 16), (3, 8), (8, 3), (15, 2), (20, 6), (17, 8), (12, 7), (9, 10), (11, 16)], r)
    lit_poly(c, [(8, 4), (15, 3), (18, 6), (13, 6)], [r[3], r[3], r[4], W, W], flat=True)
    for x, y in ((18, 5), (20, 7), (16, 3)):
        c.set(x, y, W)
    return finish(c, 0.45)


TABLE = {"sack": lambda p, a: s_sack(p, a), "chains": lambda p, a: a_chains(p, a), "serpent_heart": lambda p, a: a_serpent_heart(p, a), "fang": lambda p, a: mat_fang(p),
         "ingot": lambda p, a: mat_ingot(p), "wreath": lambda p, a: a_wreath(p), "cape": lambda p, a: a_cape(p)}
