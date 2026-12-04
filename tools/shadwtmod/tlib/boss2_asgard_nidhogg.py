"""boss2_asgard_nidhogg: Nidhogg, the Corpse-Gnawer, redrawn at Calamity scale (270 x 220).

A wingless-style wyrm (torn leather wing stubs only) coiled around the gnarled, rune-carved black root of the world tree. The body is one long spine spline
rendered with a fast tube shader (nearest spine sample gives normal, scale grid that follows the curvature, belly plates, dorsal bone armour, exposed ribs,
rot-green / bruise-violet blotches, venom rim light). Layers are split so one coil passes behind the root and the other in front. The head is built from
tubes (skull, heavy lower jaw that gnaws open and shut, horns, teeth) plus glowing eyes and dripping venom. Spirit wisps drift in the coil.
Deterministic: hashes only.
"""
import math
from .psprite import Canvas, hexc, mix
from .art import _hash, _mask, lit_cells, _edge_depth, outline_sel, quantize

W_DEFAULT, H_DEFAULT = 270, 220


def P(*xs):
    return [hexc(x) for x in xs]


GREEN = P("#050b0a", "#0e1e1c", "#1b3a34", "#2c5a44", "#4a7a45", "#78964a", "#a6a85c", "#d2c68a")
VIOLET = P("#0a0710", "#1a1126", "#2e1c42", "#47285e", "#65387a", "#855098", "#a870b4", "#cf9ed2")
PALE = P("#1c1818", "#3a322e", "#665c48", "#948762", "#bfb386", "#e6dca8")
BONE = P("#1e1818", "#4a3d33", "#80704f", "#b6a37a", "#dccf9f", "#f6efc8")
BONE_D = P("#120e10", "#2c2428", "#4c3f3a", "#75664f", "#a39371")
HEAD = P("#0a0d0c", "#18211f", "#2c3a33", "#48584a", "#6e7a58", "#9a9c70", "#c8c496")
HEADV = P("#0c0910", "#1d1626", "#352740", "#523a5c", "#765080", "#a07aa4", "#c8aacb")
MEMB = P("#0b0713", "#1a0f26", "#2c1a3c", "#412855", "#5a3a70", "#785489", "#9a76a8")
ROOT = P("#050407", "#0d0a10", "#18121a", "#26191f", "#3a251f", "#573626", "#7c4d33")
ROOTG = P("#050a07", "#0c1810", "#16291a", "#243f22", "#38592c", "#5a7c3a")
VENOM = P("#1c4a10", "#3c8c1c", "#76d628", "#b8f54a", "#eaff9a")
RUNE = P("#0b3a2c", "#157a58", "#34d89a", "#a6ffd6")
MOUTH = P("#12060e", "#2a0c1e", "#4e1530", "#7a2244", "#a63a58")
WISP = P("#12604c", "#2fa882", "#82ecb8", "#e2fff0")
RIMV = hexc("#4ee4c6")
FLESH = P("#12030a", "#2e0814", "#561220", "#802233", "#aa3a48", "#cc6a66")
BLOOD = P("#030102", "#0e0307", "#220810", "#3c0f1a")
LIME = hexc("#c4f840")
RIMP = hexc("#b490e0")

LIGHT = (-0.52, -0.66, 0.54)
LIGHT2 = (0.60, 0.55, 0.36)


def _n3(v):
    n = math.sqrt(sum(a * a for a in v)) or 1.0
    return tuple(a / n for a in v)


LIGHT = _n3(LIGHT)
LIGHT2 = _n3(LIGHT2)
BDIR = _n3((0.4, 1.0))


def vn(x, y, seed):
    xi, yi = math.floor(x), math.floor(y)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = _hash(xi, yi, seed) / 65535.0
    b = _hash(xi + 1, yi, seed) / 65535.0
    c_ = _hash(xi, yi + 1, seed) / 65535.0
    d = _hash(xi + 1, yi + 1, seed) / 65535.0
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c_ * (1 - fx) + d * fx) * fy


def lerpk(tab, s):
    if s <= tab[0][0]:
        return tab[0][1]
    for i in range(1, len(tab)):
        if s <= tab[i][0]:
            t = (s - tab[i - 1][0]) / ((tab[i][0] - tab[i - 1][0]) or 1)
            return tab[i - 1][1] + (tab[i][1] - tab[i - 1][1]) * t
    return tab[-1][1]


# ------------------------------------------------------------------ spine
def spline(pts, per=16):
    P_ = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P_) - 2):
        p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
        for k in range(per):
            t = k / float(per)
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


def resample(pl, step):
    out = [pl[0]]
    rem = step
    for i in range(1, len(pl)):
        ax, ay = pl[i - 1]
        bx, by = pl[i]
        seg = math.hypot(bx - ax, by - ay)
        pos = 0.0
        while seg - pos >= rem:
            pos += rem
            out.append((ax + (bx - ax) * pos / seg, ay + (by - ay) * pos / seg))
            rem = step
        rem -= seg - pos
    return out


