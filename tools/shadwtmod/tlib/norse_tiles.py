"""norse_tiles: Norse tiles (16x16 seamless) and projectiles for the Asgard mod. See tlib/norse_reg.py.

Tiles are drawn per pixel from a PERIODIC unit (every coordinate is taken mod 16), so they tile by construction (sprite-lessons L29);
shapes are lit from the upper left (L28/L33), hue-shifted ramps, no speckle (L42). Projectiles are drawn from primitives (L27) at
14-40 px, facing right, with a bright core and one outline-breaker."""
import math
from .psprite import Canvas, hexc
from . import art

N = 16


def R(base):
    return art.ramp(base)


def _wrap(v, c=N):
    return ((v + c / 2) % c) - c / 2


def tile_canvas():
    return Canvas(N, N)


def vor(c, centres, fn):
    """Periodic Voronoi: for each pixel call fn(x, y, idx, dx, dy, edge) where dx,dy is the offset from the nearest centre and edge is True on
    the cell's lower/right boundary pixel (a 1 px seam)."""
    def nearest(x, y):
        best, bi = 1e9, -1
        for i, (cx, cy, sx, sy) in enumerate(centres):
            dx, dy = _wrap(x + 0.5 - cx), _wrap(y + 0.5 - cy)
            d = (dx / sx) ** 2 + (dy / sy) ** 2
            if d < best:
                best, bi = d, i
        return bi
    for y in range(N):
        for x in range(N):
            i = nearest(x, y)
            cx, cy, sx, sy = centres[i]
            edge = nearest((x + 1) % N, y) != i or nearest(x, (y + 1) % N) != i
            fn(x, y, i, _wrap(x + 0.5 - cx), _wrap(y + 0.5 - cy), edge)


# ---------------------------------------------------------------- tiles
def rune_stone_brick():
    c = tile_canvas()
    st = R("#6c7488")          # cool blue-grey
    mort = R("#2c3040")
    jit = [(0, 0), (1, 0), (0, 1), (1, 1)]
    # courses of 8 rows; bricks 8 wide, second course offset by 4 (L29)
    for course in range(2):
        for k in range(2):
            x0 = k * 8 + course * 4
            y0 = course * 8
            tone = [2, 1, 2, 3][course * 2 + k] if False else [2, 2, 1, 2][course * 2 + k]
            for yy in range(8):
                for xx in range(8):
                    x, y = (x0 + xx) % N, y0 + yy
                    if xx == 7 or yy == 7:
                        col = mort[1] if (xx == 7 and yy == 7) else mort[0]
                        if yy == 7:
                            col = mort[0]
                        elif xx == 7:
                            col = mort[0]
                    elif yy == 0 or xx == 0:
                        col = st[min(4, tone + 2)] if yy == 0 else st[tone + 1]
                    elif yy == 6 or xx == 6:
                        col = st[max(0, tone - 1)]
                    else:
                        col = st[tone]
                    c.set(x, y, col)
    # a chipped corner on one brick and a hairline crack on another
    c.set(6, 1, st[1]); c.set(5, 1, st[2])
    for p in ((12, 10), (12, 11), (11, 12)):
        c.set(*p, st[0])
    # worn rune (Thurisaz) on the first brick: faint lighter strokes, one stroke chipped away
    rn = hexc("#b8c4dc")
    rd = st[0]
    for yy in range(2, 6):
        c.set(3, yy, rn)
    c.set(4, 3, rn); c.set(5, 4, rn); c.set(4, 5, rn)
    c.set(3, 5, rd)              # worn
    for yy in range(2, 6):
        c.set(2, yy, rd)         # carved shadow beside the stave
    return c


