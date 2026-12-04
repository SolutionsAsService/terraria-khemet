"""norse_creatures: eight dedicated Norse creature drawings for the Asgard mod (see tlib/norse_reg.py for the registry contract).

draugr, troll, jotunn (3-frame walkers), odins_raven, valkyrie (flyers), warg (3-frame walker), ratatoskr and sleipnir (7-frame critters, bunny layout).
Everything faces RIGHT, one light from the upper left, drawn from primitives (art.py), finished by sprites2.finish. Marks per creature: docs/art-records/norse_creatures.md.
"""
import math
from .art import ramp as _ramp5, lit_ellipse, lit_poly, lit_line, specular, quantize
from .psprite import Canvas, hexc

W = (255, 255, 255, 255)
OUTLINE = (18, 14, 26, 255)


def ramp(base):
    """Three flat bands (shade, base, light) from one colour: hard cel bands, never a smooth gradient (brief R2)."""
    r = _ramp5(base)
    return [r[1], r[1], r[2], r[3], r[3]]


def _p(c, pts, r, **k):
    lit_poly(c, pts, r, **k)


def _limb(c, pts, radii, r):
    """A jointed limb through several points, each segment a tapering lit line."""
    for i in range(len(pts) - 1):
        lit_line(c, pts[i], pts[i + 1], radii[i], radii[i + 1], r)


def _px(c, pts, col):
    for x, y in pts:
        c.set(x, y, col)


def _clean(c):
    """Delete isolated pixels (no opaque neighbour in 8 directions), then draw ONE flat 1 px outline."""
    src = list(c.px)
    for y in range(c.h):
        for x in range(c.w):
            if src[y * c.w + x][3]:
                n = sum(1 for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy) and 0 <= x + dx < c.w and 0 <= y + dy < c.h and src[(y + dy) * c.w + x + dx][3])
                if n == 0:
                    c.px[y * c.w + x] = (0, 0, 0, 0)
    src = list(c.px)
    for y in range(c.h):
        for x in range(c.w):
            if src[y * c.w + x][3] == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < c.w and 0 <= ny < c.h and src[ny * c.w + nx][3]:
                        c.px[y * c.w + x] = OUTLINE
                        break
    return c


def _unify(raw, frames, n=19):
    """One palette per creature, shared by every frame (no flicker): clean + outline each frame, median-cut the union to n colours."""
    cache = {}

    def fn(frame):
        if not cache:
            cs = [_clean(raw(i)) for i in range(frames)]
            big = Canvas(cs[0].w, cs[0].h * frames)
            for i, c in enumerate(cs):
                big.paste(c, 0, i * c.h)
            quantize(big, n)
            for i, c in enumerate(cs):
                o = Canvas(c.w, c.h)
                o.px = big.px[i * c.w * c.h:(i + 1) * c.w * c.h]
                cache[i] = o
        return cache[frame % frames]
    fn.__doc__ = raw.__doc__
    return fn


