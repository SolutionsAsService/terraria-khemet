"""boss2_hydra: The Hydra of Lerna, second pass.

Necks, coils and heads share one tube shader: a spine (cubic bezier) is resampled and stamped with discs, each pixel keeps its nearest sample and gets
a continuous (arc, lateral) coordinate from it. From that come the 3D normal (key light upper left, acid-green venom rim light lower right), roof-tile
overlapping scales whose free edges are lit when they face the key light, olive-yellow ventral plates and a hue-shifted ramp (purple-blue shadow, teal body, lime light).
Heads add skull plates, brow, horns, scars, wet eyes and long fangs. The swamp is drawn last: submerged tint, a rippled reflection and rising bubbles.
Deterministic: no random, only hashes. All motion loops over the 4 frames.
"""
import math
from .psprite import Canvas, hexc, mix
from .art import _hash, _mask, lit_cells, outline_sel

W_DEFAULT, H_DEFAULT = 250, 284


def _ramp(*xs):
    return [hexc(x) for x in xs]


TEAL = _ramp("#0b0720", "#171238", "#1d2658", "#17406a", "#12596e", "#177a7c", "#25977c", "#41b06a", "#6fc858", "#a2da62", "#d4ec88")
GREEN = _ramp("#0d0822", "#1a1236", "#262a4c", "#24464a", "#26683a", "#37882c", "#55a42a", "#7fbc30", "#a8d048", "#d0e46c", "#f0f6a4")
OLIVE = _ramp("#140a20", "#2a1a2c", "#42302a", "#5c5a2a", "#788432", "#9aac38", "#bcc446", "#d8d460", "#ece88c", "#fff6bc", "#ffffe0")
SC = [TEAL[1], TEAL[3], GREEN[4], GREEN[6], GREEN[8], GREEN[9], OLIVE[8], OLIVE[9]]
PALE = _ramp("#1c1630", "#3a2c3c", "#5e4c44", "#857158", "#a8946c", "#c8b682", "#e0d298", "#f2e8ac", "#fff6c8")
HORN = _ramp("#1c1230", "#3c2a3a", "#6a5446", "#9c8660", "#c8b886", "#e6dca8", "#fff6cc")
PLATE = _ramp("#160e2c", "#2c2640", "#4a4a40", "#6a7040", "#8e9a4a", "#b4c05e", "#e0e68c")
SPINE = _ramp("#140a28", "#2a2048", "#2a4a4a", "#3a7a3a", "#a8c050", "#f0e8a0")
MOUTH = _ramp("#14080f", "#2e0e1c", "#5a1626", "#8e2430", "#c0402e")
BONE = _ramp("#3c2a3a", "#80705a", "#c4bc92", "#efe8bc", "#fffbe0")
BLOOD = _ramp("#240407", "#520a12", "#86121a", "#bc2228", "#e8523a", "#ff9a7a")
FIRE = _ramp("#2a0608", "#a82c08", "#ee6410", "#ffb028", "#fff09a")
MUCK = _ramp("#040d12", "#0a1c24", "#0e3030", "#175239", "#2f7d42", "#6dbb4c", "#b4f43c")
VENOM = _ramp("#3c7a0e", "#7acc1c", "#bff03c", "#eeff8c")
FLESH = _ramp("#3a1a22", "#6a3038", "#9a5048", "#c27a62", "#e4a888")
BUD = _ramp("#2a1020", "#5a2030", "#8a3a3c", "#b85a48", "#dc8a68", "#f4b890")
EYE = _ramp("#5a1408", "#b83a08", "#f08a10", "#ffd428", "#fff6a0")
RIM = hexc("#b4ff2e")
CHAR = hexc("#0a0608")
LIGHT = (-0.52, -0.66, 0.54)
LIGHT2 = (0.60, 0.55, 0.36)


def _norm3(v):
    n = math.sqrt(sum(a * a for a in v)) or 1.0
    return tuple(a / n for a in v)


LIGHT = _norm3(LIGHT)
LIGHT2 = _norm3(LIGHT2)
# body ramp table: 9 hue positions from teal (0) through green (4) to olive-yellow (8), each an 11 tone ramp
TABLE = []
for _wi in range(9):
    _w = _wi / 4.0
    _a, _b, _f = (TEAL, GREEN, _w) if _w <= 1 else (GREEN, OLIVE, _w - 1)
    TABLE.append([mix(_a[i], _b[i], _f) for i in range(11)])


def bez(p0, p1, p2, p3, n):
    out = []
    for i in range(n + 1):
        t = i / float(n)
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def gauss(t, m, s):
    return math.exp(-((t - m) / s) ** 2)


def _resample(pts, step):
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    n = max(2, int(total / step))
    out, j = [], 0
    for k in range(n + 1):
        s = total * k / n
        while j < len(pts) - 2 and cum[j + 1] < s:
            j += 1
        seg = (cum[j + 1] - cum[j]) or 1.0
        f = (s - cum[j]) / seg
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * f, pts[j][1] + (pts[j + 1][1] - pts[j][1]) * f, s))
    return out, total


