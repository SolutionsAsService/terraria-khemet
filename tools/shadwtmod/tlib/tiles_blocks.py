"""tiles_blocks: the custom building blocks for the structures (16x16 seamless tiles, periodic, lit from the upper left; see norse_tiles.py for the rules).
Registered through norse_reg.TILES; content uses "pattern": "n:auto" and the tile id's snake_case as the key.

Every tile is drawn from a periodic unit: all coordinates are taken mod 16, so a 3x3 render has no seam by construction.
Colours are explicit hue-shifted ramps (warm light, cool shadow); texture is deliberate (rivets, strokes, clusters), never random noise."""
from .psprite import Canvas, hexc
from . import norse_tiles

N = 16


def _p(**kw):
    return {k: hexc(v) for k, v in kw.items()}


def _put(c, x, y, col):
    c.set(x % N, y % N, col)


def _stamp(c, rows, pal, x0, y0):
    """Draw an ASCII template (rows of letters, '.' = skip) at x0,y0, wrapping mod 16."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                _put(c, x0 + i, y0 + j, pal[ch])


def verdigris_bronze():
    c = Canvas(N, N)
    pal = _p(d="#26352f", B="#d29a58", b="#a26a36", s="#6e4628", g="#86d6b8", v="#3f9a8a", w="#2a6a68", r="#f0c884", q="#1f4a48")
    plate = ["BBBBBBBd",
             "Brbbvvrd",
             "Bbbvvvvd",
             "Bbvgvvwd",
             "Bvvvvwwd",
             "Bvvvwwwd",
             "Brvvwwrd",
             "dsswwwqd"]
    for band, off in ((0, 0), (1, 4)):
        for k in range(2):
            _stamp(c, plate, pal, off + k * 8, band * 8)
    return c


def longship_plank():
    c = Canvas(N, N)
    pal = _p(L="#b27c40", H="#9a6836", M="#7e5028", G="#643e20", D="#34200f", J="#2a180c", i="#b4b8bc", k="#40444e", W="#d6a45c")
    joins = (3, 11, 3, 11)
    for s in range(4):
        y0 = s * 4
        j = joins[s]
        for x in range(N):
            _put(c, x, y0, pal["L"])        # lit upper edge of the strake
            _put(c, x, y0 + 1, pal["H"])
            _put(c, x, y0 + 2, pal["M"])
            _put(c, x, y0 + 3, pal["D"])    # tarred shadow under the overlap
        # grain: 1px lines, different run per strake
        gx = (5 + s * 5) % N
        for t in range(4):
            _put(c, gx + t, y0 + 1, pal["M"])
        gx2 = (gx + 8) % N
        for t in range(3):
            _put(c, gx2 + t, y0 + 2, pal["G"])
        _put(c, gx2 + 4, y0, pal["W"]); _put(c, gx2 + 5, y0, pal["W"])
        # plank end join (vertical seam) with rivets either side
        for yy in (1, 2):
            _put(c, j, y0 + yy, pal["J"])
        _put(c, j - 1, y0 + 1, pal["G"])
        for rx in (j - 2, j + 2):
            _put(c, rx, y0 + 1, pal["i"])
            _put(c, rx + 1, y0 + 2, pal["k"])
    return c


def sail_cloth():
    c = Canvas(N, N)
    pal = _p(h="#f4ecd2", l="#e6dcb8", b="#d4c9a4", s="#b2aca4", t="#8c8272", f="#fbf6e4", c="#c2bcb0", z="#a09e9c")
    for y in range(N):
        for x in range(N):
            horiz = ((x // 2) + (y // 2)) % 2 == 0
            u, v = (x % 2, y % 2) if horiz else (y % 2, x % 2)   # u along the thread, v across it
            if v == 0:
                col = pal["h"] if u == 0 else pal["l"]
            else:
                col = pal["b"] if u == 0 else pal["s"]
            c.set(x, y, col)
    # a flat-felled seam across the tile: lit fold edge, cool shadow, then the stitch line
    for x in range(N):
        c.set(x, 6, pal["f"])
        c.set(x, 7, pal["l"])
        c.set(x, 8, pal["c"] if x % 4 != 3 else pal["t"])   # stitches: 3 on, 1 gap, drawn as dark dashes
        c.set(x, 9, pal["s"])
        c.set(x, 10, pal["z"])
    for x in range(N):
        if x % 4 != 3:
            c.set(x, 8, pal["t"])
        else:
            c.set(x, 8, pal["c"])
    return c


def sphinx_limestone():
    c = Canvas(N, N)
    pal = _p(H="#fbf2d2", L="#f0e6c2", B="#e4d8b0", S="#cdbfaa", M="#aa9ca8", C="#bdae9c", F="#b4a488", f="#d2c4a2")
    courses = [(0, 5, [(0, 10), (10, 6)]), (5, 5, [(4, 9), (13, 7)]), (10, 6, [(2, 7), (9, 9)])]
    for y0, h, blocks in courses:
        for x0, w in blocks:
            for yy in range(h):
                for xx in range(w):
                    if yy == h - 1 or xx == w - 1:
                        col = pal["M"]
                    elif yy == 0:
                        col = pal["H"] if xx < w - 2 else pal["L"]
                    elif xx == 0:
                        col = pal["L"]
                    elif yy == h - 2 or xx == w - 2:
                        col = pal["S"]
                    else:
                        col = pal["B"]
                    _put(c, x0 + xx, y0 + yy, col)
    # weathered chips: lost corner pixels with a shaded lip
    for (x, y, col) in ((9, 3, "C"), (8, 3, "S"), (3, 8, "C"), (3, 9, "B"), (12, 14, "C"), (13, 14, "S"), (6, 12, "C")):
        _put(c, x, y, pal[col])
    _put(c, 9, 4, pal["M"])
    # two tiny shell fossils: a scallop fan and a coiled whorl
    for (x, y) in ((4, 2), (3, 3), (5, 3)):
        _put(c, x, y, pal["F"])
    _put(c, 4, 3, pal["f"])
    for (x, y) in ((11, 7), (12, 7), (10, 8), (13, 8)):
        _put(c, x, y, pal["F"])
    _put(c, 11, 8, pal["f"]); _put(c, 12, 8, pal["f"])
    return c


def rose_granite():
    c = Canvas(N, N)
    pal = _p(X="#3e1c2c", H="#ecb0ae", L="#dc8890", B="#bc5c60", S="#8c3c4c", D="#6a2a3e", F="#f4d4cc", K="#4a2234", P="#c86e74")
    clusters = {
        # block (0,0)
        (0, 0): [("F", 4, 2), ("F", 5, 2), ("K", 2, 5), ("K", 3, 5), ("K", 3, 6)],
        # block (8,0)
        (8, 0): [("K", 11, 2), ("K", 12, 2), ("F", 14, 4), ("F", 14, 5), ("F", 13, 5)],
        # block (4,8) and (12,8) of the offset course
        (4, 8): [("F", 6, 10), ("F", 7, 10), ("K", 9, 13), ("K", 9, 12)],
        (12, 8): [("K", 14, 10), ("K", 15, 10), ("K", 15, 11), ("F", 1, 13), ("F", 2, 13)],
    }
    for y0, offs in ((0, (0, 8)), (8, (4, 12))):
        for x0 in offs:
            for yy in range(8):
                for xx in range(8):
                    if yy == 7 or xx == 7:
                        col = pal["X"]
                    elif yy == 0 or xx == 0:
                        col = pal["H"] if (yy == 0 and xx < 6) or (xx == 0 and yy < 6) else pal["L"]
                    elif yy == 6 or xx == 6:
                        col = pal["D"] if (yy == 6 and xx > 1) or (xx == 6 and yy > 1) else pal["S"]
                    elif yy == 5 or xx == 5:
                        col = pal["S"] if (yy == 5 and xx > 2) or (xx == 5 and yy > 2) else pal["B"]
                    else:
                        col = pal["B"]
                    _put(c, x0 + xx, y0 + yy, col)
            # sheen: polished highlight on the upper-left face
            for (dx, dy) in ((1, 1), (2, 1), (1, 2)):
                _put(c, x0 + dx + 0, y0 + dy + 0, pal["P"] if (dx, dy) != (1, 1) else pal["L"])
    for lst in clusters.values():
        for (k, x, y) in lst:
            _put(c, x, y, pal[k])
    return c


def mud_brick():
    c = Canvas(N, N)
    pal = _p(m="#58402a", d="#7a5a3a", B="#9a744c", L="#c4a070", S="#80603c", k="#4a3420")
    for y0, h, off in ((0, 5, 0), (5, 5, 4), (10, 6, 2)):
        for k in range(2):
            x0 = off + k * 8
            for yy in range(h):
                for xx in range(8):
                    if yy == h - 1 or xx == 7:
                        col = pal["m"]
                    elif yy == 0:
                        col = pal["L"]
                    elif yy >= h - 2:
                        col = pal["S"]
                    else:
                        col = pal["B"]
                    _put(c, x0 + xx, y0 + yy, col)
            # rounded corners: they fall back to the mortar-dark
            for (cx, cy) in ((0, 0), (6, 0), (0, h - 2), (6, h - 2)):
                _put(c, x0 + cx, y0 + cy, pal["d"] if cy == 0 else pal["m"])
            _put(c, x0 + 1, y0 + 1, pal["L"])      # lit left shoulder
    # straw flecks: short dark 2px strokes, placed deliberately
    for (x, y) in ((3, 2), (12, 7), (8, 12), (14, 13), (1, 7)):
        _put(c, x, y, pal["k"]); _put(c, x + 1, y, pal["k"])
    return c


def whitewashed_stone():
    c = Canvas(N, N)
    pal = _p(H="#fffffa", L="#f6f6ee", B="#e8e8e0", S="#d0d8e0", D="#aebccc", E="#c0ccd8")
    # irregular rounded stones: periodic Voronoi cells, wash thick so the joints are soft shadows
    cent = [(3.0, 3.0, 1.0, 1.0), (11.0, 2.0, 0.8, 1.05), (7.5, 9.0, 1.1, 0.7), (14.5, 8.5, 0.95, 1.1), (2.5, 12.5, 0.9, 1.0), (10.5, 14.5, 1.3, 0.9)]
    def f(x, y, i, dx, dy, edge):
        cx, cy, sx, sy = cent[i]
        if edge:
            col = pal["D"]
        else:
            t = (dx / 3.0 + dy / 2.4)
            if t < -0.75:
                col = pal["H"]
            elif t < 0.0:
                col = pal["L"]
            elif t < 0.65:
                col = pal["B"]
            else:
                col = pal["S"]
        c.set(x, y, col)
    norse_tiles.vor(c, cent, f)
    return c


def turf_sod():
    c = Canvas(N, N)
    pal = _p(g0="#245226", g1="#356a2e", g2="#4f8a38", g3="#7cac42", g4="#b0cc50", e="#3e2818", d1="#5a3a22", d2="#76502e", d3="#8c6438", r="#a8845a", rt="#4a2e1a")
    length = [6, 5, 7, 5, 6, 7, 5, 6, 5, 7, 6, 5, 6, 7, 5, 6]
    for x in range(N):
        L = length[x]
        for y in range(N):
            if y < L:
                if y == 0:
                    col = pal["g4"] if x % 3 == 0 else pal["g3"]
                elif y == L - 1:
                    col = pal["g0"] if x % 2 == 0 else pal["g1"]
                elif y == 1:
                    col = pal["g3"] if x % 2 == 0 else pal["g2"]
                else:
                    col = pal["g2"] if x % 2 == 0 else pal["g1"]
                c.set(x, y, col)
            else:
                c.set(x, y, pal["d2"])
    # dirt body: lit upper band, shadow below, bottom edge dark
    for x in range(N):
        c.set(x, 14, pal["d1"]); c.set(x, 15, pal["e"])
        for y in range(6, 8):
            if y >= length[x]:
                c.set(x, y, pal["d3"])
    # shadow cast by the grass fringe
    for x in range(N):
        L = length[x]
        c.set(x, L, pal["d1"])
    # roots: 1px diagonal lines, two strands, and a lit pebble pair
    for (x, y) in ((1, 9), (2, 10), (3, 10), (4, 11), (5, 12), (6, 12)):
        _put(c, x, y, pal["rt"])
    for (x, y) in ((10, 8), (11, 9), (11, 10), (12, 11), (13, 11), (14, 12)):
        _put(c, x, y, pal["rt"])
    for (x, y) in ((8, 10), (9, 10), (8, 11)):
        _put(c, x, y, pal["r"])
    _put(c, 9, 11, pal["d1"]); _put(c, 14, 8, pal["r"]); _put(c, 4, 8, pal["r"])
    return c


def frost_brick():
    c = Canvas(N, N)
    pal = _p(m="#2a4a6a", H="#eaf8ff", L="#bfe4f6", B="#8cc2e2", S="#5f98c4", D="#3f6f9e", x="#ffffff")
    # running-bond ice bricks, 8 wide and 4 tall, four courses; dark-blue mortar on the bottom row and right column, lit top-left, shaded bottom-right
    for row in range(4):
        y0 = row * 4
        off = 0 if row % 2 == 0 else 4
        for bx in range(2):
            x0 = off + bx * 8
            for j in range(4):
                for i in range(8):
                    xx, yy = (x0 + i) % N, y0 + j
                    if j == 3 or i == 7:
                        col = pal["m"]
                    elif j == 0:
                        col = pal["H"] if i % 3 else pal["L"]
                    elif i == 0:
                        col = pal["L"]
                    elif j == 2:
                        col = pal["S"] if i % 4 else pal["D"]
                    else:
                        col = pal["B"] if (i + row) % 5 else pal["L"]
                    c.set(xx, yy, col)
    for (x, y) in ((2, 1), (10, 5), (6, 13), (14, 9)):
        _put(c, x, y, pal["x"])
    return c


def rimestone():
    c = Canvas(N, N)
    pal = _p(d="#1c2a3a", r="#34485e", s="#4c6680", l="#6c8aa6", f="#d6eef8", w="#ffffff")
    cent = [(3.0, 3.5, 1.0, 1.0), (11.0, 2.5, 1.0, 1.0), (7.0, 9.5, 1.1, 0.9), (14.0, 9.0, 0.9, 1.1), (2.0, 13.0, 1.0, 1.0), (10.5, 14.0, 1.2, 0.9)]
    def f(x, y, i, dx, dy, edge):
        if edge:
            col = pal["d"]
        else:
            t = dx / 3.0 + dy / 2.6
            col = pal["l"] if t < -0.7 else pal["s"] if t < 0.1 else pal["r"]
        c.set(x, y, col)
    norse_tiles.vor(c, cent, f)
    # rime: frost on the upper-left lip of each stone, plus three crystal glints
    for (x, y) in ((1, 1), (2, 1), (1, 2), (9, 0), (10, 0), (9, 1), (6, 7), (7, 7), (13, 6), (12, 6), (3, 10), (2, 10), (9, 12), (10, 12)):
        _put(c, x, y, pal["f"])
    for (x, y) in ((1, 1), (9, 0), (13, 6)):
        _put(c, x, y, pal["w"])
    return c


TILES = {"verdigris_bronze": verdigris_bronze, "longship_plank": longship_plank, "sail_cloth": sail_cloth, "sphinx_limestone": sphinx_limestone,
         "rose_granite": rose_granite, "mud_brick": mud_brick, "whitewashed_stone": whitewashed_stone, "turf_sod": turf_sod, "frost_brick": frost_brick, "rimestone": rimestone}