def valhalla_gold():
    c = tile_canvas()
    gd = R("#e2b230")
    sl = R("#38405a")           # blue slate field
    # field
    for y in range(N):
        for x in range(N):
            c.set(x, y, sl[1] if 3 <= y <= 12 else sl[0])
    for x in range(N):
        c.set(x, 3, sl[0]); c.set(x, 12, sl[2])
    # gold trim top (rows 0-2) and bottom (rows 13-15): bevelled bars
    for x in range(N):
        c.set(x, 0, gd[3]); c.set(x, 1, gd[2]); c.set(x, 2, gd[1])
        c.set(x, 13, gd[3]); c.set(x, 14, gd[2]); c.set(x, 15, gd[0])
    for x in range(1, N, 4):    # studs on the trim
        c.set(x, 1, gd[4])
    # braided knotwork: two strands, period 16, over/under at the crossings
    def yc(x, ph):
        return 7.5 + 2.6 * math.sin(2 * math.pi * x / N + ph)
    def strand(ph, xs, outline):
        for x in xs:
            xm = x % N
            a, b = yc(x - 0.5, ph), yc(x + 0.5, ph)
            lo, hi = int(math.floor(min(a, b) - 0.5)), int(math.floor(max(a, b) + 0.5))
            top = lo
            for y in range(lo, hi + 2):
                pass
            ys = list(range(lo, hi + 2))
            ys = ys[:max(2, len(ys))]
            for i, y in enumerate(ys[:max(2, hi - lo + 2)]):
                col = gd[3] if i == 0 else gd[2] if i < len(ys) - 1 else gd[1]
                c.set(xm, y, col)
            if outline:
                c.set(xm, ys[0] - 1, sl[0]); c.set(xm, ys[-1] + 1 if len(ys) else 0, sl[0])
    strand(0, range(N), False)
    strand(math.pi, range(N), False)
    strand(0, list(range(-2, 3)), True)          # strand A over at x = 0
    strand(math.pi, list(range(6, 11)), True)    # strand B over at x = 8
    # lit gold rim pixel on each strand's upper-left run
    return c


def carved_rune():
    c = tile_canvas()
    fld = R("#46564f")
    rib = R("#7a9a84")
    A = (8.0, 8.0)
    ra = 6.4
    hw = 1.35
    th = math.degrees(math.asin(2.26 / ra))
    angs = []
    for base in (45, 135, 225, 315):
        angs += [base - th, base + th]
    angs.sort()
    pts = [(A[0] + ra * math.cos(math.radians(a)), A[1] + ra * math.sin(math.radians(a))) for a in angs]
    def band(d, r, w):
        return abs(d - r) <= w
    for y in range(N):
        for x in range(N):
            px_, py_ = x + 0.5, y + 0.5
            ax, ay = _wrap(px_ - A[0]), _wrap(py_ - A[1])
            bx, by = _wrap(px_), _wrap(py_)
            da, db = math.hypot(ax, ay), math.hypot(bx, by)
            ina, inb = band(da, ra, hw), band(db, ra, hw)
            ea, eb = band(da, ra, hw + 1.0), band(db, ra, hw + 1.0)
            # nearest crossing decides which ribbon is over
            k = min(range(8), key=lambda i: math.hypot(_wrap(px_ - pts[i][0]), _wrap(py_ - pts[i][1])))
            kd = math.hypot(_wrap(px_ - pts[k][0]), _wrap(py_ - pts[k][1]))
            over = "A" if k % 2 == 0 else "B"
            col = fld[1]
            who = None
            if ina and inb:
                who = over
            elif ina:
                who = "A" if not (kd < 3.4 and over == "B" and eb) else None
            elif inb:
                who = "B" if not (kd < 3.4 and over == "A" and ea) else None
            if who:
                dx, dy, d, r = (ax, ay, da, ra) if who == "A" else (bx, by, db, ra)
                nx, ny = dx / (d or 1), dy / (d or 1)
                lit = -(nx * -0.6 + ny * -0.8)
                v = 2 + (1 if lit > 0.45 else 0) - (1 if lit < -0.35 else 0)
                col = rib[max(0, min(4, v))]
            elif (ea and not ina) or (eb and not inb):
                col = fld[0]
            elif ina or inb:
                col = fld[0]
            c.set(x, y, col)
    for p, t in (((7, 7), 3), ((8, 7), 2), ((7, 8), 2), ((8, 8), 1)):
        c.set(p[0], p[1], rib[t])
    return c