def prep(pts, radf, step=1.5, per=16):
    pl = resample(spline(pts, per), step)
    n = len(pl)
    smp = []
    arc = 0.0
    for i, (x, y) in enumerate(pl):
        a = pl[max(0, i - 2)]
        b = pl[min(n - 1, i + 2)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        if i:
            arc += math.hypot(x - pl[i - 1][0], y - pl[i - 1][1])
        smp.append([x, y, 0.0, tx / ln, ty / ln, arc])
    tot = arc or 1.0
    for s in smp:
        s[2] = max(0.6, radf(s[5] / tot))
    return smp, tot


def stamp(c, smp, lo, hi, shader):
    best = {}
    for i in range(lo, hi):
        cx, cy, r, tx, ty, ar = smp[i]
        r2 = r * r
        for yy in range(int(cy - r - 1), int(cy + r + 2)):
            dy = yy + 0.5 - cy
            dy2 = dy * dy
            if dy2 > r2:
                continue
            for xx in range(int(cx - r - 1), int(cx + r + 2)):
                dx = xx + 0.5 - cx
                q2 = (dx * dx + dy2) / r2
                if q2 > 1.0:
                    continue
                o = best.get((xx, yy))
                if o is None or q2 < o[0]:
                    best[(xx, yy)] = (q2, i, dx, dy)
    for (xx, yy), (q2, i, dx, dy) in best.items():
        sm = smp[i]
        r = sm[2]
        u = max(-0.999, min(0.999, (dx * sm[4] - dy * sm[3]) / r))
        nz = math.sqrt(1 - u * u)
        nx, ny = sm[4] * u, -sm[3] * u
        d1 = max(0.0, nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2])
        d2 = nx * LIGHT2[0] + ny * LIGHT2[1] + nz * LIGHT2[2]
        nb = nx * BDIR[0] + ny * BDIR[1]
        col = shader(sm, u, math.sqrt(q2), xx, yy, d1, d2, nb)
        if col is not None:
            c.set(xx, yy, col)


def tone(ramp, v):
    n = len(ramp)
    return ramp[max(0, min(n - 1, int(v * (n - 0.4))))]


def skin(tot, seed, ramp, ramp2=None, pale=PALE, plate=BONE, ss=5.0, ribs=None, armor=True, blot=0.6, rim=RIMV):
    def f(sm, u, q, xx, yy, d1, d2, nb):
        ar, r = sm[5], sm[2]
        s = ar / tot
        v = 0.05 + 0.93 * d1
        lat = math.asin(u)
        e = None
        if ribs and ribs[0] - 0.03 < s < ribs[1] + 0.03:
            mid = (ribs[0] + ribs[1]) / 2.0
            half = (ribs[1] - ribs[0]) / 2.0
            thr = 0.62 + 0.55 * vn(u * 3.0 + 7, ar / 11.0, seed + 5)
            e_s = thr - abs(s - mid) / half
            e_n = min(nb + 0.8, 0.75 - nb) * 2.5
            e = min(e_s, e_n) + (vn(xx / 3.0, yy / 3.0, seed + 6) - 0.5) * 0.22
        if e is not None and e > 0:
            if e < 0.20:
                col = tone(FLESH, 0.30 + 0.62 * d1 + (0.16 if 0.07 < e < 0.16 else -0.10))
            else:
                rr = ar / 7.5 + u * u * 1.6
                fb = rr - math.floor(rr)
                if fb < 0.62:
                    t = fb / 0.62
                    sh = math.sin(math.pi * t)
                    vv = 0.10 + 0.88 * d1 * (0.40 + 0.60 * sh)
                    if t < 0.18:
                        vv *= 0.6
                    col = tone(BONE, vv) if t < 0.80 else tone(BLOOD, 0.3)
                else:
                    nn = vn(xx / 2.5, yy / 2.5, seed + 9)
                    col = tone(BLOOD, 0.35 + 0.65 * d1 * nn)
                    if nn > 0.82 and d1 > 0.35:
                        col = tone(FLESH, 0.7)
        elif nb > 0.46:                                                     # ventral plates
            row = ar / (ss * 1.2)
            ri = math.floor(row)
            fb = row - ri
            v = v * 0.95 + ((_hash(ri, 3, seed) % 100) - 50) / 800.0
            v += 0.14
            if fb > 0.78:
                v -= 0.17
            elif fb < 0.16:
                v += 0.08
            if abs(nb - 0.46) < 0.08:
                v -= 0.12
            col = tone(pale, v)
            if fb > 0.78:
                col = mix(col, VIOLET[3], 0.35)
        elif armor and nb < -0.70 and s > 0.1:                              # dorsal bone armour
            row = ar / (ss * 1.7)
            ri = math.floor(row)
            fb = row - ri
            v = v * 0.9 + 0.08 + ((_hash(ri, 9, seed) % 100) - 50) / 700.0
            if fb > 0.80:
                v -= 0.20
            elif fb < 0.2:
                v += 0.10
            col = tone(plate, v + 0.08)
        else:
            row = ar / ss
            ri = math.floor(row)
            fb = row - ri
            colv = lat * r / ss + 0.5 * (ri % 2)
            ci = math.floor(colv)
            fa = colv - ci
            v += ((_hash(ci, ri, seed) % 100) - 50) / 650.0
            edge = 0.66 + 0.55 * (0.25 - (fa - 0.5) ** 2)
            if fb > edge:
                v -= 0.30
            elif fb > edge - 0.14:
                v -= 0.10
            elif fb < 0.22 and 0.2 < fa < 0.7:
                v += 0.12
            if fa < 0.10 or fa > 0.94:
                v -= 0.07
            if fb < 0.18 and 0.38 < fa < 0.56 and d1 > 0.55 and _hash(ci, ri, seed + 7) % 100 < 20:
                v += 0.4
            rp = ramp
            if ramp2 is not None:
                b = vn(xx / 9.0, yy / 9.0, seed + 1) * 0.65 + vn(xx / 3.5, yy / 3.5, seed + 2) * 0.35
                if b > blot + (s - 0.4) * 0.35:
                    rp = ramp2
            col = tone(rp, v)
            if e is not None and -0.12 < e <= 0:
                col = mix(col, FLESH[2], 0.5)
        if d1 < 0.28:
            col = mix(col, (36, 14, 58, 255), 0.22)
        if rim is not None and d2 > 0.80:
            col = mix(col, rim, 0.42 if d2 > 0.9 else 0.22)
        if q > 0.90:                                                        # inner contour so overlapping coils separate
            col = mix(col, (4, 4, 8, 255), 0.62 if d1 < 0.45 else 0.35)
        return col
    return f


