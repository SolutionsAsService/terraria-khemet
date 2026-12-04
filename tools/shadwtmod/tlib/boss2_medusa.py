"""boss2_medusa: Medusa redrawn at Calamity scale (gdada boss pass, 2026-12-04).

One z-buffered layer holds every part. Limbs, coils and hair snakes are stamped along paths with a cylinder normal (so every coil is round and lit),
flat parts are filled from a distance-field height map. Eight-tone ramps shift cool in shadow and warm in light; a second, cool light rims the lower right.
Glows are stepped (no semi-transparency). Four frames loop: the coil wave, the hair, the orb swirl and the torso sway are all periodic in the frame index.
"""
import math
import colorsys
from . import art
from .psprite import Canvas, CLEAR

N = 8
LV = (-0.50, -0.62, 0.60)
_l = math.sqrt(sum(v * v for v in LV))
LV = tuple(v / _l for v in LV)
RV = (0.75, 0.45, 0.20)
_r = math.sqrt(sum(v * v for v in RV))
RV = tuple(v / _r for v in RV)


def _hx(s):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def ramp8(base, cool=-0.05, warm=0.035, lo=0.26, hi=1.45, sat_lo=0.12, sat_hi=-0.28):
    """Eight tones from one colour: shadows drift cool and saturated, lights drift warm and pale."""
    r, g, b = [v / 255.0 for v in _hx(base)]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    out = []
    for i in range(N):
        t = i / (N - 1.0)
        k = (t - 0.4) / 0.6 if t >= 0.4 else (t - 0.4) / 0.4              # -1 deep .. 0 base .. +1 high
        hh = (h + (warm * k if k > 0 else cool * -k)) % 1.0
        ss = max(0.0, min(1.0, s + (sat_hi * k if k > 0 else sat_lo * -k)))
        vv = max(0.0, min(1.0, v * (1.0 + (hi - 1.0) * k if k > 0 else 1.0 + (1.0 - lo) * k)))
        rr, gg, bb = colorsys.hsv_to_rgb(hh, ss, vv)
        out.append((int(rr * 255), int(gg * 255), int(bb * 255), 255))
    return out


SCALE = ramp8("#3f8a3a", cool=-0.06, warm=0.04)
SCALE_B = ramp8("#2f7a4c", cool=-0.05, warm=0.03)
MARK = ramp8("#7a8a2a", cool=-0.06, warm=0.03)
BELLY = ramp8("#b8ae5e", cool=-0.07, warm=0.02, lo=0.34, hi=1.2)
SKIN = ramp8("#a8a870", cool=-0.07, warm=0.03, lo=0.32, hi=1.25)
BRONZE = ramp8("#96602c", cool=-0.06, warm=0.035)
GOLD = ramp8("#d0a030", cool=-0.05, warm=0.03, lo=0.3, hi=1.3)
OLIVE = ramp8("#6e8a2c", cool=-0.06, warm=0.03)
TEAL = ramp8("#2a8a78", cool=-0.05, warm=0.03)
GLOW = ramp8("#b8f040", cool=-0.03, warm=0.03, lo=0.35, hi=1.2)
ORB = ramp8("#44e07a", cool=-0.05, warm=0.04, lo=0.22, hi=1.3)
RIM = ramp8("#58d8c8", cool=-0.02, warm=0.02, lo=0.4, hi=1.15)
RED = ramp8("#c02a38", cool=-0.03, warm=0.02)
HAIR_A = ramp8("#3a8a44", cool=-0.06, warm=0.04)
HAIR_B = ramp8("#5e9a2e", cool=-0.06, warm=0.04)
HAIR_C = ramp8("#2c7f66", cool=-0.05, warm=0.04)
BONE = ramp8("#d8d0a0", cool=-0.06, warm=0.03, lo=0.34, hi=1.2)
EYEC = (250, 255, 120, 255)


def _hash(x, y, seed=1):
    return art._hash(x, y, seed)