def asgard_timber():
    c = tile_canvas()
    wd = R("#a06c34")
    for board in range(2):
        y0 = board * 8
        joint = 0 if board == 0 else 8
        for yy in range(8):
            for xx in range(N):
                x, y = xx, y0 + yy
                if yy == 7:
                    col = wd[0]
                elif yy == 0:
                    col = wd[3]
                elif yy == 6:
                    col = wd[1]
                else:
                    col = wd[2]
                c.set(x, y, col)
        # grain: two long wavy streaks (periodic)
        for xx in range(N):
            g1 = 2 + int(round(0.9 * math.sin(2 * math.pi * (xx + board * 5) / N)))
            c.set(xx, y0 + g1, wd[1])
            if (xx + board * 3) % 8 < 5:
                g2 = 4 + int(round(0.9 * math.sin(2 * math.pi * (xx + 3 + board * 7) / N + 1.5)))
                c.set(xx, y0 + g2, wd[3] if (xx + board) % 4 == 0 else wd[1])
        # end joint (a butt joint between two planks) and a pair of pegs beside it
        for yy in range(8):
            c.set(joint % N, y0 + yy, wd[0])
            if 0 < yy < 7:
                c.set((joint + 1) % N, y0 + yy, wd[3] if yy < 6 else wd[2])
        for px in (joint + 3, joint + 12):
            px %= N
            c.set(px, y0 + 3, wd[0]); c.set((px + 1) % N, y0 + 3, wd[1])
            c.set(px, y0 + 4, wd[1]); c.set((px + 1) % N, y0 + 4, wd[3])
    return c


