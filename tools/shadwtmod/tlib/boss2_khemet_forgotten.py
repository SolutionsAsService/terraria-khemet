"""boss2_khemet_forgotten: The Forgotten Pharaoh redrawn at Calamity scale (gdada boss pass, 2026-12-04).

One z-buffered layer holds every part. Flat parts (torso, nemes, collar, kilt) are filled from a distance-field height map; ribbons, limbs, chains are stamped along
paths with a cylinder normal. Eight-tone ramps drift cool in shadow and warm in light; a cool turquoise rim lights the lower right. Bandage wraps follow the body's curve and
fray at the ends. Glows (eyes, uraeus) and the sand aura are stepped, never semi-transparent. The four frames loop: bandages and chains wave out of phase, the chest breathes,
the aura flickers and sand falls.
"""
import math
import colorsys
import random
from . import art
from .psprite import Canvas, CLEAR

N = 8
LV = (-0.50, -0.62, 0.60)
_l = math.sqrt(sum(v * v for v in LV))
LV = tuple(v / _l for v in LV)


def _hx(s):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def ramp8(base, cool=-0.05, warm=0.035, lo=0.26, hi=1.45, sat_lo=0.12, sat_hi=-0.28):
    r, g, b = [v / 255.0 for v in _hx(base)]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    out = []
    for i in range(N):
        t = i / (N - 1.0)
        k = (t - 0.4) / 0.6 if t >= 0.4 else (t - 0.4) / 0.4
        hh = (h + (warm * k if k > 0 else cool * -k)) % 1.0
        ss = max(0.0, min(1.0, s + (sat_hi * k if k > 0 else sat_lo * -k)))
        vv = max(0.0, min(1.0, v * (1.0 + (hi - 1.0) * k if k > 0 else 1.0 + (1.0 - lo) * k)))
        rr, gg, bb = colorsys.hsv_to_rgb(hh, ss, vv)
        out.append((int(rr * 255), int(gg * 255), int(bb * 255), 255))
    return out


GOLD = ramp8("#d8a838", cool=-0.05, warm=0.03, lo=0.30, hi=1.32)
GOLDD = ramp8("#a8782c", cool=-0.05, warm=0.03, lo=0.30, hi=1.35)
LAPIS = ramp8("#2a4aa8", cool=-0.03, warm=0.03, lo=0.22, hi=1.5)
TURQ = ramp8("#2ec8b0", cool=-0.04, warm=0.03, lo=0.25, hi=1.3)
LINEN = ramp8("#dccfaa", cool=-0.07, warm=0.03, lo=0.34, hi=1.15)
STAIN = ramp8("#a88a5c", cool=-0.07, warm=0.03, lo=0.30, hi=1.3)
BROWN = ramp8("#6a3a28", cool=-0.05, warm=0.03, lo=0.30, hi=1.5)
SKIN = ramp8("#8d6a4e", cool=-0.07, warm=0.03, lo=0.30, hi=1.4)
SAND = ramp8("#d0aa62", cool=-0.06, warm=0.03, lo=0.30, hi=1.2)
DARK = ramp8("#141a3a", cool=0.0, warm=0.02, lo=0.5, hi=2.6, sat_lo=0.0, sat_hi=-0.1)
RIMC = (88, 226, 208)
SANDLO = (118, 88, 54, 255)
SANDMD = (176, 140, 82, 255)
SANDHI = (232, 204, 140, 255)
HALO = [(16, 70, 74, 255), (30, 130, 126, 255), (70, 210, 190, 255)]


def _hash(x, y, seed=1):
    return art._hash(x, y, seed)


