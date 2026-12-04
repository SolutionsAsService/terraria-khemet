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
RAMPS = [FUR, FURM, FURW, IRON, IRONW, BONE, FIRE, MOUTH, TONGUE, EYE]
R_FUR, R_FURM, R_FURW, R_IRON, R_IRONW, R_BONE, R_FIRE, R_MOUTH, R_TONGUE, R_EYE = range(10)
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


# ------------------------------------------------------------------ parts
def chain(b, p0, p1, sag, ph):
    n = max(2, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 3.2))
    for i in range(n + 1):
        f = i / float(n)
        x = p0[0] + (p1[0] - p0[0]) * f + math.sin(ph) * 1.0 * math.sin(f * math.pi)
        y = p0[1] + (p1[1] - p0[1]) * f + sag * math.sin(f * math.pi)
        x, y = int(round(x)), int(round(y))
        if i % 2 == 0:
            for dx in range(-1, 2):
                b.put(x + dx, y, R_IRON, 4 if dx else 6)
                b.put(x + dx, y + 1, R_IRON, 2)
            b.put(x, y, R_IRON, 1)
            b.put(x - 1, y, R_IRON, 5)
        else:
            for dy in range(-1, 2):
                b.put(x, y + dy, R_IRON, 5 if dy < 1 else 3)
                b.put(x + 1, y + dy, R_IRON, 2)
            b.put(x, y, R_IRON, 6)


def collar(b, c, n, rad, size=1.0, ph=0):
    """Iron collar across a neck at centre c with unit axis n, with studs and spikes."""
    ax, ay = -n[1], n[0]       # across the neck
    p0 = (c[0] + ax * (rad), c[1] + ay * (rad))
    p1 = (c[0] - ax * (rad + 1.2), c[1] - ay * (rad + 1.2))
    capsule(b, p0, p1, 4.4 * size, 4.4 * size, R_IRON, 0.5, fur=False, ao=True)
    capsule(b, (p0[0] - n[0] * 1.2, p0[1] - n[1] * 1.2), (p1[0] - n[0] * 1.2, p1[1] - n[1] * 1.2), 0.9, 0.9, R_IRON, -1.5, fur=False, ao=False)
    for k in (-1, 0, 1):
        sx, sy = c[0] + ax * k * rad * 0.62, c[1] + ay * k * rad * 0.62
        b.put(int(sx), int(sy), R_IRON, 7)
        b.put(int(sx) + 1, int(sy), R_IRON, 3)
    # two big spikes at the rims of the collar, pointing outward
    for sgn in (1, -1):
        bx, by = c[0] + ax * sgn * (rad + 1.5), c[1] + ay * sgn * (rad + 1.5)
        tip = (bx + ax * sgn * 4.5 * size - n[0] * 1.5, by + ay * sgn * 6.5 * size - n[1] * 1.5)
        spike(b, (bx - n[0] * 2.2, by - n[1] * 2.2), (bx + n[0] * 2.2, by + n[1] * 2.2), tip, R_IRON, 0.8)


def paw(b, fx, fy, planted, bias, frame):
    capsule(b, (fx - 6, fy - 4.5), (fx + 5, fy - 3.2), 4.6, 4.0, R_FUR, bias, seed=7)
    capsule(b, (fx + 3, fy - 2.5), (fx + 8, fy - 1.8), 2.6, 2.2, R_FUR, bias - 0.3, ao=False, seed=8)
    for i, (dx, dy) in enumerate(((10, -4), (10.5, -1.5), (9, 1.2))):
        spike(b, (fx + dx - 2.3, fy + dy - 1.0), (fx + dx - 1.8, fy + dy + 1.4), (fx + dx + 3.6, fy + dy + 1.6 + i * 0.3), R_BONE, 0.0)
    for i in range(7):                      # ember toe pads along the sole
        if (i + frame) % 3:
            b.put(int(fx - 4 + i * 1.6), int(fy + 2), R_FIRE, 3 if planted else 2)
    b.src.append((fx + 1, fy + 3, 11, 2))


