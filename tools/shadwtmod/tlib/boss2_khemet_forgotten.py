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




BONE_R = ramp8("#e2d8b8", cool=-0.06, warm=0.03, lo=0.34, hi=1.2)
CAPE = ramp8("#7a2446", cool=-0.06, warm=0.04, lo=0.22, hi=1.6)
DRY = ramp8("#5a3e34", cool=-0.06, warm=0.03, lo=0.30, hi=1.5)


def ribbon(L, ax, ay, dx, dy, length, r0, r1, amp, wl, phase, z, seed=0, sag=0.0, fray=True, depth=0):
    """Plain wavy tube; kept for compatibility. The pharaoh now uses strip()."""
    ln = math.hypot(dx, dy)
    dx, dy = dx / ln, dy / ln
    nx, ny = -dy, dx
    pts = []
    for s in range(int(length) + 1):
        f = s / float(length)
        w = amp * math.sin(s / wl * 6.2832 - phase) * (f ** 0.7)
        pts.append((ax + dx * s + nx * w, ay + dy * s + ny * w + sag * f * f, (r0 + (r1 - r0) * f) * (1.0 + 0.30 * math.sin(s * 0.17 + seed))))
    stamp_path(L, pts, z, m_ribbon(seed))


def m_back(seed):
    def mat(s, u, x, y):
        rp = STAIN if (stain_at(x, y) and (s * 0.3 + seed) % 5 < 2.5) else LINEN
        dt = -0.1 + (-0.12 if (s * 0.95 + u * 1.6 + seed) % 6.0 < 1.1 else 0.0)
        return rp, dt
    return mat


def strip(L, ax, ay, ang, length, w0, p, z, seed, a1=0.45, f1=0.08, a2=0.22, f2=0.21, grav=0.0, split=False, depth=0):
    """A torn bandage: heading wanders on two incommensurate waves, the width breathes, and the far end splits into narrower, shorter strips that stop raggedly."""
    x, y = float(ax), float(ay)
    pts = []
    n = int(length)
    cut = 0.62 + 0.1 * math.sin(seed * 1.7)
    for s in range(n + 1):
        f = s / float(max(1, n))
        hd = ang + a1 * math.sin(s * f1 + p + seed) * (0.3 + f) + a2 * math.sin(s * f2 - 2 * p + seed * 2.1) * f + grav * f
        x += math.cos(hd)
        y += math.sin(hd)
        wd = w0 * (1.0 - 0.35 * f) * (1.0 + 0.28 * math.sin(s * 0.23 + seed * 3.0))
        if f > 0.7:
            wd *= 1.0 - (f - 0.7) * 2.4 * (1.0 if (s + seed) % 7 else 0.5)
            if (s + seed) % 6 == 0 and f > 0.85:
                wd *= 0.5
        pts.append((x, y, max(0.8, wd)))
    stamp_path(L, pts, z - depth * 0.15, m_back(seed) if z < -2.5 else m_ribbon(seed))
    if split and depth < 1 and len(pts) > 12:
        k = int(len(pts) * cut)
        sx, sy, sr = pts[k]
        hd0 = math.atan2(pts[k + 1][1] - pts[k][1], pts[k + 1][0] - pts[k][0])
        for j, (da, lf, wf) in enumerate(((-0.30, 0.10, 0.55), (0.34, 0.05, 0.45))):
            strip(L, sx, sy, hd0 + da, max(6, (n - k) * (1.0 + lf * 1.4)), max(1.0, sr * wf * 1.3), p + 0.9 * j, z, seed + 3 + j, 0.25, 0.14, 0.12, 0.31, grav * 0.6, False, depth + 1)


# ----------------------------------------------------------------- the pharaoh
def _leg(L, cx, sgn, p, seed):
    top, bot = 156, 196
    pts = [(cx + sgn * 3, top), (cx + sgn * 21, top), (cx + sgn * 18, 176), (cx + sgn * 14, bot), (cx + sgn * 6, bot - 2)]
    cells = poly_cells(pts)

    def mat(x, y):
        ph = y * 0.9 + (x - cx) * sgn * 0.5
        m = ph % 5.0
        rp = STAIN if stain_at(x, y) else LINEN
        dt = -0.2 if m < 1.0 else (0.05 if m < 2.0 else 0.0)
        return rp, dt - max(0, y - 170) * 0.006
    fill(L, cells, 0.2, mat, 7)


