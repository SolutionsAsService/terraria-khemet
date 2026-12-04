"""boss2_hydra: The Hydra of Lerna, redrawn at Calamity scale.

Every neck, the coiled body and the heads are rendered with one tube shader: a spine (cubic bezier) is stamped with discs, each pixel keeps its nearest
spine sample, and from that sample come the 3D normal (key light upper left, venom rim light lower right), a scale grid that follows the curvature
(arc length along, asin of the lateral offset across), pale ventral plates on the belly side and an 8-tone teal-to-lime ramp.
Deterministic: no random, only hashes.
"""
import math
from .psprite import Canvas, hexc, mix
from .art import _hash, _mask, lit_cells, outline_sel, quantize

W_DEFAULT, H_DEFAULT = 250, 284

SC = [hexc(x) for x in ("#06141b", "#0c2a2d", "#13433a", "#1c5d3d", "#2d7a3b", "#52973a", "#8bb73f", "#c6dc5f")]
PALE = [hexc(x) for x in ("#26332f", "#45523f", "#6f7857", "#9ea272", "#c7c391", "#e9e0b4")]
MOUTH = [hexc(x) for x in ("#14080f", "#2e0e1c", "#5a1626", "#8e2430", "#c0402e")]
BONE = [hexc(x) for x in ("#3c3b2c", "#80805a", "#c4c092", "#efe8bc", "#fffbe0")]
BLOOD = [hexc(x) for x in ("#240407", "#520a12", "#86121a", "#bc2228", "#e8523a")]
FIRE = [hexc(x) for x in ("#4a0e04", "#a82c08", "#ee6410", "#ffb028", "#fff09a")]
MUCK = [hexc(x) for x in ("#030d0e", "#071c1b", "#0c3430", "#175239", "#2f7d42", "#6dbb4c")]
VENOM = [hexc(x) for x in ("#3c7a0e", "#7acc1c", "#bff03c", "#eeff8c")]
FLESH = [hexc(x) for x in ("#3a1a22", "#6a3038", "#9a5048", "#c27a62", "#e4a888")]
EYE = hexc("#ffe432")
EYEH = hexc("#fffbb0")
RIM = hexc("#b4f43c")
LIGHT = (-0.52, -0.66, 0.54)
LIGHT2 = (0.60, 0.55, 0.36)


def _norm3(v):
    n = math.sqrt(sum(a * a for a in v)) or 1.0
    return tuple(a / n for a in v)


LIGHT = _norm3(LIGHT)
LIGHT2 = _norm3(LIGHT2)