def leg_front(b, sh, foot, bias, frame, seed):
    wr = (foot[0] - 2, foot[1] - 19)
    el = ik(sh, wr, 25, 27, -1)
    capsule(b, sh, el, 12.5, 9.0, R_FUR, bias, seed=seed)
    capsule(b, el, wr, 8.8, 6.2, R_FUR, bias, seed=seed + 1)
    capsule(b, wr, (foot[0] + 1, foot[1] - 5), 6.0, 5.4, R_FUR, bias, seed=seed + 2)
    # spiked iron bracer on the forearm
    mx, my = (el[0] * 0.45 + wr[0] * 0.55), (el[1] * 0.45 + wr[1] * 0.55)
    capsule(b, (mx - 5.5, my - 0.5), (mx + 5.5, my + 1.5), 1.8, 1.8, R_IRON, bias * 0.6, fur=False)
    spike(b, (mx - 3.5, my - 1.5), (mx - 0.5, my - 1.5), (mx - 3.5 - 3.6, my - 5.4), R_IRON, 0.5)
    paw(b, foot[0], foot[1], foot[1] > 166, bias, frame)


def leg_hind(b, hip, foot, bias, frame, seed):
    hk = (foot[0] - 6, foot[1] - 18)
    kn = ik(hip, hk, 28, 27, 1)
    capsule(b, hip, kn, 14.0, 9.0, R_FUR, bias, seed=seed)
    capsule(b, kn, hk, 8.5, 5.6, R_FUR, bias, seed=seed + 1)
    capsule(b, hk, (foot[0] + 1, foot[1] - 5), 5.2, 5.0, R_FUR, bias, seed=seed + 2)
    spike(b, (hk[0] - 3, hk[1] - 2), (hk[0] - 3, hk[1] + 3), (hk[0] - 9, hk[1] + 4), R_BONE, -0.5)   # dew-spur
    paw(b, foot[0], foot[1], foot[1] > 166, bias, frame)


def head(b, cx, cy, s, ang, jaw, seed, frame, tongue=0.0, scar=True):
    ca, sa = math.cos(ang), math.sin(ang)

    def T(lx, ly):
        return (cx + s * (lx * ca - ly * sa), cy + s * (lx * sa + ly * ca))

    def Tj(lx, ly):
        hx, hy = -1.0, 4.0
        dx, dy = lx - hx, ly - hy
        cj, sj = math.cos(jaw), math.sin(jaw)
        return T(hx + dx * cj - dy * sj, hy + dx * sj + dy * cj)

    # back ear and back mane
    spike(b, T(-3.2, -6.5), T(0.8, -7.0), T(-0.5, -15.5), R_FUR, -1.4)
    for i, (lx, ly, tx, ty) in enumerate(((-7, -2, -15, -7), (-8, 2, -17, 0), (-6, 5, -14, 8), (-5, -5, -12, -12))):
        spike(b, T(lx, ly - 2.2), T(lx, ly + 2.2), T(tx, ty), R_FUR, -0.6 - 0.2 * i)
    # mouth interior
    if jaw > 0.10:
        tipu, tipj = T(15.2, 4.2), Tj(15.5, 4.4)
        poly = [T(-1.5, 2.2), tipu, tipj, Tj(-1.5, 3.2)]
        hx, hy = T(-1.0, 3.5)
        for (x, y) in art._mask(poly):
            dd = math.hypot(x - hx, y - hy) / (17.0 * s)
            b.put(x, y, R_MOUTH, 0.4 + dd * 4.8)
        if tongue >= 0:
            capsule(b, Tj(1.5, 4.6 - 0.5), Tj(11.5 + tongue * 7, 4.6 + tongue * 1.2), 1.7 * s, 1.5 * s, R_TONGUE, 0.2, fur=False, ao=False)
    # lower jaw
    capsule(b, Tj(1.5, 6.4), Tj(15.0, 6.8), 3.1 * s, 2.3 * s, R_FUR, -0.2, seed=seed + 3)
    for lx, ln in ((7.5, 3.0), (11.5, 4.4), (14.8, 2.8)):
        a0, a1, tp = Tj(lx - 1.0, 4.4), Tj(lx + 1.0, 4.4), Tj(lx + 0.5, 4.4 - ln)
        spike(b, a0, a1, tp, R_BONE, 0.6)
    spike(b, Tj(11, 8.5), Tj(15, 8.7), Tj(12.5, 12.5), R_FUR, -0.5)       # chin tuft
    # ears' front pair, skull
    capsule(b, T(-6.0, -1.0), T(2.0, -1.4), 8.4 * s, 7.6 * s, R_FUR, 0.0, seed=seed)
    capsule(b, T(0.5, -0.6), T(16.0, 1.3), 5.4 * s, 3.7 * s, R_FUR, 0.2, seed=seed + 1)
    ellipse(b, *T(-2.0, 3.2), 5.0 * s, 4.2 * s, ang, R_FUR, -0.4, seed=seed + 2)
    spike(b, T(-5.8, -6.8), T(-1.6, -7.6), T(-7.5, -16.5), R_FUR, 0.2)
    spike(b, T(-5.0, -6.2), T(-2.6, -6.8), T(-7.0, -13.5), R_FURW, -0.6)
    # lip, fangs
    capsule(b, T(1.5, 4.9), T(15.0, 4.7), 0.9 * s, 0.8 * s, R_MOUTH, 0.0, fur=False, ao=False)
    for lx, ln in ((4.2, 3.0), (8.4, 6.4), (12.6, 4.6)):
        spike(b, T(lx - 1.2, 4.6), T(lx + 1.2, 4.6), T(lx + 0.5, 4.6 + ln), R_BONE, 0.9)
    # snarl wrinkles
    for k in range(3):
        a = T(9.5 + k * 1.7, -2.6 + k * 0.4)
        c2 = T(10.5 + k * 1.7, -0.1 + k * 0.3)
        for i in range(4):
            f = i / 3.0
            b.put(int(a[0] + (c2[0] - a[0]) * f), int(a[1] + (c2[1] - a[1]) * f), R_FUR, 0)
    # scars
    if scar:
        a, c2 = T(5.5, -5.0), T(9.5, 1.5)
        for i in range(8):
            f = i / 7.0
            x, y = int(a[0] + (c2[0] - a[0]) * f), int(a[1] + (c2[1] - a[1]) * f)
            b.put(x, y, R_FURW, 4)
            b.put(x - 1, y, R_FUR, 0)
    # nose
    nx, ny = T(17.2, 0.2)
    ellipse(b, nx, ny, 2.5 * s, 2.2 * s, ang, R_FUR, -2.2, fur=False, ao=False)
    sx, sy = T(16.4, -0.9)
    b.put(int(sx), int(sy), R_BONE, 5)
    # eye
    ex, ey = T(5.0, -2.6)
    ex, ey = int(round(ex)), int(round(ey))
    wdt = 2 if s < 1.1 else 3
    for i in range(-wdt, wdt + 1):
        yy = ey + (1 if i <= -wdt + 0 else 0) - (1 if i >= wdt else 0) * 0
        b.put(ex + i, ey + (1 if i < 0 and abs(i) >= wdt else 0), R_EYE, 2 if abs(i) == wdt else (3 if abs(i) == 1 or abs(i) == wdt - 1 else 4))
    b.put(ex, ey + 1, R_EYE, 1)
    b.put(ex + 1, ey + 1, R_EYE, 1)
    b.src.append((ex, ey, 5.5 * s, 2))
    # brow ridge over the eye (angry slant)
    capsule(b, T(1.0, -4.9), T(9.0, -2.9), 1.9 * s, 1.3 * s, R_FUR, -1.6, fur=False, ao=False)
    b.put(ex - wdt, ey - 1, R_FUR, 0)
    # mouth glow
    if jaw > 0.3:
        mx, my = T(8, 5.5)
        b.src.append((mx, my, 7 * s, 2))


