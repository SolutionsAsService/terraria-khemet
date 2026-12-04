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


GREEN = P("#050a08", "#0f1d17", "#1b3a2b", "#2a5636", "#41713a", "#678f40", "#93ac58", "#c0c888")
VIOLET = P("#0a0710", "#1a1126", "#2e1c42", "#47285e", "#65387a", "#855098", "#a870b4", "#cf9ed2")
PALE = P("#1c1818", "#3a322e", "#665c48", "#948762", "#bfb386", "#e6dca8")
BONE = P("#1e1818", "#4a3d33", "#80704f", "#b6a37a", "#dccf9f", "#f6efc8")
BONE_D = P("#120e10", "#2c2428", "#4c3f3a", "#75664f", "#a39371")
HEAD = P("#0b0c09", "#1b1d14", "#34382a", "#555a3b", "#7e8450", "#aaae6c", "#d2d392")
HEADV = P("#0c0910", "#1d1626", "#352740", "#523a5c", "#765080", "#a07aa4", "#c8aacb")
MEMB = P("#0b0713", "#1a0f26", "#2c1a3c", "#412855", "#5a3a70", "#785489", "#9a76a8")
ROOT = P("#050407", "#0d0a10", "#18121a", "#26191f", "#3a251f", "#573626", "#7c4d33")
ROOTG = P("#050a07", "#0c1810", "#16291a", "#243f22", "#38592c", "#5a7c3a")
VENOM = P("#1c4a10", "#3c8c1c", "#76d628", "#b8f54a", "#eaff9a")
RUNE = P("#0b3a2c", "#157a58", "#34d89a", "#a6ffd6")
MOUTH = P("#12060e", "#2a0c1e", "#4e1530", "#7a2244", "#a63a58")
WISP = P("#12604c", "#2fa882", "#82ecb8", "#e2fff0")
RIMV = hexc("#9af23c")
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
        if nb > 0.46:                                                       # ventral plates
            row = ar / (ss * 1.2)
            ri = math.floor(row)
            fb = row - ri
            v = v * 0.95 + ((_hash(ri, 3, seed) % 100) - 50) / 800.0
            if fb > 0.78:
                v -= 0.32
            elif fb < 0.16:
                v += 0.10
            if abs(nb - 0.46) < 0.08:
                v -= 0.2
            col = tone(pale, v)
        elif armor and nb < -0.70 and s > 0.1:                              # dorsal bone armour
            row = ar / (ss * 1.7)
            ri = math.floor(row)
            fb = row - ri
            v = v * 0.9 + 0.08 + ((_hash(ri, 9, seed) % 100) - 50) / 700.0
            if fb > 0.80:
                v -= 0.38
            elif fb < 0.2:
                v += 0.10
            col = tone(plate, v)
        else:
            exposed = False
            if ribs and ribs[0] < s < ribs[1] and -0.55 < nb < 0.40:
                mid = (ribs[0] + ribs[1]) / 2.0
                half = (ribs[1] - ribs[0]) / 2.0
                if abs(s - mid) < half * (0.62 + 0.55 * vn(u * 3.0 + 7, ar / 11.0, seed + 5)):
                    exposed = True
            if exposed:
                rr = ar / 6.2 + u * u * 1.5
                fb = rr - math.floor(rr)
                if fb < 0.56:
                    t = fb / 0.56
                    vv = 0.15 + 0.80 * d1 * (0.65 + 0.35 * (1 - abs(t - 0.42) * 1.8))
                    col = tone(BONE, vv)
                else:
                    col = tone(VIOLET, 0.16 + 0.25 * d1 + (0.1 if fb < 0.66 else 0.0))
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
                    if b > blot:
                        rp = ramp2
                col = tone(rp, v)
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
        moss = vn(xx / 7.0, yy / 7.0, seed + 8)
        col = tone(ROOTG, v + 0.04) if moss > 0.70 else tone(ROOT, v)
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
        y = s * 232 - 6
        return 10.5 + 2.6 * math.sin(y * 0.13) + 1.5 * math.sin(y * 0.37 + 1.0) + 1.2 * max(0, (y - 190) / 30.0)
    pts = [(root_x(y), y) for y in range(-6, 228, 16)]
    smp, tot = prep(pts, rr, 2.2, 10)
    stamp(c, smp, 0, len(smp), bark_shader(tot, 31))
    # side branches, a flared foot and rootlets
    for (y, ex, ey, rad, sd) in ((38, 30, 24, 4.6, 41), (92, 112, 78, 4.2, 42), (176, 112, 168, 3.8, 43), (30, 112, 14, 3.4, 44), (206, 22, 216, 5.0, 45), (208, 128, 216, 4.6, 46), (210, 76, 218, 3.8, 47)):
        x = root_x(y)
        mx, my = (x + ex) / 2.0, (y + ey) / 2.0 - 5
        bp, bt = prep([(x, y), (mx, my), (ex, ey)], lambda s, r_=rad: r_ * (1 - 0.85 * s) + 0.6, 1.5, 10)
        stamp(c, bp, 0, len(bp), bark_shader(bt, sd))
    for (x, y, ln) in ((34, 28, 14), (30, 33, 9), (104, 84, 10), (118, 76, 8), (112, 172, 12)):
        for k in range(ln):
            c.set(x + (1 if k % 5 == 4 else 0), y + k, ROOT[3 if k % 3 else 4])
    for k, (gl, ry) in enumerate((("f", 26), ("th", 62), ("a", 96), ("z", 140), ("u", 168))):
        lvl = (2, 3, 2, 1)[(frame + k) % 4]
        draw_rune(c, gl, int(root_x(ry) - 2), ry, lvl)