# ============================================================================ DRAUGR
def enemy_draugr(frame, w=40, h=56):
    """The restless dead of a barrow: a big rusted horned helm over a pale dead face with one glowing eye, bare ribs under rotten mail, a round plank shield, a notched axe held high."""
    c = Canvas(w, h)
    skin, cloth = ramp("#8fa8b8"), ramp("#454a5e")
    rust, iron = ramp("#9a5028"), ramp("#6e7886")
    wood, bone = ramp("#74502c"), ramp("#d4d8c8")
    sw = [0, 3, -3][frame % 3]
    bob = [0, 1, 1][frame % 3]
    cx = 20
    # axe held up behind: haft + a broad notched bearded head (outline-breaker)
    hx = 8
    lit_line(c, (hx, 5), (hx, 47), 1.2, 1.2, wood)
    _p(c, [(hx, 2), (hx - 6, 3), (hx - 7, 13), (hx - 4, 17), (hx, 13)], iron)
    _p(c, [(hx - 7, 7), (hx - 4, 8), (hx - 7, 10)], cloth, flat=True)                      # a notch bitten out
    # legs: wrapped cloth shins, boots pointing right
    for sgn, hipx in ((-1, cx - 4), (1, cx + 4)):
        s = sw * sgn
        _limb(c, [(hipx, 38 + bob), (hipx + s * 0.5, 45), (hipx + s, 51)], [3.0, 2.6, 2.3], cloth)
        _p(c, [(hipx + s - 3, 50), (hipx + s + 2, 50), (hipx + s + 3, 52), (hipx + s + 7, 53), (hipx + s + 7, 55), (hipx + s - 3, 55)], rust)
    # torso: iron mail on top, bare ribs below, rust belt, torn hem
    _p(c, [(cx - 8, 21 + bob), (cx + 8, 21 + bob), (cx + 6, 39 + bob), (cx - 6, 39 + bob)], cloth)
    _p(c, [(cx - 8, 21 + bob), (cx + 8, 21 + bob), (cx + 7, 30 + bob), (cx - 7, 30 + bob)], iron)
    _p(c, [(cx - 5, 22 + bob), (cx - 2, 22 + bob), (cx - 3, 28 + bob), (cx - 6, 28 + bob)], rust, flat=True)      # a rust patch
    for y in (31, 34):                                                                          # two clean rib arcs round a spine
        c.line(cx - 5, y + bob, cx - 2, y + 1 + bob, bone[3]); c.line(cx + 1, y + 1 + bob, cx + 4, y + bob, bone[3])
    c.line(cx - 1, 31 + bob, cx - 1, 37 + bob, bone[1])
    c.line(cx - 7, 39 + bob, cx + 7, 39 + bob, rust[2]); c.line(cx - 7, 40 + bob, cx + 7, 40 + bob, rust[1])
    for i, x in enumerate((cx - 6, cx - 1, cx + 4)):
        _p(c, [(x - 1, 41 + bob), (x + 4, 41 + bob), (x + 1, 45 + bob + (i % 2) * 2)], cloth, flat=True)
    # neck, tattered mantle
    c.rect(cx - 1, 18 + bob, cx + 4, 22 + bob, skin[1])
    lit_ellipse(c, cx, 22 + bob, 9, 3.4, cloth)
    # far arm to the axe
    _limb(c, [(cx - 7, 24 + bob), (cx - 11, 29 + bob), (hx + 1, 31 + bob)], [2.3, 2.1, 2.0], skin)
    # head: a big domed helm, a pale face under it, one horn snapped
    hcx, hcy = cx + 2, 13 + bob
    lit_ellipse(c, hcx, hcy - 2, 8.0, 7.0, rust)
    _p(c, [(hcx - 6, hcy + 1), (hcx + 8, hcy + 1), (hcx + 8, hcy + 5), (hcx + 6, hcy + 9), (hcx, hcy + 9), (hcx - 4, hcy + 5)], skin)
    c.line(hcx - 6, hcy, hcx + 8, hcy, rust[0]); c.line(hcx - 6, hcy - 1, hcx + 8, hcy - 1, rust[3])     # brim
    _p(c, [(hcx + 7, hcy - 6), (hcx + 9, hcy - 6), (hcx + 9, hcy + 6), (hcx + 7, hcy + 6)], rust)       # nasal bar
    c.rect(hcx + 3, hcy + 2, hcx + 6, hcy + 3, OUTLINE)                                                  # eye socket
    c.set(hcx + 5, hcy + 3, bone[3])                                                                     # the one glowing eye
    c.rect(hcx + 1, hcy + 7, hcx + 6, hcy + 7, OUTLINE)                                                  # grim mouth
    c.set(hcx + 2, hcy + 6, bone[3]); c.set(hcx + 4, hcy + 6, bone[3])
    _p(c, [(hcx - 5, hcy - 5), (hcx - 11, hcy - 6), (hcx - 13, hcy - 12), (hcx - 9, hcy - 9), (hcx - 4, hcy - 8)], bone)   # horn
    _p(c, [(hcx + 6, hcy - 7), (hcx + 8, hcy - 11), (hcx + 9, hcy - 7)], bone, flat=True)               # the broken horn
    # round plank shield in front: iron rim, planks, a boss
    sx, sy = cx + 11, 33 + bob
    lit_ellipse(c, sx, sy, 7.4, 7.4, iron)
    lit_ellipse(c, sx, sy, 5.6, 5.6, wood)
    c.line(sx, sy - 5, sx, sy + 5, wood[0])
    lit_ellipse(c, sx, sy, 2.4, 2.4, iron)
    c.line(sx + 1, sy - 5, sx + 4, sy - 1, OUTLINE)                                                      # a cleaving crack
    return c


