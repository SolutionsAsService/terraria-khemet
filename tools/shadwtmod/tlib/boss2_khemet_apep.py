"""boss2_khemet_apep: Apep, the Serpent that Eats the Sun, redrawn at Calamity scale (250 by 280).

A night-black cobra-dragon rearing out of a sand-sunk S-coil. The body is one long spine (cubic beziers) shaded by a fast tube shader (nearest-sample, curvature-following
overlapping scales, dull-gold belly plates, violet and crimson light shot through the obsidian, a second crimson rim light). The hood is a per-pixel ribbed membrane with two
glowing eye-markings; the head is built from the same tube shader (skull, upper jaw, lower jaw) with a burning throat, bone fangs and a forked tongue. Wounds leak sun-fire.
Deterministic: no random, only hashes.
"""
import math
from .psprite import Canvas, hexc, mix
from .art import _hash, _mask, lit_cells, outline_sel, quantize

W_DEFAULT, H_DEFAULT = 250, 280


def _r(*xs):
    return [hexc(x) for x in xs]


OBS = _r("#04030a", "#0a0716", "#130c26", "#1d1238", "#2c1b50", "#41306e", "#5f4b94", "#8a77bf")
VIO = _r("#0c0618", "#1a0f3a", "#2e1f68", "#4a3496", "#6c52bc", "#9a84e0")
CRIM = _r("#14030a", "#34060f", "#5e0b1a", "#8e1226", "#c4203a", "#f0506a")
PLATE = _r("#140e04", "#2c200a", "#54400f", "#86651e", "#b88f32", "#e0bd58")
HOODM = _r("#07040e", "#100a20", "#1c1238", "#2c1c56", "#3f2a78", "#5c44a0")
SAND = _r("#2a1c28", "#4a3236", "#7a5a48", "#a88458", "#cfae76", "#ecd49a")
FIRE = _r("#3a0a04", "#9a2406", "#e85a0c", "#ffa820", "#ffe060", "#fff6b8")
MOUTH = _r("#120408", "#2c0710", "#5a0c18", "#901620", "#c8301c", "#f0701c")
BONE = _r("#2c2418", "#6c5e44", "#b4a47c", "#e6d8a8", "#fff4d0")
BLOOD = _r("#240407", "#520a12", "#86121a", "#bc2228", "#e8523a")
EYE = hexc("#ffd23c")
EYEH = hexc("#fff4a0")
RIM2 = hexc("#e03a4a")


def _n3(v):
    n = math.sqrt(sum(a * a for a in v)) or 1.0
    return tuple(a / n for a in v)


LIGHT = _n3((-0.52, -0.66, 0.54))
LIGHT2 = _n3((0.60, 0.55, 0.36))


def bez(p0, p1, p2, p3, n=60):
    out = []
    for i in range(n + 1):
        t = i / float(n)
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def resample(pts, sp):
    out = [pts[0]]
    need = sp
    px, py = pts[0]
    for (x, y) in pts[1:]:
        seg = math.hypot(x - px, y - py)
        while seg >= need and seg > 0:
            t = need / seg
            px, py = px + (x - px) * t, py + (y - py) * t
            out.append((px, py))
            seg = math.hypot(x - px, y - py)
            need = sp
        need -= seg
        px, py = x, y
    return out