def tube(c, pts, rad, ramp=None, ss=5.0, seed=1, belly=0.0, bsign=1.0, cut_end=False, rim=True, dark=0.0, bell_ss=None, scorch=0.0, ring=False):
    """Shade a tube along `pts` with radius rad(t). `ramp` None = the hue-shifted body table with roof-tile scales; a list = flat ramp with ring bands.
    Returns the samples [(x, y, r, tx, ty, arc)]."""
    rs, total = _resample(pts, 1.7)
    n = len(rs)
    smp = []
    for i, (x, y, s) in enumerate(rs):
        a, b = rs[max(0, i - 1)], rs[min(n - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        smp.append((x, y, rad(i / float(n - 1)), tx / ln, ty / ln, s))
    best = {}
    get = best.get
    last = n - 1
    for i, (cx, cy, r, tx, ty, ar) in enumerate(smp):
        r2 = r * r
        ir2 = 1.0 / r2
        cut = cut_end and i == last
        for yy in range(int(cy - r - 1), int(cy + r + 2)):
            dy = yy + 0.5 - cy
            rem = r2 - dy * dy
            if rem <= 0:
                continue
            hw = math.sqrt(rem)
            row = yy * 512
            for xx in range(int(cx - hw - 0.5), int(cx + hw + 1.5)):
                dx = xx + 0.5 - cx
                d2 = dx * dx + dy * dy
                if d2 > r2:
                    continue
                if cut and dx * tx + dy * ty > 0:
                    continue
                q2 = d2 * ir2
                o = get(row + xx)
                if o is None or q2 < o[0]:
                    best[row + xx] = (q2, i)
    asin = math.asin
    ssl = ss
    bss = bell_ss or ss * 1.45
    ph = seed * 1.7
    flat = ramp is not None
    nr = (len(ramp) - 1) if flat else 10
    for key, (q2, i) in best.items():
        yy, xx = divmod(key, 512)
        cx, cy, r, tx, ty, ar = smp[i]
        dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
        px_, py_ = ty, -tx
        u = (dx * px_ + dy * py_) / r
        u = -0.999 if u < -0.999 else (0.999 if u > 0.999 else u)
        s = ar + dx * tx + dy * ty
        nz = math.sqrt(1 - u * u)
        nxv, nyv = px_ * u, py_ * u
        d1 = nxv * LIGHT[0] + nyv * LIGHT[1] + nz * LIGHT[2]
        d1 = d1 if d1 > 0 else 0.0
        d2 = nxv * LIGHT2[0] + nyv * LIGHT2[1] + nz * LIGHT2[2]
        q = math.sqrt(q2)
        v = 0.05 + 0.80 * d1
        isb = belly and (u * bsign > belly)
        if isb:
            row = s / bss
            ri = int(math.floor(row))
            fb = row - ri
            if fb > 0.78:
                v -= 0.34
            elif fb < 0.22:
                v += 0.16
            v += ((_hash(ri, 3, seed) % 100) - 50) / 700.0
            if u * bsign - belly < 0.10:
                v -= 0.30
            v += 0.10
            idx = max(0, min(8, int(v * 8.6)))
            col = PALE[idx]
        elif flat:
            row = s / ss
            fb = row - math.floor(row)
            if ring and fb > 0.78:
                v -= 0.26
            elif ring and fb < 0.2:
                v += 0.12
            v -= dark
            col = ramp[max(0, min(nr, int(v * (nr + 0.6))))]
        else:
            row = s / ssl
            ri = int(math.floor(row))
            fb = row - ri
            lat = asin(u) * r
            colv = lat / (ssl * 0.92) + 0.5 * (ri & 1) + 40
            ci = int(colv)
            fa = colv - ci
            hs = (_hash(ci, ri, seed) % 100) / 100.0
            edge = 0.80 + 0.20 * (1.0 - abs(2 * fa - 1) ** 1.6)
            litedge = tx * LIGHT[0] + ty * LIGHT[1]
            spec = False
            if fb > edge:
                v -= 0.28
            elif fb > edge - 0.20:
                v += 0.02 + (0.36 * litedge + 0.18 * d1 + 0.10) * (0.35 + 0.9 * math.sin(3.14159 * fa))
                if hs > 0.92 and d1 > 0.6:
                    spec = True
            else:
                if fb < 0.18:
                    v -= 0.08
                elif 0.42 < fa < 0.6 and 0.25 < fb < 0.62:
                    v += 0.08
                v += 0.05
            if fb <= edge and (fa < 0.12 or fa > 0.9):
                v -= 0.18
            v += (hs - 0.5) * 0.14
            if (_hash(ci // 3, ri // 2, seed + 5) % 100) < 14:
                v -= 0.10
            v -= dark
            wv = 0.5 + 0.34 * math.sin(s * 0.02 + ph) + 0.30 * (u * bsign) + (hs - 0.5) * 0.30 - 0.06 + (0.10 if v > 0.75 else 0.0)
            wi = int(wv * 8.0 + 0.5)
            wi = 0 if wi < 0 else (8 if wi > 8 else wi)
            idx = int(v * 10.6)
            idx = 0 if idx < 0 else (10 if idx > 10 else idx)
            if q > 0.88 and d2 < 0.3:
                idx = idx - 2 if idx > 1 else 0
            col = TABLE[wi][idx]
            if spec:
                col = OLIVE[9]
        if rim and d2 > 0.55 and q > 0.5:
            k = (d2 - 0.5) * 2.0
            k = (0.7 if k > 0.7 else k) * min(1.0, (q - 0.5) * 2.2)
            col = mix(col, RIM, k)
        if scorch:
            f = (s - (total - scorch)) / scorch
            if f > 0.08:
                if f > 0.5 and (_hash(xx // 2, yy // 2, seed + 9) % 100) < 12 * f:
                    col = FIRE[2] if f > 0.8 else FIRE[1]
                else:
                    col = mix(col, CHAR, min(0.88, f * 1.1))
        c.px[yy * c.w + xx] = col if (0 <= xx < c.w and 0 <= yy < c.h) else c.px[0]
    return smp


def spike(c, base, tip, wd, ramp=SC):
    bx, by = base
    tx, ty = tip
    ln = math.hypot(tx - bx, ty - by) or 1.0
    nx, ny = -(ty - by) / ln, (tx - bx) / ln
    cells = _mask([(bx + nx * wd, by + ny * wd), (tx, ty), (bx - nx * wd, by - ny * wd)])
    if cells:
        lit_cells(c, cells, ramp)


def fang(c, base, tip, bend, wd, ramp=BONE):
    mid = ((base[0] + tip[0]) / 2 + bend[0], (base[1] + tip[1]) / 2 + bend[1])
    pts = bez(base, (base[0] * 0.6 + mid[0] * 0.4, base[1] * 0.6 + mid[1] * 0.4), mid, tip, 12)
    tube(c, pts, lambda t: max(0.5, wd * (1 - t) ** 0.8 + 0.3), ramp, 5.0, 3, rim=False)


def disc(c, cx, cy, r, col):
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                c.set(x, y, col)


def wart(c, x, y, r, col=None):
    disc(c, x, y, r, col or SC[3])
    c.set(x - 1, y - 1, SC[7])
    c.set(x + 1, y + 1, TEAL[2])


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
    for k in range(ln):
        c.set(x, y + k, col[1] if k % 3 else col[0])
    c.set(x, y + ln, col[3])
    c.set(x, y + ln + 1, col[1])
    c.set(x - 1, y + ln, col[2])
    c.set(x, y + ln + 2, col[0])


# ------------------------------------------------------------------------------------------------ heads
def head(c, H, ang, S, op, frame, seed, big=False):
    t4 = frame * math.pi / 2.0
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    d = (ca, sa)
    pb = (sa, -ca)
    if pb[1] > 0:
        pb = (-pb[0], -pb[1])
    belly = (-pb[0], -pb[1])

    def at(t, side=0.0):
        return (H[0] + d[0] * t * S + pb[0] * side * S, H[1] + d[1] * t * S + pb[1] * side * S)

    # barbels hanging from the chin, swaying
    for k, (t0, sw) in enumerate(((0.45, 1.0), (0.2, -1.2))):
        b0 = at(t0, -0.3)
        wob = 4 * math.sin(t4 + seed + k * 2)
        bp = bez(b0, (b0[0] + belly[0] * S * 0.3 - d[0] * 2, b0[1] + belly[1] * S * 0.3 + 2), (b0[0] + belly[0] * S * 0.55 + wob * sw, b0[1] + belly[1] * S * 0.45 + 6), (b0[0] + belly[0] * S * 0.7 + wob * 1.6 * sw - d[0] * 3, b0[1] + belly[1] * S * 0.7 + 12), 16)
        tube(c, bp, lambda q: 1.9 - 1.4 * q, GREENR, 4.0, 5 + k, rim=False)
    # horns: a long swept ram horn, a broken stub on the cheek
    h0, h1, h2, h3 = at(0.05, 0.40), at(-0.40, 1.05), at(-1.0, 0.95), at(-1.35, 0.35)
    horn = bez(h0, h1, h2, h3, 40)
    tube(c, horn, lambda q: S * (0.15 * (1 - q) + 0.012), HORN, 4.0, seed + 1, rim=True, ring=True)
    h0, h1, h2, h3 = at(-0.05, -0.30), at(-0.4, -0.5), at(-0.8, -0.35), at(-1.05, -0.62)
    tube(c, bez(h0, h1, h2, h3, 26), lambda q: S * (0.10 * (1 - q) + 0.012), HORN, 3.4, seed + 2, rim=True, ring=True)
    # frill: swept-back spines between horn and neck
    for k, (aa, ln) in enumerate(((0.05, 0.85), (0.35, 0.95), (0.62, 0.8))):
        bx = -d[0] * math.cos(aa) + pb[0] * math.sin(aa) * 1.3
        by = -d[1] * math.cos(aa) + pb[1] * math.sin(aa) * 1.3
        l = math.hypot(bx, by) or 1.0
        b0 = at(-0.02 - 0.1 * k, 0.16 + 0.10 * k)
        spike(c, b0, (b0[0] + bx / l * S * ln, b0[1] + by / l * S * ln), max(1.8, S * 0.085), SPINE)
    # mouth interior
    lo = math.radians(op)
    ld = (d[0] * math.cos(lo) + belly[0] * math.sin(lo), d[1] * math.cos(lo) + belly[1] * math.sin(lo))
    jl = 1.02 * S
    hinge = at(0.02, -0.20)
    lo_tip = (hinge[0] + ld[0] * jl, hinge[1] + ld[1] * jl)
    up_tip = at(1.08, -0.12)
    cells = _mask([at(0.0, -0.34), up_tip, lo_tip, hinge])
    for (x, y) in cells:
        dd = math.hypot(x - hinge[0], y - hinge[1]) / (jl + 1e-6)
        if dd < 0.22:
            col = VENOM[2] if dd < 0.11 else VENOM[1]
        elif dd < 0.36:
            col = VENOM[0]
        else:
            col = MOUTH[max(0, min(4, int((1 - dd) * 3.8)))]
        c.set(x, y, col)
    # forked tongue, flicking
    if op > 14:
        tb = at(0.30, -0.34)
        mid = (tb[0] + (d[0] + ld[0]) * 0.5 * S * 0.5, tb[1] + (d[1] + ld[1]) * 0.5 * S * 0.5)
        tt = (mid[0] + (d[0] + ld[0]) * 0.5 * S * 0.35, mid[1] + (d[1] + ld[1]) * 0.5 * S * 0.35)
        tp = bez(tb, tb, mid, tt, 12)
        tube(c, tp, lambda q: 2.4 - 1.5 * q, BLOODR, 3.0, 8, rim=False)
        for sgn in (-1, 1):
            f1 = (tt[0] + (ld[0] * 0.5 + belly[0] * sgn * 0.5) * S * 0.18, tt[1] + (ld[1] * 0.5 + belly[1] * sgn * 0.5) * S * 0.18)
            c.line(int(tt[0]), int(tt[1]), int(f1[0]), int(f1[1]), BLOOD[3])
    # lower jaw
    lp = bez(hinge, (hinge[0] + ld[0] * jl * 0.4, hinge[1] + ld[1] * jl * 0.4), (hinge[0] + ld[0] * jl * 0.7, hinge[1] + ld[1] * jl * 0.7), lo_tip, 28)
    tube(c, lp, lambda t: S * (0.27 - 0.13 * t), None, 3.6, seed + 3, belly=0.58, bsign=1.0, rim=True, dark=0.05)
    for t_, ln in ((0.40, 0.14), (0.62, 0.17), (0.80, 0.20), (0.96, 0.34)):
        i = int(t_ * (len(lp) - 1))
        px, py = lp[i]
        up = (-belly[0], -belly[1])
        rr = S * (0.27 - 0.13 * t_)
        fang(c, (px + up[0] * rr * 0.55, py + up[1] * rr * 0.55), (px + up[0] * (rr * 0.5 + S * ln) + d[0] * 1.5, py + up[1] * (rr * 0.5 + S * ln) + d[1] * 1.5), (d[0] * 1.2, d[1] * 1.2), max(1.4, S * 0.045))
    # cheek spikes on the jaw
    for k in range(2):
        b0 = at(-0.25 + 0.2 * k, -0.30)
        spike(c, b0, (b0[0] + belly[0] * S * 0.3 - d[0] * S * 0.5, b0[1] + belly[1] * S * 0.3 - d[1] * S * 0.5), max(1.6, S * 0.07), SPINE)
    # skull and snout with a brow bulge
    sp = bez(at(-0.40), at(0.05, 0.0), at(0.55, 0.02), at(1.10, -0.02), 40)
    rsk = lambda t: S * (0.56 - 0.31 * t ** 0.85 + 0.07 * gauss(t, 0.28, 0.14))
    tube(c, sp, rsk, None, 3.8 if big else 3.4, seed + 5, belly=0.60, bsign=1.0, rim=True)
    # skull plates: brow wedge, crown plate, snout plate
    for quad in (((0.08, 0.28), (0.70, 0.30), (0.62, 0.40), (0.14, 0.48)),
                 ((-0.28, 0.34), (0.10, 0.50), (0.0, 0.58), (-0.32, 0.46)),
                 ((0.62, 0.20), (1.02, 0.14), (0.98, 0.04), (0.64, 0.10))):
        lit_cells(c, _mask([at(a_, b_) for a_, b_ in quad]), PLATE)
    # ridge spikes along the crown
    for k, t_ in enumerate((0.0, 0.2, 0.4)):
        b0 = at(t_ - 0.1, 0.44 - 0.06 * t_)
        spike(c, b0, (b0[0] + pb[0] * S * (0.30 - 0.05 * k) - d[0] * S * 0.12, b0[1] + pb[1] * S * (0.30 - 0.05 * k) - d[1] * S * 0.12), max(1.6, S * 0.06), SPINE)
    # scars: two claw slashes across the snout and a stitched cut near the brow, warts
    for k, (a0, b0, a1, b1) in enumerate(((0.55, 0.12, 0.80, -0.14), (0.60, 0.20, 0.84, -0.06), (0.05, 0.06, 0.20, -0.18))):
        p0, p1 = at(a0, b0), at(a1, b1)
        c.line(int(p0[0]), int(p0[1]), int(p1[0]), int(p1[1]), FLESH[3] if k < 2 else BONE[2])
        c.set(int(p0[0] + 1), int(p0[1]), FLESH[1])
    for k in range(4):
        p = at(0.1 + 0.2 * k + (_hash(k, seed, 3) % 5) / 40.0, 0.06 + (_hash(k, seed, 4) % 20) / 100.0)
        wart(c, int(p[0]), int(p[1]), max(1.0, S * 0.03), SC[2])
    # upper teeth and the great front fangs
    up_dir = belly
    for t_ in (0.30, 0.44, 0.58, 0.72):
        i = int(t_ * (len(sp) - 1))
        px, py = sp[i]
        rr = rsk(t_)
        bx, by = px + up_dir[0] * rr * 0.82, py + up_dir[1] * rr * 0.82
        spike(c, (bx, by), (bx + up_dir[0] * S * 0.12, by + up_dir[1] * S * 0.12), max(1.0, S * 0.03), BONE)
    for t_, ln in ((0.60, 0.30), (0.90, 0.46)):
        i = int(t_ * (len(sp) - 1))
        px, py = sp[i]
        rr = rsk(t_)
        bx, by = px + up_dir[0] * rr * 0.70, py + up_dir[1] * rr * 0.70
        tip = (bx + up_dir[0] * S * ln + d[0] * 2.5, by + up_dir[1] * S * ln + d[1] * 2.5)
        fang(c, (bx, by), tip, (d[0] * 2.5, d[1] * 2.5), max(2.0, S * 0.075))
        if t_ > 0.8 and op > 8:
            drip(c, int(tip[0]), int(tip[1]) + 1, 3 + ((frame * 4 + seed * 3) % 16) // 3)
    # nostril with a faint venom steam
    n = at(1.0, 0.06)
    for (ox, oy) in ((0, 0), (1, 0), (0, 1)):
        c.set(int(n[0]) + ox, int(n[1]) + oy, MOUTH[0])
    c.set(int(n[0]), int(n[1]) + 1, VENOM[1])
    # the wet eye: socket, iris gradient, slit pupil, highlights, heavy brow shadow
    e = at(0.36, 0.20)
    rx, ry = S * (0.17 if big else 0.15), S * (0.105 if big else 0.10)
    for yy in range(int(e[1] - rx - 2), int(e[1] + rx + 3)):
        for xx in range(int(e[0] - rx - 2), int(e[0] + rx + 3)):
            dx, dy = xx + 0.5 - e[0], yy + 0.5 - e[1]
            a_ = dx * d[0] + dy * d[1]
            b_ = dx * pb[0] + dy * pb[1]
            q = (a_ / (rx + 1)) ** 2 + (b_ / (ry + 1)) ** 2
            if q > 1.0:
                continue
            q = (a_ / rx) ** 2 + (b_ / ry) ** 2
            if q > 1.0:
                c.set(xx, yy, PLATE[0])
            elif q > 0.78:
                c.set(xx, yy, EYE[0] if b_ > 0 else EYE[1])
            else:
                kk = 0.5 - 0.5 * (b_ / ry)
                col = EYE[max(0, min(4, int(kk * 4.0 + 0.8 + 0.8 * (1 - q))))]
                if abs(a_) < rx * 0.16 and q < 0.74:
                    col = MOUTH[0]
                c.set(xx, yy, col)
    hl = (e[0] - d[0] * rx * 0.45 + pb[0] * ry * 0.35, e[1] - d[1] * rx * 0.45 + pb[1] * ry * 0.35)
    c.set(int(hl[0]), int(hl[1]), EYE[4])
    c.set(int(hl[0]) - 1, int(hl[1]), EYE[4])
    c.set(int(e[0] + d[0] * rx * 0.5 - pb[0] * ry * 0.4), int(e[1] + d[1] * rx * 0.5 - pb[1] * ry * 0.4), VENOM[2])
    # brow shadow line over the eye
    b0, b1 = at(0.16, 0.31), at(0.62, 0.34)
    c.line(int(b0[0]), int(b0[1]), int(b1[0]), int(b1[1]), PLATE[0])
    glow(c, e[0], e[1], hexc("#d8f040"), (7.0 if big else 5.2), (4.0 if big else 3.0), 0.12, 0.22)
    glow(c, hinge[0], hinge[1], hexc("#a8f038"), 8.0 if big else 6.0, 3.5, 0.14, 0.28)
    # saliva strings from the lower jaw
    if op > 12:
        for t_ in (0.35, 0.65):
            i = int(t_ * (len(lp) - 1))
            px, py = lp[i]
            tx_, ty_ = at(0.2 + t_ * 0.8, -0.2)
            c.line(int(tx_), int(ty_), int(px), int(py), VENOM[3])


GREENR = [GREEN[1], GREEN[3], GREEN[5], GREEN[7], GREEN[9]]
BLOODR = [BLOOD[0], BLOOD[1], BLOOD[2], BLOOD[3], BLOOD[4]]


# ------------------------------------------------------------------------------------------------ necks
def neck_pts(base, p1, head_pos, ang, k, frame, ph, amp):
    t = frame * math.pi / 2.0
    s = math.sin(t + ph)
    cs = math.cos(t + ph)
    a = math.radians(ang)
    p3 = (head_pos[0] + amp * s, head_pos[1] + amp * 0.35 * cs)
    p2 = (p3[0] - math.cos(a) * k, p3[1] - math.sin(a) * k)
    p1 = (p1[0] + amp * 0.35 * s, p1[1])
    p2 = (p2[0] + amp * 0.7 * s, p2[1])
    return bez(base, p1, p2, p3, 190), p3


def neck_spines(c, pts, rad, seed, every=17, bsign=1.0, start=0.18, size=1.0):
    n = len(pts)
    k = 0
    for i in range(int(n * start), n - 8, every):
        x, y = pts[i]
        a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        tx, ty = tx / ln, ty / ln
        nx, ny = ty * bsign, -tx * bsign
        r = rad(i / float(n - 1))
        L = (5 + r * 0.55) * size * (1.0 + 0.25 * ((_hash(k, seed, 2) % 3) - 1))
        k += 1
        spike(c, (x - nx * r * 0.6, y - ny * r * 0.6), (x - nx * (r + L) - tx * L * 1.0, y - ny * (r + L) - ty * L * 1.0), max(1.8, r * 0.22), SPINE)


# ------------------------------------------------------------------------------------------------ stumps
def stump_cut(c, smp, ramp_in, ring=None):
    x, y, r, tx, ty, _ = smp[-1]
    px, py = ty, -tx
    for yy in range(int(y - r - 2), int(y + r + 3)):
        for xx in range(int(x - r - 2), int(x + r + 3)):
            dx, dy = xx + 0.5 - x, yy + 0.5 - y
            a = (dx * px + dy * py) / r
            b = (dx * tx + dy * ty) / (r * 0.42)
            q = a * a + b * b
            if q <= 1.0:
                if q > 0.76:
                    col = ramp_in[1]
                elif q > 0.56:
                    col = ramp_in[2] if (xx + yy) % 4 else ramp_in[3]
                elif q > 0.20:
                    col = ring[2] if ring and (xx * 3 + yy) % 5 else (ring[3] if ring else ramp_in[3])
                    if ring and q < 0.34:
                        col = ring[1]
                else:
                    col = ramp_in[0]
                c.set(xx, yy, col)
    if ring is None:
        return
    # glistening wet highlight on the cut rim
    c.set(int(x - px * r * 0.55 - tx * 2), int(y - py * r * 0.55 - ty * 2), BLOOD[5])
    c.set(int(x - px * r * 0.45 - tx * 2), int(y - py * r * 0.45 - ty * 2), BLOOD[4])


def bleed(c, smp, frame, seed):
    t4 = frame * math.pi / 2.0
    n = len(smp)
    x, y, r, tx, ty, _ = smp[-1]
    for k, o in enumerate((-0.78, -0.44, -0.08, 0.30, 0.62)):
        L = 12 + (_hash(k, seed, 5) % 14) + int(3 * math.sin(t4 + k * 1.3))
        for j in range(min(L, n - 2)):
            sx, sy, sr, stx, sty, _ = smp[n - 1 - j]
            qx, qy = sx + sty * sr * o, sy - stx * sr * o
            col = BLOOD[3] if j % 5 == 0 else (BLOOD[2] if j < L - 4 else BLOOD[3])
            c.set(int(qx), int(qy), col)
            c.set(int(qx) + 1, int(qy), BLOOD[2] if j % 3 else BLOOD[1])
        sx, sy, sr, stx, sty, _ = smp[max(0, n - L)]
        c.set(int(sx + sty * sr * o), int(sy - stx * sr * o), BLOOD[5])
    # drops falling toward the swamp
    for k in range(3):
        fy = (frame * 40 + k * 53) % 160
        bx = int(x + (k - 1) * r * 0.5 + (k % 2) * 3)
        by = int(y + 12 + fy)
        c.set(bx, by, BLOOD[4])
        c.set(bx, by - 1, BLOOD[3])
        c.set(bx, by - 2, BLOOD[2])
        c.set(bx, by - 3, BLOOD[1])


def flames(c, x, y, r, frame, seed):
    t4 = frame * math.pi / 2.0
    fl = [(-0.9, 0.7, 16), (-0.5, 0.9, 24), (-0.1, 1.0, 30), (0.3, 0.9, 22), (0.7, 0.7, 15)]
    for k, (off, wd, hh) in enumerate(fl):
        h = hh + int(5 * math.sin(t4 + k * 1.9))
        cx = x + off * r + 2.5 * math.sin(t4 + k)
        hw = r * 0.34 * wd
        top = (cx + 3 * math.sin(t4 * 1.0 + k * 1.1), y - h)
        cells = _mask([(cx - hw, y + 2), (cx - hw * 0.9, y - h * 0.4), top, (cx + hw * 0.9, y - h * 0.4), (cx + hw, y + 2)])
        for (px, py) in cells:
            tt = (y + 2 - py) / float(h + 2)
            wdt = abs(px - cx) / (hw + 0.1)
            v = 1.0 - tt * 0.85 - wdt * 0.55
            c.set(px, py, FIRE[max(0, min(4, int(v * 5.6)))])
    for k in range(5):
        ex = x + int((((_hash(k, seed, 9) % 100) / 50.0) - 1) * r * 1.1)
        ey = y - 20 - ((frame * 8 + k * 9) % 32)
        c.set(ex, ey, FIRE[3])
        c.set(ex, ey + 1, FIRE[2])


# ------------------------------------------------------------------------------------------------ swamp
def water(c, w, h, frame):
    t4 = frame * math.pi / 2.0
    src = list(c.px)
    wl0 = 259
    pm = c.px
    for x in range(w):
        wl = int(wl0 + 2.2 * math.sin(x * 0.09 + t4) + 1.5 * math.sin(x * 0.23 + 1 + 2 * t4) + 1.0 * math.sin(x * 0.05 - t4))
        for y in range(wl, h):
            dep = (y - wl) / float(max(1, h - wl))
            p = src[y * w + x]
            n = _hash(x // 3, y // 2, 11) % 100
            idx = 3 - int(dep * 3.6) + (1 if n < 12 else 0) - (1 if n > 90 else 0)
            base = MUCK[max(0, min(4, idx))]
            band = y - wl
            if p[3]:
                col = mix(p, MUCK[2], min(0.85, 0.30 + 0.55 * dep))
                if band < 2:
                    col = mix(col, MUCK[5], 0.55)
            else:
                col = base
                sy = int(wl - 1 - band * 1.25)
                sx = x + int(3 * math.sin(y * 0.55 + t4 + x * 0.04))
                if 0 <= sy < h and 0 <= sx < w:
                    q = src[sy * w + sx]
                    if q[3]:
                        col = mix(base, q, 0.50 - 0.34 * dep)
                if band == 0:
                    col = MUCK[6]
                elif band == 1:
                    col = MUCK[5]
                elif band == 2:
                    col = MUCK[4]
            pm[y * w + x] = col
        for k, rr in enumerate((5, 10, 15)):
            if (x // 5 + k * 3 + frame) % 4 == 0 and wl + rr < h - 1:
                pm[(wl + rr) * w + x] = MUCK[4] if k < 2 else MUCK[3]
    # sheen: acid venom slick patches on the surface
    for k in range(6):
        sx0 = 10 + (_hash(k, 3, 41) % (w - 40))
        for j in range(8 + k % 4):
            x = sx0 + j
            if x >= w:
                break
            wl = int(wl0 + 2.2 * math.sin(x * 0.09 + t4) + 1.5 * math.sin(x * 0.23 + 1 + 2 * t4) + 1.0 * math.sin(x * 0.05 - t4))
            c.set(x, wl + 3 + (k % 2) * 4, VENOM[1] if (j + k) % 3 else VENOM[2])
    # bubbles rise and pop (period 24 px per 4 frames)
    for k in range(9):
        bx = 12 + (_hash(k, 4, 21) % (w - 24))
        pos = ((_hash(k, 5, 21) % 24) + frame * 6) % 24
        rr = 2 + k % 3
        by = h - 3 - pos * 0.82
        wl = int(wl0 + 2.2 * math.sin(bx * 0.09 + t4) + 1.5 * math.sin(bx * 0.23 + 1 + 2 * t4) + 1.0 * math.sin(bx * 0.05 - t4))
        if by < wl + 2:
            for sgn in (-1, 1):
                c.set(bx + sgn * (rr + 1), wl, MUCK[6])
                c.set(bx + sgn * (rr + 2), wl, MUCK[5])
            continue
        disc(c, bx, by, rr, MUCK[2])
        for a in range(0, 360, 24):
            c.set(int(bx + rr * math.cos(math.radians(a))), int(by + rr * math.sin(math.radians(a))), MUCK[5] if a < 180 else VENOM[1])
        c.set(bx - rr // 2 - 1, by - rr // 2 - 1, VENOM[3])
        c.set(bx - rr // 2, by - rr // 2 - 1, VENOM[2])
        c.set(bx + 1, by + rr // 2, MUCK[4])


def ribs(c, x0, y0):
    """A half sunk rib cage and skull-less spine: bone breaking the surface."""
    for k in range(3):
        a0 = (x0 + k * 11, y0 + 14)
        rp = bez(a0, (a0[0] - 4, a0[1] - 16), (a0[0] + 6, a0[1] - 24 - k * 2), (a0[0] + 15, a0[1] - 18 - k * 2), 24)
        tube(c, rp, lambda q: 2.6 - 1.4 * q, HORN, 3.0, 61 + k, rim=False)


# ------------------------------------------------------------------------------------------------ body
def body(c, w, h, frame):
    t4 = frame * math.pi / 2.0
    br = 1.0 + 0.045 * math.sin(t4)
    hump = bez((-10, 258), (8, 146), (178, 138), (252, 246), 260)
    rad = lambda t: (21 + 3.0 * math.sin(t * 11) + 8 * gauss(t, 0.27, 0.07) + 6 * gauss(t, 0.66, 0.06) + 3 * math.sin(t * 3.0)) * br
    for i in range(24, len(hump) - 24, 17):
        x, y = hump[i]
        a, b = hump[i - 1], hump[i + 1]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        nx, ny = ty / ln, -tx / ln
        r = rad(i / 260.0)
        L = 9 + 5 * (_hash(i, 1, 55) % 3) / 2.0
        spike(c, (x + nx * (r - 3), y + ny * (r - 3)), (x + nx * (r + L) - tx / ln * 5, y + ny * (r + L) - ty / ln * 5), 3.4, SPINE)
    tube(c, hump, rad, None, 5.6, 41, belly=0.0, bsign=-1.0)
    for k in range(18):
        i = 14 + (_hash(k, 1, 51) % 232)
        x, y = hump[i]
        x += (_hash(k, 2, 51) % 17) - 8
        y += (_hash(k, 3, 51) % 11) - 5
        if k % 3 == 0:
            c.line(int(x), int(y), int(x + 6), int(y + 3), FLESH[3])
            c.line(int(x + 1), int(y - 1), int(x + 5), int(y + 1), BONE[3])
            c.set(int(x + 3), int(y + 2), FLESH[1])
        else:
            wart(c, x, y, 1.7 + (k % 2) * 0.6)
    inner = bez((12, 244), (56, 196), (176, 238), (240, 240), 150)
    tube(c, inner, lambda q: 15 + 4 * math.sin(q * 6) + 5 * gauss(q, 0.45, 0.1), None, 5.0, 91, dark=0.20, rim=False)
    coil = bez((-10, 262), (44, 214), (150, 300), (262, 238), 280)
    cr = lambda t: (14.5 + 3 * math.sin(t * 7.0) + 5 * gauss(t, 0.35, 0.07) + 4 * gauss(t, 0.78, 0.05)) * (br ** 0.5)
    tube(c, coil, cr, None, 5.0, 61, belly=0.16, bsign=-1.0, bell_ss=6.5)
    for k in range(9):
        i = 20 + (_hash(k, 4, 53) % 240)
        x, y = coil[i]
        wart(c, x + (_hash(k, 5, 53) % 7) - 3, y + (_hash(k, 6, 53) % 7) - 7, 1.5)
    tail = bez((236, 262), (254, 260), (256, 228), (238, 206), 60)
    ts = tube(c, tail, lambda t: 10.5 * (1 - t) + 1.6, None, 4.0, 77, belly=0.3, bsign=-1.0)
    ex, ey = ts[-1][0], ts[-1][1]
    spike(c, (ex - 1, ey + 1), (ex - 7, ey - 12), 3.4, SPINE)
    spike(c, (ex, ey + 1), (ex + 8, ey - 8), 3.0, SPINE)


def boss_hydra(frame, w=W_DEFAULT, h=H_DEFAULT):
    c = Canvas(w, h)
    f = frame % 4
    t = f * math.pi / 2.0
    # N3: cauterised
    n3, e3 = neck_pts((165, 188), (146, 168), (168, 120), -80, 34, f, 2.6, 3.0)
    rad3 = lambda q: 16.5 - 2.5 * q
    neck_spines(c, n3, rad3, 4, 17, -1.0)
    s3 = tube(c, n3, rad3, None, 4.8, 17, belly=0.5, bsign=1.0, cut_end=True, scorch=34)
    x3, y3 = s3[-1][0], s3[-1][1]
    stump_cut(c, s3, [hexc("#0a0608"), hexc("#241012"), hexc("#4a1c10"), hexc("#a8380c")], [None, hexc("#1c0c0a"), hexc("#7a2a0c"), hexc("#ee6410")])
    flames(c, int(x3), int(y3), 12, f, 3)
    glow(c, x3, y3 - 4, FIRE[3], 24, 12, 0.07, 0.15)
    # live necks
    n0, e0 = neck_pts((56, 192), (12, 150), (44, 66), -135, 42, f, 0.0, 7.0)
    rad0 = lambda q: 16.5 - 5.0 * q + 3 * gauss(q, 0.9, 0.12)
    neck_spines(c, n0, rad0, 6, 15, -1.0)
    tube(c, n0, rad0, None, 4.6, 23, belly=0.52, bsign=-1.0)
    n4, e4 = neck_pts((202, 192), (248, 156), (196, 72), 160, 38, f, 3.4, 6.0)
    rad4 = lambda q: 16.5 - 4.5 * q + 3 * gauss(q, 0.9, 0.12)
    neck_spines(c, n4, rad4, 7, 15, 1.0)
    tube(c, n4, rad4, None, 4.6, 29, belly=0.52, bsign=1.0)
    n2, e2 = neck_pts((128, 184), (84, 154), (126, 52), 20, 50, f, 1.9, 8.0)
    rad2 = lambda q: 22 - 7.0 * q + 4 * gauss(q, 0.92, 0.1)
    neck_spines(c, n2, rad2, 8, 15, -1.0, size=1.2)
    tube(c, n2, rad2, None, 5.2, 37, belly=0.52, bsign=-1.0)
    body(c, w, h, f)
    # N1: bleeding, regrowing stump
    n1, e1 = neck_pts((100, 200), (96, 170), (72, 96), -100, 40, f, 1.3, 2.0)
    rad1 = lambda q: 16.5 - 3.0 * q
    neck_spines(c, n1, rad1, 3, 17, 1.0)
    s1 = tube(c, n1, rad1, None, 4.8, 13, belly=0.5, bsign=-1.0, cut_end=True)
    stump_cut(c, s1, [BLOOD[0], BLOOD[2], BLOOD[3], BLOOD[4]], FLESH)
    x1, y1 = s1[-1][0], s1[-1][1]
    for k, (dx, ln, an, r0) in enumerate(((-6, 15, -118, 4.6), (4, 12, -76, 4.0), (-1, 8, -96, 3.0))):
        a = math.radians(an + 7 * math.sin(t + k * 1.7))
        bp = bez((x1 + dx, y1 + 1), (x1 + dx + math.cos(a) * 4, y1 + math.sin(a) * 5), (x1 + dx + math.cos(a) * ln * 0.7, y1 + math.sin(a) * ln * 0.7), (x1 + dx + math.cos(a) * ln, y1 + math.sin(a) * ln), 14)
        tube(c, bp, lambda q, r0=r0: r0 * (1 - 0.55 * q) + 0.6 * math.sin(q * 3), BUD, 5.0, 5 + k, rim=False)
        bx_, by_ = bp[-3]
        if k < 2:
            c.set(int(bx_), int(by_), EYE[3])
        c.set(int(bp[-1][0]), int(bp[-1][1]), BUD[5])
        c.set(int(bp[-1][0]), int(bp[-1][1]) - 1, BLOOD[5])
    bleed(c, s1, f, 5)
    ribs(c, 206, 250)
    # heads on top of the body so their glow stays in front
    jaw0 = 22 + 16 * math.sin(t + 0.4)
    jaw4 = 20 + 16 * math.sin(t + 3.3)
    jaw2 = 28 + 18 * math.sin(t + 2.0)
    head(c, e0, -135 + 6 * math.sin(t) - 4, 33, jaw0, f, 1)
    head(c, e4, 160 + 6 * math.sin(t + 3.4), 33, jaw4, f, 2)
    head(c, e2, 22 + 6 * math.sin(t + 1.9), 46, jaw2, f, 3, big=True)
    outline_sel(c, 0.26)
    water(c, w, h, f)
    quant(c, 108)
    return c


def quant(c, n):
    """Median cut weighted by pixel count, with a nearest-colour cache so it stays fast."""
    cnt = {}
    for p in c.px:
        if p[3]:
            k = p[:3]
            cnt[k] = cnt.get(k, 0) + 1
    if len(cnt) <= n:
        for i, p in enumerate(c.px):
            if p[3]:
                c.px[i] = p[:3] + (255,)
        return
    boxes = [list(cnt.items())]
    while len(boxes) < n:
        boxes.sort(key=lambda b: -(len(b) > 1) * sum(v for _, v in b) * (max(max(k[i] for k, _ in b) - min(k[i] for k, _ in b) for i in range(3)) + 1))
        b = boxes.pop(0)
        if len(b) < 2:
            boxes.append(b)
            break
        ch = max(range(3), key=lambda i: max(k[i] for k, _ in b) - min(k[i] for k, _ in b))
        b.sort(key=lambda kv: kv[0][ch])
        tot = sum(v for _, v in b)
        acc, m = 0, 0
        for m, (_, v) in enumerate(b):
            acc += v
            if acc * 2 >= tot:
                break
        m = max(1, min(len(b) - 1, m + 1))
        boxes += [b[:m], b[m:]]
    pal = []
    for b in boxes:
        tot = sum(v for _, v in b)
        pal.append(tuple(sum(k[i] * v for k, v in b) // tot for i in range(3)))
    cache = {}
    for k in cnt:
        cache[k] = min(pal, key=lambda q: (q[0] - k[0]) ** 2 + (q[1] - k[1]) ** 2 + (q[2] - k[2]) ** 2) + (255,)
    for i, p in enumerate(c.px):
        if p[3]:
            c.px[i] = cache[p[:3]]
