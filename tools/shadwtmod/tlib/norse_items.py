"""norse_items: weapons and accessories for the Asgard mod (see tlib/norse_reg.py for the registry contract). Round 2 style.

One style for the whole set: parts are cell sets drawn back to front, each shaded in THREE hard bands (light on its upper-left edge, shadow on its lower-right,
base between), one fixed dark 1 px outline, no sparkles, no semi-transparent pixels. Frames (`Fr`) give a local u/v axis for diagonal items.
Docs: docs/art-records/norse_items.md.
"""
import math
from .psprite import Canvas, hexc, CLEAR
from .art import ramp, _mask

INK = hexc("#120e1c")
WHITE = (255, 255, 255, 255)


# ----------------------------------------------------------------------------------------------- helpers
class Fr:
    """A rotated frame: ang degrees from +x (counter-clockwise on screen). pt(u, v) -> canvas coords; v>0 is the lower-right side."""

    def __init__(s, ox, oy, ang):
        a = math.radians(ang)
        s.ox, s.oy = ox, oy
        s.d = (math.cos(a), -math.sin(a))
        s.n = (math.sin(a), math.cos(a))

    def pt(s, u, v=0.0):
        return (s.ox + u * s.d[0] + v * s.n[0], s.oy + u * s.d[1] + v * s.n[1])

    def quad(s, u0, u1, v0, v1):
        return [s.pt(u0, v0), s.pt(u1, v0), s.pt(u1, v1), s.pt(u0, v1)]

    def poly(s, lst):
        return [s.pt(u, v) for u, v in lst]

    def dot(s, c, u, v, col):
        x, y = s.pt(u, v)
        c.set(int(math.floor(x)), int(math.floor(y)), col)

    def line(s, c, u0, v0, u1, v1, col):
        (x0, y0), (x1, y1) = s.pt(u0, v0), s.pt(u1, v1)
        c.line(int(math.floor(x0)), int(math.floor(y0)), int(math.floor(x1)), int(math.floor(y1)), col)