def serpent_tail(b, base, frame, bob):
    p = frame * math.pi / 2
    x, y = base
    a = math.pi + 0.55
    pts = []
    N = 15
    for i in range(N):
        pts.append((x, y, a))
        a += 0.10 + 0.075 * math.sin(p - i * 0.45) + (0.035 if i > 9 else 0)
        x += math.cos(a) * 4.6
        y += math.sin(a) * 4.6
    for i in range(N - 1):
        r0 = 6.4 - i * 0.30
        r1 = 6.4 - (i + 1) * 0.30
        r0, r1 = max(2.0, r0), max(2.0, r1)
        capsule(b, pts[i][:2], pts[i + 1][:2], r0, r1, R_FUR, 0.0 + (0.9 if i % 2 else -0.3), fur=False, seed=i)
        if i % 2 == 0:           # ember scale lines
            ca, sa = math.cos(pts[i][2]), math.sin(pts[i][2])
            b.put(int(pts[i][0] - sa * (r0 - 1.5)), int(pts[i][1] + ca * (r0 - 1.5)), R_FIRE, 2)
    hx, hy, ha = pts[-1]
    ha += 0.15
    # snake head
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
    # frill spikes
    spike(b, T(-1, -2.5), T(1, -2.5), T(-3, -7), R_FUR, 0.4)
    b.src.append((hx, hy, 8, 1))