# ------------------------------------------------------------------ the wing stubs
def draw_wing(c, frame):
    fl = (0, -8, -3, 6)[frame]
    S = (142, 118)
    E = (128, 58 + fl * 0.3)
    Wr = (98, 14 + fl * 0.8)
    tips = [(28, 24 + fl * 1.1), (22, 66 + fl * 0.8), (44, 100 + fl * 0.4), (84, 116 + fl * 0.1)]
    poly = [S, E, Wr]
    seq = [Wr] + tips + [S]
    for a in range(len(seq) - 1):
        A, B = seq[a], seq[a + 1]
        mid = ((A[0] + B[0]) / 2.0 + (Wr[0] - (A[0] + B[0]) / 2.0) * 0.0, (A[1] + B[1]) / 2.0)
        sag = ((A[0] + B[0]) / 2.0 * 0.80 + 0.20 * 112, (A[1] + B[1]) / 2.0 * 0.80 + 0.20 * 74)
        n = 7
        for k in range(1, n + (1 if a == len(seq) - 2 else 0)):
            t = k / float(n)
            x = (1 - t) ** 2 * A[0] + 2 * t * (1 - t) * sag[0] + t * t * B[0]
            y = (1 - t) ** 2 * A[1] + 2 * t * (1 - t) * sag[1] + t * t * B[1]
            if a < 3 and 0 < k < n:
                j = _hash(a, k, 77) % 100
                dep = 0.0 if j < 40 else (5.0 if j < 70 else 9.0)
                x += (sag[0] - x) * dep / 40.0
                y += (sag[1] - y) * dep / 40.0
            poly.append((x, y))
    cells = _mask(poly)
    for (hx, hy, hr) in ((70, 66, 4.5), (96, 82, 3.4), (48, 52, 3.0)):          # torn holes
        for yy in range(int(hy - hr - 2), int(hy + hr + 3)):
            for xx in range(int(hx - hr - 2), int(hx + hr + 3)):
                if (xx - hx) ** 2 + (yy - hy) ** 2 <= (hr * (0.7 + 0.5 * (_hash(xx, yy, 5) % 10) / 10.0)) ** 2:
                    cells.discard((xx, yy))
    depth = _edge_depth(cells, 3)
    for (x, y) in cells:
        th = math.atan2(y - Wr[1], x - Wr[0])
        v = 0.70 - (x - 20) / 260.0 * 0.45 - (y - 8) / 150.0 * 0.28
        v += (vn(x / 6.0, y / 6.0, 12) - 0.5) * 0.3
        fr = (th * 8.0) % 1.0
        if fr < 0.13:
            v -= 0.20
        d = depth.get((x, y), 9)
        if d == 1:
            v += 0.10
        c.set(x, y, tone(MEMB, v))
    # bones
    def bone(pts, r0, r1, sd):
        sm, t = prep(pts, lambda s: r0 + (r1 - r0) * s, 1.3, 10)
        stamp(c, sm, 0, len(sm), bone_shader(t, BONE, 4.0))
    bone([S, E, Wr], 4.2, 2.6, 1)
    for tp in tips:
        mx, my = (Wr[0] + tp[0]) / 2.0 + 2, (Wr[1] + tp[1]) / 2.0 - 3
        bone([Wr, (mx, my), tp], 2.3, 0.8, 2)
    disc(c, Wr[0], Wr[1], 3.2, BONE[3])
    disc(c, E[0], E[1], 2.6, BONE[2])
    spike(c, (Wr[0] - 1, Wr[1] - 1), (Wr[0] - 6, Wr[1] - 11), 2.0, BONE)         # wrist claw