class Layer:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.z = [-1e9] * (w * h)
        self.c = [None] * (w * h)

    def put(self, x, y, key, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = y * self.w + x
            if key >= self.z[i]:
                self.z[i] = key
                self.c[i] = col


def shade(n, rp, dt, x, y):
    d = n[0] * LV[0] + n[1] * LV[1] + n[2] * LV[2]
    t = 0.36 + 0.46 * d + dt
    h = _hash(x, y, 3) % 100
    if h < 5:
        t += 0.05
    elif h > 95:
        t -= 0.05
    return rp[max(0, min(N - 1, int(t * N)))]


# ----------------------------------------------------------------- fills
def poly_cells(pts):
    ys = [p[1] for p in pts]
    cells = set()
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % len(pts)]
            if (ya <= y + 0.5 < yb) or (yb <= y + 0.5 < ya):
                xs.append(xa + (y + 0.5 - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(int(round(xs[i])), int(round(xs[i + 1]))):
                cells.add((x, y))
    return cells


def ell_cells(cx, cy, rx, ry):
    return {(x, y) for y in range(int(cy - ry - 1), int(cy + ry + 2)) for x in range(int(cx - rx - 1), int(cx + rx + 2))
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0}


def fill(L, cells, z, mat, depth=7.0, flat=0.0):
    """Distance-field height map: the edge of a shape curves away, so every part reads as a rounded volume."""
    if not cells:
        return
    xs = [p[0] for p in cells]
    ys = [p[1] for p in cells]
    x0, y0, x1, y1 = min(xs) - 1, min(ys) - 1, max(xs) + 1, max(ys) + 1
    W, H = x1 - x0 + 1, y1 - y0 + 1
    INF = 9999
    d = [INF] * (W * H)
    for (x, y) in cells:
        d[(y - y0) * W + x - x0] = 0 if False else INF - 1
    for (x, y) in cells:
        i = (y - y0) * W + x - x0
        if any((x + a, y + b) not in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            d[i] = 1
    for y in range(H):
        for x in range(W):
            i = y * W + x
            if d[i] >= INF - 1:
                v = d[i]
                if x and d[i - 1] + 1 < v:
                    v = d[i - 1] + 1
                if y and d[i - W] + 1 < v:
                    v = d[i - W] + 1
                if x and y and d[i - W - 1] + 1.4 < v:
                    v = d[i - W - 1] + 1.4
                if y and x < W - 1 and d[i - W + 1] + 1.4 < v:
                    v = d[i - W + 1] + 1.4
                d[i] = v
    for y in range(H - 1, -1, -1):
        for x in range(W - 1, -1, -1):
            i = y * W + x
            if d[i] < INF - 1 or d[i] == INF - 1 or d[i] > 1:
                v = d[i]
                if x < W - 1 and d[i + 1] + 1 < v:
                    v = d[i + 1] + 1
                if y < H - 1 and d[i + W] + 1 < v:
                    v = d[i + W] + 1
                if x < W - 1 and y < H - 1 and d[i + W + 1] + 1.4 < v:
                    v = d[i + W + 1] + 1.4
                if x and y < H - 1 and d[i + W - 1] + 1.4 < v:
                    v = d[i + W - 1] + 1.4
                d[i] = v
    hh = [0.0] * (W * H)
    for (x, y) in cells:
        i = (y - y0) * W + x - x0
        q = min(d[i], depth) / depth
        hh[i] = depth * math.sqrt(max(0.0, 1.0 - (1.0 - q) ** 2))
    for (x, y) in cells:
        i = (y - y0) * W + x - x0
        gx = (hh[i + 1] - hh[i - 1]) * 0.5
        gy = (hh[i + W] - hh[i - W]) * 0.5
        gx *= 1.0 - flat
        gy *= 1.0 - flat
        ln = math.sqrt(gx * gx + gy * gy + 1.0)
        n = (-gx / ln, -gy / ln, 1.0 / ln)
        rp, dt = mat(x, y)
        L.put(x, y, z + hh[i] * 0.01, shade(n, rp, dt, x, y))


def ball(L, cx, cy, rx, ry, z, rp, dt=0.0):
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            ox, oy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            q = ox * ox + oy * oy
            if q <= 1.0:
                L.put(x, y, z + (1 - q) * 0.1, shade((ox, oy, math.sqrt(1 - q)), rp, dt, x, y))


def stamp_path(L, pts, z, mat):
    """pts: (x, y, r) about a pixel apart. mat(s, u, x, y) -> (ramp, dt). Cross-section is a lit cylinder."""
    s = 0.0
    for k in range(len(pts)):
        x, y, r = pts[k]
        a, b = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        tx, ty = tx / ln, ty / ln
        px, py = -ty, tx
        if k:
            s += math.hypot(x - pts[k - 1][0], y - pts[k - 1][1])
        ir = int(r + 1)
        for yy in range(int(y) - ir, int(y) + ir + 2):
            for xx in range(int(x) - ir, int(x) + ir + 2):
                ox, oy = xx + 0.5 - x, yy + 0.5 - y
                if ox * ox + oy * oy > r * r:
                    continue
                perp = ox * px + oy * py
                al = ox * tx + oy * ty
                u = max(-1.0, min(1.0, perp / max(r, 0.6)))
                nz = math.sqrt(max(0.0, 1.0 - u * u))
                rp, dt = mat(s + al, u, xx, yy)
                L.put(xx, yy, z - 0.04 * abs(al) + nz * 0.01, shade((px * u, py * u, nz), rp, dt, xx, yy))


def interp(ctrl, step=0.9):
    out = []
    for i in range(len(ctrl) - 1):
        (x0, y0, r0), (x1, y1, r1) = ctrl[i], ctrl[i + 1]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for k in range(n):
            t = k / n
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * t))
    out.append(ctrl[-1])
    return out


# ----------------------------------------------------------------- materials
def stain_at(x, y):
    return (_hash(x // 5, y // 4, 11) % 100) < 26 or (_hash(x // 9, y // 7, 12) % 100) < 12


def m_ribbon(seed):
    def mat(s, u, x, y):
        rp = STAIN if stain_at(x, y) else LINEN
        dt = 0.0
        if (s * 0.95 + u * 1.6 + seed) % 6.0 < 1.1:
            dt = -0.17
        elif (s * 0.95 + u * 1.6 + seed) % 6.0 < 2.0:
            dt = 0.05
        if _hash(x, y, 9) % 100 < 4:
            rp = BROWN
            dt = 0.18
        return rp, dt
    return mat


def m_gold_bands(a, b, per=7.0):
    def mat(s, u, x, y):
        k = int(s / per) % 2
        dt = -0.16 if (s % per) < 0.9 else 0.0
        return (a if k == 0 else b), dt
    return mat


def ribbon(L, ax, ay, dx, dy, length, r0, r1, amp, wl, phase, z, seed=0, sag=0.0, fray=True, depth=0):
    ln = math.hypot(dx, dy)
    dx, dy = dx / ln, dy / ln
    nx, ny = -dy, dx
    pts = []
    for s in range(int(length) + 1):
        f = s / float(length)
        w = amp * math.sin(s / wl * 6.2832 - phase) * (f ** 0.7)
        x = ax + dx * s + nx * w
        y = ay + dy * s + ny * w + sag * f * f
        pts.append((x, y, (r0 + (r1 - r0) * f) * (1.0 + 0.30 * math.sin(s * 0.17 + seed))))
    stamp_path(L, pts, z, m_ribbon(seed))
    if False:
        ex, ey, er = pts[int(length * 0.78)]
        px, py = pts[int(length * 0.78) + 1][0] - ex, pts[int(length * 0.78) + 1][1] - ey
        for k, ang in enumerate((0.30,)):
            ca, sa = math.cos(ang), math.sin(ang)
            vx, vy = px * ca - py * sa, px * sa + py * ca
            ribbon(L, ex, ey, vx, vy, length * 0.30, max(1.0, er * 0.8), 0.9, amp * 0.5, wl * 0.7, phase + 1.7 * (k + 1), z - 0.2, seed + k * 2, 0.0, False, depth + 1)


# ----------------------------------------------------------------- the pharaoh
def _build(frame, w, h):
    cx = w // 2
    p = frame * math.pi / 2.0
    L = Layer(w, h)
    br = math.sin(p)                         # breath
    bi = int(round(br * 1.3))

    # --- bandage streamers on the wind (behind the body), out of phase
    ribbon(L, cx - 40, 96, -1.0, 0.12, 92, 4.6, 1.5, 8.0, 52, p + 0.0, -3.0, 0, 10)
    ribbon(L, cx + 40, 96, 1.0, 0.10, 92, 4.6, 1.5, 8.0, 52, p + 2.2, -3.0, 2, 12)
    ribbon(L, cx - 22, 34, -1.0, -0.10, 70, 3.2, 1.1, 6.0, 32, p + 1.1, -3.2, 3, -6)
    ribbon(L, cx + 22, 38, 1.0, -0.14, 70, 3.2, 1.1, 6.0, 32, p + 3.5, -3.2, 5, -6)
    ribbon(L, cx - 46, 128, -0.5, 1.0, 84, 4.4, 1.5, 7.0, 46, p + 0.7, -3.4, 1, 8)
    ribbon(L, cx + 46, 128, 0.5, 1.0, 84, 4.4, 1.5, 7.0, 46, p + 2.9, -3.4, 4, 8)
    ribbon(L, cx - 24, 160, -0.6, 1.0, 62, 3.0, 1.1, 6.0, 28, p + 1.9, -3.5, 2, 4)
    ribbon(L, cx + 24, 160, 0.6, 1.0, 62, 3.0, 1.1, 6.0, 28, p + 4.2, -3.5, 6, 4)

    # --- tattered shroud under the belt: one wide cloth, a torn hem whose tatters sway, plus trailing wisps
    hem = [(cx - 30, 160), (cx + 30, 160)]
    teeth = []
    for i in range(9):
        t = i / 8.0
        xx = cx + 38 - 76 * t
        dep = 214 - 18 * abs(t - 0.5) * 2 - (i % 2) * 10 + 8 * math.sin(p + i * 1.3)
        teeth.append((xx + 4 * math.sin(p + i * 0.9), dep))
        teeth.append((xx - 4.2 + 3 * math.sin(p + i * 0.9 + 1), 196 + 6 * math.cos(p + i)))
    shroud = poly_cells(hem + [(cx + 40, 196)] + teeth + [(cx - 40, 196)])

    def m_shroud(x, y):
        dt = -0.05 - (y - 160) * 0.003
        if (x + (y // 9) * 3) % 9 == 0:
            dt -= 0.12
        return (STAIN if (stain_at(x, y) or (x // 6) % 3 == 0) else LINEN), dt
    fill(L, shroud, 0.5, m_shroud, 6)
    for i in range(-3, 4):
        ribbon(L, cx + i * 9, 196, i * 0.18, 1.0, 22 + (3 - abs(i)) * 2, 2.4, 0.9, 3.0 + abs(i) * 0.4, 18, p + i * 0.8, -2.0, i + 7, 0.0, False)

    # --- torso (breathes)
    sw = 31 + bi
    torso = poly_cells([(cx - sw, 100), (cx - sw + 8, 84), (cx + sw - 8, 84), (cx + sw, 100), (cx + 27 + bi, 128), (cx + 24, 160), (cx - 24, 160), (cx - 27 - bi, 128)])

    def m_torso(x, y):
        ph = y * 0.95 + (x - cx) * (0.36 if (y // 11) % 2 == 0 else -0.36) + 0.002 * (x - cx) ** 2
        rp = STAIN if stain_at(x, y) else LINEN
        dt = 0.0
        m = ph % 5.2
        if m < 1.0:
            dt = -0.19
        elif m < 1.9:
            dt = 0.05
        if _hash(x, y, 5) % 100 < 3:
            rp, dt = BROWN, 0.15
        return rp, dt
    fill(L, torso, 1.0, m_torso, 9)

    # torn patch showing desiccated skin and ribs
    patch = poly_cells([(cx - 15, 136), (cx - 6, 132), (cx + 9, 134), (cx + 16, 142), (cx + 10, 152), (cx - 9, 154), (cx - 17, 146)])

    def m_patch(x, y):
        if (y - 134) % 5 in (0, 1) and abs(x - cx) < 12:
            return BONE_R, 0.0
        return SKIN, (-0.12 if _hash(x, y, 4) % 100 < 12 else 0.0)
    fill(L, patch, 1.6, m_patch, 4)

    # --- shendyt kilt, pleated, with an apron panel
    kilt = poly_cells([(cx - 27, 158), (cx + 27, 158), (cx + 33, 190), (cx + 24, 198), (cx + 12, 190), (cx + 2, 203), (cx - 8, 192), (cx - 18, 200), (cx - 26, 192), (cx - 33, 190)])

    def m_kilt(x, y):
        k = int((x - cx + 40) / 4.0) % 2
        rp = STAIN if (stain_at(x, y) or k) else LINEN
        dt = -0.12 if (x - cx + 40) % 4 == 0 else 0.0
        return rp, dt
    fill(L, kilt, 2.0, m_kilt, 5)
    apron = poly_cells([(cx - 10, 162), (cx + 10, 162), (cx + 9, 182), (cx, 194), (cx - 9, 182)])

    def m_apron(x, y):
        k = int((y - 160) / 4.0)
        if k % 3 == 1:
            return LAPIS, 0.0
        return GOLD, (-0.14 if (y - 160) % 4 == 0 else 0.0)
    fill(L, apron, 2.4, m_apron, 4)

    # --- crook and flail crossed on the chest (shafts)
    crook = interp([(cx + 33, 154, 2.6), (cx + 12, 112, 2.6), (cx - 18, 66, 2.6), (cx - 34, 46, 2.5)], 0.9)
    stamp_path(L, crook, 7.2, m_gold_bands(GOLD, LAPIS, 6.0))
    hook = interp([(cx - 34, 46, 2.5), (cx - 44, 36, 2.6), (cx - 47, 24, 2.7), (cx - 40, 15, 2.8), (cx - 30, 15, 2.8), (cx - 26, 23, 2.6)], 0.9)
    stamp_path(L, hook, 7.2, m_gold_bands(GOLD, BROWN, 5.0))
    flail = interp([(cx - 33, 154, 2.6), (cx - 12, 112, 2.6), (cx + 19, 64, 2.5), (cx + 36, 46, 2.4)], 0.9)
    stamp_path(L, flail, 7.2, m_gold_bands(GOLD, BROWN, 6.0))
    ball(L, cx + 37, 45, 4.0, 4.0, 5.2, GOLD)
    ball(L, cx + 37, 45, 1.8, 1.8, 5.6, TURQ, 0.2)
    for k, (ang, ln_, ph) in enumerate(((-0.95, 38, 0.0), (-0.15, 44, 2.1), (0.62, 36, 4.0))):
        sway = 0.26 * math.sin(p + ph)
        a = ang + sway
        sx, sy = cx + 38, 43
        cpts = []
        for q in range(int(ln_) + 1):
            f = q / ln_
            cpts.append((sx + math.sin(a) * q * 0.55 + 14 * f, sy - math.cos(a) * q * 0.7 * (1 - f) + 22 * f * f * 1.1 + (f * 26 if k != 1 else f * 30), 1.2))
        stamp_path(L, cpts, 5.2, m_gold_bands(GOLD, GOLDD, 3.0))
        for q in range(2, len(cpts) - 2, 4):
            ball(L, cpts[q][0], cpts[q][1], 1.8, 1.8, 5.4, GOLD)
        ex, ey = cpts[-1][0], cpts[-1][1]
        ball(L, ex, ey + 1, 3.2, 3.2, 5.5, GOLD)
        ball(L, ex, ey + 1, 1.4, 1.4, 5.8, TURQ, 0.2)

    # --- belt, ankh, canopic jars
    belt = poly_cells([(cx - 28, 152 + bi * 0), (cx + 28, 152), (cx + 29, 164), (cx - 29, 164)])

    def m_belt(x, y):
        xi = int((x - cx + 40) / 7)
        if (x - cx + 40) % 7 in (2, 3, 4) and 154 <= y <= 161:
            return LAPIS, 0.0
        return GOLD, (-0.14 if (y == 152 or y == 163) else 0.0)
    fill(L, belt, 6.0, m_belt, 4)
    # ankh
    ankh = [(cx, 157, 2.2), (cx, 168, 1.6), (cx, 178, 1.6)]
    stamp_path(L, interp(ankh, 0.9), 7.0, m_gold_bands(GOLD, GOLD, 99))
    stamp_path(L, interp([(cx - 6, 168, 1.5), (cx, 168, 1.5), (cx + 6, 168, 1.5)], 0.9), 7.0, m_gold_bands(GOLD, GOLD, 99))
    for yy in range(160, 168):
        L.put(cx, yy + 3 - 3, 7.5, TURQ[5]) if yy == 161 else None
    ell_ring = [(cx + math.cos(a / 6.0) * 3.2, 158 + 0.0 + math.sin(a / 6.0) * 3.6) for a in range(0, 38)]
    for (rx_, ry_) in ell_ring:
        L.put(int(rx_), int(ry_) - 3, 7.2, GOLD[6])
    # canopic jars on cords, four heads
    for k, (jx, kind) in enumerate(((-44, 0), (-33, 1), (33, 2), (44, 3))):
        sway = int(round(math.sin(p + k) * 1.2))
        x0 = cx + jx + sway
        L.put(x0, 164, 6.5, GOLDD[3]); L.put(x0, 165, 6.5, GOLDD[3])
        ball(L, x0, 173, 4.2, 6.6, 6.6, LAPIS)
        for yy in (170, 175):
            for xx in range(x0 - 3, x0 + 4):
                L.put(xx, yy, 6.9, GOLD[4 if yy == 170 else 3])
        ball(L, x0, 165.6, 4.6, 3.2, 6.8, GOLD)
        if kind == 1:
            L.put(x0, 163, 7.0, GOLD[6]); L.put(x0 + 1, 164, 7.0, GOLD[6])
        elif kind == 2:
            L.put(x0 - 3, 162, 7.0, GOLD[6]); L.put(x0 + 3, 162, 7.0, GOLD[6]); L.put(x0 - 3, 163, 7.0, GOLD[5]); L.put(x0 + 3, 163, 7.0, GOLD[5])
        elif kind == 3:
            L.put(x0, 162, 7.0, GOLD[5]); L.put(x0 - 1, 163, 7.0, GOLD[6]); L.put(x0 + 1, 163, 7.0, GOLD[6])
        L.put(x0, 173, 7.2, TURQ[5]); L.put(x0, 174, 7.2, TURQ[4])

    # --- nemes: back drape
    nemes_back = poly_cells([(cx, 14), (cx + 12, 16), (cx + 19, 25), (cx + 22, 38), (cx + 26, 62), (cx + 30, 84), (cx + 18, 88), (cx, 84), (cx - 18, 88), (cx - 30, 84), (cx - 26, 62), (cx - 22, 38), (cx - 19, 25), (cx - 12, 16)])

    def m_nemes(x, y):
        ph = y * 0.37 + abs(x - cx) * 0.10
        k = int(ph) % 2
        dt = -0.15 if (ph - int(ph)) < 0.17 else 0.0
        if k:
            return LAPIS, dt
        return GOLD, dt
    fill(L, nemes_back, 2.5, m_nemes, 9)

    # --- wesekh collar
    ccy = 84
    collar = {(x, y) for y in range(70, 134) for x in range(cx - 60, cx + 61)
              if y >= 72 + 0.20 * max(0, abs(x - cx) - 14) and ((x - cx) / 58.0) ** 2 + ((y - ccy) / 44.0) ** 2 <= 1.0 and ((x - cx) / 18.0) ** 2 + ((y - 74) / 20.0) ** 2 >= 1.0}

    def collar_ring(x, y):
        return math.sqrt(((x + 0.5 - cx) / 58.0) ** 2 + ((y + 0.5 - ccy) / 44.0) ** 2)

    def m_collar(x, y):
        r = collar_ring(x, y)
        ring = int((r - 0.30) * 9.5)
        ang = math.atan2((y - ccy) / 44.0, (x - cx) / 58.0)
        bead = int(ang * (6 + ring * 4)) % 2
        pat = (GOLD, LAPIS, TURQ, GOLD, LAPIS, GOLDD, GOLD)[max(0, min(6, ring))]
        if ring == 6 or r > 0.94:
            pat = GOLD
        dt = -0.13 if bead else 0.04
        if ring in (2,):
            dt += 0.0
        return pat, dt
    # shape the collar as a dome so lit upper-left faces catch light
    cx0 = cx
    for (x, y) in collar:
        r = collar_ring(x, y)
        if r < 0.3:
            continue
        ang = math.atan2((y + 0.5 - ccy) / 44.0, (x + 0.5 - cx) / 58.0)
        slope = 0.85 * (r - 0.65)
        n = (math.cos(ang) * slope, math.sin(ang) * slope, 1.0)
        ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + 1)
        n = (n[0] / ln, n[1] / ln, n[2] / ln)
        rp, dt = m_collar(x, y)
        edge = 0.0
        if r > 0.965:
            edge = -0.12
        L.put(x, y, 3.0 + r * 0.01, shade(n, rp, dt + edge, x, y))
    # engraved crack lines in the gold
    rnd = random.Random(7)
    for k in range(5):
        x, y = cx + rnd.randint(-40, 40), rnd.randint(90, 118)
        for q in range(rnd.randint(6, 11)):
            if ((x - cx) / 58.0) ** 2 + ((y - ccy) / 44.0) ** 2 < 0.92:
                L.put(x, y, 3.5, BROWN[1])
            x += rnd.choice((-1, 0, 1, 1)); y += rnd.choice((0, 1, 1))

    # --- face: cracked gold death mask
    fcx, fcy = cx, 57
    face = poly_cells([(fcx - 13, 44), (fcx - 11, 37), (fcx, 34), (fcx + 11, 37), (fcx + 13, 44), (fcx + 12, 60), (fcx + 8, 72), (fcx, 78), (fcx - 8, 72), (fcx - 12, 60)])

    def m_face(x, y):
        dt = 0.0
        if _hash(x // 2, y // 2, 21) % 100 < 14:
            dt = -0.07
        return GOLD, dt
    fill(L, face, 8.0, m_face, 7)
    # forehead circlet band (gold with lapis inlay), nemes side panels beside the face
    for xx in range(fcx - 12, fcx + 13):
        for yy in (37, 38, 39):
            if int(xx - fcx + 40) % 5 in (1, 2) and yy in (37, 38):
                L.put(xx, yy, 9.0, LAPIS[3 + (yy == 37) * 2])
            else:
                L.put(xx, yy, 9.0, GOLDD[3 - (yy == 39)])
    for (sx, sgn) in ((fcx - 15, -1), (fcx + 14, 1)):
        side = poly_cells([(sx, 36), (sx + sgn * 8, 36), (sx + sgn * 16, 70), (sx + sgn * 12, 90), (sx + 1 * sgn, 84), (sx + sgn * 0, 60)])
        fill(L, side, 6.0, m_nemes, 6)
    # eyes: kohl liner and sockets
    for sgn in (-1, 1):
        ex = fcx + sgn * 6
        for xx in range(0, 8):
            yy = 52 + (1 if xx > 5 else 0)
            L.put(ex + sgn * xx - (1 if sgn < 0 else 0), yy, 9.5, LAPIS[2 + (xx < 3)])
        for dx_ in range(-3, 3):
            for dy_ in range(-1, 2):
                L.put(ex + dx_, 53 + dy_, 9.6, DARK[0 + (dy_ == 1)])
        for dx_ in range(-3, 3):
            L.put(ex + dx_, 51, 9.4, GOLD[6])
    # nose
    for yy in range(54, 64):
        L.put(fcx - 1, yy, 9.4, GOLD[6]); L.put(fcx, yy, 9.4, GOLD[4]); L.put(fcx + 1, yy, 9.4, GOLD[1])
    L.put(fcx - 2, 64, 9.4, GOLD[1]); L.put(fcx + 2, 64, 9.4, GOLD[1]); L.put(fcx - 1, 64, 9.4, DARK[1]); L.put(fcx + 1, 64, 9.4, DARK[1]); L.put(fcx, 64, 9.4, GOLD[2])
    # cheek highlights and mouth
    for (xx, yy) in ((fcx - 9, 60), (fcx - 8, 61), (fcx - 9, 61), (fcx + 8, 60), (fcx + 9, 61)):
        L.put(xx, yy, 9.4, GOLD[6] if xx < fcx else GOLD[2])
    for xx in range(fcx - 5, fcx + 6):
        L.put(xx, 70, 9.5, BROWN[0] if abs(xx - fcx) < 5 else BROWN[2])
        L.put(xx, 69, 9.4, GOLD[6]) if abs(xx - fcx) < 4 else None
    L.put(fcx - 5, 69, 9.5, BROWN[1]); L.put(fcx + 5, 69, 9.5, BROWN[1])
    # cracks across the mask
    for (x, y, dx_, dy_) in ((fcx + 6, 40, -1, 1), (fcx - 9, 61, 1, 1), (fcx + 3, 66, 1, 1)):
        for q in range(9):
            if L.c[int(y) * w + int(x)] is not None:
                L.put(int(x), int(y), 9.7, BROWN[1] if q % 3 else BROWN[3])
            x += dx_ * (1 if q % 2 == 0 else 0); y += dy_ * (1 if q % 3 else 0)
    # false beard (plaited, lapis banded)
    beard = interp([(fcx, 76, 4.0), (fcx, 90, 3.6), (fcx + 1, 100, 3.0)], 0.9)
    stamp_path(L, beard, 8.5, m_gold_bands(LAPIS, GOLD, 4.0))

    # --- lappets over the collar
    for sgn in (-1, 1):
        lap = poly_cells([(cx + sgn * 11, 72), (cx + sgn * 19, 74), (cx + sgn * 21, 92), (cx + sgn * 22, 108), (cx + sgn * 17, 118), (cx + sgn * 12, 108), (cx + sgn * 12, 90)])
        fill(L, lap, 6.5, m_nemes, 6)
    # --- uraeus at the brow
    ball(L, cx, 27, 4.2, 6.4, 9.0, GOLD)
    ball(L, cx, 20.5, 2.8, 2.6, 9.2, GOLD)
    L.put(cx, 20, 9.5, TURQ[7]); L.put(cx - 1, 29, 9.6, LAPIS[3]); L.put(cx + 1, 29, 9.6, LAPIS[3]); L.put(cx, 31, 9.6, LAPIS[2])
    for yy in range(25, 33, 2):
        L.put(cx, yy, 9.6, GOLD[1])
    # tail of the cobra curling on the forehead
    for q in range(9):
        L.put(cx + int(5 * math.sin(q * 0.8)), 31 + q // 2 - 0, 8.8, GOLD[3 + (q % 2)]) if False else None

    # --- arms over the chest holding the staves
    for sgn in (-1, 1):
        sh = (cx + sgn * 34, 100)
        el = (cx + sgn * 40, 132)
        hd = (cx + sgn * 12 * 1, 116 if sgn > 0 else 118)
        hd = (cx + (sgn * -1) * 13 + (6 if sgn > 0 else -6) * 0 - sgn * 0, 119)
        hd = (cx - sgn * 12, 120)
        arm = interp([(sh[0], sh[1], 6.5), (el[0], el[1], 5.2), (hd[0], hd[1], 4.4)], 0.9)
        stamp_path(L, arm, 7.6, m_ribbon(sgn * 3 + 5))
        # gold bracer
        bx, by = (el[0] * 0.35 + hd[0] * 0.65), (el[1] * 0.35 + hd[1] * 0.65)
        ball(L, bx, by, 5.0, 5.0, 8.0, GOLD)
        for dd in (-1, 1):
            L.put(int(bx + dd), int(by), 8.3, LAPIS[4])
        ball(L, hd[0], hd[1], 4.6, 4.6, 8.1, BONE_R)
        for q in range(3):
            L.put(int(hd[0] - 3 + q * 2), int(hd[1] + 2), 8.4, BONE_R[2])
        # shoulder pauldron straps wrap
        for q in range(0, 10):
            L.put(int(sh[0] - 8 + q * 1.6), int(sh[1] + 6 + q * 0.2), 6.5, LINEN[1]) if False else None

    return L


BONE_R = ramp8("#e2d8b8", cool=-0.06, warm=0.03, lo=0.34, hi=1.2)


def _compose(L, w, h):
    c = Canvas(w, h)
    for i, col in enumerate(L.c):
        if col is not None:
            c.px[i] = col
    return c


def _rim(c, L):
    src = list(c.px)
    w, h = c.w, c.h
    for y in range(h):
        for x in range(w):
            p = src[y * w + x]
            if p[3] == 0:
                continue
            nx = src[y * w + x + 1][3] == 0 if x + 1 < w else True
            ny = src[(y + 1) * w + x][3] == 0 if y + 1 < h else True
            if nx or ny:
                if _hash(x, y, 31) % 100 < 70:
                    k = 0.42 if nx and ny else 0.30
                    c.px[y * w + x] = tuple(int(p[i] + (RIMC[i] - p[i]) * k) for i in range(3)) + (255,)


def _frays(c, p, cx):
    """Loose bandage threads sticking off the silhouette, drawn after shading so they stay one pixel."""
    rnd = random.Random(5)
    w, h = c.w, c.h
    cand = []
    for y in range(4, h - 4):
        for x in range(4, w - 4):
            if c.px[y * w + x][3] and c.px[y * w + x + 1][3] == 0 and y > 80 and rnd.random() < 0.05:
                cand.append((x, y, 1))
            elif c.px[y * w + x][3] and c.px[y * w + x - 1][3] == 0 and y > 80 and rnd.random() < 0.05:
                cand.append((x, y, -1))
    for (x, y, s) in cand[:60]:
        ln = 2 + (x * 7 + y) % 3
        for q in range(1, ln + 1):
            xx = x + s * q
            yy = y + int(round(math.sin(p + x * 0.3 + q * 0.7) * 1.0)) + q // 2
            if 0 <= xx < w and 0 <= yy < h and c.px[yy * w + xx][3] == 0:
                c.px[yy * w + xx] = LINEN[4] if q % 2 else STAIN[3]


def _aura(c, frame, cx):
    """Sand-magic aura: dithered rings behind the body, flickering per frame. Only paints empty pixels."""
    w, h = c.w, c.h
    p = frame * math.pi / 2.0
    fl = 1.0 + 0.045 * math.sin(p * 1.0)
    spots = ((cx, 112, 78, 92, 0), (cx, 60, 30, 28, 1))
    for y in range(h):
        for x in range(w):
            if c.px[y * w + x][3]:
                continue
            for (ax, ay, rx, ry, kind) in spots:
                r = math.sqrt(((x - ax) / (rx * fl)) ** 2 + ((y - ay) / (ry * fl)) ** 2)
                if kind == 0:
                    if 0.80 < r < 1.0:
                        hv = _hash(x, y, 40 + frame) % 100
                        edge = (1.0 - r) / 0.20
                        if hv < 10 + 34 * (1 - edge) and (x + y) % 2 == 0:
                            c.px[y * w + x] = SANDLO if edge > 0.5 else SANDMD
                else:
                    if 0.86 < r < 1.0:
                        st = 2 if r < 0.93 else 1
                        if (x + y) % 2 == 0 or r < 0.90:
                            c.px[y * w + x] = HALO[st - 1] if r > 0.90 else HALO[1]
                    elif 0.62 < r <= 0.86 and (x + y) % 2 == 0 and _hash(x, y, 50) % 100 < 22:
                        c.px[y * w + x] = HALO[0]
                break


def _sand(c, frame, cx):
    w, h = c.w, c.h
    rnd = random.Random(99)
    for k in range(70):
        x0 = rnd.randint(4, w - 5)
        y0 = rnd.randint(30, h - 30)
        span = rnd.choice((40, 56, 72))
        s = (frame + k) % 4
        x = x0 + int(round(math.sin(s * 1.57 + k) * 2.0)) + s * 2
        y = int(y0 + (span / 4.0) * s) % (h - 8) + 4
        col = (SANDHI, SANDMD, SANDMD, SANDLO)[k % 4]
        if 0 <= x < w and 0 <= y < h and c.px[y * w + x][3] == 0:
            c.px[y * w + x] = col
            if k % 5 == 0 and x + 1 < w and c.px[y * w + x + 1][3] == 0:
                c.px[y * w + x + 1] = SANDMD
    for k in range(40):                      # a low sand drift at the feet
        x = rnd.randint(cx - 60, cx + 60)
        y = h - 8 + rnd.randint(-2, 6) + (k + frame) % 2
        if 0 <= x < w and 0 <= y < h and c.px[y * w + x][3] == 0:
            c.px[y * w + x] = SANDMD if k % 3 else SANDHI


def _glows(c, frame, cx):
    fl = (0, 1, 0, 1)[frame] if False else frame % 2
    pulse = (1.0, 0.8, 1.0, 0.85)[frame]
    W = lambda x, y, col: c.set(x, y, col)
    for sgn in (-1, 1):
        ex = cx + sgn * 6
        for dx_ in range(-3, 3):
            for dy_ in (0, 1):
                W(ex + dx_, 53 + dy_, (20, 150, 140, 255))
        for dx_ in range(-2, 2):
            W(ex + dx_, 53, (60, 226, 196, 255))
        W(ex - 1 + (1 if sgn < 0 else 0), 53, (214, 255, 244, 255))
        if pulse > 0.9:
            W(ex - 3 - 0, 52, (30, 190, 170, 255)) if False else None
    # uraeus eye glow, 3 steps
    W(cx, 20, (230, 255, 248, 255))
    for (dx_, dy_, col) in ((-1, 20, 1), (1, 20, 1), (0, 19, 1), (0, 21, 1)):
        W(cx + dx_ if col else cx, dy_, (62, 220, 190, 255))
    if pulse > 0.9:
        for (dx_, dy_) in ((-2, 20), (2, 20), (0, 18), (-1, 19), (1, 19), (-1, 21), (1, 21)):
            W(cx + dx_, dy_, (20, 130, 124, 255))
    # chest ember under the patch: a faint turquoise heart
    W(cx, 143, (60, 226, 196, 255)); W(cx - 1, 143, (20, 150, 140, 255)); W(cx + 1, 143, (20, 150, 140, 255))


def boss_forgotten(frame, w=190, h=230):
    frame %= 4
    cx = w // 2
    L = _build(frame, w, h)
    c = _compose(L, w, h)
    _rim(c, L)
    art.outline_sel(c, 0.26)
    art.quantize(c, 96)
    _frays(c, frame * math.pi / 2.0, cx)
    _aura(c, frame, cx)
    _sand(c, frame, cx)
    _glows(c, frame, cx)
    return c