# ============================================================================ TROLL
def enemy_troll(frame, w=44, h=58):
    """A hunched mountain troll: long knuckle-dragging arms, a big nose and tusks, moss and lichen on the hump, a tree-trunk club, a tattered hide kilt."""
    c = Canvas(w, h)
    skin, dk = ramp("#6e8468"), ramp("#41564a")
    moss, lich = ramp("#4f8a3a"), ramp("#c4c68c")
    hide, wood = ramp("#6a4a34"), ramp("#8a5c34")
    tusk, nose = ramp("#ece4c4"), ramp("#a8806a")
    sw = [0, 3, -3][frame % 3]
    bob = [0, 1, 1][frame % 3]
    # legs: short and thick, a clear gap between them
    for sgn, hipx, col in ((-1, 11, dk), (1, 20, skin)):
        s = sw * sgn
        _limb(c, [(hipx, 41 + bob), (hipx + s * 0.6, 48), (hipx + s, 54)], [4.2, 3.8, 3.4], col)
        lit_ellipse(c, hipx + s + 2, 55, 5.0, 2.4, col)
    # the far arm (dark) hangs to the ground, knuckle dragging
    _limb(c, [(10, 28 + bob), (4, 41), (6 + sw * 0.4, 53)], [3.4, 3.0, 2.8], dk)
    lit_ellipse(c, 6 + sw * 0.4, 54, 3.4, 2.6, dk)
    # body: belly, hump, moss
    lit_ellipse(c, 16, 36 + bob, 10.5, 11.5, skin)
    lit_ellipse(c, 10, 26 + bob, 8.5, 9.0, skin)
    lit_ellipse(c, 8, 20 + bob, 5.4, 3.3, moss)
    lit_ellipse(c, 14, 18 + bob, 3.6, 2.3, moss)
    lit_ellipse(c, 4, 27 + bob, 2.2, 4.0, moss)
    lit_ellipse(c, 11, 24 + bob, 2.0, 1.6, lich)
    lit_ellipse(c, 15, 23 + bob, 1.6, 1.4, lich)
    # tattered hide kilt
    _p(c, [(7, 43 + bob), (25, 43 + bob), (24, 50), (21, 47), (18, 52), (15, 47), (11, 51), (8, 48)], hide)
    c.line(7, 43 + bob, 25, 43 + bob, hide[0]); c.line(7, 44 + bob, 25, 44 + bob, hide[4])
    # head: low, forward, with a big nose, underbite and tusks
    lit_ellipse(c, 25, 24 + bob, 6.8, 6.2, skin)
    lit_ellipse(c, 26, 30 + bob, 5.2, 3.2, skin)
    _p(c, [(19, 19 + bob), (15, 12 + bob), (22, 17 + bob)], skin)
    c.set(18, 15 + bob, dk[1])
    lit_ellipse(c, 33, 26 + bob, 3.4, 3.0, nose)
    c.set(34, 27 + bob, dk[0]); c.set(32, 27 + bob, dk[0])
    _p(c, [(26, 20 + bob), (33, 21 + bob), (33, 23 + bob), (26, 23 + bob)], dk)
    _px(c, [(29, 23 + bob), (30, 23 + bob)], hexc("#f0d84a"))
    c.set(30, 24 + bob, hexc("#2a1a08"))
    _p(c, [(27, 32 + bob), (26, 26 + bob), (30, 31 + bob)], tusk)
    _p(c, [(32, 32 + bob), (33, 26 + bob), (34, 32 + bob)], tusk)
    c.line(27, 32 + bob, 33, 32 + bob, dk[0])
    # near arm, long, gripping the tree-trunk club held upright out front
    cxh = 37
    lit_line(c, (cxh - 3, 53), (cxh + 3, 9), 2.2, 4.8, wood)
    lit_ellipse(c, cxh + 3, 9, 4.8, 2.6, ramp("#e0bc84"))
    lit_ellipse(c, cxh + 3, 9, 1.8, 0.9, wood)
    _p(c, [(cxh + 1, 22), (cxh - 4, 20), (cxh - 1, 25)], wood, flat=True)
    _p(c, [(cxh + 5, 30), (cxh + 8, 27), (cxh + 8, 33)], wood, flat=True)
    lit_ellipse(c, cxh, 33, 1.3, 1.8, wood[0:5])
    _limb(c, [(19, 29 + bob), (27, 40), (cxh - 2, 44)], [4.0, 3.4, 3.0], skin)
    lit_ellipse(c, cxh - 1, 44, 3.8, 3.4, skin)
    c.line(cxh - 4, 44, cxh + 2, 44, dk[1])
    return c