def asgard_shingle():
    c = tile_canvas()
    sc = R("#2c7a70")           # verdigris dragon scale
    ed = R("#e0b048")           # bronze edge-light
    for y in range(N):
        for x in range(N):
            for y0 in (-4, 0, 4, 8, 12):          # upper scales overlay lower ones: smallest y0 wins
                k = (y0 // 4) % 2
                u = (x + 0.5 - 4 * k) % 8
                t = y - y0
                if not (0 <= t < 8):
                    continue
                dd = 0.0 if t < 4 else math.hypot(u - 4.0, t + 0.5 - 4.0)
                if dd <= 4.0:
                    break
            # tone: a scale darkens where the one above overlaps it and lightens toward its belly
            v = 1 + (1 if t >= 2 else 0) + (1 if t >= 4 and dd < 2.6 else 0)
            if t < 2:
                v = 0
            if u < 2.2 and t >= 2:
                v += 1
            if u > 6.2:
                v -= 1
            col = sc[max(0, min(4, v))]
            if t >= 4 and dd > 3.1:                 # rim of the arc
                lit = (u < 4.0 and t < 7)
                col = sc[0] if not lit else sc[1]
            elif t >= 4 and dd > 2.2 and u < 3.6 and t < 7:
                col = ed[3] if t < 6 else ed[2]      # bronze light on the upper-left rim only
            c.set(x, y, col)
    return c


def rune_moss():
    c = tile_canvas()
    st = R("#6a6e82")
    mo = R("#4f8f34")
    centres = [(3.5, 3.5, 4.4, 3.8), (11.5, 4.5, 4.4, 4.0), (0.0, 11.5, 4.6, 4.2), (8.0, 12.0, 4.4, 3.8)]
    def f(x, y, i, dx, dy, edge):
        sx, sy = centres[i][2], centres[i][3]
        nx, ny = dx / sx, dy / sy
        lit = -(nx * -0.6 + ny * -0.8)          # +1 on the upper-left
        v = 2 + (1 if lit > 0.35 else 0) - (1 if lit < -0.45 else 0)
        col = st[max(0, min(4, v))]
        if edge:
            col = st[0]
        # moss cap: covers the upper part of each lump with a ragged lower edge
        rag = (1 if (x * 7 + i * 3) % 5 < 2 else 0) + (1 if (x + i) % 3 == 0 else 0)
        if ny < -0.25 + 0.18 * rag - 0.1 and not edge:
            mv = 2 + (1 if lit > 0.3 else 0) - (1 if lit < -0.1 else 0)
            col = mo[max(0, min(4, mv))]
        if edge and ny < -0.2:
            col = mo[0]
        c.set(x, y, col)
    vor(c, centres, f)
    # tiny rune glowing on the lower-right lump (Fehu-like): pale teal
    g = hexc("#9fe8d8")
    for p in ((10, 11), (10, 12), (10, 13), (11, 11), (11, 12)):
        c.set(*p, g)
    c.set(9, 12, st[0])
    # a tuft hanging over the seam
    c.set(3, 8, mo[1]); c.set(8, 8, mo[1]);
    return c


def yggdrasil_bark():
    c = tile_canvas()
    bk = R("#6a4a58")           # dark plum-brown bark (shadows go violet)
    gd = R("#f2c446")
    # four vertical ridges (groove, lit edge, two body, shade edge); each ridge steps one pixel sideways over a band: a crack, not a wobble
    steps = {0: (4, 10), 1: (9, 15), 2: (2, 8), 3: (11, 16)}
    for k in range(4):
        body = 2 if k % 2 == 0 else 1
        for y in range(N):
            sh = 1 if steps[k][0] <= y < steps[k][1] else 0
            x0 = 4 * k + sh
            c.set(x0 % N, y, bk[0])
            c.set((x0 + 1) % N, y, bk[3] if k % 2 == 0 else bk[2])
            c.set((x0 + 2) % N, y, bk[body])
            c.set((x0 + 3) % N, y, bk[max(0, body - 1)])
            if sh:
                c.set((x0 - 1) % N, y, bk[0])
    # fill any gap a step opens with groove colour
    # golden rune veins in two grooves: a continuous stave with notches, broken into runes
    for k, spans in ((1, ((1, 5), (8, 12))), (3, ((0, 3), (6, 10), (13, 15)))):
        for (y0, y1) in spans:
            for y in range(y0, y1 + 1):
                sh = 1 if steps[k][0] <= y < steps[k][1] else 0
                x = (4 * k + sh) % N
                c.set(x, y, gd[3] if (y - y0) % 2 == 0 else gd[2])
            y = (y0 + y1) // 2
            sh = 1 if steps[k][0] <= y < steps[k][1] else 0
            c.set((4 * k + sh - 1) % N, y - 1, gd[1]) if False else None
    return c


def world_tree_leaves():
    c = tile_canvas()
    lf = R("#e0a828")
    for yy in range(N):
        for xx in range(N):
            c.set(xx, yy, lf[0])
    # overlapping lit lumps, painted back to front (L28), periodic by wrapping every centre
    lumps = [(3, 3, 4.2), (12, 2, 3.8), (8, 7, 4.6), (1, 10, 4.0), (14, 9, 4.2), (6, 14, 4.0), (11, 14, 3.6), (4, 7, 3.0)]
    for (cx, cy, r) in lumps:
        for y in range(N):
            for x in range(N):
                dx, dy = _wrap(x + 0.5 - cx), _wrap(y + 0.5 - cy)
                d = math.hypot(dx, dy)
                if d <= r:
                    nx, ny = dx / r, dy / r
                    lit = -(nx * -0.6 + ny * -0.8)
                    v = 2 + (1 if lit > 0.25 else 0) + (1 if lit > 0.75 else 0) - (1 if lit < -0.2 else 0)
                    if d > r - 1.0 and lit < -0.1:
                        v = 0
                    c.set(x, y, lf[max(0, min(4, v))])
    # a few leaf-vein glints and a green-gold leaf for variety
    return c


def hel_stone():
    c = tile_canvas()
    bs = R("#2a2e44")
    fr = hexc("#c4ecff")
    fr2 = hexc("#6aa8d8")
    centres = [(4.0, 4.0, 5.0, 4.2), (12.0, 8.0, 4.6, 5.2), (4.5, 12.5, 5.0, 4.0)]
    def f(x, y, i, dx, dy, edge):
        sx, sy = centres[i][2], centres[i][3]
        lit = -((dx / sx) * -0.6 + (dy / sy) * -0.8)
        v = 1 + (1 if lit > 0.45 else 0) - (1 if lit < -0.5 else 0)
        c.set(x, y, bs[max(0, min(4, v))] if not edge else bs[0])
    vor(c, centres, f)
    # frost cracks: one main fissure (period 16 on x) and a fork that exits the bottom and re-enters the top
    def poly(pts, col, shade):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(abs(x1 - x0), abs(y1 - y0), 1)
            for i in range(n + 1):
                x = int(round(x0 + (x1 - x0) * i / n)) % N
                y = int(round(y0 + (y1 - y0) * i / n)) % N
                c.set(x, y, col)
                if shade is not None and c.get(x, (y + 1) % N) != col:
                    c.set(x, (y + 1) % N, shade)
    poly([(0, 6), (3, 8), (6, 7), (9, 10), (12, 9), (16, 6)], fr, fr2)
    poly([(9, 10), (9, 13), (11, 16), (11, 18), (9, 20), (8, 21)], fr2, None)
    poly([(6, 7), (5, 4), (3, 3)], fr2, None)
    # frost glints
    for p in ((13, 3), (2, 13), (14, 12)):
        c.set(*p, fr)
    return c


TILES = {
    "rune_stone_brick": rune_stone_brick, "valhalla_gold": valhalla_gold, "carved_rune": carved_rune,
    "asgard_timber": asgard_timber, "asgard_shingle": asgard_shingle, "rune_moss": rune_moss,
    "yggdrasil_bark": yggdrasil_bark, "world_tree_leaves": world_tree_leaves, "hel_stone": hel_stone,
}

# ---------------------------------------------------------------- projectiles (facing right)
def _fill(c, test, colfn):
    for y in range(c.h):
        for x in range(c.w):
            r = test(x + 0.5, y + 0.5)
            if r is not None:
                c.set(x, y, colfn(x, y, r))


def _poly_dist(pts, x, y):
    """Distance from (x, y) to a polyline."""
    best = 1e9
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        L = dx * dx + dy * dy or 1.0
        t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L))
        best = min(best, math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)))
    return best