def bone_shader(tot, ramp=BONE, rings=4.2, rim=None, taper_dark=False):
    def f(sm, u, q, xx, yy, d1, d2, nb):
        ar = sm[5]
        v = 0.10 + 0.92 * d1
        rr = ar / rings
        fb = rr - math.floor(rr)
        if fb > 0.78:
            v -= 0.22
        col = tone(ramp, v)
        if rim is not None and d2 > 0.8:
            col = mix(col, rim, 0.35)
        if q > 0.88:
            col = mix(col, (4, 3, 6, 255), 0.6)
        return col
    return f


def bark_shader(tot, seed):
    def f(sm, u, q, xx, yy, d1, d2, nb):
        ar, r = sm[5], sm[2]
        v = 0.10 + 0.78 * d1
        n = vn(u * r / 2.2 + 3, ar / 13.0, seed)
        v += (n - 0.5) * 0.55
        if vn(u * r / 1.3 + 9, ar / 5.5, seed + 3) < 0.20:
            v -= 0.32                                                       # cracks
        elif ((u * r * 0.9 + vn(0, ar / 40.0, seed) * 6) % 5.0) < 0.9:
            v += 0.08
        pl = ((u * r * 0.55 + 20 + vn(0, ar / 30.0, seed + 2) * 4) % 6.0)
        if pl < 0.7:
            v -= 0.25
        moss = vn(xx / 7.0, yy / 7.0, seed + 8)
        col = tone(ROOTG, v + 0.04) if moss > 0.70 else tone(ROOT, v)
        n2 = vn(u * r / 3.0 + 5, ar / 9.0, seed + 11)
        if abs(n2 - 0.5) < 0.016 and d1 < 0.85:
            col = RUNE[2] if abs(n2 - 0.5) < 0.007 else RUNE[1]
        if d2 > 0.78:
            col = mix(col, RIMV, 0.30)
        if q > 0.90:
            col = mix(col, (3, 2, 5, 255), 0.6)
        return col
    return f


# ------------------------------------------------------------------ primitives
def spike(c, base, tip, wd, ramp):
    bx, by = base
    tx, ty = tip
    ln = math.hypot(tx - bx, ty - by) or 1.0
    nx, ny = -(ty - by) / ln, (tx - bx) / ln
    cells = _mask([(bx + nx * wd, by + ny * wd), (tx, ty), (bx - nx * wd, by - ny * wd)])
    if cells:
        lit_cells(c, cells, ramp)


def disc(c, cx, cy, r, col):
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                c.set(x, y, col)


def glow(c, cx, cy, col, radii=(7.0, 4.8, 3.0), alphas=(0.10, 0.20, 0.34)):
    r1 = radii[0]
    for y in range(int(cy - r1 - 1), int(cy + r1 + 2)):
        for x in range(int(cx - r1 - 1), int(cx + r1 + 2)):
            p = c.get(x, y)
            if p[3] == 0:
                continue
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            for rad, al in zip(radii[::-1], alphas[::-1]):
                if d <= rad:
                    c.set(x, y, mix(p, col, al))
                    break


def drip(c, x, y, ln):
    for k in range(ln):
        c.set(x, y + k, VENOM[1] if k % 3 else VENOM[0])
    c.set(x, y + ln, VENOM[3])
    c.set(x - 1, y + ln, VENOM[2])
    c.set(x, y + ln + 1, VENOM[2])
    c.set(x, y + ln + 2, VENOM[1])


def rot(p, h, th):
    ct, st = math.cos(th), math.sin(th)
    dx, dy = p[0] - h[0], p[1] - h[1]
    return (h[0] + dx * ct - dy * st, h[1] + dx * st + dy * ct)


# ------------------------------------------------------------------ the root
def root_x(y):
    return 72 + 5 * math.sin(y / 22.0) + 2 * math.sin(y / 7.3)