# ============================================================================ JOTUNN
def enemy_jotunn(frame, w=48, h=68):
    """A frost giant: ice-blue skin, an icicle-braided beard, a rime-frosted fur mantle, rune tattoos and a great ice maul."""
    c = Canvas(w, h)
    ice, deep = ramp("#8cc2e6"), ramp("#436fa4")
    fur, rime = ramp("#d6e2ec"), ramp("#f0fbff")
    crys, wood = ramp("#8adcf2"), ramp("#5a4636")
    hide = ramp("#4e6a88")
    rune = hexc("#1f3f90")
    sw = [0, 3, -3][frame % 3]
    bob = [0, 1, 1][frame % 3]
    cx = 17
    # legs
    for sgn, hipx, col in ((-1, cx - 5, deep), (1, cx + 5, ice)):
        s = sw * sgn
        _limb(c, [(hipx, 47 + bob), (hipx + s * 0.6, 56), (hipx + s, 62)], [5.4, 4.8, 4.2], hide if sgn < 0 else ramp("#5c7ea0"))
        lit_ellipse(c, hipx + s + 1, 63, 5.8, 3.4, fur)                                               # fur boot
        c.line(hipx + s - 4, 61, hipx + s + 5, 61, rime[3])
    # kilt
    _p(c, [(cx - 11, 44 + bob), (cx + 11, 44 + bob), (cx + 12, 54), (cx + 6, 51), (cx, 56), (cx - 6, 51), (cx - 12, 54)], hide)
    # torso: bare chest with rune tattoos
    _p(c, [(cx - 10, 22 + bob), (cx + 10, 22 + bob), (cx + 8, 46 + bob), (cx - 8, 46 + bob)], ice)
    c.line(cx - 10, 45 + bob, cx + 10, 45 + bob, ramp("#a08050")[2]); c.line(cx - 10, 46 + bob, cx + 10, 46 + bob, ramp("#a08050")[0])
    specular(c, cx - 1, 45 + bob)
    c.line(cx + 2, 27 + bob, cx + 2, 33 + bob, rune); c.line(cx + 2, 27 + bob, cx + 5, 30 + bob, rune); c.line(cx + 5, 30 + bob, cx + 2, 33 + bob, rune)   # thorn rune
    c.line(cx - 5, 34 + bob, cx - 5, 40 + bob, rune); c.line(cx - 7, 36 + bob, cx - 3, 38 + bob, rune)
    c.line(cx + 5, 37 + bob, cx + 8, 40 + bob, rune); c.line(cx + 8, 37 + bob, cx + 5, 40 + bob, rune)
    # far arm
    _limb(c, [(cx - 10, 25 + bob), (cx - 13, 35 + bob), (cx - 11 + sw * 0.5, 44 + bob)], [4.2, 3.8, 3.4], deep)
    lit_ellipse(c, cx - 12 + sw * 0.5, 45 + bob, 3.2, 3.0, deep)
    # mantle of rimed fur, ragged hem
    lit_ellipse(c, cx, 24 + bob, 13, 6.0, fur)
    for i, x in enumerate((cx - 12, cx - 7, cx - 2, cx + 3, cx + 8)):
        _p(c, [(x, 25 + bob), (x + 5, 25 + bob), (x + 2, 33 + bob - (i % 2) * 3)], fur, flat=True)
    c.line(cx - 12, 20 + bob, cx + 12, 20 + bob, rime[3]); c.line(cx - 9, 19 + bob, cx + 8, 19 + bob, rime[4])
    # head, ice crown, braided beard of icicles
    hx = cx + 4
    lit_ellipse(c, hx, 13 + bob, 7.0, 7.6, ice)
    for i, (dx, ln) in enumerate(((-5, 6), (-1, 9), (3, 7), (6, 5))):                                  # crown shards
        _p(c, [(hx + dx - 2, 8 + bob), (hx + dx, 8 + bob - ln), (hx + dx + 2, 8 + bob)], crys)
    _p(c, [(hx - 8, 11 + bob), (hx - 5, 7 + bob), (hx + 7, 7 + bob), (hx + 7, 10 + bob), (hx - 8, 15 + bob)], fur)   # white mane and brow band
    _p(c, [(hx - 2, 11 + bob), (hx + 8, 11 + bob), (hx + 8, 13 + bob), (hx - 2, 13 + bob)], deep)
    _px(c, [(hx + 3, 12 + bob), (hx + 4, 12 + bob), (hx + 6, 12 + bob), (hx + 7, 12 + bob)], hexc("#e8fcff"))
    _p(c, [(hx - 6, 17 + bob), (hx + 8, 17 + bob), (hx + 7, 22 + bob), (hx - 5, 22 + bob)], rime)        # beard base
    for i, (dx, ln) in enumerate(((-6, 12), (-3, 17), (0, 20), (3, 16), (6, 11))):
        _p(c, [(hx + dx - 1.6, 21 + bob), (hx + dx + 1.8, 21 + bob), (hx + dx + 0.3, 21 + bob + ln)], crys if i % 2 else rime)
    c.line(hx - 6, 20 + bob, hx + 7, 20 + bob, ice[1])                                                  # braid band
    # the ice maul, two-handed: haft and a faceted crystal head
    mx = 38
    lit_line(c, (mx, 12), (mx - 1, h - 3), 1.9, 1.9, wood)
    _p(c, [(mx - 6, 3), (mx + 8, 1), (mx + 9, 10), (mx - 5, 13)], crys)
    _p(c, [(mx - 6, 3), (mx, 2), (mx - 2, 8), (mx - 5, 10)], rime, flat=True)
    _p(c, [(mx + 4, 3), (mx + 9, 11), (mx + 4, 12)], deep, flat=True)
    c.line(mx - 6, 3, mx + 8, 1, rime[4])
    specular(c, mx - 4, 4)
    c.line(mx - 1, 13, mx - 1, 17, ramp("#a08050")[1]); c.line(mx - 2, 15, mx + 1, 15, ramp("#a08050")[3])     # a leather wrap
    # near arm to the haft
    _limb(c, [(cx + 10, 26 + bob), (cx + 16, 34 + bob), (mx - 1, 38 + bob)], [4.4, 3.8, 3.4], ice)
    lit_ellipse(c, mx - 1, 38 + bob, 3.4, 3.0, ice)
    c.line(mx - 4, 38 + bob, mx + 2, 38 + bob, ice[1])
    c.line(cx + 14, 33 + bob, cx + 16, 33 + bob, rune); c.line(cx + 15, 31 + bob, cx + 15, 35 + bob, rune)
    return c