# ------------------------------------------------------------------ head
def head(c, Hp, ang, op, frame):
    S = 70.0
    a = math.radians(ang)
    d = (math.cos(a), math.sin(a))
    pb = (math.sin(a), -math.cos(a))
    bl = (-pb[0], -pb[1])

    def at(t, side=0.0):
        return (Hp[0] + d[0] * t * S + pb[0] * side * S, Hp[1] + d[1] * t * S + pb[1] * side * S)

    th = math.radians(op)
    hinge = at(0.12, -0.10)

    def rup(t):
        return lerpk(((0, 12.5), (0.25, 13.2), (0.5, 9.8), (0.8, 7.8), (1.0, 7.0)), t)

    def hrot(p):
        return rot(p, hinge, th)

    # far horn and the frill spines behind the skull
    hp = [at(0.12, 0.14), at(-0.02, 0.56), at(-0.34, 0.82), at(-0.64, 0.74)]
    sm, t = prep(hp, lambda s: 4.2 * (1 - s) + 0.7, 1.3, 12)
    stamp(c, sm, 0, len(sm), bone_shader(t, BONE_D, 4.6))
    for k, (side, ln) in enumerate(((0.02, 0.62), (-0.08, 0.55), (-0.18, 0.5))):
        b0 = at(-0.02, side)
        tip = (b0[0] - d[0] * S * ln + bl[0] * S * (0.08 + 0.07 * k), b0[1] - d[1] * S * ln + bl[1] * S * (0.08 + 0.07 * k))
        spike(c, b0, tip, 3.4 - k * 0.5, MEMB)
    # mouth interior
    jl = 0.86 * S
    cl = [((0.12, -0.17), 9.0), ((0.35, -0.25), 8.0), ((0.65, -0.21), 6.0), ((0.97, -0.17), 4.2)]
    jp = [hrot(at(t, sd)) for (t, sd), _ in cl]
    jtop = []
    for (tt, sd), r_ in cl:
        jtop.append(hrot((at(tt, sd)[0] + pb[0] * r_ * 0.85, at(tt, sd)[1] + pb[1] * r_ * 0.85)))
    up_under = [at(t, -rup(t) / S * 0.9) for t in (0.14, 0.4, 0.7, 0.98)]
    cells = _mask(up_under + jtop[::-1])
    if op > 3 and cells:
        for (x, y) in cells:
            dd = math.hypot(x - hinge[0], y - hinge[1])
            if dd < 6:
                col = VENOM[3] if dd < 3 else VENOM[2]
            elif dd < 11:
                col = VENOM[1]
            elif dd < 16:
                col = VENOM[0]
            else:
                col = MOUTH[max(0, min(4, 3 - int((dd - 16) / 14.0)))]
            c.set(x, y, col)
        tb = jtop[1]
        tt = jtop[3]
        tp, tq = prep([(tb[0], tb[1] - 1), ((tb[0] + tt[0]) / 2.0, (tb[1] + tt[1]) / 2.0 - 2), (tt[0] - 5, tt[1] - 1)], lambda s: 3.2 - 2.0 * s, 1.2, 8)
        stamp(c, tp, 0, len(tp), lambda sm_, u, q, xx, yy, d1, d2, nb: tone(MOUTH, 0.35 + 0.65 * d1))
    # lower jaw
    jsm, jt = prep(jp, lambda s: lerpk(((0, 9.0), (0.3, 8.2), (0.7, 6.0), (1.0, 4.2)), s), 1.3, 14)
    stamp(c, jsm, 0, len(jsm), skin(jt, 21, HEAD, HEADV, PALE, BONE, 5.0, None, False, 0.62, RIMV))
    # lower teeth
    for t, ln in ((0.30, 6), (0.52, 8), (0.72, 6), (0.93, 9)):
        i = int(t * (len(jsm) - 1))
        x, y, r_, tx_, ty_, _ = jsm[i]
        up = rot((x + pb[0], y + pb[1]), (x, y), th)
        ux, uy = up[0] - x, up[1] - y
        spike(c, (x + ux * r_ * 0.7, y + uy * r_ * 0.7), (x + ux * (r_ + ln) + tx_ * 2.5, y + uy * (r_ + ln) + ty_ * 2.5), 1.6, BONE)
    # chin beard: rotting tendrils
    for k, (t, sd, ln) in enumerate(((0.30, -0.34, 26), (0.58, -0.32, 22), (0.84, -0.26, 17))):
        b0 = hrot(at(t, sd))
        sw = math.sin(frame * math.pi / 2 + k * 1.3) * 3.0
        tip = (b0[0] - d[0] * 8 + sw, b0[1] + ln)
        mid = ((b0[0] + tip[0]) / 2.0 - 3, (b0[1] + tip[1]) / 2.0)
        tp, tq = prep([b0, mid, tip], lambda s: 2.2 * (1 - s) + 0.6, 1.2, 8)
        stamp(c, tp, 0, len(tp), bone_shader(tq, MEMB, 3.6))
    # upper head
    usm, ut = prep([at(-0.04, 0.02), at(0.2, 0.05), at(0.55, 0.02), at(1.0, -0.01)], lambda s: lerpk(((0, 11.0), (0.2, 13.4), (0.5, 9.8), (0.8, 7.8), (1.0, 7.0)), s), 1.3, 14)
    stamp(c, usm, 0, len(usm), skin(ut, 23, HEAD, None, HEADV, BONE, 5.6, None, True, 0.66, RIMV))
    # upper teeth and fangs
    tipf = None
    for t, ln in ((0.30, 7), (0.45, 5), (0.58, 9), (0.74, 6), (0.88, 14), (0.99, 8)):
        b0 = at(t, -rup(t) / S * 0.92)
        tip = (b0[0] + bl[0] * ln + d[0] * 1.5, b0[1] + bl[1] * ln + d[1] * 1.5)
        spike(c, b0, tip, 1.5 if ln < 10 else 2.5, BONE)
        if ln == 14:
            tipf = tip
        if ln == 8 and t > 0.95:
            tipl = tip
    # near horn, brow, crest
    hp = [at(0.05, 0.17), at(-0.25, 0.44), at(-0.62, 0.48), at(-0.98, 0.20)]
    sm, t = prep(hp, lambda s: 5.4 * (1 - s) + 0.7, 1.3, 12)
    stamp(c, sm, 0, len(sm), bone_shader(t, BONE, 4.8, RIMV))
    spike(c, at(0.44, 0.15), at(0.10, 0.36), 2.8, BONE)
    for k, (t, ln) in enumerate(((0.16, 15), (0.02, 17), (-0.10, 13))):
        b0 = at(t, 0.19)
        tip = (b0[0] - d[0] * ln * 0.7 + pb[0] * ln * 0.8, b0[1] - d[1] * ln * 0.7 + pb[1] * ln * 0.8)
        spike(c, b0, tip, 2.4, BONE_D + [BONE[3]])
    spike(c, at(0.93, 0.08), at(0.88, 0.22), 1.5, BONE)                        # nose horn
    # scar plate across the snout
    for k in range(3):
        b0 = at(0.5 + k * 0.1, 0.10)
        c.line(b0[0], b0[1], b0[0] + pb[0] * 4 - d[0] * 2, b0[1] + pb[1] * 4 - d[1] * 2, HEAD[1])
    # eye: socket, glowing slit, three-step glow
    ex, ey = at(0.31, 0.07)
    pulse = (0, 1, 0, -1)[frame]
    for yy in range(-3, 4):
        for xx in range(-5, 6):
            if (xx / 6.2) ** 2 + (yy / 3.6) ** 2 <= 1:
                c.set(int(ex) + xx, int(ey) + yy, HEAD[0])
    for yy in range(-2, 3):
        for xx in range(-5, 6):
            q_ = (xx / 5.2) ** 2 + (yy / 2.5) ** 2
            if q_ <= 1:
                c.set(int(ex) + xx, int(ey) + yy, VENOM[3] if q_ > 0.45 else VENOM[4])
    c.set(int(ex), int(ey) - 1, VENOM[0]); c.set(int(ex), int(ey), VENOM[0]); c.set(int(ex), int(ey) + 1, VENOM[0])
    for xx in range(-5, 6):
        c.set(int(ex) + xx, int(ey) - 3, HEAD[1])                              # heavy brow shadow
    glow(c, ex, ey, hexc("#c4f840"), (8.0 + pulse, 5.4, 3.4), (0.10, 0.20, 0.34))
    # throat glow on jaw skin
    if op > 3:
        glow(c, hinge[0], hinge[1], hexc("#8ee03a"), (8.0, 5.5, 3.5), (0.08, 0.16, 0.28))
    # venom
    L = 5 + (frame * 7 + 3) % 22
    if tipf:
        drip(c, int(tipf[0]), int(tipf[1]), L // 2 + 2)
    jt_ = jsm[-1]
    drip(c, int(jt_[0]), int(jt_[1] + jt_[2]), 3 + (frame * 5 + 9) % 18)
    return at(0.93, 0.0)


# ------------------------------------------------------------------ wisps
def draw_wisps(c, frame):
    base = [(118, 164), (152, 150), (190, 172), (222, 150), (238, 120), (44, 108), (24, 128), (96, 150), (205, 128)]
    for k, (bx, by) in enumerate(base):
        ph = 2 * math.pi * (frame / 4.0 + k * 0.29)
        x = bx + 5 * math.cos(ph)
        y = by + 6 * math.sin(ph)
        rr = 2.6 + (k % 3) * 0.5
        tx, ty = -math.sin(ph) * 5, math.cos(ph) * 6
        ln = math.hypot(tx, ty) or 1.0
        # tail trails behind the motion
        for j in range(7, 0, -1):
            f = j / 7.0
            px, py = x - tx / ln * j * 1.8, y - ty / ln * j * 1.8
            r2 = rr * (1 - f) * 0.85
            if r2 > 0.5:
                disc(c, px, py, r2, WISP[1] if f > 0.4 else WISP[2])
        disc(c, x, y, rr, WISP[1])
        disc(c, x - 0.4, y - 0.5, rr * 0.62, WISP[2])
        c.set(int(x - 1), int(y - 1), WISP[3])
        c.set(int(x), int(y), WISP[3])
        c.set(int(x + 1), int(y + 1), WISP[0])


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
    hy = (0, -3, -1, 3)[f]
    hx = (0, 2, 0, -2)[f]
    ang = (18, 11, 20, 27)[f]
    op = (6, 26, 36, 14)[f]

    ctrl = [(262, 150), (258, 180), (240, 192), (205, 198), (165, 197), (128, 190), (98, 192), (72, 188), (46, 176), (26, 158), (30, 138), (52, 124),
            (76, 122), (104, 120), (134, 126), (158, 118), (170, 98), (168, 74), (176 + hx, 56 + hy)]
    pts = []
    for i, (x, y) in enumerate(ctrl):
        k = i / float(len(ctrl) - 1)
        amp = 3.0 * math.sin(k * math.pi)
        pts.append((x + 1.5 * amp * math.cos(ph + i * 0.9), y + amp * math.sin(ph + i * 0.9) * (0.0 if 7 <= i <= 8 or 12 <= i <= 13 else 1.0)))

    def rb(s):
        t = min(1.0, s / 0.30)
        r = 2.4 + 13.6 * (t * t * (3 - 2 * t)) ** 0.8
        if s > 0.74:
            u = (s - 0.74) / 0.26
            r -= 4.6 * u * u * (3 - 2 * u)
        return r

    smp, tot = prep(pts, rb, 2.0, 16)
    n = len(smp)
    back = [i for i in range(n // 2, n) if 28 < smp[i][0] < 118 and smp[i][1] < 152]
    a, b = (back[0], back[-1]) if back else (n // 2, n // 2 + 1)
    sh = skin(tot, 7, GREEN, VIOLET, PALE, BONE, 5.0, (0.47, 0.60), True, 0.60, RIMV)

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
    draw_wisps(c, f)
    despeckle(c)
    outline_sel(c, 0.26)
    quantize(c, 100)
    return c
