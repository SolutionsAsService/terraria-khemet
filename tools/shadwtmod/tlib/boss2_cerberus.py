"""boss2_cerberus: Cerberus, the three-headed hound of Hades, drawn to Calamity grade.

Every material is an 8-tone hue-shifted ramp (shadows cool violet, lights warm). Shapes are shaded from an analytic surface normal, fur is a streak
noise that follows the limb axis, overlaps get ambient-occlusion seams, the fire (mane, eyes, mouths, paws, ground embers) is a second light source
that re-colours nearby hide through warm ramps, and a selective outline is the darkest tone of whatever it surrounds. No anti-aliasing, no randomness
beyond a fixed integer hash, so every frame is reproducible.
"""
import math
from .psprite import Canvas
from . import art

# ------------------------------------------------------------------ ramps (index 0 darkest .. last lightest)
FUR = [(9, 7, 14), (18, 13, 27), (29, 21, 43), (43, 32, 60), (60, 46, 80), (82, 63, 99), (110, 84, 116), (148, 110, 126)]
FURM = [(14, 9, 18), (28, 16, 26), (46, 26, 40), (68, 38, 52), (92, 52, 64), (122, 70, 76), (156, 92, 88), (196, 124, 102)]
FURW = [(22, 9, 12), (40, 16, 18), (62, 26, 26), (90, 38, 30), (128, 54, 34), (170, 76, 38), (214, 106, 48), (246, 150, 72)]
IRON = [(12, 12, 20), (26, 26, 40), (44, 44, 62), (68, 68, 90), (98, 98, 122), (136, 136, 158), (184, 184, 204), (236, 236, 250)]
IRONW = [(24, 12, 14), (44, 22, 24), (72, 38, 36), (106, 60, 50), (146, 88, 66), (190, 124, 86), (230, 170, 114), (255, 220, 160)]
BONE = [(58, 46, 50), (98, 84, 82), (142, 128, 116), (184, 172, 152), (216, 206, 184), (238, 230, 210), (252, 248, 236), (255, 255, 250)]
FIRE = [(52, 10, 14), (104, 18, 12), (170, 34, 10), (224, 72, 12), (250, 118, 18), (255, 170, 36), (255, 218, 100), (255, 246, 196)]
MOUTH = [(24, 5, 10), (58, 9, 14), (104, 16, 16), (156, 30, 18), (206, 62, 22), (236, 96, 30), (255, 140, 50), (255, 180, 80)]
TONGUE = [(96, 18, 40), (150, 30, 56), (196, 54, 70), (232, 92, 94), (255, 140, 130), (255, 180, 160), (255, 200, 180), (255, 220, 200)]
EYE = [(110, 26, 6), (200, 70, 8), (255, 138, 20), (255, 206, 80), (255, 250, 214), (255, 255, 255), (255, 255, 255), (255, 255, 255)]
HORN = [(34, 24, 30), (66, 48, 52), (104, 80, 74), (148, 118, 98), (186, 158, 128), (218, 192, 156), (240, 222, 184), (255, 244, 214)]
SCAR = [(60, 30, 46), (104, 50, 66), (150, 76, 86), (196, 112, 112), (226, 150, 140), (246, 186, 170), (255, 214, 196), (255, 236, 224)]
RAMPS = [FUR, FURM, FURW, IRON, IRONW, BONE, FIRE, MOUTH, TONGUE, EYE, HORN, SCAR]
R_FUR, R_FURM, R_FURW, R_IRON, R_IRONW, R_BONE, R_FIRE, R_MOUTH, R_TONGUE, R_EYE, R_HORN, R_SCAR = range(12)
GLOWABLE = {R_FUR: (R_FUR, R_FURM, R_FURW), R_IRON: (R_IRON, R_IRONW, R_IRONW)}

LX, LY, LZ = -0.50, -0.62, 0.60


def _hash(x, y, s):
    return art._hash(int(x), int(y), int(s))


class Buf:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.cell = [None] * (w * h)
        self.src = []          # glow sources (x, y, radius, cap)
        self.nogl = set()

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.cell[y * self.w + x]
        return None

    def put(self, x, y, r, t):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.cell[y * self.w + x] = (r, max(0, min(7, int(t))))


def _tone(lam, bias):
    return (lam + 0.85) / 1.8 * 6.4 - 1.0 + bias


def _fur_noise(u, tw, seed):
    hv = _hash(int(u // 3), int(tw // 1.2) + 50, seed) % 100
    return -1 if hv < 14 else (1 if hv < 22 else 0)


def capsule(b, p0, p1, r0, r1, ramp=R_FUR, bias=0.0, fur=True, ao=True, seed=1, rimcut=0.0):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1e-6
    L = math.sqrt(L2)
    ux, uy = dx / L, dy / L
    rm = max(r0, r1)
    for y in range(int(min(y0, y1) - rm - 1), int(max(y0, y1) + rm + 2)):
        for x in range(int(min(x0, x1) - rm - 1), int(max(x0, x1) + rm + 2)):
            px, py = x + 0.5, y + 0.5
            s = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L2))
            qx, qy = x0 + dx * s, y0 + dy * s
            r = r0 + (r1 - r0) * s
            ox, oy = px - qx, py - qy
            d2 = ox * ox + oy * oy
            if d2 > r * r:
                continue
            d = math.sqrt(d2)
            nx, ny = ox / r, oy / r
            nz = math.sqrt(max(0.0, 1 - d2 / (r * r)))
            lam = nx * LX + ny * LY + nz * LZ
            tone = _tone(lam, bias)
            if fur:
                tone += _fur_noise(s * L, ((-ox * uy + oy * ux)), seed)
            if ao and d > r - 1.35 and b.get(x, y) is not None:
                tone -= 1.0
            b.put(x, y, ramp, round(tone))


def ellipse(b, cx, cy, rx, ry, ang=0.0, ramp=R_FUR, bias=0.0, fur=True, ao=True, seed=1):
    ca, sa = math.cos(ang), math.sin(ang)
    rm = max(rx, ry)
    for y in range(int(cy - rm - 1), int(cy + rm + 2)):
        for x in range(int(cx - rm - 1), int(cx + rm + 2)):
            px, py = x + 0.5 - cx, y + 0.5 - cy
            lx, ly = px * ca + py * sa, -px * sa + py * ca
            nxl, nyl = lx / rx, ly / ry
            d2 = nxl * nxl + nyl * nyl
            if d2 > 1.0:
                continue
            nz = math.sqrt(1 - d2)
            nx, ny = nxl * ca - nyl * sa, nxl * sa + nyl * ca
            lam = nx * LX + ny * LY + nz * LZ
            tone = _tone(lam, bias)
            if fur:
                tone += _fur_noise(lx, ly, seed)
            if ao and d2 > 0.78 and b.get(int(x), int(y)) is not None:
                tone -= 1.0
            b.put(x, y, ramp, round(tone))


def spike(b, a, c, tip, ramp=R_FUR, bias=0.0, ao=False):
    pts = [a, c, tip]
    cells = art._mask(pts)
    bx, by = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
    ax, ay = tip[0] - bx, tip[1] - by
    L = math.hypot(ax, ay) or 1.0
    ux, uy = ax / L, ay / L
    nx, ny = -uy, ux
    side = 1 if nx * LX + ny * LY > 0 else -1
    wid = math.hypot(c[0] - a[0], c[1] - a[1]) / 2 or 1.0
    for (x, y) in cells:
        rx, ry = x + 0.5 - bx, y + 0.5 - by
        s = (rx * ux + ry * uy) / L
        t = (rx * nx + ry * ny) / max(0.5, wid * (1 - s) + 0.5)
        tone = 3.0 + 2.4 * t * side + 0.8 * s + bias
        if ao and b.get(x, y) is not None and s < 0.3:
            tone -= 1
        b.put(x, y, ramp, round(tone))