# ============================================================================ ODIN'S RAVEN
def enemy_raven(frame, w=40, h=34):
    """One of Odin's ravens: a deep blue-black bird, a heavy pale beak, a forked tail, a big wing with fingered tips that sweeps up, back, down and level."""
    c = Canvas(w, h)
    bl, beak = ramp("#222a44"), ramp("#a8aab8")
    ang = [-100, -150, 118, -172][frame % 4]
    bob = [0, -1, 1, 0][frame % 4]
    rx, ry = 17, 21 + bob

    def wing(ox, oy, a_deg, tone, k):
        a = math.radians(a_deg)
        ca, sa = math.cos(a), math.sin(a)
        loc = [(0, 3), (7, 5), (14, 5), (20, 2), (24, -1), (20, -2), (21, -6), (16, -4), (14, -9), (10, -5), (7, -8), (4, -4), (0, -3)]
        pts = [(ox + (x * ca - y * sa) * k, oy + (x * sa + y * ca) * k) for x, y in loc]
        _p(c, pts, tone)
    if ang < 0:                                                                                           # far wing, only when it is up
        wing(rx - 1, ry - 4, ang + 22, ramp("#161a2c"), 0.8)
    _p(c, [(rx - 6, ry - 1), (rx - 17, ry + 1), (rx - 14, ry + 3), (rx - 17, ry + 6), (rx - 5, ry + 4)], bl)       # forked tail
    lit_ellipse(c, rx, ry + 1, 9, 5.2, bl)
    lit_ellipse(c, rx + 8, ry - 3, 5.0, 4.6, bl)
    _p(c, [(rx + 11, ry - 6), (rx + 20, ry - 2), (rx + 19, ry + 0), (rx + 11, ry + 0)], beak)               # beak
    c.line(rx + 12, ry - 1, rx + 18, ry - 1, beak[0])
    c.set(rx + 9, ry - 4, hexc("#f4e49a"))                                                                # the eye
    c.set(rx - 3, ry - 3, bl[3]); c.set(rx - 2, ry - 3, bl[3])                                              # blue sheen, two pixels
    c.line(rx - 1, ry + 6, rx - 1, ry + 8, beak[0]); c.line(rx + 3, ry + 6, rx + 4, ry + 8, beak[0])
    wing(rx + 1, ry - 2, ang, ramp("#4a5c94"), 0.95)
    return c


# ============================================================================ WARG
def _qleg(c, hip, foot, bend, rr, col):
    """A wolf leg: hip to knee/hock to paw, the middle joint pushed sideways by `bend`."""
    mx, my = (hip[0] + foot[0]) / 2.0 + bend, (hip[1] + foot[1]) / 2.0
    _limb(c, [hip, (mx, my), foot], [rr, rr * 0.85, rr * 0.7], col)
    lit_ellipse(c, foot[0] + 1.2, foot[1], rr * 1.0 + 0.8, 1.5, col)