def thor_bolt(spec=None):
    c = Canvas(36, 20)
    deep, mid, hi = R("#2a5cd8"), R("#58b0ff"), hexc("#ffffff")
    main = [(1, 14), (9, 8), (13, 12), (20, 5), (24, 10), (34, 8)]
    fork = [(13, 12), (16, 16), (14, 18), (20, 19)]
    fork2 = [(20, 5), (22, 1), (28, 2)]
    def layer(r, col):
        for pl in (main, fork, fork2):
            for y in range(c.h):
                for x in range(c.w):
                    rr = r if pl is main else r * 0.8
                    if _poly_dist(pl, x + 0.5, y + 0.5) <= rr:
                        c.set(x, y, col)
    layer(1.7, deep[2])
    layer(1.2, mid[3])
    layer(0.55, hi)
    # the bolt is a zig-zag: thick at the head, thin at the tail
    c.set(33, 6, hi); c.set(34, 7, hi)
    art.outline_sel(c, 0.22)
    for p in ((4, 3), (28, 15), (10, 3)):
        c.set(*p, mid[4])      # spark off the bolt: breaks the outline
    return c


def fenrir_howl(spec=None):
    c = Canvas(40, 28)
    tl = R("#2ab4a6")
    pale = hexc("#d8fff4")
    # wolf head at the left, facing right: tall ears, long muzzle, open jaws (the howl leaves the mouth)
    head = [(0, 14), (1, 6), (3, 0), (7, 5), (10, 3), (11, 8), (16, 9), (21, 12), (21, 14), (13, 15), (10, 18), (5, 21), (0, 21)]
    art.lit_cells(c, art._mask(head), tl)
    jaw = [(6, 17), (13, 17), (20, 18), (14, 22), (7, 23)]
    art.lit_cells(c, art._mask(jaw), tl, flat=True)
    c.line(13, 15, 21, 14, tl[0])                       # mouth line
    for p in ((15, 16), (18, 15), (17, 17), (19, 17)):
        c.set(*p, pale)                                  # fangs
    c.set(4, 4, tl[1]); c.set(3, 3, tl[1]); c.set(10, 5, tl[1])   # inner ears
    c.set(9, 9, pale); c.set(10, 9, pale); c.set(11, 10, pale); c.set(8, 8, tl[0])   # angry eye
    c.set(20, 12, tl[0]); c.set(21, 12, tl[0])            # nose
    for p in ((2, 12), (3, 13), (3, 15), (2, 16)):
        c.set(*p, tl[3])                                 # ruff highlights
    # two crescent shockwaves, open to the left (convex forward), with a gap between them
    for (cx, cy, r_out, r_in, ox) in ((29.0, 14.0, 8.5, 6.0, 3.5), (37.0, 14.0, 10.5, 8.5, 2.5)):
        for y in range(c.h):
            for x in range(c.w):
                po = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                pi_ = math.hypot(x + 0.5 - (cx - ox), y + 0.5 - cy)
                if po <= r_out and pi_ > r_in:
                    edge = po > r_out - 1.4
                    c.set(x, y, tl[3] if edge and y < cy else tl[2] if edge else tl[1] if po > r_out - 3 else tl[0])
    art.outline_sel(c, 0.25)
    for y in range(c.h):
        for x in range(c.w):
            if c.get(x, y)[3] and c.get(x + 1, y)[3] == 0 and c.get(x, y) in (tl[3], tl[2]) and x > 28:
                c.set(x, y, pale)
    return c