def spline(pts, per=12):
    """Catmull-Rom through pts, returned densely."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(per):
            t = k / per
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


def resample(path, step=0.5):
    out = [path[0]]
    acc = 0.0
    for i in range(1, len(path)):
        a, b = path[i - 1], path[i]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        while acc + seg >= step:
            t = (step - acc) / seg if seg else 0
            a = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            out.append(a)
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            acc = 0.0
        acc += seg
    if out[-1] != path[-1]:
        out.append(path[-1])
    return out


def flame(c, x, y, h, w, lean, cols):
    """A flame tongue: base centre (x, y), height h, base width w, tip leaning lean px. cols = outer..inner list."""
    for k, col in enumerate(cols):
        hh = h * (1 - 0.22 * k)
        ww = w * (1 - 0.34 * k)
        pts_l, pts_r = [], []
        for i in range(0, 9):
            s = i / 8.0
            cx = x + lean * s * s
            wd = ww * 0.5 * (1 - s) ** 0.75 * (1 + 0.25 * math.sin(s * 3.1))
            yy = y - s * hh + k * 0.8
            pts_l.append((cx - wd, yy))
            pts_r.append((cx + wd, yy))
        c.poly(pts_l + pts_r[::-1], col)





# ---- cell sets
def D(cx, cy, r):
    return {(x, y) for y in range(int(cy - r - 1), int(cy + r + 2)) for x in range(int(cx - r - 1), int(cx + r + 2)) if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r}


def E(cx, cy, rx, ry):
    return {(x, y) for y in range(int(cy - ry - 1), int(cy + ry + 2)) for x in range(int(cx - rx - 1), int(cx + rx + 2)) if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1}


def PG(pts):
    return _mask(pts)


def Q(f, u0, u1, v0, v1):
    return _mask(f.quad(u0, u1, v0, v1))


def PF(f, lst):
    return _mask(f.poly(lst))


def CAP(p0, p1, r0, r1=None):
    r1 = r0 if r1 is None else r1
    n = max(1, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 0.5))
    out = set()
    for i in range(n + 1):
        t = i / n
        out |= D(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, r0 + (r1 - r0) * t)
    return out


def SW(path, rad, step=0.5):
    """Sweep a disc along a path; rad is a number or fn(t). Returns {cell: t}."""
    pts = resample(path, step)
    out = {}
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        t = i / max(1, n - 1)
        r = rad(t) if callable(rad) else rad
        for cell in D(x, y, r):
            if cell not in out:
                out[cell] = t
    return out


def PLY(pts, r):
    out = set()
    for a, b in zip(pts, pts[1:]):
        out |= CAP(a, b, r)
    return out


# ---- painting: three hard bands
def paint(c, cells, rmp, tones=(1, 2, 3), sb=None):
    """Light band on the upper-left edge, shadow band on the lower-right, base between. tones = (shadow, base, light) indexes into rmp."""
    cells = set(cells)
    if sb is None:
        sb = 2 if len(cells) > 90 else 1
    lo, mid, hi = tones
    for (x, y) in cells:
        if (x - 1, y) not in cells or (x, y - 1) not in cells:
            col = rmp[hi]
        elif (x + 1, y) not in cells or (x, y + 1) not in cells or (sb > 1 and ((x + 2, y) not in cells or (x, y + 2) not in cells)):
            col = rmp[lo]
        else:
            col = rmp[mid]
        c.set(x, y, col)


def fill(c, cells, col):
    for (x, y) in cells:
        c.set(x, y, col)


def cut(c, cells):
    for (x, y) in cells:
        c.set(x, y, CLEAR)


def finish(c, col=INK):
    src = list(c.px)
    w, h = c.w, c.h
    for y in range(h):
        for x in range(w):
            if src[y * w + x][3] == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[ny * w + nx][3] > 0:
                        c.px[y * w + x] = col
                        break
    return c


def seg(c, pts, col, r=0.5):
    fill(c, PLY(pts, r), col)




# ----------------------------------------------------------------------------------------------- weapons
def mjolnir(spec):
    c = Canvas(44, 44)
    f = Fr(6, 38, 45)
    steel, iron, lea, gold = ramp("#9aaac6"), ramp("#4a5470"), ramp("#8a5028"), ramp("#e2b040")
    paint(c, Q(f, -1, 23, -1.9, 1.9), lea)
    for u in (4, 9, 14, 19):
        f.line(c, u, -1.9, u, 1.9, lea[0])
    paint(c, D(*f.pt(-1, 0), 3.0), gold)
    paint(c, Q(f, 20, 23.5, -3, 3), gold)
    paint(c, Q(f, 21, 37, -12, 12), steel)
    for a, b in ((-12, -8.2), (8.2, 12)):
        paint(c, Q(f, 21, 37, a, b), iron)
    for a, b in ((-8.2, -6.4), (6.4, 8.2)):
        fill(c, Q(f, 21, 37, a, b), gold[3])
    glow, glow2 = hexc("#bff4ff"), hexc("#4ab4f0")
    fill(c, Q(f, 24, 34.5, -0.9, 0.9), glow)
    fill(c, PF(f, [(28.5, 0.9), (32.5, 4), (28.5, 5.8)]), glow2)
    # lightning off the striking face
    y0, y1 = hexc("#ffe85a"), hexc("#fff8b8")
    bolt = [(33, 12.5), (35.5, 9), (33.5, 7.5), (38, 3.5)]
    fill(c, PLY(bolt, 1.1), y0)
    fill(c, PLY(bolt[1:3], 0.5), y1)
    return finish(c)


def gungnir(spec):
    c = Canvas(52, 52)
    f = Fr(3, 49, 45)
    gold, blade, red = ramp("#e8b840"), ramp("#d6e6f6"), ramp("#c02838")
    paint(c, Q(f, 0, 41, -1.6, 1.6), gold)
    paint(c, D(*f.pt(-0.5, 0), 2.4), gold)
    for u in range(6, 34, 6):
        f.line(c, u, -1.6, u, 1.6, gold[0])
    paint(c, Q(f, 36, 41, -2.9, 2.9), gold)
    leaf = [(40, 0), (41.5, -4.6), (46, -6.6), (52, -5.8), (58, -3), (64, 0), (58, 3), (52, 5.8), (46, 6.6), (41.5, 4.6)]
    paint(c, PF(f, leaf), blade, tones=(1, 2, 4))
    f.line(c, 42, 0.8, 60, 0.4, blade[1])
    # tassel: gold knot, three red cords
    kx, ky = f.pt(35, 2.8)
    for (dx, ex) in ((-2, -4), (0, 0), (2, 3)):
        fill(c, CAP((kx + dx * 0.4, ky + 2), (kx + ex, ky + 9), 0.9), red[2])
        c.set(int(kx + ex), int(ky + 9), red[1])
    paint(c, D(kx, ky + 0.5, 2.0), gold)
    return finish(c)


def gjallarhorn(spec):
    c = Canvas(46, 40)
    ivory, gold = ramp("#efe0b0"), ramp("#e8b43a")
    path = spline([(4.5, 5.5), (7, 18), (13, 29), (23, 35), (33, 33), (40, 24), (42, 13)], 14)
    cells = SW(path, lambda t: 1.7 + 4.6 * t ** 1.35)
    paint(c, cells, ivory, tones=(1, 2, 4))
    for a, b in ((0.0, 0.07), (0.30, 0.37), (0.60, 0.66), (0.86, 0.93)):
        paint(c, {k for k, t in cells.items() if a <= t <= b}, gold)
    ex, ey = path[-1]
    paint(c, E(ex, ey - 0.5, 6.6, 3.4), gold)
    fill(c, E(ex, ey - 0.3, 4.8, 2.1), hexc("#2a1810"))
    fill(c, E(ex + 0.6, ey - 0.2, 2.6, 1.1), hexc("#120a06"))
    return finish(c)


def freyrs_bow(spec):
    c = Canvas(28, 54)
    wood, bone, fur = ramp("#6fb4d0"), ramp("#f4f6f8"), ramp("#e4e8f0")
    top = [(8, 2), (11, 6), (16, 13), (19, 20), (20.5, 27)]
    bot = [(x, 54 - y) for x, y in top][::-1]
    path = spline(top + bot[1:], 10)
    for y in range(3, 51):
        c.set(7, y, hexc("#e6eef4"))
    paint(c, SW(path, lambda t: 1.6 + 0.9 * math.sin(math.pi * t) ** 0.6), wood)
    for (x, y) in ((8, 2.5), (8, 51.5)):
        paint(c, D(x, y, 2.2), bone)
    fill(c, E(10.5, 9, 0.6, 1.2), wood[0])
    fill(c, E(10.5, 45, 0.6, 1.2), wood[0])
    paint(c, E(21, 27, 3.8, 5.6), fur, tones=(1, 2, 4))
    fill(c, PLY([(19, 24), (23, 26)], 0.5), fur[1])
    fill(c, PLY([(19, 29), (23, 31)], 0.5), fur[1])
    return finish(c)


def draugr_blade(spec):
    c = Canvas(46, 44)
    f = Fr(5, 38, 45)
    iron, rust, bone, dark = ramp("#7a8482"), ramp("#b0602c"), ramp("#eee4c4"), ramp("#3e4448")
    blade = [(11, -5), (33, -5), (36.5, -2.4), (34.2, -0.6), (38.8, 1.6), (36.6, 3.6), (39.4, 6.2), (30, 6.6), (11, 6)]
    cells = PF(f, blade)
    paint(c, cells, iron, tones=(1, 2, 4))
    paint(c, Q(f, 11, 40, 2.6, 7) & cells, rust, tones=(0, 2, 3), sb=1)
    paint(c, Q(f, 14, 17, -5, 3) & cells, rust, tones=(0, 2, 3), sb=1)
    f.line(c, 19, -2.2, 32, -2.2, iron[1])
    for u in (17.5, 24, 30.5):
        cut(c, D(*f.pt(u, 6.9), 1.7))
    paint(c, PF(f, [(9, -6), (11.6, -6), (11.6, 6.8), (9, 6.8)]), dark)
    paint(c, Q(f, 0, 9, -2.2, 2.2), bone)
    for u in (2, 4.5, 7):
        f.line(c, u, -2.2, u + 0.5, 2.2, bone[1])
    paint(c, D(*f.pt(-1.5, 0), 3.0), bone)
    return finish(c)


def staff_of_storms(spec):
    c = Canvas(44, 54)
    wood, cloud, gem = ramp("#7a5638"), ramp("#8794bc"), ramp("#2aa8f0")
    bolt, bolt2 = hexc("#ffe85a"), hexc("#fff8c0")
    path = spline([(8, 52), (11, 44), (11, 36), (16, 29), (19, 23), (22, 19)], 10)
    paint(c, SW(path, lambda t: 1.8 + 0.5 * t), wood)
    for (x, y) in ((11, 40), (15, 30)):
        paint(c, D(x + 1.2, y, 2.2), wood)
    # claw cradling the gem under the cloud
    paint(c, PLY([(21, 22), (14, 17), (14, 12)], 1.2) | PLY([(23, 22), (30, 17), (30, 12)], 1.2), wood)
    puffs = D(12, 9, 5.4) | D(20, 6, 6.4) | D(28, 8, 5.6) | D(33, 11.5, 3.8) | D(8, 12, 3.6) | E(21, 11.5, 13, 4.2)
    paint(c, puffs, cloud, tones=(1, 2, 4))
    for (x, y) in puffs:
        if (x, y + 2) not in puffs and y > 11:
            c.set(x, y, cloud[0])
    z = [(25, 3), (21, 8), (26, 9.5), (22, 14)]
    fill(c, PLY(z, 1.1), bolt)
    fill(c, PLY(z[:2], 0.4), bolt2)
    paint(c, PG([(22, 14.5), (26.5, 19), (22, 26), (17.5, 19)]), gem, tones=(1, 2, 4))
    c.set(20, 18, WHITE)
    return finish(c)


def laevateinn(spec):
    c = Canvas(52, 52)
    f = Fr(7, 45, 45)
    ironr = [hexc("#14080c"), hexc("#2c1018"), hexc("#4a1a24"), hexc("#7a2c30")]
    ironr = ironr + [ironr[3]]
    hot, fl = ramp("#e8501a"), [hexc("#e03a14"), hexc("#ff8a24"), hexc("#ffd860")]
    pl, pr = [], []
    for i in range(0, 42):
        u = 11 + i
        w = 3.2 + 1.5 * math.sin(i * 0.5) - max(0, i - 33) * 0.38
        pl.append((u, -w))
        pr.append((u, w))
    pl.append((54, 0))
    blade = PF(f, pl + pr[::-1])
    paint(c, blade, ironr, tones=(1, 2, 3))
    for (x, y) in blade:
        u = (x + 0.5 - f.ox) * f.d[0] + (y + 0.5 - f.oy) * f.d[1]
        v = (x + 0.5 - f.ox) * f.n[0] + (y + 0.5 - f.oy) * f.n[1]
        if int((u + v * 0.9) // 4) % 2 == 0 and abs(v) < 4.2 and u < 49:
            c.set(x, y, hot[3] if v < -1.5 else hot[2])
    paint(c, PF(f, [(8, -8.5), (12.5, -3.5), (12.5, 3.5), (8, 8.5), (9.5, 0)]), ramp("#6a5470"))
    paint(c, Q(f, 0, 8, -1.8, 1.8), ramp("#8a2020"))
    for u in (2, 4.5):
        f.line(c, u, -1.8, u + 1, 1.8, hexc("#2a0808"))
    paint(c, D(*f.pt(-1.5, 0), 3.0), hot)
    # three short flames riding the upper edge only
    for (u, h, w, ln) in ((24, 8, 5, -3), (33, 9, 6, -3), (41, 6, 4, -3)):
        x, y = f.pt(u, -4.2)
        flame(c, x, y + 1, h, w, ln, fl)
    return finish(c)


def nidhogg_fang(spec):
    c = Canvas(44, 46)
    fangr = [hexc("#050c0b"), hexc("#10241f"), hexc("#1e4a3e"), hexc("#3ab088"), hexc("#b0ffd8")]
    wood, green = ramp("#7a4c2c"), hexc("#5aff6a")
    path = spline([(12, 33), (13, 24), (18, 15), (27, 9), (36, 8), (41, 12)], 10)
    paint(c, SW(path, lambda t: 4.6 * (1 - t) ** 0.8 + 0.6), fangr)
    for (x, y) in ((14, 27), (15.5, 22.5), (19, 17.5)):
        c.set(int(x), int(y), green)
    paint(c, PG([(8, 33), (16, 33), (15.5, 43), (9, 43)]), wood)
    for y in (36, 39, 42):
        c.line(8, y, 16, y - 2, wood[0])
    paint(c, PLY([(7, 32), (4, 28), (6, 24)], 1.5) | PLY([(17, 32), (21, 31), (21, 27)], 1.5), wood)
    paint(c, PLY([(12, 43), (10, 45), (6, 44), (5, 41)], 1.2), wood)
    fill(c, CAP((40.5, 13), (40.5, 18), 0.9), green)
    return finish(c)


def valkyrie_spear(spec):
    c = Canvas(52, 56)
    f = Fr(12, 52, 64)
    gold, white, blade = ramp("#f0d070"), ramp("#e8eefa"), ramp("#fff0c0")
    paint(c, Q(f, 0, 38, -1.7, 1.7), gold)
    paint(c, D(*f.pt(0, 0), 2.4), gold)
    # three broad feathers a side, swept back and outward, each lit on its own so the gaps stay open
    for sgn in (1, -1):
        for k, (ue, ve) in enumerate(((13, 15), (21, 17), (30, 15.5))):
            B = f.pt(33.5, sgn * 1.6)
            T = f.pt(ue, sgn * ve)
            M = f.pt((33.5 + ue) / 2 + 3, sgn * (ve * 0.55 + 1.5))
            cells = SW(spline([B, M, T], 8), lambda t: 0.8 + 2.6 * math.sin(math.pi * min(1, t * 0.95 + 0.05)) ** 0.8)
            paint(c, cells, white, tones=(0, 2, 4), sb=1)
    paint(c, Q(f, 31, 37.5, -2.9, 2.9), gold)
    kite = [(37.5, 0), (40, -4.2), (46, -5.8), (54, 0), (46, 5.8), (40, 4.2)]
    paint(c, PF(f, kite), blade, tones=(1, 2, 4))
    f.line(c, 40, 0, 52, 0, gold[3])
    return finish(c)


def hels_grasp(spec):
    c = Canvas(46, 58)
    bone, flesh = ramp("#e8ecee"), ramp("#d8a090")
    wisp = [hexc("#1a4ad8"), hexc("#2a8aff"), hexc("#7ad4ff")]
    paint(c, CAP((21, 55), (23, 33), 2.3) | D(22, 51, 3.2) | D(22.4, 44, 3.2) | D(22.8, 38, 3.2) | D(21, 55, 3.2), bone)
    back = [((26, 31), (32, 26), (35, 19), (31, 14)), ((24, 30), (28, 22), (29, 14), (25, 10))]
    for pts in back:
        paint(c, PLY(pts, 1.6) | D(*pts[1], 2.1) | D(*pts[2], 2.1), bone)
    flame(c, 22, 26, 22, 9, 1.5, wisp)
    flame(c, 17, 21, 10, 4.5, -3, wisp[:2])
    flame(c, 28, 22, 10, 4.5, 3, wisp[:2])
    paint(c, E(22, 31, 6.4, 3.8), flesh)
    for pts in (((17, 30), (11, 25), (9, 18), (13, 13)), ((19, 29), (16, 21), (17, 14), (21, 11))):
        paint(c, PLY(pts, 1.7) | D(*pts[1], 2.2) | D(*pts[2], 2.2), flesh)
    paint(c, PLY([(17, 33), (11, 34), (8, 30)], 1.5), flesh)
    return finish(c)



# ----------------------------------------------------------------------------------------------- accessories
def raven_charm(spec):
    c = Canvas(30, 34)
    gold, pale, lea = ramp("#d8a244"), ramp("#f2d890"), ramp("#7a4a28")
    ink = [hexc("#05050e"), hexc("#0e0e26"), hexc("#1e1e44"), hexc("#3a3e80"), hexc("#7a82d0")]
    beak = ramp("#f0c030")
    paint(c, PLY([(8, 12), (15, 2)], 0.9) | PLY([(22, 12), (15, 2)], 0.9), lea)
    paint(c, D(15, 21, 11.2), gold)
    paint(c, D(15, 21, 8.4), pale, tones=(1, 2, 4))
    body = E(13.5, 23, 6.6, 4.8) | D(19, 17, 3.7) | D(16.5, 20, 4.2)
    paint(c, body, ink, tones=(1, 2, 3))
    paint(c, PG([(9, 24), (15, 25.5), (5, 32), (2, 29)]), ink, tones=(1, 2, 3))
    paint(c, E(12.5, 23, 4.4, 2.8), ink, tones=(2, 3, 4), sb=1)
    paint(c, PG([(21.5, 15.5), (28.5, 17.5), (21.8, 19)]), beak, tones=(1, 2, 3), sb=1)
    c.set(19, 15, hexc("#ffe060"))
    return finish(c)


def bifrost_boots(spec):
    c = Canvas(38, 32)
    lea, sole, cream, gold = ramp("#c8905a"), ramp("#5a3a20"), ramp("#f4e8c4"), ramp("#e6b840")
    # winged heel: four broad feathers fanned up and back, one band of the rainbow each
    cols = ["#e8383c", "#f4d838", "#4ac85a", "#3a9af0"]
    for k, col in enumerate(cols):
        ang = math.radians(100 + k * 19)
        x0, y0 = 15, 18
        ln = 17 - k * 1.2
        T = (x0 + ln * math.cos(ang), y0 - ln * math.sin(ang))
        M = ((x0 + T[0]) / 2 + 1.5, (y0 + T[1]) / 2 + 0.5)
        cells = SW(spline([(x0, y0), M, T], 8), lambda t: 0.8 + 2.3 * math.sin(math.pi * min(1, t * 0.95 + 0.05)) ** 0.8)
        paint(c, cells, ramp(col), tones=(1, 2, 2), sb=1)
    paint(c, PG([(8, 25), (36, 22), (37, 26), (32, 29.5), (10, 30), (7, 28)]), sole)
    upper = PG([(9, 15), (18, 15), (20, 20), (28, 20.5), (35, 22.5), (35, 25.5), (9, 25.5)])
    paint(c, upper, lea)
    paint(c, Q(Fr(0, 0, 0), 9, 18.5, 15, 17.4), gold)
    seg(c, [(13, 19), (25, 24)], cream[2], 0.6)
    seg(c, [(25, 20.5), (16, 24.5)], cream[3], 0.6)
    paint(c, D(20.5, 22.4, 1.8), gold)
    return finish(c)


def tyrs_shield(spec):
    c = Canvas(34, 34)
    red, iron, cream, gold = ramp("#c04838"), ramp("#6a7488"), ramp("#f4ead0"), ramp("#f0c040")
    rim = D(17, 17, 15.2)
    paint(c, rim, iron, tones=(1, 2, 4))
    face = D(17, 17, 12.6)
    paint(c, face, red)
    for x in (9, 13, 21, 25):
        for y in range(5, 30):
            if (x, y) in face and (x + 1, y) in face and (x - 1, y) in face and (x, y - 1) in face and (x, y + 1) in face:
                c.set(x, y, red[1])
    # the sword, point down, hilt above the boss
    paint(c, PG([(15.5, 11), (18.5, 11), (18.5, 27), (17, 30), (15.5, 27)]), cream, tones=(1, 2, 4), sb=1)
    paint(c, PG([(11, 8), (23, 8), (23, 10.6), (11, 10.6)]), gold, sb=1)
    paint(c, PG([(15.5, 4.5), (18.5, 4.5), (18.5, 8), (15.5, 8)]), ramp("#8a5028"), sb=1)
    paint(c, D(17, 4.2, 1.9), gold, sb=1)
    paint(c, D(17, 18, 4.6), iron, tones=(1, 2, 4))
    c.set(15, 16, WHITE)
    # Fenrir's bite out of the rim
    cut(c, D(30.2, 25, 2.5) | D(27.5, 28.8, 2.3))
    return finish(c)


def heimdalls_eye(spec):
    c = Canvas(30, 28)
    gold, amber, sclera = ramp("#e8b83a"), ramp("#f08a10"), ramp("#f8f0d8")
    band = ["#e8383c", "#f4a62a", "#4ac85a", "#3a8af0"]
    cx, cy = 15, 18
    for k, col in enumerate(band):
        r0 = 14.2 - k * 2.3
        for y in range(0, 28):
            for x in range(0, 30):
                d = math.hypot(x + 0.5 - cx, (y + 0.5 - cy) * 1.0)
                if r0 - 2.3 <= d < r0 and y + 0.5 < cy + 1:
                    c.set(x, y, hexc(col))
    paint(c, PG([(1, 19), (6, 14.5), (15, 12), (24, 14.5), (29, 19), (24, 23.5), (15, 26), (6, 23.5)]), gold, tones=(1, 2, 3))
    fill(c, PG([(5, 19), (9, 16.4), (15, 15.2), (21, 16.4), (25, 19), (21, 21.8), (15, 22.8), (9, 21.8)]), sclera[3])
    paint(c, D(15, 19, 4.4), amber, tones=(1, 2, 3))
    fill(c, {(14, y) for y in range(16, 23)} | {(15, y) for y in range(16, 23)}, hexc("#2a1204"))
    c.set(12, 17, WHITE)
    return finish(c)


def freyrs_totem(spec):
    c = Canvas(36, 32)
    gold, wood, mane, tusk = ramp("#e8b23a"), ramp("#6a4426"), ramp("#a8681c"), ramp("#fff0d0")
    paint(c, PG([(2, 26), (34, 26), (34, 31), (2, 31)]), wood)
    # tail and mane first (behind), then body, legs, head
    paint(c, PLY([(5, 13), (2, 10), (3.5, 7)], 1.2), gold)
    for k in range(6):
        x = 7 + k * 2.9
        top = 6.5 - abs(k - 3.4) * 0.6
        paint(c, PG([(x, 14), (x + 1.6, top), (x + 3.2, 14)]), mane, sb=1)
    for (x0, x1) in ((6, 9.5), (11, 14.5), (19, 22.5), (24, 27.5)):
        paint(c, PG([(x0, 20), (x1, 20), (x1, 26), (x0, 26)]), gold, sb=1)
    paint(c, E(16, 17, 11.5, 7.2), gold)
    paint(c, PG([(22, 10), (28, 11), (34, 18), (33, 23), (25, 24), (21, 17)]), gold)
    paint(c, PG([(24, 10), (26.5, 5.5), (28.5, 11)]), gold, sb=1)
    paint(c, D(33, 19.5, 1.9), ramp("#7a4a1c"), sb=1)
    paint(c, PG([(27, 24), (30.5, 24), (32.5, 18.6), (31, 17.6), (29.6, 20.6)]), tusk, sb=1)
    c.set(28, 15, hexc("#2a1204"))
    return finish(c)


def odins_mantle(spec):
    c = Canvas(34, 36)
    blue, gold, lin, fur = ramp("#2e4aa8"), ramp("#e6b640"), ramp("#10183a"), ramp("#d8d0c0")
    cloak = PG([(11, 2), (23, 2), (26, 6), (30, 14), (33, 32), (28.5, 29), (24, 35), (17, 30), (10, 35), (5.5, 29), (1, 32), (4, 14), (8, 6)])
    paint(c, cloak, blue)
    for x0, x1 in ((9, 5.5), (25, 28.5)):
        seg(c, [(x0, 14), ((x0 + x1) / 2, 24), (x1, 32)], blue[0], 0.8)
    seg(c, [(12, 14), (11, 23), (9, 31)], blue[3], 0.5)
    seg(c, [(22, 14), (23, 23), (25, 31)], blue[3], 0.5)
    paint(c, PG([(15.5, 9), (18.5, 9), (21, 34), (13, 34)]) & cloak, lin, sb=1)
    seg(c, [(15, 10), (12.6, 32)], gold[2], 0.6)
    seg(c, [(19, 10), (21.4, 32)], gold[2], 0.6)
    # fur collar and a bold clasp
    paint(c, PG([(10, 1), (24, 1), (27, 5), (28, 8.5), (6, 8.5), (7, 5)]), fur, tones=(1, 2, 4), sb=1)
    paint(c, D(17, 9.5, 3.4), gold)
    c.set(17, 9, hexc("#e02838"))
    c.set(16, 9, hexc("#e02838"))
    return finish(c)


def fenrirs_fetter(spec):
    c = Canvas(34, 32)
    silk = ramp("#cdd0f0")
    path = spline([(4, 27), (9, 22), (14, 21), (20, 12), (26, 10), (31, 5)], 10)
    cells = SW(path, 2.0)
    paint(c, cells, silk, tones=(1, 2, 4), sb=1)
    pts = resample(path, 1.0)
    for i in range(2, len(pts) - 2, 3):
        x, y = pts[i]
        dx, dy = pts[i + 1][0] - x, pts[i + 1][1] - y
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        for s_ in (-1, 0, 1):
            xx, yy = int(x + nx * s_ * 1.3), int(y + ny * s_ * 1.3)
            if (xx, yy) in cells:
                c.set(xx, yy, silk[1])
    knot = D(16.5, 17, 5.2)
    paint(c, knot, silk, tones=(1, 2, 4))
    seg(c, [(13, 13.5), (20, 20.5)], silk[0], 0.6)
    seg(c, [(20, 13.5), (13, 20.5)], silk[1], 0.6)
    for (x, y, dx) in ((4, 27, -1), (31, 5, 1)):
        for k in (-1, 0, 1):
            seg(c, [(x, y), (x + dx * 1.5 + k * 1.3, y + 3.6)], silk[2], 0.5)
    return finish(c)


def sleipnirs_shoe(spec):
    c = Canvas(30, 32)
    iron, dark, glow = ramp("#9aa4ba"), ramp("#5e6880"), hexc("#7af0ff")
    path = spline([(7, 25), (4.5, 17), (7, 8), (15, 4), (23, 8), (25.5, 17), (23, 25)], 10)
    paint(c, SW(path, 3.5), iron, tones=(1, 2, 4))
    paint(c, PG([(2.5, 24), (10, 24), (10, 29), (2.5, 29)]), dark, sb=1)
    paint(c, PG([(20, 24), (27.5, 24), (27.5, 29), (20, 29)]), dark, sb=1)
    # eight nail holes, four a side, glowing
    for (x, y) in ((4, 21), (4, 15), (6, 9), (10, 6), (19, 6), (23, 9), (25, 15), (25, 21)):
        c.set(x, y, glow)
        c.set(x, y + 1, glow)
    return finish(c)


def acorn_of_ratatoskr(spec):
    c = Canvas(34, 34)
    nut, cap, fur, ring, cream = ramp("#c88a3a"), ramp("#7a5030"), ramp("#e8741c"), ramp("#6a3418"), ramp("#f6ecd0")
    # the tail sweeps up BEHIND the nut and curls over at the top, clear of the body
    tail = spline([(19, 31), (26, 29), (30, 21), (29, 12), (24, 6.5), (19, 5)], 10)
    cells = SW(tail, lambda t: 2.2 + 3.6 * math.sin(math.pi * min(1, t * 0.9 + 0.1)) ** 0.8 - 0.5 * t)
    paint(c, cells, fur)
    for a, b in ((0.30, 0.38), (0.55, 0.63), (0.76, 0.83)):
        paint(c, {k for k, t in cells.items() if a <= t <= b}, ring, tones=(1, 1, 2), sb=1)
    paint(c, {k for k, t in cells.items() if t >= 0.9}, cream, tones=(2, 2, 3), sb=1)
    paint(c, E(11.5, 22.5, 8.2, 9), nut)
    paint(c, PG([(8, 30), (15, 30), (11.5, 33.5)]), nut, sb=1)
    capc = {(x, y) for (x, y) in D(11.5, 16, 9.6) if y <= 17}
    paint(c, capc, cap)
    for x in range(3, 21, 3):
        c.set(x, 17, cap[0])
        c.set(x + 1, 17, cap[0])
    paint(c, PG([(10.5, 4), (13, 4), (13.5, 8), (10, 8)]), ramp("#5a3a1c"), sb=1)
    c.set(7, 21, nut[4])
    c.set(7, 22, nut[4])
    return finish(c)


def muspelheim_core(spec):
    c = Canvas(34, 34)
    crust = [hexc("#0a0608"), hexc("#241216"), hexc("#3e2224"), hexc("#6a4034"), hexc("#8a5a44")]
    lava = [hexc("#c8280c"), hexc("#ff6a14"), hexc("#ffb02c"), hexc("#fff0a0")]
    fl = [hexc("#e03a14"), hexc("#ff8a24"), hexc("#ffd860")]
    flame(c, 13, 10, 13, 7, -3, fl)
    flame(c, 22, 9, 6, 4, 2, fl)
    rock = D(17, 19, 11.5) | D(9.5, 16, 5) | D(24.5, 14.5, 5) | D(25.5, 24, 5) | D(10, 26, 4.5)
    paint(c, rock, crust, tones=(1, 2, 3))
    cr = [[(12, 13), (15, 17), (14, 21), (18, 24), (21, 29)], [(15, 17), (19, 15), (24, 16)], [(18, 24), (24, 22), (28, 25)], [(14, 21), (9, 23)], [(19, 15), (20, 11)]]
    for pl in cr:
        fill(c, PLY(pl, 0.85) & rock, lava[1])
    for pl in cr[:2]:
        fill(c, PLY(pl, 0.3) & rock, lava[2])
    return finish(c)


def hels_gaze(spec):
    c = Canvas(32, 32)
    bone = ramp("#d4ccb8")
    ring = D(16, 17, 13.4) | PG([(10, 6), (13, 0.5), (17, 4)]) | PG([(18, 5), (22, 1), (23.5, 7)])
    paint(c, ring, bone, tones=(1, 2, 4))
    fill(c, D(16, 17, 10.6), hexc("#140e18"))
    eye = D(16, 17, 8.8)
    paint(c, eye, ramp("#f0f6fa"), tones=(1, 2, 4))
    jag = [0, 1, -1, 0, 1, 0, -1, 0, 1, 0, -1, 1, 0, 1, -1, 0, 1, 0]
    for (x, y) in eye:
        if x >= 17 + jag[(y - 8) % len(jag)]:
            c.set(x, y, hexc("#05030a") if x > 20 else hexc("#1a0e14"))
    paint(c, D(13.5, 17, 3.8), ramp("#5aa8d8"), tones=(1, 2, 3))
    fill(c, D(14, 17, 1.7), hexc("#05050a"))
    fill(c, {(19, 16), (20, 16), (21, 16), (20, 15), (20, 17)}, hexc("#e03a2a"))
    c.set(12, 15, WHITE)
    return finish(c)


def nidhogg_heart(spec):
    c = Canvas(34, 36)
    heart, wood, green = [hexc("#1a0610"), hexc("#4a1230"), hexc("#7a2044"), hexc("#a83a5c"), hexc("#d05a7a")], ramp("#6a4a2a"), [hexc("#1a6a2a"), hexc("#34c84a"), hexc("#8aff8a")]
    cells = D(11.5, 15, 7.8) | D(22.5, 15, 7.8) | PG([(4, 17), (30, 17), (17, 32)])
    for y in range(6, 12):
        for x in range(16, 19):
            cells.discard((x, y))
    paint(c, cells, heart, tones=(1, 2, 3))
    paint(c, PLY([(11, 9), (9, 4), (12, 1.5)], 1.7) | PLY([(23, 9), (25, 5), (29, 5), (30, 8)], 1.7), wood)
    paint(c, PLY([(4, 13), (11, 20), (22, 22), (30, 16)], 1.6) | PLY([(7, 21), (14, 26), (20, 27), (26, 23)], 1.4), wood)
    for pl in (((9, 13), (13, 12), (16, 15)), ((25, 11), (22, 14), (24, 18))):
        fill(c, PLY(pl, 0.55) & cells, green[1])
    for (x, y, l) in ((17, 31, 3), (12, 27, 3)):
        fill(c, CAP((x, y), (x, y + l), 0.9), green[1])
        c.set(x, y + l + 1, green[2])
    return finish(c)


ITEMS = {
    "mjolnir": mjolnir, "gungnir": gungnir, "gjallarhorn": gjallarhorn, "freyrs_bow": freyrs_bow, "draugr_blade": draugr_blade,
    "staff_of_storms": staff_of_storms, "laevateinn": laevateinn, "nidhogg_fang": nidhogg_fang, "valkyrie_spear": valkyrie_spear, "hels_grasp": hels_grasp,
    "raven_charm": raven_charm, "bifrost_boots": bifrost_boots, "tyrs_shield": tyrs_shield, "heimdalls_eye": heimdalls_eye, "freyrs_totem": freyrs_totem,
    "odins_mantle": odins_mantle, "fenrirs_fetter": fenrirs_fetter, "sleipnirs_shoe": sleipnirs_shoe, "acorn_of_ratatoskr": acorn_of_ratatoskr,
    "muspelheim_core": muspelheim_core, "hels_gaze": hels_gaze, "nidhogg_heart": nidhogg_heart,
}