def bez(p0, p1, p2, p3, n):
    out = []
    for i in range(n + 1):
        t = i / float(n)
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def tube(c, pts, rad, ramp=SC, ss=4.6, seed=1, belly=0.0, bsign=1.0, pale=PALE, cut_end=False, rim=True, dark=0.0, scales=True, bell_ss=None):
    """Shade a tube along `pts` with radius rad(t). Returns the sample list [(x, y, r, tx, ty, arc)]."""
    n = len(pts)
    smp = []
    arc = 0.0
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        if i:
            arc += math.hypot(x - pts[i - 1][0], y - pts[i - 1][1])
        smp.append((x, y, rad(i / float(n - 1)), tx / ln, ty / ln, arc))
    best = {}
    for i, (cx, cy, r, tx, ty, ar) in enumerate(smp):
        px_, py_ = ty, -tx
        for yy in range(int(cy - r - 1), int(cy + r + 2)):
            for xx in range(int(cx - r - 1), int(cx + r + 2)):
                dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
                q = math.hypot(dx, dy) / r
                if q > 1.0:
                    continue
                if cut_end and i == n - 1 and dx * tx + dy * ty > 0:
                    continue
                o = best.get((xx, yy))
                if o is None or q < o[0]:
                    best[(xx, yy)] = (q, i, (dx * px_ + dy * py_) / r)
    nr = len(ramp) - 1
    for (xx, yy), (q, i, u) in best.items():
        cx, cy, r, tx, ty, ar = smp[i]
        px_, py_ = ty, -tx
        u = max(-0.999, min(0.999, u))
        nz = math.sqrt(1 - u * u)
        nxv, nyv = px_ * u, py_ * u
        d1 = max(0.0, nxv * LIGHT[0] + nyv * LIGHT[1] + nz * LIGHT[2])
        d2 = nxv * LIGHT2[0] + nyv * LIGHT2[1] + nz * LIGHT2[2]
        v = 0.10 + 0.86 * d1
        isb = belly and (u * bsign > belly)
        lat = math.asin(u)
        if isb:
            row = ar / ((bell_ss or ss * 1.25))
            fb = row - math.floor(row)
            ri = int(math.floor(row))
            fa = 0.5
            if fb > 0.80:
                v -= 0.30
            elif fb < 0.2:
                v += 0.07
            v += ((_hash(ri, 3, seed) % 100) - 50) / 900.0
            if abs(u * bsign - belly) < 0.09:
                v -= 0.22
            idx = max(0, min(len(pale) - 1, int(v * (len(pale) - 0.2))))
            col = pale[idx]
            nr2 = len(pale) - 1
        else:
            if scales:
                row = ar / ss
                ri = int(math.floor(row))
                fb = row - ri
                colv = lat * r / ss + 0.5 * (ri % 2)
                ci = int(math.floor(colv))
                fa = colv - ci
                jit = ((_hash(ci, ri, seed) % 100) - 50) / 700.0
                v += jit
                edge = 0.66 + 0.55 * (0.25 - (fa - 0.5) ** 2)
                if fb > edge:
                    v -= 0.30
                elif fb > edge - 0.14:
                    v -= 0.10
                elif fb < 0.22 and 0.2 < fa < 0.7:
                    v += 0.12
                if fa < 0.10 or fa > 0.94:
                    v -= 0.07
                if fb < 0.18 and 0.38 < fa < 0.56 and d1 > 0.55 and _hash(ci, ri, seed + 7) % 100 < 22:
                    v += 0.45
            v -= dark
            idx = max(0, min(nr, int(v * (nr + 0.6))))
            col = ramp[idx]
        if q > 0.86 and d1 < 0.2:
            col = ramp[max(0, ramp.index(col) - 1)] if col in ramp else col
        if rim and d2 > 0.80:
            col = mix(col, RIM, 0.42 if d2 > 0.9 else 0.24)
        c.set(xx, yy, col)
    return smp


def spike(c, base, tip, wd, ramp=SC):
    bx, by = base
    tx, ty = tip
    ln = math.hypot(tx - bx, ty - by) or 1.0
    nx, ny = -(ty - by) / ln, (tx - bx) / ln
    pts = [(bx + nx * wd, by + ny * wd), (tx, ty), (bx - nx * wd, by - ny * wd)]
    cells = _mask(pts)
    if not cells:
        return
    lit_cells(c, cells, ramp)


def disc(c, cx, cy, r, col):
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                c.set(x, y, col)


def glow(c, cx, cy, col, r1=3.6, r2=2.4, a1=0.16, a2=0.30):
    for y in range(int(cy - r1 - 1), int(cy + r1 + 2)):
        for x in range(int(cx - r1 - 1), int(cx + r1 + 2)):
            p = c.get(x, y)
            if p[3] == 0:
                continue
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d <= r2:
                c.set(x, y, mix(p, col, a2))
            elif d <= r1:
                c.set(x, y, mix(p, col, a1))


def drip(c, x, y, ln, col=VENOM):
    """A venom drop: a thread and a bright bead."""
    for k in range(ln):
        c.set(x, y + k, col[1] if k % 3 else col[0])
    c.set(x, y + ln, col[2])
    c.set(x, y + ln + 1, col[1])
    c.set(x - 1, y + ln, col[1])
    c.set(x, y + ln + 2, col[0])
    c.set(x, y + ln, col[3])


def fall(frame, off, span=34):
    return (frame * 9 + off) % span


