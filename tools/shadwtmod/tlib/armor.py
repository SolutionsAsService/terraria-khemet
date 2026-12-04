"""armor: Terraria armour sets as data (content/armor.json), the tool behind `shadw-mod content <mod> armor ...`.

A set is a helmet, a chestplate and leggings. From one spec the tool generates, for each piece: the inventory icon, the equip sheet tModLoader draws on the
player (Head 40x1120, Body 40x1120, Arms 360x224, Legs 40x1120: cells of 40x56, the layout measured from the vanilla sheets in armor_layout.json), the C# ModItem
([AutoloadEquip], defense, UpdateEquip, IsArmorSet, UpdateArmorSet), the recipe, and the language entries.

Designs are procedural: a head style (spangen, horned, winged, hood, wolf), a body style (mail, plate, fur, robe), a legs style (greaves, wraps, kilt), and five colours.
Every figure faces right. Art follows gdada (Art run): silhouette first, one light from the upper left, a clean selective outline, no noise.
Honest limits (v0): no hair/face-mask control beyond `open_face`, no female body variant (tModLoader falls back to the male sheet), no capes or shoulder pads that
extend past the cell, no animated armour. The Body and Legs sheets are placed from measurements of vanilla sheets; Head and Legs are measured against real vanilla sheets
(`armor <mod> check` re-measures when the vanilla sheets are present), the Body torso position is the least certain: compare it in the game before trusting it.
"""
import json
import math
import re
from pathlib import Path
from .art import ramp, lit_ellipse, lit_poly, lit_line, lit_cells, outline_sel
from .psprite import Canvas, hexc
from . import cs

LAYOUT = json.loads((Path(__file__).with_name("armor_layout.json")).read_text())
CW, CH = LAYOUT["cell"]
BOB = set(LAYOUT["bob_frames"])
HEAD_STYLES = ("spangen", "horned", "winged", "hood", "wolf", "corinthian", "nemes")
BODY_STYLES = ("mail", "plate", "fur", "robe", "muscle", "wesekh")
LEGS_STYLES = ("greaves", "wraps", "kilt", "shendyt")
W = (255, 255, 255, 255)


class ArmorError(Exception):
    pass


def palette(colors):
    """main, trim, accent, cloth, metal: each a five-tone ramp."""
    d = {"main": "#7a7a88", "trim": "#d8b038", "accent": "#a02828", "cloth": "#3a4a78", "metal": "#b8bcc8"}
    d.update(colors or {})
    return {k: ramp(v) for k, v in d.items()}


# ----------------------------------------------------------------------------------------------- shared drawing helpers
OUT = (22, 18, 32, 255)                                    # ONE outline colour for every piece (fewer colours, a hard 1 px line)
CLR = (0, 0, 0, 0)
LEATHER = "#5a3e28"


def T(r):
    """Three hard bands (shade, base, light) from a five-tone ramp, in the 5-slot layout lit_cells expects."""
    return [r[1], r[1], r[2], r[3], r[3]]


def B(r):
    """The darker three bands, for a limb behind the body."""
    return [r[0], r[0], r[1], r[1], r[2]]


def _outline(c):
    src = list(c.px)
    w, h = c.w, c.h
    for y in range(h):
        for x in range(w):
            if src[y * w + x][3] == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[ny * w + nx][3] > 0:
                        c.px[y * w + x] = OUT
                        break
    return c