RUNES = {
    "f": [((0, 0), (0, 8)), ((0, 2), (4, 0)), ((0, 4), (4, 2))],
    "u": [((0, 0), (0, 8)), ((0, 0), (4, 2)), ((4, 2), (4, 8))],
    "th": [((0, 0), (0, 8)), ((0, 2), (4, 4)), ((4, 4), (0, 6))],
    "a": [((0, 0), (0, 8)), ((0, 0), (4, 2)), ((0, 3), (4, 5))],
    "z": [((2, 0), (2, 8)), ((2, 4), (0, 1)), ((2, 4), (4, 1))],
    "o": [((2, 0), (4, 2)), ((4, 2), (2, 4)), ((2, 4), (0, 2)), ((0, 2), (2, 0)), ((2, 4), (0, 8)), ((2, 4), (4, 8))],
}


def draw_rune(c, glyph, x0, y0, level):
    px = set()
    for (a, b) in RUNES[glyph]:
        x1, y1, x2, y2 = x0 + a[0], y0 + a[1], x0 + b[0], y0 + b[1]
        n = max(abs(x2 - x1), abs(y2 - y1), 1)
        for k in range(n + 1):
            px.add((int(round(x1 + (x2 - x1) * k / n)), int(round(y1 + (y2 - y1) * k / n))))
    for (x, y) in px:                                                        # halo first (2-step falloff), then the strokes
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (x + dx, y + dy) not in px:
                    p = c.get(x + dx, y + dy)
                    if p[3]:
                        c.set(x + dx, y + dy, mix(p, RUNE[1], 0.28 if (dx == 0 or dy == 0) else 0.14))
    for (x, y) in px:
        c.set(x, y, RUNE[max(1, min(3, level))] if (x + y) % 4 else RUNE[min(3, level + 1)])


def draw_root(c, frame):
    def rr(s):
        y = s * 206 + 8
        return 12.0 + 2.6 * math.sin(y * 0.13) + 1.5 * math.sin(y * 0.37 + 1.0) + 1.2 * max(0, (y - 190) / 30.0)
    pts = [(root_x(y), y) for y in range(8, 216, 16)]
    pts.append((root_x(214), 214))
    smp, tot = prep(pts, rr, 2.2, 10)
    stamp(c, smp, 0, len(smp), bark_shader(tot, 31))
    # side branches, a flared foot and rootlets
    for (y, ex, ey, rad, sd) in ((38, 30, 24, 4.6, 41), (92, 112, 78, 4.2, 42), (176, 112, 168, 3.8, 43), (30, 112, 14, 3.4, 44), (206, 22, 216, 5.0, 45), (208, 128, 216, 4.6, 46), (210, 76, 218, 3.8, 47)):
        x = root_x(y)
        mx, my = (x + ex) / 2.0, (y + ey) / 2.0 - 5
        bp, bt = prep([(x, y), (mx, my), (ex, ey)], lambda s, r_=rad: r_ * (1 - 0.85 * s) + 0.6, 1.5, 10)
        stamp(c, bp, 0, len(bp), bark_shader(bt, sd))
    for (x, y, ln) in ((104, 84, 10), (118, 76, 8), (112, 172, 12)):
        for k in range(ln):
            c.set(x + (1 if k % 5 == 4 else 0), y + k, ROOT[3 if k % 3 else 4])
    for k, (gl, ry) in enumerate((("f", 26), ("th", 62), ("a", 96), ("z", 140), ("u", 168))):
        lvl = (2, 3, 2, 1)[(frame + k) % 4]
        draw_rune(c, gl, int(root_x(ry) - 2), ry, lvl)