class Layer:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.z = [-1e9] * (w * h)
        self.c = [None] * (w * h)
        self.glows = []

    def put(self, x, y, key, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = y * self.w + x
            if key >= self.z[i]:
                self.z[i] = key
                self.c[i] = col

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.c[y * self.w + x]
        return None


def light(n, rimk=1.0):
    d = n[0] * LV[0] + n[1] * LV[1] + n[2] * LV[2]
    rv = n[0] * RV[0] + n[1] * RV[1] + n[2] * RV[2]
    return 0.36 + 0.46 * d, (rv if n[2] < 0.78 else 0.0) * rimk


def tone(rp, t, rimv=0.0, rimk=0.0):
    i = max(0, min(N - 1, int(t * N)))
    if rimv > 0.84 and t < 0.5 and rimk:
        return RIM[min(5, 1 + int((rimv - 0.84) * 14))] if _hash(int(rimv * 997), i, 5) % 7 else rp[i]
    return rp[i]


# ----------------------------------------------------------------- stamped paths (coils, hair, limbs)
def stamp_path(L, pts, z, mat, rimk=1.0, zs=None, s0=0.0):
    """pts: list of (x, y, r) about one pixel apart. mat(s, u) -> (ramp, dt). The cross-section is a lit cylinder."""
    s = s0
    for k in range(len(pts)):
        x, y, r = pts[k]
        a, b = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1.0
        tx, ty = tx / ln, ty / ln
        px, py = -ty, tx
        if k:
            s += math.hypot(x - pts[k - 1][0], y - pts[k - 1][1])
        zz = z if zs is None else zs[k]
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
                n = (px * u, py * u, nz)
                t, rimv = light(n, rimk)
                rp, dt = mat(s + al, u)
                t += dt
                h = _hash(xx, yy, 3) % 100
                if h < 6:
                    t += 0.06
                elif h > 95:
                    t -= 0.06
                L.put(xx, yy, zz - 0.04 * abs(al) + nz * 0.01, tone(rp, t, rimv, rimk))


def interp(ctrl, step=0.9):
    """Densify a polyline of (x, y, r)."""
    out = []
    for i in range(len(ctrl) - 1):
        (x0, y0, r0), (x1, y1, r1) = ctrl[i], ctrl[i + 1]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for j in range(n):
            f = j / n
            out.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, r0 + (r1 - r0) * f))
    out.append(ctrl[-1])
    return out


def scale_mat(body, belly, mark, sp, bw, plate=1.5):
    def m(s, u):
        au = abs(u)
        if au < bw:
            pf = (s / (sp * plate) + 0.35 * u * u) % 1.0
            dt = -0.2 if pf < 0.16 else (0.07 if pf < 0.36 else 0.0)
            return belly, dt
        if au < bw + 0.1:
            return body, -0.22
        row = s / sp
        cb = int((u + 1.0) * 1.6)
        f = (row + 0.34 * au + (0.5 if cb % 2 else 0.0)) % 1.0
        idx = int(row + 0.34 * au + (0.5 if cb % 2 else 0.0))
        rp = mark if (idx + cb * 2) % 5 == 0 else body
        if f < 0.2:
            return rp, -0.2
        if f < 0.4:
            return rp, 0.09
        return rp, 0.0
    return m


def flat_mat(rp, dt=0.0):
    return lambda s, u: (rp, dt)


# ----------------------------------------------------------------- filled regions with a height-field normal
def poly_cells(pts):
    return art._mask(pts)


def ell_cells(cx, cy, rx, ry):
    out = set()
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0:
                out.add((x, y))
    return out


def dist_field(cells, cap):
    dist = {}
    fr = []
    for (x, y) in cells:
        if any((x + dx, y + dy) not in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            dist[(x, y)] = 1.0
            fr.append((x, y))
    nb = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.41), (-1, 1, 1.41), (1, -1, 1.41), (-1, -1, 1.41))
    while fr:
        nxt = []
        for (x, y) in fr:
            d0 = dist[(x, y)]
            if d0 >= cap:
                continue
            for dx, dy, w in nb:
                q = (x + dx, y + dy)
                if q in cells and dist.get(q, 1e9) > d0 + w:
                    dist[q] = d0 + w
                    nxt.append(q)
        fr = nxt
    return dist


def region(L, cells, rp, z, cap=6, tweak=None, rimk=1.0, bump=1.0):
    dist = dist_field(cells, cap)

    def hh(p):
        d = min(dist.get(p, 0.0), cap)
        return math.sin(d / cap * math.pi / 2)
    for (x, y) in cells:
        gx = hh((x + 1, y)) - hh((x - 1, y))
        gy = hh((x, y + 1)) - hh((x, y - 1))
        k = 1.6 * bump
        nx, ny, nz = -gx * k * cap / 3.0, -gy * k * cap / 3.0, 1.0
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        n = (nx / ln, ny / ln, nz / ln)
        t, rimv = light(n, rimk)
        col = None
        rpp = rp
        if tweak:
            r = tweak(x, y, t, dist.get((x, y), 1.0), n)
            if r is not None:
                if len(r) == 4:
                    col = r
                else:
                    rpp, t = r
        if col is None:
            h = _hash(x, y, 7) % 100
            if h < 5:
                t += 0.06
            elif h > 96:
                t -= 0.06
            col = tone(rpp, t, rimv, rimk)
        L.put(x, y, z, col)


