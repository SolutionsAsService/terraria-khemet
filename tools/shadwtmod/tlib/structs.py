"""structs: blueprints for the structures a mod can place in the world, and one entry point `build(spec)` that returns the blueprint dict.

Kinds: grand_pyramid (a stepped desert pyramid, see pyramid.py), greek_temple (a surface temple with a colonnade, a cella and a crypt),
labyrinth (an underground maze with a lair at its centre, a rope shaft to the surface and chests in the dead ends),
guild_hall (a two-storey timber hall: a main hall, a registry, a loft trophy room and storage chests), ruined_shrine (a small broken stone shrine with a sunken relic chamber), buried_vault (a sealed masonry vault with pillars, gaps and spikes, for buried sites), watchtower (a 21-wide, 48-tall tower with floors, a rope and a roofed lookout), gate (a monumental gateway of two tapering towers joined by a lintel, with a vault chamber in each), ziggurat (a five-tier stepped mound with a sanctum inside and a temple on top), colossus (a 60-tall standing statue, hollow, climbed by rope to a crown chamber), longship (a stranded Viking ship with a mast, sail and a hold), sphinx (a great seated-lion statue, 70 wide, hollow, with a rear vault), obelisk_court (a tall obelisk with four small ones round a stepped court and a cache beneath), world_tree (Yggdrasil: a hollow trunk with a rope and platforms, two branches, a root well, and a crown hall).

A blueprint dict has: width, height, ground_row (the row the surface sits on; 0 for an underground structure), rows (one string per row, one character per tile),
rooms {name: (x0, y0, x1, y1)}, chests [(x, y, role)], entrance (x, y), and kind-specific extras. Characters: ' ' untouched, '.' air with the back wall, 'w' air with the
column wall, 'B' 'G' 'H' 'L' the structure's four tiles (see its tile_map), 'p' platform, 'T' torch, 'K' spikes, 'C' + 'c' chest, 'R' rope.
"""
import random
from . import pyramid


def build(spec):
    kind = spec["kind"]
    if kind == "grand_pyramid":
        return pyramid.grand_pyramid(spec)
    if kind == "greek_temple":
        return greek_temple(spec)
    if kind == "labyrinth":
        return labyrinth(spec)
    if kind == "guild_hall":
        return guild_hall(spec)
    if kind == "ruined_shrine":
        return ruined_shrine(spec)
    if kind == "world_tree":
        return world_tree(spec)
    if kind == "buried_vault":
        return buried_vault(spec)
    if kind == "watchtower":
        return watchtower(spec)
    if kind == "gate":
        return gate(spec)
    if kind == "ziggurat":
        return ziggurat(spec)
    if kind == "colossus":
        return colossus(spec)
    if kind == "longship":
        return longship(spec)
    if kind == "sphinx":
        return sphinx(spec)
    if kind == "obelisk_court":
        return obelisk_court(spec)
    raise ValueError(f"unknown structure kind {kind}")