# ------------------------------------------------------------------ the wing stubs
def draw_wing(c, frame):
    fl = (0, -8, -3, 6)[frame]
    fa = math.radians(fl * 1.3)
    S = (142, 118)
    E = (128, 58 + fl * 0.3)
    Wr = (98, 16 + fl * 0.8)
    base = [(-66, 12), (-70, 48), (-50, 80), (-14, 98)]
    tips = []
    for (dx, dy) in base:
        tips.append(rot((Wr[0] + dx, Wr[1] + dy), Wr, fa * (1.0 if dx < -60 else 0.8)))
    poly = [S, E, Wr]
    seq = [Wr] + tips + [S]
    for a in range(len(seq) - 1):
        A, B = seq[a], seq[a + 1]
        n = 9
        mx, my = (A[0] + B[0]) / 2.0, (A[1] + B[1]) / 2.0
        depth = 0.0 if a == 0 else 0.26
        sag = (mx + (Wr[0] - mx) * depth, my + (Wr[1] - my) * depth)
        for k in range(1, n + (1 if a == len(seq) - 2 else 0)):
            t = k / float(n)
            x = (1 - t) ** 2 * A[0] + 2 * t * (1 - t) * sag[0] + t * t * B[0]
            y = (1 - t) ** 2 * A[1] + 2 * t * (1 - t) * sag[1] + t * t * B[1]
            if 1 <= a < 4 and 0 < k < n:
                j = _hash(a, k, 77) % 100
                dep = 0.0 if j < 45 else (4.0 if j < 75 else 9.0)       # torn notches
                x += (Wr[0] - x) * dep / 60.0
                y += (Wr[1] - y) * dep / 60.0
            poly.append((x, y))
    cells = _mask(poly)
    for (hx, hy, hr) in ((72, 70, 4.5), (98, 86, 3.4), (52, 52, 3.0)):
        for yy in range(int(hy - hr - 2), int(hy + hr + 3)):
            for xx in range(int(hx - hr - 2), int(hx + hr + 3)):
                if (xx - hx) ** 2 + (yy - hy) ** 2 <= (hr * (0.7 + 0.5 * (_hash(xx, yy, 5) % 10) / 10.0)) ** 2:
                    cells.discard((xx, yy))
    depth = _edge_depth(cells, 3)
    for (x, y) in cells:
        th = math.atan2(y - Wr[1], x - Wr[0])
        dist = math.hypot(x - Wr[0], y - Wr[1])
        v = 0.74 - dist / 95.0 * 0.40 + (vn(x / 6.0, y / 6.0, 12) - 0.5) * 0.28
        v += 0.10 * math.sin(th * 7.0 + 0.5)                                # soft folds between fingers
        d = depth.get((x, y), 9)
        col = tone(MEMB, v)
        if d == 1:
            col = mix(tone(MEMB, v + 0.12), RIMV, 0.30)
        elif d == 2 and v < 0.5:
            col = mix(col, RIMV, 0.10)
        c.set(x, y, col)
    # bones: arm and finger bones end exactly at the membrane tips
    def bone(pts, r0, r1):
        sm, t = prep(pts, lambda s: r0 + (r1 - r0) * s, 1.3, 10)
        stamp(c, sm, 0, len(sm), bone_shader(t, BONE, 4.0, RIMV))
    bone([S, E, Wr], 4.0, 2.8)
    for k, tp in enumerate(tips):
        mx, my = (Wr[0] + tp[0]) / 2.0, (Wr[1] + tp[1]) / 2.0
        L = math.hypot(tp[0] - Wr[0], tp[1] - Wr[1]) or 1.0
        nx, ny = -(tp[1] - Wr[1]) / L, (tp[0] - Wr[0]) / L
        bw = 2.5 * (1 if k < 2 else -1)
        bone([Wr, (mx + nx * bw, my + ny * bw), tp], 2.2, 0.9)
        disc(c, mx + nx * bw, my + ny * bw, 1.6, BONE[4])                     # knuckle
    disc(c, Wr[0], Wr[1], 3.4, BONE[3])
    disc(c, Wr[0] - 1, Wr[1] - 1, 1.4, BONE[5])
    disc(c, E[0], E[1], 2.6, BONE[2])
    spike(c, (Wr[0] - 1, Wr[1] - 1), (Wr[0] + 1, Wr[1] - 12), 2.0, BONE)         # wrist claw


# ------------------------------------------------------------------ head
def rotten(base, seed, thr=0.64):
    def f(sm, u, q, xx, yy, d1, d2, nb):
        col = base(sm, u, q, xx, yy, d1, d2, nb)
        if q > 0.9:
            return col
        n = vn(xx / 7.0, yy / 7.0, seed) * 0.8 + vn(xx / 3.0, yy / 3.0, seed + 3) * 0.2
        if n > thr + 0.07:
            return tone(BONE, 0.14 + 0.8 * d1)
        if n > thr:
            return tone(FLESH, 0.25 + 0.55 * d1)
        return col
    return f