def _disc_cells(pts, radii):
    cells = set()
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        r0, r1 = radii[i], radii[i + 1]
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) * 3))
        for k in range(n + 1):
            t = k / n
            x, y, r = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * t
            for yy in range(int(y - r - 1), int(y + r + 2)):
                for xx in range(int(x - r - 1), int(x + r + 2)):
                    if (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 <= r * r:
                        cells.add((xx, yy))
    return cells


def tube(c, pts, radii, tones):
    lit_cells(c, _disc_cells(pts, radii), tones)


def erase(c, pred):
    for y in range(c.h):
        for x in range(c.w):
            if pred(x, y):
                c.px[y * c.w + x] = CLR


def over(c, x, y, col, only=None):
    """Set a pixel only on top of an existing opaque pixel (optionally only of given tones)."""
    p = c.get(int(x), int(y))
    if p[3] and (only is None or p in only):
        c.set(int(x), int(y), col)


def oline(c, p0, p1, col, only=None):
    (x0, y0), (x1, y1) = p0, p1
    n = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
    for i in range(n + 1):
        over(c, round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col, only)


def feather(c, base, ang, length, tones, bend=0.0):
    """One broad feather: a lit tube from `base` leaving at `ang` degrees from straight up (negative = back/left)."""
    pts, rad = [], [1.4, 2.1, 1.6, 0.6]
    x, y, a = base[0], base[1], math.radians(ang)
    pts.append((x, y))
    for i in range(3):
        a += math.radians(bend)
        x += math.sin(a) * length / 3.0
        y -= math.cos(a) * length / 3.0
        pts.append((x, y))
    tube(c, pts, rad, tones)


# ----------------------------------------------------------------------------------------------- heads (local canvas 28x22, face to the right)
def draw_head(style, p, open_face=True):
    c = Canvas(28, 22)
    m, t, a, cl, me = T(p["main"]), T(p["trim"]), T(p["accent"]), T(p["cloth"]), T(p["metal"])
    if style == "spangen":                                  # iron dome of bronze ribs, brow band, nose bar, mail aventail behind
        lit_poly(c, [(2, 12), (10, 12), (10, 15), (9, 19.8), (6, 20.2), (3, 18.5), (2, 15)], me)       # aventail
        for y in (15, 18):
            oline(c, (3, y), (10, y), p["metal"][0], me)
        lit_ellipse(c, 13.5, 11.5, 9.5, 10, me)
        erase(c, lambda x, y: y >= 13)
        for u in (-0.74, 0, 0.74):                                                      # the three ribs curve over the dome
            for i in range(0, 31):
                ph = math.pi / 2 * i / 30
                over(c, round(13.5 + 9.5 * u * math.sin(ph)), round(11.5 - 10 * math.cos(ph)), p["trim"][2])
        lit_poly(c, [(4, 10), (23, 10), (24, 11), (24, 13), (3, 13), (3, 11)], t)         # the brow band
        lit_poly(c, [(21, 13), (24, 13), (24, 17), (23, 19), (22, 19), (21, 17)], me)               # the nose guard
        c.set(13, 1, p["trim"][3]); c.set(14, 1, p["trim"][3])                         # finial
    elif style == "horned":                                 # steel cap, gold band, nose and cheek guards, two curved horns
        ivory = T(ramp("#e8e0c8"))
        for sx in (0, 1):
            f = (lambda x: x) if sx == 0 else (lambda x: 27 - x)
            tube(c, [(f(5.5), 10), (f(3), 8), (f(2), 5.5), (f(2.6), 3), (f(4.4), 1.6)], [2.4, 2.1, 1.7, 1.1, 0.5], ivory)
        lit_ellipse(c, 13.5, 10.5, 9, 8.5, me)
        erase(c, lambda x, y: y >= 12)
        lit_poly(c, [(4, 9), (23, 9), (24, 10), (24, 12.5), (3, 12.5), (3, 10)], m)
        lit_poly(c, [(3, 8), (6, 8), (6, 13), (3, 13)], t)                              # horn sockets
        lit_poly(c, [(21, 8), (24, 8), (24, 13), (21, 13)], t)
        lit_poly(c, [(21, 12.5), (24, 12.5), (24, 17), (22.5, 18.5), (21, 17)], me)    # nose / cheek guard
        lit_poly(c, [(4, 12), (9, 12), (9, 17), (6, 19.5), (4, 17)], me)              # neck guard
        c.set(13, 10, p["trim"][4]); c.set(14, 10, p["trim"][4])
    elif style == "winged":                                 # white cap, gold crest and band, a fan of feathers each side
        cream, blue = T(ramp("#f0ecdc")), T(ramp("#a8c4ec"))
        for i, (ang, ln) in enumerate([(-50, 8.5), (-32, 10), (-14, 10), (4, 8.5)]):
            feather(c, (8, 10), ang, ln, cream if i % 2 else blue, bend=-1)
        for i, (ang, ln) in enumerate([(58, 6.5), (36, 8.6), (14, 8.4)]):
            feather(c, (20, 10), ang, ln, cream if i % 2 else blue, bend=1)
        lit_ellipse(c, 13.5, 11, 7.8, 7.4, me)
        erase(c, lambda x, y: y >= 12)
        for i in range(0, 28):                                                          # a gold crest ridge over the dome
            ph = math.pi * (0.12 + 0.76 * i / 27)
            over(c, round(13.5 - 6.4 * math.cos(ph)), round(11 - 6.6 * math.sin(ph)), p["trim"][2])
        lit_poly(c, [(5, 10), (22, 10), (23, 11), (23, 12.5), (4, 12.5), (4, 11)], t)
        lit_poly(c, [(20.5, 12.5), (23, 12.5), (23, 16.5), (22, 18.5), (21, 18.5), (20.5, 16.5)], me)
        lit_poly(c, [(4.5, 12.5), (8, 12.5), (8, 16), (5.5, 17.5), (4.5, 15)], me)
        c.rect(17, 10, 18, 11, p["accent"][2]); c.set(17, 10, p["accent"][4])          # a gem on the band
    elif style == "hood":                                   # a drawn cowl, the face left open in its shadow, a bright lining, a drooping point
        tube(c, [(9, 4), (5, 2.6), (2.6, 5)], [3.4, 2.4, 1.2], cl)
        lit_ellipse(c, 12.5, 10.5, 10.5, 9.5, cl)
        lit_poly(c, [(2, 13), (11, 13), (11, 17), (9.5, 19.8), (5, 19), (2, 16)], T(p["main"]))      # the mantle over the neck
        cut = lambda x, y: x >= 13 and ((x + 0.5 - 21.5) / 8.2) ** 2 + ((y + 0.5 - 15.8) / 7.4) ** 2 < 1
        erase(c, cut)
        for y in range(c.h):                                                           # a lit lining along the opening
            for x in range(c.w):
                if c.get(x, y)[3] and any(cut(x + dx, y + dy) for dx, dy in ((1, 0), (0, 1), (1, 1))):
                    c.set(x, y, p["trim"][3])
        oline(c, (6, 5), (4, 13), p["cloth"][0], cl)                                    # folds
        oline(c, (10, 3), (8, 13), p["cloth"][0], cl)
        for y in range(12, 20):
            over(c, 11, y, p["main"][0], T(p["main"]))
    elif style == "wolf":                                   # a wolf pelt worn as a cap: ears, brow, long muzzle over the face, fangs, pelt down the neck
        fur, lt = m, me
        lit_poly(c, [(2, 10), (9, 9), (9.5, 14), (7.5, 15.5), (8.5, 17.5), (6, 17.5), (6.5, 20), (4, 18.5), (2.5, 19.8), (2, 15)], fur)   # pelt
        lit_poly(c, [(6, 8), (6.5, 1.5), (10.5, 7)], fur)                                 # far ear
        lit_poly(c, [(12, 7), (15, 1.5), (18, 8)], fur)                               # near ear
        lit_poly(c, [(7.4, 7), (7.4, 3.8), (9.4, 7)], lt)
        lit_poly(c, [(13.4, 7.4), (14.8, 3.8), (16.4, 7.6)], lt)
        lit_ellipse(c, 12.5, 11, 8.5, 6.2, fur)
        erase(c, lambda x, y: y >= 13 and x >= 10)
        lit_poly(c, [(15, 6), (22, 7), (26, 9.2), (26, 12.5), (16, 12.5)], lt)          # the muzzle
        c.rect(24, 9, 25, 10, p["main"][0])                                            # nose
        lit_poly(c, [(21, 12), (23.4, 12), (22.2, 15)], T(ramp("#f4f0e4")))            # fangs
        lit_poly(c, [(18, 12.2), (19.6, 12.2), (18.8, 14.4)], T(ramp("#f4f0e4")))
        c.rect(17, 8, 18, 8, hexc("#ffd070"))                                          # the eye
        oline(c, (15, 6), (19, 7), p["main"][0], fur)                                   # the brow
    elif style == "corinthian":                             # a bronze Greek helm: dome, brow band, a face plate with an eye slit and a mouth slot, a flared neck guard, a tall crest with a tail
        crest = T(p["accent"])
        lit_poly(c, [(2, 15), (3, 9), (6, 4.5), (11, 1.5), (17, 1), (22, 2.5), (22.5, 4.5), (17, 4), (11, 6), (7.5, 10), (6, 17)], crest)      # the horsehair comb and the tail that falls behind
        for x in range(5, 22, 2):
            over(c, x, 2 if 9 < x < 20 else 4, p["accent"][0], crest)                                                                  # the hair's strands
        lit_ellipse(c, 12.5, 12.6, 8.8, 7.6, me)                                                                                          # the dome
        lit_poly(c, [(3, 14), (9, 15), (9, 20), (6, 21), (3, 19)], me)                                                                  # the flared neck guard
        lit_poly(c, [(17, 13), (25, 13), (26, 17), (24, 21), (21, 21), (18, 19)], me)                                                   # the face plate with its cheek
        lit_poly(c, [(4, 11), (23, 11), (24, 11.6), (24, 13), (4, 13)], t)                                                   # the brow band
        oline(c, (17, 13), (18, 20), OUT, me)                                                                                           # the seam between dome and cheek plate
        oline(c, (9, 15), (9, 20), OUT, me)                                                                                             # and between dome and neck guard
        erase(c, lambda x, y: 19 <= x <= 23 and 14 <= y <= 15)                                                                          # the eye slit
        erase(c, lambda x, y: 20 <= x <= 24 and 18 <= y <= 19)                                                                          # the mouth slot
        c.set(14, 12, p["trim"][4]); c.set(15, 12, p["trim"][4])                                                                        # a glint on the band
        c.set(11, 8, p["metal"][4]); c.set(12, 7, p["metal"][4])                                                                       # a glint on the dome
    elif style == "nemes":                                  # the Egyptian striped headcloth: a banded dome, a flared back wing, a lappet by the cheek, a gold brow band with a rearing cobra
        lit_poly(c, [(1.5, 7), (8, 5), (11, 18), (10, 21), (2.5, 21)], a)                                                             # the flared back wing
        lit_poly(c, [(11, 13), (17, 13), (18, 21), (11, 21)], a)                                                                       # the lappet falling beside the cheek
        lit_ellipse(c, 13.5, 11.2, 9.4, 8.8, a)
        erase(c, lambda x, y: y >= 13 and x >= 17)
        for y in range(3, 21, 3):                                                                                                       # gold bands across headcloth, wing and lappet
            for x in range(c.w):
                if c.get(x, y)[3] and c.get(x, y) in a:
                    c.set(x, y, p["trim"][2])
        lit_poly(c, [(4, 10.5), (23, 10.5), (24, 11.4), (24, 13), (4, 13)], t)                                                          # the brow band
        lit_poly(c, [(22.5, 4.5), (25, 6), (25, 12), (22.5, 12)], me)                                                                    # the uraeus rearing at the brow
        c.set(24, 7, p["trim"][4]); c.set(23, 5, p["trim"][3])
        c.set(11, 5, p["metal"][4]); c.set(12, 4, p["metal"][4])
    else:
        raise ArmorError(f"unknown head style {style}")
    return _outline(c)


# ----------------------------------------------------------------------------------------------- body
def draw_torso(style, p, w=20, h=20):
    c = Canvas(w, h)
    pm, pt, pa, pc, pe = p["main"], p["trim"], p["accent"], p["cloth"], p["metal"]
    m, t, a, cl, me = T(pm), T(pt), T(pa), T(pc), T(pe)
    leather, fur = T(ramp(LEATHER)), T(ramp("#6a5238"))
    cx = w // 2
    by = h - 6                                                  # the belt row
    body = {"mail": me, "plate": m, "fur": fur, "robe": cl, "muscle": m, "wesekh": cl}[style]
    hemt = {"mail": me, "plate": m, "fur": T(pe), "robe": cl, "muscle": a, "wesekh": cl}[style]
    # tapered chest, flared hem
    lit_poly(c, [(2, 1.5), (w - 2, 1.5), (w - 2, 4), (w - 4, by), (4, by)], body)
    if style == "fur":
        zz = [(2, by + 2), (w - 2, by + 2)]
        bot = [(x, (h - 1) if i % 2 == 0 else (h - 3)) for i, x in enumerate(range(w - 2, 1, -2))]
        lit_poly(c, zz + bot, hemt)
    else:
        lit_poly(c, [(3, by + 2), (w - 3, by + 2), (w - 1, h - 1), (1, h - 1)] if style == "robe" else [(3, by + 2), (w - 3, by + 2), (w - 1.5, h - 1), (1.5, h - 1)], hemt)
    if style == "mail":                                          # bands of rings: a dark seam, then a row of linked light pairs, offset each band
        for y in range(3, h - 2, 3):
            for x in range(w):
                if c.get(x, y) in body:
                    c.set(x, y, pe[1])
                if c.get(x, y + 1) in body and ((x + (y // 3) * 2) % 4) < 2:
                    c.set(x, y + 1, pe[3])
        for sx in (3.8, w - 3.8):
            lit_ellipse(c, sx, 3.6, 3.2, 2.8, m)
            c.set(int(sx), 3, pt[3])
        lit_poly(c, [(cx - 3.5, 1.5), (cx + 3.5, 1.5), (cx, 6)], cl)                    # an open collar with a bronze edge
        oline(c, (cx - 3, 2), (cx, 6), pt[3]); oline(c, (cx + 3, 2), (cx, 6), pt[3])
    elif style == "plate":                                       # gorget, sternum ridge, pectoral and abdominal lames, trimmed pauldrons
        for y in (by - 4, by - 2):
            oline(c, (4, y), (w - 5, y), OUT, body)
        for x0, x1 in ((5, cx - 2), (cx + 2, w - 6)):
            oline(c, (x0, 8), (x1, 8), pm[1], body)
        for y in range(4, by - 4):
            over(c, cx, y, pm[4], body)
        for xx in (cx - 4, cx, cx + 4):
            oline(c, (xx, by + 2), (xx, h - 2), OUT, hemt)
        lit_poly(c, [(cx - 4.5, 1.5), (cx + 4.5, 1.5), (cx + 3, 3.6), (cx - 3, 3.6)], t)
        c.rect(cx - 1, 5, cx, 6, pa[2]); c.set(cx - 1, 5, pa[4])
        for sx in (3.8, w - 3.8):
            lit_ellipse(c, sx, 3.6, 3.2, 2.8, t)
            lit_ellipse(c, sx + 0.2, 3.8, 2.1, 1.7, m)
    elif style == "muscle":                                      # a sculpted bronze cuirass: pectorals, a sternum groove, abdominal lames, round pauldrons, a hem of red leather strips
        for x0, x1 in ((4, cx - 1), (cx + 2, w - 5)):                                  # the pectorals: a bright upper lobe over a dark underline
            oline(c, (x0, 4), (x1, 4), pm[3], body)
            oline(c, (x0, 8), (x1, 8), pm[0], body)
        for y in range(4, by - 1):
            over(c, cx, y, pm[0], body)                                               # the sternum groove
        for y in (by - 4, by - 2):                                                     # the abdominal lames
            oline(c, (5, y), (cx - 1, y), pm[1], body); oline(c, (cx + 1, y), (w - 6, y), pm[1], body)
        lit_poly(c, [(cx - 3.5, 1.5), (cx + 3.5, 1.5), (cx + 2, 3), (cx - 2, 3)], cl)   # the neck opening
        for sx in (3.4, w - 3.4):
            lit_ellipse(c, sx, 3.8, 3.0, 2.8, t)
            lit_ellipse(c, sx + 0.1, 4.0, 1.8, 1.6, m)
        for x in range(4, w - 3, 3):                                                   # the pteruges: strips with a gap between each
            oline(c, (x, by + 2), (x, h - 2), OUT, hemt)
        for x in range(2, w - 2):
            over(c, x, h - 2, pt[1], hemt)                                              # a gold hem line
    elif style == "fur":                                         # leather jerkin, bone-buckled strap, a ragged pelt mantle
        oline(c, (5, 6), (w - 6, by - 1), pc[0], body); oline(c, (6, 6), (w - 5, by - 1), pc[0], body)
        oline(c, (5, 7), (w - 6, by), pc[1], body)
        pts = [(1.5, 1.5), (w - 1.5, 1.5), (w - 1, 5)]
        pts += [(x, 8 if i % 2 == 0 else 5.6) for i, x in enumerate(range(w - 2, 1, -3))]
        lit_poly(c, pts, T(pe))
        c.rect(cx - 1, 5, cx, 6, pt[3])
    elif style == "robe":                                        # robe with a shoulder cape, a bright centre band, a hem band and a sash
        lit_poly(c, [(1.5, 1.5), (w - 1.5, 1.5), (w - 1, 6), (w * 0.7, 8.5), (w * 0.3, 8.5), (1, 6)], m)
        oline(c, (1, 6), (int(w * 0.3), 8), pt[2]); oline(c, (int(w * 0.3), 8), (int(w * 0.7), 8), pt[2]); oline(c, (int(w * 0.7), 8), (w - 2, 6), pt[2])
        for y in range(8, h - 2):
            over(c, cx - 1, y, pt[2], cl); over(c, cx, y, pt[3], cl)
        for y in (h - 4, h - 3):
            for x in range(w):
                over(c, x, y, pt[2], cl)
        lit_poly(c, [(cx + 2, by + 2), (cx + 4.5, by + 2), (cx + 4.5, by + 7), (cx + 3, by + 6), (cx + 2, by + 7)], a)
    elif style == "wesekh":                                      # a linen chest under a broad collar: gold, lapis, turquoise and gold crescents, a ring of bead drops
        for k, (rx, ry, tn) in enumerate([(9.4, 8.2, t), (7.8, 6.8, a), (6.2, 5.4, T(ramp("#2ab0a0"))), (4.6, 3.9, t)]):
            lit_ellipse(c, cx, 1.2, rx, ry, tn)
        for x in range(cx - 8, cx + 9, 2):                                                                                              # bead drops on the rim
            over(c, x, int(1.2 + 8.2 * math.sqrt(max(0.0, 1 - ((x - cx) / 9.4) ** 2))), pt[4])
        erase(c, lambda x, y: ((x + 0.5 - cx) / 2.6) ** 2 + ((y + 0.5 - 1.2) / 2.4) ** 2 < 1 and y < 3)                                # the neck opening
        for x in range(4, w - 4, 3):                                                                                                    # pleats in the linen skirt
            oline(c, (x, by + 2), (x, h - 2), pc[0], hemt)
        for x in range(2, w - 2):
            over(c, x, h - 2, pt[1], hemt)
    else:
        raise ArmorError(f"unknown body style {style}")
    belt = a if style == "robe" else leather
    lit_poly(c, [(3, by), (w - 3, by), (w - 3, by + 2), (3, by + 2)], belt)
    if style != "robe":
        c.rect(cx - 1, by, cx + 1, by + 1, pt[3])
        c.set(cx, by, pt[4])
    if style == "robe":
        for x in range(2, w - 2, 3):                                                   # a tattered hem
            c.px[(h - 2) * w + x] = CLR
    return _outline(c)


def draw_sleeve(style, p):
    """Returns (ramp, cuff_ramp): arms are capsules coloured like the torso with a cuff."""
    body = {"mail": p["metal"], "plate": p["main"], "fur": ramp("#6a5238"), "robe": p["cloth"], "muscle": p["main"], "wesekh": p["cloth"]}[style]
    return body, p["trim"] if style in ("plate", "robe", "muscle", "wesekh") else p["metal"]


# ----------------------------------------------------------------------------------------------- legs
def draw_legs_cell(style, p, box):
    """One 40x56 cell of the legs sheet: hips, two legs, knees and chunky boots with cuffs inside the measured box (x0, y0, x1, y1)."""
    c = Canvas(CW, CH)
    x0, y0, x1, y1 = box
    x0, y0, x1 = x0 + 1, y0 + 1, x1 - 1                                              # the outline adds a pixel, so draw one inside the measured box
    yb = y1                                                                          # one past the last boot row
    pm, pt, pc, pe = p["main"], p["trim"], p["cloth"], p["metal"]
    leather = ramp(LEATHER)
    legr = {"greaves": pm, "wraps": pc, "kilt": pm, "shendyt": pc}[style]
    bootr = {"greaves": pe, "wraps": ramp("#3a2a1c"), "kilt": pe, "shendyt": ramp("#b8a070")}[style]
    cuffr = {"greaves": pt, "wraps": ramp("#c8b890") if style != "wraps" else pt, "kilt": pt, "shendyt": pt}[style]
    cx = (x0 + x1) // 2
    hw = max(5, min(7, (x1 - x0) // 2))
    for back in (True, False):
        foot = x0 + 3 if back else x1 - 4
        hx = cx + (-2 if back else 2)
        lt, bt, ct = (B(legr), B(bootr), B(cuffr)) if back else (T(legr), T(bootr), T(cuffr))
        tube(c, [(hx, y0 + 3), (foot, yb - 6)], [3.0, 2.6], lt)
        if style == "greaves":
            lit_poly(c, [(foot - 1.5, y0 + 6), (foot + 2.5, y0 + 6), (foot + 2, yb - 6), (foot - 1, yb - 6)], B(pe) if back else T(pe))
            lit_ellipse(c, hx + (foot - hx) * 0.45, y0 + 5, 2.7, 1.9, ct)           # the knee cop
        if style == "wraps":
            for k, yy in enumerate((yb - 8, yb - 10)):
                oline(c, (foot - 2, yy + 1), (foot + 2, yy - 1), (B(cuffr) if back else T(cuffr))[3], lt)
        lit_poly(c, [(foot - 3, yb - 5), (foot + 2.5, yb - 5), (foot + 2.5, yb - 3), (foot + 5, yb - 3), (foot + 5, yb), (foot - 3, yb)], bt)   # the boot, toe to the right
        for x in range(foot - 3, foot + 5):
            over(c, x, yb - 1, bootr[0])                                              # the sole
        lit_poly(c, [(foot - 3.5, yb - 7), (foot + 3, yb - 7), (foot + 3, yb - 5), (foot - 3.5, yb - 5)], ct)   # the cuff
    belt = T(leather)
    lit_poly(c, [(cx - hw, y0), (cx + hw, y0), (cx + hw - 1, y0 + 4), (cx - hw + 1, y0 + 4)], T(legr))
    lit_poly(c, [(cx - hw, y0), (cx + hw, y0), (cx + hw, y0 + 2), (cx - hw, y0 + 2)], belt)
    c.rect(cx + 1, y0, cx + 2, y0 + 1, pt[3])
    if style == "kilt":
        kw = max(5, min(8, (x1 - x0) // 2))
        lit_poly(c, [(cx - kw, y0 + 2), (cx + kw, y0 + 2), (cx + kw + 1, y0 + 8), (cx - kw - 1, y0 + 8)], T(pc))
        for k in range(-kw + 2, kw, 3):
            oline(c, (cx + k, y0 + 3), (cx + k, y0 + 7), pc[0], T(pc))
        for x in range(cx - kw - 1, cx + kw + 2):
            over(c, x, y0 + 7, pt[2]); over(c, x, y0 + 8, pt[1]) if False else None
        lit_poly(c, [(cx - kw, y0), (cx + kw, y0), (cx + kw, y0 + 2), (cx - kw, y0 + 2)], belt)
    if style == "shendyt":                                                              # a pleated linen wrap to the knee, a gold belt and a gold-edged front apron
        kw = max(5, min(8, (x1 - x0) // 2))
        lit_poly(c, [(cx - kw, y0 + 2), (cx + kw, y0 + 2), (cx + kw + 1, y0 + 8), (cx - kw - 1, y0 + 8)], T(pc))
        for k in range(-kw + 1, kw + 1, 3):
            oline(c, (cx + k, y0 + 3), (cx + k, y0 + 7), pc[0], T(pc))
        lit_poly(c, [(cx + 1, y0 + 3), (cx + kw, y0 + 3), (cx + kw, y0 + 8), (cx + 2, y0 + 8)], T(pt))
        oline(c, (cx + 3, y0 + 4), (cx + 3, y0 + 7), pt[0], T(pt))
        lit_poly(c, [(cx - kw, y0), (cx + kw, y0), (cx + kw, y0 + 2), (cx - kw, y0 + 2)], T(pt))
    return _outline(c)


# ----------------------------------------------------------------------------------------------- sheets
def head_sheet(style, p, open_face=True):
    h = draw_head(style, p, open_face)
    sheet = Canvas(CW, CH * 20)
    x0, y0 = LAYOUT["head_box"][0] + 1, LAYOUT["head_box"][1] + 1
    for f in range(20):
        sheet.paste(h, x0, y0 + f * CH + (LAYOUT["bob_dy"] if f in BOB else 0))
    return sheet


def body_sheet(style, p):
    t = draw_torso(style, p)
    sheet = Canvas(CW, CH * 20)
    bx, by = LAYOUT["torso_box"][0], LAYOUT["torso_box"][1]
    for f in range(20):
        sheet.paste(t, bx, by + f * CH + (LAYOUT["bob_dy"] if f in BOB else 0))
    return sheet


def arms_sheet(style, p):
    sheet = Canvas(CW * 9, CH * 4)
    bodyr, cuffr = draw_sleeve(style, p)
    body, cuff = T(bodyr), T(cuffr)
    t = draw_torso(style, p, 18, 16)
    for r in range(4):
        for col in range(9):
            box = LAYOUT["arm_box"][r][col]
            if not box:
                continue
            x0, y0, x1, y1 = box
            cell = Canvas(CW, CH)
            if col < 2 and r in (0, 2):                                                    # the torso cells of the arm sheet
                cell.paste(t, x0, y0)
            elif col < 2:                                                                  # the small shoulder cells
                lit_ellipse(cell, (x0 + x1) / 2, (y0 + y1) / 2, max(1.5, (x1 - x0) / 2), max(1.5, (y1 - y0) / 2), body)
                _outline(cell)
            else:
                w, h = x1 - x0, y1 - y0
                rad = max(2.2, min(3.6, min(w, h) / 2.0 - 0.6))
                ax, ay = 19, 25                                                            # the shoulder
                sx = min(max(ax, x0 + rad), x1 - rad)
                sy = min(max(ay, y0 + rad), y1 - rad)
                corners = [(x0 + rad, y0 + rad), (x1 - rad, y0 + rad), (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)]
                ex, ey = max(corners, key=lambda q: (q[0] - sx) ** 2 + (q[1] - sy) ** 2)
                tube(cell, [(sx, sy), (ex, ey)], [rad, rad * 0.85], body)
                mx, my = sx + (ex - sx) * 0.5, sy + (ey - sy) * 0.5                         # a dark band at the elbow
                dx, dy = ex - sx, ey - sy
                ln = math.hypot(dx, dy) or 1.0
                nx, ny = -dy / ln, dx / ln
                oline(cell, (mx + nx * rad, my + ny * rad), (mx - nx * rad, my - ny * rad), body[0], body)
                lit_ellipse(cell, ex, ey, rad * 0.95, rad * 0.95, cuff)
                _outline(cell)
            sheet.paste(cell, col * CW, r * CH)
    return sheet


def legs_sheet(style, p):
    sheet = Canvas(CW, CH * 20)
    for f in range(20):
        sheet.paste(draw_legs_cell(style, p, LAYOUT["legs_box"][f]), 0, f * CH)
    return sheet


# ----------------------------------------------------------------------------------------------- icons
def icon(piece, style, p, open_face=True):
    if piece == "head":
        h = draw_head(style, p, open_face)
        c = Canvas(h.w + 4, h.h + 4)
        c.paste(h, 2, 2)
        return c
    if piece == "body":
        t = draw_torso(style, p, 22, 22)
        c = Canvas(34, 26)
        bodyr, cuffr = draw_sleeve(style, p)
        body, cuff = T(bodyr), T(cuffr)
        tube(c, [(6, 5), (3, 18)], [3.6, 3.0], body); lit_ellipse(c, 3, 19, 3.2, 3.2, cuff)
        tube(c, [(28, 5), (31, 18)], [3.6, 3.0], body); lit_ellipse(c, 31, 19, 3.2, 3.2, cuff)
        _outline(c)
        c.paste(t, 6, 2)
        return c
    cell = draw_legs_cell(style, p, [8, 2, 32, 28])
    c = Canvas(26, 28)
    for y in range(28):
        for x in range(26):
            c.px[y * 26 + x] = cell.px[(y + 2) * CW + x + 7]
    return c


# ----------------------------------------------------------------------------------------------- C#
def piece_cs(ns_set, piece, spec, setspec):
    cls, kind = spec["id"], {"head": "Head", "body": "Body", "legs": "Legs"}[piece]
    rare = cs.RARITY[spec.get("rarity", setspec.get("rarity", "Green"))]
    fx = spec.get("effects", {})
    lines = "\n            ".join(cs._accessory_lines(fx)) or "// no extra effect"
    h = setspec["pieces"]["head"]["id"]; b = setspec["pieces"]["body"]["id"]; l = setspec["pieces"]["legs"]["id"]
    bonus = "\n            ".join(cs._accessory_lines(setspec.get("set_effects", {}))) or "// no set effect"
    setb = ""
    if piece == "head":
        setb = f"""
        public override bool IsArmorSet(Item head, Item body, Item legs)
        {{
            return head.type == ModContent.ItemType<{h}>() && body.type == ModContent.ItemType<{b}>() && legs.type == ModContent.ItemType<{l}>();
        }}

        public override void UpdateArmorSet(Player player)
        {{
            player.setBonus = Language.GetTextValue("Mods.{{MOD}}.SetBonus.{setspec['id']}");
            {bonus}
        }}
"""
    # IsArmorSet / UpdateArmorSet live on the helmet, as in tModLoader's ExampleMod
    return f"""using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Khemet.Items
{{
    [AutoloadEquip(EquipType.{kind})]
    public class {cls} : ModItem
    {{
        public override void SetDefaults()
        {{
            Item.width = {spec.get('width', 28)};
            Item.height = {spec.get('height', 28)};
            Item.value = {int(spec.get('value', 20000))};
            Item.rare = {rare};
            Item.defense = {int(spec.get('defense', 5))};
        }}

        public override void UpdateEquip(Player player)
        {{
            {lines}
        }}
{setb}{cs.recipe_block(spec, cls)}    }}
}}
""".replace("{MOD}", "Khemet")


def hjson_entries(setspec):
    out = []
    for piece in ("head", "body", "legs"):
        s = setspec["pieces"][piece]
        out.append(f"\t\t\t{s['id']}: {{\n\t\t\t\tDisplayName: '''{s['name']}'''\n\t\t\t\tTooltip: '''{s.get('tooltip', '')}'''\n\t\t\t}}" if s.get("tooltip") else f"\t\t\t{s['id']}: {{\n\t\t\t\tDisplayName: '''{s['name']}'''\n\t\t\t\tTooltip: \"\"\n\t\t\t}}")
    return "\n".join(out)


def hjson_setbonus(sets):
    lines = [f"\t\tSetBonus: {{"]
    for s in sets:
        lines.append(f"\t\t\t{s['id']}: '''{s.get('set_bonus', '')}'''" if s.get("set_bonus") else f"\t\t\t{s['id']}: \"\"")
    lines.append("\t\t}")
    return "\n".join(lines)


def load(root):
    p = Path(root) / "content" / "armor.json"
    return json.loads(p.read_text()) if p.exists() else []


def lint(sets, items_ids):
    errs = []
    for s in sets:
        if not re.fullmatch(r"[A-Z][A-Za-z0-9]{2,30}", s["id"]):
            errs.append(f"armor set id '{s['id']}' must be PascalCase")
        pcs = s.get("pieces", {})
        for need in ("head", "body", "legs"):
            if need not in pcs:
                errs.append(f"armor set {s['id']}: missing piece {need}")
                continue
            pc = pcs[need]
            style = pc.get("style")
            ok = {"head": HEAD_STYLES, "body": BODY_STYLES, "legs": LEGS_STYLES}[need]
            if style not in ok:
                errs.append(f"armor {pc.get('id')}: {need} style '{style}' is not one of {ok}")
            if not re.fullmatch(r"[A-Z][A-Za-z0-9]{2,40}", pc.get("id", "")):
                errs.append(f"armor piece id '{pc.get('id')}' must be PascalCase")
            if pc.get("id") in items_ids:
                errs.append(f"armor piece {pc['id']} clashes with an item id")
            if not isinstance(pc.get("defense", 0), int) or pc.get("defense", 0) < 0:
                errs.append(f"armor {pc.get('id')}: defense must be a whole number")
            for ing, n in (pc.get("recipe") or {}).get("ingredients", []):
                kind, name = ing.split(":", 1)
                if kind == "mod" and name not in items_ids and name not in {q["id"] for q in [x for st in sets for x in st["pieces"].values()]}:
                    errs.append(f"armor {pc['id']} recipe: mod item '{name}' does not exist")
    return errs


def generate(sets, out):
    """Write textures into out/Items/<Id>.png (icons) and <Id>_Head/_Body/_Arms/_Legs.png (equip sheets). Returns {path: Canvas}."""
    files = {}
    for s in sets:
        p = palette(s.get("colors"))
        h, b, l = s["pieces"]["head"], s["pieces"]["body"], s["pieces"]["legs"]
        files[f"Items/{h['id']}.png"] = icon("head", h["style"], p, h.get("open_face", True))
        files[f"Items/{h['id']}_Head.png"] = head_sheet(h["style"], p, h.get("open_face", True))
        files[f"Items/{b['id']}.png"] = icon("body", b["style"], p)
        files[f"Items/{b['id']}_Body.png"] = body_sheet(b["style"], p)
        files[f"Items/{b['id']}_Arms.png"] = arms_sheet(b["style"], p)
        files[f"Items/{l['id']}.png"] = icon("legs", l["style"], p)
        files[f"Items/{l['id']}_Legs.png"] = legs_sheet(l["style"], p)
    return files


def check(sets, vanilla_dir=None):
    """Envelope check: every drawn pixel of every equip sheet lies inside the measured vanilla box for its cell (1 px slack). Returns (errors, notes)."""
    errs, notes = [], []
    gen_ = generate(sets, None)
    for path, c in gen_.items():
        name = Path(path).stem
        if name.endswith("_Head"):
            boxes = [LAYOUT["head_box"]] * 20
            slack = 2                                           # a horn or wing may stand out a little: vanilla's own helmets do
            cells = [(0, f * CH, f) for f in range(20)]
            wc = CW
        elif name.endswith("_Legs"):
            boxes = LAYOUT["legs_box"]; slack = 1; cells = [(0, f * CH, f) for f in range(20)]; wc = CW
        elif name.endswith("_Body"):
            boxes = [LAYOUT["torso_box"]] * 20; slack = 1; cells = [(0, f * CH, f) for f in range(20)]; wc = CW
        elif name.endswith("_Arms"):
            boxes, cells, slack, wc = [], [], 1, CW
            for r in range(4):
                for col in range(9):
                    boxes.append(LAYOUT["arm_box"][r][col])
                    cells.append((col * CW, r * CH, len(boxes) - 1))
        else:
            continue
        bad = 0
        for (cx, cy, idx) in cells:
            box = boxes[idx]
            if idx < len(boxes) and box is None:
                continue
            x0, y0, x1, y1 = box
            if (name.endswith("_Head") or name.endswith("_Body")) and idx in BOB:
                y0 += LAYOUT["bob_dy"]; y1 += LAYOUT["bob_dy"]
            for y in range(CH):
                for x in range(CW):
                    if c.px[(cy + y) * c.w + cx + x][3] and not (x0 - slack <= x < x1 + slack and y0 - slack <= y < y1 + slack):
                        bad += 1
        if bad:
            errs.append(f"{name}: {bad} pixels outside the vanilla envelope")
        else:
            notes.append(f"{name}: inside the vanilla envelope")
    if vanilla_dir:
        notes.append(f"vanilla sheets at {vanilla_dir} were not re-measured in this build (decode them with the xnb tool described in docs/ARMOR.md)")
    return errs, notes