def fire_flame(b, x, y, hgt, wid, lean, wob, ph, heat=1.0, src=True):
    for s in range(int(hgt)):
        f = s / float(hgt)
        cx = x + lean * (f ** 1.4) + wob * math.sin(ph + s * 0.33) * f
        hw = wid * (1 - f) ** 0.75 + (0.6 if s < 3 else 0.0)
        for xx in range(int(math.floor(cx - hw)), int(math.ceil(cx + hw)) + 1):
            t = abs(xx + 0.5 - cx) / max(0.6, hw)
            if t > 1.0:
                continue
            h = ((1 - f) * 0.62 + (1 - t) * 0.5) * heat
            idx = int(h * 7.2)
            if f > 0.82 and (s + xx) % 2:
                continue            # ragged tip
            b.put(xx, int(y - s), R_FIRE, max(1, min(7, idx)))
    if src:
        b.src.append((x + lean * 0.4, y - hgt * 0.3, hgt * 0.5 + 3, 2))


def ik(h, f, l1, l2, bend):
    dx, dy = f[0] - h[0], f[1] - h[1]
    d = math.hypot(dx, dy)
    d = max(abs(l1 - l2) + 0.01, min(l1 + l2 - 0.01, d))
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    hh = math.sqrt(max(0.0, l1 * l1 - a * a))
    ex, ey = dx / (math.hypot(dx, dy) or 1), dy / (math.hypot(dx, dy) or 1)
    return (h[0] + ex * a + ey * hh * bend, h[1] + ey * a - ex * hh * bend)