def head(c, Hp, ang, op, frame, S=100.0):
    K = S / 70.0
    a = math.radians(ang)
    d = (math.cos(a), math.sin(a))
    pb = (-math.sin(a), math.cos(a))                                         # "up" of the skull (head faces left)
    bl = (-pb[0], -pb[1])

    def at(t, side=0.0):
        return (Hp[0] + d[0] * t * S + pb[0] * side * S, Hp[1] + d[1] * t * S + pb[1] * side * S)

    th = -math.radians(op)
    hinge = at(0.12, -0.10)

    def rup(t):
        return K * lerpk(((0, 12.5), (0.25, 13.2), (0.5, 9.8), (0.8, 7.8), (1.0, 7.0)), t)

    def hrot(p):
        return rot(p, hinge, th)

    # far horn and the frill spines behind the skull
    hp = [at(0.12, 0.14), at(0.0, 0.34), at(-0.25, 0.50), at(-0.52, 0.44)]
    sm, t = prep(hp, lambda s: 4.6 * K * (1 - s) + 0.7, 1.3, 12)
    stamp(c, sm, 0, len(sm), bone_shader(t, BONE_D, 4.6))
    for k, (side, ln) in enumerate(((0.10, 0.42), (0.02, 0.38), (-0.06, 0.34), (-0.14, 0.30))):
        b0 = at(-0.02, side)
        tip = (b0[0] - d[0] * S * ln + bl[0] * S * (0.04 + 0.07 * k), b0[1] - d[1] * S * ln + bl[1] * S * (0.04 + 0.07 * k))
        spike(c, b0, tip, 3.6 - k * 0.5, MEMB)
    # mouth interior
    cl = [((0.12, -0.17), 9.0 * K), ((0.35, -0.25), 8.0 * K), ((0.65, -0.21), 6.0 * K), ((0.97, -0.17), 4.2 * K)]
    jp = [hrot(at(t, sd)) for (t, sd), _ in cl]
    jtop = []
    for (tt, sd), r_ in cl:
        jtop.append(hrot((at(tt, sd)[0] + pb[0] * r_ * 0.85, at(tt, sd)[1] + pb[1] * r_ * 0.85)))
    up_under = [at(t, -rup(t) / S * 0.9) for t in (0.14, 0.4, 0.7, 0.98)]
    cells = _mask(up_under + jtop[::-1])
    if op > 3 and cells:
        for (x, y) in cells:
            dd = math.hypot(x - hinge[0], y - hinge[1]) / K
            if dd < 6:
                col = VENOM[3] if dd < 3 else VENOM[2]
            elif dd < 11:
                col = VENOM[1]
            elif dd < 16:
                col = VENOM[0]
            else:
                col = MOUTH[max(0, min(4, 3 - int((dd - 16) / 14.0)))]
            c.set(x, y, col)
        tb, tt = jtop[1], jtop[3]
        tp, tq = prep([(tb[0], tb[1] - 1), ((tb[0] + tt[0]) / 2.0, (tb[1] + tt[1]) / 2.0 - 2), (tt[0] - 5 * d[0] * -1, tt[1] - 1)], lambda s: (3.2 - 2.0 * s) * K, 1.2, 8)
        stamp(c, tp, 0, len(tp), lambda sm_, u, q, xx, yy, d1, d2, nb: tone(MOUTH, 0.35 + 0.65 * d1))
    # lower jaw: rotting, with exposed bone
    jsm, jt = prep(jp, lambda s: K * lerpk(((0, 9.0), (0.3, 8.2), (0.7, 6.0), (1.0, 4.2)), s), 1.3, 14)
    stamp(c, jsm, 0, len(jsm), rotten(skin(jt, 21, HEAD, HEADV, PALE, BONE, 5.0, None, False, 0.62, RIMV), 61, 0.68))
    # lower teeth: two ranks
    lt = ((0.22, 6), (0.30, 9), (0.38, 6), (0.46, 7), (0.54, 10), (0.62, 6), (0.70, 8), (0.78, 6), (0.86, 9), (0.94, 12))
    for t, ln in lt:
        i = int(t * (len(jsm) - 1))
        x, y, r_, tx_, ty_, _ = jsm[i]
        up = rot((x + pb[0], y + pb[1]), (x, y), th)
        ux, uy = up[0] - x, up[1] - y
        ln = ln * 1.15
        spike(c, (x + ux * r_ * 0.7, y + uy * r_ * 0.7), (x + ux * (r_ + ln) + tx_ * 2.5, y + uy * (r_ + ln) + ty_ * 2.5), 1.8, BONE)
    # chin beard: rotting tendrils
    for k, (t, sd, ln) in enumerate(((0.26, -0.34, 34), (0.46, -0.34, 28), (0.66, -0.30, 24), (0.86, -0.26, 20))):
        b0 = hrot(at(t, sd))
        sw = math.sin(frame * math.pi / 2 + k * 1.3) * 3.5
        tip = (b0[0] - d[0] * 10 + sw, b0[1] + ln)
        mid = ((b0[0] + tip[0]) / 2.0 + 3, (b0[1] + tip[1]) / 2.0)
        tp, tq = prep([b0, mid, tip], lambda s: 2.6 * (1 - s) + 0.6, 1.2, 8)
        stamp(c, tp, 0, len(tp), bone_shader(tq, MEMB, 3.6))
    # upper head
    usm, ut = prep([at(-0.04, 0.02), at(0.2, 0.05), at(0.55, 0.02), at(1.0, -0.01)], lambda s: K * lerpk(((0, 11.0), (0.2, 13.4), (0.5, 9.8), (0.8, 7.8), (1.0, 7.0)), s), 1.3, 14)
    stamp(c, usm, 0, len(usm), rotten(skin(ut, 23, HEAD, None, HEADV, BONE, 5.6, None, True, 0.66, RIMV), 63, 0.76))
    # upper teeth and fangs: a full row
    tipf = []
    ut_ = ((0.20, 6), (0.27, 8), (0.34, 6), (0.41, 9), (0.48, 6), (0.55, 8), (0.62, 7), (0.70, 6), (0.78, 9), (0.86, 7), (0.92, 21), (0.99, 12))
    for t, ln in ut_:
        b0 = at(t, -rup(t) / S * 0.92)
        tip = (b0[0] + bl[0] * ln + d[0] * 1.5, b0[1] + bl[1] * ln + d[1] * 1.5)
        spike(c, b0, tip, 1.7 if ln < 12 else 2.9, BONE)
        if ln >= 12:
            tipf.append(tip)
    # near horn, brow, crest
    hp = [at(0.05, 0.17), at(-0.18, 0.38), at(-0.46, 0.44), at(-0.68, 0.26)]
    sm, t = prep(hp, lambda s: 6.4 * (1 - s) + 0.8, 1.3, 12)
    stamp(c, sm, 0, len(sm), bone_shader(t, BONE, 4.8, RIMV))
    bp, bq = prep([at(0.46, 0.15), at(0.30, 0.20), at(0.10, 0.24)], lambda s: 4.2 - 2.0 * s, 1.2, 8)
    stamp(c, bp, 0, len(bp), bone_shader(bq, BONE, 3.2, RIMV))                  # heavy brow ridge
    for k, (t, ln) in enumerate(((0.18, 21), (0.08, 24), (-0.02, 22), (-0.12, 18), (-0.22, 13))):
        b0 = at(t, 0.20)
        tip = (b0[0] - d[0] * ln * 0.7 + pb[0] * ln * 0.8, b0[1] - d[1] * ln * 0.7 + pb[1] * ln * 0.8)
        spike(c, b0, tip, 2.8, BONE_D + [BONE[3]])
    spike(c, at(0.92, 0.09), at(0.86, 0.27), 2.0, BONE)                        # nose horn
    spike(c, at(0.62, 0.11), at(0.58, 0.21), 1.6, BONE)
    for k in range(4):
        b0 = at(0.5 + k * 0.1, 0.10)
        c.line(b0[0], b0[1], b0[0] + pb[0] * 5 - d[0] * 3, b0[1] + pb[1] * 5 - d[1] * 3, HEAD[1])
    # eye: socket, angry slant, glowing iris, slit pupil
    ex, ey = at(0.31, 0.08)
    ix, iy = int(ex), int(ey)
    pulse = (0, 1, 0, -1)[frame]
    for yy in range(-6, 7):
        for xx in range(-10, 11):
            yq = yy + 0.25 * xx
            if (xx / 9.0) ** 2 + (yq / 5.2) ** 2 <= 1:
                c.set(ix + xx, iy + yy, HEAD[0])
    for yy in range(-6, 7):
        for xx in range(-10, 11):
            yq = yy + 0.25 * xx
            q_ = (xx / 7.6) ** 2 + (yq / 3.6) ** 2
            if q_ <= 1:
                c.set(ix + xx, iy + yy, VENOM[2] if q_ > 0.7 else (VENOM[3] if q_ > 0.30 else VENOM[4]))
    for yy in range(-4, 5):
        for xx in (-1, 0):
            yq = yy + 0.25 * xx
            if abs(yq) <= 3.5:
                c.set(ix + xx, iy + yy, VENOM[0])
    for xx in range(-11, 12):                                                   # brow shadow and bone lip
        yb = iy - 6 - int(round(-0.25 * xx * -1)) if False else iy - 6 + int(round(0.25 * xx))
        c.set(ix + xx, yb, HEAD[0])
        c.set(ix + xx, yb - 1, BONE[2])
    glow(c, ex, ey, LIME, (11.0 + pulse, 7.5, 4.5), (0.10, 0.20, 0.34))
    if op > 3:
        glow(c, hinge[0], hinge[1], hexc("#8ee03a"), (10.0, 7.0, 4.5), (0.08, 0.16, 0.28))
    # venom drips
    for k, tf in enumerate(tipf):
        drip(c, int(tf[0]), int(tf[1]), 3 + (frame * 7 + k * 9 + 3) % 17)
    jt_ = jsm[-1]
    drip(c, int(jt_[0]), int(jt_[1] + jt_[2]), 3 + (frame * 5 + 9) % 18)
    jm = jsm[int(0.5 * (len(jsm) - 1))]
    drip(c, int(jm[0]), int(jm[1] + jm[2]), 2 + (frame * 3 + 5) % 12)
    return at(0.95, -0.02)