def enemy_warg(frame, w=52, h=34):
    """A huge black wolf: raised hackles, scarred muzzle and flank, glowing eyes, bared fangs, a long loping stride with proper scissoring."""
    c = Canvas(w, h)
    fur, dk = ramp("#3c3c4a"), ramp("#21212b")
    gum, fang = ramp("#7a2030"), ramp("#f2ecdc")
    b = [0, -1, -1][frame % 3]
    # near and far stride offsets (paw x shift)
    st = [(0, 0, 0, 0), (7, -6, -7, 6), (-7, 6, 7, -6)][frame % 3]        # near front, near hind, far front, far hind
    # far legs first (darker)
    _qleg(c, (40, 21 + b), (41 + st[2], 31), 2, 2.3, dk)
    _qleg(c, (14, 21 + b), (13 + st[3], 31), -3, 2.5, dk)
    # tail, low and thick
    _p(c, [(10, 14 + b), (0, 17), (1, 22), (6, 21), (12, 19 + b)], dk)
    # body
    lit_ellipse(c, 24, 16 + b, 15.5, 7.2, fur)
    lit_ellipse(c, 36, 14 + b, 9, 8.5, fur)
    # hackle ridge
    for k in range(7):
        x = 14 + k * 3.6
        top = 6 - (2 if k in (2, 3, 4) else 0) + b
        _p(c, [(x - 2, 10 + b), (x + 0.6, top), (x + 3, 11 + b)], dk, flat=True)
    # scars: pale slashes
    c.line(18, 13 + b, 22, 19 + b, hexc("#8a8a98")); c.line(20, 12 + b, 24, 18 + b, hexc("#6a6a78"))
    # neck and head
    _p(c, [(38, 7 + b), (44, 6 + b), (45, 17 + b), (37, 19 + b)], fur)
    lit_ellipse(c, 43, 11 + b, 5.6, 5.0, fur)
    _p(c, [(46, 8 + b), (52, 11 + b), (52, 13 + b), (46, 15 + b)], fur)                                   # snout, upper
    open_ = [3, 5, 4][frame % 3]
    _p(c, [(45, 14 + b), (51, 14 + b), (49, 15 + b + open_), (44, 17 + b + open_)], dk)                  # lower jaw
    _p(c, [(46, 13 + b), (51, 13 + b), (49, 14 + b + open_), (46, 15 + b + open_)], gum)
    c.set(47, 14 + b, fang[3]); c.set(47, 15 + b, fang[3]); c.set(51, 14 + b, fang[3]); c.set(50, 14 + open_ + b, fang[3])
    _p(c, [(41, 7 + b), (42, -1), (46, 6 + b)], dk)                                                       # ear
    c.line(47, 8 + b, 50, 10 + b, hexc("#8a8a98"))                                                         # a scar across the muzzle
    lit_ellipse(c, 45, 9 + b, 1.8, 1.4, ramp("#ff8a30"))
    c.set(45, 9 + b, hexc("#fff0a0"))
    # near legs (lighter, in front)
    _qleg(c, (35, 21 + b), (36 + st[0], 31), 2, 2.6, fur)
    _qleg(c, (19, 21 + b), (18 + st[1], 31), -3, 2.8, fur)
    return c


# ============================================================================ VALKYRIE
def enemy_valkyrie(frame, w=48, h=50):
    """A shield-maiden of Odin: a big face under a gold winged helm, a gold breastplate and round shield, a blue cloak, a spear, two scalloped white wings beating."""
    c = Canvas(w, h)
    white, gold = ramp("#eef0f6"), ramp("#e0a828")
    blue, skin = ramp("#3a62b8"), ramp("#f0c8a0")
    wood, far = ramp("#7a5632"), ramp("#a8b8dc")
    a = [232, 205, 160, 205][frame % 4]
    bob = [0, -1, 0, 1][frame % 4]
    sx0, sy0 = 21, 24 + bob

    def wing(ox, oy, a_deg, tone, k):
        r = math.radians(a_deg)
        ca, sa = math.cos(r), math.sin(r)
        loc = [(0, 2), (6, 5), (13, 6), (20, 4), (25, 0), (22, -3), (21, -6), (17, -4), (15, -9), (11, -6), (8, -10), (5, -6), (2, -7), (0, -3)]
        _p(c, [(ox + (x * ca - y * sa) * k, oy + (x * sa + y * ca) * k) for x, y in loc], tone)
    wing(sx0 - 1, sy0 - 2, a + 16, far, 0.85)                                                           # far wing, pale blue
    wing(sx0, sy0, a, white, 1.0)
    _p(c, [(19, 22 + bob), (25, 22 + bob), (23, 36 + bob), (13, 44), (9, 39 + bob)], blue)             # cloak streaming back
    _limb(c, [(21, 37 + bob), (19, 42), (16, 46)], [2.0, 1.8, 1.6], skin)                              # legs hang, one trailing
    _limb(c, [(25, 37 + bob), (25, 42), (23, 46)], [2.0, 1.8, 1.6], skin)
    lit_ellipse(c, 15.5, 47, 2.6, 1.4, gold); lit_ellipse(c, 23, 47, 2.6, 1.4, gold)
    _p(c, [(18, 32 + bob), (28, 32 + bob), (30, 40 + bob), (16, 40 + bob)], white)                      # skirt
    c.line(17, 39 + bob, 29, 39 + bob, gold[2])
    _p(c, [(17, 22 + bob), (28, 22 + bob), (27, 33 + bob), (18, 33 + bob)], gold)                       # breastplate
    c.line(18, 28 + bob, 27, 28 + bob, gold[0])
    lit_line(c, (8, 31 + bob), (41, 20 + bob), 0.9, 0.9, wood)                                          # spear thrust forward
    _p(c, [(40, 23 + bob), (47, 19 + bob), (40, 17 + bob)], white)
    _limb(c, [(25, 25 + bob), (30, 25 + bob), (34, 22 + bob)], [2.0, 1.8, 1.8], skin)                    # arm to the spear
    hx, hy = 24, 14 + bob
    _p(c, [(hx - 5, hy), (hx - 6, hy + 8), (hx - 8, hy + 17), (hx - 5, hy + 19), (hx - 3, hy + 9)], gold)  # braid
    lit_ellipse(c, hx, hy, 6.4, 6.8, skin)
    _p(c, [(hx - 7, hy), (hx - 6, hy - 5), (hx, hy - 8), (hx + 6, hy - 5), (hx + 7, hy - 1), (hx + 2, hy - 2), (hx - 4, hy - 1)], gold)   # helm cap
    _p(c, [(hx - 3, hy - 7), (hx - 8, hy - 11), (hx - 9, hy - 15), (hx - 4, hy - 12), (hx - 1, hy - 9)], white)   # one winged helm feather, upright
    c.rect(hx + 3, hy + 1, hx + 4, hy + 2, OUTLINE)                                                      # eye
    c.set(hx + 5, hy + 5, blue[1])                                                                       # mouth
    sx, sy = 31, 31 + bob                                                                                # round shield, held low in front
    lit_ellipse(c, sx, sy, 6.0, 6.0, gold)
    lit_ellipse(c, sx, sy, 4.2, 4.2, white)
    lit_ellipse(c, sx, sy, 2.0, 2.0, blue)
    return c