def samples(pts, rad, sp=1.4):
    pts = resample(pts, sp)
    n = len(pts)
    smp = []
    arc = 0.0
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 2)]
        b = pts[min(n - 1, i + 2)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        if i:
            arc += math.hypot(x - pts[i - 1][0], y - pts[i - 1][1])
        smp.append((x, y, rad(i / float(max(1, n - 1))), tx / ln, ty / ln, arc))
    return smp


def tube(c, smp, ramp=OBS, ss=4.6, seed=1, belly=0.0, bsign=1.0, pale=PLATE, rim=True, dark=0.0, scales=True, bell_ss=None, shot=True, cut_end=False):
    n = len(smp)
    W, H = c.w, c.h
    best = {}
    for i, (cx, cy, r, tx, ty, ar) in enumerate(smp):
        r2 = r * r
        if cut_end and i == n - 1:
            continue
        for yy in range(max(0, int(cy - r - 1)), min(H, int(cy + r + 2))):
            dy = yy + 0.5 - cy
            for xx in range(max(0, int(cx - r - 1)), min(W, int(cx + r + 2))):
                dx = xx + 0.5 - cx
                q = (dx * dx + dy * dy)
                if q > r2:
                    continue
                k = yy * W + xx
                o = best.get(k)
                if o is None or q / r2 < o[0]:
                    best[k] = (q / r2, i, (dx * ty - dy * tx) / r)
    nr = len(ramp) - 1
    for k, (q, i, u) in best.items():
        xx, yy = k % W, k // W
        cx, cy, r, tx, ty, ar = smp[i]
        px_, py_ = ty, -tx
        u = max(-0.999, min(0.999, u))
        nz = math.sqrt(1 - u * u)
        nxv, nyv = px_ * u, py_ * u
        d1 = max(0.0, nxv * LIGHT[0] + nyv * LIGHT[1] + nz * LIGHT[2])
        d2 = nxv * LIGHT2[0] + nyv * LIGHT2[1] + nz * LIGHT2[2]
        isb = belly and (u * bsign > belly)
        if isb:
            v = 0.0 + 0.74 * d1
            row = (ar + (xx + 0.5 - cx) * tx + (yy + 0.5 - cy) * ty) / (bell_ss or ss * 1.3)
            ri = int(math.floor(row))
            fb = row - ri
            if fb > 0.78:
                v -= 0.34
            elif fb < 0.22:
                v += 0.12
            v += ((_hash(ri, 3, seed) % 100) - 50) / 800.0
            if abs(u * bsign - belly) < 0.10:
                v -= 0.24
            v -= dark
            idx = max(0, min(len(pale) - 1, int(v * (len(pale) - 0.1))))
            col = pale[idx]
            if rim and d2 > 0.84:
                col = mix(col, RIM2, 0.35)
            c.set(xx, yy, col)
            continue
        v = 0.0 + 0.60 * d1
        sh = 0
        if scales:
            row = (ar + (xx + 0.5 - cx) * tx + (yy + 0.5 - cy) * ty) / ss
            ri = int(math.floor(row))
            fb = row - ri
            lat = math.asin(u)
            colv = lat * r / ss + 0.5 * (ri % 2)
            ci = int(math.floor(colv))
            fa = colv - ci
            hs = _hash(ci, ri, seed) % 100
            v += ((hs - 50) / 50.0) * 0.045
            edge = 0.66 + 0.55 * (0.25 - (fa - 0.5) ** 2)
            if fb > edge:
                v -= 0.24
            elif fb > edge - 0.14:
                v -= 0.08
            elif fb < 0.22 and 0.2 < fa < 0.7:
                v += 0.10
            if fa < 0.10 or fa > 0.94:
                v -= 0.06
            if fb < 0.18 and 0.38 < fa < 0.56 and d1 > 0.5 and hs < 24:
                v += 0.34
            if shot and 0.1 < fb < edge - 0.14:
                sh = 1 if hs < 9 else (2 if hs < 15 else 0)
        v -= dark
        idx = max(0, min(nr, int(v * (nr + 0.5))))
        if sh == 1 and idx >= 1:
            col = VIO[min(5, max(1, idx * 5 // nr + (1 if d1 > 0.45 else 0)))]
        elif sh == 2 and idx >= 1:
            col = CRIM[min(5, max(1, idx * 5 // nr + (1 if d1 > 0.45 else 0)))]
        else:
            col = ramp[idx]
        if q > 0.86 and d1 < 0.2 and col in ramp:
            col = ramp[max(0, ramp.index(col) - 1)]
        if rim and d2 > 0.86:
            col = mix(col, RIM2, 0.45 if d2 > 0.94 else 0.22)
        c.set(xx, yy, col)


def spike(c, base, tip, wd, ramp=OBS, tipcol=None):
    bx, by = base
    tx, ty = tip
    ln = math.hypot(tx - bx, ty - by) or 1.0
    nx, ny = -(ty - by) / ln, (tx - bx) / ln
    pts = [(bx + nx * wd, by + ny * wd), (tx, ty), (bx - nx * wd, by - ny * wd)]
    cells = _mask(pts)
    lit_cells(c, cells, ramp)
    if tipcol:
        for (x, y) in cells:
            if math.hypot(x - tx, y - ty) < ln * 0.30:
                c.set(x, y, tipcol)


def glow(c, x, y, r, col, st=(0.50, 0.26, 0.11), step=3):
    R = r + step * 2
    for yy in range(int(y - R - 1), int(y + R + 2)):
        for xx in range(int(x - R - 1), int(x + R + 2)):
            p = c.get(xx, yy)
            if p[3] == 0:
                continue
            d = math.hypot(xx + 0.5 - x, yy + 0.5 - y)
            if d <= r:
                k = st[0]
            elif d <= r + step:
                k = st[1]
            elif d <= r + step * 2:
                k = st[2]
            else:
                continue
            c.set(xx, yy, mix(p, col, k))


def flame(c, x, y, hgt, f, seed, wd=4.0):
    for k, (dx, wm, hm) in enumerate(((0.0, 1.0, 1.0), (-wd * 0.95, 0.62, 0.60), (wd * 0.95, 0.56, 0.72))):
        hh = hgt * hm * (0.72 + 0.56 * ((_hash(f, k, seed) % 100) / 100.0))
        lean = (((_hash(f, k + 9, seed) % 100) - 50) / 50.0) * 2.6
        bx = x + dx
        for shr, col in ((1.0, FIRE[2]), (0.72, FIRE[3]), (0.42, FIRE[4])):
            w2, h2 = wd * wm * shr, hh * shr
            pts = [(bx - w2, y + 1), (bx - w2 * 0.92, y - h2 * 0.4), (bx + lean * shr, y - h2), (bx + w2 * 0.92, y - h2 * 0.45), (bx + w2, y + 1)]
            for (xx, yy) in _mask(pts):
                c.set(xx, yy, col)


def wound(c, x, y, f, seed, ln=11, ang=0.5, drip=True):
    """A sun-fire gash: ember crack, hot core, three-step glow and a drip that changes length per frame."""
    pts = []
    for k in range(ln):
        a = ang + (((_hash(k, seed, 5) % 100) - 50) / 50.0) * 0.7
        pts.append((x + (k - ln / 2.0) * math.cos(ang) * 0.9 + 0.9 * math.sin(k * 1.7), y + (k - ln / 2.0) * math.sin(ang) * 0.9 + 0.9 * math.cos(k * 1.3)))
    glow(c, x, y, ln * 0.12, FIRE[3], (0.42, 0.22, 0.10), 3)
    cells = set((int(px), int(py)) for (px, py) in pts)
    for (xx, yy) in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (xx + dx, yy + dy)
            if q not in cells and c.get(*q)[3]:
                c.set(q[0], q[1], FIRE[1])
    for (xx, yy) in cells:
        c.set(xx, yy, FIRE[3])
    for (xx, yy) in list(cells)[::2]:
        c.set(xx, yy, FIRE[4])
    if drip:
        lowest = max(cells, key=lambda p: p[1])
        dl = 3 + (_hash(f, seed, 11) % 6)
        for k in range(dl):
            c.set(lowest[0], lowest[1] + 1 + k, FIRE[3] if k < dl - 1 else FIRE[2])
            if k < 2:
                c.set(lowest[0] + 1, lowest[1] + 1 + k, FIRE[2])


def spine_pts():
    """The body spine, tail tip to hood: tail, ground loop, rising bend, S crossing, neck. Returned unwarped."""
    T = bez((232, 208), (244, 224), (240, 244), (224, 248), 24)
    A = bez((224, 248), (196, 256), (150, 270), (80, 266), 70)[0:] + []
    A2 = bez((80, 266), (56, 262), (40, 250), (38, 238), 24)
    B = bez((38, 238), (14, 205), (60, 180), (112, 176), 60)
    C = bez((112, 176), (190, 182), (200, 140), (150, 128), 60)
    D = bez((150, 128), (118, 118), (122, 92), (104, 68), 50)
    pts = list(T)
    for seg in (A, A2, B, C, D):
        pts += seg[1:]
    return pts


def body_rad(t):
    base = 17.0 - 5.2 * t + 1.1 * math.sin(t * 22.0)
    if t < 0.13:
        return min(base, 0.9 + 15.6 * (t / 0.13) ** 0.9)
    return base


def warp(x, y, sw, fl=0.0):
    k0 = max(0.0, (252.0 - y) / 190.0)
    return x + sw * k0 ** 1.4 + fl * math.sin(k0 * 5.6) * min(1.0, k0 * 2.0), y


def sand_base(c, f):
    W = c.w
    ytop = {}
    for x in range(4, W - 3):
        taper = (abs(x - 125.0) / 121.0) ** 3.2 * 15.0
        ytop[x] = 261.0 + 4.0 * math.sin(x * 0.055) + 2.5 * math.sin(x * 0.17 + 1.0) + taper
    for x, yt in ytop.items():
        y0 = int(yt)
        sl = (ytop.get(x + 2, yt) - ytop.get(x - 2, yt)) / 4.0
        for y in range(y0, c.h - 1):
            dep = (y - yt) / 20.0
            v = 0.72 - 0.34 * dep - 0.55 * sl
            rip = ((y - yt) / 3.3 + math.sin(x * 0.09 + (y - yt) * 0.2) * 0.8) % 1.0
            if rip < 0.18:
                v -= 0.14
            elif rip < 0.30:
                v += 0.05
            v += ((_hash(x // 2, y // 2, 41) % 100) - 50) / 900.0
            if y - y0 == 0:
                v += 0.12
            above = c.get(x, y0 - 1)
            if above[3] and y - y0 < 3:
                v -= 0.42
            idx = max(0, min(5, int(v * 6.2)))
            c.set(x, y, SAND[idx])
    # grains tumbling off the dune: wind streaks
    for k in range(5):
        x = 14 + (_hash(k, 1, 77) % 220)
        y = int(ytop.get(x, 262)) - 1
        if not c.get(x, y - 1)[3] and not c.get(x, y)[3]:
            c.set(x, y, SAND[3])
            c.set(x + 1, y, SAND[2])


def _depths(cells, cap=9):
    dep = {}
    cur = []
    for (x, y) in cells:
        if any((x + dx, y + dy) not in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            dep[(x, y)] = 0
            cur.append((x, y))
    for d in range(1, cap):
        nxt = []
        for (x, y) in cur:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if q in cells and q not in dep:
                    dep[q] = d
                    nxt.append(q)
        cur = nxt
    for q in cells:
        dep.setdefault(q, cap)
    return dep


def hood(c, cx, top, bot, rx, flare, seed, f):
    """Hood membrane: raised spoke ribs from the neck, scaled membrane between them, scalloped torn edge, gold-bone rib tips."""
    cells = {}
    for y in range(top, bot + 1):
        s = (y - top) / float(bot - top)
        hw = rx * flare * (math.sin(math.pi * s ** 0.70)) ** 0.74
        if hw < 2:
            continue
        mid = cx + 16.0 * s - 8.0
        x0 = int(round(mid - hw * 0.90))
        x1 = int(round(mid + hw * 1.0))
        if 0.54 < s < 0.64:
            x1 -= int(11 * math.sin((s - 0.54) / 0.10 * math.pi))
        for x in range(x0, x1):
            cells[(x, y)] = (mid, hw, s)
    ax, ay = cx + 6.0, bot + 8.0
    RIB = 0.19
    dep = _depths(cells)
    # torn scallops between the ribs
    for (x, y) in list(cells):
        ang = math.atan2(x + 0.5 - ax, ay - y)
        pos = ang / RIB
        ri = int(math.floor(pos))
        fr = pos - ri
        g = (_hash(ri, 5, seed) % 100) / 100.0
        bump = max(0.0, math.sin(math.pi * min(1.0, max(0.0, (fr - 0.22) / 0.70)))) ** 1.1
        depth_cut = (4.0 + 9.0 * g) * bump + (((_hash(x, y // 2, seed) % 100) - 50) / 50.0) * 0.9
        if dep[(x, y)] < depth_cut and cells[(x, y)][2] < 0.93:
            del cells[(x, y)]
    dep = _depths(cells)
    for (x, y), (mid, hw, s) in cells.items():
        nx = (x + 0.5 - mid) / max(hw, 1.0)
        ang = math.atan2(x + 0.5 - ax, ay - y)
        d = math.hypot(x + 0.5 - ax, ay - y)
        pos = ang / RIB
        ri = int(math.floor(pos))
        fr = pos - ri
        v = 0.50 - 0.30 * nx - 0.20 * (s - 0.35)
        rib = 0
        if fr < 0.09:
            v += 0.42
            rib = 2
        elif fr < 0.22:
            v += 0.26 - 0.9 * (fr - 0.09)
            rib = 1
        elif fr < 0.29:
            v -= 0.22
        elif fr > 0.93:
            v -= 0.12
        else:
            # scale rows between ribs, staggered per rib
            row = d / 3.6 + 0.5 * (ri % 2)
            rf = row - math.floor(row)
            if rf < 0.20:
                v -= 0.11
            elif rf > 0.80:
                v += 0.05
            v -= 0.05 * (1 - abs(fr - 0.6) * 2) * 0.0
        v += ((_hash(x // 3, y // 3, seed) % 100) - 50) / 800.0
        dp = dep[(x, y)]
        idx = max(0, min(5, int(v * 6.4)))
        col = HOODM[idx]
        hs = _hash(x // 2, y // 2, seed + 3) % 100
        if rib == 2:
            col = VIO[5]
        elif rib == 1 and idx >= 2:
            col = VIO[min(5, idx - 1)] if (d / 4.0) % 1.0 > 0.2 else VIO[1]
        elif hs > 97 and idx >= 2:
            col = CRIM[min(5, idx - 1)]
        if dp == 0:
            col = PLATE[3] if (nx < 0.35 and rib) else (PLATE[2] if nx < 0.35 else PLATE[1])
        elif dp == 1 and rib == 0:
            col = mix(col, VIO[1], 0.3)
        # ember glow along torn edges near the hot lower right
        if dp in (1, 2) and s > 0.45 and nx > 0.2 and hs < 22:
            col = mix(col, CRIM[3], 0.55)
        c.set(x, y, col)
    # bone-gold rib tips poking past the torn edge
    for i in range(-6, 5):
        a = (i + 0.07) * RIB
        last = None
        for dd in range(30, 150):
            px, py = ax + dd * math.sin(a), ay - dd * math.cos(a)
            if (int(px), int(py)) in cells:
                last = (px, py, dd)
        if last is None:
            continue
        px, py, dd = last
        ln = 7.0 + (_hash(i, 2, seed) % 7)
        tip = (px + ln * math.sin(a), py - ln * math.cos(a))
        spike(c, (px - 2.5 * math.sin(a), py + 2.5 * math.cos(a)), tip, 2.4, PLATE, PLATE[5])
    return cells


def sun_disc(c, cx, cy, r, f):
    """A great sun being eaten: hot disc with banded rim, a bite taken out of it, heat rays and flares."""
    bx, by, br = cx + 26.0, cy + 8.0, r * 0.82
    for y in range(int(cy - r - 14), int(cy + r + 15)):
        for x in range(int(cx - r - 14), int(cx + r + 15)):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dx, dy)
            if math.hypot(x + 0.5 - bx, y + 0.5 - by) < br:
                continue
            if d <= r:
                u = d / r
                v = 1.0 - u ** 1.6
                v += 0.08 * math.sin(math.atan2(dy, dx) * 9 + u * 6)
                idx = 5 if u < 0.20 else 4 if u < 0.46 else 3 if u < 0.76 else 2 if u < 0.92 else 1
                c.set(x, y, FIRE[idx])

    for k in range(22):
        a = k * 6.2832 / 22 + 0.1
        ln = 7 + (_hash(k, 3, 8) % 13)
        spike(c, (cx + math.cos(a) * (r - 1), cy + math.sin(a) * (r - 1)), (cx + math.cos(a) * (r + ln), cy + math.sin(a) * (r + ln)), 2.2 if ln > 12 else 1.6, FIRE, FIRE[4] if ln > 14 else None)
    # the bite edge: scorched dark rim with cinders
    for y in range(int(cy - r - 2), int(cy + r + 3)):
        for x in range(int(cx - r - 2), int(cx + r + 3)):
            if c.get(x, y)[3] == 0:
                continue
            e = math.hypot(x + 0.5 - bx, y + 0.5 - by) - br
            if 0 <= e < 3.2:
                c.set(x, y, FIRE[0] if e < 1.6 else FIRE[1])


def eye_mark(c, x, y, r, f, seed):
    """A glowing eye-marking on the hood: gold ring with studs, crimson iris, black slit pupil, 3-step glow."""
    pulse = 0.7 * math.sin(f * math.pi / 2 + seed)
    glow(c, x, y, r + 0.5 + pulse, EYE, (0.34, 0.14, 0.0), 2)
    for yy in range(int(y - r - 1), int(y + r + 2)):
        for xx in range(int(x - r - 1), int(x + r + 2)):
            dx, dy = (xx + 0.5 - x) / r, (yy + 0.5 - y) / (r * 1.12)
            d = math.hypot(dx, dy)
            if d > 1.0:
                continue
            if d > 0.84:
                col = PLATE[5] if dx + dy < 0 else PLATE[4]
                if int((math.atan2(dy, dx) + 3.2) / 0.45) % 2 == 0:
                    col = PLATE[3]
            elif d > 0.68:
                col = PLATE[1]
            else:
                col = CRIM[3] if d > 0.52 else (CRIM[4] if d > 0.30 else CRIM[5])
                if dx + dy < -0.3 and d > 0.30:
                    col = CRIM[5]
            if abs(dx) < 0.15 + 0.07 * (1 - abs(dy)) and abs(dy) < 0.64:
                col = OBS[0]
            c.set(xx, yy, col)
    c.set(int(x - r * 0.45), int(y - r * 0.5), EYEH)
    c.set(int(x - r * 0.45) + 1, int(y - r * 0.5), EYEH)
    c.set(int(x - r * 0.45), int(y - r * 0.5) + 1, EYE)


def tongue_fire(c, x, y, hgt, f, seed, wd, lean=0.0, ang=0.0):
    """A curling fire tongue: path-swept layers (orange, gold, white-hot) that flicker with a loopable 4-frame phase."""
    ph = f * math.pi / 2.0 + (_hash(seed, 1, 5) % 100) / 100.0 * 6.0
    hh = hgt * (0.80 + 0.26 * math.sin(ph))
    bend = lean + 2.6 * math.sin(ph + 1.3)
    for shr, col in ((1.0, FIRE[2]), (0.74, FIRE[3]), (0.46, FIRE[4]), (0.22, FIRE[5])):
        n = int(hh * shr * 1.5) + 2
        for k in range(n + 1):
            u = k / float(n)
            px = x + math.sin(ang) * u * hh * shr + bend * (u * shr) ** 2 * 1.6
            py = y - math.cos(ang) * u * hh * shr
            rr = wd * shr * (1 - u ** 1.4) ** 0.62 + 0.6
            c.disc(px, py, rr, col)


def burst(c, x, y, size, f, seed):
    """A big wound-fire burst: ember bed, hot core, tall curling tongues, rising embers, glow on the flesh around."""
    glow(c, x, y + 2, size * 0.5, FIRE[3], (0.34, 0.18, 0.08), 3)
    for k, (ang, hm, wm, ln) in enumerate(((0.0, 1.35, 1.0, 0.0), (-0.34, 0.95, 0.66, -3.5), (0.38, 1.05, 0.7, 3.5), (-0.7, 0.6, 0.5, -3.0), (0.72, 0.66, 0.5, 3.0))):
        tongue_fire(c, x + ang * 7.0, y, size * hm, f, seed + k * 7, size * 0.25 * wm, ln, ang)
    bed = size * 0.16
    c.disc(x, y + 1, bed * 1.3, FIRE[1])
    c.disc(x, y, bed * 0.9, FIRE[2])
    c.disc(x, y, bed * 0.4, FIRE[4])
    for k in range(8):
        ph = ((f / 4.0) + k / 8.0) % 1.0
        ex = x + (((_hash(k, seed, 7) % 100) - 50) / 50.0) * size * 0.6 + math.sin(ph * 6.28 + k) * 3.0
        ey = y - ph * size * 1.7 - 4
        c.set(int(ex), int(ey), FIRE[4] if ph < 0.6 else FIRE[3])
        if ph < 0.4:
            c.set(int(ex) + 1, int(ey), FIRE[3])


def head(c, O, pitch, jaw, tongue, f, flare_eye, S=1.35):
    D = (math.cos(math.radians(pitch)), math.sin(math.radians(pitch)))
    P = (D[1], -D[0])

    def L(lx, ly):
        return (O[0] + (lx * D[0] + ly * P[0]) * S, O[1] + (lx * D[1] + ly * P[1]) * S)

    def loc(x, y):
        dx, dy = x + 0.5 - O[0], y + 0.5 - O[1]
        return ((dx * D[0] + dy * D[1]) / S, (dx * P[0] + dy * P[1]) / S)

    al = math.radians(jaw)
    H = (12.0, 7.0)
    tip = (H[0] + 52 * math.cos(al), H[1] + 52 * math.sin(al))
    # mouth interior, the burning throat
    inner = [L(3, -3), L(60, -2), L(tip[0] - 2, tip[1] - 5), L(H[0] + 2, H[1] - 3)]
    cells = _mask(inner)
    thr = L(11, 3)
    for (x, y) in cells:
        d = math.hypot(x - thr[0], y - thr[1]) / (62.0 * S)
        d += (((_hash(x, y, f + 5) % 100) - 50) / 50.0) * 0.03
        idx = 5 if d < 0.10 else 4 if d < 0.20 else 3 if d < 0.34 else 2 if d < 0.52 else 1 if d < 0.78 else 0
        c.set(x, y, MOUTH[idx])
    for (x, y) in cells:
        if math.hypot(x - thr[0], y - thr[1]) < (3 + (f % 2)) * S:
            c.set(x, y, FIRE[4])
    # tongue
    base = L(15, 5)
    tl = (36 + tongue) * S
    wav = [0.0, 0.5, -0.4, 0.3][f % 4]
    tp = []
    for k in range(0, 15):
        t = k / 14.0
        a = al * 0.50 + 0.24 * math.sin(t * 5.0 + wav * 3)
        tp.append((base[0] + (D[0] * math.cos(a) + P[0] * math.sin(a)) * tl * t, base[1] + (D[1] * math.cos(a) + P[1] * math.sin(a)) * tl * t))
    for k, (x, y) in enumerate(tp):
        rr = (2.5 - 1.0 * k / 14.0) * S * 0.85
        c.disc(x, y, rr, BLOOD[3] if k % 3 else BLOOD[2])
        c.set(int(x), int(y) - 1, BLOOD[4])
    ex, ey = tp[-1]
    a0 = math.atan2(tp[-1][1] - tp[-3][1], tp[-1][0] - tp[-3][0])
    for sgn in (-1, 1):
        for k in range(1, 9):
            aa = a0 + sgn * (0.30 + 0.05 * k)
            c.disc(ex + math.cos(aa) * k * 1.4, ey + math.sin(aa) * k * 1.4, 1.2 if k < 5 else 0.6, BLOOD[4] if k < 6 else BLOOD[3])
    # lower jaw
    pts = [L(H[0] + (tip[0] - H[0]) * t, H[1] + (tip[1] - H[1]) * t) for t in [i / 30.0 for i in range(31)]]
    tube(c, samples(pts, lambda t: (7.6 - 4.2 * t) * S, 1.0), OBS, 3.2, 61, belly=0.55, bsign=1.0, bell_ss=3.8)
    # lower teeth
    up = (-math.sin(al), math.cos(al))
    for lx in (20, 28, 36, 44):
        q = (H[0] + lx * math.cos(al), H[1] + lx * math.sin(al))
        b = L(q[0] + up[0] * 3.6, q[1] + up[1] * 3.6)
        t_ = L(q[0] + up[0] * -3.6 + 1.5, q[1] + up[1] * -3.6)
        spike(c, b, t_, 1.5 * S, BONE)
    # upper jaw and skull
    upj = [L(-2 + 62 * t, -7 + 1.5 * t) for t in [i / 44.0 for i in range(45)]]
    tube(c, samples(upj, lambda t: (13.5 - 8.4 * t ** 0.85 + 2.2 * math.sin(t * 3.14) * (1 - t)) * S, 1.0), OBS, 3.4, 67, belly=0.0)
    # horns: two swept pairs, banded
    for sgn, (a, b, c2, d, rr, dk) in enumerate(((L(10, -12), L(-6, -22), L(-16, -22), L(-34, -34), 5.0, 0.0), (L(17, -13), L(3, -27), L(-3, -33), L(-9, -44), 3.8, 0.25))):
        hp = bez(a, b, c2, d, 26)
        tube(c, samples(hp, lambda t, rr=rr: (rr * (1 - t) ** 0.9 + 0.7) * S, 1.0), PLATE, 3.6, 90 + sgn, scales=False, dark=dk, rim=False, shot=False)
        for k in range(3, 24, 4):
            c.set(int(hp[k][0]), int(hp[k][1]), PLATE[5])
            c.set(int(hp[k][0]) + 1, int(hp[k][1]), PLATE[4])
    # crest spines along the skull
    for lx in (6, 15, 24, 33):
        spike(c, L(lx, -17 + lx * 0.14), L(lx - 10, -29 + lx * 0.14), 2.6 * S * 0.8, OBS, VIO[4])
    # brow ridge overhanging the eye, and snout plates
    brow = bez(L(6, -12), L(18, -14.5), L(32, -11), L(46, -5.5), 22)
    tube(c, samples(brow, lambda t: (3.8 - 1.6 * t) * S, 1.0), OBS, 3.2, 71, scales=True, rim=True, dark=-0.12)
    # eye: slit under a heavy brow, hot yellow with a glow
    e = L(27, -3.6)
    glow(c, e[0], e[1], 3.0 * S, EYE, (0.40, 0.16, 0.0), 2)
    for yy in range(int(e[1] - 9), int(e[1] + 9)):
        for xx in range(int(e[0] - 11), int(e[0] + 11)):
            lx, ly = loc(xx, yy)
            ex_ = (lx - 27.0) / 6.6
            ey_ = (ly + 3.6 + 0.34 * (lx - 27.0)) / 3.2
            d = math.hypot(ex_, ey_)
            if d > 1.0:
                continue
            col = PLATE[4] if d > 0.80 else (EYE if d > 0.34 else EYEH)
            if abs(lx - 27.8) < 0.8 and abs(ey_) < 0.9:
                col = OBS[0]
            c.set(xx, yy, col)
    # scar over the eye and nostril
    for k in range(7):
        q = L(21 + k * 1.2, -9.5 + k * 1.7)
        c.set(int(q[0]), int(q[1]), CRIM[4] if k % 2 else CRIM[3])
    n_ = L(56, -6)
    c.disc(n_[0], n_[1], 1.2 * S, OBS[0])
    # upper fangs: huge, with venom
    for lx, ln in ((47, 27), (32, 17), (56, 11)):
        b1 = L(lx - 3.4, -3)
        tp_ = L(lx + 3.6, -3 + ln)
        cells2 = _mask([b1, L(lx + 4.4, -3), tp_])
        lit_cells(c, cells2, BONE)
        for (x, y) in cells2:
            if math.hypot(x - tp_[0], y - tp_[1]) < 3.4:
                c.set(x, y, BONE[4])
        dl = 2 + (_hash(f, lx, 4) % 5)
        for k in range(dl):
            c.set(int(tp_[0]), int(tp_[1]) + 1 + k, FIRE[3] if k < dl - 1 else FIRE[2])
    # mouth glow spilling onto teeth and jaw edges
    # cheek frill spines and chin barbs
    spike(c, L(2, 4), L(-18, 16), 3.2, OBS, VIO[4])
    spike(c, L(6, 9), L(-12, 26), 2.8, OBS, CRIM[4])
    spike(c, L(10, 13), L(-4, 32), 2.4, OBS, CRIM[3])
    spike(c, L(26, 11 + 0.5 * jaw * 0.0), L(20, 22), 2.0, BONE)
    return L


def boss_apep(frame, w=W_DEFAULT, h=H_DEFAULT):
    c = Canvas(w, h)
    f = frame % 4
    t = f * math.pi / 2.0 + 0.5
    sw = 4.6 * math.sin(t)
    fl = 3.6 * math.sin(t - 1.2)
    flare = 1.0 + 0.085 * math.cos(t - 0.6)
    jaw = (20, 38, 52, 30)[f]
    tongue = (8, 22, 3, 30)[f]

    # ---- the sun being eaten, behind everything
    sun_disc(c, 66, 56, 40, f)

    # ---- far coil filling the arch, deep in shadow
    back2 = bez((198, 254), (190, 224), (146, 220), (112, 256), 60)
    tube(c, samples(back2, lambda q: 9.5 - 1.5 * q, 1.4), OBS, 4.2, 27, belly=0.5, bsign=1.0, dark=0.42, rim=False)
    # ---- back coil
    back = bez((214, 238), (200, 196), (140, 196), (104, 250), 70)
    tube(c, samples(back, lambda q: 12.5 - 3 * q, 1.4), OBS, 4.8, 21, belly=0.5, bsign=1.0, dark=0.22, rim=False)
    bsm = samples(back, lambda q: 12.5 - 3 * q, 1.4)
    for i in range(6, len(bsm) - 6, 7):
        x, y, r, tx, ty, ar = bsm[i]
        px_, py_ = ty, -tx
        base_ = (x - px_ * r * 0.8, y - py_ * r * 0.8)
        tip_ = (x - px_ * (r + 6) - tx * 3, y - py_ * (r + 6) - ty * 3)
        spike(c, base_, tip_, 2.6, OBS, VIO[3])

    # ---- main spine
    raw = spine_pts()
    wp = [warp(x, y, sw, fl) for (x, y) in raw]
    smp = samples(wp, body_rad, 1.4)
    total = smp[-1][5]
    arcpos = 10.0
    k = 0
    for (x, y, r, tx, ty, ar) in smp:
        if ar >= arcpos:
            tt = ar / total
            arcpos += 13.5 - 3.0 * tt
            k += 1
            if tt < 0.06 or (0.47 < tt < 0.66):
                continue
            L_ = 5.5 + 7.0 * (1 - abs(tt - 0.8) * 1.5) + (_hash(k, 4, 9) % 4)
            px_, py_ = ty, -tx
            base = (x - px_ * r * 0.78, y - py_ * r * 0.78)
            tip = (x - px_ * (r + L_) - tx * L_ * 0.55, y - py_ * (r + L_) - ty * L_ * 0.55)
            spike(c, base, tip, 3.2 + 1.2 * (1 - tt), OBS, VIO[3] if k % 3 else CRIM[4])

    # ---- tail barb: a proper tapered gold-bone stinger past the tip
    t0 = smp[0]
    tb = smp[2]
    dxt, dyt = t0[0] - tb[0], t0[1] - tb[1]
    ln_ = math.hypot(dxt, dyt) or 1.0
    dxt, dyt = dxt / ln_, dyt / ln_
    bar = bez((t0[0], t0[1]), (t0[0] + dxt * 8, t0[1] + dyt * 8), (t0[0] + dxt * 12 - dyt * 5, t0[1] + dyt * 12 + dxt * 5), (t0[0] + dxt * 15 - dyt * 11, t0[1] + dyt * 15 + dxt * 11), 14)
    tube(c, samples(bar, lambda q: 2.6 * (1 - q) ** 0.8 + 0.4, 0.8), PLATE, 3.0, 17, scales=False, rim=False, shot=False)

    # ---- hood behind the neck
    hx = 150 + (warp(150, 112, sw, fl)[0] - 150) * 0.85 + 2.4 * math.sin(t - 0.9)
    hood_top, hood_bot = 24, 152
    cells = hood(c, hx, hood_top, hood_bot, 56, flare, 7, f)
    eye_mark(c, hx + 22 * flare, 78, 13.5, f, 1)
    eye_mark(c, hx - 8 * flare, 70, 8.5, f, 2)
    eye_mark(c, hx + 2 * flare, 105, 4.2, f, 3)

    # ---- the body
    tube(c, smp, OBS, 4.7, 5, belly=0.42, bsign=1.0, bell_ss=6.2, dark=0.0)
    # specular crest along the spine ridge
    for i in range(8, len(smp) - 8, 5):
        x, y, r, tx, ty, ar = smp[i]
        px_, py_ = ty, -tx
        tt = i / float(len(smp))
        if 0.47 < tt < 0.66:
            continue
        hxp, hyp = int(x - px_ * r * 0.66), int(y - py_ * r * 0.66)
        c.set(hxp, hyp, VIO[5])
        c.set(hxp - int(round(tx)), hyp - int(round(ty)), VIO[4])
        if i % 15 == 8:
            c.set(hxp, hyp, EYEH if False else RIM2)

    # ---- sand over the ground loop
    sand_base(c, f)
    sand_debris(c)

    # ---- the head: neck flex first, head lags with its own phase
    O = warp(106, 70, sw, fl)
    O = (O[0] + 5.0 * math.sin(t - 1.6), O[1] + 3.0 * math.cos(t - 1.0))
    head(c, O, 160 + 8 * math.sin(t - 1.4), jaw, tongue, f, 1)

    # ---- wounds leaking sun-fire
    def at(frac):
        i = min(len(smp) - 1, int(frac * len(smp)))
        return smp[i]

    s1 = at(0.585)
    wound(c, s1[0] + 2, s1[1] - 3, f, 31, 22, 0.3)
    s2 = at(0.31)
    wound(c, s2[0] + 4, s2[1] + 2, f, 32, 18, 1.2)
    s3 = at(0.84)
    wound(c, s3[0] - 6, s3[1] + 4, f, 33, 16, 0.9, True)
    wound(c, hx + 30 * flare, 112, f, 34, 20, 0.7, False)
    # big fire bursts out of the wounds
    burst(c, int(hx + 44 * flare), 94, 30, f, 3)
    burst(c, int(s1[0] + 2), int(s1[1] - 12), 26, f, 5)
    burst(c, int(hx + 4 * flare), 27, 22, f, 8)
    burst(c, int(s2[0] + 6), int(s2[1] - 8), 18, f, 11)
    return _finish(c)


def sand_debris(c):
    """Bleached ribs, a half-buried skull, shards and a toppled column drum breaking the dune line."""
    # bleached tusks leaning out of the sand
    for (x0, dirn, k) in ((24, 1, 0), (46, 1, 1), (208, -1, 2), (188, -1, 3)):
        arc = bez((x0, 267), (x0 + dirn * 1, 259), (x0 + dirn * 4, 254 - k), (x0 + dirn * 9, 251 - k), 12)
        for i, (x, y) in enumerate(arc):
            rr = 2.1 - 1.7 * i / 12.0
            c.disc(x, y, rr, BONE[3] if i % 3 else BONE[2])
            c.set(int(x) - 1, int(y), BONE[4])
    # half-buried skull
    sx, sy = 62, 262
    for yy in range(-6, 3):
        for xx in range(-7, 8):
            if (xx / 7.0) ** 2 + (yy / 6.0) ** 2 <= 1.0 and sy + yy < 266:
                v = 3 - int((xx + yy) / 5.0)
                c.set(sx + xx, sy + yy, BONE[max(0, min(4, v))])
    c.set(sx - 3, sy - 2, OBS[0])
    c.set(sx - 2, sy - 2, OBS[0])
    c.set(sx + 2, sy - 2, OBS[0])
    c.set(sx + 3, sy - 2, OBS[0])
    # shards and pebbles
    for k in range(9):
        x = 12 + (_hash(k, 3, 91) % 226)
        y = 262 + (_hash(k, 4, 91) % 5)
        c.set(x, y, SAND[5])
        c.set(x + 1, y, SAND[4])
        c.set(x, y + 1, SAND[1])


def _cleanup(c):
    W, H = c.w, c.h
    for _ in range(2):
        src = list(c.px)
        for y in range(H):
            for x in range(W):
                p = src[y * W + x]
                n = 0
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < H and src[ny * W + nx][3]:
                        n += 1
                if p[3] and n <= 1:
                    c.px[y * W + x] = (0, 0, 0, 0)
                elif not p[3] and n >= 3:
                    nb = [src[(y + dy) * W + x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + dx < W and 0 <= y + dy < H and src[(y + dy) * W + x + dx][3]]
                    c.px[y * W + x] = nb[0]


def _quant(c, n):
    """Fast weighted median cut: palette from unique colours, nearest-colour mapping through a cache."""
    cnt = {}
    for p in c.px:
        if p[3]:
            q = p[:3]
            cnt[q] = cnt.get(q, 0) + 1
    if len(cnt) <= n:
        return
    boxes = [list(cnt.items())]
    while len(boxes) < n:
        best, bs, bch = None, -1.0, 0
        for bi, b in enumerate(boxes):
            if len(b) < 2:
                continue
            rg = [max(q[0][i] for q in b) - min(q[0][i] for q in b) for i in range(3)]
            ch = max(range(3), key=lambda i: rg[i])
            sc = rg[ch] * math.sqrt(sum(q[1] for q in b))
            if sc > bs:
                best, bs, bch = bi, sc, ch
        if best is None:
            break
        b = boxes.pop(best)
        b.sort(key=lambda q: q[0][bch])
        tot = sum(q[1] for q in b)
        acc = 0
        m = 1
        for i, q in enumerate(b):
            acc += q[1]
            if acc >= tot / 2.0:
                m = max(1, min(len(b) - 1, i + 1))
                break
        boxes += [b[:m], b[m:]]
    pal = []
    for b in boxes:
        tw = float(sum(q[1] for q in b))
        pal.append(tuple(int(sum(q[0][i] * q[1] for q in b) / tw + 0.5) for i in range(3)))
    cache = {}
    for i, p in enumerate(c.px):
        if p[3] > 0:
            q = p[:3]
            r = cache.get(q)
            if r is None:
                r = min(pal, key=lambda z: (z[0] - q[0]) ** 2 + (z[1] - q[1]) ** 2 + (z[2] - q[2]) ** 2)
                cache[q] = r
            c.px[i] = r + (255,)


def _finish(c):
    _cleanup(c)
    outline_sel(c, 0.28)
    _quant(c, 112)
    return c