def paint_torso(b, bob, frame):
    ellipse(b, 80, 104 + bob, 31, 31, -0.15, R_FUR, 0.0, seed=11)            # haunch mass
    capsule(b, (80, 100 + bob), (150, 98 + bob), 27, 28, R_FUR, 0.0, seed=12)   # barrel
    ellipse(b, 150, 106 + bob, 32, 33, 0.2, R_FUR, 0.1, seed=13)             # chest and shoulder
    # belly tuck is shaped by the legs; ribs drawn as dark striations below
    for i in range(5):
        x0 = 100 + i * 9
        for k in range(14):
            xx, yy = x0 + k * 0.35, 96 + bob + k * 1.4 + (i % 2)
            cell = b.get(int(xx), int(yy))
            if cell and cell[0] == R_FUR:
                b.put(int(xx), int(yy), R_FUR, cell[1] - 1.5)
    # shoulder / haunch muscle striation arcs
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
    for j in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[j], pts[j + 1]
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n + 1):
            f = i / float(n)
            x, y = int(round(x0 + (x1 - x0) * f)), int(round(y0 + (y1 - y0) * f))
            cell = b.get(x, y)
            if cell and cell[0] in (R_FUR, R_FURM, R_FURW) and (x, y) not in b.nogl:
                tone = 2 + (1 if (_hash(x, y, seed) % 3 == 0) else 0) + (1 if (frame + j) % 2 else 0)
                b.put(x, y, R_FIRE, tone)