def sphere(L, cx, cy, rx, ry, rp, z, tw=None, rimk=1.0):
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d2 = nx * nx + ny * ny
            if d2 <= 1.0:
                n = (nx, ny, math.sqrt(1 - d2))
                t, rimv = light(n, rimk)
                if tw:
                    t = tw(x, y, t, nx, ny)
                L.put(x, y, z, tone(rp, t, rimv, rimk))


def px(L, x, y, z, col):
    L.put(int(round(x)), int(round(y)), z, col)


# ----------------------------------------------------------------- the hair snake
def snake(L, x0, y0, ang, length, phase, amp, curl, r0, r1, hair, z, frame, freq=0.30, sp=3.0, tongue=3):
    a = ang
    x, y = x0, y0
    ctrl = [(x, y, r0)]
    n = int(length)
    for j in range(1, n + 1):
        f = j / float(n)
        a = ang + curl * f ** 1.4 + amp * math.sin(phase + j * freq + frame * math.pi / 2) * (0.3 + 0.7 * f)
        x += math.cos(a)
        y += math.sin(a)
        ctrl.append((x, y, r0 + (r1 - r0) * f))
    body = hair
    stamp_path(L, ctrl, z, scale_mat(body, BELLY, MARK, sp, 0.22, 1.2), 0.9)
    # head: a wedge wider at the jaw, snout narrowing, along the final direction
    tx, ty = math.cos(a), math.sin(a)
    qx, qy = -ty, tx
    hx, hy = ctrl[-1][0], ctrl[-1][1]
    hp = [(hx - tx * 1, hy - ty * 1, 3.4), (hx + tx * 2, hy + ty * 2, 4.2), (hx + tx * 4.5, hy + ty * 4.5, 3.4), (hx + tx * 7, hy + ty * 7, 2.4), (hx + tx * 9, hy + ty * 9, 1.6)]
    stamp_path(L, interp(hp, 0.7), z + 0.5, scale_mat(body, BELLY, MARK, 2.4, 0.0), 0.8)
    # eye (glowing), fangs, forked tongue
    side = -1 if qy < 0 else 1
    ex, ey = hx + tx * 3.2 + qx * side * 2.0, hy + ty * 3.2 + qy * side * 2.0
    px(L, ex, ey, z + 1, EYEC)
    L.glows.append((int(round(ex)), int(round(ey)), 1, EYEC))
    tipx, tipy = hx + tx * 9, hy + ty * 9
    for sd in (-1, 1):
        px(L, hx + tx * 7 + qx * sd * 1.6, hy + ty * 7 + qy * sd * 1.6, z + 1, BONE[7])
    ln = tongue + (2 if frame % 2 else 0)
    for k in range(1, ln + 1):
        px(L, tipx + tx * (k + 0.5), tipy + ty * (k + 0.5), z + 1, RED[4])
    fx, fy = tipx + tx * (ln + 0.5), tipy + ty * (ln + 0.5)
    px(L, fx + qx * 1.1 + tx, fy + qy * 1.1 + ty, z + 1, RED[5])
    px(L, fx - qx * 1.1 + tx, fy - qy * 1.1 + ty, z + 1, RED[5])
    return (hx, hy)