def frost_shard(spec=None):
    c = Canvas(26, 14)
    ic = R("#6cc4f4")
    # long hexagonal crystal pointing right: lit upper facet, shaded lower facet, white core line
    c.poly([(1, 7), (6, 2), (20, 3), (25, 7), (20, 11), (6, 12)], ic[2])
    art.lit_poly(c, [(1, 7), (6, 2), (20, 3), (25, 7), (20, 11), (6, 12)], ic)
    c.poly([(6, 3), (20, 4), (24, 7), (4, 7)], ic[3])
    c.poly([(5, 8), (24, 8), (20, 11), (6, 11)], ic[1])
    c.line(6, 7, 23, 7, hexc("#f0fcff"))
    for p in ((8, 4), (9, 4), (14, 5)):
        c.set(*p, hexc("#ffffff"))
    art.outline_sel(c, 0.22)
    # two small shards trailing behind the crystal: the outline-breaker
    for (cx, cy) in ((2, 2), (1, 12)):
        c.poly([(cx - 1, cy), (cx + 3, cy - 1), (cx + 2, cy + 1)], ic[3])
        c.set(cx + 1, cy, hexc("#ffffff"))
    return c


def fenrir_rock(spec=None):
    c = Canvas(24, 22)
    st = R("#8a7a74")
    pts = [(3, 10), (5, 4), (11, 1), (17, 3), (21, 8), (20, 15), (15, 20), (8, 20), (3, 16)]
    art.lit_poly(c, pts, st)
    # facets: a lit plane at the upper left, a cleft, a dark chip
    c.poly([(5, 5), (11, 2), (14, 5), (9, 9), (5, 9)], st[3])
    c.poly([(10, 9), (14, 5), (20, 9), (19, 15), (12, 14)], st[2])
    c.poly([(8, 14), (12, 14), (14, 19), (8, 19), (4, 16)], st[1])
    for (a, b) in (((9, 9), (12, 14)), ((12, 14), (14, 19)), ((14, 5), (9, 9))):
        c.line(a[0], a[1], b[0], b[1], st[0])
    c.set(7, 4, hexc("#f2ece8")); c.set(8, 4, hexc("#f2ece8"))
    art.outline_sel(c, 0.25)
    # flying chips behind the boulder
    for (x, y, s) in ((1, 4, 2), (0, 16, 2), (22, 2, 1)):
        c.rect(x, y, x + s - 1, y + 1, st[2])
        c.set(x, y, st[3])
    return c


def nidhogg_venom(spec=None):
    c = Canvas(30, 22)
    gr = R("#58d020")
    # tail tapering to the left, glob, then drips below
    body = [(1, 9), (8, 6), (14, 2), (21, 3), (26, 8), (26, 14), (21, 18), (14, 18), (9, 14)]
    cells = art._mask(body)
    # the bite: a scalloped notch out of the upper right edge (two tooth marks)
    for (bx, by, br) in ((17.0, 3.0, 2.9), (22.0, 3.5, 2.9), (26.0, 8.0, 2.2)):
        cells = {p for p in cells if math.hypot(p[0] + 0.5 - bx, p[1] + 0.5 - by) > br}
    art.lit_cells(c, cells, gr)
    # drips hanging from the underside, one falling free
    for (x, ytop, ln) in ((15, 18, 3),):
        for i in range(ln):
            c.set(x, ytop + i, gr[2]); c.set(x + 1, ytop + i, gr[1])
        c.set(x, ytop + ln, gr[3]); c.set(x + 1, ytop + ln, gr[2])
    c.set(10, 20, gr[3]); c.set(10, 21, gr[2])     # detached droplet
    # glossy highlight and a bright toxic core
    c.poly([(12, 6), (17, 5), (18, 7), (13, 9)], gr[4])
    c.rect(15, 11, 19, 13, hexc("#d8ff70"))
    art.outline_sel(c, 0.22)
    return c