# ------------------------------------------------------------------ scene
def boss_cerberus(frame, w=264, h=184):
    b = Buf(264, 184)
    p = frame * math.pi / 2
    GY = 170
    bob = (0, -1, 0, -1)[frame]
    S = 13.0
    # gait: far front + near hind in phase, near front + far hind opposite
    def foot(base_x, ph):
        lift = 9.0 * max(0.0, math.sin(ph))
        return (base_x - S * math.cos(ph), GY - 5 - lift)
    fNF = foot(158, p)
    fFF = foot(138, p + math.pi)
    fNH = foot(86, p + math.pi)
    fFH = foot(62, p)
    tops = body_top(frame, bob)

    # --- far legs
    leg_hind(b, (64, 120 + bob), fFH, -1.7, frame, 21)
    leg_front(b, (138, 120 + bob), fFF, -1.7, frame, 31)
    # --- tail
    serpent_tail(b, (52, 92 + bob), frame, bob)
    # --- back mane flames (behind the body)
    flames_back = []
    for i, x in enumerate(range(52, 176, 9)):
        top = tops.get(x, 90) + 7
        hgt = 26 + 9 * math.sin(i * 1.3) + 5 * math.sin(p + i * 1.7) + (10 if 8 < i < 13 else 0)
        flames_back.append((x, top, hgt))
        fire_flame(b, x, top, hgt, 5.2, -6 - 3 * math.sin(i * 0.9 + p), 2.6, p * 1.0 + i * 0.9, heat=0.78, src=False)
    # --- body
    paint_torso(b, bob, frame)
    # underside fur
    tufts(b, [(70, 133 + bob), (100, 128 + bob), (130, 128 + bob), (156, 134 + bob)], 9, 6, (0.2, 1.0), R_FUR, -1.0, 4)
    tufts(b, [(166, 118 + bob), (176, 128 + bob), (170, 140 + bob)], 5, 7, (0.5, 0.9), R_FUR, -0.5, 6)
    # --- near legs
    leg_hind(b, (84, 122 + bob), fNH, 0.0, frame, 41)
    leg_front(b, (156, 122 + bob), fNF, 0.0, frame, 51)

    # --- necks and heads (back to front): upper-back head U, centre head C, low head L
    pu = 0.04 * math.sin(p + 2.0)
    pc = 0.05 * math.sin(p)
    pl = 0.05 * math.sin(p + 4.0)
    jaw_u = (0.62, 0.38, 0.18, 0.50)[frame]
    jaw_c = (0.22, 0.55, 0.88, 0.45)[frame]
    jaw_l = (0.30, 0.82, 0.40, 0.14)[frame]
    # U
    hu = (198 + 2 * math.sin(p + 1), 30 + bob + 2 * math.sin(p + 2.5))
    capsule(b, (150, 84 + bob), (hu[0] - 4, hu[1] + 4), 11, 8, R_FUR, -0.3, seed=61)
    tufts(b, [(156, 76 + bob), (172, 56 + bob), (190, 40 + bob)], 6, 7, (-0.7, -0.7), R_FUR, -0.6, 8)
    head(b, hu[0], hu[1], 1.4, -0.42 + pu, jaw_u, 71, frame, tongue=0.2, scar=False)
    # C
    hc = (221 + 2 * math.sin(p + 0.5), 68 + bob + 2 * math.sin(p))
    capsule(b, (160, 92 + bob), (hc[0] - 6, hc[1] + 2), 13, 10, R_FUR, 0.0, seed=62)
    tufts(b, [(172, 70 + bob), (196, 60 + bob), (216, 56 + bob)], 6, 7, (-0.4, -0.9), R_FUR, -0.6, 9)
    head(b, hc[0], hc[1], 1.62, 0.10 + pc, jaw_c, 72, frame, tongue=0.4)
    # L
    hl = (225 + 2 * math.sin(p + 3), 121 + bob + 2 * math.sin(p + 4))
    capsule(b, (166, 116 + bob), (hl[0] - 6, hl[1] - 1), 11, 8.5, R_FUR, -0.3, seed=63)
    head(b, hl[0], hl[1], 1.3, 0.42 + pl, jaw_l, 73, frame, tongue=0.8)

    # --- collars and chains
    collar(b, (186, 82 + bob), (0.97, -0.25), 11.5, 1.0)
    collar(b, (174, 55 + bob), (0.62, -0.78), 8.5, 0.9)
    collar(b, (192, 119 + bob), (1.0, 0.02), 9.5, 0.95)
    chain(b, (188, 95 + bob), (192, 108 + bob), 3 + math.sin(p), p)
    chain(b, (178, 63 + bob), (186, 72 + bob), 4, p + 1)
    chain(b, (180, 128 + bob), (166, 138 + bob), 5 + math.sin(p + 2), p + 2)

    # --- front flames, spine spikes
    for i, x in enumerate(range(58, 172, 8)):
        top = tops.get(x, 90)
        fire_flame(b, x + 1, top + 3, 13 + 6 * math.sin(i * 1.9 + p), 3.2, -3.5 - 2 * math.sin(i + p), 1.8, p + i * 1.3, heat=1.0)
    for i, x in enumerate(range(66, 166, 14)):
        top = tops.get(x, 90) + 2
        spike(b, (x - 3, top + 3), (x + 3, top + 3), (x - 3.5, top - 11 - (i % 3) * 3), R_FUR, 0.8)
    # neck flames
    for i in range(5):
        fire_flame(b, 160 + i * 9, 76 - i * 6 + bob, 16 + 5 * math.sin(p + i), 3.5, -4, 2, p + i * 1.1, heat=0.9)
    # tail-base flame
    fire_flame(b, 54, 80 + bob, 14, 4, -5, 2, p + 1, heat=0.95)

    # --- ground embers and paw sparks
    for fx, fy in ((fNF, 0), (fFF, 1), (fNH, 2), (fFH, 3)):
        pass
    for i in range(16):
        gx = 22 + (_hash(i, 5, 3) % 200)
        gy = GY + 1 + (_hash(i, 6, 3) % 3)
        if (i + frame) % 3 == 0:
            b.put(gx, gy, R_FIRE, 3)
            b.put(gx + 1, gy, R_FIRE, 2)
    b.src += [(60, GY + 6, 16, 1), (110, GY + 6, 16, 1), (150, GY + 6, 16, 1)]
    # floating sparks
    for i in range(18):
        sx = 40 + (_hash(i, 1, 9) % 160)
        base = tops.get(sx, 80) - 18
        sy = base - ((frame * 6 + i * 11) % 36)
        if sy > 2 and (_hash(i, 2, 9) % 3):
            b.put(sx, sy, R_FIRE, 6 if i % 3 == 0 else 4)
            if i % 4 == 0:
                b.put(sx + 1, sy, R_FIRE, 3)
                b.put(sx, sy + 1, R_FIRE, 3)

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
    # glowing cracks in the hide
    bz = bob
    crack(b, [(70, 92 + bz), (76, 98 + bz), (74, 106 + bz), (82, 112 + bz)], frame, 1)
    crack(b, [(90, 88 + bz), (97, 92 + bz), (104, 90 + bz), (110, 96 + bz)], frame, 2)
    crack(b, [(138, 92 + bz), (144, 100 + bz), (140, 108 + bz), (148, 116 + bz), (146, 122 + bz)], frame, 3)
    crack(b, [(166, 98 + bz), (172, 104 + bz), (180, 102 + bz)], frame, 4)
    crack(b, [(120, 100 + bz), (126, 106 + bz), (124, 112 + bz)], frame, 5)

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
                    if rid in (R_BONE, R_MOUTH, R_TONGUE, R_EYE):
                        rid = R_FUR
                    out.px[y * w + x + ox] = RAMPS[rid][0] + (255,)
    return out