# ============================================================================ RATATOSKR
def critter_ratatoskr(frame, w=26, h=20):
    """Ratatoskr, the messenger squirrel of the World Tree: russet fur, an oversized tail, ear tufts, a rune-carved acorn held in the paws."""
    c = Canvas(w, h)
    fur, belly = ramp("#b85a28"), ramp("#f2dec4")
    tl = ramp("#c86a30")
    dkf = ramp("#8a3c1c")
    nut, cap = ramp("#d09a48"), ramp("#6a4426")
    walk = frame % 7
    hop = [0, 0, 1, 1, 0, 0, 1][walk]
    ph = [0, 0, 1, 2, 1, 0, -1][walk]
    y = 1 + hop                                                      # body drops a pixel when it lands
    tw = [0, 0, 1, 1, 0, -1, -1][walk]                               # the tail tip sways
    # the tail: an oversized plume, a crescent curling up and over
    _p(c, [(8, 17), (3, 15), (0, 10), (1, 5), (5, 1), (10, 1 + 0), (12, 4 - tw), (8, 5), (6, 8), (7, 12), (11, 14)], tl)
    c.line(2, 8, 3, 4, tl[4]); c.line(5, 2, 9, 2, tl[4])
    c.line(5, 14, 6, 10, dkf[1]); c.line(8, 15, 9, 12, dkf[1])
    # hind leg and foot
    _limb(c, [(11, 15 + y), (9 + ph, 17 + y), (11 + ph, 18)], [2.2, 1.8, 1.4], dkf)
    lit_ellipse(c, 13 + ph, 18.2, 2.6, 1.0, dkf)
    # body, belly
    lit_ellipse(c, 14, 13 + y, 5.4, 5.2, fur)
    lit_ellipse(c, 16, 14 + y, 2.6, 3.2, belly)
    # head
    lit_ellipse(c, 19, 8 + y, 3.6, 3.4, fur)
    _p(c, [(21, 8 + y), (25, 9 + y), (24, 11 + y), (21, 11 + y)], ramp("#e8b088"))
    c.set(25, 9 + y, hexc("#201008"))
    c.set(21, 7 + y, hexc("#201008")); c.set(21, 6 + y, W)
    # ear with a tuft
    _p(c, [(17, 6 + y), (16, 2 + y), (19, 5 + y)], fur)
    c.line(16, 2 + y, 15, 0 + y, dkf[1]); c.line(17, 2 + y, 18, 0 + y, dkf[1])
    # the rune acorn held in both paws
    ax, ay = 21, 14 + y
    lit_ellipse(c, ax, ay + 1, 2.5, 2.9, nut)
    lit_ellipse(c, ax, ay - 1, 3.0, 1.6, cap)
    c.line(ax, ay, ax, ay + 3, hexc("#3a2410")); c.line(ax, ay + 1, ax + 1, ay + 2, hexc("#3a2410"))
    c.set(ax - 1, ay + 1, nut[4])
    _limb(c, [(17, 12 + y), (19, 14 + y)], [1.4, 1.3], fur)
    return c