def surtr_flame(spec=None):
    c = Canvas(38, 24)
    def draw(k, col):
        hc = (27.0, 12.0)
        c_r = 8.5 * k
        tongues = [
            [(hc[0], 12), (18, 10), (10, 12), (1, 9)],
            [(hc[0], 9), (19, 5), (13, 6), (7, 2)],
            [(hc[0], 15), (19, 18), (12, 19), (5, 22)],
            [(hc[0], 12), (20, 13), (14, 15), (9, 14)],
        ]
        for y in range(c.h):
            for x in range(c.w):
                px_, py_ = x + 0.5, y + 0.5
                hit = math.hypot(px_ - hc[0], py_ - hc[1]) <= c_r
                if not hit:
                    for pl in tongues:
                        # radius tapers from the head to the tail tip
                        best = None
                        for (x0, y0), (x1, y1) in zip(pl, pl[1:]):
                            pass
                        d = _poly_dist(pl, px_, py_)
                        t = 1.0 - max(0.0, min(1.0, (hc[0] - px_) / (hc[0] - pl[-1][0])))
                        rad = (1.0 + 4.6 * t) * k
                        if d <= rad:
                            hit = True
                            break
                if hit:
                    c.set(x, y, col)
    draw(1.0, hexc("#b0200c"))
    draw(0.80, hexc("#ff5a14"))
    draw(0.56, hexc("#ffaa22"))
    draw(0.30, hexc("#fff0a0"))
    # head core
    c.disc(28, 11, 2, hexc("#ffffe0"))
    art.outline_sel(c, 0.18)
    for p in ((5, 5), (3, 15), (11, 1)):
        c.set(*p, hexc("#ffc040"))   # embers
    return c


def hel_wisp(spec=None):
    c = Canvas(28, 24)
    fl = R("#58a8f0")
    bone = R("#e8e4d4")
    # ghost-flame: skull in front, tongues rising and trailing left
    def flame(k, col):
        hc = (18.0, 13.0)
        tongues = [[(18, 13), (12, 13), (7, 15), (1, 12)], [(16, 8), (13, 4), (15, 0)], [(21, 8), (22, 3), (26, 1)], [(16, 17), (11, 20), (5, 23)]]
        for y in range(c.h):
            for x in range(c.w):
                px_, py_ = x + 0.5, y + 0.5
                hit = math.hypot(px_ - hc[0], (py_ - hc[1]) * 0.95) <= 8.0 * k
                if not hit:
                    for pl in tongues:
                        d = _poly_dist(pl, px_, py_)
                        t = 1.0 - min(1.0, math.hypot(px_ - pl[0][0], py_ - pl[0][1]) / 17.0)
                        if d <= (0.8 + 4.0 * t) * k:
                            hit = True
                            break
                if hit:
                    c.set(x, y, col)
    flame(1.0, fl[2])
    flame(0.8, fl[3])
    # skull: cranium and jaw
    c.disc(18, 12, 5.6, bone[3])
    c.rect(14, 15, 21, 18, bone[3])
    c.rect(15, 18, 20, 18, bone[2])
    for (x, y) in ((13, 9), (13, 10), (14, 8)):
        c.set(x, y, bone[4])
    # face: sockets, nose, teeth
    c.rect(14, 10, 16, 12, hexc("#0c1a3c")); c.rect(19, 10, 21, 12, hexc("#0c1a3c"))
    c.set(15, 11, hexc("#7ad8ff")); c.set(20, 11, hexc("#7ad8ff"))
    c.set(17, 13, bone[0]); c.set(18, 13, bone[0])
    for x in (15, 17, 19):
        c.set(x, 17, bone[0])
    c.set(21, 14, bone[1]); c.set(21, 15, bone[1]); c.set(20, 18, bone[1])
    art.outline_sel(c, 0.22)
    return c


PROJ = {
    "thor_bolt": thor_bolt, "fenrir_howl": fenrir_howl, "frost_shard": frost_shard, "fenrir_rock": fenrir_rock,
    "nidhogg_venom": nidhogg_venom, "surtr_flame": surtr_flame, "hel_wisp": hel_wisp,
}