def _build(frame, w, h):
    cx = w // 2
    p = frame * math.pi / 2.0
    L = Layer(w, h)
    br = math.sin(p)
    bi = int(round(br * 1.2))
    sw = lambda k, a=1.0: a * math.sin(p + k)

    # --- tattered cape behind everything: wider on the left, torn hem, a hole, gold trim at the neck
    hemp = []
    nteeth = 11
    for i in range(nteeth + 1):
        t = i / float(nteeth)
        xx = cx - 66 + 120 * t
        dep = 200 - 30 * math.sin(t * 3.14159) * 0.0 + (14 if i % 2 else 0) + 10 * math.sin(i * 1.9) + 5 * math.sin(p + i * 0.8)
        dep += 12 * (1 - t) if t < 0.5 else 0
        hemp.append((xx + 2 * math.sin(p + i), dep))
    cape_pts = [(cx - 26, 82), (cx + 26, 82), (cx + 40, 110), (cx + 50, 150)] + hemp[::-1] + [(cx - 52, 140), (cx - 38, 108)]
    cape = poly_cells(cape_pts)
    cape = {(x, y) for (x, y) in cape if not (((x - (cx + 30)) / 6.0) ** 2 + ((y - 156) / 9.0) ** 2 < 1.0 or ((x - (cx - 44)) / 4.0) ** 2 + ((y - 170) / 8.0) ** 2 < 1.0)}

    def m_cape(x, y):
        k = (x - cx) * 0.34 + math.sin(y * 0.06 + x * 0.05) * 1.8
        fold = (k % 6.0)
        dt = -0.2 if fold < 1.2 else (0.12 if fold < 2.4 else 0.0)
        if _hash(x, y, 8) % 100 < 5:
            dt -= 0.1
        return CAPE, dt
    fill(L, cape, -4.0, m_cape, 10)

    # --- torn bandage streamers on the wind, behind the body, out of phase
    strip(L, cx - 20, 58, -2.95, 78, 3.8, p, -3.0, 1, 0.30, 0.10, 0.2, 0.31, -1.3)
    strip(L, cx + 20, 56, -0.2, 84, 3.6, p + 1.6, -3.0, 2, 0.28, 0.12, 0.2, 0.27, 1.4)
    strip(L, cx - 34, 128, 2.7, 72, 3.8, p + 0.8, -3.1, 3, 0.4, 0.09, 0.2, 0.33, -0.5)
    strip(L, cx + 36, 128, 0.5, 72, 3.8, p + 2.4, -3.1, 4, 0.34, 0.1, 0.2, 0.26, 0.9)
    strip(L, cx - 12, 154, 2.0, 56, 2.6, p + 3.1, -3.2, 5, 0.3, 0.12, 0.2, 0.3, 0.7)
    strip(L, cx + 14, 152, 1.1, 58, 2.6, p + 1.2, -3.2, 6, 0.3, 0.1, 0.2, 0.28, 0.6)

    # --- ghostly lower body: two bandaged legs crumbling into sand, trailing wrapping strips
    _leg(L, cx, -1, p, 1)
    _leg(L, cx, 1, p, 2)
    strip(L, cx - 8, 162, 1.7, 40, 2.6, p + 0.4, 0.4, 7, 0.45, 0.2, 0.2, 0.5, 0.0)
    strip(L, cx + 9, 166, 1.35, 44, 2.6, p + 2.0, 0.4, 8, 0.45, 0.2, 0.2, 0.5, 0.0)
    strip(L, cx, 168, 1.57, 36, 2.2, p + 3.3, 0.5, 9, 0.35, 0.18, 0.15, 0.6, 0.0)
    for yy in range(172, 214):                      # crumble: the lower legs dissolve into sand
        for xx in range(cx - 30, cx + 30):
            i = yy * w + xx
            if L.c[i] is not None and L.z[i] < 1.0 and L.z[i] > -2.0:
                keep = 100 - (yy - 172) * 3.2
                if _hash(xx, yy, 61 + (frame % 2)) % 100 >= keep:
                    L.c[i] = None
                    L.z[i] = -1e9

    # --- torso (breathes): bandage wrapped around the form with a torn-open rib cage
    tw = 25 + bi
    torso = poly_cells([(cx - tw - 3, 92), (cx + tw + 3, 92), (cx + tw + 2, 112), (cx + 20 + bi, 134), (cx + 19, 154), (cx - 19, 154), (cx - 20 - bi, 134), (cx - tw - 2, 112)])

    def m_torso(x, y):
        dx = (x - cx) / 26.0
        ph = y * 0.95 + (dx * dx) * 6.0 * (1 if (y // 12) % 2 == 0 else -1) + dx * 9.0 * (1 if (y // 12) % 2 == 0 else -1)
        rp = STAIN if stain_at(x, y) else LINEN
        m = ph % 5.4
        dt = -0.2 if m < 1.0 else (0.06 if m < 1.9 else 0.0)
        if _hash(x, y, 5) % 100 < 3:
            rp, dt = BROWN, 0.15
        return rp, dt
    fill(L, torso, 1.0, m_torso, 10)

    # open chest: a torn hole with dried skin, shadowed cavity and a rib cage
    ox, oy = cx - 5, 119
    hole = poly_cells([(ox - 14, 106), (ox - 4, 102), (ox + 9, 105), (ox + 15, 113), (ox + 12, 130), (ox + 4, 139), (ox - 8, 137), (ox - 15, 126), (ox - 17, 114)])

    def m_hole(x, y):
        return DRY, (-0.1 if _hash(x, y, 4) % 100 < 14 else -0.18)
    fill(L, hole, 1.6, m_hole, 3)
    cav = poly_cells([(ox - 11, 108), (ox, 105), (ox + 10, 109), (ox + 9, 126), (ox + 2, 134), (ox - 7, 132), (ox - 12, 122)])

    def m_cav(x, y):
        return DARK, 0.0
    fill(L, cav, 1.9, m_cav, 2)
    for k in range(5):                                  # ribs curve from the sternum round the cavity
        yy = 109 + k * 5.4
        rr = []
        for q in range(0, 12):
            f = q / 11.0
            rr.append((ox - 1 - f * 12 - 0.0, yy + 2.4 * f - 5.0 * f * (1 - f) * 0.0 + 2.6 * (1 - (1 - f) ** 2) - 0.8 * k * f * 0.0, 1.35 - 0.5 * f))
        stamp_path(L, interp(rr, 0.8), 2.4, lambda s, u, x, y: (BONE_R, 0.0 if u < 0.2 else -0.12))
        rr2 = [(ox + 1 + f * 11, yy + 2.2 * f + 0.4, 1.3 - 0.5 * f) for f in [q / 10.0 for q in range(11)]]
        stamp_path(L, interp(rr2, 0.8), 2.4, lambda s, u, x, y: (BONE_R, 0.0 if u < 0.2 else -0.12))
    stamp_path(L, interp([(ox, 106, 1.5), (ox, 138, 1.6)], 0.8), 2.5, lambda s, u, x, y: (BONE_R, 0.05))     # sternum
    # strips hanging off the torn bandage edge
    strip(L, ox - 14, 124, 2.2, 22, 2.2, p + 0.3, 2.8, 11, 0.3, 0.2, 0.2, 0.4, 0.8, False)
    strip(L, ox + 13, 120, 0.8, 24, 2.0, p + 1.9, 2.8, 12, 0.3, 0.2, 0.2, 0.4, 0.9, False)
    strip(L, ox - 10, 138, 2.0, 16, 1.8, p + 2.7, 2.8, 13, 0.3, 0.2, 0.2, 0.4, 0.8, False)
    # diagonal sash crossing the right shoulder to the hip
    sash = interp([(cx + 24, 94, 3.2), (cx + 14, 116, 3.4), (cx + 6, 136, 3.2), (cx - 2, 152, 3.0)], 0.9)
    stamp_path(L, sash, 3.4, m_ribbon(7))

    # --- belt with scarab/ankh, torn kilt strips and canopic jars on cords
    belt = poly_cells([(cx - 22, 148), (cx + 22, 148), (cx + 23, 159), (cx - 23, 159)])

    def m_belt(x, y):
        if (x - cx + 40) % 7 in (2, 3, 4) and 150 <= y <= 157:
            return LAPIS, 0.0
        return GOLD, (-0.14 if (y == 148 or y == 158) else 0.0)
    fill(L, belt, 6.0, m_belt, 4)
    ball(L, cx, 154, 6.0, 5.5, 6.6, GOLD)
    ball(L, cx, 154, 3.2, 3.0, 6.9, TURQ, 0.1)
    for dx_, dy_ in ((-6, 0), (6, 0), (-5, -3), (5, -3), (-5, 3), (5, 3)):
        L.put(cx + dx_, 154 + dy_, 6.5, GOLDD[3])
    L.put(cx - 1, 153, 7.2, TURQ[7])
    for k, jx in enumerate((-30, 31)):
        x0 = cx + jx + int(round(sw(k * 2) * 1.4))
        y0 = 166 + int(round(sw(k * 2 + 1) * 1.2))
        for yy in range(156, y0 - 4, 2):
            L.put(x0, yy, 6.2, GOLDD[3])
        _jar(L, x0, y0 + 6, k)

    # --- collar (smaller wesekh dome) and shoulders
    ccy = 88
    cr = (41.0, 24.0)

    def collar_ring(x, y):
        return math.sqrt(((x + 0.5 - cx) / cr[0]) ** 2 + ((y + 0.5 - ccy) / cr[1]) ** 2)
    collar = {(x, y) for y in range(82, 114) for x in range(cx - 44, cx + 45)
              if y >= 84 + 0.18 * max(0, abs(x - cx) - 12) and collar_ring(x, y) <= 1.0 and ((x - cx) / 14.0) ** 2 + ((y - 80) / 14.0) ** 2 >= 1.0}
    for (x, y) in collar:
        r = collar_ring(x, y)
        ang = math.atan2((y + 0.5 - ccy) / cr[1], (x + 0.5 - cx) / cr[0])
        ring = int((r - 0.2) * 8.0)
        bead = int(ang * (5 + ring * 3)) % 2
        pat = (GOLD, LAPIS, TURQ, GOLD, LAPIS, GOLDD, GOLD, GOLD)[max(0, min(7, ring))]
        if r > 0.93:
            pat = GOLD
        slope = 0.9 * (r - 0.6)
        n = (math.cos(ang) * slope, math.sin(ang) * slope, 1.0)
        ln = math.sqrt(slope * slope + 1)
        n = (n[0] / ln, n[1] / ln, n[2] / ln)
        dt = -0.13 if bead else 0.04
        if r > 0.965:
            dt -= 0.12
        L.put(x, y, 6.8 + r * 0.01, shade(n, pat, dt, x, y))
    rnd = random.Random(7)
    for k in range(4):
        x, y = cx + rnd.randint(-26, 26), rnd.randint(92, 104)
        for q in range(rnd.randint(5, 8)):
            if collar_ring(x, y) < 0.9:
                L.put(x, y, 3.5, BROWN[1])
            x += rnd.choice((-1, 0, 1, 1)); y += rnd.choice((0, 1, 1))
    # shoulder pads: bandaged round, a broken gold spiked plate
    for sgn in (-1, 1):
        sx, sy = cx + sgn * 33, 98
        ball(L, sx, sy, 9.0, 8.0, 5.0, LINEN)
        for q in range(-7, 8, 3):
            for t in range(-6, 7):
                if (sx - cx) * 0 + ((t * t) / 40.0 + (q * q) / 60.0) < 1.0:
                    L.put(int(sx + q * 0.6 + t * 0.2), int(sy + t), 5.1, LINEN[2]) if (t + q) % 5 == 0 else None
        plate = poly_cells([(sx - sgn * 3, sy - 9), (sx + sgn * 9, sy - 6), (sx + sgn * 12, sy + 2), (sx + sgn * 6, sy + 4), (sx + sgn * 8, sy - 2), (sx, sy - 1)])
        fill(L, plate, 5.6, lambda x, y: (GOLD, -0.05 if _hash(x, y, 2) % 100 < 20 else 0.0), 3)
        for q in range(3):                                  # spikes, one broken
            tipx = sx + sgn * (4 + q * 4)
            for t in range(4 - (q == 1) * 2):
                L.put(int(tipx), int(sy - 8 - t - q), 5.7, GOLD[6 - t])
    # --- nemes: back drape (narrower), a chunk of the crown broken off
    nemes_back = poly_cells([(cx - 6, 22), (cx + 4, 23), (cx + 10, 22), (cx + 16, 26), (cx + 20, 38), (cx + 23, 62), (cx + 26, 84), (cx + 14, 88), (cx, 84), (cx - 14, 88), (cx - 26, 84), (cx - 23, 62), (cx - 20, 38), (cx - 16, 26), (cx - 11, 22)])
    nemes_back = {(x, y) for (x, y) in nemes_back if not (x > cx + 9 and y < 29 and (x - cx - 9) * 1.4 > (y - 22) * 0.6 + 1)}

    def m_nemes(x, y):
        ph = y * 0.40 + abs(x - cx) * 0.08
        k = int(ph) % 2
        dt = -0.15 if (ph - int(ph)) < 0.17 else 0.0
        if _hash(x, y, 14) % 100 < 6:
            dt -= 0.12
        return (LAPIS if k else GOLD), dt
    fill(L, nemes_back, 2.5, m_nemes, 8)
    # --- face: cracked mask, exposed desiccated cheek and bare jaw
    fcx = cx
    face = poly_cells([(fcx - 12, 38), (fcx - 9, 31), (fcx, 29), (fcx + 9, 31), (fcx + 12, 38), (fcx + 12, 56), (fcx + 9, 68), (fcx + 5, 76), (fcx, 80), (fcx - 5, 76), (fcx - 9, 68), (fcx - 12, 56)])

    def edge(y):
        return fcx + 4 + int(2.2 * math.sin(y * 0.8) + 1.5 * math.sin(y * 1.9 + 1))

    def m_face(x, y):
        if y >= 63:
            # exposed jaw: bone with a dark mouth
            return BONE_R, (-0.12 if _hash(x, y, 33) % 100 < 14 else 0.0)
        if y > 38 and x > edge(y):
            return DRY, (-0.14 if _hash(x, y, 4) % 100 < 16 else 0.0)
        dt = -0.07 if _hash(x // 2, y // 2, 21) % 100 < 14 else 0.0
        return GOLD, dt
    fill(L, face, 8.0, m_face, 8)
    for y in range(40, 63):                         # the crack: a dark seam where the mask broke
        xx = edge(y)
        L.put(xx, y, 9.3, DARK[1]); L.put(xx - 1, y, 9.2, BROWN[1])
    for yy in range(37, 62):
        L.put(fcx - 11, yy, 9.1, GOLD[1]); L.put(fcx - 10, yy, 9.1, GOLD[3])
        L.put(fcx + 10, yy, 9.1, DRY[1]) if yy > 38 and fcx + 10 > edge(yy) else None
    for yy in range(52, 58):
        L.put(fcx - 8, yy, 9.1, GOLD[7]); L.put(fcx - 7, yy, 9.1, GOLD[6])
    # brow band
    for xx in range(fcx - 12, fcx + 13):
        for yy in (33, 34, 35):
            if int(xx - fcx + 40) % 5 in (1, 2) and yy in (33, 34):
                L.put(xx, yy, 9.0, LAPIS[3 + (yy == 33) * 2])
            else:
                L.put(xx, yy, 9.0, GOLDD[3 - (yy == 35)])
    # heavy brow ridge and eye sockets
    for sgn in (-1, 1):
        ex = fcx + sgn * 6
        for dx_ in range(-3, 4):
            L.put(ex + dx_, 46, 9.4, DARK[1] if abs(dx_) < 3 else BROWN[1])
            L.put(ex + dx_, 47, 9.4, DARK[0])
        for dx_ in range(-3, 4):
            for dy_ in range(0, 5):
                if abs(dx_) + dy_ * 0.6 < 4.2:
                    L.put(ex + dx_, 48 + dy_, 9.6, DARK[0 + (dy_ == 4)])
    # nose hole and cheekbones
    for yy in range(50, 60):
        L.put(fcx - 1, yy, 9.4, GOLD[6]); L.put(fcx, yy, 9.4, GOLD[4])
    for dx_, dy_ in ((-1, 60), (0, 60), (1, 60)):
        L.put(fcx + dx_, dy_, 9.5, DARK[0])
    L.put(fcx, 59, 9.5, DARK[0]); L.put(fcx - 1, 59, 9.4, DARK[1])
    for (xx, yy) in ((fcx - 9, 58), (fcx - 8, 59), (fcx - 9, 59), (fcx - 10, 57)):
        L.put(xx, yy, 9.4, GOLD[6])
    for (xx, yy) in ((fcx + 8, 57), (fcx + 9, 58), (fcx + 8, 59)):
        L.put(xx, yy, 9.4, BONE_R[6])
    # teeth: upper row, a dark gap, lower jaw row
    for xx in range(fcx - 6, fcx + 7):
        L.put(xx, 64, 9.5, BONE_R[7] if xx % 2 else BONE_R[5])
        L.put(xx, 65, 9.5, BONE_R[6] if xx % 2 else DARK[1])
        L.put(xx, 66, 9.5, DARK[0])
        L.put(xx, 67, 9.5, DARK[0] if abs(xx - fcx) > 4 else DARK[1])
        L.put(xx, 68, 9.5, BONE_R[7] if xx % 2 == 0 else BONE_R[4])
        L.put(xx, 69, 9.5, BONE_R[5] if xx % 2 == 0 else DARK[1])
    L.put(fcx - 4, 66, 9.6, BONE_R[6]); L.put(fcx + 3, 67, 9.6, BONE_R[6])           # a pair of fangs
    for yy in (70, 71):
        for xx in range(fcx - 3, fcx + 4):
            L.put(xx, yy, 9.3, BONE_R[3] if yy == 70 else BONE_R[1])
    L.put(fcx - 4, 70, 9.3, DARK[1]); L.put(fcx + 4, 70, 9.3, DARK[1])
    # lappets down over the collar
    for sgn in (-1, 1):
        lap = poly_cells([(cx + sgn * 12, 72), (cx + sgn * 20, 74), (cx + sgn * 22, 88), (cx + sgn * 22, 98), (cx + sgn * 17, 104), (cx + sgn * 13, 98), (cx + sgn * 12, 88)])
        fill(L, lap, 6.0, m_nemes, 6)
    # --- the rearing uraeus: coiled neck, flared hood, glowing eyes
    neck = interp([(cx, 34, 3.8), (cx - 4, 30, 3.6), (cx + 3, 27, 3.4), (cx, 24, 3.2)], 0.8)
    stamp_path(L, neck, 9.0, m_gold_bands(GOLD, LAPIS, 3.0))
    hood = {(x, y) for y in range(6, 30) for x in range(cx - 13, cx + 14)
            if ((x + 0.5 - cx) / 11.5) ** 2 + ((y + 0.5 - 17.0) / 10.0) ** 2 <= 1.0 and not (y > 22 and abs(x - cx) > 12 - (y - 22) * 1.6)}

    def m_hood(x, y):
        dx = abs(x + 0.5 - cx)
        if dx < 1.2 and 10 < y < 26:
            return LAPIS, 0.0
        if dx > 8.5:
            return GOLDD, 0.0
        if 3.6 < dx < 5.0 or (6.4 < dx < 7.2 and y > 12):
            return LAPIS, -0.1
        return GOLD, (-0.14 if y % 4 == 0 else 0.0)
    fill(L, hood, 9.2, m_hood, 5)
    ball(L, cx, 7, 4.2, 4.6, 9.7, GOLD)
    L.put(cx - 2, 6, 9.9, DARK[0]); L.put(cx + 2, 6, 9.9, DARK[0])
    L.put(cx - 1, 10, 9.9, BONE_R[7]); L.put(cx + 1, 10, 9.9, BONE_R[7]); L.put(cx, 11, 9.9, (200, 40, 56, 255)); L.put(cx, 12, 9.9, (200, 40, 56, 255))
    L.put(cx, 3, 9.9, GOLD[7]); L.put(cx, 4, 9.9, GOLD[7])
    L.put(cx, 31, 9.7, TURQ[5])
    # --- arms: bandaged shoulders, gold bracers, hands gripping the crook and the flail
    shaftL = [(cx - 46, 172), (cx - 60, 44)]
    shaftR = [(cx + 44, 172), (cx + 58, 58)]

    def on_shaft(s, y):
        f = (s[0][1] - y) / float(s[0][1] - s[1][1])
        return s[0][0] + (s[1][0] - s[0][0]) * f, y
    handL = on_shaft(shaftL, 112)
    handR = on_shaft(shaftR, 118)
    crook = interp([(shaftL[0][0], shaftL[0][1], 2.7), (shaftL[1][0], shaftL[1][1], 2.7)], 0.9)
    stamp_path(L, crook, 7.2, m_gold_bands(GOLD, LAPIS, 6.0))
    hook = interp([(shaftL[1][0], shaftL[1][1], 2.7), (cx - 67, 34, 2.8), (cx - 66, 24, 2.9), (cx - 57, 17, 3.0), (cx - 48, 22, 2.8)], 0.9)
    stamp_path(L, hook, 7.2, m_gold_bands(GOLD, BROWN, 5.0))
    fl = interp([(shaftR[0][0], shaftR[0][1], 2.6), (shaftR[1][0], shaftR[1][1], 2.6)], 0.9)
    stamp_path(L, fl, 7.2, m_gold_bands(GOLD, BROWN, 6.0))
    ball(L, cx + 58, 57, 4.2, 4.2, 7.4, GOLD)
    ball(L, cx + 58, 57, 1.8, 1.8, 7.8, TURQ, 0.2)
    for k, (ang, ln_, ph) in enumerate(((-1.0, 34, 0.0), (-0.38, 40, 2.1), (0.2, 36, 4.0))):
        a = ang + 0.2 * math.sin(p + ph)
        sx, sy = cx + 58, 55
        cpts = []
        for q in range(int(ln_) + 1):
            cpts.append((sx + math.cos(a) * q, sy + math.sin(a) * q + 0.02 * q * q, 1.2))
        stamp_path(L, cpts, 5.2, m_gold_bands(GOLD, GOLDD, 3.0))
        for q in range(2, len(cpts) - 2, 4):
            ball(L, cpts[q][0], cpts[q][1], 1.8, 1.8, 5.4, GOLD)
        ex, ey = cpts[-1][0], cpts[-1][1]
        ball(L, ex, ey + 1, 3.4, 3.4, 5.5, GOLD)
        ball(L, ex, ey + 1, 1.5, 1.5, 5.8, TURQ, 0.2)
        for (ddx, ddy) in ((0, -4), (3, -2), (-3, -2), (0, 5)):
            L.put(int(ex + ddx), int(ey + ddy), 5.6, GOLD[6])
    for sgn, hand in ((-1, handL), (1, handR)):
        sh = (cx + sgn * 33, 99)
        el = (cx + sgn * 40, 128)
        up = interp([(sh[0], sh[1], 7.0), (el[0], el[1], 5.8)], 0.9)
        stamp_path(L, up, 7.6, m_ribbon(sgn * 3 + 5))
        fa = interp([(el[0], el[1], 5.8), (hand[0], hand[1], 4.8)], 0.9)
        stamp_path(L, fa, 7.7, m_ribbon(sgn * 3 + 9))
        for k2 in range(3):                              # wrapped bandage cuffs and a tuft of loose strip at the elbow
            t = 0.1 + k2 * 0.3
            bx_, by_ = sh[0] + (el[0] - sh[0]) * t, sh[1] + (el[1] - sh[1]) * t
            for dd in range(-5, 6):
                L.put(int(bx_ + dd), int(by_ + dd * 0.0), 7.8, LINEN[1]) if abs(dd) > 3 and k2 == 1 else None
        bx, by = el[0] * 0.3 + hand[0] * 0.7, el[1] * 0.3 + hand[1] * 0.7
        bracer = interp([(bx - (hand[0] - el[0]) * 0.28, by - (hand[1] - el[1]) * 0.28, 6.4), (bx + (hand[0] - el[0]) * 0.28, by + (hand[1] - el[1]) * 0.28, 6.4)], 0.8)
        stamp_path(L, bracer, 8.0, m_gold_bands(GOLD, LAPIS, 4.0))
        for dd in (-1, 1):
            L.put(int(bx + dd * 2), int(by), 8.3, TURQ[6])
        # hand: palm ball, four fingers wrapped over the shaft, thumb
        hx, hy = hand
        ball(L, hx, hy, 5.2, 5.0, 8.1, BONE_R)
        for fgr in range(4):
            fy = int(hy - 4 + fgr * 2.4)
            for fx in range(-5, 4):
                L.put(int(hx + fx * (1 if sgn > 0 else -1) * 1), fy, 8.4, BONE_R[4 if fx % 2 else 5]) if fx >= -5 else None
            L.put(int(hx - 5 * sgn), fy, 8.5, BONE_R[2])
            L.put(int(hx + 4 * sgn), fy, 8.5, DARK[1])
        ball(L, hx - sgn * 2, hy - 6, 2.0, 2.4, 8.3, BONE_R)
    # --- crown shards, floating ankh and canopic jars drifting in the aura
    for k, (sx, sy, sz, sg) in enumerate(((cx - 34, 28, 8, 1), (cx + 34, 12, 9, -1), (cx + 24, 40, 6, 1), (cx - 22, 8, 6, -1))):
        oy_ = int(round(math.sin(p + k * 1.7) * 2.0))
        tri = poly_cells([(sx - sz * 0.7, sy + oy_ + sz), (sx, sy + oy_ - sz * 1.4), (sx + sz * 0.7 * sg, sy + oy_ + sz * 0.4), (sx + sz * 0.2, sy + oy_ + sz * 1.2)])
        fill(L, tri, 5.0, lambda x, y: (GOLD, -0.05 if (x + y) % 5 == 0 else (0.1 if (x // 2 + y) % 4 == 0 else 0.0)), 3)
    ax_, ay_ = cx + 76, 108 + int(round(sw(2.0, 3.0)))
    _ankh(L, ax_, ay_)
    _jar(L, cx - 80, 148 + int(round(sw(3.4, 2.5))), 1)
    _jar(L, cx + 80, 168 + int(round(sw(0.6, 2.5))), 3)
    return L


def _jar(L, x0, y0, kind):
    ball(L, x0, y0, 4.8, 7.2, 6.6, LAPIS)
    for yy in (y0 - 3, y0 + 2):
        for xx in range(x0 - 3, x0 + 4):
            L.put(xx, yy, 6.9, GOLD[4 if yy < y0 else 3])
    ball(L, x0, y0 - 8.0, 4.8, 3.4, 6.8, GOLD)
    if kind == 1:
        L.put(x0, y0 - 12, 7.0, GOLD[6]); L.put(x0 + 1, y0 - 11, 7.0, GOLD[6])
    elif kind == 3:
        L.put(x0 - 3, y0 - 11, 7.0, GOLD[6]); L.put(x0 + 3, y0 - 11, 7.0, GOLD[6])
        L.put(x0 - 3, y0 - 12, 7.0, GOLD[5]); L.put(x0 + 3, y0 - 12, 7.0, GOLD[5])
    L.put(x0 - 1, y0 - 8, 7.2, DARK[0]); L.put(x0 + 1, y0 - 8, 7.2, DARK[0])
    L.put(x0, y0 + 5, 7.2, TURQ[5]); L.put(x0, y0 + 6, 7.2, TURQ[4])


def _ankh(L, x0, y0):
    mat = m_gold_bands(GOLD, GOLD, 99)
    stamp_path(L, interp([(x0, y0 - 2, 2.0), (x0, y0 + 20, 1.9)], 0.8), 6.0, mat)
    stamp_path(L, interp([(x0 - 8, y0 + 5, 1.8), (x0 + 8, y0 + 5, 1.8)], 0.8), 6.0, mat)
    ring = [(x0 + math.cos(a / 8.0) * 5.0, y0 - 6 + math.sin(a / 8.0) * 6.5, 1.8) for a in range(0, 52)]
    stamp_path(L, ring, 6.0, mat)
    L.put(x0, y0 + 5, 6.4, TURQ[6])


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
    rnd = random.Random(5)
    w, h = c.w, c.h
    cand = []
    for y in range(4, h - 4):
        for x in range(4, w - 4):
            if c.px[y * w + x][3] and c.px[y * w + x + 1][3] == 0 and y > 80 and rnd.random() < 0.04:
                cand.append((x, y, 1))
            elif c.px[y * w + x][3] and c.px[y * w + x - 1][3] == 0 and y > 80 and rnd.random() < 0.04:
                cand.append((x, y, -1))
    for (x, y, s) in cand[:50]:
        ln = 2 + (x * 7 + y) % 3
        for q in range(1, ln + 1):
            xx = x + s * q
            yy = y + int(round(math.sin(p + x * 0.3 + q * 0.7) * 1.0)) + q // 2
            if 0 <= xx < w and 0 <= yy < h and c.px[yy * w + xx][3] == 0:
                c.px[yy * w + xx] = LINEN[4] if q % 2 else STAIN[3]


BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
GLOWC = [(14, 30, 56, 255), (20, 52, 78, 255), (28, 92, 104, 255), (52, 150, 148, 255), (130, 214, 190, 255)]
AURAC = [(60, 52, 92, 255), (112, 84, 84, 255), (196, 150, 84, 255), (204, 160, 86, 255), (240, 214, 150, 255)]


def _aura(c, frame, cx):
    """Soul glow hugging the silhouette (teal, stepped with ordered dither) inside a larger sand-storm halo with a swirl."""
    w, h = c.w, c.h
    p = frame * math.pi / 2.0
    INF = 99.0
    d = [0.0 if c.px[i][3] else INF for i in range(w * h)]
    for y in range(h):
        for x in range(w):
            i = y * w + x
            v = d[i]
            if v:
                if x and d[i - 1] + 1 < v: v = d[i - 1] + 1
                if y and d[i - w] + 1 < v: v = d[i - w] + 1
                if x and y and d[i - w - 1] + 1.4 < v: v = d[i - w - 1] + 1.4
                if y and x < w - 1 and d[i - w + 1] + 1.4 < v: v = d[i - w + 1] + 1.4
                d[i] = v
    for y in range(h - 1, -1, -1):
        for x in range(w - 1, -1, -1):
            i = y * w + x
            v = d[i]
            if v:
                if x < w - 1 and d[i + 1] + 1 < v: v = d[i + 1] + 1
                if y < h - 1 and d[i + w] + 1 < v: v = d[i + w] + 1
                if x < w - 1 and y < h - 1 and d[i + w + 1] + 1.4 < v: v = d[i + w + 1] + 1.4
                if x and y < h - 1 and d[i + w - 1] + 1.4 < v: v = d[i + w - 1] + 1.4
                d[i] = v
    fl = 1.0 + 0.04 * math.sin(p)
    for y in range(h):
        for x in range(w):
            i = y * w + x
            if c.px[i][3]:
                continue
            bt = BAYER[y & 3][x & 3] / 16.0
            dist = d[i]
            ang = math.atan2((y - 120) / 108.0, (x - cx) / 92.0)
            r = math.sqrt(((x - cx) / (92.0 * fl)) ** 2 + ((y - 120) / (108.0 * fl)) ** 2)
            r *= 1.0 + 0.05 * math.sin(3 * ang + p) + 0.03 * math.sin(5 * ang - 2 * p)
            col = None
            g = 1.0 - dist / 11.0                       # tight soul glow
            if g > 0:
                lv = g * 3.2 + 0.3 * math.sin(p + x * 0.2)
                k = int(lv + bt)
                if k >= 1:
                    col = GLOWC[min(4, k)]
            if col is None and r < 1.0:                 # sand halo, strongest near the silhouette
                gg = (1.0 - r) * 1.0
                gg = gg * 2.0 - 0.1 + 0.12 * math.sin(ang * 4 - p)
                lv = gg * 3.4
                k = int(lv + bt)
                # sparser mid halo so it reads as drifting grit not a solid disc
                if k >= 1 and _hash(x, y, 70 + frame) % 100 < 88:
                    col = AURAC[min(2, k - 1)]
            if col is not None:
                c.px[i] = col


def _sand(c, frame, cx):
    w, h = c.w, c.h
    rnd = random.Random(99)
    for k in range(90):                                    # grit rising off the body and falling from the legs, looped over four frames
        t = ((frame / 4.0) + rnd.random()) % 1.0
        x0 = cx + rnd.randint(-60, 60)
        if k % 2:
            y = int(172 + t * 54)
            x = int(cx + (x0 - cx) * (0.25 + t * 0.9) + math.sin(t * 6.283 + k) * 3)
        else:
            y = int(190 - t * 150)
            x = int(x0 + math.sin(t * 6.283 * 2 + k) * 4)
        col = (SANDHI, SANDMD, SANDMD, SANDLO)[k % 4]
        if 0 <= x < w and 0 <= y < h and c.px[y * w + x][3] == 0:
            c.px[y * w + x] = col
            if k % 4 == 0 and x + 1 < w and c.px[y * w + x + 1][3] == 0:
                c.px[y * w + x + 1] = SANDMD
    for k in range(60):
        x = rnd.randint(cx - 56, cx + 56)
        y = h - 7 + rnd.randint(-3, 4)
        if 0 <= x < w and c.px[y * w + x][3] == 0:
            c.px[y * w + x] = SANDMD if k % 3 else SANDHI


def _glows(c, frame, cx):
    pulse = (1.0, 0.8, 1.0, 0.85)[frame]
    W = lambda x, y, col: c.set(x, y, col)
    for sgn in (-1, 1):
        ex = cx + sgn * 6
        for dx_ in range(-3, 4):
            for dy_ in (0, 1, 2):
                if abs(dx_) + dy_ * 0.5 < 3.6:
                    W(ex + dx_, 49 + dy_, (20, 150, 140, 255))
        for dx_ in range(-2, 3):
            W(ex + dx_, 50, (60, 226, 196, 255))
            W(ex + dx_, 51, (60, 226, 196, 255))
        W(ex, 50, (214, 255, 244, 255)); W(ex - sgn, 50, (214, 255, 244, 255))
        if pulse > 0.9:                                  # glow spills on the cheeks
            W(ex - 4, 50, (30, 130, 124, 255)); W(ex + 4, 50, (30, 130, 124, 255)); W(ex, 53, (30, 130, 124, 255))
    # cobra eyes
    for sx in (-2, 2):
        W(cx + sx, 6, (230, 255, 248, 255)); W(cx + sx, 5, (62, 220, 190, 255)); W(cx + sx * 2, 6, (20, 150, 140, 255))
    W(cx, 14, (210, 40, 50, 255)) if False else None
    # soul ember in the open chest
    ox, oy = cx - 5, 123
    W(ox, oy, (214, 255, 244, 255))
    for (dx_, dy_) in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        W(ox + dx_, oy + dy_, (60, 226, 196, 255))
    if pulse > 0.9:
        for (dx_, dy_) in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            W(ox + dx_, oy + dy_, (20, 150, 140, 255))


def boss_forgotten(frame, w=190, h=230):
    frame %= 4
    cx = w // 2
    L = _build(frame, w, h)
    c = _compose(L, w, h)
    _rim(c, L)
    art.outline_sel(c, 0.26)
    art.quantize(c, 104)
    _frays(c, frame * math.pi / 2.0, cx)
    _aura(c, frame, cx)
    _sand(c, frame, cx)
    _glows(c, frame, cx)
    return c