def greek_temple(spec=None):
    spec = spec or {}
    W = spec.get("width", 65)
    A = 30                      # rows above the ground line
    D = 13                      # rows below it: the foundation and the crypt
    R = A + D
    cx = W // 2
    g = [[" "] * W for _ in range(R)]

    def fill(x0, x1, y0, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                g[y][x] = ch

    # the foundation and three steps (the widest step is at the bottom), all marble
    fill(0, W - 1, A, A + 2, "B")
    for k, hw in enumerate((cx, cx - 2, cx - 4)):
        fill(cx - hw, cx + hw, A - 1 - k, A - 1 - k, "B")
    floor = A - 3                 # the top step is the temple floor: its surface is row floor
    top_air = floor - 14          # the colonnade is 14 rows tall: rows floor-14 .. floor-1
    # the entablature (a plain band, a meander frieze and a cornice) over the full width, then the pediment
    fill(cx - 29, cx + 29, top_air - 1, top_air - 1, "B")
    fill(cx - 28, cx + 28, top_air - 3, top_air - 2, "H")
    fill(cx - 29, cx + 29, top_air - 4, top_air - 4, "B")
    for k, r in enumerate(range(top_air - 5, top_air - 14, -1)):
        hw = 29 - k * 3
        if hw < 1:
            break
        fill(cx - hw, cx + hw, r, r, "B")
        if hw > 4 and k > 0:
            fill(cx - hw + 3, cx + hw - 3, r, r, "L")     # the tympanum
    # the colonnade: column walls (background) between the end walls, so the peristyle can be walked through
    fill(cx - 27, cx + 27, top_air, floor - 1, ".")
    for x in range(cx - 26, cx + 27, 6):
        fill(x, x + 1, top_air, floor - 1, "w")
        g[top_air][x], g[top_air][x + 1] = "H", "H"          # the capitals are hard tiles
        g[floor - 1][x], g[floor - 1][x + 1] = "w", "w"
    # the cella: a walled room in the middle with a doorway on each side, an altar, braziers and chests
    fill(cx - 13, cx - 12, top_air, floor - 1, "B")
    fill(cx + 12, cx + 13, top_air, floor - 1, "B")
    fill(cx - 11, cx + 11, top_air, floor - 1, ".")
    fill(cx - 13, cx - 12, floor - 5, floor - 1, ".")                          # the doorways, five rows tall
    fill(cx + 12, cx + 13, floor - 5, floor - 1, ".")
    fill(cx - 2, cx + 2, floor - 3, floor - 1, "G")                            # the altar
    fill(cx - 1, cx + 1, floor - 4, floor - 4, "G")
    for x in (cx - 8, cx + 8):
        g[floor - 6][x] = "T"
    # the shaft and the crypt under the altar's side, reached by a hatch in the cella floor
    carve = lambda x0, x1, y0, y1: fill(x0, x1, y0, y1, ".")
    carve(cx - 9, cx - 7, floor, A + 4)                                     # the shaft (3 wide) down from the cella floor
    carve(cx - 14, cx + 14, A + 5, A + 10)                                  # the crypt
    rooms = {"entrance_steps": (0, floor - 3, cx - 28, floor - 1), "peristyle": (cx - 27, top_air, cx + 27, floor - 1), "cella": (cx - 11, top_air, cx + 11, floor - 1),
             "shaft": (cx - 9, floor, cx - 7, A + 4), "crypt": (cx - 14, A + 5, cx + 14, A + 10)}
    for x in range(cx - 12, cx + 13, 6):
        g[A + 6][x] = "T"
    # platforms to climb out of the crypt would be needed only above 5 rows: the shaft is 6 deep, so one platform halfway
    for x in range(cx - 9, cx - 6):
        g[A + 2][x] = "p"
    # the crypt floor: bronze under the chests
    for x in range(cx - 14, cx + 15):
        if g[A + 11][x] == " ":
            g[A + 11][x] = "B"
    for y in range(A + 11, R):
        for x in range(cx - 15, cx + 16):
            if g[y][x] == " ":
                g[y][x] = "B"
    chests = []

    def chest(x, floor_row, role):
        y = floor_row - 2
        if all(g[y + dy][x + dx] == "." for dy in (0, 1) for dx in (0, 1)) and g[floor_row][x] in "BLGp":
            g[y][x] = "C"
            g[y][x + 1] = g[y + 1][x] = g[y + 1][x + 1] = "c"
            chests.append((x, y, role))
    chest(cx - 6, floor, "cella")
    chest(cx + 6, floor, "cella")
    chest(cx - 12, A + 11, "crypt")
    chest(cx - 3, A + 11, "crypt")
    chest(cx + 6, A + 11, "crypt")
    entrance = (1, floor - 1)
    return {"width": W, "height": R, "ground_row": A, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": entrance, "platforms": []}


def labyrinth(spec=None):
    spec = spec or {}
    CW, CH = spec.get("cells", [15, 7])
    pitch = 5
    W, H = CW * pitch + 1, CH * pitch + 1
    rnd = random.Random(spec.get("seed", 1))
    g = [["L"] * W for _ in range(H)]

    def open_cell(i, j):
        for y in range(1 + pitch * j, 5 + pitch * j):
            for x in range(1 + pitch * i, 5 + pitch * i):
                g[y][x] = "."

    def link(i, j, di, dj):
        if di:                                       # a door through the wall to the east or west
            x = 5 + pitch * i if di > 0 else pitch * i
            for y in range(1 + pitch * j, 5 + pitch * j):
                g[y][x] = "."
        else:                                        # a hole in the floor/ceiling, bridged by platforms so it can be climbed
            y = 5 + pitch * j if dj > 0 else pitch * j
            for x in range(1 + pitch * i, 5 + pitch * i):
                g[y][x] = "p"
    seen = {(0, 0)}
    stack = [(0, 0)]
    degree = {(i, j): 0 for i in range(CW) for j in range(CH)}
    for j in range(CH):
        for i in range(CW):
            open_cell(i, j)
    while stack:
        i, j = stack[-1]
        nbrs = [(i + di, j + dj, di, dj) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= i + di < CW and 0 <= j + dj < CH and (i + di, j + dj) not in seen]
        if not nbrs:
            stack.pop()
            continue
        ni, nj, di, dj = rnd.choice(nbrs)
        link(i, j, di, dj)
        degree[(i, j)] += 1
        degree[(ni, nj)] += 1
        seen.add((ni, nj))
        stack.append((ni, nj))
    # the lair: the 3 by 3 cells at the centre, opened into one great room (walls and floors between them removed)
    ci, cj = CW // 2, CH // 2
    lx0, lx1 = 1 + pitch * (ci - 1), 4 + pitch * (ci + 1)
    ly0, ly1 = 1 + pitch * (cj - 1), 4 + pitch * (cj + 1)
    for y in range(ly0, ly1 + 1):
        for x in range(lx0, lx1 + 1):
            g[y][x] = "."
    for x in range(lx0 + 2, lx1 - 1, 5):                               # pillars in the lair
        for y in range(ly1 - 3, ly1 + 1):
            g[y][x] = "L"
    # the entrance: the top-left cell opens through the ceiling; the generator digs a roped shaft from the surface to here
    for x in (2, 3):
        g[0][x] = "."
    entrance = (2, 1)
    # meander trim along the floor of the bottom row and the lintel of the top row
    for x in range(W):
        if g[H - 1][x] == "L":
            g[H - 1][x] = "H"
    # chests in dead ends (cells with one door), torches and spikes elsewhere
    chests = []
    dead = [(i, j) for (i, j), d in degree.items() if d == 1 and not (ci - 1 <= i <= ci + 1 and cj - 1 <= j <= cj + 1) and (i, j) != (0, 0)]
    rnd.shuffle(dead)
    for k, (i, j) in enumerate(dead[: spec.get("chests", 8)]):
        x, y = 1 + pitch * i + 1, 3 + pitch * j
        if all(g[y + dy][x + dx] == "." for dy in (0, 1) for dx in (0, 1)):
            g[y][x] = "C"
            g[y][x + 1] = g[y + 1][x] = g[y + 1][x + 1] = "c"
            chests.append((x, y, "dead_end" if k else "great"))
    others = [(i, j) for (i, j) in degree if (i, j) not in dead and not (ci - 1 <= i <= ci + 1 and cj - 1 <= j <= cj + 1)]
    rnd.shuffle(others)
    for (i, j) in others[:14]:
        g[1 + pitch * j][1 + pitch * i + 2] = "T" if g[1 + pitch * j][1 + pitch * i + 2] == "." else g[1 + pitch * j][1 + pitch * i + 2]
    for (i, j) in others[14:22]:
        y = 4 + pitch * j
        for x in (2 + pitch * i, 3 + pitch * i):
            if g[y][x] == ".":
                g[y][x] = "K"
    rooms = {"entrance_cell": (1, 1, 4, 4), "minotaur_lair": (lx0, ly0, lx1, ly1)}
    for k, (x, y, role) in enumerate(chests):
        rooms[f"chest_{k}"] = (x, y, x + 1, y + 1)
    return {"width": W, "height": H, "ground_row": 0, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": entrance, "platforms": [], "arena": rooms["minotaur_lair"]}


def _grid(W, R):
    g = [[" "] * W for _ in range(R)]

    def fill(x0, x1, y0, y1, ch):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if 0 <= x < W and 0 <= y < R:
                    g[y][x] = ch
    return g, fill


def _put_chest(g, chests, x, floor_row, role):
    y = floor_row - 2
    if all(g[y + dy][x + dx] == "." for dy in (0, 1) for dx in (0, 1)) and g[floor_row][x] in "BLGp":
        g[y][x] = "C"
        g[y][x + 1] = g[y + 1][x] = g[y + 1][x + 1] = "c"
        chests.append((x, y, role))


def guild_hall(spec=None):
    """The Adventurer's Guild Hall: a timber hall with a pitched shingle roof. Ground floor = the main hall (board, registry) with a doorway at each end; a loft over the
    western half (the trophy room) reached by a rope; storage chests in the main hall and loft. B timber, G floor boards, H shingles, L (unused)."""
    spec = spec or {}
    W, A, D = spec.get("width", 41), 16, 3
    R = A + D
    g, fill = _grid(W, R)
    floor = A - 1
    fill(0, W - 1, A, R - 1, "B")                                     # the foundation
    fill(0, W - 1, floor + 0, floor + 0, "G") if False else None
    fill(0, W - 1, A - 1, A - 1, "G")                                 # the floor boards: the hall floor is row A-1, its surface is the row above
    floor = A - 1
    top = floor - 11                                                  # interior rows top .. floor-1
    fill(0, 1, top, floor - 1, "B"); fill(W - 2, W - 1, top, floor - 1, "B")     # end walls, two thick
    fill(2, W - 3, top, floor - 1, ".")
    fill(0, 1, floor - 4, floor - 1, "."); fill(W - 2, W - 1, floor - 4, floor - 1, ".")    # a doorway at each end, four rows tall
    # the pitched roof: courses of shingles narrowing to a ridge
    for k in range(9):
        fill(k, W - 1 - k, top - 1 - k, top - 1 - k, "H")
        if k:
            fill(k + 1, W - 2 - k, top - 1 - k + 1, top - 1 - k + 1, "." if k < 8 else ".")
    fill(1, W - 2, top - 1, top - 1, "H")                                       # the eaves line
    # the loft over the western half, a floor with an opening for the rope
    loft = top + 5
    fill(2, 17, loft, loft, "G")
    fill(14, 15, loft, loft, "p")                                               # a platform hatch beside the rope
    for y in range(loft, floor):
        g[y][16] = "R"
    # a partition: the registry (left of the middle) is the open ground below the loft; the board stands in the centre
    fill(24, 24, floor - 7, floor - 5, "B")                                     # the quest board (a hanging timber slab)
    fill(23, 25, floor - 8, floor - 8, "B")
    for x in (6, 20, 34):
        g[floor - 8][x] = "T"
    g[loft - 5][8] = "T"; g[loft - 5][12] = "T"
    # the roof space above the loft is open attic: ".".
    chests = []
    _put_chest(g, chests, 28, floor, "storage")
    _put_chest(g, chests, 33, floor, "storage")
    _put_chest(g, chests, 4, loft, "trophy")
    _put_chest(g, chests, 9, loft, "trophy")
    rooms = {"main_hall": (2, top, W - 3, floor - 1), "registry": (2, loft + 1, 17, floor - 1), "loft": (2, top, 17, loft - 1), "west_door": (0, floor - 4, 1, floor - 1), "east_door": (W - 2, floor - 4, W - 1, floor - 1)}
    return {"width": W, "height": R, "ground_row": A, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": (0, floor - 1), "platforms": []}


def ruined_shrine(spec=None):
    """A small ruined stone shrine, 31 wide: a broken wall of three sections with gaps, two stumps of columns, an altar, and a stair down to a sunken relic chamber.
    B stone (ruin), G mossy stone, H weathered column stone, L (unused). Deterministic: the gaps are fixed so the picture is the structure."""
    spec = spec or {}
    W, A, D = spec.get("width", 31), 10, 14
    R = A + D
    g, fill = _grid(W, R)
    cx = W // 2
    fill(0, W - 1, A, A + 2, "B")                                         # the old platform
    fill(2, W - 3, A - 1, A - 1, "G")                                     # a mossy court one row above the ground
    floor = A - 1
    fill(1, W - 2, A - 8, floor - 1, ".")                                 # the air inside the walls, with the back wall
    # broken walls: west and east, with different ruined heights
    west_h = [7, 7, 5, 3, 2, 2, 1]
    for i, h in enumerate(west_h):
        fill(1 + i // 3, 1 + i // 3, floor - h, floor - 1, "B") if i % 3 == 0 else None
    fill(1, 2, floor - 7, floor - 1, "B"); fill(W - 3, W - 2, floor - 4, floor - 1, "B")
    fill(1, 2, floor - 3, floor - 1, ".")                                 # a doorway low in the west wall, three rows tall
    # two broken columns and two whole
    for x, h in ((7, 7), (11, 3), (19, 6), (23, 2)):
        fill(x, x + 1, floor - h, floor - 1, "H")
    # the altar and its brazier
    fill(cx - 2, cx + 2, floor - 2, floor - 1, "G"); fill(cx - 1, cx + 1, floor - 3, floor - 3, "G")
    g[floor - 5][cx - 4] = "T"; g[floor - 5][cx + 4] = "T"
    # the stair: a 3-wide shaft beside the altar down to the chamber, with platforms every four rows
    fill(cx + 4, cx + 6, floor, A + 6, ".")
    for y in range(A + 3, A + 7, 3):
        for x in range(cx + 4, cx + 7):
            g[y][x] = "p"
    # the sunken chamber
    fill(cx - 9, cx + 9, A + 7, A + 12, ".")
    fill(cx - 10, cx + 10, A + 13, A + 13, "B")
    for y in range(A + 3, A + 14):
        for x in range(cx - 11, cx + 12):
            if g[y][x] == " ":
                g[y][x] = "B"
    fill(cx + 4, cx + 6, A + 3, A + 6, ".")
    fill(cx + 4, cx + 6, floor, A + 2, ".")
    for x in range(cx + 4, cx + 7):
        g[A + 3][x] = "p"
    for y in (A + 8, A + 11):
        g[y][cx - 8] = "T"
    chests = []
    _put_chest(g, chests, cx - 7, A + 13, "relic_a")
    _put_chest(g, chests, cx - 2, A + 13, "relic_b")
    _put_chest(g, chests, cx + 3, A + 13, "relic_c")
    rooms = {"court": (2, A - 8, W - 3, floor - 1), "stair": (cx + 4, floor, cx + 6, A + 6), "chamber": (cx - 9, A + 7, cx + 9, A + 12)}
    return {"width": W, "height": R, "ground_row": A, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": (0, floor - 1), "platforms": []}


def world_tree(spec=None):
    """Yggdrasil, 75 wide and about 90 tall: a hollow trunk (B bark) climbed by a rope with side platforms, a door at the foot, a root well below the ground,
    two long branches, and a canopy (G leaves) around a crown hall (L floor) with its own chests. H is a rune inlay on the trunk."""
    spec = spec or {}
    W = 75
    A, D = 80, 12
    R = A + D
    cx = W // 2
    g, fill = _grid(W, R)
    floor = A - 1                                              # the trunk's floor surface row (the row above the foundation row A)
    fill(0, W - 1, A, A + 1, "B")                              # the foundation: surface roots
    for k in range(6):                                         # roots spreading below ground
        fill(cx - 10 - k * 5, cx + 10 + k * 5, A + 2 + k, A + 2 + k, "B")
    fill(cx - 12, cx + 12, A + 2, R - 1, "B")
    fill(cx - 6, cx + 6, A + 4, A + 9, ".")                   # the root well: Mimir's chamber
    fill(cx - 1, cx + 1, A, A + 3, ".")                       # a shaft from the trunk floor down into the well
    fill(cx - 9, cx + 9, 18, A - 1, "B")                      # the trunk
    for y in range(24, A - 1, 9):
        for dx in (-6, 6):
            if y % 2 == 0:
                g[y][cx + dx] = "H"                            # rune inlays up the bark
    fill(cx - 6, cx + 6, 16, A - 1, ".")                      # the hollow
    fill(cx - 9, cx - 7, A - 4, A - 1, ".")                   # the door at the foot, four tiles tall
    for y in range(16, A):
        g[y][cx] = "R"                                         # the climbing rope up the middle
    for k, y in enumerate(range(A - 8, 24, -7)):               # side platforms, alternating
        fill(cx + (1 if k % 2 == 0 else -6), cx + (6 if k % 2 == 0 else -1), y, y, "p")
    for y in range(A + 4, A + 10):
        g[y][cx - 4] = "T" if y == A + 5 else g[y][cx - 4]
    # two long branches that taper
    for k in range(24):
        t = k / 23
        thick = max(2, int(5 - 3 * t))
        yb = 38 - int(10 * t)
        fill(cx + 9 + k, cx + 9 + k, yb - thick, yb, "B")
        fill(cx - 9 - k, cx - 9 - k, yb - thick, yb, "B")
        g[yb - thick - 1][cx + 9 + k] = "p" if k % 6 == 0 else g[yb - thick - 1][cx + 9 + k]
    # the canopy: an ellipse of golden leaves, with the crown hall carved inside it
    for y in range(0, 24):
        for x in range(W):
            if ((x - cx) / 36.0) ** 2 + ((y - 11) / 12.5) ** 2 <= 1.0 and g[y][x] == " ":
                g[y][x] = "G"
    hall_floor = 21
    fill(cx - 15, cx + 15, 6, hall_floor - 1, ".")             # the crown hall
    fill(cx - 15, cx + 15, hall_floor, hall_floor, "L")        # its timber floor
    fill(cx - 15, cx + 15, hall_floor + 1, 23, "B")            # the underside, joining the trunk
    fill(cx - 6, cx + 6, 16, hall_floor, ".")                  # the hollow opens into the hall
    for y in range(6, 24):
        g[y][cx] = "R"
    for x in (cx - 12, cx - 6, cx + 6, cx + 12):
        g[8][x] = "T"
    chests = []
    _put_chest(g, chests, cx - 11, hall_floor, "valhalla")
    _put_chest(g, chests, cx + 9, hall_floor, "valhalla")
    _put_chest(g, chests, cx - 3, A + 9, "well") if False else None
    # well chests sit on the well floor, row A+10 (the fill below it is bark)
    for x in (cx - 5, cx + 4):
        g[A + 10][x] = "B"
        _put_chest(g, chests, x, A + 10, "well")
    rooms = {"hollow": (cx - 6, 30, cx + 6, A - 1), "door": (cx - 9, A - 4, cx - 7, A - 1), "crown_hall": (cx - 15, 6, cx + 15, hall_floor - 1), "well": (cx - 6, A + 4, cx + 6, A + 9)}
    return {"width": W, "height": R, "ground_row": A, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": (cx - 9, A - 1), "platforms": []}


def sphinx(spec=None):
    """The Great Sphinx, 70 wide and about 34 tall, lying and facing east (right): a haunch and a back, two forepaws, a neck, a head with a lapis nemes (L), a gold
    brow band (G) and a hieroglyph eye and collar (H). Hollow: a tunnel between the paws leads to a chamber under the back and a vault below it. B stone."""
    spec = spec or {}
    W, A, D = spec.get("width", 70), 34, 11
    R = A + D
    g, fill = _grid(W, R)
    fill(0, W - 1, A, A + 2, "B")                                   # the plinth
    fill(12, 40, A + 3, A + 9, "B")                                 # solid rock round the vault
    fill(4, 8, A - 5, A - 1, "B")                                   # the tail end
    fill(6, 44, A - 9, A - 1, "B")                                  # the long body
    fill(10, 40, A - 12, A - 10, "B")                               # the hump of the back
    fill(14, 36, A - 13, A - 13, "B")
    fill(44, 64, A - 6, A - 1, "B")                                 # the two forepaws
    for x in (50, 56, 62):
        fill(x, x, A - 5, A - 2, "H")                               # the toe lines
    fill(40, 52, A - 22, A - 10, "B")                               # the chest and neck
    fill(46, 60, A - 31, A - 16, "B")                               # the head
    fill(42, 46, A - 29, A - 12, "L")                               # the nemes: the back flap
    fill(47, 59, A - 33, A - 32, "L")
    fill(46, 60, A - 32, A - 32, "G")                               # the gold brow band
    fill(60, 61, A - 27, A - 20, "B")                               # the face thrusts forward
    fill(60, 60, A - 24, A - 23, "H")                               # the nostrils
    fill(55, 57, A - 26, A - 26, "H")                               # the eye
    fill(58, 61, A - 19, A - 19, "H")                               # the mouth line
    fill(61, 62, A - 15, A - 10, "G")                               # the false beard
    fill(46, 56, A - 15, A - 15, "H")                               # the collar
    fill(12, 41, A - 8, A - 1, ".")                                 # the chamber under the back
    fill(12, 64, A - 3, A - 1, ".")                                 # the tunnel to the front, open at the east end
    fill(24, 26, A, A + 3, ".")                                     # a shaft down to the vault
    fill(14, 38, A + 4, A + 7, ".")                                 # the vault
    fill(24, 26, A + 3, A + 3, "p")
    for x in range(14, 39, 6):
        g[A - 7][x] = "T"
    for x in range(16, 22):
        g[A - 5][x] = "p"
    fill(33, 36, A - 1, A - 1, "K")                                 # a bed of spikes before the chest
    chests = []
    _put_chest(g, chests, 14, A, "sphinx")
    _put_chest(g, chests, 28, A + 8, "vault")
    _put_chest(g, chests, 34, A + 8, "vault")
    for x in (16, 20):
        g[A + 5][x] = "T"
    rooms = {"chamber": (12, A - 8, 41, A - 1), "tunnel": (42, A - 3, 64, A - 1), "vault": (14, A + 4, 38, A + 7)}
    return {"width": W, "height": R, "ground_row": A, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": (64, A - 1), "platforms": []}


def obelisk_court(spec=None):
    """A stepped court, 47 wide, with a great obelisk (B stone, H hieroglyph bands, G gold pyramidion) in the middle, four small obelisks at the corners, and a cache
    chamber under the court reached by a stair shaft beside the great one. L lapis in the court's inlay."""
    spec = spec or {}
    W, A, D = spec.get("width", 47), 36, 15
    R = A + D
    cx = W // 2
    g, fill = _grid(W, R)
    fill(0, W - 1, A, A + 2, "B")
    fill(2, W - 3, A - 1, A - 1, "B")                               # the first step
    fill(5, W - 6, A - 2, A - 2, "B")                               # the second step
    fill(8, W - 9, A - 3, A - 3, "L")                               # the court's inlay
    floor = A - 3
    top = A - 33
    for y in range(top + 4, floor + 1):                             # the shaft tapers as it climbs
        hw = 2 + (y - top) // 9
        fill(cx - hw, cx + hw, y, y, "B")
    fill(cx, cx, top, top, "G")                                         # the pyramidion
    fill(cx - 1, cx + 1, top + 1, top + 3, "G")
    for y in range(top + 8, floor, 5):
        hw = 2 + (y - top) // 9
        fill(cx - hw, cx + hw, y, y, "H")                           # the hieroglyph bands
    for ox in (cx - 17, cx + 17):                                   # four small obelisks
        for hh, dx in ((12, 0), (12, 4)):
            x = ox + dx - 2
            fill(x, x + 1, floor - hh, floor - 1, "B")
            fill(x, x + 1, floor - hh - 1, floor - hh - 1, "G")
            fill(x, x + 1, floor - 6, floor - 6, "H")
    for x in (cx - 7, cx + 7):
        g[floor - 1][x] = "T"
    # the cache below: a stair shaft at the foot of the great obelisk's east side and a chamber
    fill(cx + 4, cx + 6, floor, A + 6, ".")
    fill(cx + 4, cx + 6, floor, floor, "p")
    for y in (A + 3,):
        fill(cx + 4, cx + 6, y, y, "p")
    for y in range(A + 3, A + 15):
        for x in range(cx - 14, cx + 15):
            if g[y][x] == " ":
                g[y][x] = "B"
    fill(cx - 12, cx + 12, A + 7, A + 12, ".")
    fill(cx - 13, cx + 13, A + 13, A + 13, "B")
    for x in (cx - 10, cx, cx + 10):
        g[A + 9][x] = "T"
    chests = []
    for x, role in ((cx - 10, "cache"), (cx - 2, "cache"), (cx + 7, "cache_deep")):
        _put_chest(g, chests, x, A + 13, role)
    rooms = {"court": (8, A - 3 - 12, W - 9, floor - 1), "stair": (cx + 4, floor, cx + 6, A + 6), "cache": (cx - 12, A + 7, cx + 12, A + 12)}
    return {"width": W, "height": R, "ground_row": A, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": (0, floor - 1), "platforms": []}


def colossus(spec=None):
    """A standing colossus, 41 wide and 62 tall: a plinth with a hall in it, two hollow legs, a hip chamber, a hollow torso, a raised right arm holding a bronze brazier,
    a head with a crown of rays and a chamber in it. A rope climbs the left leg and then the spine. B stone, G bronze (belt, breastplate bands, crown, brazier),
    H meander frieze, L (unused). Chests: two in the base chamber (feet) and one in the head (crown)."""
    spec = spec or {}
    W, A, D = spec.get("width", 41), 62, 11
    R = A + D
    cx = W // 2
    g, fill = _grid(W, R)
    fill(0, W - 1, A, A + 2, "B")
    fill(cx - 14, cx + 14, A + 3, A + 9, "B")                          # the rock round the base chamber
    fill(cx - 13, cx + 13, A - 6, A - 1, "B")                          # the plinth
    fill(cx - 13, cx + 13, A - 4, A - 4, "H")                          # its meander frieze
    for x0, x1 in ((cx - 9, cx - 2), (cx + 2, cx + 9)):                # the two legs
        fill(x0, x1, A - 27, A - 7, "B")
    fill(cx - 10, cx + 10, A - 34, A - 27, "B")                        # the hips and kilt
    fill(cx - 10, cx + 10, A - 29, A - 29, "G")                        # the belt
    fill(cx - 11, cx + 11, A - 47, A - 35, "B")                        # the torso
    for y in (A - 44, A - 40):
        fill(cx - 11, cx + 11, y, y, "G")                              # breastplate bands
    fill(cx - 16, cx - 12, A - 45, A - 30, "B")                        # the left arm hangs
    fill(cx + 12, cx + 15, A - 53, A - 37, "B")                        # the right arm is raised
    fill(cx + 11, cx + 17, A - 55, A - 54, "G")                        # the brazier bowl
    fill(cx + 12, cx + 16, A - 57, A - 56, "H")
    fill(cx - 3, cx + 3, A - 50, A - 48, "B")                          # the neck
    fill(cx - 6, cx + 6, A - 59, A - 49, "B")                          # the head
    for k in range(-5, 6, 2):                                          # the crown of rays
        fill(cx + k, cx + k, A - 63 + abs(k) // 3, A - 60, "G")
    fill(cx - 6, cx + 6, A - 60, A - 60, "G")
    fill(cx - 3, cx + 3, A - 55, A - 55, "H")                          # the brow
    # hollows
    fill(cx - 13, cx - 4, A - 4, A - 1, ".")                           # the door hall in the plinth, west side, open to the outside
    fill(cx - 7, cx - 4, A - 26, A - 7, ".")                           # the left leg
    fill(cx + 4, cx + 7, A - 26, A - 7, ".")                           # the right leg
    fill(cx - 7, cx - 4, A - 6, A + 3, ".")                            # down to the base chamber through the plinth
    fill(cx - 12, cx + 12, A + 4, A + 7, ".")                          # the base chamber
    fill(cx - 8, cx + 8, A - 33, A - 28, ".")                          # the hip chamber
    fill(cx - 1, cx + 1, A - 36, A - 34, ".")
    fill(cx - 9, cx + 9, A - 46, A - 37, ".")                          # the torso
    fill(cx - 1, cx + 1, A - 50, A - 47, ".")                          # the neck shaft
    fill(cx - 4, cx + 4, A - 58, A - 51, ".")                          # the head chamber
    for y in range(A - 28, A + 4):
        g[y][cx - 6] = "R"                                             # the rope up the left leg
    for y in range(A - 51, A - 28):
        g[y][cx] = "R"                                                 # the rope up the spine
    for y in (A - 30, A - 42):
        g[y][cx - 7] = "T"; g[y][cx + 7] = "T"
    g[A - 56][cx - 4] = "T"; g[A - 56][cx + 4] = "T"; g[A + 5][cx - 10] = "T"; g[A + 5][cx + 10] = "T"
    chests = []
    _put_chest(g, chests, cx - 4, A - 50, "crown")
    _put_chest(g, chests, cx - 11, A + 8, "feet")
    _put_chest(g, chests, cx + 9, A + 8, "feet")
    rooms = {"door_hall": (cx - 13, A - 4, cx - 4, A - 1), "base": (cx - 12, A + 4, cx + 12, A + 7), "hips": (cx - 8, A - 33, cx + 8, A - 28), "head": (cx - 4, A - 58, cx + 4, A - 51)}
    return {"width": W, "height": R, "ground_row": A, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": (cx - 13, A - 1), "platforms": []}


def longship(spec=None):
    """A stranded longship, 60 wide and 24 tall: a clinker hull (B timber) with a curled prow and stern, a row of round shields (G) along the gunwale, a mast with a
    striped sail (L cloth, H rune stripes) and a hold you drop into from the deck. Chests in the hold. H is the carved planking line and the sail stripe, L the sail cloth."""
    spec = spec or {}
    W, A, D = spec.get("width", 60), 24, 3
    R = A + D
    g, fill = _grid(W, R)
    fill(8, 52, A, A + 1, "B")                                         # a turf bed under the keel
    rows = [(14, 46), (10, 50), (7, 53), (5, 55), (4, 56), (3, 57)]
    for k, (x0, x1) in enumerate(rows):
        fill(x0, x1, A - 1 - k, A - 1 - k, "B")
    for k in (1, 3):
        fill(rows[k][0] + 1, rows[k][1] - 1, A - 1 - k, A - 1 - k, "H")   # the carved planking lines
    fill(54, 58, A - 12, A - 7, "B")                                   # the prow curls up
    fill(56, 59, A - 15, A - 13, "B"); fill(57, 59, A - 16, A - 16, "G")
    fill(1, 4, A - 11, A - 7, "B")                                     # the stern post
    fill(0, 2, A - 13, A - 12, "G")
    for x in range(8, 52, 4):
        fill(x, x + 1, A - 8, A - 7, "G")                              # the shields on the gunwale
    fill(12, 48, A - 6, A - 2, ".")                                    # the hold, open at the top
    fill(12, 48, A - 1, A - 1, "B")
    fill(29, 30, A - 22, A - 7, "B")                                   # the mast
    fill(20, 39, A - 21, A - 21, "B")                                  # the yard
    fill(22, 37, A - 20, A - 10, "L")                                  # the sail (cloth)
    for x in range(23, 37, 4):
        fill(x, x + 1, A - 20, A - 10, "H")
    for x in (16, 44):
        g[A - 5][x] = "T"
    for x in (20, 38):
        g[A - 4][x] = "p" if False else g[A - 4][x]
    chests = []
    _put_chest(g, chests, 17, A - 1, "hold")
    _put_chest(g, chests, 41, A - 1, "hold")
    _put_chest(g, chests, 33, A - 1, "hold")
    rooms = {"hold": (12, A - 6, 48, A - 2), "deck": (3, A - 8, 57, A - 7)}
    return {"width": W, "height": R, "ground_row": A, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": (8, A - 8), "platforms": []}


def watchtower(spec=None):
    """A watchtower, 21 wide and 48 tall: a plinth, a door, a hollow shaft with a rope and a platform every eight rows, bands of H on the walls, a parapet with merlons,
    a roofed lookout (pillars B, roof L) and a chest on the lookout floor (role top) and one at the foot (role base)."""
    spec = spec or {}
    W, A, D = spec.get("width", 21), 48, 4
    R = A + D
    cx = W // 2
    g, fill = _grid(W, R)
    fill(0, W - 1, A, A + 1, "B")
    fill(4, 16, A - 34, A - 1, "B")                                  # the shaft's walls
    fill(6, 14, A - 33, A - 1, ".")                                  # the hollow
    fill(4, 5, A - 3, A - 1, ".")                                    # the door in the west wall
    for y in (A - 12, A - 24):
        for x in (4, 5, 15, 16):
            g[y][x] = "H"
    for y in range(A - 8, A - 33, -8):
        fill(9, 14, y, y, "p")                                       # a platform every eight rows, open beside the rope
    fill(2, 18, A - 35, A - 35, "B")                                 # the gallery floor
    for x0 in (2, 17):
        fill(x0, x0 + 1, A - 37, A - 36, "B")                        # merlons at each end of the gallery
    fill(4, 16, A - 40, A - 36, ".")                                 # the lookout room
    for x in (4, 16):
        fill(x, x, A - 41, A - 36, "B")                              # its two pillars
    fill(3, 17, A - 41, A - 41, "L")                                 # the roof, stepping in
    fill(5, 15, A - 42, A - 42, "L"); fill(7, 13, A - 43, A - 43, "L"); fill(9, 11, A - 44, A - 44, "L"); fill(10, 10, A - 45, A - 45, "L")
    for y in range(A - 40, A):
        g[y][7] = "R"                                                # the rope from the door hall up through the hatch to the lookout
    for x in (6, 14):
        g[A - 39][x] = "T"
    for y in (A - 4, A - 16, A - 28):
        g[y][9] = "T"
    chests = []
    _put_chest(g, chests, 11, A, "base")
    _put_chest(g, chests, 10, A - 35, "top")
    rooms = {"ground": (6, A - 8, 14, A - 1), "shaft": (6, A - 33, 14, A - 9), "lookout": (5, A - 41, 15, A - 37)}
    return {"width": W, "height": R, "ground_row": A, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": (4, A - 1), "platforms": []}


def gate(spec=None):
    """A monumental gate, 45 wide and 26 tall: two battered towers (B) joined by a lintel carrying a frieze (H) and a sun disc (G), a clear passage between them and a
    vault chamber in each tower reached by a low door from the passage (role gate), with a rope to a landing."""
    spec = spec or {}
    W, A, D = spec.get("width", 45), 26, 4
    R = A + D
    g, fill = _grid(W, R)
    fill(0, W - 1, A, A + 1, "B")
    for k in range(22):
        inset = k // 8
        fill(2 + inset, 14 - inset, A - 1 - k, A - 1 - k, "B")
        fill(30 + inset, 42 - inset, A - 1 - k, A - 1 - k, "B")
    fill(14, 30, A - 22, A - 19, "B")                                # the lintel
    fill(15, 29, A - 21, A - 21, "H")                                # the frieze
    fill(21, 23, A - 24, A - 23, "G"); fill(22, 22, A - 25, A - 25, "G")   # the sun disc over the door
    fill(15, 29, A - 18, A - 1, ".")                                 # the passage, walled behind
    fill(5, 11, A - 17, A - 2, ".")                                  # the west chamber
    fill(33, 39, A - 17, A - 2, ".")                                 # the east chamber
    fill(12, 14, A - 4, A - 2, ".")                                  # the doors from the passage
    fill(30, 32, A - 4, A - 2, ".")
    for x in (9, 35):
        for y in range(A - 16, A - 1):
            g[y][x] = "R"
    for x in (6, 10, 34, 38):
        g[A - 12][x] = "T"
    for x in (17, 27):
        g[A - 12][x] = "T"
    chests = []
    _put_chest(g, chests, 6, A - 1, "gate")
    _put_chest(g, chests, 37, A - 1, "gate")
    g[A - 1][5] = "B"
    rooms = {"passage": (15, A - 18, 29, A - 1), "west": (5, A - 17, 11, A - 2), "east": (33, A - 17, 39, A - 2)}
    return {"width": W, "height": R, "ground_row": A, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": (0, A - 1), "platforms": []}


def ziggurat(spec=None):
    """A stepped mound, 61 wide and about 42 tall: five terraces (B) with a band of H on each, a temple on the top (roof G), a sanctum inside the base reached by a door in
    the west face, and a rope shaft up the middle to the temple. Chests in the sanctum (role sanctum) and in the temple (role apex)."""
    spec = spec or {}
    W, A, D = spec.get("width", 61), 42, 4
    R = A + D
    cx = W // 2
    g, fill = _grid(W, R)
    fill(0, W - 1, A, A + 1, "B")
    for k in range(5):
        hw = cx - 6 * k
        fill(cx - hw, cx + hw, A - 6 * (k + 1), A - 6 * k - 1, "B")
        fill(cx - hw, cx + hw, A - 6 * (k + 1), A - 6 * (k + 1), "H")
    fill(cx - 5, cx + 5, A - 37, A - 31, "B")                        # the temple
    for k, hw in enumerate((6, 4, 2)):
        fill(cx - hw, cx + hw, A - 38 - k, A - 38 - k, "G")          # its stepped roof
    fill(cx - 3, cx + 3, A - 36, A - 32, ".")                        # the temple room
    fill(cx - 15, cx + 15, A - 8, A - 1, ".")                        # the sanctum
    fill(0, cx - 15, A - 4, A - 1, ".")                              # the door hall from the west face
    fill(cx - 1, cx + 1, A - 31, A - 9, ".")                         # the shaft up to the temple
    for y in range(A - 36, A - 8):
        g[y][cx] = "R"
    for x in (cx - 12, cx - 6, cx + 6, cx + 12):
        g[A - 6][x] = "T"
    g[A - 34][cx - 2] = "T"; g[A - 34][cx + 2] = "T"
    chests = []
    _put_chest(g, chests, cx - 13, A, "sanctum")
    _put_chest(g, chests, cx + 11, A, "sanctum")
    _put_chest(g, chests, cx - 3, A - 31, "apex")
    rooms = {"door_hall": (0, A - 4, cx - 15, A - 1), "sanctum": (cx - 15, A - 8, cx + 15, A - 1), "temple": (cx - 3, A - 36, cx + 3, A - 32)}
    return {"width": W, "height": R, "ground_row": A, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": (0, A - 1), "platforms": []}


def buried_vault(spec=None):
    """A sealed vault for a buried site (placed under the surface of a desert or ice region): a solid masonry block (B), a hall with ruined pillars (H) and fallen
    blocks chosen by spec["seed"], a gold lintel course (G), torches, a spike bed and two vault chests. 27 wide, 15 tall. The mod digs down to it."""
    import random
    spec = spec or {}
    W, H = spec.get("width", 27), 15
    rnd = random.Random(spec.get("seed", 1))
    g, fill = _grid(W, H)
    fill(0, W - 1, 0, H - 1, "B")
    fill(2, W - 3, 3, H - 3, ".")
    fill(2, W - 3, 2, 2, "G")
    for x in range(4, W - 4, 5):
        top = 3 + rnd.choice((0, 0, 2, 4, 6))
        fill(x, x, top, H - 3, "H")
    for _ in range(3):
        x = rnd.randrange(10, W - 10)
        g[H - 3][x] = "B"
    for x in (3, W - 4):
        g[5][x] = "T"
    chests = []
    _put_chest(g, chests, W - 6, H - 2, "vault")
    _put_chest(g, chests, 7, H - 2, "vault")
    xk = W // 2 - 1
    fill(xk, xk + 2, H - 3, H - 3, "K")
    rooms = {"hall": (2, 3, W - 3, H - 3)}
    return {"width": W, "height": H, "ground_row": 0, "rows": ["".join(r) for r in g], "rooms": rooms, "chests": chests, "entrance": (2, H - 3), "platforms": []}