# ------------------------------------------------------------------ debris and sap at the bite
def bite_fx(c, tip, frame):
    if frame == 0:
        return
    n = (0, 5, 11, 7)[frame]
    for k in range(n):
        h = _hash(k, frame, 91)
        ang = math.radians(-70 + (h % 100) * 1.0)
        dist = 5 + (h // 100 % 14) * (1.0 + 0.3 * frame)
        x = tip[0] + 6 + math.cos(ang) * dist * 0.9
        y = tip[1] + 4 + math.sin(ang) * dist - 8
        col = BONE[3] if k % 3 == 0 else (ROOT[5] if k % 3 == 1 else RUNE[2])
        c.set(int(x), int(y), col)
        if k % 2 == 0:
            c.set(int(x) + 1, int(y), col)
    glow(c, tip[0], tip[1], RUNE[2], (9.0, 6.0, 3.5), (0.12, 0.22, 0.38))
    for k in range(3 + frame * 2):
        c.set(int(tip[0]) + 5, int(tip[1]) + 4 + k, RUNE[2] if k % 2 else RUNE[1])


# ------------------------------------------------------------------ wisps
def ghost(c, x, y, R, ph, face, up):
    sgn = -1.0 if up else 1.0
    N = 14
    path = []
    for j in range(N + 1):
        t = j / float(N)
        path.append((x + math.sin(ph + t * 5.0) * R * 0.9 * t, y + sgn * (R * 0.4 + t * R * 3.4), R * (1 - t) ** 0.85 + 0.3 * (1 - t)))
    for lay, (k, col) in enumerate(((1.0, WISP[0]), (0.86, WISP[1]), (0.58, WISP[2]), (0.28, WISP[3]))):
        for j, (px, py, r_) in enumerate(path):
            rr = r_ * k + (1.0 if lay == 0 else 0.0)
            if lay == 3 and j > 6:
                break
            if rr >= 0.6:
                disc(c, px, py, rr, col)
        if lay == 0:
            disc(c, x, y, R + 1.0, WISP[0])
        else:
            disc(c, x, y, R * k, col)
    if face:
        eye = hexc("#03201e")
        ey = int(y - R * 0.2)
        for ex in (int(x - R * 0.42), int(x + R * 0.42)):
            c.set(ex, ey, eye)
            c.set(ex, ey + 1, eye)
            c.set(ex + (1 if ex > x else -1) * 0, ey - 1, eye)
        my = int(y + R * 0.45)
        for yy in range(-1, 3):
            for xx in range(-1, 2):
                if (xx / 1.6) ** 2 + (yy / 2.0 - 0.3) ** 2 <= 1:
                    c.set(int(x) + xx, my + yy, eye)
        c.set(int(x), my + 1, WISP[1])
    glow(c, x, y, WISP[2], (R * 2.6, R * 1.9, R * 1.4), (0.10, 0.18, 0.28))


def draw_wisps(c, frame):
    base = [(224, 104, 5.2, 1, 0), (246, 130, 3.4, 0, 1), (206, 142, 4.4, 1, 0), (118, 96, 4.0, 1, 0), (28, 176, 3.6, 0, 1)]
    for k, (bx, by, R, face, up) in enumerate(base):
        ph = 2 * math.pi * (frame / 4.0 + k * 0.29)
        x = bx + 6 * math.cos(ph)
        y = by + 7 * math.sin(ph)
        ghost(c, x, y, R, ph, face, up)


# ------------------------------------------------------------------ cleanup
def despeckle(c):
    src = list(c.px)
    w, h = c.w, c.h
    for y in range(h):
        for x in range(w):
            p = src[y * w + x]
            nb = []
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                nb.append(src[ny * w + nx] if 0 <= nx < w and 0 <= ny < h else (0, 0, 0, 0))
            cnt = sum(1 for q in nb if q[3])
            if p[3] and cnt <= 1:
                c.px[y * w + x] = (0, 0, 0, 0)
            elif not p[3] and cnt >= 3:
                c.px[y * w + x] = [q for q in nb if q[3]][0]


# ------------------------------------------------------------------ the boss
def boss_nidhogg(frame, w=W_DEFAULT, h=H_DEFAULT):
    f = frame % 4
    c = Canvas(w, h)
    ph = f * math.pi / 2.0
    hx = (8, -2, -10, -2)[f]                    # recoil, lunge, bite, tear back
    hy = (-8, -2, 0, 4)[f]
    ang = (158, 165, 168, 176)[f]
    op = (30, 22, 3, 13)[f]

    ctrl = [(262, 150), (258, 180), (240, 192), (205, 198), (165, 197), (128, 190), (98, 192), (72, 188), (46, 176), (26, 158), (30, 138), (52, 124),
            (76, 122), (104, 120), (134, 126), (156, 120), (168, 104), (172, 90), (182 + hx, 76 + hy)]
    pts = []
    for i, (x, y) in enumerate(ctrl):
        k = i / float(len(ctrl) - 1)
        amp = 5.0 * math.sin(k * math.pi)
        pts.append((x + 1.5 * amp * math.cos(ph + i * 0.9), y + amp * math.sin(ph + i * 0.9) * (0.0 if 7 <= i <= 8 or 12 <= i <= 13 else 1.0)))

    def rb(s):
        t = min(1.0, s / 0.30)
        r = 2.4 + 13.6 * (t * t * (3 - 2 * t)) ** 0.8
        if s > 0.74:
            u = (s - 0.74) / 0.26
            r -= 2.2 * u * u * (3 - 2 * u)
        return r

    smp, tot = prep(pts, rb, 2.0, 16)
    n = len(smp)
    back = [i for i in range(n // 2, n) if 28 < smp[i][0] < 118 and smp[i][1] < 152]
    a, b = (back[0], back[-1]) if back else (n // 2, n // 2 + 1)
    sh = skin(tot, 7, GREEN, VIOLET, PALE, BONE, 5.0, (0.575, 0.645), True, 0.60, RIMV)

    def spines(lo, hi):
        for i in range(lo, hi, 9):
            x, y, r, tx, ty, ar = smp[i]
            s = ar / tot
            if s < 0.2 or s > 0.985:
                continue
            nx, ny = ty, -tx
            if nx * BDIR[0] + ny * BDIR[1] > 0:
                nx, ny = -nx, -ny
            if abs(nx * BDIR[0] + ny * BDIR[1]) < 0.4:
                continue
            L = 4.5 + r * 0.55 * (1 + 0.5 * ((_hash(i, 1, 4) % 10) / 10.0))
            spike(c, (x + nx * r * 0.75, y + ny * r * 0.75), (x + nx * (r + L) - tx * L * 0.7, y + ny * (r + L) - ty * L * 0.7), max(1.5, r * 0.17), BONE_D + [BONE[3], BONE[4]])

    draw_wing(c, f)
    stamp(c, smp, a, b + 1, sh)
    spines(a, b + 1)
    draw_root(c, f)
    stamp(c, smp, 0, a + 8, sh)
    stamp(c, smp, b - 8, n, sh)
    spines(0, a + 1)
    spines(b + 1, n - 6)
    # tail barb
    x, y, r, tx, ty, ar = smp[0]
    spike(c, (x, y), (x - tx * 14 + 2, y - ty * 14), 2.4, BONE)
    # ragged flesh wounds: bone shards
    hp = head(c, smp[-1][:2], ang, op, f)
    bite_fx(c, hp, f)
    draw_wisps(c, f)
    despeckle(c)
    outline_sel(c, 0.26)
    for i_, q_ in enumerate(c.px):                                         # coarse snap keeps quantize fast
        if q_[3]:
            c.px[i_] = (q_[0] // 8 * 8 + 4, q_[1] // 8 * 8 + 4, q_[2] // 8 * 8 + 4, 255)
    quantize(c, 100)
    return c