# ============================================================================ SLEIPNIR
def critter_sleipnir(frame, w=64, h=46):
    """Sleipnir, Odin's grey horse: a warm grey body, EIGHT legs (a darker far set offset behind the near set), a pale mane and tail, a long clear head with a muzzle and one pointed ear, blue rune marks on the flank."""
    c = Canvas(w, h)
    grey, dk = ramp("#aaa49e"), ramp("#6a6670")
    mane, hoof = ramp("#eef0fc"), ramp("#32303c")
    rune = hexc("#3c52a0")
    walk = frame % 7
    by = 26
    F = 6                                                                                                # the forehand sits F px right of the hindquarters

    def leg(x, phase, col, front, wd):
        t = 0 if walk == 0 else (walk - 1 + phase) / 6.0
        sw = 0 if walk == 0 else 3.5 * math.sin(2 * math.pi * t)
        lift = 0 if walk == 0 else max(0.0, math.cos(2 * math.pi * t)) * 3.0
        foot = (x + sw, 41 - lift)
        mid = (x + sw * 0.4 + (1.5 if front else -1.5), 34 - lift * 0.6)
        _limb(c, [(x, by + 3), mid, foot], [wd, wd * 0.62, wd * 0.55], col)
        lit_poly(c, [(foot[0] - 1.5, foot[1] - 1), (foot[0] + 1.5, foot[1] - 1), (foot[0] + 2.2, foot[1] + 2), (foot[0] - 1.5, foot[1] + 2)], hoof, flat=True)
    for i, x in enumerate((13, 21, 41 + F, 49 + F)):                                                     # far set: darker, shifted right, other phase
        leg(x, i * 2 + 3, dk, x > 30, 1.9)
    _p(c, [(9, by - 4), (3, by + 1), (1, by + 11), (4, by + 16), (7, by + 10), (10, by + 2)], mane)       # tail
    c.line(4, by + 4, 4, by + 12, mane[0])
    lit_ellipse(c, 29, by, 17.0, 7.0, grey)
    lit_ellipse(c, 43 + F - 3, by - 1, 7.5, 7.5, grey)
    lit_ellipse(c, 15, by, 7.0, 7.0, grey)
    for i, x in enumerate((8, 16, 36 + F, 44 + F)):                                                      # near set
        leg(x, i * 2, grey, x > 30, 2.4)
    _p(c, [(36 + F, by - 8), (41 + F, by - 18), (48 + F, by - 19), (48 + F, by - 6), (43 + F, by + 2), (36 + F, by + 3)], grey)   # neck
    _p(c, [(36 + F, by - 9), (40 + F, by - 20), (45 + F, by - 22), (44 + F, by - 15), (41 + F, by - 6), (38 + F, by - 2)], mane)  # crest mane
    _p(c, [(36 + F, by - 4), (33 + F, by - 1), (36 + F, by + 2)], mane, flat=True)
    _p(c, [(45 + F, by - 21), (51 + F, by - 22), (57 + F, by - 9), (57 + F, by - 5), (52 + F, by - 3), (47 + F, by - 9)], grey)   # head
    _p(c, [(53 + F, by - 11), (57 + F, by - 9), (57 + F, by - 5), (53 + F, by - 4)], mane)               # pale muzzle
    c.set(56 + F, by - 8, OUTLINE)                                                                       # nostril
    c.line(53 + F, by - 4, 56 + F, by - 4, dk[0])                                                        # mouth
    _p(c, [(46 + F, by - 21), (46 + F, by - 26), (49 + F, by - 22)], grey)                               # ear
    c.set(50 + F, by - 15, OUTLINE)                                                                      # eye
    c.line(22, by - 3, 22, by + 2, rune); c.line(22, by - 3, 24, by - 1, rune); c.line(24, by - 1, 22, by, rune)
    c.line(29, by - 3, 31, by + 1, rune); c.line(31, by - 3, 29, by + 1, rune)
    return c


ENEMIES = {
    "draugr": (_unify(enemy_draugr, 3), 3), "troll": (_unify(enemy_troll, 3), 3), "jotunn": (_unify(enemy_jotunn, 3), 3),
    "odins_raven": (_unify(enemy_raven, 4), 4), "warg": (_unify(enemy_warg, 3), 3), "valkyrie": (_unify(enemy_valkyrie, 4), 4),
    "ratatoskr": (_unify(critter_ratatoskr, 7), 7), "sleipnir": (_unify(critter_sleipnir, 7), 7),
}