# ------------------------------------------------------------------------------------------------ heads
def head(c, H, ang, S, op, frame, seed, big=False):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    d = (ca, sa)
    pb = (sa, -ca)
    if pb[1] > 0:
        pb = (-pb[0], -pb[1])
    belly = (-pb[0], -pb[1])

    def at(t, side=0.0):
        return (H[0] + d[0] * t * S + pb[0] * side * S, H[1] + d[1] * t * S + pb[1] * side * S)

    # frill: swept-back spines fanning from behind the skull
    for k, (aa, ln) in enumerate(((-0.5, 0.95), (-0.15, 1.15), (0.3, 1.0), (0.7, 0.8))):
        da = math.radians(180 + (-1 if True else 1) * aa * 60)
        # rotate the backward direction toward the back side
        bx = -d[0] * math.cos(aa) + pb[0] * math.sin(aa) * 1.2
        by = -d[1] * math.cos(aa) + pb[1] * math.sin(aa) * 1.2
        l = math.hypot(bx, by) or 1.0
        bx, by = bx / l, by / l
        b0 = at(-0.05, 0.12 + 0.07 * k)
        spike(c, b0, (b0[0] + bx * S * ln, b0[1] + by * S * ln), max(1.6, S * 0.11), SC[1:7] if k % 2 else SC[2:8])
    # crest horns above the brow
    spike(c, at(0.15, 0.36), (at(-0.1, 0.78)[0], at(-0.1, 0.78)[1]), S * 0.10, SC[2:8])
    spike(c, at(0.5, 0.30), (at(0.38, 0.62)[0], at(0.38, 0.62)[1]), S * 0.07, SC[2:8])
    # mouth interior
    lo_ang = math.radians(op)
    ld = (d[0] * math.cos(lo_ang) + belly[0] * math.sin(lo_ang), d[1] * math.cos(lo_ang) + belly[1] * math.sin(lo_ang))
    jl = 0.95 * S
    hinge = at(0.05, -0.18)
    lo_tip = (hinge[0] + ld[0] * jl, hinge[1] + ld[1] * jl)
    up_tip = at(1.0, -0.10)
    up_back = at(0.05, -0.30)
    cells = _mask([up_back, up_tip, lo_tip, hinge])
    for (x, y) in cells:
        dd = math.hypot(x - hinge[0], y - hinge[1]) / (jl + 1e-6)
        if dd < 0.20:
            col = VENOM[2] if dd < 0.1 else VENOM[1]
        elif dd < 0.34:
            col = VENOM[0]
        else:
            col = MOUTH[max(0, min(4, int((1 - dd) * 3.6)))]
        c.set(x, y, col)
    # forked tongue
    if op > 18:
        tb = at(0.35, -0.30)
        tt = (tb[0] + (d[0] + ld[0]) * 0.5 * S * 0.55, tb[1] + (d[1] + ld[1]) * 0.5 * S * 0.55 + 1)
        c.line(int(tb[0]), int(tb[1]), int(tt[0]), int(tt[1]), BLOOD[3])
    # lower jaw
    lp = bez(hinge, (hinge[0] + ld[0] * jl * 0.4, hinge[1] + ld[1] * jl * 0.4), (hinge[0] + ld[0] * jl * 0.7, hinge[1] + ld[1] * jl * 0.7), lo_tip, 28)
    smp = tube(c, lp, lambda t: S * (0.23 - 0.10 * t), SC, 3.2, seed + 3, belly=0.0, rim=True, dark=0.06)
    # lower fangs
    for t in (0.55, 0.85):
        i = int(t * (len(lp) - 1))
        px, py = lp[i]
        up = (-belly[0], -belly[1])
        spike(c, (px + up[0] * S * 0.05, py + up[1] * S * 0.05), (px + up[0] * S * 0.26 + ld[0] * 1, py + up[1] * S * 0.26 + ld[1] * 1), 1.2, BONE)
    # skull and snout
    sp = bez(at(-0.38), at(0.05, 0.0), at(0.55, 0.0), at(1.02, -0.02), 34)
    tube(c, sp, lambda t: S * (0.50 - 0.24 * t ** 0.8), SC, 3.6 if big else 3.2, seed + 5, belly=0.62, bsign=1.0 if True else -1.0, pale=PALE)
    # upper fangs, the front pair long
    up_dir = belly
    for t, ln in ((0.52, 0.18), (0.78, 0.22), (0.98, 0.30)):
        i = int(t * (len(sp) - 1))
        px, py = sp[i]
        rr = S * (0.50 - 0.24 * t ** 0.8)
        bx, by = px + up_dir[0] * rr * 0.80, py + up_dir[1] * rr * 0.80
        spike(c, (bx, by), (bx + up_dir[0] * S * ln + d[0] * 1.5, by + up_dir[1] * S * ln + d[1] * 1.5), max(1.3, S * 0.055), BONE)
        if t > 0.7 and op > 8:
            tipx, tipy = bx + up_dir[0] * S * ln + d[0] * 1.5, by + up_dir[1] * S * ln + d[1] * 1.5
            drip(c, int(tipx), int(tipy) + 1, 3 + fall(frame, int(seed * 5 + t * 30), 16) // 2)
    # nostril, brow and the eye
    n = at(0.93, 0.08)
    c.set(int(n[0]), int(n[1]), SC[0])
    br = at(0.30, 0.20)
    ey = at(0.22, 0.08)
    ex, ey_ = int(ey[0]), int(ey[1])
    hs = 2 if big else 1
    for k in range(-hs - 1, hs + 2):
        for m in range(-hs, hs + 1):
            c.set(ex + k, ey_ + m, SC[0])
    for k in range(-hs, hs + 1):
        c.set(ex + k, ey_, EYE)
    c.set(ex, ey_, EYEH)
    if big:
        c.set(ex + 1, ey_ - 1, SC[0])
        c.set(ex - 1, ey_ + 1, EYE)
    # brow ridge: a dark scale line
    c.line(int(br[0] - d[0] * S * 0.1), int(br[1] - d[1] * S * 0.1), int(br[0] + d[0] * S * 0.22), int(br[1] + d[1] * S * 0.22), SC[1])
    glow(c, ex, ey_, hexc("#d8f040"), 4.6 if big else 3.6, 2.6 if big else 2.2, 0.14, 0.30)
    # throat glow bleeding onto the jaw skin
    glow(c, hinge[0], hinge[1], hexc("#a8f038"), 6.0 if big else 4.5, 3.0, 0.14, 0.30)


# ------------------------------------------------------------------------------------------------ necks
def neck_pts(base, p1, head_pos, ang, k, sway, frame, ph, amp):
    t = frame * math.pi / 2.0
    s = math.sin(t + ph)
    cs = math.cos(t + ph)
    a = math.radians(ang)
    p3 = (head_pos[0] + amp * s, head_pos[1] + amp * 0.35 * cs)
    p2 = (p3[0] - math.cos(a) * k, p3[1] - math.sin(a) * k)
    p1 = (p1[0] + amp * 0.35 * s, p1[1])
    p2 = (p2[0] + amp * 0.7 * s, p2[1])
    return bez(base, p1, p2, p3, 190), p3


def neck_spines(c, pts, rad, seed, every=17, bsign=1.0, start=0.18):
    n = len(pts)
    for i in range(int(n * start), n - 8, every):
        x, y = pts[i]
        a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        tx, ty = tx / ln, ty / ln
        nx, ny = ty * bsign, -tx * bsign   # back side (opposite the belly)
        r = rad(i / float(n - 1))
        # spines on the back, swept toward the tail
        L = 4 + r * 0.42
        spike(c, (x - nx * r * 0.55, y - ny * r * 0.55), (x - nx * (r + L) - tx * L * 0.9, y - ny * (r + L) - ty * L * 0.9), max(1.6, r * 0.2), SC[1:7])


def draw_tail_spikes(c, smp, side, every=15, L=6):
    pass


# ------------------------------------------------------------------------------------------------ pieces
def stump_cut(c, smp, ramp_in, ramp_edge=FLESH):
    x, y, r, tx, ty, _ = smp[-1]
    px, py = ty, -tx
    # an oval cut face
    for yy in range(int(y - r - 2), int(y + r + 3)):
        for xx in range(int(x - r - 2), int(x + r + 3)):
            dx, dy = xx + 0.5 - x, yy + 0.5 - y
            a = (dx * px + dy * py) / r
            b = (dx * tx + dy * ty) / (r * 0.38)
            q = a * a + b * b
            if q <= 1.0:
                if q > 0.72:
                    col = ramp_edge[2]
                elif q > 0.42:
                    col = ramp_in[2] if (xx + yy) % 5 else ramp_in[1]
                else:
                    col = ramp_in[3] if (xx * 3 + yy) % 7 else ramp_in[4]
                c.set(xx, yy, col)


def bleed(c, smp, frame, seed):
    x, y, r, tx, ty, _ = smp[-1]
    px, py = ty, -tx
    for k, s in enumerate((-0.62, -0.1, 0.5)):
        sx, sy = x + px * r * s, y + py * r * s
        L = 8 + ((_hash(k, seed, 5) % 14) + frame * 3 * (1 + k % 2)) % 14
        for j in range(L):
            col = BLOOD[2] if j % 4 else BLOOD[3]
            c.set(int(sx), int(sy + j + 1), col)
            if j < 3:
                c.set(int(sx) + 1, int(sy + j + 1), BLOOD[1])
        c.set(int(sx), int(sy + L + 1), BLOOD[4])
        c.set(int(sx), int(sy + L + 2), BLOOD[3])
    for k in range(2):
        fy = (frame * 8 + k * 17) % 34
        bx = int(x + px * r * (0.1 if k else -0.35))
        c.set(bx, int(y + 22 + fy), BLOOD[3])
        c.set(bx, int(y + 23 + fy), BLOOD[2])
        c.set(bx, int(y + 24 + fy), BLOOD[1])


def flames(c, x, y, r, frame, seed):
    fl = [(-0.8, 0.7, 14), (-0.35, 1.0, 22), (0.15, 0.9, 18), (0.6, 0.7, 13)]
    for k, (off, wd, hh) in enumerate(fl):
        h = hh + int(4 * math.sin(frame * 1.7 + k * 2.1)) + 2
        cx = x + off * r + int(2 * math.sin(frame * 1.3 + k))
        pts = [(cx - r * 0.32 * wd, y + 2), (cx + r * 0.32 * wd, y + 2), (cx + 1 * math.sin(frame + k), y - h)]
        cells = _mask(pts)
        for (px, py) in cells:
            t = (y + 2 - py) / float(h + 2)
            wdt = abs(px - cx) / (r * 0.32 * wd + 0.1)
            v = 1.0 - t * 0.9 - wdt * 0.5
            col = FIRE[max(0, min(4, int(v * 5.4)))]
            c.set(px, py, col)
    for k in range(5):
        ex = x + int((((_hash(k, seed, 9) % 100) / 50.0) - 1) * r)
        ey = y - 14 - ((frame * 7 + k * 9) % 28)
        c.set(ex, ey, FIRE[3])
        if k % 2:
            c.set(ex, ey + 1, FIRE[2])


def swamp(c, w, h, frame):
    top = 268
    for x in range(w):
        ys = top + 3.0 * math.sin(x * 0.11) + 2.0 * math.sin(x * 0.29 + 1.0) + 1.2 * math.sin(x * 0.07 + frame * 0.9)
        y0 = int(ys)
        for y in range(y0, h):
            dep = (y - y0) / float(max(1, h - y0))
            n = _hash(x // 3, y // 2, 11) % 100
            idx = 3 - int(dep * 3.4) + (1 if n < 12 else 0) - (1 if n > 90 else 0)
            band = int(y - y0)
            if band == 0:
                col = MUCK[5]
            elif band == 1:
                col = MUCK[4]
            else:
                col = MUCK[max(0, min(4, idx))]
            c.set(x, y, col)
        # ripple lines
        for rr in (6, 12):
            if (x // 5 + rr + frame) % 4 == 0 and y0 + rr < h:
                c.set(x, y0 + rr, MUCK[4])
    # bubbles, rising a little with the frame
    for k in range(9):
        bx = 14 + (_hash(k, 4, 21) % (w - 30))
        by = h - 6 - ((_hash(k, 5, 21) % 14) + frame * (2 + k % 3)) % 16
        rr = 2 + k % 3
        if by < top + 6:
            continue
        disc(c, bx, by, rr, MUCK[2])
        for a in range(0, 360, 20):
            c.set(int(bx + rr * math.cos(math.radians(a))), int(by + rr * math.sin(math.radians(a))), MUCK[5])
        c.set(bx - rr // 2 - 1, by - rr // 2 - 1, VENOM[3])
        c.set(bx - rr // 2, by - rr // 2 - 1, VENOM[2])
    # slime drips and a skim of venom
    for x in range(4, w, 11):
        if _hash(x, 2, 31) % 3:
            continue
        c.set(x, top - 1 + int(3 * math.sin(x * 0.11)), VENOM[1])


def body(c, w, h, frame):
    br = 1.0 + 0.045 * math.sin(frame * math.pi / 2.0)
    # back hump
    hump = bez((4, 252), (24, 150), (226, 150), (246, 252), 260)
    rad = lambda t: (23 + 5 * math.sin(t * 9.4) + 3 * math.sin(t * 3.0)) * br
    spts = hump
    # spines along the spine of the back
    for i in range(30, len(hump) - 30, 21):
        x, y = hump[i]
        a, b = hump[i - 1], hump[i + 1]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        nx, ny = ty / ln, -tx / ln
        r = rad(i / 260.0)
        spike(c, (x + nx * (r - 2), y + ny * (r - 2)), (x + nx * (r + 9) - tx / ln * 3, y + ny * (r + 9) - ty / ln * 3), 3.2, SC[1:7])
    tube(c, hump, rad, SC, 5.6, 41, belly=0.0, bsign=-1.0, dark=0.0)
    # scars and warts on the back
    for k in range(14):
        i = 20 + (_hash(k, 1, 51) % 220)
        x, y = hump[i]
        x += (_hash(k, 2, 51) % 17) - 8
        y += (_hash(k, 3, 51) % 11) - 5
        if k % 3 == 0:
            c.line(int(x), int(y), int(x + 5), int(y + 3), PALE[3])
            c.set(int(x + 1), int(y + 1), PALE[4])
        else:
            disc(c, x, y, 1.6, SC[5])
            c.set(int(x) - 1, int(y) - 1, SC[7])
            c.set(int(x) + 1, int(y) + 1, SC[1])
    # front coil, belly plates facing out
    coil = bez((-6, 262), (50, 226), (150, 292), (258, 250), 280)
    tube(c, coil, lambda t: (15 + 3 * math.sin(t * 7.0)) * (br ** 0.5), SC, 5.0, 61, belly=0.18, bsign=-1.0, pale=PALE, bell_ss=6.0)
    # tail tip curling up on the right
    tail = bez((236, 262), (252, 262), (252, 230), (240, 214), 60)
    tube(c, tail, lambda t: 9.5 * (1 - t) + 1.6, SC, 4.0, 77, belly=0.3, bsign=-1.0)


def boss_hydra(frame, w=W_DEFAULT, h=H_DEFAULT):
    c = Canvas(w, h)
    f = frame % 4
    t = f * math.pi / 2.0
    # ---- stump N1 (bleeding, regrowing) and N3 (cauterised) sit behind the live necks
    n1, e1 = neck_pts((92, 188), (110, 168), (86, 108), -95, 38, 0, f, 1.3, 3.0)
    rad1 = lambda q: 14.5 - 3.0 * q
    neck_spines(c, n1, rad1, 3, 19, 1.0)
    s1 = tube(c, n1, rad1, SC, 4.8, 13, belly=0.5, bsign=-1.0, cut_end=True)
    stump_cut(c, s1, BLOOD)
    # regrowing buds: two small pale-green nubs sprouting from the cut
    x1, y1 = s1[-1][0], s1[-1][1]
    for k, (dx, ln, an) in enumerate(((-4, 9, -112), (4, 7, -72))):
        a = math.radians(an + 6 * math.sin(t + k))
        bp = bez((x1 + dx, y1), (x1 + dx + math.cos(a) * 3, y1 + math.sin(a) * 4), (x1 + dx + math.cos(a) * ln * 0.7, y1 + math.sin(a) * ln * 0.7), (x1 + dx + math.cos(a) * ln, y1 + math.sin(a) * ln), 14)
        tube(c, bp, lambda q: 3.4 - 1.6 * q, [SC[3], SC[4], SC[5], SC[6], SC[7]], 9, 5 + k, rim=False)
        c.set(int(bp[-1][0]), int(bp[-1][1]) - 0, hexc("#e4c08a"))
    bleed(c, s1, f, 5)
    n3, e3 = neck_pts((165, 188), (146, 168), (172, 100), -80, 38, 0, f, 2.6, 3.0)
    rad3 = lambda q: 14.5 - 2.5 * q
    neck_spines(c, n3, rad3, 4, 19, -1.0)
    s3 = tube(c, n3, rad3, SC, 4.8, 17, belly=0.5, bsign=1.0, cut_end=True)
    x3, y3 = s3[-1][0], s3[-1][1]
    stump_cut(c, s3, [hexc("#0c0a0a"), hexc("#241612"), hexc("#3e2418"), hexc("#7a3a14"), hexc("#d85a12")])
    flames(c, int(x3), int(y3), 11, f, 3)
    glow(c, x3, y3 - 4, FIRE[3], 20, 11, 0.07, 0.14)
    # ---- the three live heads
    # N0: left, long and lunging up-left
    n0, e0 = neck_pts((56, 192), (14, 152), (46, 62), -135, 42, 0, f, 0.0, 7.0)
    rad0 = lambda q: 14.5 - 5.5 * q
    neck_spines(c, n0, rad0, 6, 15, -1.0)
    tube(c, n0, rad0, SC, 4.6, 23, belly=0.52, bsign=-1.0)
    # N4: right, arcing over and down
    n4, e4 = neck_pts((202, 192), (246, 158), (194, 70), 160, 38, 0, f, 3.4, 6.0)
    rad4 = lambda q: 14.5 - 5.0 * q
    neck_spines(c, n4, rad4, 7, 15, 1.0)
    tube(c, n4, rad4, SC, 4.6, 29, belly=0.52, bsign=1.0)
    # N2: central, the great head
    n2, e2 = neck_pts((128, 184), (84, 154), (128, 44), 20, 50, 0, f, 1.9, 8.0)
    rad2 = lambda q: 19.5 - 7.5 * q
    neck_spines(c, n2, rad2, 8, 15, -1.0)
    tube(c, n2, rad2, SC, 5.2, 37, belly=0.52, bsign=-1.0)
    inner = bez((24, 252), (70, 212), (180, 212), (228, 252), 120)
    tube(c, inner, lambda q: 17 + 3 * math.sin(q * 6), SC, 5.0, 91, dark=0.22, rim=False)
    fill = bez((8, 262), (80, 240), (170, 240), (244, 262), 120)
    tube(c, fill, lambda q: 13, SC, 5.0, 95, dark=0.34, rim=False)
    body(c, w, h, f)
    swamp(c, w, h, f)
    # heads on top of the body so their glow stays in front
    jaw0 = 20 + 14 * math.sin(t + 0.4)
    jaw4 = 18 + 14 * math.sin(t + 3.3)
    jaw2 = 26 + 16 * math.sin(t + 2.0)
    ang0 = -135 + 6 * math.sin(t)
    head(c, e0, ang0 - 4, 26, jaw0, f, 1)
    head(c, e4, 160 + 6 * math.sin(t + 3.4), 26, jaw4, f, 2)
    head(c, e2, 22 + 6 * math.sin(t + 1.9), 38, jaw2, f, 3, big=True)
    # soft venom glow over the mouths is already in head(); finish with the selective outline and a tight palette
    outline_sel(c, 0.26)
    quantize(c, 100)
    return c