# ------------------------------------------------------------------ second-pass helpers
def bez(p0, c1, c2, p3, t):
    u = 1 - t
    return (u * u * u * p0[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t * t * t * p3[0],
            u * u * u * p0[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t * t * t * p3[1])


def bez_t(p0, c1, c2, p3, t):
    u = 1 - t
    dx = 3 * u * u * (c1[0] - p0[0]) + 6 * u * t * (c2[0] - c1[0]) + 3 * t * t * (p3[0] - c2[0])
    dy = 3 * u * u * (c1[1] - p0[1]) + 6 * u * t * (c2[1] - c1[1]) + 3 * t * t * (p3[1] - c2[1])
    L = math.hypot(dx, dy) or 1.0
    return dx / L, dy / L


def hpt(cx, cy, s, ang, lx, ly):
    ca, sa = math.cos(ang), math.sin(ang)
    return (cx + s * (lx * ca - ly * sa), cy + s * (lx * sa + ly * ca))


def layer(b, t, ol=(R_FUR, 0)):
    """Merge buffer t over b with a one-pixel dark seam where t overlaps existing art."""
    w, h = b.w, b.h
    tc, bc = t.cell, b.cell
    for y in range(h):
        row = y * w
        for x in range(w):
            if tc[row + x] is None:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and tc[yy * w + xx] is None and bc[yy * w + xx] is not None:
                    bc[yy * w + xx] = ol
    for i, c in enumerate(tc):
        if c:
            bc[i] = c
    b.src += t.src
    b.nogl |= t.nogl


def ring(b, cx, cy, rx, ry, ang, ramp=R_IRON, bias=0.0, hole=0.5):
    ca, sa = math.cos(ang), math.sin(ang)
    keep = {}
    rm = int(max(rx, ry)) + 2
    for y in range(int(cy) - rm, int(cy) + rm + 1):
        for x in range(int(cx) - rm, int(cx) + rm + 1):
            px, py = x + 0.5 - cx, y + 0.5 - cy
            lx, ly = px * ca + py * sa, -px * sa + py * ca
            if (lx / (rx * hole)) ** 2 + (ly / (ry * hole)) ** 2 < 1.0:
                keep[(x, y)] = b.get(x, y)
    ellipse(b, cx, cy, rx, ry, ang, ramp, bias, fur=False, ao=False)
    for (x, y), c in keep.items():
        if 0 <= x < b.w and 0 <= y < b.h:
            b.cell[y * b.w + x] = c


def chain2(b, p0, p1, sag, sway, size=1.0, end_ring=False):
    dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    n = max(3, int(dist / (4.3 * size)))
    pts = []
    for i in range(n + 1):
        f = i / float(n)
        pts.append((p0[0] + (p1[0] - p0[0]) * f + sway * math.sin(f * math.pi),
                    p0[1] + (p1[1] - p0[1]) * f + sag * math.sin(f * math.pi)))
    for i in range(n + 1):
        a = pts[max(0, i - 1)]
        c = pts[min(n, i + 1)]
        ang = math.atan2(c[1] - a[1], c[0] - a[0])
        x, y = pts[i]
        if i % 2 == 0:
            ring(b, x, y, 3.7 * size, 2.7 * size, ang, R_IRON, 0.6)
        else:
            ellipse(b, x, y, 3.4 * size, 1.5 * size, ang, R_IRON, 0.0, fur=False, ao=False)
            b.put(int(x), int(y), R_IRON, 6)
    return pts[-1]


def collar2(b, c, tang, rad, size=1.0):
    """Thick spiked iron collar with rivets, shackle plate and ring; returns the ring point."""
    nx, ny = tang
    ax, ay = -ny, nx
    if ay < 0:
        ax, ay = -ax, -ay
    ux, uy = -ax, -ay
    pu = (c[0] + ux * rad, c[1] + uy * rad)
    pd = (c[0] + ax * rad, c[1] + ay * rad)
    capsule(b, pu, pd, 5.4 * size, 5.4 * size, R_IRON, 0.5, fur=False, ao=True)
    for sg in (-1, 1):                      # bevel rims, bright
        capsule(b, (pu[0] + nx * sg * 4.2 * size, pu[1] + ny * sg * 4.2 * size),
                (pd[0] + nx * sg * 4.2 * size, pd[1] + ny * sg * 4.2 * size), 0.9, 0.9, R_IRON, 1.6 if sg < 0 else -1.2, fur=False, ao=False)
    for k in (-0.72, -0.24, 0.24, 0.72):    # rivets
        x, y = int(c[0] + ax * k * rad), int(c[1] + ay * k * rad)
        b.put(x, y, R_IRON, 7)
        b.put(x + 1, y, R_IRON, 5)
        b.put(x, y + 1, R_IRON, 1)
        b.put(x + 1, y + 1, R_IRON, 1)
    # spikes at the upper end (two, splayed) and lower end (one)
    for sg, ln in ((-1, 7.5), (1, 6.0)):
        bx, by = pu[0] + nx * sg * 2.4 * size, pu[1] + ny * sg * 2.4 * size
        tip = (bx + ux * ln * size + nx * sg * 2.5, by + uy * ln * size + ny * sg * 2.5)
        spike(b, (bx - nx * 2.4 * size, by - ny * 2.4 * size), (bx + nx * 2.4 * size, by + ny * 2.4 * size), tip, R_IRON, 1.0)
    for k in (-0.3, 0.3):                   # short studs along the face
        bx, by = c[0] + ax * k * rad, c[1] + ay * k * rad
        spike(b, (bx - ax * 1.6, by - ay * 1.6), (bx + ax * 1.6, by + ay * 1.6), (bx + nx * 4.2 * size, by + ny * 4.2 * size), R_IRON, 1.2)
    # shackle plate and ring
    pc = (pd[0] + ax * 2.5, pd[1] + ay * 2.5)
    ellipse(b, pc[0], pc[1], 5.2 * size, 5.2 * size, math.atan2(ay, ax), R_IRON, 0.3, fur=False, ao=True)
    b.put(int(pc[0]), int(pc[1]), R_IRON, 7)
    b.put(int(pc[0]) + 1, int(pc[1]), R_IRON, 2)
    rp = (pc[0] + ax * 5.6, pc[1] + ay * 5.6)
    ring(b, rp[0], rp[1], 3.6 * size, 3.1 * size, math.atan2(ay, ax) + 1.57, R_IRON, 0.8)
    return rp


def horn(b, base, d0, curl, length, rs, broken=False):
    x, y = base
    a = d0
    n = 5
    pts = [(x, y)]
    for i in range(n):
        a += curl
        x += math.cos(a) * length / n
        y += math.sin(a) * length / n
        pts.append((x, y))
    last = 3 if broken else n
    for i in range(last):
        r0 = rs * (1 - i / float(n) * 0.82)
        r1 = rs * (1 - (i + 1) / float(n) * 0.82)
        capsule(b, pts[i], pts[i + 1], r0, r1, R_HORN, 0.0, fur=False, ao=False)
    for i in range(1, last):                # growth ridges
        mx, my = pts[i]
        for k in (-1, 0, 1):
            cx_, cy_ = int(mx - math.sin(d0) * k * 1.4), int(my + math.cos(d0) * k * 1.4)
            c = b.get(cx_, cy_)
            if c and c[0] == R_HORN:
                b.put(cx_, cy_, R_HORN, c[1] - 1.4)
    if broken:                              # jagged fracture face
        fx, fy = pts[last]
        spike(b, (fx - 1.6, fy - 1.0), (fx + 1.6, fy + 1.0), (fx + math.cos(a) * 3.2 + 0.8, fy + math.sin(a) * 3.2), R_HORN, 1.6)
        b.put(int(fx), int(fy), R_HORN, 7)


def scar(b, a, c, seed, ramp=R_SCAR, ticks=True, fur_only=True):
    n = int(max(abs(c[0] - a[0]), abs(c[1] - a[1]))) + 1
    L = math.hypot(c[0] - a[0], c[1] - a[1]) or 1.0
    ux, uy = (c[0] - a[0]) / L, (c[1] - a[1]) / L
    for i in range(n + 1):
        f = i / float(n)
        x, y = int(round(a[0] + (c[0] - a[0]) * f)), int(round(a[1] + (c[1] - a[1]) * f))
        cell = b.get(x, y)
        if not cell or (fur_only and cell[0] not in (R_FUR, R_FURM, R_FURW)):
            continue
        b.put(x, y, ramp, 4 if f > 0.1 and f < 0.9 else 3)
        c2 = b.get(x - 1, y + 1)
        if c2 and c2[0] in (R_FUR, R_FURM, R_FURW):
            b.put(x - 1, y + 1, R_FUR, 0)
        if ticks and i % 3 == 1:            # stitch marks
            for sg in (-1, 1):
                xx, yy = int(round(x - uy * sg * 1.6)), int(round(y + ux * sg * 1.6))
                c3 = b.get(xx, yy)
                if c3 and c3[0] in (R_FUR, R_FURM, R_FURW):
                    b.put(xx, yy, ramp, 2)


# ------------------------------------------------------------------ fire
def fl_tongue(b, x, y, hgt, wid, lean, wob, ph, heat, seed, depth=0):
    hgt = int(hgt)
    for s in range(hgt):
        f = s / float(hgt)
        cx = x + lean * (f ** 1.35) + wob * math.sin(ph + s * 0.30) * f + 1.3 * math.sin(ph * 0.5 + f * 5.0) * f
        hw = wid * (1 - f) ** 0.72 + 0.25 * wid * math.sin(f * 6.5 + ph) * (1 - f) + (0.7 if s < 3 else 0.0)
        hw = max(0.5, hw)
        for xx in range(int(math.floor(cx - hw)), int(math.ceil(cx + hw)) + 1):
            t = abs(xx + 0.5 - cx) / hw
            if t > 1.0:
                continue
            h = ((1 - f) * 0.56 + (1 - t) * 0.56) * heat
            h += ((_hash(xx, int(y) - s, seed) % 100) / 100.0 - 0.5) * 0.14
            if f > 0.78 and (s + xx) % 2:
                continue
            if f > 0.9 and _hash(xx, s, seed) % 3 == 0:
                continue
            b.put(xx, int(y - s), R_FIRE, max(1, min(7, int(h * 7.7))))
    if depth < 1 and hgt > 14:
        for k, (fs, side) in enumerate(((0.42, 1), (0.60, -1))):
            if _hash(int(x), k + 3, seed) % 3 == 0:
                continue
            sy = int(hgt * fs)
            cx = x + lean * (fs ** 1.35) + wob * math.sin(ph + sy * 0.30) * fs
            fl_tongue(b, cx + side * 1.2, y - sy, hgt * 0.45, max(1.5, wid * 0.46), lean * 0.4 + side * 5.0, wob * 0.8, ph + 1.3 + k, heat * 0.96, seed + 7 + k, depth + 1)


def flame2(b, x, y, hgt, wid, lean, wob, ph, heat=1.0, seed=1, src=True):
    fl_tongue(b, x, y, hgt, wid, lean, wob, ph, heat, seed)
    if src:
        b.src.append((x + lean * 0.4, y - hgt * 0.3, hgt * 0.34 + 3, 2))


def embers(b, spots, frame, n, seed, rise=36, topmin=2):
    """Rising sparks that loop: the cycle of 4 frames moves each spark rise/4 per frame."""
    for i in range(n):
        sx0, sy0 = spots[_hash(i, 4, seed) % len(spots)]
        off = (_hash(i, 5, seed) % rise)
        step = rise // 4
        k = (frame * step + off) % rise
        sy = int(sy0 - k)
        sx = int(sx0 + (_hash(i, 6, seed) % 9) - 4 + 2.2 * math.sin(k * 0.35 + i))
        if sy < topmin:
            continue
        tone = 6 - int(k * 4.2 / rise) - (i % 2)
        b.put(sx, sy, R_FIRE, max(1, tone))
        if k < rise * 0.55 and i % 3 == 0:
            b.put(sx, sy + 1, R_FIRE, max(1, tone - 2))
        if i % 5 == 0:
            b.put(sx + 1, sy, R_FIRE, max(1, tone - 1))


# ------------------------------------------------------------------ parts
def chain(b, p0, p1, sag, ph):
    return chain2(b, p0, p1, sag, math.sin(ph) * 1.5)


def collar(b, c, n, rad, size=1.0, ph=0):
    return collar2(b, c, n, rad, size)


def paw(b, fx, fy, planted, bias, frame):
    capsule(b, (fx - 6, fy - 4.8), (fx + 5, fy - 3.4), 5.2, 4.4, R_FUR, bias, seed=7)
    capsule(b, (fx + 3, fy - 2.7), (fx + 8.5, fy - 1.9), 3.0, 2.5, R_FUR, bias - 0.3, ao=False, seed=8)
    for i, (dx, dy) in enumerate(((10.5, -4.4), (11.0, -1.6), (9.5, 1.2))):
        spike(b, (fx + dx - 2.5, fy + dy - 1.1), (fx + dx - 1.9, fy + dy + 1.7), (fx + dx + 4.2, fy + dy + 1.8 + i * 0.3), R_BONE, 0.0)
    for i in range(7):
        if (i + frame) % 3:
            b.put(int(fx - 4 + i * 1.6), int(fy + 2), R_FIRE, 3 if planted else 2)
    b.src.append((fx + 1, fy + 3, 11, 2))


def bracer(b, c, u, hw, bias, size=1.0, spikes=True):
    """Iron band across a limb at c (limb axis u), hw = half length across the limb."""
    vx, vy = -u[1], u[0]
    p0 = (c[0] - vx * hw, c[1] - vy * hw)
    p1 = (c[0] + vx * hw, c[1] + vy * hw)
    capsule(b, p0, p1, 3.0 * size, 3.0 * size, R_IRON, bias + 0.7, fur=False, ao=True)
    for sg in (-1, 1):
        capsule(b, (p0[0] + u[0] * sg * 2.4, p0[1] + u[1] * sg * 2.4), (p1[0] + u[0] * sg * 2.4, p1[1] + u[1] * sg * 2.4), 0.7, 0.7, R_IRON, bias + (2.0 if sg < 0 else -1.0), fur=False, ao=False)
    for k in (-0.55, 0.0, 0.55):
        x, y = int(c[0] + vx * hw * k), int(c[1] + vy * hw * k)
        b.put(x, y, R_IRON, 7)
        b.put(x + 1, y + 1, R_IRON, 1)
    if spikes:
        sx, sy = (p0 if p0[0] < p1[0] else p1)
        d = (-1.0, -0.2)
        spike(b, (sx + 1.5, sy - 2.2), (sx + 1.5, sy + 2.2), (sx - 6.5, sy - 3.8), R_IRON, 1.0)
        spike(b, (sx + 2.6, sy + 1.6), (sx + 2.6, sy + 5.0), (sx - 4.5, sy + 6.8), R_IRON, 0.6)


def leg_front(b, sh, foot, bias, frame, seed):
    wr = (foot[0] - 2, foot[1] - 19)
    el = ik(sh, wr, 25, 27, -1)
    capsule(b, sh, el, 15.0, 11.0, R_FUR, bias, seed=seed)
    ex, ey = unit(wr[0] - el[0], wr[1] - el[1])
    mx, my = el[0] + (wr[0] - el[0]) * 0.32, el[1] + (wr[1] - el[1]) * 0.32
    capsule(b, el, wr, 11.0, 7.4, R_FUR, bias, seed=seed + 1)
    ellipse(b, mx + 0.5, my, 8.0, 12.0, math.atan2(ey, ex) - 1.57, R_FUR, bias + 0.4, seed=seed + 4)    # forearm muscle belly
    capsule(b, wr, (foot[0] + 1, foot[1] - 5), 7.0, 6.2, R_FUR, bias, seed=seed + 2)
    bracer(b, (el[0] + (wr[0] - el[0]) * 0.55, el[1] + (wr[1] - el[1]) * 0.55), (ex, ey), 8.4, bias * 0.5)
    bracer(b, (el[0] + (wr[0] - el[0]) * 0.08, el[1] + (wr[1] - el[1]) * 0.08), (ex, ey), 10.0, bias * 0.5, 0.8, False)
    spike(b, (el[0] - 4, el[1] - 2), (el[0] - 4, el[1] + 3), (el[0] - 12, el[1] + 4), R_BONE, -0.3)
    paw(b, foot[0], foot[1], foot[1] > 166, bias, frame)


def leg_hind(b, hip, foot, bias, frame, seed):
    hk = (foot[0] - 6, foot[1] - 18)
    kn = ik(hip, hk, 28, 27, 1)
    capsule(b, hip, kn, 17.0, 10.5, R_FUR, bias, seed=seed)
    ellipse(b, hip[0] - 2, hip[1] + 2, 14.0, 19.0, 0.3, R_FUR, bias + 0.3, seed=seed + 4)               # thigh muscle
    capsule(b, kn, hk, 10.0, 6.2, R_FUR, bias, seed=seed + 1)
    capsule(b, hk, (foot[0] + 1, foot[1] - 5), 5.8, 5.4, R_FUR, bias, seed=seed + 2)
    sx, sy = unit(hk[0] - kn[0], hk[1] - kn[1])
    bracer(b, (kn[0] + (hk[0] - kn[0]) * 0.50, kn[1] + (hk[1] - kn[1]) * 0.50), (sx, sy), 7.0, bias * 0.5, 0.85, False)
    spike(b, (hk[0] - 3, hk[1] - 3), (hk[0] - 3, hk[1] + 3), (hk[0] - 10, hk[1] + 4), R_BONE, -0.5)
    paw(b, foot[0], foot[1], foot[1] > 166, bias, frame)


def unit(dx, dy):
    L = math.hypot(dx, dy) or 1.0
    return dx / L, dy / L


def head(b, cx, cy, s, ang, jaw, seed, frame, tongue=0.0, scar_on=True, mood='snarl', drool=0):
    ca, sa = math.cos(ang), math.sin(ang)

    def T(lx, ly):
        return (cx + s * (lx * ca - ly * sa), cy + s * (lx * sa + ly * ca))

    def Tj(lx, ly):
        hx, hy = -1.0, 4.0
        dx, dy = lx - hx, ly - hy
        cj, sj = math.cos(jaw), math.sin(jaw)
        return T(hx + dx * cj - dy * sj, hy + dx * sj + dy * cj)

    # back ear and back mane
    ear_h = 15.5 if mood != 'snarl' else 12.5
    spike(b, T(-3.2, -6.5), T(0.8, -7.0), T(-0.5, -ear_h), R_FUR, -1.4)
    if mood == 'snarl':                                     # torn ear: a bite out of it
        mx, my = T(-1.4, -9.8)
        for ddx, ddy in ((0, 0), (1, 0), (0, -1)):
            b.cell[int(my + ddy) * b.w + int(mx + ddx)] = None
    for i, (lx, ly, tx, ty) in enumerate(((-7, -2, -15, -7), (-8, 2, -17, 0), (-6, 5, -14, 8), (-5, -5, -12, -12))):
        spike(b, T(lx, ly - 2.2), T(lx, ly + 2.2), T(tx, ty), R_FUR, -0.6 - 0.2 * i)
    # horns
    if mood == 'roar':
        horn(b, T(-1.5, -6.6), ang - 2.05, 0.27, 12 * s, 2.0 * s, True)
        horn(b, T(-4.6, -6.3), ang - 2.40, 0.32, 16 * s, 2.5 * s, False)
    elif mood == 'sniff':
        horn(b, T(-4.2, -6.3), ang - 2.45, 0.34, 15 * s, 2.3 * s, False)
        horn(b, T(-1.0, -6.8), ang - 2.0, 0.30, 11 * s, 1.8 * s, False)
    else:
        horn(b, T(-4.2, -6.3), ang - 2.3, 0.3, 10 * s, 2.4 * s, True)
    open_m = jaw > 0.16
    # mouth interior
    if open_m:
        tipu, tipj = T(15.2, 4.2), Tj(15.5, 4.4)
        poly = [T(-1.5, 2.2), tipu, tipj, Tj(-1.5, 3.2)]
        hx, hy = T(-1.0, 3.5)
        for (x, y) in art._mask(poly):
            dd = math.hypot(x - hx, y - hy) / (17.0 * s)
            b.put(x, y, R_MOUTH, 0.4 + dd * 4.8)
        if tongue >= 0:
            capsule(b, Tj(1.5, 4.1), Tj(11.5 + tongue * 7, 4.6 + tongue * 1.2), 1.7 * s, 1.5 * s, R_TONGUE, 0.2, fur=False, ao=False)
            tp = Tj(11.5 + tongue * 7, 4.6 + tongue * 1.2)
            if mood == 'roar':                              # tongue curls out and droops
                capsule(b, tp, (tp[0] + 2.5, tp[1] + 4.5), 1.4 * s, 0.9 * s, R_TONGUE, 0.5, fur=False, ao=False)
    # lower jaw
    capsule(b, Tj(1.5, 6.4), Tj(15.0, 6.8), 3.1 * s, 2.3 * s, R_FUR, -0.2, seed=seed + 3)
    for lx, ln in ((3.5, 1.8), (6.0, 2.2), (7.5, 3.0), (9.6, 2.0), (11.5, 4.4), (13.4, 2.0), (14.8, 2.8)):
        if mood == 'sniff' and ln < 2.5:
            continue
        a0, a1, tp = Tj(lx - 0.9, 4.4), Tj(lx + 0.9, 4.4), Tj(lx + 0.4, 4.4 - ln)
        spike(b, a0, a1, tp, R_BONE, 0.6)
    spike(b, Tj(11, 8.5), Tj(15, 8.7), Tj(12.5, 12.5), R_FUR, -0.5)
    if mood == 'sniff':                                     # chin whiskers
        for k in range(3):
            spike(b, Tj(5 + k * 3, 8.3), Tj(6.4 + k * 3, 8.3), Tj(4 + k * 3.3, 13.5 + k), R_FUR, -0.2)
    # skull and muzzle
    capsule(b, T(-6.0, -1.0), T(2.0, -1.4), 8.4 * s, 7.6 * s, R_FUR, 0.0, seed=seed)
    capsule(b, T(0.5, -0.6), T(16.0, 1.3), 5.4 * s, 3.7 * s, R_FUR, 0.2, seed=seed + 1)
    ellipse(b, *T(-2.0, 3.2), 5.0 * s, 4.2 * s, ang, R_FUR, -0.4, seed=seed + 2)
    if mood == 'sniff':                                     # forward-pricked ears
        spike(b, T(-5.8, -6.8), T(-1.6, -7.6), T(-3.0, -17.5), R_FUR, 0.2)
        spike(b, T(-5.0, -6.2), T(-2.6, -6.8), T(-3.4, -14.5), R_FURW, -0.6)
    else:
        spike(b, T(-5.8, -6.8), T(-1.6, -7.6), T(-7.5, -16.5), R_FUR, 0.2)
        spike(b, T(-5.0, -6.2), T(-2.6, -6.8), T(-7.0, -13.5), R_FURW, -0.6)
    # lip and teeth
    if mood == 'snarl':                                     # lip curled up over pink gums
        capsule(b, T(2.5, 4.0), T(15.0, 3.9), 1.3 * s, 1.0 * s, R_MOUTH, 0.2, fur=False, ao=False)
    capsule(b, T(1.5, 4.9), T(15.0, 4.7), 0.9 * s, 0.8 * s, R_MOUTH, 0.0 if open_m else -2.8, fur=False, ao=False)
    teeth = ((4.2, 3.0), (8.4, 6.4), (12.6, 4.6))
    if mood in ('roar', 'snarl'):
        teeth = ((2.6, 2.0), (4.2, 3.4), (6.3, 2.0), (8.4, 6.6), (10.5, 2.2), (12.6, 4.8), (14.2, 2.0))
    if mood == 'sniff':
        teeth = ((4.2, 2.2), (8.4, 3.6), (12.6, 2.6))
    for lx, ln in teeth:
        spike(b, T(lx - 1.0, 4.6), T(lx + 1.0, 4.6), T(lx + 0.4, 4.6 + ln), R_BONE, 0.9)
    # snarl wrinkles
    nwr = 4 if mood != 'sniff' else 1
    for k in range(nwr):
        a = T(9.5 + k * 1.7, -2.6 + k * 0.4)
        c2 = T(10.5 + k * 1.7, -0.1 + k * 0.3)
        for i in range(4):
            f = i / 3.0
            b.put(int(a[0] + (c2[0] - a[0]) * f), int(a[1] + (c2[1] - a[1]) * f), R_FUR, 0)
    # scars
    if scar_on:
        if mood == 'roar':
            scar(b, T(8.0, -3.6), T(13.0, 1.4), seed, ticks=True, fur_only=False)
            scar(b, T(-1.0, -5.0), T(2.5, -1.0), seed, ticks=False, fur_only=False)
        elif mood == 'sniff':
            scar(b, T(9.5, -3.2), T(14.5, -0.2), seed, ticks=True, fur_only=False)
        else:
            scar(b, T(2.0, -7.0), T(9.0, 2.6), seed, ticks=True, fur_only=False)
            scar(b, T(5.0, -7.0), T(11.0, -1.0), seed, ticks=False, fur_only=False)
    # nose
    nx, ny = T(17.2, 0.2)
    ellipse(b, nx, ny, 2.5 * s, 2.2 * s, ang, R_FUR, -2.2, fur=False, ao=False)
    sx, sy = T(16.4, -0.9)
    b.put(int(sx), int(sy), R_BONE, 5)
    if mood == 'sniff':                                     # flared wet nostrils and breath
        n1 = T(17.9, 0.9)
        b.put(int(n1[0]), int(n1[1]), R_MOUTH, 1)
        b.put(int(n1[0]) + 1, int(n1[1]), R_MOUTH, 2)
        for i in range(3):
            xx = int(n1[0] + 3 + i * 2 + ((frame + i) % 2))
            yy = int(n1[1] + 2 + i * 2.2 + (frame % 2))
            b.put(xx, yy, R_FIRE, 2 if i < 2 else 1)
    # eye and brow
    ex, ey = T(5.0, -2.6)
    ex, ey = int(round(ex)), int(round(ey))
    if mood == 'roar':
        for i in range(-3, 4):
            yy = ey + int(round(-0.3 * i))
            b.put(ex + i, yy, R_EYE, (2, 3, 4, 5, 4, 3, 2)[i + 3])
            b.put(ex + i, yy - 1, R_FUR, 0)
        b.put(ex, ey + 1, R_EYE, 1)
        brow = (T(0.5, -5.8), T(9.5, -2.4), 2.4, 1.5)
    elif mood == 'sniff':
        wdt = 2
        for i in range(-wdt, wdt + 1):
            b.put(ex + i, ey - 1, R_EYE, 2 if abs(i) == wdt else 3)
            b.put(ex + i, ey, R_EYE, 3 if abs(i) == wdt else 4)
            b.put(ex + i, ey + 1, R_EYE, 1 if abs(i) == wdt else 2)
        b.put(ex + 1, ey, R_EYE, 0)
        b.put(ex + 1, ey - 1, R_EYE, 0)
        brow = (T(1.0, -5.6), T(9.0, -4.6), 1.6, 1.1)
    else:
        wdt = 2 if s < 1.1 else 3
        for i in range(-wdt, wdt + 1):
            b.put(ex + i, ey + (1 if i < 0 and abs(i) >= wdt else 0), R_EYE, 2 if abs(i) == wdt else (3 if abs(i) == 1 or abs(i) == wdt - 1 else 4))
        b.put(ex, ey + 1, R_EYE, 1)
        b.put(ex + 1, ey + 1, R_EYE, 1)
        brow = (T(1.0, -4.9), T(9.0, -2.9), 1.9, 1.3)
    b.src.append((ex, ey, 5.5 * s, 2))
    capsule(b, brow[0], brow[1], brow[2] * s, brow[3] * s, R_FUR, -1.6, fur=False, ao=False)
    if mood == 'roar':
        b.put(ex, ey - 1, R_FUR, 0)
    # drool strings hanging from the lower jaw
    if mood != 'sniff' and open_m:
        for k, (lx, base) in enumerate(((6.0, 8.0), (11.0, 8.4))):
            dx0, dy0 = Tj(lx, base)
            dx0, dy0 = int(dx0), int(dy0)
            ln = drool if drool >= 0 else 0
            ln = int(ln * (1.0 if k == 0 else 0.6))
            for i in range(ln):
                b.put(dx0 + (1 if i > ln * 0.6 and k else 0), dy0 + i, R_BONE, 6 if i % 4 else 4)
            if drool >= 0 and ln > 1:
                b.put(dx0, dy0 + ln, R_BONE, 6)
                b.put(dx0, dy0 + ln + 1, R_BONE, 3)
        if drool < 0:
            dx0, dy0 = Tj(8.0, 8.2)
            b.put(int(dx0), int(dy0) - drool, R_BONE, 6)
            b.put(int(dx0), int(dy0) - drool + 1, R_BONE, 3)
    if jaw > 0.3:
        mx, my = T(8, 5.5)
        b.src.append((mx, my, 7 * s, 2))


def neck(b, p0, c1, c2, p3, r0, r1, bias, seed, mane_dir=(-0.7, -0.6), mane_n=7):
    """A muscular neck along a bezier: trapezius mass, tapering barrel, fibre striations and a mane."""
    N = 11
    pts = [bez(p0, c1, c2, p3, i / float(N)) for i in range(N + 1)]
    rr = []
    for i in range(N + 1):
        f = i / float(N)
        rr.append((r0 + (r1 - r0) * f) * (1 + 0.2 * math.sin(f * math.pi * 0.9 + 0.2)))
    tx, ty = bez_t(p0, c1, c2, p3, 0.1)
    ellipse(b, p0[0] + tx * 3, p0[1] + ty * 3, r0 * 1.15, r0 * 1.3, math.atan2(ty, tx), R_FUR, bias + 0.1, seed=seed + 40)
    for i in range(N):
        capsule(b, pts[i], pts[i + 1], rr[i], rr[i + 1], R_FUR, bias, ao=False, seed=seed + i)
    for (ii, off, rxs, rys, bi) in ((2, 0.45, 1.0, 0.75, 0.7), (6, 0.5, 0.8, 0.5, 0.5), (4, -0.55, 0.9, 0.5, -0.9)):
        tx, ty = bez_t(p0, c1, c2, p3, ii / float(N))
        nx, ny = -ty, tx
        if ny > 0:
            nx, ny = -nx, -ny
        ellipse(b, pts[ii][0] + nx * rr[ii] * off, pts[ii][1] + ny * rr[ii] * off, rr[ii] * rxs * 1.2, rr[ii] * rys, math.atan2(ty, tx), R_FUR, bias + bi, seed=seed + 60 + ii)
    # musculature: fibre bands, a lit ridge on top, a shadowed throat crease
    for k in range(N * 4 + 1):
        f = k / float(N * 4)
        x, y = bez(p0, c1, c2, p3, f)
        tx, ty = bez_t(p0, c1, c2, p3, f)
        nx, ny = -ty, tx
        if ny > 0:
            nx, ny = -nx, -ny                                # normal points up
        r = r0 + (r1 - r0) * f
        for off, dt in ((0.62, 1.0), (0.2, -1.1), (-0.5, -1.3)):
            if (k + int(off * 10)) % 4 == 0:
                continue
            xx, yy = int(x + nx * r * off), int(y + ny * r * off)
            cell = b.get(xx, yy)
            if cell and cell[0] == R_FUR:
                b.put(xx, yy, R_FUR, cell[1] + dt)
    edge = []
    for i in range(1, N, 2):
        tx, ty = bez_t(p0, c1, c2, p3, i / float(N))
        nx, ny = -ty, tx
        if ny > 0:
            nx, ny = -nx, -ny
        edge.append((pts[i][0] + nx * (rr[i] - 1.5), pts[i][1] + ny * (rr[i] - 1.5)))
    if len(edge) > 1:
        tufts(b, edge, mane_n, 8, mane_dir, R_FUR, -0.5, seed + 90)
    return pts, rr


def serpent_tail(b, base, frame, bob):
    p = frame * math.pi / 2
    x, y = base
    a = math.pi + 0.55
    pts = []
    N = 15
    for i in range(N):
        pts.append((x, y, a))
        a += 0.10 + 0.085 * math.sin(p - i * 0.45) + (0.035 if i > 9 else 0)
        x += math.cos(a) * 4.6
        y += math.sin(a) * 4.6
    for i in range(N - 1):
        r0 = max(2.0, 6.8 - i * 0.32)
        r1 = max(2.0, 6.8 - (i + 1) * 0.32)
        capsule(b, pts[i][:2], pts[i + 1][:2], r0, r1, R_FUR, 0.0 + (0.9 if i % 2 else -0.3), fur=False, seed=i)
        if i % 2 == 0:
            ca, sa = math.cos(pts[i][2]), math.sin(pts[i][2])
            b.put(int(pts[i][0] - sa * (r0 - 1.5)), int(pts[i][1] + ca * (r0 - 1.5)), R_FIRE, 2 + (i + frame) % 2)
            if i > 1:
                spike(b, (pts[i][0] - 1.5, pts[i][1] - r0 + 1), (pts[i][0] + 1.5, pts[i][1] - r0 + 1), (pts[i][0] - 2.5, pts[i][1] - r0 - 3.5), R_HORN, 0.3)
    hx, hy, ha = pts[-1]
    ha += 0.15
    ca, sa = math.cos(ha), math.sin(ha)

    def T(lx, ly):
        return (hx + lx * ca - ly * sa, hy + lx * sa + ly * ca)

    open_ = 0.25 + 0.2 * math.sin(p + 1)
    for sgn in (1, -1):
        a0 = T(4, 0.5 * sgn)
        tp = T(10, 2.3 * sgn + sgn * open_ * 3)
        capsule(b, a0, tp, 2.2, 1.0, R_FUR, 0.4 if sgn < 0 else -0.2, fur=False)
    capsule(b, T(-1, 0), T(5.5, 0), 3.8, 2.6, R_FUR, 0.3, fur=False)
    spike(b, T(4.5, 1.2), T(5.8, 1.2), T(5.0, 4.2), R_BONE, 0.8)
    spike(b, T(7.5, 1.0), T(8.8, 1.0), T(8.2, 3.8), R_BONE, 0.8)
    ex, ey = T(2.2, -1.0)
    b.put(int(ex), int(ey), R_EYE, 4)
    b.put(int(ex) - 1, int(ey), R_EYE, 2)
    b.src.append((ex, ey, 5, 2))
    spike(b, T(-1, -2.5), T(1, -2.5), T(-3, -7), R_FUR, 0.4)
    b.src.append((hx, hy, 8, 1))


def paint_torso(b, bob, frame):
    ellipse(b, 80, 104 + bob, 31, 31, -0.15, R_FUR, 0.0, seed=11)
    capsule(b, (80, 100 + bob), (114, 101 + bob), 27, 23.5, R_FUR, 0.0, seed=12)       # waisted barrel
    capsule(b, (114, 101 + bob), (150, 98 + bob), 23.5, 28, R_FUR, 0.0, seed=14)
    ellipse(b, 150, 108 + bob, 31, 35, 0.2, R_FUR, 0.1, seed=13)                      # deep chest
    ellipse(b, 138, 96 + bob, 13, 20, -0.45, R_FUR, 0.5, seed=15)                      # scapula / shoulder muscle
    ellipse(b, 168, 118 + bob, 12, 16, 0.3, R_FUR, 0.3, seed=16)                       # pectoral
    ellipse(b, 74, 108 + bob, 17, 22, -0.2, R_FUR, 0.4, seed=17)                       # haunch muscle
    for i in range(5):
        x0 = 100 + i * 9
        for k in range(14):
            xx, yy = x0 + k * 0.35, 96 + bob + k * 1.4 + (i % 2)
            cell = b.get(int(xx), int(yy))
            if cell and cell[0] == R_FUR:
                b.put(int(xx), int(yy), R_FUR, cell[1] - 1.5)
    for (cx, cy, r0, a0, a1) in ((148, 100 + bob, 14, -2.4, -0.2), (150, 100 + bob, 20, -2.2, -0.4), (78, 98 + bob, 14, -2.8, -0.9), (80, 100 + bob, 21, -3.0, -1.2)):
        for k in range(26):
            a = a0 + (a1 - a0) * k / 25.0
            xx, yy = cx + math.cos(a) * r0, cy + math.sin(a) * r0 * 0.9
            cell = b.get(int(xx), int(yy))
            if cell and cell[0] == R_FUR:
                b.put(int(xx), int(yy), R_FUR, cell[1] - 1.6)
                c2 = b.get(int(xx), int(yy) + 1)
                if c2 and c2[0] == R_FUR and k % 2:
                    b.put(int(xx), int(yy) + 1, R_FUR, c2[1] + 1)


def body_top(frame, bob):
    t = Buf(264, 184)
    paint_torso(t, bob, frame)
    tops = {}
    for x in range(264):
        for y in range(184):
            if t.cell[y * 264 + x]:
                tops[x] = y
                break
    return tops


def tufts(b, pts, n, length, dvec, ramp=R_FUR, bias=-0.4, seed=1):
    for i in range(n):
        f = i / float(max(1, n - 1))
        k = f * (len(pts) - 1)
        j = min(len(pts) - 2, int(k))
        x = pts[j][0] + (pts[j + 1][0] - pts[j][0]) * (k - j)
        y = pts[j][1] + (pts[j + 1][1] - pts[j][1]) * (k - j)
        ln = length * (0.6 + 0.8 * ((_hash(i, 3, seed) % 100) / 100.0))
        ang = math.atan2(dvec[1], dvec[0]) + ((_hash(i, 9, seed) % 100) / 100.0 - 0.5) * 0.7
        tx, ty = x + math.cos(ang) * ln, y + math.sin(ang) * ln
        spike(b, (x - 1.7, y - 0.9), (x + 1.7, y + 0.9), (tx, ty), ramp, bias)


def crack(b, pts, frame, seed):
    """Glowing hide cracks: a bright pulse travels along each crack and the hide next to it warms up."""
    p = frame * math.pi / 2
    for j in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[j], pts[j + 1]
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            f = i / float(n)
            x, y = int(round(x0 + (x1 - x0) * f)), int(round(y0 + (y1 - y0) * f))
            cell = b.get(x, y)
            if cell and cell[0] in (R_FUR, R_FURM, R_FURW) and (x, y) not in b.nogl:
                pulse = 0.5 + 0.5 * math.sin(p - (j * 0.9 + f * 0.9) - seed * 0.8)
                tone = 2 + int(pulse * 3.6) + (1 if _hash(x, y, seed) % 5 == 0 else 0)
                b.put(x, y, R_FIRE, min(7, tone))
                if pulse > 0.5:
                    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                        c2 = b.get(x + dx, y + dy)
                        if c2 and c2[0] in (R_FUR, R_FURM):
                            b.put(x + dx, y + dy, R_FURW, 2 + int((pulse - 0.5) * 4))


def plate(b, cx, cy, rx, ry, ang, bias, rivets=3):
    ellipse(b, cx, cy, rx, ry, ang, R_IRON, bias, fur=False, ao=True)
    ca, sa = math.cos(ang), math.sin(ang)
    for i in range(14):                                       # lit upper rim
        a = math.pi * (1.05 + 0.5 * i / 13.0)
        x = cx + rx * 0.95 * math.cos(a) * ca - ry * 0.95 * math.sin(a) * sa
        y = cy + rx * 0.95 * math.cos(a) * sa + ry * 0.95 * math.sin(a) * ca
        b.put(int(x), int(y), R_IRON, 7 if i % 2 else 6)
    for i in range(rivets):
        a = math.pi * (0.1 + 0.8 * i / max(1, rivets - 1))
        x = cx + rx * 0.62 * math.cos(a) * ca - ry * 0.62 * math.sin(a) * sa
        y = cy + rx * 0.62 * math.cos(a) * sa + ry * 0.62 * math.sin(a) * ca
        b.put(int(x), int(y), R_IRON, 7)
        b.put(int(x) + 1, int(y) + 1, R_IRON, 1)


def armour(b, bob, frame):
    # layered pauldron on the near shoulder: lowest plate first so the upper ones overlap it
    for (dx, dy, rx, ry, a, bi) in ((12, 22, 12.0, 7.5, -0.1, -0.4), (7, 11, 15.0, 9.5, -0.3, 0.0), (0, 0, 17.5, 11.0, -0.5, 0.5)):
        plate(b, 134 + dx, 96 + bob + dy, rx, ry, a, bi)
    spike(b, (124, 90 + bob), (132, 86 + bob), (121, 72 + bob), R_IRON, 1.0)
    spike(b, (134, 87 + bob), (142, 87 + bob), (140, 70 + bob), R_IRON, 0.6)
    # hip guard
    for (dx, dy, rx, ry, a, bi) in ((4, 12, 8.5, 5.5, 0.1, -0.4), (0, 0, 11.0, 7.5, -0.3, 0.4)):
        plate(b, 70 + dx, 98 + bob + dy, rx, ry, a, bi, 2)
    spike(b, (62, 92 + bob), (70, 89 + bob), (58, 76 + bob), R_IRON, 0.8)


# ------------------------------------------------------------------ scene
def boss_cerberus(frame, w=264, h=184):
    b = Buf(264, 184)
    p = frame * math.pi / 2
    GY = 170
    bob = (0, -2, 0, -2)[frame]
    S = 15.0

    def foot(base_x, ph):
        lift = 12.0 * max(0.0, math.sin(ph))
        return (base_x - S * math.cos(ph), GY - 5 - lift)
    fNF = foot(158, p)
    fFF = foot(138, p + math.pi)
    fNH = foot(86, p + math.pi)
    fFH = foot(62, p)
    tops = body_top(frame, bob)

    leg_hind(b, (64, 120 + bob), fFH, -1.7, frame, 21)
    leg_front(b, (138, 120 + bob), fFF, -1.7, frame, 31)
    serpent_tail(b, (52, 92 + bob), frame, bob)

    # --- tall flames behind the body, varied heights and leans
    for i, x in enumerate(range(50, 180, 9)):
        top = tops.get(x, 90) + 8 + bob * 0
        hgt = 26 + 12 * math.sin(i * 1.3) + 7 * math.sin(p + i * 1.7) + (12 if 5 < i < 11 else 0) + (_hash(i, 2, 5) % 12)
        flame2(b, x, top, hgt, 4.8 + (_hash(i, 4, 5) % 3) * 0.6, -7 - 4 * math.sin(i * 0.9 + p), 3.0, p + i * 0.9, heat=0.8, seed=100 + i, src=False)
    paint_torso(b, bob, frame)
    armour(b, bob, frame)
    tufts(b, [(70, 133 + bob), (100, 128 + bob), (130, 128 + bob), (156, 134 + bob)], 9, 6, (0.2, 1.0), R_FUR, -1.0, 4)
    tufts(b, [(166, 118 + bob), (176, 128 + bob), (170, 140 + bob)], 5, 7, (0.5, 0.9), R_FUR, -0.5, 6)
    leg_hind(b, (84, 122 + bob), fNH, 0.0, frame, 41)

    # --- three heads: U roars (high), C sniffs (middle, lowered), L snarls (low, lunging)
    hu = (194 + 3 * math.sin(p + 1.0), 38 + bob + 3 * math.sin(p + 2.5))
    hc = (227 + 2.5 * math.sin(p + 0.3), 96 + bob + 4 * math.sin(p))
    hl = (222 + 4 * math.sin(p + 3.0), 140 + bob + 2 * math.sin(p + 4.0))
    ang_u = -0.62 + 0.07 * math.sin(p + 2.0)
    ang_c = 0.55 + 0.12 * math.sin(p)
    ang_l = 0.16 + 0.07 * math.sin(p + 4.0)
    jaw_u = (0.78, 0.98, 0.70, 0.88)[frame]
    jaw_c = (0.04, 0.12, 0.04, 0.10)[frame]
    jaw_l = (0.34, 0.50, 0.40, 0.26)[frame]
    dr_u = (6, 10, 14, -17)[frame]
    dr_l = (4, 8, 12, -15)[frame]

    # U group (drawn first: furthest back)
    eu = hpt(hu[0], hu[1], 1.85, ang_u, -7.5, 2.0)
    for i in range(4):
        fx = 150 + i * 10
        flame2(b, fx, 80 - i * 9 + bob, 22 + 7 * math.sin(p + i * 1.4) + (i % 2) * 6, 3.8, -6.5, 2.2, p + i * 1.1, heat=0.85, seed=300 + i, src=False)
    t = Buf(264, 184)
    nuc = ((148, 90 + bob), (166, 70 + bob), (168, 52 + bob), eu)
    neck(t, nuc[0], nuc[1], nuc[2], nuc[3], 10.5, 8.5, -0.3, 61)
    cu = bez(*nuc, 0.46)
    ru = collar2(t, cu, bez_t(*nuc, 0.46), 9.5, 1.0)
    head(t, hu[0], hu[1], 1.85, ang_u, jaw_u, 71, frame, tongue=0.5, mood='roar', drool=dr_u)
    layer(b, t)

    # C group
    ec = hpt(hc[0], hc[1], 1.75, ang_c, -7.5, 1.0)
    t = Buf(264, 184)
    ncc = ((156, 92 + bob), (178, 90 + bob), (194, 92 + bob + 4 * math.sin(p)), ec)
    neck(t, ncc[0], ncc[1], ncc[2], ncc[3], 11.5, 9.0, 0.0, 62, mane_dir=(-0.4, -0.9))
    cc = bez(*ncc, 0.5)
    rc = collar2(t, cc, bez_t(*ncc, 0.5), 10.0, 1.0)
    head(t, hc[0], hc[1], 1.75, ang_c, jaw_c, 72, frame, tongue=0.4, mood='sniff', scar_on=True)
    layer(b, t)

    # near front leg and shoulder sit between the necks and the low head
    leg_front(b, (156, 122 + bob), fNF, 0.0, frame, 51)

    # L group (front-most)
    el = hpt(hl[0], hl[1], 1.55, ang_l, -7.5, 1.0)
    t = Buf(264, 184)
    nl = ((163, 118 + bob), (184, 126 + bob), (196, 134 + bob), el)
    neck(t, nl[0], nl[1], nl[2], nl[3], 10.0, 8.0, -0.2, 63, mane_dir=(-0.3, -1.0), mane_n=5)
    cl = bez(*nl, 0.55)
    rl = collar2(t, cl, bez_t(*nl, 0.55), 8.8, 0.95)
    head(t, hl[0], hl[1], 1.55, ang_l, jaw_l, 73, frame, tongue=0.8, mood='snarl', drool=dr_l)
    layer(b, t)

    # --- heavy chains: swing with the stride, linking the collars and dangling a broken manacle
    sw = math.sin(p)
    chain2(b, ru, (cc[0] - 1, cc[1] - 7), 5 + sw, 2 * sw, 1.0)
    chain2(b, rc, (cl[0] - 1, cl[1] - 6), 5 - sw, -2 * sw, 1.0)
    endp = chain2(b, rl, (rl[0] - 7 + 3 * math.sin(p + 2), rl[1] + 21), 4, 3 * math.sin(p + 1), 1.0)
    ring(b, endp[0], endp[1] + 3, 5.2, 4.6, 0.3, R_IRON, 0.5, 0.58)         # open shackle cuff

    # --- front flames, forked and layered
    for i, x in enumerate(range(56, 172, 12)):
        top = tops.get(x, 90)
        hg = 15 + 9 * math.sin(i * 1.9 + p) + (_hash(i, 8, 5) % 10)
        flame2(b, x + 1, top + 4, hg, 3.4, -4 - 2.5 * math.sin(i + p), 2.0, p + i * 1.3, heat=1.0, seed=500 + i)
    flame2(b, 54, 82 + bob, 20, 4.5, -6, 2.4, p + 1, heat=0.95, seed=700)
    for i, x in enumerate(range(60, 152, 10)):                # chunky bone dorsal plates, in front of the fire
        top = tops.get(x, 90) + 3
        spike(b, (x - 3.5, top + 4), (x + 3.5, top + 4), (x - 4 - (i % 2) * 2, top - 7 - (i % 3) * 3 - (3 if i == 5 else 0)), R_HORN, 0.4, ao=True)

    # --- sparks over the whole beast and embers on the ground
    spots = [(x, tops.get(x, 90) - 12) for x in range(50, 176, 6)] + [(165 + i * 7, 60 - i * 5) for i in range(5)]
    embers(b, spots, frame, 30, 9)
    for i in range(16):
        gx = 22 + (_hash(i, 5, 3) % 200)
        gy = GY + 1 + (_hash(i, 6, 3) % 3)
        if (i + frame) % 3 == 0:
            b.put(gx, gy, R_FIRE, 3)
            b.put(gx + 1, gy, R_FIRE, 2)
    b.src += [(60, GY + 6, 16, 1), (110, GY + 6, 16, 1), (150, GY + 6, 16, 1)]
    for i in range(0, 98, 14):           # spine glow: the hide under the fire is lit warm
        b.src.append((52 + i, tops.get(52 + i, 90) + 1, 9, 1))

    # --- glow: fire is a second light source recolouring nearby hide
    lvl = [0] * (b.w * b.h)
    for (sx, sy, sr, cap) in b.src:
        for y in range(max(0, int(sy - sr)), min(b.h, int(sy + sr) + 1)):
            for x in range(max(0, int(sx - sr)), min(b.w, int(sx + sr) + 1)):
                d = math.hypot(x - sx, y - sy) / sr
                lv = 2 if d < 0.33 else (1 if d < 0.8 else 0)
                lv = min(lv, cap)
                if lv > lvl[y * b.w + x]:
                    lvl[y * b.w + x] = lv
    for i, c in enumerate(b.cell):
        if c and c[0] in GLOWABLE and lvl[i]:
            b.cell[i] = (GLOWABLE[c[0]][lvl[i]], c[1])
    bz = bob
    crack(b, [(70, 92 + bz), (76, 98 + bz), (74, 106 + bz), (82, 112 + bz)], frame, 1)
    crack(b, [(90, 88 + bz), (97, 92 + bz), (104, 90 + bz), (110, 96 + bz)], frame, 2)
    crack(b, [(138, 92 + bz), (144, 100 + bz), (140, 108 + bz), (148, 116 + bz), (146, 122 + bz)], frame, 3)
    crack(b, [(166, 98 + bz), (172, 104 + bz), (180, 102 + bz)], frame, 4)
    crack(b, [(120, 100 + bz), (126, 106 + bz), (124, 112 + bz)], frame, 5)
    crack(b, [(100, 112 + bz), (108, 118 + bz), (116, 116 + bz), (122, 124 + bz)], frame, 6)
    # battle scars: claw rakes, a stitched gash, bite marks
    for k in range(3):
        scar(b, (112 + k * 4, 84 + k * 1 + bz), (124 + k * 4, 104 + k * 1 + bz), 20 + k, ticks=False)
    scar(b, (88, 108 + bz), (104, 122 + bz), 30)
    scar(b, (60, 112 + bz), (72, 124 + bz), 31)
    scar(b, (168, 104 + bz), (176, 116 + bz), 32, ticks=False)

    # --- assemble with a selective outline
    out = Canvas(w, h)
    ox = max(0, (w - 264) // 2)
    for y in range(min(h, 184)):
        for x in range(min(w, 264)):
            c = b.cell[y * 264 + x]
            if c:
                out.px[y * w + x + ox] = RAMPS[c[0]][c[1]] + (255,)
    src = list(out.px)
    for y in range(h):
        for x in range(w):
            if src[y * w + x][3] == 0 and x < 264 and y < 184:
                best = None
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    c = b.get(x + dx, y + dy)
                    if c and c[0] != R_FIRE:
                        if best is None or c[1] < best[1]:
                            best = c
                if best:
                    rid = best[0]
                    if rid in (R_FURM, R_FURW):
                        rid = R_FURW if rid == R_FURW else R_FURM
                    if rid in (R_BONE, R_MOUTH, R_TONGUE, R_EYE, R_HORN, R_SCAR):
                        rid = R_FUR
                    out.px[y * w + x + ox] = RAMPS[rid][0] + (255,)
    return out