# ----------------------------------------------------------------- the boss
def boss_medusa(frame, w=190, h=230):
    f = frame % 4
    ph = f * math.pi / 2
    L = Layer(w, h)
    sway = [0, 3, 0, -3][f]
    bob = [0, 1, 2, 1][f]
    X0 = 84 + sway
    Y0 = 0 + bob
    HX = X0 + sway * 0.4          # the head follows a little later than the shoulders
    HY = 50 + bob

    # ---- the serpent tail: a wide, looping S whose phase runs with the frame; belly plates face front
    pts = []
    zs = []
    NS = 300
    for i in range(NS + 1):
        t = i / float(NS)
        th = 6.2 * t - ph
        ramp_in = min(1.0, t / 0.40)
        ramp_in = ramp_in * ramp_in * (3 - 2 * ramp_in)
        amp = 66.0 * ramp_in * (1.0 - 0.2 * t)
        bb = 20.0 * ramp_in
        x = X0 + 6 + amp * math.sin(th) + 3 * math.sin(th * 0.5) * ramp_in
        y = 108 + Y0 + 84 * t + bb * math.cos(th)
        r = 3.0 + 18.0 * (1 - t) ** 0.8
        pts.append((x, y, r))
        zs.append(20 + 16 * math.sin(th - 0.9))
    # even out the spacing
    dense = [pts[0]]
    dz = [zs[0]]
    for i in range(1, len(pts)):
        d = math.hypot(pts[i][0] - dense[-1][0], pts[i][1] - dense[-1][1])
        if d >= 0.85:
            dense.append(pts[i])
            dz.append(zs[i])
    dense.reverse()
    dz.reverse()
    stamp_path(L, dense, 0, scale_mat(SCALE, BELLY, MARK, 3.6, 0.30, 1.7), 1.0, zs=dz)
    # a second row of scale highlights along the back edge: the band of lighter belly plates reads through the rim
    # rattle at the end of the tail
    tip = dense[0]
    nxt = dense[min(12, len(dense) - 1)]
    tx, ty = tip[0] - nxt[0], tip[1] - nxt[1]
    ln = math.hypot(tx, ty) or 1.0
    tx, ty = tx / ln, ty / ln
    for k in range(5):
        cx_, cy_ = tip[0] + tx * (2.5 + k * 4.4), tip[1] + ty * (2.5 + k * 4.4)
        rr = 3.9 - k * 0.45
        sphere(L, cx_, cy_, rr * 1.15, rr, BRONZE if k % 2 == 0 else GOLD, 60 + k)
        px(L, cx_ - tx * 2, cy_ - ty * 2, 62 + k, BRONZE[0])
    # (k=4 bead glows)
    L.glows.append((int(tip[0] + tx * 20), int(tip[1] + ty * 20), 2, GLOW[6]))

    # ---- hair snakes behind the head
    base = [  # (angle deg, length, curl, phase, ramp, r0, z)
        (196, 60, -0.9, 0.0, HAIR_A, 4.0), (214, 74, -0.5, 1.3, HAIR_C, 4.2), (232, 78, -0.2, 2.6, HAIR_B, 4.2),
        (250, 72, 0.2, 3.9, HAIR_A, 4.0), (266, 84, 0.45, 5.1, HAIR_C, 4.3), (282, 70, 0.7, 0.7, HAIR_B, 4.0),
        (298, 66, 0.9, 2.1, HAIR_A, 3.9), (314, 56, 1.1, 3.3, HAIR_C, 3.8), (332, 46, 1.1, 4.7, HAIR_B, 3.6),
        (176, 52, -1.0, 1.9, HAIR_B, 3.8), (160, 58, -1.2, 3.1, HAIR_C, 3.8),
        (222, 50, -0.7, 4.2, HAIR_B, 3.6), (258, 56, 0.1, 0.4, HAIR_B, 3.5), (290, 50, 0.6, 5.6, HAIR_A, 3.5),
    ]
    for k, (ad, ln_, cu, phs, hp, r0) in enumerate(base):
        a = math.radians(ad)
        sx_ = HX + math.cos(a) * 9.5
        sy_ = HY - 12 + math.sin(a) * 11
        snake(L, sx_, sy_, a, ln_ * 0.78, phs, 0.30 + 0.05 * (k % 3), cu * 1.5, r0 * 1.3, 2.4, hp, 6 + (k % 5) * 0.8, f, freq=0.26 + 0.03 * (k % 4), sp=3.0 + (k % 2) * 0.4, tongue=3 + k % 2)
    # a few snakes draped in front of the shoulders
    for (ang_, ln_, cu, phs, hp, sxo, syo) in ():
        a = math.radians(ang_)
        snake(L, HX + sxo, HY + syo, a, ln_, phs, 0.2, cu, 3.5, 1.8, hp, 95, f, freq=0.25, sp=2.8, tongue=3)

    # ---- torso (skin): shoulders, ribs, a narrow waist
    T = lambda dx, dy: (X0 + dx, 70 + Y0 + dy)
    torso = poly_cells([T(-26, 0), T(-9, -3), T(9, -3), T(26, 0), T(25, 14), T(20, 26), T(13, 38), T(15, 44), T(-15, 44), T(-13, 38), T(-20, 26), T(-25, 14)])

    def skin_tw(x, y, t, d, n):
        if abs(x - X0) < 1 and y > 70 + Y0 + 26:                       # abdominal line
            return (SKIN, t - 0.1)
        return None
    region(L, torso, SKIN, 60, cap=7, tweak=skin_tw)
    # neck
    region(L, poly_cells([(HX - 5, 62 + bob), (HX + 5, 62 + bob), (X0 + 7, 72 + Y0), (X0 - 7, 72 + Y0)]), SKIN, 61, cap=4)

    # ---- bronze cuirass with gold trim, rivets, engraving and a glowing gem
    cu = poly_cells([T(-24, 1), T(-9, -2), T(0, 3), T(9, -2), T(24, 1), T(23, 14), T(15, 25), T(7, 29), T(0, 26), T(-7, 29), T(-15, 25), T(-23, 14)])
    rivets = {(-19, 6), (-12, 3), (12, 3), (19, 6), (-17, 18), (17, 18), (-8, 24), (8, 24)}
    rv_abs = {(X0 + a, 70 + Y0 + b) for a, b in rivets}

    def cu_tw(x, y, t, d, n):
        if d <= 1.4:
            return (GOLD, t + 0.04)
        dx, dy = x - X0, y - 70 - Y0
        # engraved scroll: a darker curve following the edge, and a centre ridge
        if 3.0 <= d < 4.0 and (x + y) % 4 != 0:
            return (BRONZE, t - 0.28)
        if abs(dx) < 1 and dy > 4:
            return (BRONZE, t + 0.02)
        # chest cups: a curved shadow under each breast
        for sgn in (-1, 1):
            cxx, cyy = sgn * 11, 12
            dd = math.hypot((dx - cxx) / 9.5, (dy - cyy) / 8.5)
            if 0.93 < dd < 1.1 and dy > 12:
                return (BRONZE, t - 0.3)
            if dd < 0.6 and dx * sgn > 0 and dx * -1 < 0 and (dx - cxx) < 0 and (dy - cyy) < 0:
                return (BRONZE, t + 0.1)
        return (BRONZE, t - 0.14)
    region(L, cu, BRONZE, 80, cap=6, tweak=cu_tw)
    for (rx_, ry_) in rv_abs:
        px(L, rx_, ry_, 82, GOLD[7])
        px(L, rx_, ry_ + 1, 82, BRONZE[1])
    # gorgoneion gem in the chest, glowing
    gx, gy = X0, 70 + Y0 + 10
    sphere(L, gx, gy, 4.4, 4.4, GOLD, 84)
    sphere(L, gx, gy, 2.6, 2.6, GLOW, 85, tw=lambda x, y, t, nx, ny: t + 0.2)
    px(L, gx - 1, gy - 1, 86, (255, 255, 220, 255))
    L.glows.append((gx, gy, 3, GLOW[6]))

    # ---- girdle and pteruges
    gird = poly_cells([T(-15, 38), T(15, 38), T(16, 47), T(-16, 47)])

    def gird_tw(x, y, t, d, n):
        if (x - X0) % 5 == 0 and d > 1.5:
            return (GOLD, t + 0.15)
        return None
    region(L, gird, BRONZE, 83, cap=4, tweak=gird_tw)
    for i in range(-3, 4):
        px(L, X0 + i * 5, 70 + Y0 + 42, 86, GOLD[6])
        px(L, X0 + i * 5, 70 + Y0 + 43, 86, GOLD[3])

    # ---- pauldrons with spikes
    for sgn in (-1, 1):
        sx0 = X0 + sgn * 27
        sy0 = 70 + Y0 + 1
        shape = ell_cells(sx0, sy0, 12, 8)
        for (a0, b0, a1, b1, a2, b2) in ((sgn * -3, -5, sgn * 4, -17, sgn * 6, -4), (sgn * 5, -3, sgn * 15, -12, sgn * 12, 1), (sgn * 9, 2, sgn * 22, 0, sgn * 11, 6)):
            shape |= poly_cells([(sx0 + a0, sy0 + b0), (sx0 + a1, sy0 + b1), (sx0 + a2, sy0 + b2)])

        def pw_tw(x, y, t, d, n, sx0=sx0, sy0=sy0):
            if d <= 1.3:
                return (GOLD, t + 0.04)
            if 2.6 <= d < 3.5 and (x + y) % 3 != 0 and math.hypot(x - sx0, y - sy0) < 11:
                return (BRONZE, t - 0.25)
            return None
        region(L, shape, BRONZE, 88, cap=5, tweak=pw_tw)
        px(L, sx0, sy0 - 1, 90, GOLD[7])
        px(L, sx0, sy0, 90, BRONZE[1])

    # ---- the lowered arm (viewer's left), wrapped by a snake, ending in a clawed hand
    ah = (X0 - 50 - sway * 0.3, 70 + Y0 + 44)
    stamp_path(L, interp([(X0 - 27, 74 + Y0, 6.2), (X0 - 43, 90 + Y0, 5.2), (ah[0], ah[1], 3.9)]), 70, flat_mat(SKIN), 1.0)
    stamp_path(L, interp([(X0 - 47, 105 + Y0, 4.6), (ah[0] - 0.5, ah[1] - 2, 4.2)]), 74, flat_mat(BRONZE), 1.0)      # bracer
    sphere(L, ah[0], ah[1] + 3, 4.6, 5.0, SKIN, 72)
    for k, dx in enumerate((-3, -1, 1, 3)):
        c0 = (ah[0] + dx, ah[1] + 7)
        for j in range(4):
            px(L, c0[0] + dx * 0.25 * j, c0[1] + j, 73, SKIN[3] if j < 2 else GOLD[6 - j])
    # coiled snake on the arm
    stamp_path(L, interp([(X0 - 36 - 3, 82 + Y0, 2.6), (X0 - 30, 88 + Y0, 2.6), (X0 - 40, 93 + Y0, 2.6), (X0 - 47, 90 + Y0, 2.4), (X0 - 52, 96 + Y0, 2.2), (X0 - 53, 103 + Y0 + (f % 2), 1.9)]), 76,
               scale_mat(HAIR_C, BELLY, MARK, 2.8, 0.2), 0.9)

    # ---- the raised arm (viewer's right) offering the orb
    hand = (X0 + 55 + sway * 0.5, 40 + Y0 - [0, 1, 0, 1][f])
    stamp_path(L, interp([(X0 + 27, 74 + Y0, 6.2), (X0 + 44, 68 + Y0, 5.4), (X0 + 52, 54 + Y0, 4.6), (hand[0], hand[1] + 4, 3.8)]), 70, flat_mat(SKIN), 1.0)
    stamp_path(L, interp([(X0 + 53, 48 + Y0, 5.0), (hand[0] - 0.5, hand[1] + 6, 4.4)]), 74, flat_mat(BRONZE), 1.0)
    sphere(L, hand[0], hand[1], 5.0, 4.6, SKIN, 72)
    # fingers curling around the orb
    ocx, ocy = hand[0] + 4, hand[1] - 18
    orad = 11.5 + [0, 1.0, 0, -1.0][f] * 0.8
    for k, dx in enumerate((-5, -2, 1, 4)):
        stamp_path(L, interp([(hand[0] + dx * 0.8, hand[1] - 2, 1.5), (hand[0] + dx * 1.4 - 1, hand[1] - 8 - (k % 2), 1.3), (ocx + dx * 1.8, ocy + 8, 1.2)]), 100, flat_mat(SKIN), 1.0)

    # ---- the orb of stone-magic
    def orb_tw(x, y, t, nx, ny):
        a = math.atan2(ny, nx)
        r = math.hypot(nx, ny)
        v = math.sin(3 * a + r * 4.5 - ph)
        t = t + 0.14 * v
        t += (1.0 - r) * 0.22
        if r > 0.55 and 0.82 < abs(math.sin(5 * a + ph * 2 + r * 3)) :
            t -= 0.16
        return t
    sphere(L, ocx, ocy, orad, orad, ORB, 104, tw=orb_tw, rimk=0.6)
    px(L, ocx - orad * 0.45, ocy - orad * 0.5, 106, (240, 255, 235, 255))
    px(L, ocx - orad * 0.45 + 1, ocy - orad * 0.5, 106, (200, 255, 210, 255))
    L.glows.append((int(ocx), int(ocy), int(orad), ORB[5]))
    for k in range(3):                                   # shards of petrified stone orbiting
        aa = ph + k * 2.094
        sx_, sy_ = ocx + math.cos(aa) * (orad + 8), ocy + math.sin(aa) * (orad + 8) * 0.8
        z_ = 110 if math.sin(aa) > 0 else 3
        for (dx, dy, tt) in ((0, -2, 5), (-1, -1, 4), (0, -1, 6), (1, -1, 3), (-1, 0, 3), (0, 0, 5), (1, 0, 2), (0, 1, 2)):
            px(L, sx_ + dx, sy_ + dy, z_, OLIVE[tt] if k else BRONZE[tt])

    # ---- head: face, diadem, eyes, brows, nose, mouth
    def F(dx, dy):
        return (HX + dx, HY + dy)
    face = poly_cells([F(-11, -13), F(0, -15), F(11, -13), F(12, -1), F(8, 9), F(3, 15), F(0, 16), F(-3, 15), F(-8, 9), F(-12, -1)])

    def face_tw(x, y, t, d, n):
        dx, dy = x - HX, y - HY
        if abs(dx) < 1.1 and 2 <= dy <= 6:                    # nose ridge
            return (SKIN, t + 0.12 if dx <= 0 else t - 0.14)
        if 6 <= dy <= 7 and abs(dx) < 3:
            return (SKIN, t - 0.28)
        if dy < -9:
            return (GOLD, t + 0.1 + (0.15 if dx % 3 == 0 else 0))
        return None
    region(L, face, SKIN, 90, cap=8, tweak=face_tw)
    px(L, HX, HY - 11, 92, ORB[6])
    px(L, HX, HY - 12, 92, ORB[4])
    for sgn in (-1, 1):
        for k, (a_, b_) in enumerate(((2, 0), (3, 0), (4, 0), (5, 1), (6, 1), (7, 1))):
            px(L, HX + sgn * a_, HY - 5 + b_ - 1 + (1 if k < 2 else 0), 92, (30, 40, 20, 255))      # slanting brow
        for k in range(2, 7):                                    # the eye: dark lid, bright glowing iris
            px(L, HX + sgn * k, HY - 2, 92, SKIN[0])
            px(L, HX + sgn * k, HY - 1, 92, EYEC if 3 <= k <= 5 else GLOW[5])
            px(L, HX + sgn * k, HY, 92, GLOW[3] if 3 <= k <= 5 else SKIN[1])
        px(L, HX + sgn * 4, HY - 1, 93, (255, 255, 235, 255))
        L.glows.append((HX + sgn * 4, HY - 1, 2, GLOW[6]))
    for k in range(-3, 4):
        px(L, HX + k, HY + 9, 92, RED[1] if abs(k) < 3 else RED[0])
    px(L, HX - 2, HY + 10, 93, BONE[7])
    px(L, HX + 2, HY + 10, 93, BONE[7])
    px(L, HX, HY + 10, 93, RED[3])

    # crown of scalp scales at the hairline
    for k in range(-5, 6):
        px(L, HX + k * 2, HY - 14 + abs(k) // 3, 91, HAIR_A[2 + (k % 3)])

    # ---- compose
    c = Canvas(w, h)
    for i in range(w * h):
        if L.c[i] is not None:
            c.px[i] = L.c[i]
    art.outline_sel(c, 0.26)
    # glows: stepped, never translucent. occupied pixels lift toward the glow; empty pixels take a dithered halo.
    for (gx_, gy_, gr, gc) in L.glows:
        gx_, gy_, gr = int(round(gx_)), int(round(gy_)), int(round(gr))
        for yy in range(gy_ - gr - 7, gy_ + gr + 8):
            for xx in range(gx_ - gr - 7, gx_ + gr + 8):
                d = math.hypot(xx - gx_, yy - gy_)
                if d <= gr or not (0 <= xx < w and 0 <= yy < h):
                    continue
                p = c.get(xx, yy)
                e = d - gr
                if p[3] == 0:
                    if gr >= 4:
                        if e <= 2.6:
                            c.set(xx, yy, ORB[1] if e <= 1.4 else ORB[2])
                        elif e <= 5.2 and (xx + yy) % 2 == 0:
                            c.set(xx, yy, ORB[0])
                        elif e <= 7 and (xx % 2 == 0 and yy % 2 == 0):
                            c.set(xx, yy, ORB[0])
                elif e <= 3 and gr < 4:
                    k = 0.42 if e <= 1.6 else 0.2
                    c.set(xx, yy, tuple(int(p[i] + (gc[i] - p[i]) * k) for i in range(3)) + (255,))
    art.quantize(c, 104)
    return c
